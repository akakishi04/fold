"""Can a paid second observation establish whether opposite corners still agree?"""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from time import perf_counter_ns as clock

import numpy as np

from fold_lm.v05_benchmarks.stream_gate import plan
from fold_lm.v05_benchmarks.stream_partner import transfer
from tools import stream_switch as sim
from tools.revision_development import binding, head_sha, save_or_audit, sources

DOMAIN = "stream-agreement-v1"
SEEDS = tuple(range(951001, 951361))
STREAMS, LENGTH = 10, 60
ARMS = ("static", "single", "single_copy", "paired", "paired_copy", "latest", "both")


def schedule(seed, length):
    if length < 10 or length % 10:
        raise ValueError("incomplete blocks")
    rng = np.random.default_rng(seed)
    counts = np.ones(length, dtype=np.int64)
    for j in range(0, length, 10):
        first, second = sorted(rng.choice(10, 2, replace=False))
        counts[j+first], counts[j+second] = 0, 2
    return counts


def prepare(view, count):
    if count not in (0, 1, 2):
        raise ValueError("unknown budget")
    probe = plan(view, True, count > 0).probe
    if probe is None:
        if count:
            raise ValueError("ineligible table")
        return ()
    if count == 1:
        return (probe,)
    other = probe ^ 3
    if (view.coords[other] == view.coords[probe]).any() or view.symbols[other] != view.symbols[probe]:
        raise ValueError("unexpected layout")
    return (probe, other)


def simulate(cases, kinds, counts, arm):
    if arm not in ARMS:
        raise ValueError("unknown policy")
    history, flags, trace, totals = (), [], [], Counter()
    for case, kind, budget in zip(cases, kinds, counts, strict=True):
        count = 0 if arm == "static" else 1 if arm.startswith("single") else int(budget)
        copy = arm.endswith("_copy") or (arm in ("latest", "both") and all(history))
        flags.append(copy)
        probes = prepare(case.v, count)
        replies = tuple(sim.read(case, kind, i) for i in probes)
        actual = case.v.bits.copy()
        for p, reply in zip(probes, replies, strict=True):
            actual[p] = int(reply)
        if copy and count == 1:
            actual = transfer(case.v, actual, probes[0])
        if count == 2 and arm in ("latest", "both"):
            history = (*history, replies[0] == replies[1])[-(1 if arm == "latest" else 2):]
        trace.append([int(copy), list(probes), list(map(int, replies))])
        # Below the boundary the scorer can evaluate all 16 answers.
        truth = case.labels[kind]
        prior, before = actual.copy(), actual.copy()
        for p in probes:
            prior[p], before[p] = 0, 1
        fixed = int((truth == 0).sum())
        correct = int((prior == truth).sum())
        actual_right = int((actual == truth).sum())
        if actual_right-correct != sum(replies):
            raise ValueError("direct accounting")
        totals.update(fixed=fixed, right=correct, tentative=int((before == truth).sum()),
                      actual_right=actual_right, checked=count, double=int(count == 2),
                      agree=int(count == 2 and replies[0] == replies[1]), singles=int(count == 1),
                      copied=int(copy and count == 1), wrong_copies=int(copy and count == 1 and
                                                                       actual[probes[0] ^ 3] != truth[probes[0] ^ 3]))
    results = dict(**totals, **sim.stream_metrics.switches(flags, [k == "drop2" for k in kinds]), trace=trace)
    for key, name in (("right", "net"), ("tentative", "before"), ("actual_right", "actual")):
        results[name] = totals[key]-totals["fixed"]-sim.COST*totals["checked"]
    return results


def evaluate(cases, streams=STREAMS, length=LENGTH):
    eligible = np.array([i for i, case in enumerate(cases) if case.v.bits.any()], dtype=np.int64)
    n = streams*length
    if len(eligible) < n or length % 30:
        raise ValueError("need complete eligible streams")
    block = ["drop2"]*(length//3)
    cell = ["thin"]*(length//3)
    scenarios = dict(change=block+cell+block, inverse=cell+block+cell, blocks=block*3, cells=cell*3)
    rows = []
    for j, ids in enumerate(eligible[:n].reshape(streams, length)):
        batch = [cases[i] for i in ids]
        counts = schedule(951800+j, length)
        for scenario, kinds in scenarios.items():
            results = {a: simulate(batch, kinds, counts, a) for a in ARMS}
            for arm, result in results.items():
                if result["checked"] != (0 if arm == "static" else length):
                    raise ValueError("mismatched total cost")
                ref = results["single" if arm.startswith("single") else "paired"]
                if arm != "static" and any(a[1:] != b[1:] for a, b in zip(result["trace"], ref["trace"], strict=True)):
                    raise ValueError("mismatched observations")
            rows.append(dict(stream=j, selection=binding(ids), scenario=scenario, results=results,
                             schedule=binding(counts)))
    return rows, dict(eligible=len(eligible), used=n, tail=len(eligible)-n, eligible_sha=binding(eligible))


def run(folder=None):
    start, head = clock(), head_sha()
    tables, cases = sim.inputs.generate(SEEDS)
    rows, selection = evaluate(cases)
    payload = dict(tables=tables, seeds=SEEDS, selection=selection, length=LENGTH, cost=sim.COST,
                   active_modules=ARMS, internal_steps=1, rows=rows,
                   coverage="16 targets in each selected eligible table",
                   simulated_observations="20 plus zero, one or two, at most ten checks per ten tables",
                   known_deviations=["synthetic paired outcomes", "eligible tables only", "assumed cost"],
                   sources=sources(__file__, "stream-agreement-protocol.md"))
    save_or_audit(payload, folder, DOMAIN, start, head)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
