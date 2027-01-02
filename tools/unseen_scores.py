"""V5-B evaluation of answers restricted to never-observed table cells."""
from __future__ import annotations

import numpy as np


def _table(value, *, complete=False):
    a = np.asarray(value)
    if (a.ndim != 2 or not len(a) or a.shape[0] != a.shape[1] or a.dtype.kind != "i"
            or (a < (0 if complete else -1)).any() or (a >= len(a)).any()):
        raise ValueError("expected a square signed integer table with valid symbols")
    return a


def regions(blocks, facts):
    """Split remaining holes by whether their rectangle has been probed."""
    facts = _table(facts)
    n = len(facts)
    coords = np.asarray(blocks)
    if (n % 2 or coords.shape != (n//2, 4, 2) or coords.dtype.kind != "i"
            or (coords < 0).any() or (coords >= n).any()):
        raise ValueError("invalid hidden block coordinates")
    hidden = np.zeros_like(facts, dtype=bool)
    touched = np.zeros_like(hidden)
    rows_seen, cols_seen = set(), set()
    for block in coords:
        i, j = block.T
        rows, cols = set(i), set(j)
        if (len(rows) != 2 or len(cols) != 2 or len(set(zip(i, j))) != 4
                or rows_seen & rows or cols_seen & cols):
            raise ValueError("expected disjoint 2x2 rectangles with no shared rows or columns")
        rows_seen.update(rows)
        cols_seen.update(cols)
        hidden[i, j] = True
        touched[i, j] = (facts[i, j] >= 0).any()
    missing = facts == -1
    if (missing & ~hidden).any():
        raise ValueError("unobserved cell outside hidden rectangles")
    return dict(all=missing, touched=missing & touched, untouched=missing & ~touched)


def score(truth, prior, prediction, facts, mask):
    """Compare both answer states on exactly the same held-out subset.

    Newly observed facts can disagree with the prior. The updated prediction
    must preserve every direct observation, including those outside the mask.
    """
    truth = _table(truth, complete=True)
    prior, prediction, facts = map(_table, (prior, prediction, facts))
    mask = np.asarray(mask)
    if mask.dtype.kind != "b" or any(a.shape != truth.shape for a in (prior, prediction, facts, mask)):
        raise ValueError("expected aligned tables and a boolean selection")
    known = facts >= 0
    if (mask & known).any():
        raise ValueError("observed cell in held-out score")
    if (truth[known] != facts[known]).any() or (prediction[known] != facts[known]).any():
        raise ValueError("observations must match truth and be retained by the prediction")

    target, before, after = (a[mask] for a in (truth, prior, prediction))
    was = before == target
    correct = after == target
    old_wrong = ~was & (before >= 0)
    wrong = ~correct & (after >= 0)
    missing = after == -1
    return dict(total=int(target.size), right=int(correct.sum()), wrong=int(wrong.sum()),
                missing=int(missing.sum()), prior_right=int(was.sum()), prior_wrong=int(old_wrong.sum()),
                prior_missing=int((before == -1).sum()), recovered=int((old_wrong & correct).sum()),
                damaged=int((was & wrong).sum()), withdrawn=int((was & missing).sum()),
                new_right=int(((before == -1) & correct).sum()), changed=int((before != after).sum()),
                net=int(correct.sum())-int(was.sum()))
