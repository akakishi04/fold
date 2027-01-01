"""V5-B author comparison of decision-only positive transfer evaluators."""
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

from fold_lm.v05_benchmarks import backward_decision as solver
from fold_lm.v05_benchmarks import c371_route_experiment as replay
from fold_lm.v05_benchmarks import replay_inputs as inputs
from tools import backward_summary as report
from tools import replay_value_development as core


DOMAIN = "backward-positive-decisions-v1"
SEEDS = (916101, 916102, 916103)
SIZES = (8, 12, 16, 24)
DEPTHS = (2, 4, 8, 16)
WIRES = 6
SAMPLE = 15
ROOT = core.ROOT


def generate():
    for seed in SEEDS:
        for n in SIZES:
            for wiring_id in range(WIRES):
                wiring = inputs._wiring(f"{DOMAIN}/{wiring_id}", seed, n)
                for depth in DEPTHS:
                    for template in inputs.TEMPLATES:
                        key = dict(seed=seed, stage="DEV", n=n, wiring_id=wiring_id,
                                   depth=depth, template=template)
                        yield from inputs._paired(key, wiring, ("ring_chord",), SAMPLE)


def order(i, repeat):
    offsets = (0, 1, -1, 2, -2)
    return tuple(report.ARMS[(i+j) % 5] for j in (offsets[::-1] if repeat else offsets))


def execute(case, arm, plan):
    if arm in ("dual", "cutset"):
        outcome = replay.execute_case(case, arm, plan)
        return dict(decision=solver.decision(outcome),
                    steps=case["depth"]*(1+int(outcome["rerouted"])), fallback=False)
    return getattr(solver, arm)(case, plan)


def measure(cell):
    plans, setup = {}, {}
    for arm in order(cell["wiring_id"]+cell["n"], 0):
        begin = clock()
        plan = replay.compile_plan("dual" if arm == "dual" else "cutset", cell["n"], cell["edges"])
        setup[arm] = dict(ns=clock()-begin, numeric_bytes=plan.numeric_bytes)
        plans[arm] = plan
    rows = []
    for repeat in (0, 1):
        for i in range(len(cell["incoming"])):
            case = inputs.case(cell, i)
            timed = []
            for arm in order(i, repeat):
                cpu = thread_time_ns()
                start = clock()
                result = execute(case, arm, plans[arm])
                wall_ns = clock() - start
                cpu_ns = thread_time_ns() - cpu
                top, bits = result["decision"]
                timed.append(dict(i=i, repeat=repeat, arm=arm, ns=wall_ns, cpu_ns=cpu_ns,
                                  steps=result["steps"], fallback=result["fallback"], decision=[top, *bits]))
            ref = next(row["decision"] for row in timed if row["arm"] == "cutset")
            for row in timed:
                predicted = row["decision"]
                row.update(map_flip=ref[0] != predicted[0], bit_flip=ref[1:] != predicted[1:])
                rows.append(row)
    info = {k: cell[k] for k in ("seed", "n", "depth", "template", "family", "wiring_id", "digest")}
    return dict(**info, setup=setup, timings=rows)


def _counts(cells):
    for cell in cells:
        depth = cell["depth"]
        if set(cell["setup"]) != set(report.ARMS):
            raise ValueError("setup coverage")
        schedule = ((i, repeat, a) for repeat in (0, 1) for i in range(SAMPLE) for a in order(i, repeat))
        for row, key in zip(cell["timings"], schedule, strict=True):
            arm, steps, fallback = row["arm"], row["steps"], row["fallback"]
            if (row["i"], row["repeat"], arm) != key:
                raise ValueError("incorrect timing schedule")
            if arm == "backward":
                valid = steps == 2*depth if fallback else 1 <= steps <= depth
            elif arm == "dual":
                valid = not fallback and steps in (depth, 2*depth)
            elif arm == "cutset":
                valid = not fallback and steps == depth
            else:
                valid = steps == (2 if arm == "tail2" else depth) + int(fallback)*depth
            if not valid:
                raise ValueError("inconsistent accounted steps")


def aggregate(cells):
    _counts(cells)
    groups = {}
    for d in DEPTHS:
        selected = [c for c in cells if c["depth"] == d]
        groups[str(d)] = dict(scores=report.summarize(selected), intervals=report.paired(selected))
    return dict(scores=report.summarize(cells), intervals=report.paired(cells), by_depth=groups,
                setup={a: sum(c["setup"][a]["ns"] for c in cells) for a in report.ARMS})


def _sources():
    sources = {Path(mod.__file__).resolve() for name, mod in tuple(sys.modules.items())
               if name.startswith(("fold_lm.", "tools.")) and getattr(mod, "__file__", None)
               and Path(mod.__file__).resolve().is_relative_to(ROOT)}
    sources.update((Path(__file__).resolve(), ROOT / "docs/backward-decision-protocol.md"))
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in sources}


def run():
    start = clock()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    folder = ROOT / "runs" / ("backward-decision-" + uuid.uuid4().hex)
    folder.mkdir(parents=True, exist_ok=False)
    print(folder, flush=True)
    cells = []
    for cell in generate():
        cells.append(measure(cell))
        if len(cells) % (WIRES*len(DEPTHS)*len(inputs.TEMPLATES)) == 0:
            print(cell["seed"], cell["n"], len(cells)*SAMPLE, flush=True)
    result = aggregate(cells)
    evidence = core._store(folder/"cells.json", cells)
    peak, method = replay._peak_rss()
    manifest = dict(experiment_id=DOMAIN, stage="V5-B developer study", commit_sha=head,
                    sources=_sources(), seeds=SEEDS, precision="CPU float64", python=platform.python_version(),
                    numpy=np.__version__, host=platform.system(), gpu_used=False, peak_ram_bytes=peak,
                    peak_method=method, trained_weights_bytes=0, active_modules=report.ARMS,
                    internal_steps=DEPTHS, inputs_sha256=core._binding([c["digest"] for c in cells]),
                    coverage="all single queries in both passes", native_test=False, external_acquisition=0,
                    retrieval=0, known_deviations=["shared CPU", "four decisions only", "random access inputs",
                                                  "reference controls also materialize full trajectories"],
                    cells=evidence, result=result, seconds=(clock()-start)/1.e9)
    core._store(folder/"manifest.json", manifest)
    print(result["intervals"], flush=True)


def audit(folder):
    raw = (folder/"manifest.json").read_bytes()
    m = json.loads(raw)
    data = (folder/"cells.json").read_bytes()
    if (m["experiment_id"] != DOMAIN or m["native_test"] is not False or tuple(m["seeds"]) != SEEDS
            or m["sources"] != _sources()
            or m["cells"] != dict(sha256=sha256(data).hexdigest(), bytes=len(data))):
        raise ValueError("study evidence mismatch")
    cells = json.loads(data)
    for expected, c in zip(generate(), cells, strict=True):
        keys = ("seed", "n", "depth", "template", "family", "wiring_id", "digest")
        if any(c[k] != expected[k] for k in keys):
            raise ValueError("study inputs differ")
    if (core._binding([c["digest"] for c in cells]) != m["inputs_sha256"]
            or aggregate(cells) != m["result"]):
        raise ValueError("reported results differ")
    print("verified", sha256(raw).hexdigest(), len(cells), m["result"]["scores"]["backward"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    if args.audit is None:
        run()
    else:
        audit(args.audit)
