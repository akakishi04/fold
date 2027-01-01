"""V5-B development operator. Sparse corrections to the C368 positive product.

One occurrence is a connected set of three distinct hidden bonds. The same
coefficients apply to every occurrence, ordered boundary pair and invocation.
Training can request all columns. Inference only evaluates selected columns.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import numpy as np

from . import c367_scale_kernels as prior
from . import c368_product_kernels as product


TERM_NAMES = ("path_e0", "path_e1", "path_e2", "star_e0", "star_e1",
              "triangle_e0", "triangle_e1", "triangle_e2", "triangle_e3")
_ALL = (1 << len(TERM_NAMES)) - 1


def _embeddings(base):
    """Compile the bond indices, then vertex indices, for each occurrence."""
    hidden = list(zip(*base.endpoints, strict=True))
    neighbors = [[] for _ in range(base.n)]
    for i, (u, v) in enumerate(hidden):
        neighbors[u].append((i, v))
        neighbors[v].append((i, u))
    paths, stars, triangles = [], [], []
    for a, incident in enumerate(neighbors):
        for (i, b), (j, c), (k, d) in combinations(incident, 3):
            stars.append((i, j, k, a, b, c, d))
    # Each path has one middle bond. A triangle has three possible middle
    # bonds, so use only the smallest index. Unchosen chords do not matter.
    for j, (b, c) in enumerate(hidden):
        for i, a in neighbors[b]:
            if i == j:
                continue
            for k, d in neighbors[c]:
                if k == j:
                    continue
                if a != d:
                    paths.append((i, j, k, a, b, c, d))
                elif j < i and j < k:
                    triangles.append((i, j, k, a, b, c))
    return tuple(tuple(map(product._index, zip(*group, strict=True)))
                 for group in (paths, stars, triangles))


def _product_mass(base, row):
    """Keep C368 _Product._evaluate's arithmetic up to the incoming sum.

    Exposing these intermediates avoids recomputing effective fields for
    the corrections. Flat boundary order is output major, then input.
    """
    coefficients = np.zeros((base.n + 1, len(base.signs)))
    coefficients.ravel()[base.slots] = row.take(base.terms)
    energies = coefficients @ base.signs
    direct, fields = energies[0], energies[1:]
    bonds = row[2 * base.n + 5:-6]
    m, t = np.tanh(fields), np.tanh(bonds)
    left, right = base.endpoints
    edge = 1. + t[:, None] * m.take(left, 0) * m.take(right, 0)
    i, j, u, v, w = base.paths
    cov = ((t[i] * t[j])[:, None] * m.take(u, 0) * m.take(w, 0)
           * (1. - m.take(v, 0)**2))
    adjacent = 1. + cov / (edge.take(i, 0) * edge.take(j, 0))
    prod = np.multiply.reduce
    loops = np.multiply.reduceat(t[base.cycle_edges], base.cycle_starts)
    mass = np.exp(direct) * prod(np.cosh(fields)) * (2.0**base.n * prod(np.cosh(bonds)))
    mass *= prod(edge) * prod(adjacent) * (1. + loops.sum())
    return mass, m, t


def _columns(embeddings, m, t, mask):
    """Yield selected sums over occurrences. A missing shape contributes zero."""
    paths, stars, triangles = embeddings
    if mask & 0b111 and paths:
        i, j, k, a, b, c, d = paths
        common = (t[i] * t[j] * t[k])[:, None] * m.take(a, 0) * m.take(d, 0)
        if mask & 1:
            yield 0, common.sum(axis=0)
        if mask & 6:
            x, y = m.take(b, 0)**2, m.take(c, 0)**2
            if mask & 2:
                yield 1, (common * (x + y)).sum(axis=0)
            if mask & 4:
                yield 2, (common * (x * y)).sum(axis=0)
    if mask & (3 << 3) and stars:
        i, j, k, a, b, c, d = stars
        center = m.take(a, 0)
        common = ((t[i] * t[j] * t[k])[:, None] * center
                  * m.take(b, 0) * m.take(c, 0) * m.take(d, 0))
        if mask & (1 << 3):
            yield 3, common.sum(axis=0)
        if mask & (1 << 4):
            yield 4, (common * center**2).sum(axis=0)
    if mask & (15 << 5) and triangles:
        i, j, k, a, b, c = triangles
        common = (t[i] * t[j] * t[k])[:, None]
        if mask & (1 << 5):
            yield 5, common.sum()  # Same value at all 64 boundary pairs.
        if mask & (14 << 5):
            x, y, z = m.take(a, 0)**2, m.take(b, 0)**2, m.take(c, 0)**2
            if mask & (1 << 6):
                yield 6, (common * (x + y + z)).sum(axis=0)
            if mask & (1 << 7):
                yield 7, (common * (x * y + y * z + z * x)).sum(axis=0)
            if mask & (1 << 8):
                yield 8, (common * (x * y * z)).sum(axis=0)


@dataclass(frozen=True, slots=True, eq=False)
class _Formation(prior._Plan):
    base: product._Product
    embeddings: tuple[tuple[np.ndarray, ...], ...]
    terms: tuple[int, ...]
    weights: tuple[float, ...]
    mask: int

    @property
    def numeric_bytes(self):
        """NumPy plan payload only. Serialized model and workspace are separate."""
        return self.base.numeric_bytes + sum(a.nbytes for group in self.embeddings for a in group)

    def _row(self, row):
        row = prior._vector(row, self.width)
        k = self.n + 3
        if np.any(np.abs(row[:k]) > .6) or np.any(np.abs(row[k:]) > .5):
            raise ValueError("field or coupling outside C367 bounds")
        return row

    def design(self, row):
        """Uncorrected log mass (8, 8) and all nine features (8, 8, 9)."""
        with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
            mass, m, t = _product_mass(self.base, self._row(row))
            columns = np.zeros((64, len(TERM_NAMES)))
            for index, values in _columns(self.embeddings, m, t, _ALL):
                columns[:, index] = values
            kernel = np.log(mass.reshape(8, 8))
        if not np.isfinite(kernel).all() or not np.isfinite(columns).all():
            raise FloatingPointError("invalid operator design")
        return kernel, columns.reshape(8, 8, -1)

    def _mass(self, row):
        mass, m, t = _product_mass(self.base, row)
        if self.mask:
            delta = np.zeros(64)
            for index, values in _columns(self.embeddings, m, t, self.mask):
                delta += self.weights[self.terms.index(index)] * values
            # At most n+8 paths, two stars and one triangle on these cores.
            # |delta| <= 8 * .463**3 * (4 * 32 + 2 * 2 + 8) < 112.
            mass *= np.exp(delta)
        return mass.reshape(8, 8)

    def log_kernel(self, row):
        """Corrected transfer before summing over the incoming states."""
        with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
            kernel = np.log(self._mass(self._row(row)))
        if not np.isfinite(kernel).all():
            raise FloatingPointError("invalid corrected log kernel")
        return kernel

    def _evaluate(self, row, q):
        return np.log(self._mass(row) @ np.exp(q))


def compile_formation(n, edges, terms, weights):
    """Build a structural plan with a frozen, strictly ordered sparse support."""
    if (type(terms) is not tuple or type(weights) is not tuple or len(terms) != len(weights)
            or any(isinstance(i, (bool, np.bool_)) or not isinstance(i, (int, np.integer))
                   or not 0 <= i < len(TERM_NAMES) for i in terms)
            or any(i >= j for i, j in zip(terms, terms[1:]))):
        raise ValueError("expected increasing term indices and aligned weight tuples")
    if any(isinstance(w, (bool, np.bool_))
           or not isinstance(w, (int, float, np.integer, np.floating))
           or not -8 <= w <= 8 for w in weights):
        raise ValueError("expected finite real weights in [-8, 8]")
    terms = tuple(map(int, terms))
    weights = tuple(map(float, weights))
    base = product.compile_plan("product", n, edges)
    return _Formation(base.n, base.width, base, _embeddings(base), terms, weights,
                      sum(1 << i for i in terms))
