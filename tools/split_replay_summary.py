"""V5-B split replay development. Compare any two arms on paired DEV wirings."""
from __future__ import annotations

from collections import defaultdict
import math
from statistics import median

import numpy as np


_MEANS = ("loss", "map_loss", "bit_loss")
_FLIPS = ("map_flip", "bit_flip")
_METRICS = tuple(k + "_difference" for k in (*_MEANS, *_FLIPS)) + (
    "reroute_ratio", "ns_ratio", "cpu_ns_ratio")
_CONDITIONS = {(d, t) for d in (2, 4) for t in ("pair_cycle", "triple")}
_DRAWS = 5000


def _integer(x):
    return type(x) is int or isinstance(x, np.integer)


def summarize(cells):
    """Pool means by task count, including every replayed query."""
    if not cells or not cells[0]["scores"]:
        raise ValueError("empty score population")
    arms = cells[0]["scores"].keys()
    for cell in cells:
        scores = cell["scores"]
        if scores.keys() != arms or len({s["count"] for s in scores.values()}) != 1:
            raise ValueError("unmatched quality arms or counts")
        for row in scores.values():
            n = row["count"]
            if (not _integer(n) or n <= 0
                    or any(not _integer(row[k]) or not 0 <= row[k] <= n for k in (*_FLIPS, "reroutes"))
                    or any(not math.isfinite(row[k]) or row[k] < 0 for k in _MEANS)):
                raise ValueError("invalid quality observation")
    result = {}
    for arm in arms:
        rows = [c["scores"][arm] for c in cells]
        counts = {k: int(sum(r[k] for r in rows)) for k in ("count", "reroutes", *_FLIPS)}
        means = {k: math.fsum(r[k]*r["count"] for r in rows)/counts["count"] for k in _MEANS}
        result[arm] = {**counts, **means}
    return result


def timing(cells):
    """Match rows across arms and both passes, accounting separately for setup."""
    if not cells or not cells[0]["setup"]:
        raise ValueError("empty timing population")
    arms = tuple(row["arm"] for row in cells[0]["setup"])
    times = {a: [] for a in arms}
    setups = defaultdict(int)
    if not cells[0]["timings"]:
        raise ValueError("empty timing rows")
    counters = tuple(k for k in ("steps", "full") if k in cells[0]["timings"][0])
    for cell in cells:
        setup = cell["setup"]
        if len(setup) != len(times) or {row["arm"] for row in setup} != times.keys():
            raise ValueError("missing or duplicate setup")
        for row in setup:
            if not _integer(row["ns"]) or row["ns"] < 0:
                raise ValueError("invalid setup time")
            setups[row["arm"]] += row["ns"]
        scores = cell.get("scores")
        if scores is not None and scores.keys() != times.keys():
            raise ValueError("unmatched score and timing arms")
        seen = {a: ({}, {}) for a in arms}
        for row in cell["timings"]:
            arm, i, p = row["arm"], row["i"], row["repeat"]
            if (arm not in times or not _integer(i) or i < 0 or not _integer(p) or p not in (0, 1)
                    or (scores is not None and i >= scores[arm]["count"]) or i in seen[arm][p]
                    or any(not _integer(row[k]) or row[k] <= 0 for k in ("ns", "cpu_ns"))
                    or not isinstance(row["rerouted"], (bool, np.bool_))):
                raise ValueError("invalid or duplicate timed row")
            if (any((k in row) != (k in counters) for k in ("steps", "full"))
                    or ("steps" in row and (not _integer(row["steps"]) or row["steps"] < 0))
                    or ("full" in row and not isinstance(row["full"], (bool, np.bool_)))):
                raise ValueError("inconsistent replay counters")
            seen[arm][p][i] = (row["rerouted"], row.get("steps"), row.get("full"))
            times[arm].append(row)
        queries = seen[arms[0]][0].keys()
        if not queries or any(x.keys() != queries or x != y for x, y in seen.values()):
            raise ValueError("unpaired timing rows or unstable replay decision")
    result = {}
    for arm, rows in times.items():
        passes = [int(sum(r["ns"] for r in rows if r["repeat"] == p)) for p in (0, 1)]
        result[arm] = dict(ns=sum(passes), cpu_ns=int(sum(r["cpu_ns"] for r in rows)),
                           setup_ns=int(setups[arm]), runs=len(rows),
                           reroutes=int(sum(r["rerouted"] for r in rows)),
                           median_ns=float(median(r["ns"] for r in rows)), pass_ns=passes)
        for key in counters:
            result[arm][key] = int(sum(r[key] for r in rows))
    return result


def _block(cells, arms):
    scores, times = summarize(cells), timing(cells)
    values = []
    for arm in arms:
        s, t = scores[arm], times[arm]
        n = s["count"]
        values.append([n, *(n*s[k] for k in _MEANS), *(s[k] for k in _FLIPS),
                       s["reroutes"], t["ns"], t["cpu_ns"]])
    return values


def paired(cells, arm, base="dual"):
    """Return [estimate, 2.5%, 97.5%] for arm minus or divided by base.

    Flip differences are fractions of all queries. Resample complete wirings
    within each seed and size, preserving paired arms, depths and templates.
    The percentile intervals are conditional on the fitted models.
    """
    if not cells or arm == base or not {arm, base} <= cells[0]["scores"].keys():
        raise ValueError("expected two distinct scored arms")
    strata = defaultdict(lambda: defaultdict(dict))
    for cell in cells:
        if (cell["stage"] != "DEV" or cell["family"] != "ring_chord"
                or cell["scores"].keys() != cells[0]["scores"].keys()):
            raise ValueError("expected the same arms on primary DEV")
        block = strata[cell["seed"], cell["n"]][cell["wiring_id"]]
        key = cell["depth"], cell["template"]
        if key in block:
            raise ValueError("duplicate wiring condition")
        block[key] = cell
    seeds = {s for s, _ in strata}
    sizes = {n for _, n in strata}
    if (len(strata) != len(seeds)*len(sizes)
            or any(b.keys() != _CONDITIONS for group in strata.values() for b in group.values())):
        raise ValueError("incomplete stratum or wiring")
    rng = np.random.Generator(np.random.PCG64(914900))
    pooled = np.zeros((_DRAWS+1, 2, 1+len(_METRICS)))
    for key in sorted(strata):
        group = strata[key]
        blocks = np.array([_block([group[i][k] for k in sorted(_CONDITIONS)], (arm, base))
                           for i in sorted(group)])
        idx = rng.integers(0, len(group), size=(_DRAWS, len(group)))
        pooled[0] += blocks.sum(axis=0)
        pooled[1:] += blocks[idx].sum(axis=1)
    trial, control = pooled[:, 0], pooled[:, 1]
    if np.any(control[:, -3:] <= 0):
        raise ValueError("undefined paired ratio")
    differences = (trial[:, 1:-3] - control[:, 1:-3]) / control[:, :1]
    values = np.column_stack((differences, trial[:, -3:] / control[:, -3:]))
    limits = np.percentile(values[1:], [2.5, 97.5], axis=0)
    return dict(zip(_METRICS, np.vstack((values[0], limits)).T.tolist(), strict=True))
