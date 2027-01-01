"""V5-B developer policy for choosing between exact decision evaluators."""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from . import backward_decision as b


@dataclass(frozen=True)
class Direction:
    min_depth: int
    min_span: float

    def __post_init__(self):
        if (self.min_depth not in (2, 4, 8, 16, 17)
                or self.min_span not in (0., .125, .25, .5, 1., 2., 4.)):
            raise ValueError("unknown policy")

    def reverse(self, case):
        return bool(case["depth"] >= self.min_depth and np.ptp(case["outer"]) > self.min_span)

    def decide(self, case, plan):
        reverse = self.reverse(case)
        output = b.backward(case, plan) if reverse else b.forward(case, plan)
        return dict(**output, reverse=reverse)


FIXED = Direction(4, 0.)


def fit(rows):
    """Empirical cost minimization using FIT thread CPU time for each direction."""
    if not rows or any(r["stage"] != "FIT" or not math.isfinite(r["span"]) or r["span"] < 0.
                       or min(r["forward"], r["backward"]) <= 0 for r in rows):
        raise ValueError("invalid FIT observations")
    choices = []
    for depth in (2, 4, 8, 16, 17):
        for span in (0., .125, .25, .5, 1., 2., 4.):
            cost = sum(r["backward"] if r["depth"] >= depth and r["span"] > span else r["forward"]
                       for r in rows)
            choices.append((cost, depth, span))
    cost, depth, span = min(choices)
    return Direction(depth, span), cost
