"""Infer the scope of an exception using only past corrections to a proposal."""
from __future__ import annotations

import numpy as np

from .revision_table import Belief
from .selective_identity import _blocks

CANDIDATES = ("fixed", "row", "column", "diagonal", "grouped")
ARMS = ("memory", *CANDIDATES, "adaptive")


class Layout:
    """Canonical rectangle coordinates constructed from initially visible cells."""
    def __init__(self, observed, proposal):
        start = Belief(observed, proposal, "point")
        self.initial = start.facts.copy()
        self.prior = start.table.copy()
        self.coords = np.array([[(i, j) for i in rows for j in cols]
                                for rows, cols, _ in _blocks(self.initial)], dtype=np.int64)
        self.index = tuple(self.coords.transpose(2, 0, 1))
        self.base = self.prior[self.index]
        self.alt = self.base[:, [1, 0, 3, 2]]
        # Relation codes: self, same row, same column, opposite corners.
        self.relation = np.bitwise_xor.outer(np.arange(4), np.arange(4))

    def encode(self, facts):
        f = np.asarray(facts)
        known = self.initial >= 0
        if (f.shape != self.initial.shape or f.dtype.kind != "i"
                or not np.array_equal(f[known], self.initial[known])):
            raise ValueError("retain all initial facts")
        y = f[self.index]
        if not ((y == -1) | (y == self.base) | (y == self.alt)).all():
            raise ValueError("expected an observed label or the other candidate")
        return np.where(y < 0, -1, (y == self.alt).astype(np.int64))

    def decode(self, facts, bits):
        bits = np.asarray(bits)
        if (bits.shape != self.base.shape or bits.dtype.kind not in "ib"
                or (bits < -1).any() or (bits > 1).any()):
            raise ValueError("invalid predictions")
        out = self.prior.copy()
        out[self.index] = np.where(bits < 0, -1, np.where(bits == 1, self.alt, self.base))
        out[facts >= 0] = facts[facts >= 0]
        return out

    def votes(self, evidence):
        """Each prediction uses *other* cells only, including during calibration."""
        result = [np.zeros_like(evidence, dtype=bool)]
        for code in (1, 2, 3, 4):
            mask = self.relation != 0 if code == 4 else self.relation == code
            x = np.where(mask, evidence[:, None, :], -1)
            result.append((x == 1).any(axis=2) & ~(x == 0).any(axis=2))
        return np.stack(result)

    def propose(self, facts):
        e = self.encode(facts)
        predictions = self.votes(e)
        known = e >= 0
        # Each new fact is scored as if it alone were hidden. Break ties by
        # fewer spoiled correct predictions, then the declared candidate order.
        errors = ((predictions != e) & known).sum(axis=(1, 2)).tolist()
        damage = (predictions & (e == 0)).sum(axis=(1, 2)).tolist()
        best = min(range(len(CANDIDATES)), key=lambda k: (errors[k], damage[k], k))
        out = dict(memory=facts.copy())
        for mode, bits in zip(CANDIDATES, predictions, strict=True):
            out[mode] = self.decode(facts, bits)
        chosen = CANDIDATES[best]
        out["adaptive"] = out[chosen].copy()
        return out, dict(chosen=chosen, errors=errors, damage=damage)
