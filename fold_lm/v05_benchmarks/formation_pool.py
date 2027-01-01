"""V5-B development. Enumerate FIT masks once and score them in parallel on SELECT.

Batched design columns are used only for model selection. Time each frozen
candidate with its original sparse plan when comparing inference costs.
"""
from __future__ import annotations

from itertools import combinations
import math

import numpy as np

from . import c364_factor_graph as graph
from . import c367_scale_kernels as kernels
from . import formation_fit as fitter


def pool(design: np.ndarray, target: np.ndarray, contexts: np.ndarray) -> list[dict]:
    """Keep every admissible fit in the same lexicographic order as formation_fit.fit."""
    fitter._validate(design, target, contexts)
    records = []
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        gram, rhs = fitter._normal_equations(design, target, contexts)
        for terms in combinations(range(fitter._WIDTH), len(fitter.FIXED)):
            indices = list(terms)
            weights = np.linalg.solve(gram[np.ix_(terms, terms)], rhs[indices])
            if not np.isfinite(weights).all():
                raise FloatingPointError("nonfinite formation weights")
            if np.any(np.abs(weights) > fitter._LIMIT):
                if terms == fitter.FIXED:
                    raise ValueError("fixed mask exceeds the weight limit")
                continue
            dense = np.zeros(fitter._WIDTH)
            dense[indices] = weights
            residual = np.einsum("...k,k->...", design, dense) - target
            objective = fitter._loss(residual, contexts) + fitter._RIDGE * float(weights @ weights)
            if not math.isfinite(objective):
                raise FloatingPointError("nonfinite formation objective")
            records.append(dict(terms=indices, weights=weights.tolist(), objective=objective))
    return records


def predict(case, design_plan, candidates) -> np.ndarray:
    """Return SELECT log trajectories in candidate order, without teachers or queries."""
    if case["split"] != "SELECT" or design_plan.terms:
        raise ValueError("SELECT case and uncorrected design plan required")
    depth = case["depth"]
    if (type(depth) is not int or depth < 1 or len(case["features"]) != depth
            or len(case["permutations"]) != depth - 1 or not len(candidates)):
        raise ValueError("incomplete trajectory or empty candidate list")
    count = len(candidates)
    dense = np.zeros((count, fitter._WIDTH))
    for i, model in enumerate(candidates):
        terms, weights = fitter.restore(model)
        dense[i, list(terms)] = weights
    q = np.broadcast_to(kernels._vector(case["incoming"], 8), (count, 8))
    traces = np.empty((count, depth, 8))
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        for step, row in enumerate(case["features"]):
            if step:
                q = graph.permute_boundary_table(q, case["permutations"][step - 1])
            base, columns = design_plan.design(row)
            delta = dense @ columns.reshape(64, fitter._WIDTH).T
            mass = np.exp(base + delta.reshape(count, 8, 8))
            # Each candidate keeps its own normalized incoming table and log scale.
            shift = q.max(axis=1, keepdims=True)
            with np.errstate(over="ignore"):
                centered = q - shift
            q = np.log(np.einsum("kij,kj->ki", mass, np.exp(centered))) + shift
            traces[:, step, :] = q
    if not np.isfinite(traces).all():
        raise FloatingPointError("invalid SELECT trajectory")
    return traces
