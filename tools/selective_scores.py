"""V5-B two-slot trajectory and first-failure accounting on matched starts."""
from __future__ import annotations

import math

import torch
from torch.nn import functional as F


_FIRST = ("initial", "hold", "set", "sub", "untouched", "both")
_COUNTS = ("count", "exact", "final", "correct", "total", "groups", "complete",
           "writes", "untouched_errors", "sub_total", "sub_errors")


def _check_batch(data, logits):
    for key, limit in (("initial", 8), ("ops", 3), ("dest", 2), ("values", 8), ("targets", 8)):
        col = getattr(data, key, None)
        if (not isinstance(col, torch.Tensor) or col.device.type != "cpu" or col.dtype != torch.int64
                or (col < 0).any() or (col >= limit).any()):
            raise ValueError("invalid two-slot input " + key)
    if data.ops.ndim != 2 or not data.ops.numel():
        raise ValueError("expected nonempty command sequences")
    count, depth = data.ops.shape
    if (count % 64 or data.initial.shape != (count, 2)
            or data.dest.shape != data.ops.shape or data.values.shape != data.ops.shape
            or data.targets.shape != (count, depth+1, 2)):
        raise ValueError("expected complete groups of 64 starts")
    if (not isinstance(logits, torch.Tensor) or not logits.is_floating_point()
            or logits.device.type != "cpu" or logits.shape != (count, depth+1, 2, 8)
            or not torch.isfinite(logits).all()):
        raise ValueError("expected finite real CPU logits for all states and slots")
    codes = 8*data.initial[:, 0] + data.initial[:, 1]
    if not (codes.reshape(-1, 64) == torch.arange(64)).all():
        raise ValueError("missing or reordered initial states")
    for col in (data.ops, data.dest, data.values):
        groups = col.reshape(-1, 64, depth)
        if not (groups == groups[:, :1]).all():
            raise ValueError("different command histories in a group")

    # Check the full reference trajectory against simultaneous old-slot values.
    before = data.targets[:, :-1]
    subtract = (before-before.flip(-1)) % 8
    change = (data.ops[..., None] != 0) & (data.dest[..., None] == torch.arange(2))
    value = torch.where(data.ops[..., None] == 1, data.values[..., None], subtract)
    if (not torch.equal(data.targets[:, 0], data.initial)
            or not torch.equal(data.targets[:, 1:], torch.where(change, value, before))):
        raise ValueError("incorrect reference state")


def _validate(row):
    if (not isinstance(row, dict) or set(row) != set(_COUNTS) | {"nll_sum", "first"}
            or not isinstance(row["first"], dict) or set(row["first"]) != set(_FIRST)):
        raise ValueError("incomplete two-slot metrics")
    first, nll = row["first"], row["nll_sum"]
    if (any(type(v) is not int or v < 0 for v in [*(row[k] for k in _COUNTS), *first.values()])
            or type(nll) not in (float, int) or not math.isfinite(nll) or nll < 0):
        raise ValueError("invalid score type, count or loss")
    count, exact, final, correct, total, groups, complete, writes, other, sub, wrong = (
        row[k] for k in _COUNTS)
    failures = count-exact
    if (not groups or count != 64*groups or total < 4*count or total % 128
            or not exact <= final <= count or not groups-complete <= failures <= 64*(groups-complete)
            or failures != sum(first.values()) or not failures <= total-correct
            or correct < 2*final or (failures == 0 and correct != total)
            or not wrong <= sub <= writes <= total//2-count or writes % 64 or sub % 64
            or not first["untouched"]+first["both"] <= other <= writes
            or first["sub"] > wrong or first["set"] > writes-sub
            or first["hold"] > total//2-count-writes or other+wrong > total-correct):
        raise ValueError("inconsistent two-slot metrics")


@torch.inference_mode()
def score(data, logits):
    """Count exact states and trajectories, including the initial two symbols.

    The first-error categories partition failed trajectories. Write and SUB
    counters include later steps even after a failure. An untouched error
    concerns the other slot at SET or SUB. SUB errors concern the target slot.
    """
    _check_batch(data, logits)
    loss = F.cross_entropy(logits.double().reshape(-1, 8), data.targets.reshape(-1), reduction="sum")
    bad = logits.argmax(dim=-1) != data.targets
    missed = bad.any(dim=-1)
    exact = ~missed.any(dim=1)
    first = (missed & (missed.cumsum(dim=1) == 1))[:, 1:]
    write, sub = data.ops != 0, data.ops == 2
    target = bad[:, 1:].gather(-1, data.dest[..., None]).squeeze(-1)
    other = bad[:, 1:].gather(-1, 1-data.dest[..., None]).squeeze(-1)
    categories = dict(initial=int(missed[:, 0].sum()), hold=int((first & ~write).sum()),
                      set=int((first & (data.ops == 1) & ~other).sum()),
                      sub=int((first & sub & ~other).sum()),
                      untouched=int((first & write & ~target).sum()),
                      both=int((first & write & target & other).sum()))
    all_starts = exact.reshape(-1, 64).all(dim=1)
    result = dict(count=len(exact), exact=int(exact.sum()), final=int((~missed[:, -1]).sum()),
                  correct=int((~bad).sum()), total=bad.numel(), nll_sum=float(loss),
                  groups=len(all_starts), complete=int(all_starts.sum()), first=categories,
                  writes=int(write.sum()), untouched_errors=int((write & other).sum()),
                  sub_total=int(sub.sum()), sub_errors=int((sub & target).sum()))
    _validate(result)
    return result


def merge(rows):
    """Pool counts over whole, possibly unequal length groups without averaging rates."""
    rows = list(rows)
    if not rows:
        raise ValueError("no two-slot metrics to pool")
    for row in rows:
        _validate(row)
    result = {key: sum(row[key] for row in rows) for key in _COUNTS}
    result["first"] = {key: sum(row["first"][key] for row in rows) for key in _FIRST}
    result["nll_sum"] = math.fsum(row["nll_sum"] for row in rows)
    _validate(result)
    return result
