"""V5-B binary relation comparison with two ordered, externally routed inputs."""
from __future__ import annotations

import torch
from torch import nn

from fold_lm.v05.modules import LearnedCoreConfig
from fold_lm.v05_benchmarks.selective_model import CORES as ROUTED


WIDTH = 24
CORES = ("fold", "dense", "shared", "linear")


class Model(nn.Module):
    """Use the same encoder twice and classify the final working state."""
    def __init__(self, core):
        super().__init__()
        if not isinstance(core, str) or core not in CORES:
            raise ValueError("unknown binary relation model")
        self.kind = core
        if core == "linear":
            self.classifier = nn.Linear(16, 2)
        else:
            # Construct both interfaces first so equal seeds match their weights
            # even when the core constructors consume different random draws.
            self.encoder = nn.Linear(8, WIDTH)
            self.classifier = nn.Sequential(nn.LayerNorm(WIDTH), nn.Linear(WIDTH, 2))
            self.core = ROUTED[core](LearnedCoreConfig(width=WIDTH, slots=1, modules=2, hidden_mult=2))

    def forward(self, features):
        if not isinstance(features, torch.Tensor) or features.dtype != torch.float32:
            raise TypeError("expected float32 tensor features")
        if (features.device.type != "cpu" or features.layout != torch.strided
                or features.ndim != 3 or not len(features) or features.shape[1:] != (2, 8)
                or not torch.isfinite(features).all()):
            raise ValueError("expected a finite, nonempty CPU batch of two 8-feature inputs")
        if self.kind == "linear":
            logits = self.classifier(features.flatten(1))
        else:
            state = self.core.initial_working_state(len(features))
            for route in (0, 1):
                context = self.encoder(features[:, route]).unsqueeze(1)
                state = self.core(state, context, route_index=route)
            logits = self.classifier(state[:, 0])
        if not torch.isfinite(logits).all():
            raise ValueError("non-finite classifier output")
        return logits


def stats(model):
    """Active linear MACs per example, excluding biases and elementwise work."""
    if not isinstance(model, Model):
        raise TypeError("expected a binary relation model")
    if model.kind == "linear":
        macs = model.classifier.weight.numel()
    else:
        if model.kind == "fold":
            # Shared and selected MLP, two projections each.
            config = model.core.config
            per_step = 4*config.width**2*config.hidden_mult
        else:
            per_step = model.core.stats().active_linear_macs_per_slot_step
        macs = 2*(model.encoder.weight.numel()+per_step) + model.classifier[-1].weight.numel()
    return dict(params=sum(p.numel() for p in model.parameters()), active_macs=macs)
