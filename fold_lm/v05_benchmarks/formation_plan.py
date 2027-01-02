"""V5-B observation plans based on the visible layout and prior alone."""
from __future__ import annotations

import numpy as np


def plans(layout, baseline):
    """Choose same-row representatives without changing rectangle exposure.

    Bits 0..7 follow singleton positions in the supplied probe order. Ties
    prefer fewer changes and then the lowest mask, independent of symbol IDs.
    """
    probes = np.asarray(baseline)
    if (layout.prior.shape != (32, 32) or probes.shape != (20, 2) or probes.dtype != np.int64
            or (probes < 0).any() or (probes >= 32).any()):
        raise ValueError("expected a 32-symbol layout and 20 int64 coordinate pairs")
    # Layout uses canonical row-major order within each hidden rectangle.
    index = np.full((32, 32), -1, dtype=np.int64)
    index[layout.index] = np.arange(64).reshape(16, 4)
    positions = index[tuple(probes.T)]
    if (positions < 0).any() or len(np.unique(positions)) != 20:
        raise ValueError("expected distinct hidden probes")
    blocks, corners = np.divmod(positions, 4)
    count = np.bincount(blocks, minlength=16)
    if np.bincount(count, minlength=4).tolist() != [4, 8, 0, 4]:
        raise ValueError("expected four untouched, eight single and four triple rectangles")

    singles = np.flatnonzero(count[blocks] == 1)
    masks = np.arange(256, dtype=np.int64)
    change = (masks[:, None] >> np.arange(8)) & 1
    option = corners[singles] ^ change
    proposed = layout.base[blocks[singles], option]
    # Any three corners cover both outputs, each supported by one rectangle.
    fixed = layout.base[count == 3, :2].reshape(-1)
    targets = layout.base[count == 0].reshape(-1)
    support = (proposed[:, :, None] == targets).sum(axis=1)
    support += (fixed[:, None] == targets).sum(axis=0)
    covered = (support >= 1).sum(axis=1)
    repeated = (support >= 2).sum(axis=1)
    edits = change.sum(axis=1)

    def select(primary, secondary):
        winner = np.lexsort((masks, edits, -secondary, -primary))[0]
        chosen = probes.copy()
        chosen[singles] = layout.coords[blocks[singles], option[winner]]
        return chosen

    return dict(original=probes.copy(), coverage=select(covered, repeated), repeat=select(repeated, covered))
