"""V5-B backward development. Compare timed decisions on paired wirings."""
from __future__ import annotations

from collections import defaultdict
from statistics import median

import numpy as np


ARMS = ("cutset", "dual", "forward", "tail2", "backward")
_TEMPLATES = ("pair_cycle", "triple")
_FLAGS = ("fallback", "map_flip", "bit_flip")
_RATIOS = ("ns_ratio", "cpu_ns_ratio", "steps_ratio")
_DRAWS = 5000


def _int(x):
    return type(x) is int or isinstance(x, np.integer)


def _collect(cell, rows):
    """Validate both passes and attach depth to each observation."""
    seen = {arm: ({}, {}) for arm in ARMS}
    for row in cell["timings"]:
        arm, i, p = row["arm"], row["i"], row["repeat"]
        if (arm not in seen or not _int(i) or i < 0 or not _int(p) or p not in (0, 1)
                or i in seen[arm][p] or not _int(row["steps"]) or row["steps"] < 0
                or any(not _int(row[k]) or row[k] <= 0 for k in ("ns", "cpu_ns"))
                or any(not isinstance(row[k], (bool, np.bool_)) for k in _FLAGS)):
            raise ValueError("invalid or duplicate timing record")
        decision = row["decision"]
        if (not isinstance(decision, list) or len(decision) != 4
                or not all(_int(v) for v in decision) or not 0 <= decision[0] < 8
                or any(v not in (0, 1) for v in decision[1:])):
            raise ValueError("invalid state or bit decision")
        seen[arm][p][i] = (decision, row["steps"], *(row[k] for k in _FLAGS))
        rows[arm].append((row, cell["depth"]))
    reference = seen["cutset"][0]
    if not reference or set(reference) != set(range(len(reference))):
        raise ValueError("missing or nonconsecutive query indices")
    for first, second in seen.values():
        if first.keys() != reference.keys() or first != second:
            raise ValueError("unpaired queries or unstable decisions")
        for i, (decision, _, _, map_flip, bit_flip) in first.items():
            exact = reference[i][0]
            if map_flip != (decision[0] != exact[0]) or bit_flip != (decision[1:] != exact[1:]):
                raise ValueError("disagreement flags inconsistent with cutset")


def summarize(cells):
    """Sum measured costs over two passes and count decisions only once."""
    if not cells:
        raise ValueError("empty backward study")
    rows = {arm: [] for arm in ARMS}
    keys = set()
    for cell in cells:
        key = (cell["seed"], cell["n"], cell["wiring_id"], cell["depth"], cell["template"])
        if (cell["depth"] not in (2, 4, 8, 16) or cell["template"] not in _TEMPLATES
                or key in keys):
            raise ValueError("unknown or repeated condition")
        keys.add(key)
        _collect(cell, rows)
    result = {}
    for arm, timed in rows.items():
        unique = [(r, depth) for r, depth in timed if r["repeat"] == 0]
        passes = [int(sum(r["ns"] for r, _ in timed if r["repeat"] == p)) for p in (0, 1)]
        result[arm] = dict(count=len(unique), runs=len(timed), ns=sum(passes),
                           cpu_ns=int(sum(r["cpu_ns"] for r, _ in timed)),
                           steps=int(sum(r["steps"] for r, _ in unique)),
                           early=int(sum(r["steps"] < depth for r, depth in unique)),
                           median_ns=float(median(r["ns"] for r, _ in timed)), pass_ns=passes,
                           **{k: int(sum(r[k] for r, _ in unique)) for k in _FLAGS})
    return result


def paired(cells, arm="backward", base="forward"):
    """Return ratios of pooled sums and 95% paired bootstrap intervals.

    Every observed depth and both templates travel together. Resample
    wirings with replacement within each observed (seed, size) stratum.
    """
    if not cells or arm == base or arm not in ARMS or base not in ARMS:
        raise ValueError("expected observations for two distinct arms")
    strata = defaultdict(lambda: defaultdict(list))
    for cell in cells:
        strata[cell["seed"], cell["n"]][cell["wiring_id"]].append(cell)
    expected = {(c["depth"], t) for c in cells for t in _TEMPLATES}
    rng = np.random.Generator(np.random.PCG64(916900))
    pooled = np.zeros((_DRAWS+1, 2, 3))
    for key in sorted(strata):
        group = strata[key]
        blocks = []
        for wire in sorted(group):
            block = group[wire]
            if {(c["depth"], c["template"]) for c in block} != expected:
                raise ValueError("incomplete depth or template coverage")
            totals = summarize(block)
            blocks.append([[totals[a][k] for k in ("ns", "cpu_ns", "steps")] for a in (arm, base)])
        values = np.asarray(blocks, dtype=np.float64)
        draw = rng.integers(0, len(group), size=(_DRAWS, len(group)))
        pooled[0] += values.sum(axis=0)
        pooled[1:] += values[draw].sum(axis=1)
    if np.any(pooled[:, 1] <= 0):
        raise ValueError("undefined paired ratio")
    ratios = pooled[:, 0] / pooled[:, 1]
    limits = np.percentile(ratios[1:], [2.5, 97.5], axis=0)
    return dict(zip(_RATIOS, np.vstack((ratios[0], limits)).T.tolist(), strict=True))
