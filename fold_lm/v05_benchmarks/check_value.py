"""Features available before the optional observation and a bounded decision rule."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import check_actions as actions
from . import unseen_features, unseen_symbol


@dataclass(frozen=True)
class View:
    coords: np.ndarray
    symbols: np.ndarray
    order: np.ndarray
    bits: np.ndarray
    guarded: np.ndarray
    x: np.ndarray


def view(layout, facts, order):
    """No future cell, condition identifier, seed or truth enters the scorer."""
    evidence = layout.encode(facts)
    empty = (evidence == -1).all(1)
    if not np.array_equal(np.sort((evidence >= 0).sum(1)), [0]*4+[1]*8+[3]*4):
        raise ValueError("unexpected observation profile")
    coords = layout.coords[empty].reshape(16, 2)
    symbols = layout.base[empty].reshape(16)
    same, changed, info = unseen_symbol.links(layout, evidence)
    yes = changed[empty][:, [0, 1, 1, 0]].reshape(16)
    no = same[empty][:, [0, 1, 1, 0]].reshape(16)
    bits = ((yes > 0) & (no == 0)).astype(np.int64)
    actions.select(bits, order)
    allowed = info["gain"] > 0 and info["loss"] == 0 and info["conflicts"] == 0
    guarded = bits.copy() if allowed else np.zeros_like(bits)
    x = np.empty((16, 2, 8), dtype=np.int64)
    x[:, 0] = unseen_features._pairs(layout, evidence)
    x[:, 1, 0] = yes
    x[:, 1, 1] = (symbols[:, None] == symbols[None]) @ bits
    x[:, 1, 2:] = [bits.sum(), len(np.unique(symbols[bits == 1])), int(allowed),
                  (evidence == 1).sum(), info["gain"], info["loss"]+info["conflicts"]]
    return View(coords, symbols, order.copy(), bits, guarded, x)


def bound(v, predictions, passive=False):
    """Do not price an intervention above its maximum number of affected cells."""
    if (predictions.shape != (16, 2) or predictions.dtype.kind != "f"
            or not np.isfinite(predictions).all()):
        raise ValueError("expected a finite pair of values per address")
    cap = np.maximum(0, v.x[:, 1, [2, 1]] - int(not passive))
    return np.clip(predictions, -cap, cap)


def select(v, values, cost, base="linked"):
    """Return (check, passive rollback) actions. At most one may be nonzero."""
    if base not in ("linked", "guarded"):
        raise ValueError("invalid hypothesis source")
    bits = v.bits if base == "linked" else v.guarded
    check, free = bound(v, values[0]), bound(v, values[1], passive=True)
    a = actions.choose(bits, v.order, check, cost)
    b = actions.choose(bits, v.order, free, 0.)
    if a and b:
        ga = check[(a-1) % 16, (a-1)//16]-cost
        gb = free[(b-1) % 16, (b-1)//16]
        return (a, 0) if ga > gb else (0, b)
    return a, b


def blind(bits, symbols, action):
    """Revoke the proposed scope without acquiring a fact."""
    if type(action) is not int or not 0 <= action <= 32 or not actions.legal(bits)[action]:
        raise ValueError("invalid blind rollback")
    result = bits.copy()
    if action:
        if action <= 16:
            result.fill(0)
        else:
            result[symbols == symbols[action-17]] = 0
    return result
