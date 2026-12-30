"""V5-B C369 offline choice diagnostics. No execution, adaptation or rerouting."""
from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np


_ARMS = ("cutset", "product", "isolated")
_DEPTHS = (1, 2, 4)
_TEMPLATES = ("pair_cycle", "triple", "concentrated")
_GAPS = ("lt_0.01", "0.01_to_0.05", "ge_0.05")


class _Decision(NamedTuple):
    index: int
    bits: tuple[bool, ...]
    gap_bin: str
    probabilities: np.ndarray


class _Outcome(NamedTuple):
    flip: bool
    regret: float
    bits: tuple[bool, ...]
    flagged: bool


def _gap_bin(gap):
    if gap < 0.01:
        return _GAPS[0]
    return _GAPS[1] if gap < 0.05 else _GAPS[2]


def _decisions(case, trajectories):
    """Use the last eight outputs and the three recorded bit-one marginals."""
    depth = case["depth"]
    outer = np.asarray(case["outer"])
    if type(depth) is not int or depth not in _DEPTHS:
        raise ValueError("unregistered choice depth")
    if outer.dtype != np.float64 or outer.shape != (8,) or not np.isfinite(outer).all():
        raise ValueError("finite float64 exterior required")
    decisions = []
    for arm in _ARMS:
        values = np.asarray(trajectories[arm])
        if (values.dtype != np.float64 or values.shape != (8 * depth + 4,)
                or not np.isfinite(values).all()):
            raise ValueError("complete finite float64 trajectory required")
        marginal = values[-4:-1]
        if np.any((marginal < 0.) | (marginal > 1.)):
            raise ValueError("invalid bit probability")
        bits = tuple(bool(p >= 0.5) for p in marginal)
        with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
            joint = values[-12:-4] + outer
            # Break exact log ties by lowest index, before softmax rounding.
            best = int(np.argmax(joint))
            weights = np.exp(joint - joint[best])
            probabilities = weights / math.fsum(weights)
        runner_up = np.partition(probabilities, -2)[-2]
        gap = float(probabilities[best] - runner_up)
        decisions.append(_Decision(best, bits, _gap_bin(gap), probabilities))
    return tuple(decisions)


def action_signature(case, trajectories):
    """Exact replay comparison for one case. Input is keyed by arm name.

    For cutset, product, isolated, return (MAP index, three bit decisions,
    gap bin). Comparing these tuples detects decision changes even when two
    trajectories are numerically close or aggregate flip counts agree.
    """
    return tuple((d.index, d.bits, d.gap_bin) for d in _decisions(case, trajectories))


def _outcome(exact, candidate):
    p = exact.probabilities
    return _Outcome(candidate.index != exact.index, float(p[exact.index] - p[candidate.index]),
                    tuple(x != y for x, y in zip(exact.bits, candidate.bits, strict=True)),
                    candidate.gap_bin == _GAPS[0])


def _arm_summary(rows):
    missed = [row.regret for row in rows if row.flip and not row.flagged]
    return dict(map_flips=sum(row.flip for row in rows),
                regret_sum=math.fsum(row.regret for row in rows),
                regret_max=max((row.regret for row in rows), default=0.0),
                bit_flips=[sum(row.bits[i] for row in rows) for i in range(3)],
                any_bit_flips=sum(any(row.bits) for row in rows),
                flagged=sum(row.flagged for row in rows),
                missed_flips=len(missed), missed_regret_max=max(missed, default=0.0))


def _group(pairs):
    """Paired errors concern the joint action only, including zero-loss ties."""
    product = _arm_summary([p for p, _ in pairs])
    isolated = _arm_summary([i for _, i in pairs])
    both = sum(p.flip and i.flip for p, i in pairs)
    paired = dict(product_only=product["map_flips"] - both, isolated_only=isolated["map_flips"] - both,
                  both=both, neither=len(pairs) - product["map_flips"] - isolated["map_flips"] + both)
    return dict(cases=len(pairs), product=product, isolated=isolated, paired=paired)


def score_cell(cell, primary):
    """Summarize primary[(case_id, arm)] once per case, irrespective of repeats.

    Depth, exterior and exact-gap breakdowns each partition the full cell.
    Nonconcentrated pools pair_cycle and triple only. A flag uses solely the
    corresponding approximation's probability gap < 0.01. A missed flip is
    an unflagged MAP disagreement. Maxima over empty sets are 0.0.
    """
    by_gap = {key: [] for key in _GAPS}
    by_depth = {str(d): [] for d in _DEPTHS}
    by_template = {key: [] for key in _TEMPLATES}
    pairs, seen = [], set()
    for case in cell["cases"]:
        key, template = case["id"], case["template"]
        if key in seen or template not in by_template:
            raise ValueError("unique case and registered exterior required")
        seen.add(key)
        exact, product, isolated = _decisions(case, {arm: primary[key, arm] for arm in _ARMS})
        pair = (_outcome(exact, product), _outcome(exact, isolated))
        pairs.append(pair)
        by_gap[exact.gap_bin].append(pair)
        by_depth[str(case["depth"])].append(pair)
        by_template[template].append(pair)
    return dict(seed=cell["seed"], n=cell["n"], family=cell["family"], all=_group(pairs),
                nonconcentrated=_group(by_template["pair_cycle"] + by_template["triple"]),
                by_exact_gap={key: _group(rows) for key, rows in by_gap.items()},
                by_depth={key: _group(rows) for key, rows in by_depth.items()},
                by_template={key: _group(rows) for key, rows in by_template.items()})
