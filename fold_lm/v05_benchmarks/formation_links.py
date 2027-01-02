"""V5-B exact pair and read tokens from bounded event and query records."""
from __future__ import annotations

import torch


def _cpu(x, dtype):
    return (isinstance(x, torch.Tensor) and x.device.type == "cpu" and x.layout == torch.strided
            and x.dtype == dtype and x.ndim == 3)


def links(events, queries, holes=None):
    """Encode event pairs in i<j order and reads in query then event order.

    Bits 0..3 compare corresponding row, column, proposed and alternative
    symbols. Optional bit 4 tests both crossed positions in the initial mask.
    Unrelated records receive zero regardless of their observation flags.
    """
    if (not _cpu(events, torch.long) or not _cpu(queries, torch.long)
            or not len(events) or events.shape[1:] != (20, 5)
            or len(queries) != len(events) or not 1 <= queries.shape[1] <= 44
            or queries.shape[2] != 4):
        raise ValueError("expected CPU int64 event and query batches")
    flags = events[:, :, 4]
    records = torch.cat((events[:, :, :4], queries), dim=1)
    if ((records < 0).any() or (records >= 32).any() or (flags < 0).any() or (flags > 1).any()):
        raise ValueError("invalid field or observation flag")

    rows, cols, prior, alt = records.unbind(-1)
    pattern = (rows[:, :, None] == rows[:, None, :20]).long()
    for bit, field in ((2, cols), (4, prior), (8, alt)):
        pattern.add_(field[:, :, None] == field[:, None, :20], alpha=bit)
    if holes is not None:
        if not _cpu(holes, torch.bool) or holes.shape != (len(events), 32, 32):
            raise ValueError("expected a 32 by 32 boolean mask per item")
        flat = holes.flatten(1)
        if not flat.gather(1, 32*rows+cols).all():
            raise ValueError("record outside the initial holes")
        left = 32*rows[:, :, None]+cols[:, None, :20]
        right = 32*rows[:, None, :20]+cols[:, :, None]
        crossed = flat.gather(1, left.flatten(1)) & flat.gather(1, right.flatten(1))
        pattern.add_(crossed.view_as(pattern), alpha=16)

    i, j = torch.triu_indices(20, 20, offset=1, device="cpu")
    pair = pattern[:, i, j]
    read = pattern[:, 20:]
    return (torch.where(pair == 0, 0, 3*pair+flags[:, i]+flags[:, j]),
            torch.where(read == 0, 0, 2*read+flags[:, None, :]))
