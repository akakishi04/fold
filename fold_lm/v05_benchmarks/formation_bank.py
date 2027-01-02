"""V5-B form an ephemeral table state by adding learned writes at symbol addresses."""
from __future__ import annotations

import torch
from torch import nn

from .unseen_core import WIDTH, ROUTED, LearnedCoreConfig

N, ROLES, DIM = 32, 4, 8


def validate(x, fields):
    if (not isinstance(x, torch.Tensor) or x.dtype != torch.long or x.ndim != 3
            or x.device.type != "cpu" or x.shape[2] != fields or not x.numel()
            or x.shape[1] > 64 or (x < 0).any() or (x[..., :4] >= N).any()
            or (fields == 5 and (x[..., 4] > 1).any())):
        raise ValueError("expected bounded symbol records on CPU")


class Bank(nn.Module):
    """A single call is a single scope. Each batch member owns its own state."""
    def __init__(self, kind, pooled=True):
        super().__init__()
        if kind not in ROUTED or type(pooled) is not bool:
            raise ValueError("unknown core or pooling option")
        self.kind = kind
        self.pooled = pooled
        self.register_buffer("offset", torch.tensor([0, N, 2*N, 2*N]))
        self.register_buffer("role", 2*torch.arange(ROLES))
        self.write = nn.Embedding(2*ROLES, DIM)
        self.read = nn.Linear(ROLES*DIM, WIDTH)
        self.flag = nn.Embedding(2, WIDTH)
        self.norm = nn.LayerNorm(WIDTH)
        self.classifier = nn.Sequential(nn.LayerNorm(WIDTH), nn.Linear(WIDTH, 2))
        self.core = ROUTED[kind](LearnedCoreConfig(width=WIDTH, slots=1, modules=2, hidden_mult=2))

    def addressed(self, events):
        validate(events, 5)
        b = len(events)
        address = (events[..., :4]+self.offset).reshape(b, -1, 1)
        message = self.write(self.role+events[..., 4:5]).reshape(b, -1, DIM)
        bank = message.new_zeros((b, 3*N, DIM))
        return bank.scatter_add(1, address.expand_as(message), message)

    def gather(self, bank, records):
        b, n = records.shape[:2]
        address = (records[..., :4]+self.offset).reshape(b, -1, 1)
        values = bank.gather(1, address.expand(-1, -1, DIM))
        return self.read(values.reshape(b, n, ROLES*DIM))

    def form(self, events):
        bank = self.addressed(events)
        b, n = events.shape[:2]
        if not self.pooled:
            return bank, bank.new_zeros((b, WIDTH))
        x = self.gather(bank, events)+self.flag(events[..., 4])
        working = self.core.initial_working_state(b*n)
        state = self.core(working, x.reshape(b*n, 1, WIDTH), route_index=0)
        return bank, self.norm(state.reshape(b, n, WIDTH).mean(1))

    def answer(self, state, queries):
        bank, summary = state
        validate(queries, 4)
        b, n = queries.shape[:2]
        if bank.shape != (b, 3*N, DIM) or summary.shape != (b, WIDTH):
            raise ValueError("state batch mismatch")
        x = self.gather(bank, queries)
        old = summary[:, None, :].expand(b, n, WIDTH)
        out = self.core(old.reshape(b*n, 1, WIDTH), x.reshape(b*n, 1, WIDTH), route_index=1)
        return self.classifier(out.reshape(b, n, WIDTH))

    def forward(self, events, queries):
        return self.answer(self.form(events), queries)

    def costs(self, n=20, queries=44):
        inner = (4*WIDTH*WIDTH*2 if self.kind == "fold"
                 else self.core.stats().active_linear_macs_per_slot_step)
        unit = inner+self.read.weight.numel()
        return dict(params=sum(p.numel() for p in self.parameters()),
                    mac_form=n*unit if self.pooled else 0,
                    mac_answer=queries*(unit+self.classifier[-1].weight.numel()),
                    adds=n*ROLES*DIM, state_bytes=4*(3*N*DIM+WIDTH))
