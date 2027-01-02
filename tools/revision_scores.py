"""V5-B independent two-register replay and revision outcome counts."""
from __future__ import annotations

import numpy as np


def _integers(x, minimum, upper=None):
    a = np.asarray(x)
    if (a.dtype.kind not in "iu" or np.any(a < minimum)
            or (upper is not None and np.any(a >= upper))
            or (a.dtype.kind == "u" and np.any(a > np.iinfo(np.int64).max))):
        raise ValueError("invalid integer symbol or command")
    return a.astype(np.int64, copy=False)


def oracle(table, initial, dest, value):
    """Replay all steps, returning the initial state and every subsequent pair.

    A nonnegative command overwrites the addressed register. A -1 command
    reads the table at the two old values, destination first. A missing input
    or table entry produces -1 in that register until an overwrite restores it.
    """
    table = np.asarray(table)
    if table.ndim != 2 or not table.size or table.shape[0] != table.shape[1]:
        raise ValueError("expected nonempty square table")
    n = len(table)
    table = _integers(table, -1, n)
    initial = _integers(initial, 0, n)
    dest = _integers(dest, 0, 2)
    value = _integers(value, -1, n)
    if (dest.ndim != 2 or not len(dest) or dest.shape[1] > 64
            or dest.shape != value.shape or initial.shape != (len(dest), 2)):
        raise ValueError("expected matching programs and two initial symbols")
    history = np.empty((len(dest), dest.shape[1]+1, 2), dtype=np.int64)
    history[:, 0] = initial
    for step, (slot, cmd) in enumerate(zip(dest.T, value.T, strict=True)):
        a, b = history[:, step].T
        left = slot == 0
        lookup = (cmd == -1) & (a >= 0) & (b >= 0)
        updated = cmd.copy()
        x = np.where(left, a, b)
        y = np.where(left, b, a)
        updated[lookup] = table[x[lookup], y[lookup]]
        history[:, step+1, 0] = np.where(left, updated, a)
        history[:, step+1, 1] = np.where(left, b, updated)
    return history


def score(truth, prior, after):
    """Count individual cells, keeping wrong answers separate from missing ones.

    Include time zero for trajectories. A withdrawn answer was correct before
    the revision and missing afterwards. A damaged answer is now incorrect
    and present. Exactness requires both symbols at every step.
    """
    truth = np.asarray(truth)
    if not truth.size or truth.ndim not in (2, 3):
        raise ValueError("expected a table or batch of two-register histories")
    if truth.ndim == 2 and truth.shape[0] != truth.shape[1]:
        raise ValueError("expected a square table")
    if truth.ndim == 3 and (truth.shape[2] != 2 or truth.shape[1] > 65):
        raise ValueError("invalid history shape")
    n = len(truth) if truth.ndim == 2 else None
    truth = _integers(truth, 0, n)
    prior = _integers(prior, -1, n)
    after = _integers(after, -1, n)
    if prior.shape != truth.shape or after.shape != truth.shape:
        raise ValueError("mismatched revision shapes")
    was = prior == truth
    now = after == truth
    missing = after == -1
    wrong = ~now & ~missing
    result = dict(total=int(truth.size), before_wrong=int((~was & (prior >= 0)).sum()),
                  before_missing=int((prior == -1).sum()), wrong=int(wrong.sum()),
                  missing=int(missing.sum()), right=int(now.sum()), recovered=int((~was & now).sum()),
                  damaged=int((was & wrong).sum()), withdrawn=int((was & missing).sum()))
    if truth.ndim == 3:
        before_exact = was.all(axis=(1, 2))
        exact = now.all(axis=(1, 2))
        result.update(sequences=len(truth), exact=int(exact.sum()),
                      final=int(now[:, -1].all(axis=1).sum()), before_exact=int(before_exact.sum()),
                      lost_exact=int((before_exact & ~exact).sum()),
                      gained_exact=int((~before_exact & exact).sum()))
    return result
