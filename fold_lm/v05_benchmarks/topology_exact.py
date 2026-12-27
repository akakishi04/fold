"""V5-B exact controls for one validated, ordered transfer topology.

Plans contain only structure. Each call takes eight fields and eighteen
couplings in the supplied edge order, with no cached numeric results.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product

import numpy as np
from numpy.typing import ArrayLike

from . import c364_factor_graph as graph
from . import positive_transfer_reference as reference
from .topology_tasks import Edges, validate_edges


@dataclass(frozen=True, slots=True, eq=False)
class CompiledExact:
    """Sum the 32 hidden completions of each ordered (boundary, input) pair."""

    edges: Edges
    _signs: bytes = field(init=False, repr=False)

    def __post_init__(self) -> None:
        edges = validate_edges(self.edges)
        # The first three spins are the high bits of each assignment. The
        # final six rows omit boundary spins, applied by _exact_kernel.
        spins = np.array(list(product((-1.0, 1.0), repeat=8))).T
        rows = [*spins, *(spins[i] * spins[j] for i, j in edges[:12]),
                *(spins[i] for i, _ in edges[12:])]
        object.__setattr__(self, "edges", edges)
        object.__setattr__(self, "_signs", np.stack(rows).tobytes())

    @property
    def sign_bytes(self) -> int:
        """Persistent float64 signs only, excluding metadata and temporaries."""
        return len(self._signs)

    def log_kernel(self, local: ArrayLike) -> np.ndarray:
        """Return log K[b, x] in 000 through 111 order on each axis."""
        row = reference._array(local, (26,), "local")
        signs = np.frombuffer(self._signs, dtype=np.float64).reshape(26, 256)
        return reference._exact_kernel(row, signs)


@dataclass(frozen=True, slots=True, eq=False)
class MinFill:
    """Eliminate all eight internal variables with a private C364 schedule."""

    edges: Edges
    _schedule: graph._Schedule = field(init=False, repr=False)

    def __post_init__(self) -> None:
        edges = validate_edges(self.edges)
        scopes = tuple((v,) for v in graph.INTERNAL) + edges + (graph.INCOMING_SCOPE,)
        # Charge construction to each plan, regardless of previous topologies.
        schedule = graph._compile_schedule.__wrapped__(graph.INTERNAL, graph.BOUNDARY, scopes)
        object.__setattr__(self, "edges", edges)
        object.__setattr__(self, "_schedule", schedule)

    def apply(self, local: ArrayLike, incoming: ArrayLike) -> np.ndarray:
        """Apply an unnormalized incoming log table and return eight log weights."""
        row = reference._array(local, (26,), "local")
        reference._check_bounds(row)
        q = reference._array(incoming, (8,), "incoming")
        with np.errstate(over="raise", invalid="raise", under="ignore"):
            shift = q.max()
            q -= shift
            # _execute expects one array per scope with a leading batch axis.
            spin = np.array([-1.0, 1.0])
            fields = row[:8, None, None] * spin
            pairs = row[8:, None, None, None] * (spin[:, None] * spin)
            factors = (*fields, *pairs, q.reshape(1, 2, 2, 2))
            return graph._execute(self._schedule, factors, 1)[0] + shift
