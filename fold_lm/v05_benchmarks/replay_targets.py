"""V5-B single-query replay development targets and counterfactual scores.

Only observe() needs to run before the replay decision. compare() uses
the exact terminal to provide supervision or measure errors after routing.
"""
from __future__ import annotations

import math

import numpy as np

from .c364_operator_data import _boundary_bits
from .c371_route_contract import THRESHOLD


_BITS = _boundary_bits().astype(np.float64)
_BITS.setflags(write=False)


def _check(value, shape, dtype=np.float64):
    if (type(value) is not np.ndarray or value.dtype != dtype or value.shape != shape
            or not value.size or not np.isfinite(value).all()):
        raise ValueError(f"expected finite nonempty {dtype} array of shape {shape}")


def _size(table):
    if type(table) is not np.ndarray or table.ndim != 2:
        raise ValueError("a two-dimensional table is required")
    return table.shape[0]


def observe(proposal, outer):
    """Rank each log table first, then normalize as in C371 and C364."""
    n = _size(proposal)
    _check(proposal, (n, 8))
    _check(outer, (n, 8))
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        logits = np.ascontiguousarray(proposal + outer)
        action = logits.argmax(axis=1).astype(np.int64, copy=False)
        weights = np.exp(logits - logits.max(axis=1, keepdims=True))
        normalizer = np.fromiter(map(math.fsum, weights), dtype=np.float64, count=n)
        prob = weights / normalizer[:, None]
        best_two = np.partition(prob, -2, axis=1)[:, -2:]
        gap = best_two[:, 1] - best_two[:, 0]
        joint = weights / weights.sum(axis=1, keepdims=True)
        marginal = joint @ _BITS
        # Preserve the scalar C364 summation order near bit and routing ties.
        eps = 16. * np.finfo(np.float64).eps
        delta = np.abs(2. * marginal - 1.)
        near = (delta <= eps) | (np.abs(delta - THRESHOLD) <= eps)
        for i in np.flatnonzero(near.any(axis=1)):
            marginal[i] = joint[i] @ _BITS
        return dict(prob=prob, action=action, marginal=marginal, gap=gap,
                    margins=np.abs(2. * marginal - 1.))


def _check_observation(values, n):
    _check(values["prob"], (n, 8))
    _check(values["action"], (n,), np.int64)
    _check(values["marginal"], (n, 3))
    _check(values["gap"], (n,))
    _check(values["margins"], (n, 3))
    if (np.any(values["action"] < 0) or np.any(values["action"] >= 8)
            or not np.allclose(values["prob"].sum(axis=1), 1., rtol=0., atol=1.e-14)
            or any(np.any(values[k] < 0.) or np.any(values[k] > 1. + 1.e-14)
                   for k in ("prob", "gap", "marginal", "margins"))):
        raise ValueError("invalid action, distribution or margin")


def compare(pred, exact):
    """Measure losses under the exact distribution, retaining signed residuals.

    For the four decisions (MAP, bit 0, bit 1, bit 2), the positive part
    of residual minus the proposal margin gives each decision's regret.
    Tied decisions may disagree while incurring zero regret.
    """
    n = _size(pred["prob"])
    _check_observation(pred, n)
    _check_observation(exact, n)
    proposed = pred["action"]
    rows = np.arange(n)
    other = exact["prob"].copy()
    other[rows, proposed] = -1.
    advantage = exact["prob"][rows, proposed] - other.max(axis=1)
    bits = pred["marginal"] >= .5
    signed = (2. * exact["marginal"] - 1.) * np.where(bits, 1., -1.)
    residual = np.column_stack((pred["gap"] - advantage, pred["margins"] - signed))
    return dict(map_loss=np.maximum(-advantage, 0.),
                bit_loss=np.maximum(-signed, 0.).mean(axis=1),
                map_flip=proposed != exact["action"],
                bit_flip=(bits != (exact["marginal"] >= .5)).any(axis=1),
                residual=residual)


def summarize(scores, mask):
    """Charge zero loss to exact replays. All tasks stay in the denominator."""
    if type(mask) is not np.ndarray or mask.ndim != 1:
        raise ValueError("a one-dimensional replay mask is required")
    n = len(mask)
    _check(mask, (n,), np.bool_)
    kept = ~mask
    result = dict(count=n, reroutes=int(mask.sum()))
    for key in ("map_flip", "bit_flip"):
        _check(scores[key], (n,), np.bool_)
        result[key] = int(np.count_nonzero(kept & scores[key]))
    for key in ("map_loss", "bit_loss"):
        _check(scores[key], (n,))
        if np.any(scores[key] < 0.) or np.any(scores[key] > 1. + 1.e-14):
            raise ValueError("invalid regret")
        result[key] = math.fsum(scores[key][kept]) / n
    result["loss"] = .5 * (result["map_loss"] + result["bit_loss"])
    return result
