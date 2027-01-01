"""V5-B developer policies. Keep the C371 joint trigger and budget the bits."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math

import numpy as np

from . import replay_value as prior
from .c371_route_contract import THRESHOLD


ESCALATE = THRESHOLD / 4


def coordinates(tails, x, amp, margins):
    """Return the joint margin, raw bit margin and standardized bit margin."""
    bits = tails[1]
    scales = np.exp(np.clip(x[:, 1:] @ bits.weights, bits.lo, bits.hi)) * amp[:, 1:]
    standardized = margins[:, 1:] / scales
    return np.column_stack((margins[:, 0], margins[:, 1:].min(axis=1),
                            standardized.min(axis=1)))


@dataclass(frozen=True)
class BitRule:
    weights: tuple
    lo: float
    hi: float
    cutoff: float

    def __post_init__(self):
        if (len(self.weights) != 6 or not all(map(math.isfinite, (*self.weights, self.lo,
                                                                 self.hi, self.cutoff)))
                or self.lo > self.hi or self.cutoff < 0):
            raise ValueError("invalid standardized bit rule")
        # Clip at the FIT maximum. Every amplitude is at most one. Above
        # this bound no output port can trigger, regardless of the couplings.
        object.__setattr__(self, "_stop", math.exp(self.hi)*self.cutoff + 1.e-10)

    def choose(self, case, proposal):
        if proposal["gap"] < THRESHOLD:
            return True
        a, b, c = proposal["marginal"]
        x, y, z = abs(2*a-1), abs(2*b-1), abs(2*c-1)
        if min(x, y, z) >= self._stop:
            return False
        n = case["n"]
        row = case["features"][-1].tolist()
        hidden, inputs = row[2*n+5:-6], row[n+5:2*n+5]
        common = prior._shared(self, math.log(math.sumprod(hidden, hidden)/len(hidden) + .001),
                               math.log(math.sumprod(inputs, inputs)/n + .001),
                               math.log(n), math.log(case["depth"]))
        for g, j in ((x, -6), (y, -4), (z, -2)):
            if g < self._stop:
                strength = .5*(row[j]*row[j] + row[j+1]*row[j+1])
                linear = common + self.weights[3]*math.log(strength + .001)
                scale = math.exp(min(self.hi, max(self.lo, linear))) * max(1.e-6, 1.-g*g)
                if g/scale < self.cutoff:
                    return True
        return False


@dataclass(frozen=True)
class Policy:
    old: prior.Policy
    flat_cutoff: float
    rule: BitRule

    def __post_init__(self):
        if not 0 <= self.flat_cutoff <= 1:
            raise ValueError("invalid bit threshold")

    def simple(self, case, proposal):
        return self.old.simple(case, proposal)

    def learned(self, case, proposal):
        return self.old.learned(case, proposal)

    def flat(self, case, proposal):
        return (proposal["gap"] < THRESHOLD
                or any(abs(2*p-1) < self.flat_cutoff for p in proposal["marginal"]))

    def split(self, case, proposal):
        return self.rule.choose(case, proposal)

    def batch(self, x, amp, margins):
        tails = self.old.joint, self.old.bits
        gap, flat, split = coordinates(tails, x, amp, margins).T
        joint = gap < THRESHOLD
        minimum = np.minimum(flat, gap)
        return dict(dual=minimum < THRESHOLD, simple=minimum < self.old.simple_threshold,
                    learned=prior.risk(tails, x, amp, margins) > self.old.threshold,
                    flat=joint | (flat < self.flat_cutoff), split=joint | (split < self.rule.cutoff))

    def record(self):
        return asdict(self)

    @classmethod
    def restore(cls, raw):
        rule = raw["rule"]
        model = prior.Policy.restore(raw["old"])
        result = cls(model, raw["flat_cutoff"], BitRule(**dict(rule, weights=tuple(rule["weights"]))))
        if (result.rule.weights, result.rule.lo, result.rule.hi) != (
                model.bits.weights, model.bits.lo, model.bits.hi):
            raise ValueError("rule does not match fitted scales")
        return result


def _cutoff(scores, count):
    """Midpoint between groups prevents CAL float rounding from picking a side."""
    ordered = np.sort(scores)
    if not 0 <= count < len(ordered):
        raise ValueError("joint trigger exceeds replay budget or invalid calibration")
    if count == 0:
        return 0.
    low, high = ordered[count-1:count+1]
    cut = float(low + .5*(high-low))
    return cut if cut > low else float(high)


def calibrate(tails, values, coords):
    if (coords.shape != (len(values), 3) or not np.isfinite(coords).all()
            or np.any(coords < 0.)):
        raise ValueError("invalid CAL coordinates")
    gap, raw, std = coords.T
    previous, counts = prior.calibrate(tails, values, np.minimum(gap, raw))
    joint = gap < THRESHOLD
    count = int(joint.sum())
    remain = counts["budget"] - count
    bits = tails[1]
    rule = BitRule(bits.weights, bits.lo, bits.hi, _cutoff(std[~joint], remain))
    model = Policy(previous, _cutoff(raw[~joint], remain), rule)
    counts.update(joint=count, flat=int((joint | (raw < model.flat_cutoff)).sum()),
                  split=int((joint | (std < rule.cutoff)).sum()))
    if any(counts[k] != counts["budget"] for k in ("simple", "learned", "flat", "split")):
        raise ValueError("could not match CAL budgets without breaking ties")
    return model, counts
