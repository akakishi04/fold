"""V5-B decision-only propagation through positive three-port transfers.

For a nonnegative incoming vector x with nonzero mass, each choice is a
linear comparison on M @ x. Strict column-wise agreement on ALL comparisons
certifies that no earlier stage can change the four decisions in real
arithmetic. Float64 uses a conservative no-decision band and an independent
full replay for terminal near ties. No probability or log partition is returned.
"""
from __future__ import annotations

import numpy as np

from . import c364_operator_data as reference
from . import c367_scale_kernels as kernels
from . import c371_route_experiment as replay
from .replay_batch import _PORTS


_BAND = 1.e-10
_SPINS = (2.*reference._boundary_bits().T - 1.).copy()
_BONDS = np.array([[1., -1.], [-1., 1.]])
_SPINS.setflags(write=False)
_BONDS.setflags(write=False)


def decision(result):
    return int(result["action"]), tuple(int(x >= .5) for x in result["marginal"])


def transfer(plan, row):
    """C367 cutset before multiplication by the input vector, output by input."""
    if not isinstance(plan, kernels._Cutset):
        raise ValueError("expected C367 cutset")
    row = kernels._vector(row, plan.width)
    if np.any(np.abs(row[:plan.n+3]) > .6) or np.any(np.abs(row[plan.n+3:]) > .5):
        raise ValueError("coupling outside kernel range")
    return _matrix(plan, row)


def _matrix(plan, row):
    direct, fields = plan._fields(row)
    positive = np.exp(fields)
    weights = np.stack((1./positive, positive), axis=1)
    bonds = np.exp(row[2*plan.n+5:-6, None, None] * _BONDS)
    for child, parent, edge in plan.core.postorder:
        weights[parent] *= bonds[edge] @ weights[child]
    mass = np.exp(direct)
    for root in plan.core.roots:
        mass *= weights[root, 0] + weights[root, 1]
    return mass.reshape(8, 8, 2).sum(axis=2)


def _consensus(mass):
    """Accept one or eight columns. The band scales with each column sum."""
    if not np.isfinite(mass).all() or np.any(mass <= 0.):
        raise ValueError("expected positive finite mass")
    winners = mass.argmax(axis=0)
    winner = int(winners[0])
    if not (winners == winner).all():
        return None
    band = _BAND * mass.sum(axis=0)
    gap = mass[winner] - np.partition(mass, -2, axis=0)[-2]
    if np.any(gap <= band):
        return None
    votes = _SPINS @ mass
    ones = (votes > band).all(axis=1)
    if not (ones | (votes < -band).all(axis=1)).all():
        return None
    return winner, tuple(map(int, ones))


def certify(mass):
    matrix = np.asarray(mass, dtype=np.float64)
    if matrix.shape != (8, 8):
        raise ValueError("expected eight basis columns")
    return _consensus(matrix)


def _prepare(case, plan):
    rows = np.asarray(case["features"])
    if (not isinstance(plan, kernels._Cutset) or rows.ndim != 2
            or rows.dtype.kind not in "iuf"):
        raise ValueError("expected real cutset trajectory")
    rows = np.asarray(rows, dtype=np.float64)
    depth = len(rows)
    # Validate even the unread prefix. The development interface takes
    # materialized random-access rows, not a stream with free random reads.
    if (not np.isfinite(rows).all() or np.any(np.abs(rows[:, :plan.n+3]) > .6)
            or np.any(np.abs(rows[:, plan.n+3:]) > .5)):
        raise ValueError("invalid fields or couplings")
    if (not 1 <= depth <= 16 or len(case["permutations"]) != depth-1
            or rows.shape != (depth, plan.width)):
        raise ValueError("invalid trajectory")
    perm = []
    for order in case["permutations"]:
        if (len(order) != 3 or any(isinstance(i, (bool, np.bool_))
                                   or not isinstance(i, (int, np.integer)) for i in order)
                or sorted(order) != [0, 1, 2]):
            raise ValueError("invalid port permutation")
        perm.append(_PORTS[tuple(order)])
    outer = kernels._vector(case["outer"], 8)
    q = kernels._vector(case["incoming"], 8)
    if np.max(np.abs(q)) > .8 or np.max(np.abs(outer)) > 8.:
        raise ValueError("outside bounded development domain")
    return rows, perm, np.exp(outer - outer.max()), np.exp(q - q.max())


def _finish(case, plan, scores, steps):
    result = _consensus(scores[:, None])
    if result is not None:
        return dict(decision=result, steps=steps, fallback=False)
    # If a comparison is numerically ambiguous use C371 tie conventions.
    return dict(decision=decision(replay._trajectory(case, plan)),
                steps=steps+len(case["features"]), fallback=True)


def _prefix(case, plan, truncate):
    rows, perm, outer, vector = _prepare(case, plan)
    start = max(0, len(rows)-2) if truncate else 0
    if start:
        vector = np.ones(8)
    with np.errstate(over="raise", invalid="raise", divide="raise", under="raise"):
        for j in range(start, len(rows)):
            if j > start:
                vector = vector[perm[j-1]]
            vector = _matrix(plan, rows[j]) @ vector
            vector /= vector.max()
        return _finish(case, plan, outer*vector, len(rows)-start)


def forward(case, plan):
    """Full forward control using the same cutset and output contract."""
    return _prefix(case, plan, False)


def tail2(case, plan):
    """Fixed two-stage truncation, using a uniform input for missing prefixes."""
    return _prefix(case, plan, True)


def backward(case, plan):
    """Extend a suffix until its decisions no longer depend on the prefix."""
    rows, perm, outer, vector = _prepare(case, plan)
    depth = len(rows)
    with np.errstate(over="raise", invalid="raise", divide="raise", under="raise"):
        mass = outer[:, None] * _matrix(plan, rows[-1])
        for j in range(depth-1, 0, -1):
            result = certify(mass)
            if result is not None:
                return dict(decision=result, steps=depth-j, fallback=False)
            # The next stage reads q_j[perm[j-1]]; permute the OUTPUT rows
            # of T_{j-1}. Never permute input columns of T_{j-1}.
            prior = _matrix(plan, rows[j-1])
            mass = mass @ prior[perm[j-1]]
            mass /= mass.max()
        return _finish(case, plan, mass @ vector, depth)
