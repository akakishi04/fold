"""V5-B C368. Compare the C367 log-domain correction to its positive product.

The five controls use the unchanged C367 compiler. All plans pass through
the same _Plan.apply, including its input checks and incoming log shift.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import numpy as np

from . import c367_scale_kernels as prior


ARMS = prior.ARMS + ("product",)
_Plan = prior._Plan


@dataclass(frozen=True, slots=True, eq=False)
class _Product(_Plan):
    signs: np.ndarray
    terms: np.ndarray
    slots: np.ndarray
    endpoints: tuple[np.ndarray, ...]
    paths: tuple[np.ndarray, ...]
    cycle_edges: np.ndarray
    cycle_starts: np.ndarray

    @property
    def numeric_bytes(self):
        arrays = (self.signs, self.terms, self.slots, *self.endpoints, *self.paths,
                  self.cycle_edges, self.cycle_starts)
        return sum(a.nbytes for a in arrays)

    def _evaluate(self, row, q):
        # Row zero holds all direct terms, the rest the n effective fields.
        coefficients = np.zeros((self.n + 1, len(self.signs)))
        coefficients.ravel()[self.slots] = row.take(self.terms)
        energies = coefficients @ self.signs
        direct, fields = energies[0], energies[1:]
        bonds = row[2 * self.n + 5:-6]
        m, t = np.tanh(fields), np.tanh(bonds)
        left, right = self.endpoints
        edge = 1. + t[:, None] * m.take(left, 0) * m.take(right, 0)
        i, j, u, v, w = self.paths
        cov = ((t[i] * t[j])[:, None] * m.take(u, 0) * m.take(w, 0)
               * (1. - m.take(v, 0)**2))
        adjacent = 1. + cov / (edge.take(i, 0) * edge.take(j, 0))
        prod = np.multiply.reduce
        loops = np.multiply.reduceat(t[self.cycle_edges], self.cycle_starts)

        # |direct| <= 5.8, |fields| <= 2.6, |t| < .463. Edge, adjacent
        # and scalar loop factors exceed .537, .25 and .7 respectively.
        # With <= 25 edges and <= 28 paths, exp(-61) < mass < exp(97).
        # The largest entry of exp(q) is one after the shared shift.
        mass = np.exp(direct) * prod(np.cosh(fields)) * (2.0**self.n * prod(np.cosh(bonds)))
        mass *= prod(edge) * prod(adjacent) * (1. + loops.sum())
        return np.log(mass.reshape(8, 8) @ np.exp(q))


def _index(values):
    return prior._readonly(np.array(values, dtype=np.intp))


def _field_map(n, pairs):
    """Compile the coefficient locations for all 64 (output, input) pairs."""
    spins = 2. * np.indices((2,) * 6, dtype=np.float64).reshape(6, 64) - 1.
    # Each coefficient column multiplies one sign row: inputs, outputs,
    # the two input bonds, a constant and any direct input-output contacts.
    x, y = spins[3:], spins[:3]
    signs = [*x, *y, x[0] * x[1], x[1] * x[2], np.ones(64)]
    columns = [0, 1, 2] + [8] * n + [6, 7] + [u for u, _ in pairs[2:n + 2]]
    rows = [0] * 3 + list(range(1, n + 1)) + [0, 0] + list(range(1, n + 1))
    for u, output in pairs[-6:]:
        port = output - (n + 3)
        if u < 3:
            rows.append(0)
            columns.append(len(signs))
            signs.append(x[u] * y[port])
        else:
            rows.append(u - 2)
            columns.append(3 + port)
    # Each hidden has one input link, and each output has distinct contacts.
    # Hence all destinations are unique. Hidden bonds are handled separately.
    slots = _index([r * len(signs) + c for r, c in zip(rows, columns, strict=True)])
    terms = _index([*range(2 * n + 5), *range(-6, 0)])
    return prior._readonly(np.array(signs)), terms, slots


def compile_plan(arm: str, n: int, edges: prior._Edges) -> _Plan:
    """Build a fresh structural plan for one arm and graph."""
    if type(arm) is not str or arm not in ARMS:
        raise ValueError("unknown C368 arm")
    if not isinstance(n, (int, np.integer)) or n not in (8, 12, 16, 24):
        raise ValueError("unsupported hidden size")
    if arm != "product":
        return prior.compile_plan(arm, n, edges)
    n = int(n)
    pairs, core = prior._layout(n, edges)
    hidden = [(u - 3, v - 3) for u, v in pairs[n + 2:-6]]
    neighbors = [[] for _ in range(n)]
    for i, (u, v) in enumerate(hidden):
        neighbors[u].append((i, v))
        neighbors[v].append((i, u))
    paths = [(i, j, u, v, w) for v, incident in enumerate(neighbors)
             for (i, u), (j, w) in combinations(incident, 2)]
    endpoints = tuple(map(_index, zip(*hidden, strict=True)))
    indexed_paths = tuple(map(_index, zip(*paths, strict=True)))
    cycle_edges, starts = [], []
    for cycle in core.cycles:
        starts.append(len(cycle_edges))
        cycle_edges.extend(cycle)
    return _Product(n, n + 3 + len(pairs), *_field_map(n, pairs), endpoints, indexed_paths,
                    _index(cycle_edges), _index(starts))
