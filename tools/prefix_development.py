"""Opposite-input V5-B developer probe, FIT frozen before new DEV."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter_ns as clock, thread_time_ns
import uuid

import numpy as np

from fold_lm.v05_benchmarks import backward_decision as b
from fold_lm.v05_benchmarks import c371_route_experiment as replay
from fold_lm.v05_benchmarks import prefix_direction as direction
from fold_lm.v05_benchmarks import prefix_probe as inputs
from tools import prefix_summary as report
from tools import replay_value_development as core


ROOT = core.ROOT
KEYS = ("seed", "stage", "n", "wiring_id", "depth", "template", "family", "regime", "digest")


def fit_rows():
    records, digests = [], []
    for cell in inputs.generate("FIT"):
        plan = replay.compile_plan("cutset", cell["n"], cell["edges"])
        digests.append(cell["digest"])
        for i in range(2*inputs.PAIRS):
            task = inputs.case(cell, i)
            row = dict(stage="FIT", depth=task["depth"], span=float(np.ptp(task["outer"])),
                       forward=0, backward=0)
            funcs = (b.backward, b.forward) if i % 2 else (b.forward, b.backward)
            checks = []
            for fn in (*funcs, *funcs[::-1]):
                start = thread_time_ns()
                output = fn(task, plan)
                elapsed = thread_time_ns()-start
                checks.append(output["decision"])
                row[fn.__name__] += elapsed
            if len(set(checks)) != 1:
                raise ValueError("inconsistent training decisions")
            records.append(row)
    return records, core._binding(digests)


def order(i, repeat):
    steps = (0, 1, -1, 2, -2)
    return tuple(report.ARMS[(i+w) % 5] for w in (steps[::-1] if repeat else steps))


def execute(arm, task, plan, learned):
    if arm == "cutset":
        reference = replay.execute_case(task, "cutset", plan)
        return dict(decision=b.decision(reference), steps=task["depth"], fallback=False, reverse=False)
    if arm in ("fixed", "learned"):
        return (direction.FIXED if arm == "fixed" else learned).decide(task, plan)
    result = getattr(b, arm)(task, plan)
    return dict(**result, reverse=arm == "backward")


def measure(cell, learned):
    info = {k: cell[k] for k in KEYS}
    setup, plans = {}, {}
    for arm in order(cell["n"] + cell["wiring_id"], 0):
        start = clock()
        plan = replay.compile_plan("cutset", cell["n"], cell["edges"])
        setup[arm] = dict(ns=clock()-start, numeric_bytes=plan.numeric_bytes)
        plans[arm] = plan
    rows = []
    for repeat in (0, 1):
        for i in range(2*inputs.PAIRS):
            task = inputs.case(cell, i)
            timed = []
            for arm in order(i, repeat):
                cpu = thread_time_ns()
                start = clock()
                output = execute(arm, task, plans[arm], learned)
                elapsed = clock()-start
                cpu_ns = thread_time_ns()-cpu
                top, bits = output["decision"]
                timed.append(dict(i=i, repeat=repeat, arm=arm, ns=elapsed, cpu_ns=cpu_ns,
                                  steps=output["steps"], reverse=output["reverse"],
                                  fallback=output["fallback"], decision=[top, *bits]))
            ref = next(r["decision"] for r in timed if r["arm"] == "cutset")
            for row in timed:
                chosen = row["decision"]
                row.update(map_flip=ref[0] != chosen[0], bit_flip=ref[1:] != chosen[1:])
                rows.append(row)
    return dict(**info, timings=rows, setup=setup)


def _validate(cell, entry, learned):
    if any(entry[k] != cell[k] for k in KEYS) or set(entry["setup"]) != set(report.ARMS):
        raise ValueError("input identity or setup changed")
    depth = cell["depth"]
    expected = ((rep, i, a) for rep in (0, 1) for i in range(2*inputs.PAIRS) for a in order(i, rep))
    for (rep, i, arm), row in zip(expected, entry["timings"], strict=True):
        reverse = arm == "backward"
        if arm in ("learned", "fixed"):
            rule = learned if arm == "learned" else direction.FIXED
            reverse = rule.reverse(dict(outer=cell["outer"][i], depth=depth))
        steps = row["steps"]
        valid = (1 <= steps <= depth) if reverse else steps == depth
        if row["fallback"]:
            valid = arm != "cutset" and steps == 2*depth
        if (not valid or reverse != row["reverse"]
                or (rep, i, arm) != (row["repeat"], row["i"], row["arm"])):
            raise ValueError("direction or work changed")


def aggregate(cells):
    result = dict(scores=report.summarize(cells),
                  setup={a: sum(c["setup"][a]["ns"] for c in cells) for a in report.ARMS},
                  learned_vs_fixed=report.paired(cells, "learned", "fixed"),
                  learned_vs_forward=report.paired(cells, "learned", "forward"),
                  learned_vs_backward=report.paired(cells, "learned", "backward"),
                  groups={})
    for regime in inputs.REGIMES:
        subset = [c for c in cells if c["regime"] == regime]
        result["groups"][regime] = dict(scores=report.summarize(subset),
                                         intervals=report.paired(subset, "backward", "forward"))
    return result


def sources():
    files = {Path(mod.__file__).resolve() for name, mod in tuple(sys.modules.items())
             if name.startswith(("fold_lm.", "tools.")) and getattr(mod, "__file__", None)
             and Path(mod.__file__).resolve().is_relative_to(ROOT)}
    files.update((Path(__file__).resolve(), ROOT / "docs/prefix-probe-protocol.md"))
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in files}


def run():
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    folder = ROOT / "runs" / ("prefix-probe-" + uuid.uuid4().hex)
    folder.mkdir(parents=True, exist_ok=False)
    print(folder, flush=True)
    start = clock()
    fit, fit_sha = fit_rows()
    model, best = direction.fit(fit)
    costs = core._store(folder/"train.json", fit)
    policy = core._store(folder/"policy.json", asdict(model))
    learned = direction.Direction(**json.loads((folder/"policy.json").read_bytes()))
    if learned != model:
        raise ValueError("round-trip mismatch")
    fit_ns = clock()-start
    print("frozen", learned, fit_ns, flush=True)
    cells = []
    for cell in inputs.generate("DEV"):
        entry = measure(cell, learned)
        _validate(cell, entry, learned)
        cells.append(entry)
        if len(cells) % 192 == 0:
            print("DEV tasks", len(cells)*2*inputs.PAIRS, flush=True)
    result = aggregate(cells)
    evidence = core._store(folder/"cells.json", cells)
    peak, method = replay._peak_rss()
    manifest = dict(experiment_id=inputs.DOMAIN, stage="V5-B developer stress probe", commit_sha=head,
                    sources=sources(), seeds=inputs.SEEDS, python=platform.python_version(), numpy=np.__version__,
                    host=platform.system(), gpu_used=False, precision="CPU float64", peak_ram_bytes=peak,
                    peak_method=method, active_modules=report.ARMS, internal_steps=inputs.DEPTHS,
                    fit_sha256=fit_sha, dev_sha256=core._binding([c["digest"] for c in cells]),
                    coverage="all 5 pairs per cell, both directions twice in FIT, five arms twice in DEV",
                    native_test=False, external_acquisition=0, retrieval=0, fit_ns=fit_ns, best_cpu_ns=best,
                    known_deviations=["shared CPU", "decisions only", "synthetic regime cues",
                                      "relay families share decision logic", "one timing-fitted rule"],
                    train=costs, policy=policy, cells=evidence, result=result, seconds=(clock()-start)/1.e9)
    core._store(folder/"manifest.json", manifest)
    print(result["learned_vs_fixed"], flush=True)


def audit(folder):
    raw = (folder/"manifest.json").read_bytes()
    manifest = json.loads(raw)
    if (manifest["sources"] != sources() or manifest["experiment_id"] != inputs.DOMAIN
            or manifest["native_test"] is not False):
        raise ValueError("source mismatch")

    def read(key):
        data = (folder/(key+".json")).read_bytes()
        if manifest[key] != dict(bytes=len(data), sha256=sha256(data).hexdigest()):
            raise ValueError("changed record")
        return json.loads(data)

    model = direction.Direction(**read("policy"))
    rows = read("train")
    if direction.fit(rows) != (model, manifest["best_cpu_ns"]):
        raise ValueError("model differs")
    digests = []
    records = iter(rows)
    for c in inputs.generate("FIT"):
        digests.append(c["digest"])
        for v in c["outer"]:
            row = next(records)
            if row["depth"] != c["depth"] or row["span"] != np.ptp(v):
                raise ValueError("FIT mismatch")
    if next(records, None) is not None or core._binding(digests) != manifest["fit_sha256"]:
        raise ValueError("FIT coverage")
    cells = read("cells")
    for c, entry in zip(inputs.generate("DEV"), cells, strict=True):
        _validate(c, entry, model)
    if (core._binding([c["digest"] for c in cells]) != manifest["dev_sha256"]
            or aggregate(cells) != manifest["result"]):
        raise ValueError("score mismatch")
    print("verified", sha256(raw).hexdigest(), model, len(cells))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    if args.audit is None:
        run()
    else:
        audit(args.audit)
