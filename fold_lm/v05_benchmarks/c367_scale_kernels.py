"""V5-B C367 single-row CPU operators on the bounded Ising scale family.

Inputs, hidden spins and outputs have consecutive labels in that order.
All assignments use binary order, 0 = -1. Only structural plans persist.
The fixed correction is hand-designed and has no fitted coefficients.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, product

import numpy as np

from . import c364_factor_graph as graph


ARMS = ("enumerate", "cutset", "min_fill", "isolated", "fixed")
_Edges = tuple[tuple[int, int], ...]


@dataclass(frozen=True, slots=True)
class _Core:
    roots: tuple[int, ...]
    # Hidden labels minus four. Edges index the hidden coupling slice.
    postorder: tuple[tuple[int, int, int], ...]
    cycles: tuple[tuple[int, ...], ...]


def _forest(n: int, hidden: _Edges) -> _Core:
    """Remove 3. Record child messages and every nonempty even subgraph."""
    adjacent = [[] for _ in range(n - 1)]
    for edge, (u, v) in enumerate(hidden):
        adjacent[v - 4].append((u, edge))
        if u != 3:
            adjacent[u - 4].append((v, edge))

    roots, order, cycles = [], [], []
    seen = set()
    for root in range(4, n + 3):
        if root in seen:
            continue
        roots.append(root - 4)
        seen.add(root)
        stack = [(root, None, frozenset())]
        paths = []
        while stack:
            u, parent, path = stack.pop()
            for v, edge in adjacent[u - 4]:
                if v == parent:
                    continue
                if v == 3:
                    paths.append(path | {edge})
                elif v in seen:
                    raise ValueError("removing hidden spin 3 must leave a forest")
                else:
                    seen.add(v)
                    order.append((v - 4, u - 4, edge))
                    stack.append((v, u, path | {edge}))
        if not paths:
            raise ValueError("disconnected hidden graph")
        # At most three edges meet 3, so a nonempty even subset takes two.
        # Their other endpoints must be joined by the unique tree path.
        cycles.extend(tuple(sorted(a ^ b)) for a, b in combinations(paths, 2))

    degrees = sorted(sum(v in e for e in hidden) for v in range(3, n + 3))
    lengths = sorted(map(len, cycles))
    if not ((degrees == [2] * n and lengths == [n])
            or (degrees == [1] + [2] * (n - 2) + [3] and lengths == [3])
            or (degrees == [2] * (n - 2) + [3, 3] and lengths == [3, n - 1, n])):
        raise ValueError("expected ring, triangle with tail or ring with one short chord")
    return _Core(tuple(roots), tuple(reversed(order)), tuple(cycles))


def _layout(n, edges) -> tuple[_Edges, _Core]:
    try:
        pairs = tuple(tuple(e) for e in edges)
    except TypeError as exc:
        raise ValueError("expected an ordered sequence of edges") from exc
    if (len(pairs) not in (2 * n + 8, 2 * n + 9) or any(len(e) != 2 for e in pairs)
            or any(isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, np.integer))
                   for e in pairs for v in e)):
        raise ValueError("expected pairs of integer vertices")
    pairs = tuple((int(u), int(v)) for u, v in pairs)
    hidden = pairs[2 + n:-6]
    if (pairs[:2] != ((0, 1), (1, 2)) or len(set(pairs)) != len(pairs)
            or any(u not in range(3) or v != i for i, (u, v) in enumerate(pairs[2:2 + n], 3))
            or any(not 3 <= u < v < n + 3 for u, v in hidden)
            or hidden != tuple(sorted(hidden))
            or any(not 0 <= u < n + 3 or v != n + 3 + i // 2
                   for i, (u, v) in enumerate(pairs[-6:]))):
        raise ValueError("invalid C367 edge layout")
    return pairs, _forest(n, hidden)


def _vector(value, length: int) -> np.ndarray:
    raw = np.asarray(value)
    if raw.shape != (length,) or raw.dtype.kind not in "iuf":
        raise ValueError(f"expected a real vector of length {length}")
    result = np.asarray(raw, dtype=np.float64)
    if not np.isfinite(result).all():
        raise ValueError("nonfinite kernel input")
    return result


@dataclass(frozen=True, slots=True, eq=False)
class _Plan:
    n: int
    width: int

    @property
    def numeric_bytes(self) -> int:
        """Persistent NumPy payload, excluding Python metadata and workspace."""
        return 0

    def apply(self, row, incoming) -> np.ndarray:
        """Return all eight unnormalized log weights without mutating inputs."""
        row = _vector(row, self.width)
        q = _vector(incoming, 8)
        k = self.n + 3
        if np.any(np.abs(row[:k]) > .6) or np.any(np.abs(row[k:]) > .5):
            raise ValueError("field or coupling outside C367 bounds")
        shift = q.max()
        # Opposite finite float64 extremes can subtract to -inf. These
        # terms have zero representable relative mass even after transfer.
        with np.errstate(over="ignore"):
            centered = q - shift
        with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
            result = self._evaluate(row, centered) + shift
        if result.shape != (8,) or not np.isfinite(result).all():
            raise FloatingPointError("invalid output table")
        return result

    def _evaluate(self, row, q):
        raise NotImplementedError


@dataclass(frozen=True, slots=True, eq=False)
class _MinFill(_Plan):
    schedule: graph._Schedule

    def _evaluate(self, row, q):
        spin = np.array([-1., 1.])
        fields = row[:self.n + 3, None, None] * spin
        pairs = row[self.n + 3:, None, None, None] * (spin[:, None] * spin)
        return graph._execute(self.schedule, (*fields, *pairs, q.reshape(1, 2, 2, 2)), 1)[0]


@dataclass(frozen=True, slots=True, eq=False)
class _Enumerate(_Plan):
    signs: np.ndarray

    @property
    def numeric_bytes(self):
        return self.signs.nbytes

    def _evaluate(self, row, q):
        # Last six rows omit output spins, applied two contacts at a time.
        inside = row[:-6] @ self.signs[:-6]
        fields = np.einsum("ij,ijk->ik", row[-6:].reshape(3, 2), self.signs[-6:].reshape(3, 2, -1))
        ports = self.signs[:3, ::2**self.n].T
        energy = ports @ fields
        energy += inside
        np.exp(energy, out=energy)
        return np.log(energy.reshape(8, 8, -1).sum(axis=2) @ np.exp(q))


@dataclass(frozen=True, slots=True, eq=False)
class _Conditioned(_Plan):
    # First six fixed axes are output and input. Cutset also fixes spin 3.
    direct: tuple[int, ...]
    signs: np.ndarray
    links: np.ndarray
    contacts: tuple[tuple[int, int, int], ...]

    @property
    def numeric_bytes(self):
        return self.signs.nbytes + self.links.nbytes

    def _fields(self, row):
        direct = row[self.direct,] @ self.signs[:len(self.direct)]
        # The free variables form a suffix of both the hidden unary block
        # and the n input links following the two input-input couplings.
        k = self.n + 3
        end = k + 2 + self.n
        free = len(self.links)
        fields = row[k - free:k, None] + self.links * row[end - free:end, None]
        for index, target, sign in self.contacts:
            fields[target] += row[index] * self.signs[sign]
        return direct, fields


@dataclass(frozen=True, slots=True, eq=False)
class _Cutset(_Conditioned):
    core: _Core

    def _evaluate(self, row, q):
        # Each intermediate is a sum over a subtree. Absolute energy is
        # at most 44.7 and there are at most 2**24 hidden assignments.
        direct, fields = self._fields(row)
        positive = np.exp(fields)
        weights = np.stack((1. / positive, positive), axis=1)
        bonds = np.exp(row[2 * self.n + 5:-6, None, None] * np.array([[1., -1.], [-1., 1.]]))
        for child, parent, edge in self.core.postorder:
            weights[parent] *= bonds[edge] @ weights[child]
        mass = np.exp(direct)
        for root in self.core.roots:
            mass *= weights[root, 0] + weights[root, 1]
        return np.log(mass.reshape(8, 8, 2).sum(axis=2) @ np.exp(q))


@dataclass(frozen=True, slots=True, eq=False)
class _Local(_Conditioned):
    left: tuple[int, ...]
    right: tuple[int, ...]
    paths: tuple[tuple[int, ...], ...]
    cycles: tuple[tuple[int, ...], ...]

    def _evaluate(self, row, q):
        direct, fields = self._fields(row)
        couplings = row[2 * self.n + 5:-6, None]
        m, t = np.tanh(fields), np.tanh(couplings)
        delta = t * m[self.left, :] * m[self.right, :]
        log_k = (direct + np.log(2. * np.cosh(fields)).sum(axis=0)
                 + np.log(np.cosh(couplings)).sum() + np.log1p(delta).sum(axis=0))
        if self.paths:
            i, j, u, v, w = self.paths
            a = 1. + delta
            cov = t[i, :] * t[j, :] * m[u, :] * m[w, :] * (1. - m[v, :]**2)
            log_k += np.log1p(cov / (a[i, :] * a[j, :])).sum(axis=0)
            # The zero-field expansion shifts every entry equally, including
            # away from zero field. No variance weighting or fitted scale.
            log_k += np.log1p(sum(t[cycle, 0].prod() for cycle in self.cycles))
        return np.logaddexp.reduce(log_k.reshape(8, 8) + q, axis=1)


def _readonly(array):
    array.flags.writeable = False
    return array


def _condition(n: int, pairs: _Edges, cut: bool):
    """Store only the signs needed to form each effective field."""
    k = n + 3
    labels = (k, k + 1, k + 2, 0, 1, 2) + ((3,) if cut else ())
    spins = np.array(list(product((-1., 1.), repeat=len(labels)))).T
    fixed = dict(zip(labels, spins, strict=True))
    start = 4 if cut else 3
    direct = list(range(start))
    signs = [fixed[v] for v in direct]
    contacts = []
    for index, (u, v) in enumerate(pairs, k):
        if u in fixed and v in fixed:
            direct.append(index)
            signs.append(fixed[u] * fixed[v])
        elif u in fixed and u < 3:
            # One incoming link for every free hidden variable, in order.
            continue
        elif u in fixed or v in fixed:
            target, source = (v, u) if u in fixed else (u, v)
            contacts.append((index, target - start, source))
    links = np.stack([fixed[u] for u, _ in pairs[2 + int(cut):2 + n]])
    indexed = tuple((i, v, len(signs) + labels.index(s)) for i, v, s in contacts)
    return tuple(direct), _readonly(np.vstack((*signs, spins))), _readonly(links), indexed


def compile_plan(arm: str, n: int, edges: _Edges) -> _Plan:
    """Compile an independent structural plan. No shared schedule cache."""
    if type(arm) is not str or arm not in ARMS:
        raise ValueError("unknown C367 arm")
    if not isinstance(n, (int, np.integer)) or n not in (5, 8, 12, 16, 24):
        raise ValueError("unsupported hidden size")
    n = int(n)
    if arm == "enumerate" and n > 8:
        raise ValueError("exhaustive enumeration is limited to five or eight hidden variables")
    pairs, core = _layout(n, edges)
    k = n + 3
    width = k + len(pairs)
    if arm == "min_fill":
        internal = tuple(range(k))
        scopes = tuple((v,) for v in internal) + pairs + ((0, 1, 2),)
        schedule = graph._compile_schedule.__wrapped__(internal, (k, k + 1, k + 2), scopes)
        return _MinFill(n, width, schedule)
    if arm == "enumerate":
        spins = np.array(list(product((-1., 1.), repeat=k))).T
        signs = np.stack((*spins, *(spins[u] * spins[v] for u, v in pairs[:-6]),
                          *(spins[u] for u, _ in pairs[-6:])))
        return _Enumerate(n, width, _readonly(signs))
    args = _condition(n, pairs, arm == "cutset")
    if arm == "cutset":
        return _Cutset(n, width, *args, core)
    hidden = tuple((u - 3, v - 3) for u, v in pairs[n + 2:-6])
    left, right = zip(*hidden, strict=True)
    if arm == "isolated":
        return _Local(n, width, *args, left, right, (), ())
    neighbors = [[] for _ in range(n)]
    for i, (u, v) in enumerate(hidden):
        neighbors[u].append((i, v))
        neighbors[v].append((i, u))
    paths = [(i, j, u, v, w) for v, incident in enumerate(neighbors)
             for (i, u), (j, w) in combinations(incident, 2)]
    return _Local(n, width, *args, left, right, tuple(zip(*paths, strict=True)), core.cycles)
