"""Conditional expected loss averted by an exact replay, V5-B development."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math

import numpy as np


_INTERVALS = 512
_FLOOR = 1.e-6


def features(cell, prediction):
    """Quantities available at the end of the proposal. Last row only."""
    last = cell["features"][:, -1, :]
    n = cell["n"]
    offsets = 2*n + 5
    hidden = (last[:, offsets:-6] ** 2).mean(axis=1)
    inputs = (last[:, n+5:offsets] ** 2).mean(axis=1)
    contacts = (last[:, -6:] ** 2).reshape(-1, 3, 2).mean(axis=2)
    strength = np.column_stack((contacts.mean(axis=1), contacts))
    margin = np.column_stack((prediction["gap"], prediction["margins"]))
    amplitude = np.column_stack((2*prediction["prob"].max(axis=1)-margin[:, 0],
                                 1.-margin[:, 1:]**2))
    x = np.ones((*margin.shape, 6))
    x[:, :, 1] = np.log(hidden[:, None] + .001)
    x[:, :, 2] = np.log(inputs[:, None] + .001)
    x[:, :, 3] = np.log(strength + .001)
    x[:, :, 4] = math.log(n)
    x[:, :, 5] = math.log(cell["depth"])
    return x, np.maximum(amplitude, _FLOOR), margin


@dataclass(frozen=True)
class Tail:
    weights: tuple
    lo: float
    hi: float
    limit: float
    curve: tuple

    def __post_init__(self):
        if (len(self.weights) != 6 or len(self.curve) != _INTERVALS+1
                or not all(map(math.isfinite, (*self.weights, self.lo, self.hi, self.limit, *self.curve)))
                or self.lo > self.hi or self.limit <= 0. or self.curve[-1] != 0.
                or any(a < b for a, b in zip(self.curve, self.curve[1:]))):
            raise ValueError("invalid fitted risk curve")

    def batch(self, x, amplitude, margin):
        scale = amplitude * np.exp(np.clip(x @ np.asarray(self.weights), self.lo, self.hi))
        t = np.linspace(0., self.limit, len(self.curve))
        return scale * np.interp(margin/scale, t, self.curve, right=0.)

    def scalar(self, shared, strength, amplitude, gap):
        # The bounded scale allows an exact zero outside the empirical support.
        if gap >= amplitude * math.exp(self.hi) * self.limit:
            return 0.
        linear = shared + self.weights[3] * math.log(strength + .001)
        scale = amplitude * math.exp(min(self.hi, max(self.lo, linear)))
        index = (gap/scale) * _INTERVALS / self.limit
        if index >= _INTERVALS:
            return 0.
        i = int(index)
        return scale * (self.curve[i] + (index-i)*(self.curve[i+1]-self.curve[i]))


def _fit(x, amplitude, error):
    n = len(x)
    target = np.log(np.abs(error)/amplitude + _FLOOR)
    ridge = np.diag([0.] + [.001]*5)
    weights = np.linalg.solve((x.T @ x)/n + ridge, (x.T @ target)/n)
    linear = x @ weights
    z = error / (np.exp(linear) * amplitude)
    limit = max(float(z.max()), _FLOOR)
    knots = np.linspace(0., limit, _INTERVALS+1)
    # Sum positive excess over each knot by suffix sums on sorted z.
    z.sort()
    start = np.searchsorted(z, knots, side="right")
    suffix = np.r_[np.cumsum(z[::-1])[::-1], 0.]
    curve = np.maximum(0., (suffix[start] - knots*(n-start)) / n)
    return Tail(tuple(weights.tolist()), float(linear.min()), float(linear.max()),
                limit, tuple(curve.tolist()))


def fit(x, amplitude, residual):
    if (x.shape != (*amplitude.shape, 6) or residual.shape != amplitude.shape
            or amplitude.ndim != 2 or amplitude.shape[1] != 4 or not len(x)
            or np.any(amplitude < _FLOOR)
            or not all(np.isfinite(a).all() for a in (x, amplitude, residual))):
        raise ValueError("invalid FIT examples")
    return (_fit(x[:, 0], amplitude[:, 0], residual[:, 0]),
            _fit(x[:, 1:].reshape(-1, 6), amplitude[:, 1:].ravel(), residual[:, 1:].ravel()))


def risk(tails, x, amplitude, margin):
    a, b = tails
    joint = a.batch(x[:, 0], amplitude[:, 0], margin[:, 0])
    bits = b.batch(x[:, 1:], amplitude[:, 1:], margin[:, 1:])
    result = .5 * (joint + bits.mean(axis=1))
    if not np.isfinite(result).all():
        raise ValueError("nonfinite predicted value")
    return result


def _shared(tail, hidden, links, n, depth):
    b = tail.weights
    return b[0] + b[1]*hidden + b[2]*links + b[4]*n + b[5]*depth


def _minimum(proposal):
    x, y, z = proposal["marginal"]
    return min(proposal["gap"], abs(2*x-1), abs(2*y-1), abs(2*z-1))


@dataclass(frozen=True)
class Policy:
    joint: Tail
    bits: Tail
    threshold: float
    simple_threshold: float

    def __post_init__(self):
        if not (0. <= self.threshold <= 1. and 0. <= self.simple_threshold <= 1.):
            raise ValueError("invalid decision thresholds")
        # Each interpolant is nonincreasing. For g >= skip, its value at
        # the largest possible scale already puts the combined risk below
        # the threshold, independent of row features. No approximation.
        lower, upper = 0., 1.
        for _ in range(44):
            g = (lower + upper)/2
            bound = sum(tail.scalar(tail.hi, .999, 1.0000000001, g)
                        for tail in (self.joint, self.bits)) / 2
            if bound > self.threshold:
                lower = g
            else:
                upper = g
        object.__setattr__(self, "_skip", upper + 1.e-10)

    def record(self):
        return asdict(self)

    @classmethod
    def restore(cls, raw):
        def tail(obj):
            return Tail(**dict(obj, weights=tuple(obj["weights"]), curve=tuple(obj["curve"])))
        return cls(**dict(raw, joint=tail(raw["joint"]), bits=tail(raw["bits"])))

    def simple(self, case, proposal):
        return bool(_minimum(proposal) < self.simple_threshold)

    def value(self, case, proposal):
        n = case["n"]
        last = case["features"][-1]
        mid = 2*n+5
        bonds = last[mid:-6]
        links = last[n+5:mid]
        h = math.log(float(bonds @ bonds)/len(bonds) + .001)
        l = math.log(float(links @ links)/n + .001)
        ln, ld = math.log(n), math.log(case["depth"])
        scale = _shared(self.joint, h, l, ln, ld)
        bit_scale = _shared(self.bits, h, l, ln, ld)
        a, b, c, d, e, f = last[-6:].tolist()
        s0, s1, s2 = .5*(a*a+b*b), .5*(c*c+d*d), .5*(e*e+f*f)
        k = proposal["action"]
        top = math.exp(proposal["outputs"][-1][k] + case["outer"][k] - proposal["log_z"])
        gap = proposal["gap"]
        joint = self.joint.scalar(scale, (s0+s1+s2)/3, max(_FLOOR, 2*top-gap), gap)
        bit_sum = 0.
        for strength, p in zip((s0, s1, s2), proposal["marginal"], strict=True):
            margin = abs(2*p-1)
            bit_sum += self.bits.scalar(bit_scale, strength, max(_FLOOR, 1.-margin*margin), margin)
        return .5 * (joint + bit_sum/3)

    def learned(self, case, proposal):
        return _minimum(proposal) < self._skip and bool(self.value(case, proposal) > self.threshold)


def calibrate(tails, values, minima):
    """Largest set of unsplit score groups within 75% of the C371 CAL count."""
    if (not values.size or values.ndim != 1 or values.shape != minima.shape
            or any(not np.isfinite(a).all() or np.any(a < 0.) for a in (values, minima))):
        raise ValueError("invalid calibration scores")
    dual = int(np.count_nonzero(minima < .01))
    budget = (3 * dual)//4
    threshold = float(np.sort(values)[::-1][budget])
    taken = int(np.count_nonzero(values > threshold))
    simple = float(np.sort(minima)[taken])
    count = int(np.count_nonzero(minima < simple))
    return (Policy(*tails, threshold, simple),
            dict(count=len(values), dual=dual, budget=budget, learned=taken, simple=count))
