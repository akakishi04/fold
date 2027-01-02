"""Learn a contribution per joint match pattern. No hidden labels are cached."""
from __future__ import annotations

import torch
from torch import nn

from .unseen_core import WIDTH, ROUTED, LearnedCoreConfig


class Relation(nn.Module):
    """Joint match records are formed by formation_links.links.

    Zero is a non-link and has a fixed zero vector. No slot contains a target
    answer. Emit one shared context per table, then one logit pair per query.
    """
    def __init__(self, kind, pooled=True):
        super().__init__()
        if kind not in ROUTED or type(pooled) is not bool:
            raise ValueError("invalid core or pooling")
        self.kind = kind
        self.pooled = pooled
        self.pairs = nn.Embedding(96, WIDTH, padding_idx=0)
        self.reads = nn.Embedding(64, WIDTH, padding_idx=0)
        self.head = nn.Sequential(nn.LayerNorm(WIDTH), nn.Linear(WIDTH, 2))
        self.core = ROUTED[kind](LearnedCoreConfig(width=WIDTH, slots=1, modules=2, hidden_mult=2))

    def form(self, pairs):
        if (pairs.ndim != 2 or pairs.shape[1] != 190 or pairs.dtype != torch.long
                or (pairs < 0).any() or (pairs >= self.pairs.num_embeddings).any()):
            raise ValueError("invalid support links")
        zero = self.core.initial_working_state(len(pairs))
        if not self.pooled:
            return zero
        context = self.pairs(pairs).sum(1, keepdim=True)/4
        return self.core(zero, context, route_index=0)

    def answer(self, state, reads):
        if (reads.ndim != 3 or reads.shape[2] != 20 or not 1 <= reads.shape[1] <= 44
                or reads.dtype != torch.long or (reads < 0).any() or (reads >= 64).any()
                or state.shape != (len(reads), 1, WIDTH)):
            raise ValueError("invalid query links or table state")
        b, q, _ = reads.shape
        context = self.reads(reads).sum(2)/2
        old = state.expand(b, q, WIDTH).reshape(b*q, 1, WIDTH)
        out = self.core(old, context.reshape(b*q, 1, WIDTH), route_index=1)
        return self.head(out.reshape(b, q, WIDTH))

    def forward(self, pairs, reads):
        return self.answer(self.form(pairs), reads)

    def costs(self):
        inner = 4*WIDTH*WIDTH*2 if self.kind == "fold" else self.core.stats().active_linear_macs_per_slot_step
        return dict(params=sum(p.numel() for p in self.parameters()),
                    mac_form=inner if self.pooled else 0, mac_answer=44*(inner+2*WIDTH),
                    state_bytes=4*WIDTH, codes_bytes=8*(190+44*20),
                    adds=WIDTH*((189 if self.pooled else 0)+44*19))
