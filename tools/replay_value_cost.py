"""Post hoc DEV cost decomposition. Predictions, thresholds and sample stay frozen.

Use d0c425c's completed run folder. The proposal is materialized once outside
these timers. These are NOT replacement end-to-end performance estimates.
"""
from __future__ import annotations

from hashlib import sha256
from itertools import permutations
import json
import math
import platform
from pathlib import Path
from time import perf_counter_ns as clock
import argparse
import subprocess
import uuid

import numpy as np

from tools import replay_value_development as run
from tools import replay_value_audit as audit


ARMS = ("dual", "learned", "fast")
ORDERS = tuple(permutations(ARMS))


def compile_rule(model, n, depth):
    """Specialize depth/size and drop identically zero terms at the support bound."""
    j, b = model.joint, model.bits
    jmax = math.exp(j.hi) * j.limit * 1.00000001
    bmax = math.exp(b.hi) * b.limit * 1.00000001
    mid = 2*n + 5
    ln, ld = math.log(n), math.log(depth)
    stop = model._skip

    def choose(case, proposal):
        gap = proposal["gap"]
        x, y, z = proposal["marginal"]
        x, y, z = abs(2*x-1), abs(2*y-1), abs(2*z-1)
        smallest = min(x, y, z)
        if gap >= stop and smallest >= stop:
            return False
        row = case["features"][-1].tolist()
        h, l = row[mid:-6], row[n+5:mid]
        hidden = math.log(math.sumprod(h, h)/len(h) + .001)
        links = math.log(math.sumprod(l, l)/n + .001)
        a0, a1, a2, a3, a4, a5 = row[-6:]
        s0, s1, s2 = .5*(a0*a0+a1*a1), .5*(a2*a2+a3*a3), .5*(a4*a4+a5*a5)
        joint = bits = 0.
        if gap < jmax:
            k = proposal["action"]
            top = math.exp(proposal["outputs"][-1][k] + case["outer"][k] - proposal["log_z"])
            common = run.value._shared(j, hidden, links, ln, ld)
            joint = j.scalar(common, (s0+s1+s2)/3, max(1.e-6, 2*top-gap), gap)
        if smallest < bmax:
            common = run.value._shared(b, hidden, links, ln, ld)
            if x < bmax:
                bits += b.scalar(common, s0, max(1.e-6, 1.-x*x), x)
            if y < bmax:
                bits += b.scalar(common, s1, max(1.e-6, 1.-y*y), y)
            if z < bmax:
                bits += b.scalar(common, s2, max(1.e-6, 1.-z*z), z)
        return bool(.5*(joint + bits/3) > model.threshold)
    return choose


def dual(case, proposal):
    return proposal["gap"] < .01 or any(abs(2*p-1) < .01 for p in proposal["marginal"])


def measure(cell, model, masks):
    size = run.timing.SAMPLE
    make = run.replay.compile_plan
    args = cell["n"], cell["edges"]
    product = make("product", *args)
    plans = {a: make("cutset", *args) for a in ARMS}
    functions = dict(dual=dual, learned=model.learned, fast=compile_rule(model, cell["n"], cell["depth"]))
    batch = []
    for i in range(size):
        case = run.inputs.case(cell, i)
        proposal = run.replay._trajectory(case, product)
        for arm, fn in functions.items():
            flag = fn(case, proposal)
            if flag != masks["learned" if arm == "fast" else arm][i]:
                raise ValueError("policy or optimization changed a decision")
        batch.append((case, proposal))
    result = {a: dict(selector=[], suffix=[]) for a in ARMS}
    for order in ORDERS:
        for a in order:
            fn = functions[a]
            start = clock()
            for case, proposal in batch:
                fn(case, proposal)
            result[a]["selector"].append(clock()-start)
        for a in reversed(order):
            fn, plan = functions[a], plans[a]
            start = clock()
            for case, proposal in batch:
                if fn(case, proposal):
                    run.replay.rerun_dual(case, plan)
            result[a]["suffix"].append(clock()-start)
    return result


def diagnose(folder):
    started = clock()
    evidence = audit.audit(folder)
    manifest = json.loads((folder / "manifest.json").read_bytes())
    root = run.ROOT / "runs" / ("replay-cost-" + uuid.uuid4().hex)
    root.mkdir(parents=True)
    blocks = []
    for record in manifest["seeds"]:
        seed = record["seed"]
        model = run.value.Policy.restore(json.loads((folder / f"{seed}-policy.json").read_bytes()))
        with np.load(folder / f"{seed}-DEV.npz", allow_pickle=False) as data:
            flags = {a: data[a] for a in ("dual", "learned")}
        offset = 0
        ids = []
        for cell in run.inputs.generate(seed, "DEV"):
            n = len(cell["incoming"])
            masks = {a: arr[offset:offset+n] for a, arr in flags.items()}
            timings = measure(cell, model, masks)
            ids.append(cell["digest"])
            blocks.append(dict(seed=seed, n=cell["n"], wiring=cell["wiring_id"],
                               digest=cell["digest"], timings=timings))
            offset += n
        if run._binding(ids) != record["dev"]["inputs_sha256"] or offset != len(flags["dual"]):
            raise ValueError("timing inputs changed")
    calls = len(blocks)*run.timing.SAMPLE*len(ORDERS)
    means = {a: {k: sum(sum(r["timings"][a][k]) for r in blocks)/calls
                 for k in ("selector", "suffix")} for a in ARMS}
    print(root)
    print(json.dumps(means))
    run._store(root / "cost.json", dict(original=evidence["original_sha256"], blocks=blocks,
               python=platform.python_version(), calls_per_arm_per_metric=calls, ns=means,
               source=sha256(Path(__file__).read_bytes()).hexdigest(),
               head=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=run.ROOT, text=True).strip(),
               seconds=(clock()-started)/1e9))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    diagnose(parser.parse_args().folder)
