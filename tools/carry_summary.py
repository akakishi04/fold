"""V5-B paired decision and sensitivity errors, with complete-wiring resampling."""
from __future__ import annotations

from collections import defaultdict
from itertools import product
from statistics import median

import numpy as np


ARMS = ("forward", "backward", "product", "bare", "paths", "shuffled", "learned", "reduced")
_COORDS = ("seed", "n", "wiring_id", "stage", "family", "depth", "regime")
_DRAWS = 5000


def _integer(x):
    return type(x) is int or isinstance(x, np.integer)


def _pairs(cell):
    """Index both passes by query. Each pair differs only at the input."""
    rows = {}
    for r in cell["timings"]:
        arm, i, repeat = key = r["arm"], r["i"], r["repeat"]
        if (arm not in ARMS or not _integer(i) or i < 0
                or not _integer(repeat) or repeat not in (0, 1) or key in rows
                or not _integer(r["steps"]) or r["steps"] < 0
                or any(not _integer(r[k]) or r[k] <= 0 for k in ("ns", "cpu_ns"))):
            raise ValueError("invalid or duplicate timing")
        d = r["decision"]
        if (not isinstance(d, list) or len(d) != 4 or not all(_integer(v) for v in d)
                or not 0 <= d[0] < 8 or any(v not in (0, 1) for v in d[1:])):
            raise ValueError("invalid decision")
        rows[key] = r
    size, remainder = divmod(len(rows), len(ARMS)*2)
    if (not size or size % 2 or remainder
            or any(i >= size for _, i, _ in rows)):
        raise ValueError("expected complete paired query coverage on all arms")
    # The number of distinct in-range keys exhausts the Cartesian product.
    for i in range(0, size, 2):
        exact = [rows["forward", j, 0]["decision"] for j in (i, i+1)]
        for arm in ARMS:
            first = [rows[arm, j, 0] for j in (i, i+1)]
            second = [rows[arm, j, 1] for j in (i, i+1)]
            for a, b in zip(first, second, strict=True):
                if a["decision"] != b["decision"] or a["steps"] != b["steps"]:
                    raise ValueError("unstable decision or work between passes")
            yield arm, exact, first, second


def summarize(cells):
    """Count outcomes once per query or pair, charging times for both passes."""
    if not cells:
        raise ValueError("empty carry study")
    totals = {arm: dict(count=0, steps=0, map_flip=0, bit_flip=0, any_flip=0, pair_fail=0,
                        sensitive=0, predicted_sensitive=0, false_change=0, missed_change=0,
                        cpu_ns=0, pass_ns=[0, 0]) for arm in ARMS}
    elapsed = {arm: [] for arm in ARMS}
    seen = set()
    for cell in cells:
        key = tuple(cell[k] for k in _COORDS)
        if (key in seen or cell["regime"] not in ("carry", "reset")
                or not _integer(cell["depth"]) or cell["depth"] < 1):
            raise ValueError("duplicate or invalid cell")
        seen.add(key)
        for arm, ref, first, second in _pairs(cell):
            t = totals[arm]
            t["count"] += 2
            choices = [r["decision"] for r in first]
            sensitive = ref[0] != ref[1]
            predicted = choices[0] != choices[1]
            t["sensitive"] += int(sensitive)
            t["predicted_sensitive"] += int(predicted)
            t["false_change"] += int(predicted and not sensitive)
            t["missed_change"] += int(sensitive and not predicted)
            t["pair_fail"] += int(ref != choices)
            for exact, row in zip(ref, first, strict=True):
                choice = row["decision"]
                t["map_flip"] += int(exact[0] != choice[0])
                t["bit_flip"] += int(exact[1:] != choice[1:])
                t["any_flip"] += int(exact != choice)
                t["steps"] += int(row["steps"])
            for p, rows in enumerate((first, second)):
                for r in rows:
                    t["pass_ns"][p] += int(r["ns"])
                    t["cpu_ns"] += int(r["cpu_ns"])
                    elapsed[arm].append(int(r["ns"]))
    for arm, t in totals.items():
        t.update(runs=len(elapsed[arm]), ns=sum(t["pass_ns"]), median_ns=float(median(elapsed[arm])))
    return totals


def paired(cells, arm="learned", base="paths"):
    """Compare arm minus base for pair failure rates and arm/base for time.

    Return the pooled estimate followed by paired 95% percentile limits.
    Each draw preserves a wiring's complete pairs, depths, regimes and passes.
    The training seed and size define resampling strata.
    """
    if not cells or arm == base or arm not in ARMS or base not in ARMS:
        raise ValueError("expected two distinct arms and nonempty cells")
    strata = defaultdict(lambda: defaultdict(list))
    for c in cells:
        strata[c["seed"], c["n"]][c["wiring_id"]].append(c)
    expected = set(product({c["depth"] for c in cells}, {c["regime"] for c in cells}))
    rng = np.random.Generator(np.random.PCG64(918900))
    pooled = np.zeros((_DRAWS+1, 2, 4))
    for key in sorted(strata):
        wires = strata[key]
        blocks = []
        for w in sorted(wires):
            block = wires[w]
            if len(block) != len(expected) or {(c["depth"], c["regime"]) for c in block} != expected:
                raise ValueError("incomplete or repeated wiring conditions")
            totals = summarize(block)
            blocks.append([[totals[a]["count"]//2, totals[a]["pair_fail"],
                            totals[a]["ns"], totals[a]["cpu_ns"]] for a in (arm, base)])
        values = np.asarray(blocks, dtype=np.float64)
        indices = rng.integers(len(wires), size=(_DRAWS, len(wires)))
        pooled[0] += values.sum(axis=0)
        pooled[1:] += values[indices].sum(axis=1)
    trial, control = pooled[:, 0], pooled[:, 1]
    differences = (trial[:, 1]-control[:, 1])/control[:, 0]
    statistics = np.column_stack((differences, trial[:, 2:]/control[:, 2:]))
    limits = np.percentile(statistics[1:], [2.5, 97.5], axis=0)
    names = ("pair_failure_difference", "ns_ratio", "cpu_ns_ratio")
    return dict(zip(names, np.vstack((statistics[0], limits)).T.tolist(), strict=True))
