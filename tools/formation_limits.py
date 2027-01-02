"""V5-B scorer-only error floors for identical within-table query keys."""
from __future__ import annotations

import numpy as np


def _errors(keys, labels):
    """Allow one optimal binary response per distinct key in this table."""
    counts = {}
    for row, label in zip(keys, labels, strict=True):
        counts.setdefault(row.tobytes(), [0, 0])[int(label)] += 1
    return sum(min(pair) for pair in counts.values())


def limits(events, queries, labels):
    """Count collisions before learning. Only the scorer sees the target bits.

    The bank key preserves integer write multiplicities in exact arithmetic.
    The pair control also sees the geometry of all hidden positions, including
    other queries, so its floor is conditional on that extra information.
    """
    e, q, y = map(np.asarray, (events, queries, labels))
    if (e.shape != (20, 5) or q.shape != (44, 4) or y.shape != (44,)
            or any(a.dtype.kind not in "iu" or (a < 0).any() for a in (e, q, y))
            or (e[:, :4] >= 32).any() or (q >= 32).any() or (e[:, 4] > 1).any() or (y > 1).any()):
        raise ValueError("invalid events, queries or binary labels")
    e, q = (a.astype(np.int64, copy=False) for a in (e, q))

    # Two rows share either both hidden columns or neither.
    hidden = np.zeros((32, 32), dtype=np.int8)
    hidden[e[:, 0], e[:, 1]] = 1
    hidden[q[:, 0], q[:, 1]] = 1
    overlap = hidden @ hidden.T
    if (hidden.sum(axis=0) != 2).any() or (hidden.sum(axis=1) != 2).any() or (overlap == 1).any():
        raise ValueError("expected a partition into sixteen disjoint hidden rectangles")
    same_block = overlap[q[:, :1], e[:, 0]] == 2

    # Reads use separate row/column spaces and a shared output space.
    # Writes retain the source role even at equal output symbols.
    offset = np.array([0, 32, 64, 64])
    bank = np.zeros((96, 8), dtype=np.int64)
    np.add.at(bank, (e[:, :4]+offset, 2*np.arange(4)+e[:, 4:]), 1)
    reads = bank[q+offset]

    matches = (q[:, None, :] == e[None, :, :4]) @ np.array([1, 2, 4, 8])
    local = matches + 16*e[:, 4]
    pair = local + 32*same_block
    return dict(bank_errors=_errors(reads, y), local_errors=_errors(np.sort(local, axis=1), y),
                pair_errors=_errors(np.sort(pair, axis=1), y))
