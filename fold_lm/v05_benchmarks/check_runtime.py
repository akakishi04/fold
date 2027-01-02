"""Opt-in V5-B one-check inference. The caller owns the observation source."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch

from . import check_actions, check_value
from .unseen_core import Model
from .unseen_scope import Layout


@dataclass(frozen=True)
class Decision:
    """Positive actions request a check. Negative actions withdraw guesses."""
    action: int
    probe: tuple[int, int] | None
    _bits: tuple[int, ...]
    _symbols: tuple[int, ...]
    _alternate: int | None

    def complete(self, symbol=None):
        """Return revision flags in untouched-cell order using a raw symbol reply."""
        bits = np.asarray(self._bits, dtype=np.int64)
        symbols = np.asarray(self._symbols, dtype=np.int64)
        if self.action <= 0:
            if symbol is not None:
                raise ValueError("no observation requested")
            return check_value.blind(bits, symbols, -self.action)
        idx = (self.action-1) % 16
        if type(symbol) is not int or symbol not in (self._symbols[idx], self._alternate):
            raise ValueError("expected a candidate symbol for the requested cell")
        return check_actions.apply(bits, symbols, self.action, int(symbol == self._alternate))


@torch.inference_mode()
def decide(layout, facts, order, models, cost):
    """Choose one linked-policy action without receiving any unobserved labels."""
    if (not isinstance(layout, Layout) or not isinstance(facts, np.ndarray)
            or facts.shape != (32, 32) or layout.prior.shape != facts.shape):
        raise ValueError("expected a 32-symbol layout and matching observations")
    if (not isinstance(models, (tuple, list)) or len(models) != 2
            or not all(isinstance(m, Model) for m in models)
            or models[0].kind != models[1].kind
            or any(layer.training for m in models for layer in m.modules())):
        raise ValueError("expected matched check and passive models in evaluation mode")
    v = check_value.view(layout, facts, order)
    if v.bits.any():
        x = torch.log1p(torch.from_numpy(v.x).float())
        values = torch.stack([m(x) for m in models]).numpy()
    else:
        # Keep the same validation and cost rule even with no legal checks.
        values = np.zeros((2, 16, 2), dtype=np.float32)
    check, passive = check_value.select(v, values, cost)
    probe = alternate = None
    if check:
        idx = (check-1) % 16
        probe = tuple(map(int, v.coords[idx]))
        alternate = int(layout.alt[(layout.coords == v.coords[idx]).all(axis=2)].item())
    return Decision(check-passive, probe, tuple(map(int, v.bits)), tuple(map(int, v.symbols)), alternate)
