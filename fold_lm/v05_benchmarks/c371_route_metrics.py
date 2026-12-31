"""V5-B C371 detached MAP and marginal scoring from first-pass trajectories."""
from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

from .c371_route_contract import THRESHOLD


_ARMS = ("cutset", "product", "routed", "dual")
_DEPTHS = (1, 2, 4)
_TEMPLATES = ("pair_cycle", "triple", "concentrated")
_GAPS = ("lt_0.01", "0.01_to_0.05", "ge_0.05")


class _Decision(NamedTuple):
    index: int
    bits: tuple[bool, ...]
    gap_bin: str
    bit_flags: tuple[bool, ...]
    probabilities: np.ndarray
    marginal: np.ndarray


class _Outcome(NamedTuple):
    flip: bool
    regret: float
    bits: tuple[bool, ...]
    bit_regret: float
    flagged: bool
    bit_flagged: bool


def _gap_bin(gap):
    if gap < THRESHOLD:
        return _GAPS[0]
    return _GAPS[1] if gap < 0.05 else _GAPS[2]


def _distribution(outer, values):
    joint = values[-12:-4] + outer
    best = int(np.argmax(joint))
    weights = np.exp(joint - joint[best])
    probabilities = weights / math.fsum(weights)
    gap = float(probabilities[best] - np.partition(probabilities, -2)[-2])
    return best, gap, probabilities


def rank(case, values):
    """Reconstruct the recorded winner and gap from a validated flat trajectory."""
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        best, gap, _ = _distribution(case["outer"], values)
    return best, gap


def bit_flags(values):
    """Return each strict binary-gap flag from a validated flat trajectory."""
    return tuple(abs(2.0 * float(p) - 1.0) < THRESHOLD for p in values[-4:-1])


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
            best, gap, probabilities = _distribution(outer, values)
        decisions.append(_Decision(best, bits, _gap_bin(gap), bit_flags(values), probabilities, marginal))
    return tuple(decisions)


def action_signature(case, trajectories):
    """Compare every MAP index, bit decision, gap bin and per-bit trigger.

    The order is cutset, product, routed, dual. A margin can cross a trigger
    boundary without changing its predicted bit or the overall OR decision.
    """
    return tuple((d.index, d.bits, d.gap_bin, d.bit_flags) for d in _decisions(case, trajectories))


def _outcome(exact, candidate):
    p = exact.probabilities
    wrong = tuple(x != y for x, y in zip(exact.bits, candidate.bits, strict=True))
    bit_loss = math.fsum(abs(2.0 * float(q) - 1.0)
                         for q, flip in zip(exact.marginal, wrong, strict=True) if flip)
    return _Outcome(candidate.index != exact.index, float(p[exact.index] - p[candidate.index]),
                    wrong, bit_loss, candidate.gap_bin == _GAPS[0], any(candidate.bit_flags))


def _arm_summary(rows):
    missed = [row.regret for row in rows if row.flip and not row.flagged]
    return dict(map_flips=sum(row.flip for row in rows),
                regret_sum=math.fsum(row.regret for row in rows),
                regret_max=max((row.regret for row in rows), default=0.0),
                bit_flips=[sum(row.bits[i] for row in rows) for i in range(3)],
                any_bit_flips=sum(any(row.bits) for row in rows),
                bit_regret_sum=math.fsum(row.bit_regret for row in rows),
                bit_regret_max=max((row.bit_regret for row in rows), default=0.0),
                flagged=sum(row.flagged for row in rows),
                missed_flips=len(missed), missed_regret_max=max(missed, default=0.0))


def _group(rows):
    """Retain product vs routed pairs and score incremental dual corrections."""
    product = _arm_summary([p for p, _, _ in rows])
    routed = _arm_summary([r for _, r, _ in rows])
    dual = _arm_summary([d for _, _, d in rows])
    both = sum(p.flip and r.flip for p, r, _ in rows)
    paired = dict(product_only=product["map_flips"] - both, routed_only=routed["map_flips"] - both,
                  both=both, neither=len(rows) - product["map_flips"] - routed["map_flips"] + both)
    return dict(cases=len(rows), product=product, routed=routed, dual=dual, paired=paired,
                reroutes=product["flagged"],
                dual_reroutes=sum(p.flagged or p.bit_flagged for p, _, _ in rows),
                bit_only=sum(p.bit_flagged and not p.flagged for p, _, _ in rows),
                both_flags=sum(p.flagged and p.bit_flagged for p, _, _ in rows),
                bit_fixed=sum(any(p.bits) and not any(r.bits) for p, r, _ in rows),
                bit_introduced=sum(any(r.bits) and not any(p.bits) for p, r, _ in rows),
                dual_bit_fixed=sum(any(r.bits) and not any(d.bits) for _, r, d in rows),
                dual_bit_introduced=sum(any(d.bits) and not any(r.bits) for _, r, d in rows))


def score_cell(cell, primary):
    """Summarize primary[(case_id, arm)] once per case, irrespective of repeats.

    Arm flags refer to each final MAP gap. Both routing counts use the
    product proposal, which is checked against each actual proposal before
    scoring. Binary regret sums exact margins for all disagreeing bits in a
    case, then sums or maximizes over cases. Empty maxima are stored as 0.0.
    Depth, exterior and exact-gap groups each partition the full cell.
    """
    by_gap = {key: [] for key in _GAPS}
    by_depth = {str(d): [] for d in _DEPTHS}
    by_template = {key: [] for key in _TEMPLATES}
    rows, seen = [], set()
    for case in cell["cases"]:
        key, template = case["id"], case["template"]
        if key in seen or template not in by_template:
            raise ValueError("unique case and registered exterior required")
        seen.add(key)
        exact, product, routed, dual = _decisions(case, {arm: primary[key, arm] for arm in _ARMS})
        row = (_outcome(exact, product), _outcome(exact, routed), _outcome(exact, dual))
        rows.append(row)
        by_gap[exact.gap_bin].append(row)
        by_depth[str(case["depth"])].append(row)
        by_template[template].append(row)
    return dict(seed=cell["seed"], n=cell["n"], family=cell["family"], all=_group(rows),
                nonconcentrated=_group(by_template["pair_cycle"] + by_template["triple"]),
                by_exact_gap={key: _group(items) for key, items in by_gap.items()},
                by_depth={key: _group(items) for key, items in by_depth.items()},
                by_template={key: _group(items) for key, items in by_template.items()})
