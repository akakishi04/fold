"""Post hoc analysis of a V5-B development run. No TEST and no model selection on DEV.

python -B -m tools.formation_attribution runs/formation-dev-...
Regenerates the TRAIN and DEV inputs and checks them against the original
record. Never writes to the original development folder.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import itertools
import json
from pathlib import Path

import numpy as np

from tools import formation_development as fd


_REPLICATES = 256
_MASKS = np.array(list(itertools.combinations(range(9), 5)))


def _paired_moments(cells, arrays):
    """Keep paired families together within each size and exterior stratum."""
    d, y, p = arrays
    x = np.concatenate((d, y[..., None]), axis=-1).reshape(len(y), 64, 10)
    mass = p.reshape(len(y), 64, 1)
    centered = x - (mass * x).sum(axis=1, keepdims=True)
    moment = x.transpose(0, 2, 1) @ x / 64 + centered.transpose(0, 2, 1) @ (mass * centered)
    pairs = defaultdict(dict)
    cases = [case for cell in cells for case in cell["cases"]]
    for case, value in zip(cases, moment, strict=True):
        if case["split"] != "TRAIN":
            raise ValueError("TRAIN pairs only")
        key = case["n"], case["template"], case["pair_id"]
        if case["family"] in pairs[key]:
            raise ValueError("duplicate pair member")
        pairs[key][case["family"]] = value
    groups = defaultdict(list)
    for (n, template, _), pair in sorted(pairs.items()):
        if set(pair) != {"ring", "triangle_tail"}:
            raise ValueError("missing paired example")
        groups[n, template].append((pair["ring"] + pair["triangle_tail"]) / 2)
    return np.stack([np.stack(group) for group in groups.values()])


def _best(moment):
    """Use quadratic training scores for the resamples, check full-data choice separately."""
    a = moment[:-1, :-1] + fd.fitter._RIDGE * np.eye(9)
    b = moment[:-1, -1][_MASKS]
    matrix = a[_MASKS[:, :, None], _MASKS[:, None, :]]
    weights = np.linalg.solve(matrix, b[..., None])[..., 0]
    gain = (b * weights).sum(axis=1)
    if not np.isfinite(weights).all() or not np.isfinite(gain).all():
        raise ValueError("invalid resampled solution")
    gain[(np.abs(weights) > fd.fitter._LIMIT).any(axis=1)] = -np.inf
    if not np.isfinite(gain).any():
        raise ValueError("no admissible support in resample")
    return tuple(map(int, _MASKS[gain.argmax()]))


def _stability(pairs, seed, selected, replicates=_REPLICATES):
    if _best(pairs.mean(axis=(0, 1))) != selected:
        raise ValueError("quadratic score did not recover the TRAIN selection")
    rng = np.random.Generator(np.random.PCG64(seed + 1000000))
    strata, size = pairs.shape[:2]
    counts = Counter()
    for _ in range(replicates):
        index = rng.integers(0, size, size=(strata, size))
        means = pairs[np.arange(strata)[:, None], index].mean(axis=(0, 1))
        counts[_best(means)] += 1
    return dict(same=counts[selected], total=replicates,
                counts=[dict(terms=list(key), count=value) for key, value in sorted(counts.items())],
                inclusions=[sum(v for k, v in counts.items() if i in k) for i in range(9)])


def _read(path, descriptor):
    raw = path.read_bytes()
    if len(raw) != descriptor["bytes"] or sha256(raw).hexdigest() != descriptor["sha256"]:
        raise ValueError("original record changed")
    return json.loads(raw)


def _report(subset):
    means = {arm: float(np.mean([row["scores"][arm]["trajectory"] for row in subset]))
             for arm in ("product", "common", "fixed", "formed", "analytic")}
    return dict(count=len(subset), trajectory_means=means)


def diagnose(folder, original):
    seed = original["seed"]
    train = original["train"]
    fit = train["fit"]
    models = {arm: fd.fitter.restore(_read(folder / f"{seed}-{arm}.json", train["models"][arm]))
              for arm in fd.LEARNED}
    cells, binding = fd.data.build(seed, "TRAIN")
    if binding != train["split_hash"]:
        raise ValueError("TRAIN inputs changed")
    arrays, _, _ = fd._teach(cells)
    if any(fd.fitter.restore(fit[arm]) != models[arm] for arm in fd.LEARNED):
        raise ValueError("training record changed")
    pairs = _paired_moments(cells, arrays)
    if pairs.shape != (4, 48, 10, 10):
        raise ValueError("expected four strata of 48 pairs")
    stability = _stability(pairs, seed, models["formed"][0])
    # Refit the intersection from scratch. Holding the old weights fixed
    # would mix the missing term's contribution with that of correlated terms.
    common = tuple(sorted(set(models["fixed"][0]) & set(models["formed"][0])))
    if common != (0, 1, 3, 7):
        raise ValueError("analysis scoped to observed common four terms")
    gram, rhs = fd.fitter._normal_equations(*arrays)
    weights = np.linalg.solve(gram[np.ix_(common, common)], rhs[list(common)])
    models["common"] = common, tuple(map(float, weights))
    rows = _read(folder / f"{seed}-scores.json", original["scores"])
    groups, digest = fd.data.build(seed, "DEV")
    if digest != original["dev_hash"]:
        raise ValueError("DEV inputs changed")
    by_id = {r["id"]: r for r in rows if r["group"] == "same_combined"}
    primary = []
    for cell in groups:
        if fd._bucket(cell) != "same_combined":
            continue
        exact = fd._compile("cutset", cell, {})
        plans = {a: fd.op.compile_formation(cell["n"], cell["edges"], *model) for a, model in models.items()}
        for case in cell["cases"]:
            row = by_id.pop(case["id"])
            reference = fd._execute("cutset", exact, case)
            for name, plan in plans.items():
                score = fd._errors(fd._execute("formed", plan, case), reference)
                if name == "common":
                    row["scores"][name] = score
                else:
                    for k, value in score.items():
                        fd._close(value, row["scores"][name][k])
            primary.append(row)
    if by_id or len(primary) != 288:
        raise ValueError("incomplete primary comparison")
    matched = [r for r in primary if r["depth"] == 1 and r["template"] != "concentrated"]
    if len(matched) != 64:
        raise ValueError("incomplete depth/template match")
    return dict(seed=seed, selected=models["formed"][0], common=common, stability=stability,
                primary=_report(primary), matched=_report(matched))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    manifest = json.loads((folder / "manifest.json").read_bytes())
    if (manifest["experiment_id"] != fd.data.DOMAIN or manifest["native_test"] is not False
            or tuple(record["seed"] for record in manifest["seeds"]) != fd.data.SEEDS):
        raise ValueError("expected the formation development study")
    sources = [Path(module.__file__).resolve() for module in
               (fd.data, fd.op, fd.fitter, fd.replay, fd.kernels, fd)]
    hashes = {str(path.relative_to(fd.ROOT)): sha256(path.read_bytes()).hexdigest() for path in sources}
    if manifest["source_files"] != hashes:
        raise ValueError("source changed")
    result = [diagnose(folder, record) for record in manifest["seeds"]]
    print(json.dumps(result, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
