"""V5-B opt-in comparison of bounded, fixed local operators after C366.

The default is exact elimination. Only the caller can opt into cluster1.
No learned parameters, data loading, automatic fallback or numeric cache.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product
from math import fsum
from types import MappingProxyType
from typing import Literal, Mapping, Sequence

import numpy as np
from numpy.typing import ArrayLike

from fold_lm.v05 import c366_positive_transfer as transfer
from . import c364_factor_graph as graph
from . import c364_operator_data as queries


@dataclass(frozen=True, slots=True)
class TransferResult:
    """One route for the whole task. Each output is a full unnormalized table."""

    motif: str
    route: str
    outputs: tuple[tuple[float, ...], ...]
    log_z: float
    marginal: tuple[float, ...]
    exact_calls: int
    kernel_builds: int


def _array(value: ArrayLike, shape: tuple[int, ...], name: str) -> np.ndarray:
    src = np.asarray(value)
    if src.shape != shape or src.dtype.kind not in "iuf":
        raise ValueError(f"{name} must be real with shape {shape}")
    result = np.array(src, dtype=np.float64, copy=True)
    if not np.isfinite(result).all():
        raise ValueError(f"nonfinite {name}")
    return result


def _check_bounds(local: np.ndarray) -> None:
    if np.any(np.abs(local[..., :8]) > 0.6) or np.any(np.abs(local[..., 8:]) > 0.5):
        raise ValueError("local fields or couplings outside the reference domain")


def _compile(motif: str) -> np.ndarray:
    """26 rows of signs on each of the 256 internal spin assignments.

    The last six rows omit the boundary spins, which enter at evaluation.
    The first three unary rows also enumerate the eight port assignments
    when sampled every 32 columns. No features enter the plan.
    """
    edges = graph.MOTIFS[motif]
    if (len(edges) != 18 or any(j >= 8 for _, j in edges[:12])
            or tuple(j for _, j in edges[12:]) != (8, 8, 9, 9, 10, 10)):
        raise ValueError("unsupported edge layout")
    spins = np.array(list(product((-1.0, 1.0), repeat=8))).T
    rows = [*spins, *(spins[i] * spins[j] for i, j in edges[:12]),
            *(spins[i] for i, _ in edges[12:])]
    return np.frombuffer(np.stack(rows).tobytes(), dtype=np.float64).reshape(26, 256)


def _exact_kernel(local: np.ndarray, signs: np.ndarray) -> np.ndarray:
    # s0..s2 are the high bits of the internal assignment. At fixed (b,x),
    # sum all 32 hidden completions. The domain bounds |energy| by 13.8.
    _check_bounds(local)
    inside = local[:20] @ signs[:20]
    fields = np.einsum("ij,ijk->ik", local[20:].reshape(3, 2), signs[20:].reshape(3, 2, 256))
    boundary = signs[:3, ::32].T
    energy = inside + boundary @ fields
    kernel = np.log(np.exp(energy).reshape(8, 8, 32).sum(axis=2))
    if not np.isfinite(kernel).all():
        raise FloatingPointError("nonfinite exact kernel")
    return kernel


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class PositiveTransferReference:
    """Choose the exact engine and, independently, the ring approximation.

    Use exact="compiled" to give both sides the same structure-aware control
    on the two non-ring motifs. min_fill uses the C364 cached schedule.
    """

    exact: Literal["min_fill", "compiled"] = "min_fill"
    ring: Literal["exact", "cluster1"] = "exact"
    _plans: Mapping[str, np.ndarray] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if (type(self.exact) is not str or self.exact not in ("min_fill", "compiled")
                or type(self.ring) is not str or self.ring not in ("exact", "cluster1")):
            raise ValueError("unknown exact engine or ring policy")
        plans = {}
        for motif in graph.MOTIFS:
            route = self.route(motif)
            if route == "cluster1":
                plans[motif] = transfer.compile_tables()
            elif route == "compiled":
                plans[motif] = _compile(motif)
            else:
                graph.schedule_summary(motif)
        object.__setattr__(self, "_plans", MappingProxyType(plans))

    def route(self, motif: str) -> str:
        if type(motif) is not str or motif not in graph.MOTIFS:
            raise ValueError("unknown reference motif")
        if motif == "ring_chords" and self.ring == "cluster1":
            return "cluster1"
        return self.exact

    @property
    def sign_bytes(self) -> int:
        """Fixed float64 sign payload only. Excludes schedules and temporaries."""
        return sum(plan.nbytes for plan in self._plans.values())

    def _kernel(self, motif: str, route: str, local: np.ndarray) -> np.ndarray:
        if route == "compiled":
            return _exact_kernel(local, self._plans[motif])
        if route == "cluster1":
            return transfer.log_kernel(local[None, :], route, self._plans[motif])[0]
        raise ValueError("min_fill eliminates variables without building a transfer kernel")

    def log_kernel(self, motif: str, local: ArrayLike) -> np.ndarray:
        """Build one log K[boundary, incoming] for a kernel-based route."""
        row = _array(local, (26,), "local")
        return self._kernel(motif, self.route(motif), row)

    def run(self, motif: str, local: ArrayLike, incoming: ArrayLike,
            permutations: Sequence[Sequence[int]], exterior: ArrayLike) -> TransferResult:
        """Process one chain at depth 1, 2 or 4 and query its terminal table.

        local has shape (depth, 26) in C364 unary and coupling order. Both
        log tables have shape (8,). Supply exactly one axis order per link.
        Only the first incoming table is caller-supplied. Never clip its scale.
        """
        route = self.route(motif)
        rows = np.asarray(local)
        if rows.ndim != 2 or rows.shape[0] not in (1, 2, 4):
            raise ValueError("expected local rows at depth 1, 2 or 4")
        depth = rows.shape[0]
        rows = _array(rows, (depth, 26), "local")
        # Both kernel builders check bounds on each call and validate their
        # output. Min-fill accepts wider inputs, so restrict it here.
        if route == "min_fill":
            _check_bounds(rows)
        q = _array(incoming, (8,), "incoming")
        outer = _array(exterior, (8,), "exterior")
        if len(permutations) != depth - 1:
            raise ValueError("one port permutation per link required")
        outputs = []
        # Carry common offsets separately. A large offset would otherwise
        # round away differences between ports before the terminal query.
        with np.errstate(over="raise", invalid="raise", under="ignore"):
            q_shift, outer_shift = float(q.max()), float(outer.max())
            q -= q_shift
            outer -= outer_shift
            for index, row in enumerate(rows):
                if index:
                    q = graph.permute_boundary_table(q[None, :], permutations[index - 1])[0]
                if route == "min_fill":
                    features = np.concatenate((row, q))[None, :]
                    q = graph.exact_log_boundary(motif, features)[0]
                else:
                    log_k = self._kernel(motif, route, row)
                    q = np.logaddexp.reduce(log_k + q, axis=1)
                if not np.isfinite(q).all():
                    raise FloatingPointError("nonfinite local result")
                outputs.append(tuple((q + q_shift).tolist()))
            query = queries.finalize(q, outer)
            log_z = fsum((q_shift, outer_shift, query["log_z"]))
        return TransferResult(motif, route, tuple(outputs), log_z,
                              tuple(query["marginal"]), 0 if route == "cluster1" else depth,
                              0 if route == "min_fill" else depth)
