"""V5-B paired input stress study. Decisions and timing on complete wirings."""
from __future__ import annotations

from collections import defaultdict
from itertools import product
from statistics import median

import numpy as np


ARMS = ("cutset", "forward", "backward", "fixed", "learned")
_FLAGS = ("fallback", "map_flip", "bit_flip", "reverse")
_STABLE = ("decision", "steps", *_FLAGS)
_CONDITIONS = ("depth", "family", "regime")
_DRAWS = 5000


def _int(value):
    return type(value) is int or isinstance(value, np.integer)


def _observations(cell):
    """Index the two passes and establish sensitivity from cutset alone."""
    rows = {}
    for r in cell["timings"]:
        arm, i, p = key = r["arm"], r["i"], r["repeat"]
        if (arm not in ARMS or not _int(i) or not 0 <= i < 10 or not _int(p) or p not in (0, 1)
                or key in rows or not _int(r["steps"]) or r["steps"] < 0
                or any(not _int(r[k]) or r[k] <= 0 for k in ("ns", "cpu_ns"))
                or any(not isinstance(r[k], (bool, np.bool_)) for k in _FLAGS)):
            raise ValueError("invalid or duplicate timed observation")
        value = r["decision"]
        if (not isinstance(value, list) or len(value) != 4 or not all(_int(v) for v in value)
                or not 0 <= value[0] < 8 or any(v not in (0, 1) for v in value[1:])):
            raise ValueError("invalid state or bit decision")
        rows[key] = r
    if len(rows) != 2*10*len(ARMS):
        raise ValueError("expected five opposite pairs on every arm and pass")
    ref = [rows["cutset", i, 0]["decision"] for i in range(10)]
    sensitive = [ref[i] != ref[i+1] for i in range(0, 10, 2)]
    for arm in ARMS:
        for i, exact in enumerate(ref):
            a, b = rows[arm, i, 0], rows[arm, i, 1]
            if any(a[k] != b[k] for k in _STABLE):
                raise ValueError("unstable decision or execution between passes")
            choice = a["decision"]
            if a["map_flip"] != (choice[0] != exact[0]) or a["bit_flip"] != (choice[1:] != exact[1:]):
                raise ValueError("recorded disagreement inconsistent with cutset")
            yield arm, a, b, sensitive[i//2]


def summarize(cells):
    """Count opposite-input sensitivity per pair, early exits per query.

    Costs include both passes. Steps, direction and decisions use pass zero
    after checking the repetition agrees.
    """
    if not cells:
        raise ValueError("empty prefix study")
    observations = {a: [] for a in ARMS}
    seen = set()
    for cell in cells:
        depth = cell["depth"]
        key = tuple(cell[k] for k in ("seed", "n", "wiring_id", *_CONDITIONS))
        if (key in seen or not _int(depth) or depth not in (2, 4, 8, 16)
                or cell["template"] != "triple"
                or cell["family"] not in ("ring", "triangle_tail", "ring_chord")
                or cell["regime"] not in ("ordinary", "relay", "biased")):
            raise ValueError("unknown or duplicate prefix condition")
        seen.add(key)
        for arm, a, b, sensitive in _observations(cell):
            observations[arm].append((a, b, a["steps"] < depth, sensitive))
    result = {}
    for arm, rows in observations.items():
        passes = [int(sum(row[p]["ns"] for row in rows)) for p in (0, 1)]
        result[arm] = dict(count=len(rows), runs=2*len(rows), ns=sum(passes), pass_ns=passes,
                           cpu_ns=int(sum(a["cpu_ns"]+b["cpu_ns"] for a, b, _, _ in rows)),
                           median_ns=float(median(r["ns"] for a, b, _, _ in rows for r in (a, b))),
                           early=int(sum(early for _, _, early, _ in rows)),
                           sensitive=int(sum(flag for _, _, _, flag in rows))//2,
                           early_sensitive=int(sum(early and flag for _, _, early, flag in rows)),
                           **{k: int(sum(a[k] for a, _, _, _ in rows)) for k in ("steps", *_FLAGS)})
    return result


def paired(cells, arm="learned", base="fixed"):
    """Elapsed and CPU ratios with paired 95% percentile intervals.

    Resample whole wirings within each seed and size. Every draw preserves
    both inputs, passes and all observed depth × family × regime combinations.
    """
    if not cells or arm == base or arm not in ARMS or base not in ARMS:
        raise ValueError("expected observations for two distinct arms")
    strata = defaultdict(lambda: defaultdict(list))
    for c in cells:
        strata[c["seed"], c["n"]][c["wiring_id"]].append(c)
    expected = set(product(*({c[k] for c in cells} for k in _CONDITIONS)))
    rng = np.random.Generator(np.random.PCG64(917900))
    pooled = np.zeros((_DRAWS+1, 2, 2))
    for key in sorted(strata):
        group = strata[key]
        blocks = []
        for wire in sorted(group):
            cells_in_wire = group[wire]
            if {tuple(c[k] for k in _CONDITIONS) for c in cells_in_wire} != expected:
                raise ValueError("incomplete prefix wiring")
            totals = summarize(cells_in_wire)
            blocks.append([[totals[a][k] for k in ("ns", "cpu_ns")] for a in (arm, base)])
        values = np.asarray(blocks, dtype=np.float64)
        draw = rng.integers(0, len(group), size=(_DRAWS, len(group)))
        pooled[0] += values.sum(axis=0)
        pooled[1:] += values[draw].sum(axis=1)
    ratios = pooled[:, 0] / pooled[:, 1]
    limits = np.percentile(ratios[1:], [2.5, 97.5], axis=0)
    return dict(zip(("ns_ratio", "cpu_ns_ratio"), np.vstack((ratios[0], limits)).T.tolist(), strict=True))
