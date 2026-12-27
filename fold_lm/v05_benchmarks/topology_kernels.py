"""V5-B fixed local approximations for connected unicyclic hidden graphs.

The plan depends only on the wiring. Each call builds a fresh log kernel
indexed by boundary and incoming assignments, both in binary order.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations, product
from typing import NamedTuple

import numpy as np
from numpy.typing import ArrayLike

from .topology_tasks import validate_edges


class _Hidden(NamedTuple):
    # Local coefficient indices and endpoints in the five-row field array.
    features: tuple[int, ...]
    left: tuple[int, ...]
    right: tuple[int, ...]
    # Columns (first edge, second edge, u, v, w) for every path u-v-w.
    pairs: tuple[tuple[int, ...], ...]
    cycle_edges: tuple[int, ...]
    cycle_vertices: tuple[int, ...]


def _compile(edges: tuple[tuple[int, int], ...]) -> tuple[bytes, _Hidden]:
    assignments = np.array(list(product((-1., 1.), repeat=6))).T
    fixed = dict(zip((8, 9, 10, 0, 1, 2), assignments, strict=True))
    # Row 0 is direct energy. Rows 1..5 are fields at hidden spins 3..7.
    signs = np.zeros((26, 6, 64), dtype=np.float64)
    signs[:3, 0] = assignments[3:]
    for v in range(3, 8):
        signs[v, v - 2] = 1.
    hidden = []
    for index, (u, v) in enumerate(edges, start=8):
        if u in fixed and v in fixed:
            signs[index, 0] = fixed[u] * fixed[v]
        elif u in fixed:
            signs[index, v - 2] = fixed[u]
        elif v in fixed:
            signs[index, u - 2] = fixed[v]
        else:
            hidden.append((index, u - 3, v - 3))

    adjacent = [[] for _ in range(5)]
    for i, (_, u, v) in enumerate(hidden):
        adjacent[u].append((i, v))
        adjacent[v].append((i, u))
    paths = [(i, j, u, v, w) for v, neighbors in enumerate(adjacent)
             for (i, u), (j, w) in combinations(neighbors, 2)]

    # Removing leaves repeatedly leaves exactly the unique cycle.
    cycle = set(range(5))
    while True:
        leaves = {v for v in cycle if sum(w in cycle for _, w in adjacent[v]) < 2}
        if not leaves:
            break
        cycle -= leaves
    cycle_edges = tuple(i for i, (_, u, v) in enumerate(hidden) if u in cycle and v in cycle)
    features, left, right = zip(*hidden, strict=True)
    plan = _Hidden(features, left, right, tuple(zip(*paths, strict=True)),
                   cycle_edges, tuple(sorted(cycle)))
    return signs.tobytes(), plan


@dataclass(frozen=True, slots=True)
class Approximation:
    """Generalized cluster1 and two hand-designed, unweighted corrections."""

    edges: tuple[tuple[int, int], ...]
    _signs: bytes = field(init=False, repr=False, compare=False)
    _hidden: _Hidden = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        edges = validate_edges(self.edges)
        signs, hidden = _compile(edges)
        object.__setattr__(self, "edges", edges)
        object.__setattr__(self, "_signs", signs)
        object.__setattr__(self, "_hidden", hidden)

    @property
    def sign_bytes(self) -> int:
        """Float64 sign payload only, excluding indices and work arrays."""
        return len(self._signs)

    def _factors(self, local: ArrayLike) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        row = np.asarray(local)
        if row.shape != (26,) or row.dtype.kind not in "iuf":
            raise ValueError("expected one real row of eight fields and eighteen couplings")
        row = np.asarray(row, dtype=np.float64)
        if not (np.all(np.abs(row[:8]) <= 0.6) and np.all(np.abs(row[8:]) <= 0.5)):
            raise ValueError("expected finite fields and couplings within bounds")
        signs = np.frombuffer(self._signs, dtype=np.float64).reshape(26, 6, 64)
        conditioned = np.einsum("f,fij->ij", row, signs)
        fields = conditioned[1:]
        h = self._hidden
        couplings = row[h.features, None]
        m, t = np.tanh(fields), np.tanh(couplings)
        # |t| <= tanh(0.5) keeps every isolated-edge factor A above 0.53.
        delta = t * m[h.left, :] * m[h.right, :]
        base = (conditioned[0] + np.log(2. * np.cosh(fields)).sum(axis=0)
                + np.log(np.cosh(couplings)).sum() + np.log1p(delta).sum(axis=0))
        if not np.isfinite(base).all():
            raise FloatingPointError("nonfinite isolated-edge kernel")
        return base.reshape(8, 8), m, t, delta

    def isolated(self, local: ArrayLike) -> np.ndarray:
        """Build only the independent-spin and isolated-edge approximation."""
        return self._factors(local)[0]

    def terms(self, local: ArrayLike) -> tuple[np.ndarray, np.ndarray]:
        """Return the base and two columns of log corrections at each (b, x).

        Column 0 sums adjacent pair log ratios, including branch edges.
        Column 1 is a cycle-only heuristic, exact at zero effective fields
        when added to the base. No weights are learned or applied here.
        """
        base, m, t, delta = self._factors(local)
        a = 1. + delta
        variance = 1. - m * m
        h = self._hidden
        i, j, u, v, w = h.pairs
        # E[s_v^2] - E[s_v]^2 gives the covariance at the shared vertex.
        covariance = t[i, :] * t[j, :] * m[u, :] * m[w, :] * variance[v, :]
        pairs = np.log1p(covariance / (a[i, :] * a[j, :])).sum(axis=0)
        loop = t[h.cycle_edges, :].prod() * variance[h.cycle_vertices, :].prod(axis=0)
        corrections = np.stack((pairs, np.log1p(loop)), axis=1).reshape(8, 8, 2)
        if not np.isfinite(corrections).all():
            raise FloatingPointError("nonfinite local corrections")
        return base, corrections
