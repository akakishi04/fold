"""V5-B local identity induction from a partial Latin table of opaque symbols.

One fixed library of two-step expressions is searched on each visible table.
The method may abstain. A consistent completion is conditional on its identities.
"""
from __future__ import annotations

from itertools import permutations

import numpy as np


# Each expression first combines two symbols then combines the result
# with the remaining one on the left or right.
_EXPRESSIONS = tuple((i, j, k, side) for i, j, k in permutations(range(3)) for side in (0, 1))
_RULES = tuple((left, right) for left in _EXPRESSIONS[:2] for right in _EXPRESSIONS[2:])
_COLUMN = ((0, 1, 2, 0), (0, 2, 1, 0))


def _blocks(a):
    if (a.ndim != 2 or a.shape[0] != a.shape[1] or len(a) not in (8, 16, 32)
            or a.dtype.kind != "i" or (a < -1).any() or (a >= len(a)).any()):
        raise ValueError("expected a signed partial symbol table")
    missing = a == -1
    for axis in (0, 1):
        if not np.all(missing.sum(axis=axis) == 2):
            raise ValueError("expected two unknowns on each axis")
    pairs = {}
    for row, gaps in enumerate(missing):
        pairs.setdefault(tuple(np.flatnonzero(gaps)), []).append(row)
    blocks = []
    for cols, rows in pairs.items():
        if len(rows) != 2:
            raise ValueError("expected disjoint hidden rectangles")
        unseen = [tuple(np.setdiff1d(np.arange(len(a)), line))
                  for line in (a[rows[0]], a[rows[1]], a[:, cols[0]], a[:, cols[1]])]
        if len(unseen[0]) != 2 or len(set(unseen)) != 1:
            raise ValueError("unknown values must form a Latin rectangle")
        blocks.append((rows, list(cols), unseen[0]))
    return blocks


def _compose(table, expression, coordinates):
    i, j, k, side = expression
    first = table[coordinates[i], coordinates[j]]
    other = coordinates[k]
    known = first >= 0
    safe = np.maximum(first, 0)
    out = table[other, safe] if side else table[safe, other]
    return np.where(known, out, -1)


def _compatible(table, rules):
    if not rules:
        return []
    points = np.ogrid[0:len(table), 0:len(table), 0:len(table)]
    terms = {e: _compose(table, e, points) for e in dict.fromkeys(e for pair in rules for e in pair)}
    accepted = []
    for left, right in rules:
        u, v = terms[left], terms[right]
        known = (u >= 0) & (v >= 0)
        if 5*int(known.sum()) >= len(table)**3 and not ((u != v) & known).any():
            accepted.append((left, right))
    return accepted


def _proposals(a, rules):
    """Count contradictions for the two possible labels of each hidden cell.

    Read only observations. Guesses elsewhere cannot reinforce each other.
    """
    x, y = np.nonzero(a < 0)
    points = (x[:, None], y[:, None], np.arange(len(a))[None, :])
    labels = np.array([np.setdiff1d(np.arange(len(a)), a[r]) for r in x])
    bad = np.zeros_like(labels)
    for left, right in rules:
        known = _compose(a, right, points)[:, None, :]
        z = np.arange(len(a))
        lhs = a[z, labels[..., None]] if left[-1] else a[labels[..., None], z]
        bad += ((known >= 0) & (lhs >= 0) & (lhs != known)).sum(axis=2)
    result = np.zeros((len(a), len(a), 2), dtype=np.int64)
    result[x, y] = bad
    return result


def infer(observed, mode="search"):
    """Select a unique orientation in every block, or abstain on the entire table."""
    a = np.asarray(observed)
    blocks = _blocks(a)
    if mode not in ("latin", "column", "search"):
        raise ValueError("unsupported selection rule")
    pool = {"latin": (), "column": (_COLUMN,), "search": _RULES}[mode]
    rules = _compatible(a, pool)
    info = dict(checked=len(pool), rules=[_RULES.index(r) for r in rules],
                blocks=len(blocks), ambiguous=0, conflict=0, verified=False)
    result = a.astype(np.int64, copy=True)
    bad = _proposals(a, rules)
    for rows, cols, labels in blocks:
        costs = [sum(int(bad[r, c, (i+j+offset) % 2])
                     for i, r in enumerate(rows) for j, c in enumerate(cols)) for offset in (0, 1)]
        if min(costs) > 0:
            info["conflict"] += 1
        elif costs[0] == costs[1]:
            info["ambiguous"] += 1
        for i, r in enumerate(rows):
            for j, c in enumerate(cols):
                result[r, c] = labels[(i+j+int(costs[1] < costs[0])) % 2]
    if mode != "latin" and (info["conflict"] or info["ambiguous"] or not rules):
        return None, info
    if _compatible(result, rules) != rules:
        return None, info
    info["verified"] = True
    return result, info
