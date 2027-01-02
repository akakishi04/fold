"""One probe per pair of eligible views with two public, fixed context tags."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from time import perf_counter_ns as clock

import numpy as np

from fold_lm.v05_benchmarks import stream_gate
from tools import stream_cases as inputs, stream_metrics
from tools.revision_development import binding, head_sha, save_or_audit, sources
from tools.stream_switch import COST, read, scenarios, schedule

DOMAIN = "stream-pairs-v1"
SEEDS = tuple(range(949001, 949361))
STREAMS = 10
ARMS = dict(fixed=("never", None), static=("always", None))
ARMS.update({f"{scope}{rate}": (scope, rate) for scope in ("global", "local") for rate in (0, 25, 50)})


def arrange(cases, streams=STREAMS):
    """Pair adjacent eligible indices without looking at simulation labels."""
    if streams < 1:
        raise ValueError("missing streams")
    eligible = np.array([i for i, case in enumerate(cases) if case.v.bits.any()], dtype=np.int64)
    length = 3*(len(eligible)//(6*streams))
    if not length:
        raise ValueError("not enough eligible pairs for three phases")
    mapping = eligible[:2*length*streams].reshape(streams, length, 2)
    return mapping, dict(eligible=len(eligible), excluded=len(cases)-len(eligible),
                         tail=len(eligible)-mapping.size, used=mapping.size,
                         eligible_sha=binding(eligible), mapping_sha=binding(mapping))


def summarize(parts, trace, kinds):
    counts = Counter()
    phases = [Counter() for _ in range(3)]
    for i, item in enumerate(parts):
        counts.update(item)
        phases[3*i//len(parts)].update(item)
    metrics = stream_metrics.switches([bool(x[0]) for x in trace], [k == "drop1" for k in kinds])
    gain = counts["right"]-counts["fixed"]
    if gain != counts["recovered"]-counts["damaged"] or counts["confirmed"] != counts["direct"]:
        raise ValueError("incorrect probe accounting")
    return dict(**counts, **metrics, net=gain-COST*counts["checked"],
                trace=trace, phases=[dict(x) for x in phases])


def simulate(pairs, worlds, coins, spec):
    scope, rate = spec
    if spec not in ARMS.values():
        raise ValueError("invalid allocation")
    gate = stream_gate.Gate(scope if rate is None else "majority")
    gates = [gate, stream_gate.Gate() if scope == "local" else gate]
    parts, traces = [[], []], [[], []]
    for pair, kinds, coin in zip(pairs, zip(*worlds, strict=True), coins, strict=True):
        selected = None if rate is None else int(coin < rate)
        plans = [stream_gate.plan(case.v, gates[j].enabled, selected == j)
                 for j, case in enumerate(pair)]
        if sum(p.probe is not None for p in plans) != int(rate is not None):
            raise ValueError("missing eligible candidate")
        # Freeze both plans before the selected response updates next-pair memory.
        for j, (case, kind, p) in enumerate(zip(pair, kinds, plans, strict=True)):
            reply = read(case, kind, p.probe)
            actual = p.complete(reply)
            if reply is not None:
                gates[j].observe(reply)
            traces[j].append([int(p.enabled), -1 if p.probe is None else p.probe,
                              -1 if reply is None else int(reply)])
            # Scorer only. Denominators include every proposed flip, even if paused.
            labels = case.labels[kind]
            n = int(case.v.bits.sum())
            hits = int(case.v.bits @ labels)
            counts = stream_metrics.cell_scores(actual, labels, p.probe)
            counts.update(active=int(p.enabled), checked_off=int(not p.enabled and reply is not None),
                          confirmed=int(reply is True), tables=1, proposals=n,
                          true_proposals=hits, table_rate_sum=hits/n)
            parts[j].append(counts)
    a, b = [summarize(*x) for x in zip(parts, traces, worlds, strict=True)]
    return dict(A=a, B=b, net=a["net"]+b["net"], checked=a["checked"]+b["checked"])


def evaluate(cases, mapping):
    rows = []
    worlds = scenarios(mapping.shape[1])
    good, change = worlds["stable"], worlds["partial"]
    schedules = dict(change_b=(good, change), change_a=(change, good),
                     stable=(good, good), both=(change, change))
    for stream, ids in enumerate(mapping):
        pairs = [(cases[a], cases[b]) for a, b in ids]
        coins = schedule(949800+stream, len(pairs))
        for name, kinds in schedules.items():
            results = {arm: simulate(pairs, kinds, coins, spec) for arm, spec in ARMS.items()}
            for rate in (0, 25, 50):
                for tag in ("A", "B"):
                    x, y = (results[f"{s}{rate}"][tag]["trace"] for s in ("global", "local"))
                    if any(a[1:] != b[1:] for a, b in zip(x, y, strict=True)):
                        raise ValueError("mismatched observations")
            rows.append(dict(stream=stream, scenario=name, mapping=binding(ids),
                             schedule=binding(coins), results=results))
    return rows


def run(folder=None):
    start, head = clock(), head_sha()
    tables, cases = inputs.generate(SEEDS)
    mapping, selection = arrange(cases)
    rows = evaluate(cases, mapping)
    payload = dict(tables=tables, seeds=SEEDS, streams=STREAMS, length=mapping.shape[1],
                   phase=mapping.shape[1]//3, selection=selection, cost=COST, rows=rows,
                   active_modules=ARMS, simulated_observations="20 per layout plus at most 1 per pair",
                   internal_steps=1, coverage="16 targets per eligible layout in complete paired streams",
                   known_deviations=["supplied alternating tags", "conditioned on a proposed change",
                                     "synthetic schedules", "hand-built transfer and memory", "assumed cost"],
                   sources=sources(__file__, "stream-pairs-protocol.md"))
    save_or_audit(payload, folder, DOMAIN, start, head)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
