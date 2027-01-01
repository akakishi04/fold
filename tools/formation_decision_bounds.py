"""After scoring, bound the scope for a better selector on the same DEV tasks.

No learned record or mask ID is exported. Minima calculated with the answers
are descriptive lower bounds on loss for THIS finite set, never a deployable
selector. This diagnostic is not part of training, timing or acceptance.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from tools import formation_decision_development as dev


def bounds(loss, eligible):
    """Rows are tasks, columns are frozen candidates. Never return winners."""
    if (loss.ndim != 2 or not loss.size or eligible.shape != (loss.shape[1],)
            or eligible.dtype != np.bool_ or not eligible.any()
            or not np.isfinite(loss).all() or np.any(loss < 0)):
        raise ValueError("expected nonnegative losses and a nonempty candidate set")
    group = loss[:, eligible]
    return dict(best_single=float(group.mean(axis=0).min()),
                separate_per_task=float(group.min(axis=1).mean()))


def analyze(folder, result):
    seed = result["seed"]
    train = result["train"]
    fit, digest = dev.inputs.build(seed, "FIT")
    if digest != train["fit_hash"]:
        raise ValueError("FIT changed")
    arrays, _, _ = dev.fd._teach(fit)
    candidates = dev.pool.pool(*arrays)
    baseline = train["selection"]
    if len(candidates) != len(baseline["candidates"]):
        raise ValueError("pool size changed")
    for record, saved in zip(candidates, baseline["candidates"], strict=True):
        if record["terms"] != saved["terms"] or record["objective"] != saved["objective"]:
            raise ValueError("FIT result changed")
    costs = np.array([item["cost"] for item in baseline["candidates"]])
    limited = costs <= baseline["selected"]["fixed"]["cost"]
    if int(limited.sum()) != baseline["eligible"]:
        raise ValueError("eligibility changed")
    dev_cells, binding = dev.inputs.build(seed, "DEV")
    if binding != result["dev_hash"]:
        raise ValueError("DEV changed")
    raw = (folder / f"{seed}-scores.json").read_bytes()
    if sha256(raw).hexdigest() != result["scores"]["sha256"]:
        raise ValueError("DEV scores changed")
    scores = {r["id"]: r["scores"] for r in json.loads(raw) if r["group"] == dev.PRIMARY}
    index = {tuple(record["terms"]): i for i, record in enumerate(candidates)}
    chosen = {arm: index[tuple(record["terms"])] for arm, record in baseline["selected"].items()}
    values = []
    for cell in dev_cells:
        if cell["n"] == 16 or cell["family"] != "ring_chord":
            continue
        args = cell["n"], cell["edges"]
        exact = dev.fd.kernels.compile_plan("cutset", *args)
        plans = [dev.fd.op.compile_formation(*args, *dev.fd.fitter.restore(c)) for c in candidates]
        for case in cell["cases"]:
            if dev._group(cell, case) != dev.PRIMARY:
                continue
            archived = scores.pop(case["id"])
            query = dev.inputs.bank(case)
            truth = np.asarray(dev.fd.replay._trajectory(case, exact)["outputs"][-1])
            predicted = np.array([dev.fd.replay._trajectory(case, plan)["outputs"][-1] for plan in plans])
            summary = dev.decisions.evaluate(truth, predicted, query)
            for arm, pos in chosen.items():
                for key, data in summary.items():
                    if not np.isclose(data[pos], archived[arm][key], rtol=0., atol=1.e-15):
                        raise ValueError("frozen candidate did not reproduce score")
            values.append(dev._regret(summary))
    if scores or len(values) != 256:
        raise ValueError("primary cohort changed")
    loss = np.stack(values)
    return dict(seed=seed, cases=len(loss), candidates=len(candidates), eligible=int(limited.sum()),
                limited=bounds(loss, limited), unrestricted=bounds(loss, np.ones_like(limited)))


def main():
    start = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    manifest = json.loads((folder / "manifest.json").read_bytes())
    if (manifest["experiment_id"] != dev.inputs.DOMAIN or manifest["native_test"] is not False
            or tuple(r["seed"] for r in manifest["seeds"]) != dev.inputs.SEEDS):
        raise ValueError("expected decision-development evidence")
    for name, digest in manifest["source_files"].items():
        path = (dev.fd.ROOT / name).resolve()
        if not path.is_relative_to(dev.fd.ROOT) or sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("scoring source changed")
    for record in manifest["seeds"]:
        print(json.dumps(analyze(folder, record), allow_nan=False), flush=True)
    print("seconds", perf_counter() - start)


if __name__ == "__main__":
    main()
