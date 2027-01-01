"""V5-B paired responses. Aggregate all eleven signs and resample wirings."""
from __future__ import annotations

from collections import defaultdict
from itertools import product
import math

import numpy as np


_COUNTS = ("count", "flip_count", "pairs_wrong", "resolved", "eligible")
_MEANS = ("direction", "relative", "log_gain")
_COORDS = ("seed", "n", "wiring_id", "depth", "regime")
_DRAWS = 5000
_READOUTS = 11


def _integer(value):
    return type(value) is int or isinstance(value, np.integer)


def _validate_score(row):
    if not isinstance(row, dict) or any(not _integer(row.get(k)) or row[k] < 0 for k in _COUNTS):
        raise ValueError("invalid response count")
    count, flips, wrong, resolved, eligible = (int(row[k]) for k in _COUNTS)
    if (not count or wrong > count or not wrong <= flips <= _READOUTS*wrong
            or not resolved <= min(flips, eligible)
            or flips-resolved > _READOUTS*count-eligible):
        raise ValueError("inconsistent pair or readout counts")
    for key in _MEANS:
        value = row.get(key+"_sum")
        if (not (_integer(value) or isinstance(value, (float, np.floating)))
                or not math.isfinite(value) or value < 0):
            raise ValueError("invalid response error sum")
    if row["direction_sum"] > count:
        raise ValueError("angular error exceeds one per pair")


def _validate(cells):
    if not cells:
        raise ValueError("empty response study")
    arms = None
    seen = set()
    for c in cells:
        key = tuple(c.get(k) for k in _COORDS)
        if (any(not _integer(v) or v < 0 for v in key[:-1]) or not c["depth"] or not c["n"]
                or key[-1] not in ("ordinary", "strong") or key in seen):
            raise ValueError("invalid or duplicate response coordinates")
        seen.add(key)
        scores = c.get("scores")
        if not isinstance(scores, dict) or not scores:
            raise ValueError("expected response scores")
        if arms is None:
            arms = scores.keys()
            if any(not isinstance(a, str) or not a for a in arms):
                raise ValueError("expected named response arms")
        if scores.keys() != arms:
            raise ValueError("missing or unexpected response arm")
        for row in scores.values():
            _validate_score(row)
        if len({(row["count"], row["eligible"]) for row in scores.values()}) != 1:
            raise ValueError("unmatched pairs or eligible readouts")
    return arms


def _pool(cells, arm):
    rows = [c["scores"][arm] for c in cells]
    total = {k: sum(int(r[k]) for r in rows) for k in _COUNTS}
    count = total["count"]
    for key in _MEANS:
        total[key] = math.fsum(r[key+"_sum"] for r in rows)/count
    total["flip_rate"] = total["flip_count"]/(_READOUTS*count)
    return total


def summarize(cells):
    """Weight errors by pairs, charging all readouts in the flip denominator."""
    arms = _validate(cells)
    return {arm: _pool(cells, arm) for arm in arms}


def paired(cells, arm="learned", base="paths"):
    """Pooled arm-minus-base estimates followed by paired 95% percentile limits.

    Within each seed and size, each complete wiring carries every selected
    depth and regime together. Both arms receive exactly the same draw.
    """
    arms = _validate(cells)
    if arm == base or arm not in arms or base not in arms:
        raise ValueError("expected two distinct response arms")
    strata = defaultdict(lambda: defaultdict(list))
    for c in cells:
        strata[c["seed"], c["n"]][c["wiring_id"]].append(c)
    expected = set(product({c["depth"] for c in cells}, {c["regime"] for c in cells}))
    rng = np.random.Generator(np.random.PCG64(919900))
    pooled = np.zeros((_DRAWS+1, 4))
    for key in sorted(strata):
        group = strata[key]
        blocks = []
        for wire in sorted(group):
            block = group[wire]
            if {(c["depth"], c["regime"]) for c in block} != expected:
                raise ValueError("incomplete depth or regime coverage")
            rows = [c["scores"] for c in block]
            pairs = sum(int(r[base]["count"]) for r in rows)
            delta = [math.fsum(float(r[arm][k])-float(r[base][k]) for r in rows)
                     for k in ("direction_sum", "relative_sum", "flip_count")]
            blocks.append([pairs, *delta])
        values = np.asarray(blocks, dtype=np.float64)
        indices = rng.integers(len(group), size=(_DRAWS, len(group)))
        pooled[0] += values.sum(axis=0)
        pooled[1:] += values[indices].sum(axis=1)
    differences = pooled[:, 1:]/pooled[:, :1]
    differences[:, 2] /= _READOUTS
    if not np.isfinite(differences).all():
        raise ValueError("nonfinite paired response")
    bounds = np.percentile(differences[1:], [2.5, 97.5], axis=0)
    names = ("direction_difference", "relative_difference", "flip_rate_difference")
    return dict(zip(names, np.vstack((differences[0], bounds)).T.tolist(), strict=True))
