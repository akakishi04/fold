"""V5-B completion of partially observed categorical permutations.

The first table axis is the starting state. Each column is an operation.
All structural comparisons use symbol equality or nested table lookups.
"""
from __future__ import annotations

from itertools import product
import math

import numpy as np


_SIZE = 8


def candidates(observed):
    """Enumerate the 256 completions using only observed symbols.

    Each column has two holes. In column order, bit zero assigns the
    smaller missing label to the first hole. The last bit varies fastest.
    """
    source = np.asarray(observed)
    if (source.shape != (_SIZE, _SIZE) or source.dtype.kind != "i"
            or (source < -1).any() or (source >= _SIZE).any()):
        raise ValueError("expected an 8 by 8 integer table with -1 marking holes")
    holes = source == -1
    if not ((holes.sum(axis=0) == 2).all() and (holes.sum(axis=1) == 2).all()):
        raise ValueError("expected two holes per row and column")
    assignments = np.array(list(product((0, 1), repeat=_SIZE)), dtype=np.int64)
    out = np.repeat(source[None, :, :].astype(np.int64), len(assignments), axis=0)
    for j in range(_SIZE):
        top, bottom = np.flatnonzero(holes[:, j])
        missing = np.setdiff1d(np.arange(_SIZE), source[:, j])
        if len(missing) != 2:
            raise ValueError("observed column repeats a label")
        bit = assignments[:, j]
        out[:, top, j] = missing[bit]
        out[:, bottom, j] = missing[1-bit]
    return out


def _complete(tables):
    a = np.asarray(tables)
    if (a.ndim != 3 or a.shape[1:] != (_SIZE, _SIZE) or not len(a)
            or a.dtype.kind not in "iu" or not (np.sort(a, axis=1) == np.arange(_SIZE)[:, None]).all()):
        raise ValueError("expected a batch of complete column permutations")
    return a.astype(np.int64, copy=False)


def violations(tables):
    """Count row duplicates and failed unordered operation pairs over all starts."""
    a = _complete(tables)
    ordered = np.sort(a, axis=2)
    latin = (ordered[:, :, 1:] == ordered[:, :, :-1]).sum(axis=(1, 2), dtype=np.int64)
    j, k = np.triu_indices(_SIZE, k=1)
    batch = np.arange(len(a))[:, None, None]
    left = a[batch, a[:, :, j], k]
    right = a[batch, a[:, :, k], j]
    commute = (left != right).sum(axis=(1, 2), dtype=np.int64)
    return latin, commute


def choice(tables, losses, scores=None):
    """Minimize violations, maximize summed label score, then take the first index."""
    a, losses = _complete(tables), np.asarray(losses)
    if losses.shape != (len(a),) or losses.dtype.kind not in "iu" or (losses < 0).any():
        raise ValueError("expected a nonnegative integer loss per table")
    best = np.flatnonzero(losses == losses.min())
    if scores is None:
        return int(best[0])
    scores = np.asarray(scores)
    if (scores.shape != (_SIZE, _SIZE, _SIZE) or scores.dtype.kind not in "iuf"
            or not np.isfinite(scores).all()):
        raise ValueError("expected one finite score for every entry and label")
    x, y = np.indices((_SIZE, _SIZE))
    selected = scores[x, y, a[best]]
    totals = [math.fsum(row.flat) for row in selected]
    if not np.isfinite(totals).all():
        raise ValueError("nonfinite table score")
    return int(best[np.argmax(totals)])
