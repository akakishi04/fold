"""V5-B conditional transfer on a zero-field hidden graph with direct readout.

Only three input interactions are inferred. The removed additive log mass
is unavailable, so no result here can substitute for an unnormalized table.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import c364_operator_data as data
from . import c367_scale_kernels as kernels
from . import replay_batch


_SPIN = (2.*data._boundary_bits()-1.).astype(np.float64)
_PAIR = _SPIN * _SPIN[:, (1, 2, 0)]
_INDEX = {frozenset((i, (i+1) % 3)): i for i in range(3)}
LIMIT = 5
WIDTH = 2*LIMIT-1
FIXED = (1., 0., 0., 0., 0., 1., 1., 1., 1.)


def _bounded(plan, rows):
    rows = np.asarray(rows)
    if (rows.ndim != 2 or not len(rows) or rows.shape[1] != plan.width or rows.dtype.kind not in "iuf"):
        raise ValueError("invalid coefficient rows")
    rows = np.asarray(rows, dtype=np.float64)
    if (not np.isfinite(rows).all() or np.any(rows[:, 3:plan.n+3] != 0.)
            or np.any(np.abs(rows[:, :3]) > .6) or np.any(np.abs(rows[:, plan.n+3:]) > .5)):
        raise ValueError("outside zero-field hidden graph domain")
    return rows


def teacher(plan, rows):
    """Training/diagnostics only. Project the exact hidden log factor onto pairs."""
    masked = _bounded(plan, rows).copy()
    masked[:, :plan.n+5] = 0.
    masked[:, -6:] = 0.
    mass = replay_batch._cutset(plan, masked)[:, 0, :]
    log = np.log(mass)
    answer = (log @ _PAIR)/8
    residual = log - log.mean(axis=1, keepdims=True) - answer @ _PAIR.T
    if not np.isfinite(log).all() or np.max(np.abs(residual)) > 1.e-10:
        raise ValueError("hidden factor outside the even subspace")
    return answer


def fit(features, targets):
    """Fit one set of shared coefficients across all input pairs."""
    if (features.ndim != 3 or features.shape[1:] != (3, WIDTH) or not len(features)
            or targets.shape != features.shape[:2] or not np.isfinite(features).all()
            or not np.isfinite(targets).all()):
        raise ValueError("bad local supervision")
    x, y = features.reshape(-1, WIDTH), targets.ravel()
    scale = np.sqrt((x*x).mean(axis=0)) + 1.e-12
    z = x / scale
    w = np.linalg.solve(z.T @ z / len(z) + 1.e-5*np.eye(WIDTH), z.T @ y / len(z))
    return tuple((w / scale).tolist())


def _paths(n, edges):
    """Compile simple hidden paths, grouped by unordered pair of source ports."""
    ports = [u for u, _ in edges[2:n+2]]
    adj = [[] for _ in ports]
    for k, (left, right) in enumerate(edges[n+2:-6], n):
        u, v = left-3, right-3
        adj[u].append((v, k))
        adj[v].append((u, k))
    terms = []

    def visit(nodes, links):
        u, v = nodes[0], nodes[-1]
        if u < v and ports[u] != ports[v]:
            col = _INDEX[frozenset((ports[u], ports[v]))]*WIDTH
            length = len(links)
            terms.append(((u, *links, v), nodes[1:-1], col+length-1,
                          col+LIMIT+length-2 if length > 1 else -1))
        if len(links) < LIMIT:
            for nxt, link in adj[v]:
                if nxt not in nodes:
                    visit((*nodes, nxt), (*links, link))

    for i in range(n):
        visit((i,), ())
    # Each lookup has its own final slot of ones for padding.
    path = np.full((len(terms), LIMIT+2), -1, dtype=np.intp)
    interior = np.full((len(terms), LIMIT-1), -1, dtype=np.intp)
    pool = np.zeros((2*len(terms), 3*WIDTH))
    for i, (indices, inner, raw, screened) in enumerate(terms):
        path[i, :len(indices)] = indices
        interior[i, :len(inner)] = inner
        pool[i, raw] = 1.
        if screened >= 0:
            pool[len(terms)+i, screened] = 1.
    return path, interior, pool


@dataclass(frozen=True, slots=True, eq=False)
class Plan:
    n: int
    width: int
    layout: tuple
    path: np.ndarray
    interior: np.ndarray
    pool: np.ndarray
    contacts: np.ndarray

    @property
    def numeric_bytes(self):
        return sum(a.nbytes for a in (self.path, self.interior, self.pool, self.contacts))

    def features(self, rows):
        """Aggregate path products, with and without interior attenuation."""
        return self._features(_bounded(self, rows))

    def _features(self, rows):
        count = len(rows)
        t = np.tanh(rows[:, self.n+5:-6])
        ones = np.ones((count, 1))
        links = np.concatenate((t, ones), axis=1)
        damp = np.concatenate((1.-t[:, :self.n]**2, ones), axis=1)
        raw = links[:, self.path].prod(axis=2)
        screened = raw * damp[:, self.interior].prod(axis=2)
        return (np.concatenate((raw, screened), axis=1) @ self.pool).reshape(count, 3, WIDTH)

    def decide(self, case, weights=None, exact=None):
        """Contract a chain. No previous or future task is visible to this call."""
        if weights is not None and exact is not None:
            raise ValueError("expected a single local operator")
        rows = _bounded(self, case["features"])
        if not 1 <= len(rows) <= 16 or len(case["permutations"]) != len(rows)-1:
            raise ValueError("invalid chain")
        if exact is not None and exact.layout != self.layout:
            raise ValueError("mismatched cutset wiring")
        q = kernels._vector(case["incoming"], 8)
        outer = kernels._vector(case["outer"], 8)
        if np.max(np.abs(q)) > .8 or np.max(np.abs(outer)) > 1.:
            raise ValueError("unregistered chain boundary")
        order = np.asarray(case["permutations"])
        if len(rows) > 1:
            if (order.shape != (len(rows)-1, 3) or order.dtype.kind not in "iu"
                    or np.any(order < 0) or np.any(order > 2)):
                raise ValueError("invalid port order")
            perm = replay_batch._PORTS[tuple(order.T)]
            if (perm < 0).any():
                raise ValueError("repeated port")
        with np.errstate(over="raise", invalid="raise", divide="raise", under="raise"):
            unary = rows[:, :3] @ _SPIN.T
            unary += rows[:, self.n+3:self.n+5] @ _PAIR[:, :2].T
            if exact is not None:
                unary += exact.apply(rows) @ _PAIR.T
            elif weights is not None:
                w = kernels._vector(weights, WIDTH)
                unary += (self._features(rows) @ w) @ _PAIR.T
            direct = (rows[:, -6:] @ self.contacts).reshape(len(rows), 8, 8)
            transfer = np.exp(direct + unary[:, None, :])
            x = np.exp(q)
            for step, matrix in enumerate(transfer):
                if step:
                    x = x[perm[step-1]]
                x = matrix @ x
                x /= x.max()
            mass = x * np.exp(outer)
            if not np.isfinite(mass).all() or np.any(mass <= 0):
                raise ValueError("invalid output mass")
            winner = int(mass.argmax())
            signed = mass @ _SPIN
            return [winner, *map(int, signed >= 0.)]


def compile_plan(n, edges):
    if type(n) is not int or n not in (8, 12, 16):
        raise ValueError("unsupported size")
    pairs, _ = kernels._layout(n, edges)
    if any(u >= 3 for u, v in pairs[-6:]):
        raise ValueError("only direct output links are supported")
    contacts = np.array([np.outer(_SPIN[:, v-n-3], _SPIN[:, u]).ravel()
                         for u, v in pairs[-6:]])
    arrays = (*_paths(n, pairs), contacts)
    for a in arrays:
        a.setflags(write=False)
    return Plan(n, n+3+len(pairs), pairs, *arrays)
