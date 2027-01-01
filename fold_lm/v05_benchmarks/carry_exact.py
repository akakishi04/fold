"""V5-B exact input interactions from hidden spins with no unary terms.

Flipping all hidden and input spins leaves their joint energy unchanged.
The hidden log partition on three input spins therefore consists of a
constant and three pair interactions. Only the latter are returned here.
Input fields, input pairs and direct output contacts are handled by callers.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import numpy as np

from . import c367_scale_kernels as kernels


@dataclass(frozen=True, slots=True, eq=False)
class _Plan:
    n: int
    width: int
    layout: tuple
    core: kernels._Core
    links: np.ndarray
    attached: tuple[tuple[int, int], ...]
    pattern: np.ndarray
    projection: np.ndarray

    @property
    def numeric_bytes(self) -> int:
        """Persistent arrays only, excluding Python metadata and scratch space."""
        return self.links.nbytes + self.pattern.nbytes + self.projection.nbytes

    def apply(self, rows):
        """Map (cases, C367 width) to (cases, 3), in order 01, 12, 20."""
        raw = np.asarray(rows)
        if (raw.ndim != 2 or not len(raw) or raw.shape[1] != self.width
                or raw.dtype.kind not in "iuf"):
            raise ValueError("expected nonempty real C367 rows")
        k = self.n + 3
        if np.any(raw[:, 3:k] != 0):
            raise ValueError("hidden unary fields must be zero")
        rows = np.asarray(raw, dtype=np.float64)
        if (not np.isfinite(rows).all() or np.any(np.abs(rows[:, :3]) > .6)
                or np.any(np.abs(rows[:, k:]) > .5)):
            raise ValueError("expected finite bounded fields and couplings")
        # Hold spin 3 at +1 for all eight input assignments. Its negative
        # counterpart will be obtained by reversing the input columns.
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            end = 2*self.n + 5
            fields = self.links[:, None, :] * rows[:, k+2:end].T[:, :, None]
            hidden = rows[:, end:-6].T
            for vertex, edge in self.attached:
                fields[vertex] += hidden[edge, :, None]
            # At n <= 16 each hidden energy has magnitude <= 16.5,
            # and at most 2**16 positive terms enter a single sum.
            np.exp(fields, out=fields)
            weights = np.stack((1./fields[1:], fields[1:]), axis=2)
            bonds = np.exp(hidden[:, :, None, None] * self.pattern)
            for child, parent, edge in self.core.postorder:
                weights[parent] *= bonds[edge] @ weights[child]
            mass = fields[0]
            for root in self.core.roots:
                mass *= weights[root, :, 0] + weights[root, :, 1]
            # Representatives with x0=+1 suffice for the four even terms.
            log_z = np.log(mass[:, 4:] + mass[:, 3::-1])
            result = log_z @ self.projection
        if not np.isfinite(result).all():
            raise FloatingPointError("nonfinite hidden interactions")
        return result


def compile_plan(n, edges):
    """Validate the wiring once and cache only structural coefficients."""
    if not isinstance(n, (int, np.integer)) or n not in (8, 12, 16):
        raise ValueError("expected 8, 12 or 16 hidden vertices")
    n = int(n)
    pairs, core = kernels._layout(n, edges)
    if any(u >= 3 for u, _ in pairs[-6:]):
        raise ValueError("all output contacts must come directly from inputs")
    spins = np.array(list(product((-1., 1.), repeat=3)))
    links = spins.T[[u for u, _ in pairs[2:2+n]]]
    attached = tuple((v-3, j) for j, (u, v) in enumerate(pairs[2+n:-6]) if u == 3)
    pattern = np.array([[1., -1.], [-1., 1.]])
    reps = spins[4:]
    projection = .25 * reps * reps[:, (1, 2, 0)]
    return _Plan(n, n+3+len(pairs), pairs, core, kernels._readonly(links), attached,
                 kernels._readonly(pattern), kernels._readonly(projection))
