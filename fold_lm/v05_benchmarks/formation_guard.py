"""V5-B opt-in fallback for rectangles without a single observed cell."""
from __future__ import annotations

import numpy as np

from .unseen_scope import Layout
from .unseen_symbol import propose


def protect(layout, facts, predictions):
    """Use guarded symbol transfer only in the four untouched rectangles."""
    if not isinstance(layout, Layout) or not isinstance(facts, np.ndarray):
        raise ValueError("expected a relation layout and a direct observation table")
    if (not isinstance(predictions, np.ndarray) or predictions.dtype != np.int64
            or predictions.ndim != 2 or not len(predictions) or predictions.shape[1] != 44
            or (predictions < 0).any() or (predictions > 1).any()):
        raise ValueError("expected one or more rows of 44 binary int64 decisions")

    pending = layout.encode(facts) < 0
    counts = (~pending).sum(axis=1)
    if not np.array_equal(np.sort(counts), [0]*4+[1]*8+[3]*4):
        raise ValueError("expected four untouched, eight single and four triple observations")
    # Preserve layout order, including when untouched rectangles are interleaved.
    untouched = np.broadcast_to(counts[:, None] == 0, pending.shape)[pending]
    guarded = propose(layout, facts)[0]["guarded"]
    bits = (guarded[layout.index] != layout.base)[pending]
    result = predictions.copy()
    result[:, untouched] = bits[untouched]
    return result
