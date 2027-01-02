"""V5-B inference within one table. No context or predictions persist between calls."""
from __future__ import annotations

import torch

from .unseen_core import Model, stats


MODES = ("query", "table", "query_unique", "table_shared", "table_unique")


def _validate(model, mode):
    if not isinstance(model, Model) or model.kind not in ("fold", "dense", "shared"):
        raise ValueError("expected a two-route relation model")
    if not isinstance(mode, str) or mode not in MODES:
        raise ValueError("unknown inference mode")


@torch.no_grad()
def logits(model, x, mode):
    """Consume local and global features in the order specified by mode."""
    _validate(model, mode)
    if (not isinstance(x, torch.Tensor) or x.dtype != torch.float32 or x.device.type != "cpu"
            or x.layout != torch.strided or x.ndim != 3 or not len(x) or x.shape[1:] != (2, 8)
            or not torch.isfinite(x).all()):
        raise ValueError("expected a nonempty finite CPU float32 batch [H,2,8]")
    local, context = x.unbind(dim=1)
    if not torch.equal(context, context[:1].expand_as(context)):
        raise ValueError("all queries must share a single table context")
    if mode == "query":
        return model(x)
    if mode == "table":
        return model(x.flip(1))

    inverse = None
    if mode in ("query_unique", "table_unique"):
        local, inverse = torch.unique(local, dim=0, return_inverse=True)
    if mode == "query_unique":
        return model(torch.stack((local, context[:1].expand_as(local)), dim=1))[inverse]

    state = model.core.initial_working_state(1)
    state = model.core(state, model.encoder(context[:1]).unsqueeze(1), route_index=0)
    state = model.core(state.expand(len(local), -1, -1), model.encoder(local).unsqueeze(1), route_index=1)
    result = model.classifier(state[:, 0])
    if not torch.isfinite(result).all():
        raise ValueError("non-finite classifier output")
    return result if inverse is None else result[inverse]


def macs(model, mode, count, unique):
    """Linear multiply-accumulates including both input projections and the head."""
    _validate(model, mode)
    if type(count) is not int or type(unique) is not int or not 1 <= unique <= count:
        raise ValueError("invalid numbers of queries or distinct features")
    head = model.classifier[-1].weight.numel()
    step = (stats(model)["active_macs"] - head)//2
    second = unique if mode in ("query_unique", "table_unique") else count
    first = 1 if mode in ("table_shared", "table_unique") else second
    return step*(first+second) + head*second
