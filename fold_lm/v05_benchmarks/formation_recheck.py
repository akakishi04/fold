"""V5-B one observed response to check provisional changes on untouched cells."""
from __future__ import annotations

import numpy as np


def _check(values, high):
    if (not isinstance(values, np.ndarray) or values.dtype != np.int64 or values.shape != (16,)
            or (values < 0).any() or (values >= high).any()):
        raise ValueError("expected 16 in-range int64 values")


def select(bits, order):
    """Pair a uniform observation with the first proposed change in that order."""
    _check(bits, 2)
    _check(order, 16)
    if len(np.unique(order)) != 16:
        raise ValueError("expected a permutation of the 16 query indices")
    first = int(order[0])
    changed = order[bits[order] == 1]
    return first, int(changed[0]) if changed.size else first


def revise(bits, symbols, idx, observed, scope):
    """Retract speculative flips on contradiction, then retain the direct fact."""
    _check(bits, 2)
    _check(symbols, 32)
    if (type(idx) is not int or not 0 <= idx < 16 or type(observed) is not int
            or observed not in (0, 1) or type(scope) is not str or scope not in ("all", "symbol")):
        raise ValueError("invalid index, response or rollback scope")
    result = bits.copy()
    if bits[idx] == 1 and observed == 0:
        if scope == "all":
            result.fill(0)
        else:
            result[symbols == symbols[idx]] = 0
    result[idx] = observed
    return result
