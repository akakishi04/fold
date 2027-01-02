"""V5-B optional temporal control. Never pass labels or regime boundaries to the gate."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


class Gate:
    """Start enabled. The bounded history contains only actually checked transfers."""

    def __init__(self, mode="majority"):
        if mode not in ("always", "never", "last", "majority", "unanimous"):
            raise ValueError("unknown gate")
        self.mode = mode
        self.enabled = mode != "never"
        self.history = ()

    def observe(self, confirmed):
        if type(confirmed) is not bool:
            raise ValueError("expected a measured binary response")
        if self.mode in ("always", "never"):
            return
        if self.mode == "last":
            self.enabled = confirmed
            return
        self.history = (*self.history[-2:], confirmed)
        if len(self.history) == 3:
            hits = sum(self.history)
            if self.mode == "majority" or hits in (0, 3):
                self.enabled = hits >= 2


@dataclass(frozen=True)
class Plan:
    enabled: bool
    probe: int | None
    changes: tuple[int, ...]
    immediate: bool

    def complete(self, response=None):
        """Return flags for this table, preserving a direct observation when present."""
        prediction = np.array(self.changes, dtype=np.int64)
        if self.probe is None:
            if response is not None:
                raise ValueError("unexpected observation")
        else:
            if type(response) is not bool:
                raise ValueError("missing observation")
            if self.immediate and not response:
                prediction.fill(0)
            prediction[self.probe] = int(response)
        return prediction


def plan(view, enabled, sample, immediate=False):
    """Schedule one uniformly ordered proposed change, even while paused if sampled."""
    if any(type(v) is not bool for v in (enabled, sample, immediate)):
        raise ValueError("expected explicit decisions")
    idx = view.order[view.bits[view.order] == 1]
    probe = int(idx[0]) if sample and len(idx) else None
    bits = view.bits if enabled else np.zeros_like(view.bits)
    return Plan(enabled, probe, tuple(map(int, bits)), immediate)
