"""Opt-in V5-B table-level decision with one model and global rollback only."""
from __future__ import annotations

import numpy as np
import torch

from . import check_value, formation_recheck
from .check_runtime import Decision
from .unseen_core import Model
from .unseen_scope import Layout


def features(v: check_value.View):
    """Mean raw counts over provisional flips, with no contribution from other rows."""
    if (not isinstance(v, check_value.View) or v.x.shape != (16, 2, 8)
            or v.x.dtype.kind != "i" or (v.x < 0).any()):
        raise ValueError("expected a view with nonnegative feature counts")
    formation_recheck._check(v.bits, 2)
    if not v.bits.any():
        return np.zeros((2, 8), dtype=np.float32)
    return v.x[v.bits == 1].mean(axis=0, dtype=np.float32)


def select(v: check_value.View, scores, cost):
    """Use the first pending address in the supplied order if checking pays."""
    if (not isinstance(scores, np.ndarray) or scores.shape != (2,) or scores.dtype.kind != "f"
            or not np.isfinite(scores).all()):
        raise ValueError("expected finite check and passive values")
    if (isinstance(cost, (bool, np.bool_)) or not isinstance(cost, (int, float, np.integer, np.floating))
            or not np.isfinite(cost) or cost < 0):
        raise ValueError("expected a nonnegative finite cost")
    _, idx = formation_recheck.select(v.bits, v.order)
    n = int(v.bits.sum())
    if not n:
        return 0
    check = np.clip(scores[0].item(), 1-n, n-1)-cost
    passive = np.clip(scores[1].item(), -n, n)
    if check > max(0, passive):
        return idx+1
    return -(idx+1) if passive > 0 else 0


@torch.inference_mode()
def decide(layout, facts, order, model, cost):
    """Offer at most one coordinate. Only the caller can supply its actual value."""
    if (not isinstance(layout, Layout) or not isinstance(facts, np.ndarray)
            or facts.shape != (32, 32) or layout.prior.shape != facts.shape):
        raise ValueError("expected a 32-symbol layout and matching observations")
    if not isinstance(model, Model) or any(layer.training for layer in model.modules()):
        raise ValueError("expected one relation model in evaluation mode")
    v = check_value.view(layout, facts, order)
    if v.bits.any():
        x = torch.log1p(torch.from_numpy(features(v)).unsqueeze(0))
        scores = model(x).squeeze(0).numpy()
    else:
        scores = np.zeros(2, dtype=np.float32)
    action = select(v, scores, cost)
    probe = alternate = None
    if action > 0:
        coord = v.coords[action-1]
        probe = tuple(map(int, coord))
        alternate = int(layout.alt[(layout.coords == coord).all(axis=2)].item())
    return Decision(action, probe, tuple(map(int, v.bits)), tuple(map(int, v.symbols)), alternate)
