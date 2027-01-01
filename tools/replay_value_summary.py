"""V5-B developer report from aggregate quality cells and scalar timing rows."""
from __future__ import annotations

from collections import defaultdict
import math
from statistics import median

import numpy as np


_SCORED = ("product", "dual", "simple", "learned")
_TIMED = (*_SCORED, "cutset")
_COMPARATORS = ("dual", "simple")
_METRICS = ("loss_difference", "reroute_ratio", "ns_ratio", "cpu_ns_ratio")


def summarize(cells):
    """Pool scores by task count. Replayed rows stay in the denominator."""
    if not cells:
        raise ValueError("no quality cells")
    result = {}
    for arm in _SCORED:
        rows = [c["scores"][arm] for c in cells]
        if any(r["count"] <= 0 for r in rows):
            raise ValueError("empty quality cell")
        counts = {k: int(sum(r[k] for r in rows)) for k in ("count", "reroutes", "map_flip", "bit_flip")}
        means = {k: math.fsum(r[k] * r["count"] for r in rows) / counts["count"]
                 for k in ("map_loss", "bit_loss", "loss")}
        if not all(map(math.isfinite, means.values())):
            raise ValueError("invalid quality metric")
        result[arm] = {**counts, **means}
    return result


def timing(cells):
    """Pool actual per-query runs including both passes. Setup remains separate."""
    times = defaultdict(list)
    setups = defaultdict(int)
    for cell in cells:
        for row in cell["timings"]:
            if row["repeat"] not in (0, 1) or row["ns"] <= 0 or row["cpu_ns"] <= 0:
                raise ValueError("invalid scalar timing")
            times[row["arm"]].append(row)
        for entry in cell["setup"]:
            setups[entry["arm"]] += entry["ns"]
    if set(times) != set(_TIMED) or set(setups) != set(_TIMED):
        raise ValueError("expected timing and setup for all arms")
    result = {}
    for arm in _TIMED:
        rows = times[arm]
        passes = [int(sum(r["ns"] for r in rows if r["repeat"] == p)) for p in (0, 1)]
        result[arm] = dict(ns=sum(passes), cpu_ns=int(sum(r["cpu_ns"] for r in rows)),
                           setup_ns=int(setups[arm]), runs=len(rows),
                           reroutes=int(sum(r["rerouted"] for r in rows)),
                           median_ns=float(median(r["ns"] for r in rows)), pass_ns=passes)
    return result


def _block(cells):
    """All four matched depth/template conditions travel together."""
    arms = ("learned", *_COMPARATORS)
    scores, times = summarize(cells), timing(cells)
    for cell in cells:
        if len({cell["scores"][a]["count"] for a in arms}) != 1:
            raise ValueError("quality populations differ between arms")
        timed = [(r["i"], r["repeat"]) for r in cell["timings"] if r["arm"] == "learned"]
        if (len(set(timed)) != len(timed) or not timed
                or any(sorted(timed) != sorted((r["i"], r["repeat"]) for r in cell["timings"]
                                              if r["arm"] == a) for a in _COMPARATORS)):
            raise ValueError("timing populations differ between arms")
    return [[scores[a]["count"], scores[a]["count"] * scores[a]["loss"], scores[a]["reroutes"],
             times[a]["ns"], times[a]["cpu_ns"]] for a in arms]


def paired(cells):
    """Paired 95% percentile intervals on pooled DEV, conditional on trained seeds.

    Resample complete wirings within each seed and size. Reuse the same draw
    across arms, including the timing subsample. Take ratios after pooling.
    """
    strata = defaultdict(lambda: defaultdict(dict))
    for cell in cells:
        if cell["stage"] != "DEV" or cell["family"] != "ring_chord":
            raise ValueError("paired intervals require the primary DEV cohort")
        block = strata[cell["seed"], cell["n"]][cell["wiring_id"]]
        key = cell["depth"], cell["template"]
        if key in block:
            raise ValueError("duplicate wiring condition")
        block[key] = cell
    expected = {(d, t) for d in (2, 4) for t in ("pair_cycle", "triple")}
    if not strata or any(set(b) != expected for group in strata.values() for b in group.values()):
        raise ValueError("incomplete DEV wiring")
    rng = np.random.Generator(np.random.PCG64(914900))
    pooled = np.zeros((5001, 3, 5))
    for key in sorted(strata):
        group = strata[key]
        values = np.array([_block([group[i][k] for k in sorted(expected)]) for i in sorted(group)])
        indices = rng.integers(0, len(group), size=(5000, len(group)))
        pooled[0] += values.sum(axis=0)
        pooled[1:] += values[indices].sum(axis=1)
    learned = pooled[:, 0]
    report = {}
    for j, arm in enumerate(_COMPARATORS, 1):
        base = pooled[:, j]
        if np.any(base[:, 2:] <= 0):
            raise ValueError("zero denominator in paired resampling")
        delta = learned[:, 1] / learned[:, 0] - base[:, 1] / base[:, 0]
        values = np.column_stack((delta, learned[:, 2:] / base[:, 2:]))
        limits = np.percentile(values[1:], [2.5, 97.5], axis=0)
        report[arm] = dict(zip(_METRICS, np.vstack((values[0], limits)).T.tolist(), strict=True))
    return report
