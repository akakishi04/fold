"""V5-B developer experiment. Fit on local factors, then evaluate paired decisions."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter_ns as clock, thread_time_ns
import uuid

import numpy as np

from fold_lm.v05_benchmarks import carry_inputs as inputs, carry_operator as op, carry_exact
from fold_lm.v05_benchmarks import c371_route_experiment as route
from fold_lm.v05_benchmarks import backward_decision as reference
from fold_lm.v05_benchmarks import replay_value
from tools import carry_summary as summary
from tools import replay_value_development as core


ROOT = core.ROOT
KEYS = ("seed", "stage", "n", "wiring_id", "depth", "family", "regime", "digest")
TOTAL = {"FIT": 4096, "DEV": 1536, "CHECK": 384}
COMPARISONS = ("paths", "shuffled", "product", "reduced")


def fit(seed):
    examples, labels, ids = [], [], []
    for cell in inputs.generate(seed, "FIT"):
        plan = op.compile_plan(cell["n"], cell["edges"])
        teacher = route.compile_plan("cutset", cell["n"], cell["edges"])
        rows = cell["features"][:, 0]
        examples.append(plan.features(rows))
        labels.append(op.teacher(teacher, rows))
        ids.append(cell["digest"])
    x, y = np.concatenate(examples), np.concatenate(labels)
    if len(x) != TOTAL["FIT"]:
        raise ValueError("FIT coverage")
    perm = np.random.default_rng(seed+21).permutation(len(y))
    weights = {"learned": op.fit(x, y), "shuffled": op.fit(x, y[perm])}
    return weights, dict(inputs_sha256=core._binding(ids), fit_bytes=x.nbytes+y.nbytes,
                         examples=len(x), squared_error={arm: float(np.mean((x @ w-y)**2))
                                                        for arm, w in weights.items()})


def _order(i, rep):
    # Even-order balanced Latin square, including reversed second pass.
    offsets = (0, 1, -1, 2, -2, 3, -3, 4)
    return [summary.ARMS[(i+j) % 8] for j in (offsets[::-1] if rep else offsets)]


def compile_arm(cell, arm):
    args = cell["n"], cell["edges"]
    if arm in ("forward", "backward", "product"):
        return route.compile_plan("product" if arm == "product" else "cutset", *args), None
    return op.compile_plan(*args), carry_exact.compile_plan(*args) if arm == "reduced" else None


def execute(task, arm, plans, weights):
    plan, exact = plans
    if arm in ("forward", "backward"):
        result = getattr(reference, arm)(task, plan)
        winner, bits = result["decision"]
        return [winner, *bits], result["steps"]
    if arm == "product":
        top, bits = reference.decision(route._trajectory(task, plan))
        return [top, *bits], task["depth"]
    if arm not in summary.ARMS:
        raise ValueError("unknown arm")
    return plan.decide(task, weights=weights.get(arm), exact=exact), task["depth"]


def measure(cell, weights):
    if cell["stage"] not in ("DEV", "CHECK") or len(cell["incoming"]) != 2*inputs.PAIRS:
        raise ValueError("unknown evaluation group")
    setup, plans = {}, {}
    for arm in _order(cell["wiring_id"]+cell["n"], 0):
        t0 = clock()
        plans[arm] = compile_arm(cell, arm)
        setup[arm] = dict(ns=clock()-t0, numeric_bytes=sum(p.numeric_bytes for p in plans[arm] if p is not None))
    tasks = [inputs.case(cell, i) for i in range(len(cell["incoming"]))]
    records = []
    for rep in (0, 1):
        for i, task in enumerate(tasks):
            for arm in _order(i, rep):
                cpu = thread_time_ns()
                t0 = clock()
                choice, steps = execute(task, arm, plans[arm], weights)
                ns = clock()-t0
                cpu_ns = thread_time_ns()-cpu
                records.append(dict(i=i, arm=arm, repeat=rep, ns=ns, cpu_ns=cpu_ns,
                                    steps=steps, decision=choice))
    # Independently score after timing. No oracle margins are provided to predictors.
    control = plans["forward"][0]
    answers, margins = [], []
    for task in tasks:
        result = route._trajectory(task, control)
        top, bits = reference.decision(result)
        answers.append([top, *bits])
        margins.append(replay_value._minimum(result))
    rows = cell["features"][::2].reshape(-1, control.width)
    target = op.teacher(control, rows)
    check = plans["reduced"][1].apply(rows)
    diff = float(np.max(np.abs(check-target)))
    if not np.isfinite(diff) or diff > 1.e-10:
        raise ValueError("mismatched reduced exact interaction")
    x = plans["learned"][0].features(rows)
    squared = {a: float(np.sum((x @ w - target)**2)) for a, w in weights.items()}
    return dict(**{k: cell[k] for k in KEYS}, setup=setup, timings=records,
                oracle=answers, margins=margins, interaction_error=squared,
                interaction_count=target.size, max_delta=diff)


def validate(cell, record):
    if (any(cell[k] != record[k] for k in KEYS) or set(record["setup"]) != set(summary.ARMS)
            or len(record["oracle"]) != 2*inputs.PAIRS or not np.isfinite(record["margins"]).all()):
        raise ValueError("identity or coverage mismatch")
    depth = cell["depth"]
    expected = ((i, rep, arm) for rep in (0, 1) for i in range(2*inputs.PAIRS) for arm in _order(i, rep))
    for row, (i, rep, arm) in zip(record["timings"], expected, strict=True):
        if (row["i"], row["repeat"], row["arm"]) != (i, rep, arm):
            raise ValueError("incorrect order")
        steps = row["steps"]
        if arm == "backward":
            ok = 1 <= steps <= depth or steps == 2*depth
        elif arm == "forward":
            ok = steps in (depth, 2*depth)
        else:
            ok = steps == depth
        if not ok:
            raise ValueError("inconsistent work")
        if arm in ("forward", "backward") and row["decision"] != record["oracle"][i]:
            raise ValueError("decision control disagrees with independent cutset")


def aggregate(cells):
    out = {}
    for regime in inputs.REGIMES:
        group = [c for c in cells if c["regime"] == regime]
        scores = summary.summarize(group)
        counts = scores["forward"]
        expected = counts["count"]//2 if regime == "carry" else 0
        margins = np.asarray([v for c in group for v in c["margins"]])
        out[regime] = dict(scores=scores, design_valid=counts["sensitive"] == expected,
                           min_margin=float(margins.min()), near_tie=int((margins <= 1.e-10).sum()),
                           by_depth={str(d): summary.summarize([c for c in group if c["depth"] == d])
                                     for d in inputs.DEPTHS},
                           intervals={a: summary.paired(group, "learned", a) for a in COMPARISONS})
    total = sum(c["interaction_count"] for c in cells)
    out["rms"] = {a: (sum(c["interaction_error"][a] for c in cells)/total)**.5
                  for a in ("paths", "shuffled", "learned")}
    out["setup_ns"] = {a: sum(c["setup"][a]["ns"] for c in cells) for a in summary.ARMS}
    out["max_delta"] = max(c["max_delta"] for c in cells)
    return out


def sources():
    files = {Path(mod.__file__).resolve() for name, mod in tuple(sys.modules.items())
             if name.startswith(("fold_lm.", "tools.")) and getattr(mod, "__file__", None)
             and Path(mod.__file__).resolve().is_relative_to(ROOT)}
    files.update((Path(__file__).resolve(), ROOT / "docs/carry-operator-protocol.md"))
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in files}


def _restore(folder, seed):
    weights = json.loads((folder/f"{seed}-weights.json").read_bytes())
    if (set(weights) != {"learned", "shuffled"}
            or any(len(w) != op.WIDTH or not np.isfinite(w).all() for w in weights.values())):
        raise ValueError("invalid model file")
    return dict(paths=op.FIXED, **{k: tuple(w) for k, w in weights.items()})


def _totals(groups):
    return {s: aggregate(cells) for s, cells in groups.items()}


def run():
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    folder = ROOT / "runs" / ("carry-operator-" + uuid.uuid4().hex)
    folder.mkdir(parents=True, exist_ok=False)
    print(folder, flush=True)
    begin = clock()
    items, groups = [], {"DEV": [], "CHECK": []}
    for seed in inputs.SEEDS:
        start = clock()
        weights, train = fit(seed)
        model = core._store(folder/f"{seed}-weights.json", weights)
        frozen = _restore(folder, seed)
        if frozen != dict(weights, paths=op.FIXED):
            raise ValueError("weight round-trip")
        train.update(ns=clock()-start, model=model)
        print("frozen", seed, train["squared_error"], flush=True)
        items.append(dict(seed=seed, train=train))
    for item in items:
        seed = item["seed"]
        frozen = _restore(folder, seed)
        for stage, output in groups.items():
            records = []
            for cell in inputs.generate(seed, stage):
                record = measure(cell, frozen)
                validate(cell, record)
                records.append(record)
            scores = summary.summarize(records)
            if scores["forward"]["count"] != TOTAL[stage]:
                raise ValueError("incomplete coverage")
            item[stage] = dict(file=core._store(folder/f"{seed}-{stage}.json", records),
                               inputs_sha256=core._binding([r["digest"] for r in records]))
            print(seed, stage, {a: r["pair_fail"] for a, r in scores.items()}, flush=True)
            output.extend(records)
    result = _totals(groups)
    peak, method = route._peak_rss()
    manifest = dict(experiment_id=inputs.DOMAIN, stage="V5-B developer comparison", commit_sha=head,
                    sources=sources(), seeds=items, python=platform.python_version(), numpy=np.__version__,
                    host=platform.system(), gpu_used=False, precision="CPU float64", peak_ram_bytes=peak,
                    peak_method=method, active_modules=summary.ARMS, internal_steps=inputs.DEPTHS,
                    coverage="all paired inputs twice on all arms", native_test=False,
                    external_acquisition=0, retrieval=0, seconds=(clock()-begin)/1.e9,
                    known_deviations=["shared CPU", "synthetic even exterior",
                                      "local supervision", "product reports extra outputs",
                                      "confidence intervals conditional on three fitted models"],
                    result=result)
    core._store(folder/"manifest.json", manifest)
    print("DEV", result["DEV"]["rms"], flush=True)


def read_file(path, descriptor):
    raw = path.read_bytes()
    if descriptor != dict(sha256=sha256(raw).hexdigest(), bytes=len(raw)):
        raise ValueError("evidence mismatch")
    return json.loads(raw)


def audit(folder):
    raw = (folder/"manifest.json").read_bytes()
    m = json.loads(raw)
    if (m["sources"] != sources() or m["experiment_id"] != inputs.DOMAIN or m["native_test"] is not False
            or tuple(r["seed"] for r in m["seeds"]) != inputs.SEEDS):
        raise ValueError("source or protocol mismatch")
    groups = {"DEV": [], "CHECK": []}
    for item in m["seeds"]:
        seed = item["seed"]
        read_file(folder/f"{seed}-weights.json", item["train"]["model"])
        model = _restore(folder, seed)
        fitted, train = fit(seed)
        if (model != dict(fitted, paths=op.FIXED)
                or any(item["train"][k] != v for k, v in train.items())):
            raise ValueError("FIT reproduction failed")
        for stage, output in groups.items():
            entry = item[stage]
            records = read_file(folder/f"{seed}-{stage}.json", entry["file"])
            if core._binding([r["digest"] for r in records]) != entry["inputs_sha256"]:
                raise ValueError("input binding mismatch")
            for cell, record in zip(inputs.generate(seed, stage), records, strict=True):
                validate(cell, record)
            output.extend(records)
    if _totals(groups) != m["result"]:
        raise ValueError("aggregate mismatch")
    print("verified", sha256(raw).hexdigest(), len(m["sources"]), sum(map(len, groups.values())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    if args.audit is None:
        run()
    else:
        audit(args.audit)
