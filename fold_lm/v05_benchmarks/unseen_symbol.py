"""Predict across rectangles only through equal proposed output symbols."""
from __future__ import annotations

import numpy as np

ARMS = ("memory", "fixed", "diagonal", "linked", "guarded")


def units(layout, evidence):
    """Collapse duplicate reports from the same diagonal to one source."""
    e = np.asarray(evidence)
    if e.shape != layout.base.shape or e.dtype.kind != "i" or (e < -1).any() or (e > 1).any():
        raise ValueError("invalid evidence flags")
    values = e[:, [0, 1, 3, 2]].reshape(len(e), 2, 2).transpose(0, 2, 1)
    # Each pair of opposite corners shares one initial prediction.
    return layout.base[:, :2].copy(), (values == 0).any(axis=2), (values == 1).any(axis=2)


def links(layout, evidence):
    """Counts by distinct other rectangle. No hidden labels are used."""
    names, kept, flipped = units(layout, evidence)
    n = len(layout.prior)
    counts = []
    for observed in (kept, flipped):
        total = np.bincount(names[observed], minlength=n)
        counts.append(total[names]-observed)
    same, changed = counts
    gain = int(((changed > 0) & (same == 0) & flipped).sum())
    loss = int(((changed > 0) & (same == 0) & kept).sum())
    conflict = int(((same > 0) & flipped).sum())
    return same, changed, dict(gain=gain, loss=loss, conflicts=conflict)


def propose(layout, facts):
    e = layout.encode(facts)
    same, changed, info = links(layout, e)
    cross = ((changed > 0) & (same == 0))[:, [0, 1, 1, 0]]
    partner = e[:, ::-1]
    diagonal = partner == 1
    linked = np.where(partner == -1, cross, diagonal)
    # Do not project if any given symbol has contradictory observations
    # across rectangles, or no observed correction is replicated elsewhere.
    allow = info["gain"] > 0 and info["loss"] == 0 and info["conflicts"] == 0
    decode = layout.decode
    out = dict(memory=facts.copy(), fixed=decode(facts, np.zeros_like(e)),
               diagonal=decode(facts, diagonal), linked=decode(facts, linked),
               guarded=decode(facts, linked if allow else diagonal))
    return out, dict(**info, allow=allow)
