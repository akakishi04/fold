"""V5-B recurrent prediction from a stream of observed binary responses."""
from __future__ import annotations

import torch
from torch import nn

from fold_lm.v05.modules import LearnedCoreConfig
from .selective_model import CORES


WIDTH = 12


def _answers(x, ndim):
    if not isinstance(x, torch.Tensor) or x.dtype != torch.int64:
        raise TypeError("expected int64 answers")
    if (x.device.type != "cpu" or x.layout != torch.strided or x.ndim != ndim or not x.numel()
            or (x < 0).any() or (x > 1).any()):
        raise ValueError("expected a nonempty CPU batch of binary answers")


def _state(x):
    if not isinstance(x, torch.Tensor) or x.dtype != torch.float32:
        raise TypeError("expected a float32 state")
    if (x.device.type != "cpu" or x.layout != torch.strided or x.ndim != 3 or not len(x)
            or x.shape[1:] != (1, WIDTH) or not torch.isfinite(x).all()):
        raise ValueError("expected a finite CPU batch with one working slot")


class Predictor(nn.Module):
    """One update per observed answer. No clock or regime input."""

    def __init__(self, kind):
        super().__init__()
        if not isinstance(kind, str) or kind not in CORES:
            raise ValueError("unknown stream core")
        self.kind = kind
        # The same seed pairs the interfaces across differently sized cores.
        self.embedding = nn.Embedding(2, WIDTH)
        self.classifier = nn.Sequential(nn.LayerNorm(WIDTH), nn.Linear(WIDTH, 1))
        self.core = CORES[kind](LearnedCoreConfig(width=WIDTH, slots=1, modules=2, hidden_mult=2))

    def initial(self, n):
        return self.core.initial_working_state(n, device="cpu", dtype=torch.float32)

    def update(self, state, answers):
        _state(state)
        _answers(answers, 1)
        if len(state) != len(answers):
            raise ValueError("one answer required per state")
        first = self.core(state, self.embedding(answers).unsqueeze(1), route_index=0)
        return self.core(first, torch.zeros_like(first), route_index=1)

    def predict(self, state):
        _state(state)
        logits = self.classifier(state[:, 0]).squeeze(-1)
        if not torch.isfinite(logits).all():
            raise ValueError("non-finite stream prediction")
        return logits

    def forward(self, answers):
        """Column j predicts answer j+1 after incorporating answers through j."""
        _answers(answers, 2)
        state = self.initial(len(answers))
        logits = []
        for column in answers.unbind(dim=1):
            state = self.update(state, column)
            logits.append(self.predict(state))
        return torch.stack(logits, dim=1)

    def costs(self):
        """Per sample, count linear MACs separately for an update and a read."""
        if self.kind == "fold":
            # Two projections in each of the shared and selected MLPs.
            macs = 4*WIDTH**2*self.core.config.hidden_mult
        else:
            macs = self.core.stats().active_linear_macs_per_slot_step
        return dict(params=sum(p.numel() for p in self.parameters()), mac_update=2*macs,
                    mac_predict=self.classifier[-1].weight.numel())
