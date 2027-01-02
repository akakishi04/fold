"""V5-B choose a single observation by predicted benefit on other cells."""
from __future__ import annotations

import numpy as np

from .formation_recheck import _check, revise, select


def legal(bits):
    """Skip, sixteen global rollback actions, then sixteen symbol rollbacks."""
    _check(bits, 2)
    pending = bits == 1
    return np.concatenate(([True], pending, pending))


def choose(bits, order, values, cost):
    """Return a check only for strictly positive predicted indirect net gain."""
    select(bits, order)  # Validate the provisional decisions and tie order.
    if (not isinstance(values, np.ndarray) or values.shape != (16, 2)
            or values.dtype.kind != "f" or not np.isfinite(values).all()):
        raise ValueError("expected finite predicted gains for each query and scope")
    if (isinstance(cost, (bool, np.bool_)) or not isinstance(cost, (int, float, np.integer, np.floating))
            or not np.isfinite(cost) or cost < 0):
        raise ValueError("expected a nonnegative finite cost")
    candidates = order[bits[order] == 1]
    if not len(candidates):
        return 0
    # Cost is the same for every check. Row-major argmax prefers the first
    # candidate in the supplied order, and then the global scope on a tie.
    row, scope = divmod(int(values[candidates].argmax()), 2)
    idx = int(candidates[row])
    return 1+idx+16*scope if values[idx, scope].item() > cost else 0


def apply(bits, symbols, action, answer):
    """Apply one external response, including non-flip checks in random controls."""
    if type(action) is not int or not 0 <= action <= 32:
        raise ValueError("action must be an integer from 0 through 32")
    if action == 0:
        _check(bits, 2)
        _check(symbols, 32)
        if answer is not None:
            raise ValueError("skip has no observation")
        return bits.copy()
    scope, idx = divmod(action-1, 16)
    return revise(bits, symbols, idx, answer, ("all", "symbol")[scope])


def targets(bits, symbols, labels):
    """Training only. Count corrected minus damaged predictions outside the probe."""
    _check(bits, 2)
    _check(symbols, 32)
    _check(labels, 2)
    delta = bits*(1-2*labels)
    same = symbols[:, None] == symbols[None, :]
    gains = np.column_stack((delta.sum()-delta, same @ delta-delta))
    gains[(bits == 0) | (labels == 1)] = 0
    return gains.astype(np.float32)
