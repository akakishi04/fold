"""V5-B development scoring of frozen terminal predictions under many queries.

Each row in the query bank is an exterior log factor applied after the last
internal step. Predictions do not receive the exact table or see the bank.
"""
from __future__ import annotations

import math

import numpy as np

from . import c371_route_experiment as replay
from .c371_route_contract import THRESHOLD


_BITS = ((np.arange(8)[:, None] >> np.array([2, 1, 0])) & 1).astype(np.float64)
_BITS.setflags(write=False)


def _validate(truth, predicted, outer):
    for name, values, ndim in (("truth", truth, 1), ("predicted", predicted, 2), ("outer", outer, 2)):
        if (type(values) is not np.ndarray or values.dtype != np.float64
                or values.ndim != ndim or values.shape[-1] != 8 or not values.size
                or not np.isfinite(values).all()):
            raise ValueError(f"expected a nonempty finite float64 {name} table of rank {ndim} and width 8")


def evaluate(truth: np.ndarray, predicted: np.ndarray, outer: np.ndarray) -> dict:
    """Score k candidate log tables (k,8) against one truth (8,) at q queries (q,8).

    Return one length-k array per metric. Losses average over queries.
    Bit regret averages over all three positions, including correct ones.
    The two flip counts count queries, including zero-regret ties.
    """
    _validate(truth, predicted, outer)
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        tables = np.concatenate((truth[None, :], predicted), axis=0)
        joint = tables[:, None, :] + outer[None, :, :]
        # Rank logits first. Exponentiation can round distinct near-ties to one.
        actions = joint.argmax(axis=2)
        joint -= joint.max(axis=2, keepdims=True)
        np.exp(joint, out=joint)
        joint /= joint.sum(axis=2, keepdims=True)
        marginal = joint @ _BITS
        chosen = joint[0, np.arange(len(outer)), actions]
        map_regret = chosen[0] - chosen[1:]
        bits = marginal >= .5
        different = bits[1:] != bits[0]
        bit_regret = different * np.abs(2. * marginal[0] - 1.)
        joint_error = ((joint[1:] - joint[0]) ** 2).sum(axis=2)
        bit_error = ((marginal[1:] - marginal[0]) ** 2).mean(axis=2)
        return dict(map_loss=map_regret.mean(axis=1),
                    bit_loss=bit_regret.mean(axis=(1, 2)),
                    brier=.5 * (joint_error + bit_error).mean(axis=1),
                    map_flip=np.count_nonzero(actions[1:] != actions[0], axis=1),
                    bit_flip=np.count_nonzero(different.any(axis=2), axis=1))


def _dual_triggers(proposal, outer):
    """C371 tests the joint gap and every bit margin on the proposal alone."""
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        logits = np.ascontiguousarray(proposal + outer)
        weights = np.exp(logits - logits.max(axis=1, keepdims=True))
        # Match the distinct normalizations in C371 finalize and C364 finalize.
        totals = np.fromiter(map(math.fsum, weights), dtype=np.float64, count=len(outer))
        top = np.partition(weights / totals[:, None], -2, axis=1)[:, -2:]
        gap = top[:, 1] - top[:, 0]
        marginal = (weights / weights.sum(axis=1, keepdims=True)) @ _BITS
        margins = np.abs(2. * marginal - 1.)
        triggered = (gap < THRESHOLD) | (margins < THRESHOLD).any(axis=1)
        # A batched matrix product can accumulate in a different order.
        # Resolve roundoff at the threshold with the literal C371 finalizer.
        near = np.abs(margins - THRESHOLD) <= 16 * np.finfo(np.float64).eps
        for i in np.flatnonzero(near.any(axis=1)):
            result = replay.finalize(proposal, outer[i])
            triggered[i] = (result["gap"] < THRESHOLD
                            or any(abs(2 * p - 1) < THRESHOLD for p in result["marginal"]))
        return triggered


def dual_reference(case, plan, truth: np.ndarray, outer: np.ndarray) -> dict:
    """Untimed C371 comparison. Share a replay only among queries on this trajectory.

    The query count 'reroutes' measures logical decisions. Physical execution
    uses one proposal and at most one restart from the original incoming state.
    """
    proposal = np.asarray(replay._trajectory(case, plan.product)["outputs"][-1])
    _validate(truth, proposal[None, :], outer)
    triggers = _dual_triggers(proposal, outer)
    result = dict(map_loss=0., bit_loss=0., brier=0., map_flip=0, bit_flip=0,
                  reroutes=int(triggers.sum()))
    for rerun in (False, True):
        bank = outer[triggers == rerun]
        if not len(bank):
            continue
        table = proposal
        if rerun:
            table = np.asarray(replay.rerun_dual(case, plan.cutset)["outputs"][-1])
            if not np.allclose(table, truth, rtol=0., atol=1.e-10):
                raise ValueError("independent dual replay differs from reference")
        scores = evaluate(truth, table[None, :], bank)
        for name in ("map_loss", "bit_loss", "brier"):
            result[name] += float(scores[name][0]) * (len(bank) / len(outer))
        for name in ("map_flip", "bit_flip"):
            result[name] += int(scores[name][0])
    return result
