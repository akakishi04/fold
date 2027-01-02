"""Opt-in test of the supplied opposite-corner relation for one verified proposal."""
from __future__ import annotations

import numpy as np


def transfer(view, actual, probe):
    """Reuse the observed change flag at just the opposite corner of the same block."""
    if (not isinstance(actual, np.ndarray) or actual.shape != (16,) or actual.dtype != np.int64
            or (actual < 0).any() or (actual > 1).any()):
        raise ValueError("expected sixteen binary flags")
    out = actual.copy()
    if probe is None:
        return out
    if type(probe) is not int or not 0 <= probe < 16 or not view.bits[probe]:
        raise ValueError("expected a confirmed or contradicted proposal")
    group = slice(probe//4*4, probe//4*4+4)
    xy = view.coords[group]
    matches = np.flatnonzero((xy != view.coords[probe]).all(axis=1))
    if len(matches) != 1:
        raise ValueError("ambiguous opposite corner")
    other = group.start+int(matches[0])
    if view.symbols[other] != view.symbols[probe] or not view.bits[other]:
        raise ValueError("expected paired proposals")
    out[other] = out[probe]
    return out
