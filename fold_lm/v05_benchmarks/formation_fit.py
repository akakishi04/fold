"""V5-B development fitter for five of nine transfer correction terms.

For each training example let r be the 8 by 8 log transfer residual and
p the normalized exact joint given the incoming and exterior factors.
Minimize mean_examples(mean_64(r**2) + Var_p(r)) + 1e-9 * ||w||**2.
The variance is a quadratic approximation to twice the KL divergence
from p to the joint tilted by exp(r). The uncentered term also penalizes
a constant log transfer error, which disappears on normalization.
"""
from __future__ import annotations

import itertools
import math

import numpy as np


FIXED = (0, 1, 3, 6, 7)
_WIDTH = 9
_RIDGE = 1e-9
_LIMIT = 8.0


def restore(record: dict) -> tuple[tuple[int, ...], tuple[float, ...]]:
    """Validate one decoded JSON model and return only its prediction inputs."""
    if type(record) is not dict or set(record) != {"terms", "weights", "objective"}:
        raise ValueError("expected one formation model record")
    terms, weights, objective = record["terms"], record["weights"], record["objective"]
    if (type(terms) is not list or len(terms) != len(FIXED)
            or not all(type(i) is int and 0 <= i < _WIDTH for i in terms)
            or terms != sorted(set(terms))):
        raise ValueError("expected five distinct increasing term indices")
    if (type(weights) is not list or len(weights) != len(FIXED)
            or not all(type(w) is float and abs(w) <= _LIMIT for w in weights)):
        raise ValueError("expected five bounded float weights")
    if type(objective) is not float or not math.isfinite(objective) or objective < 0:
        raise ValueError("expected a finite nonnegative objective")
    return tuple(terms), tuple(weights)


def _validate(design, target, contexts):
    for array in (design, target, contexts):
        if (type(array) is not np.ndarray or array.dtype != np.float64
                or not np.isfinite(array).all()):
            raise ValueError("finite float64 training arrays required")
    if (target.ndim != 3 or not len(target) or target.shape[1:] != (8, 8)
            or contexts.shape != target.shape or design.shape != (*target.shape, _WIDTH)):
        raise ValueError("expected N nonempty 8 by 8 training tables with nine terms")
    if (np.any(contexts < 0) or np.any(contexts > 1)
            or not np.allclose(contexts.sum(axis=(1, 2)), 1., rtol=0., atol=1e-12)):
        raise ValueError("each context must be a normalized joint distribution")


def _normal_equations(design, target, contexts):
    # Include the target as the last column so the same linear transformation
    # applies to both sides. Center separately within each training example.
    columns = np.concatenate((design, target[..., None]), axis=-1)
    centered = columns - (contexts[..., None] * columns).sum(axis=(1, 2), keepdims=True)
    raw = columns.reshape(-1, _WIDTH + 1)
    weighted = (contexts[..., None] * centered).reshape(raw.shape)
    gram = (raw.T @ raw / 64 + centered.reshape(raw.shape).T @ weighted) / len(target)
    if not np.isfinite(gram).all():
        raise FloatingPointError("nonfinite formation moments")
    return gram[:-1, :-1] + _RIDGE * np.eye(_WIDTH), gram[:-1, -1]


def _loss(residual, contexts):
    mean = (contexts * residual).sum(axis=(1, 2), keepdims=True)
    variance = (contexts * (residual - mean)**2).sum(axis=(1, 2))
    return float(np.mean(np.mean(residual**2, axis=(1, 2)) + variance))


def fit(design: np.ndarray, target: np.ndarray, contexts: np.ndarray) -> dict:
    """Fit training tables only. Target is the exact log transfer minus base."""
    _validate(design, target, contexts)
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        gram, rhs = _normal_equations(design, target, contexts)
        base = _loss(target, contexts)
        tried = rejected = 0
        best = fixed = None
        for terms in itertools.combinations(range(_WIDTH), len(FIXED)):
            tried += 1
            weights = np.linalg.solve(gram[np.ix_(terms, terms)], rhs[list(terms)])
            if not np.isfinite(weights).all():
                raise FloatingPointError("nonfinite formation weights")
            if np.any(np.abs(weights) > _LIMIT):
                rejected += 1
                continue
            # Score residuals directly to avoid cancellation near a perfect fit.
            full = np.zeros(_WIDTH)
            full[list(terms)] = weights
            residual = np.einsum("...k,k->...", design, full) - target
            objective = _loss(residual, contexts) + _RIDGE * float(weights @ weights)
            if not math.isfinite(objective):
                raise FloatingPointError("nonfinite formation objective")
            if terms == FIXED:
                fixed = dict(terms=list(terms), weights=weights.tolist(), objective=objective)
            # Combinations are lexicographic, so an exact tie keeps the first.
            if best is None or objective < best["objective"]:
                best = dict(terms=list(terms), weights=weights.tolist(), objective=objective)
    if fixed is None:
        raise ValueError("fixed mask exceeds the weight limit")
    return dict(formed=best, fixed=fixed, tried=tried, rejected=rejected, base_objective=base)
