"""Paired observations while a hidden shared-symbol rule weakens and returns."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from time import perf_counter_ns as clock

import numpy as np

from fold_lm.v05_benchmarks import stream_gate
from tools import stream_cases as inputs, stream_metrics
from tools.revision_development import binding, head_sha, save_or_audit, sources

DOMAIN = "stream-switch-v1"
SEEDS = tuple(range(947001, 947361))
LENGTH = 120
COST = .25
# gate, sampling percent while on/off, immediate correction on contradiction
ARMS = dict(fixed=("never", 0, 0, False), static=("always", 0, 0, False),
            current=("always", 25, 25, True), last=("last", 25, 25, False),
            silent=("majority", 25, 0, False), sparse=("majority", 25, 10, False),
            quarter=("majority", 25, 25, False), half=("majority", 50, 50, False),
            full=("majority", 100, 100, False), hybrid=("majority", 25, 25, True),
            guarded=("unanimous", 25, 25, False))


def scenarios(n):
    if n <= 0 or n % 3:
        raise ValueError("need three complete phases")
    def three(a, b):
        return [a]*(n//3)+[b]*(n//3)+[a]*(n//3)
    return dict(partial=three("drop1", "drop3"), abrupt=three("symbol", "twin"),
                stable=["drop1"]*n, poor=["drop3"]*n)


def schedule(seed, length):
    return np.random.default_rng(seed).integers(0, 100, size=length)


def read(case, kind, probe):
    """At most one requested answer crosses the simulation boundary."""
    if probe is None:
        return None
    i, j = case.v.coords[probe]
    measured = int(case.truths[kind][i, j])
    return bool(measured != int(case.v.symbols[probe]))


def simulate(cases, kinds, coins, spec, gate=None, capture=False):
    mode, on, off, immediate = spec
    gate = stream_gate.Gate(mode) if gate is None else gate
    totals, flags, trace, predictions, parts = Counter(), [], [], [], []
    for case, kind, coin in zip(cases, kinds, coins, strict=True):
        enabled = gate.enabled
        flags.append(enabled)
        ask = bool(coin < (on if enabled else off))
        p = stream_gate.plan(case.v, enabled, ask, immediate)
        reply = read(case, kind, p.probe)
        actual = p.complete(reply)
        if reply is not None:
            gate.observe(reply)
        # Private truth may be used downstream by the scorer only.
        counts = stream_metrics.cell_scores(actual, case.labels[kind], p.probe)
        counts.update(active=int(enabled), eligible=int(case.v.bits.any()),
                      checked_off=int(not enabled and reply is not None),
                      confirmed=int(reply is True))
        totals.update(counts)
        parts.append(counts)
        trace.append([int(enabled), -1 if p.probe is None else p.probe,
                      -1 if reply is None else int(reply)])
        if capture:
            predictions.append((actual, p.probe))
    desired = [k in ("symbol", "drop1") for k in kinds]
    metrics = stream_metrics.switches(flags, desired)
    if totals["right"]-totals["fixed"] != totals["recovered"]-totals["damaged"]:
        raise ValueError("gain accounting")
    phase = len(cases)//3
    chunks = [dict(sum((Counter(z) for z in parts[i:i+phase]), Counter()))
              for i in range(0, len(cases), phase)]
    report = dict(**totals, **metrics, net=totals["right"]-totals["fixed"]-COST*totals["checked"],
                  phases=chunks, trace=trace)
    return (report, predictions) if capture else report


def evaluate(cases, arms=ARMS, length=LENGTH):
    if not cases or len(cases) % length:
        raise ValueError("incomplete streams")
    rows = []
    for j in range(0, len(cases), length):
        batch = cases[j:j+length]
        coins = schedule(947800+j//length, length)
        for scenario, kinds in scenarios(length).items():
            results = {name: simulate(batch, kinds, coins, spec) for name, spec in arms.items()}
            if len({tuple(x[1] for x in results[k]["trace"])
                    for k, spec in arms.items() if spec[1:3] == (25, 25)}) > 1:
                raise ValueError("mismatched probes")
            rows.append(dict(stream=j//length, scenario=scenario, schedule=binding(coins), results=results))
    return rows


def run(folder=None):
    start, head = clock(), head_sha()
    tables, cases = inputs.generate(SEEDS)
    rows = evaluate(cases)
    payload = dict(tables=tables, seeds=SEEDS, length=LENGTH, cost=COST, rows=rows,
                   active_modules=ARMS, simulated_observations="20 plus at most one direct check per layout",
                   internal_steps=1, coverage="16 untouched cells per layout, four paired schedules",
                   known_deviations=["synthetic regime changes", "explicit linked transfer", "assumed cost"],
                   sources=sources(__file__, "stream-switch-protocol.md"))
    save_or_audit(payload, folder, DOMAIN, start, head)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
