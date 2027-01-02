"""V5-B all-step rollout conditional on predictions at sixteen untouched cells."""
from __future__ import annotations

import numpy as np

from fold_lm.v05_benchmarks.unseen_scope import Layout
from fold_lm.v05_benchmarks.unseen_symbol import propose
from tools import unseen_rollout


def replay(layout, facts, truth, seed, repeat, variants):
    """Only predictions in the four untouched rectangles vary across arms.

    The fixed arm keeps the prior at those sixteen locations. Every arm uses
    the same guarded completion in the remaining twenty-eight unresolved cells.
    """
    if not isinstance(layout, Layout) or not isinstance(facts, np.ndarray):
        raise ValueError("expected layout and observed table")
    if not isinstance(variants, dict) or "fixed" not in variants:
        raise ValueError("a fixed comparison is required")
    counts = (layout.encode(facts) >= 0).sum(axis=1)
    if (not np.array_equal(np.sort(counts), [0]*4+[1]*8+[3]*4)
            or int(counts.sum()) != 20 or np.count_nonzero(facts < 0) != 44):
        raise ValueError("invalid observation budget or layout")
    empty = counts == 0
    coords = layout.coords[empty].reshape(16, 2)
    ix = tuple(coords.T)
    if (facts[ix] >= 0).any():
        raise ValueError("known value in target set")

    common = propose(layout, facts)[0]["guarded"]
    tables = {}
    for name, bits in variants.items():
        if (not isinstance(name, str) or not name or not isinstance(bits, np.ndarray)
                or bits.dtype != np.int64 or bits.shape != (16,) or (bits < 0).any() or (bits > 1).any()
                or (name == "fixed" and bits.any())):
            raise ValueError("expected sixteen binary int64 flags and a zero fixed arm")
        table = common.copy()
        table[ix] = np.where(bits, layout.alt[empty].ravel(), layout.base[empty].ravel())
        if not np.array_equal(table[facts >= 0], facts[facts >= 0]):
            raise ValueError("a direct observation was overwritten")
        tables[name] = table

    commands = unseen_rollout.commands(seed, repeat, coords)
    reference = np.asarray(truth)
    if reference.shape != facts.shape or not np.array_equal(reference[facts >= 0], facts[facts >= 0]):
        raise ValueError("truth disagrees with observations")
    return unseen_rollout.evaluate(reference, tables, commands)
