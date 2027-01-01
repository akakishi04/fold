"""Two addressed working values with shared, explicitly routed V5-B updates."""
from __future__ import annotations

import torch
from torch import nn

from fold_lm.v05.baselines import ActiveComputeDenseCore, ParameterMatchedSharedCore
from fold_lm.v05.modules import HighPrecisionFixedRoutingCore, LearnedCoreConfig


CORES = {"fold": HighPrecisionFixedRoutingCore, "dense": ActiveComputeDenseCore,
         "shared": ParameterMatchedSharedCore}
MODES = ("selective", "wipe", "clear", "recode")
WIDTH = 24


def validate(initial, ops, dest, values):
    for x, upper in ((initial, 8), (ops, 3), (dest, 2), (values, 8)):
        if not isinstance(x, torch.Tensor) or x.dtype != torch.long:
            raise TypeError("expected integer tensors with dtype torch.long")
        if x.device.type != "cpu" or x.ndim != 2 or not x.numel() or (x < 0).any() or (x >= upper).any():
            raise ValueError("invalid CPU input")
    if (ops.shape != dest.shape or ops.shape != values.shape or not 1 <= ops.shape[1] <= 64
            or initial.shape != (ops.shape[0], 2)):
        raise ValueError("expected two initial symbols and matching commands")


class Model(nn.Module):
    """A pair of persistent vectors, one active destination per command.

    Both branches are computed per row. The command selects a branch, never
    its result. Only integer reference implementations use subtraction.
    """
    def __init__(self, core: str):
        super().__init__()
        if core not in CORES:
            raise ValueError("unknown V5-B core")
        self.state_embedding = nn.Embedding(8, WIDTH)
        self.candidate = nn.Embedding(8, WIDTH)
        self.source = nn.Linear(WIDTH, WIDTH, bias=False)
        self.decoder = nn.Sequential(nn.LayerNorm(WIDTH), nn.Linear(WIDTH, 8))
        self.core = CORES[core](LearnedCoreConfig(width=WIDTH, slots=1, modules=2, hidden_mult=2))

    def forward(self, initial, ops, dest, values, mode="selective"):
        validate(initial, ops, dest, values)
        if mode not in MODES:
            raise ValueError("unknown selective intervention")
        state = self.state_embedding(initial)
        history = [self.decoder(state)]
        columns = torch.arange(2).view(1, 2)
        batch = torch.arange(len(initial))
        for j in range(ops.shape[1]):
            at = dest[:, j]
            active = (ops[:, j] != 0).view(-1, 1, 1)
            write = (at[:, None] == columns).unsqueeze(-1) & active
            if mode == "wipe":
                state = torch.where(active, 0., state)
            previous = state[batch, at].unsqueeze(1)
            other = state[batch, 1-at].unsqueeze(1)
            zero = torch.zeros_like(previous)
            new = self.core(zero, self.candidate(values[:, j]).unsqueeze(1), route_index=0)
            change = self.core(zero if mode == "clear" else previous, self.source(other), route_index=1)
            value = torch.where((ops[:, j] == 1).view(-1, 1, 1), new, change)
            state = torch.where(write, value, state)
            logits = self.decoder(state)
            history.append(logits)
            if mode == "recode":
                # No teacher forcing. Use the model's own prediction for the next step.
                state = torch.where(write, self.state_embedding(logits.argmax(-1)), state)
        return torch.stack(history, dim=1)
