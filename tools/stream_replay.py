"""Does a measured fact help more via a local relation or future transfer decisions?"""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from time import perf_counter_ns as clock

import numpy as np

from fold_lm.v05_benchmarks.stream_partner import transfer
from tools import check_histories, stream_learning as learn, stream_switch as sim
from tools.revision_development import binding, head_sha, sources

DOMAIN = "stream-replay-v1"
SEEDS = tuple(range(950001, 950361))
POLICIES = dict(fixed=sim.ARMS["fixed"], static=sim.ARMS["static"], current=sim.ARMS["current"],
                always=("always", 25, 25, False), last=sim.ARMS["last"], majority=sim.ARMS["quarter"])


def prepare(cases, kinds, coins, models):
    plans, traces = {}, {}
    controls = {n: learn.Learned(model) for n, model in models.items()}
    for name in [*POLICIES, *models]:
        spec = POLICIES.get(name, sim.ARMS["quarter"])
        run, predictions = sim.simulate(cases, kinds, coins, spec, controls.get(name), capture=True)
        plans[name] = predictions
        traces[name] = run["trace"]
    if len({tuple((i, y) for _, i, y in trace) for n, trace in traces.items()
            if n not in ("fixed", "static")}) != 1:
        raise ValueError("mismatched check histories")
    return plans, traces


def evaluate_stream(tables, cases, kinds, coins, models):
    plans, traces = prepare(cases, kinds, coins, models)
    totals, hashes = {}, []
    for t, (table, case, kind) in enumerate(zip(tables, cases, kinds, strict=True)):
        variants = {}
        for name, track in plans.items():
            actual, probe = track[t]
            enabled, _, reply = traces[name][t]
            arms = {name: actual}
            if name not in ("fixed", "static", "current"):
                arms[name+"_local"] = transfer(case.v, actual, probe)
            for arm, prediction in arms.items():
                counts = sim.stream_metrics.cell_scores(prediction, case.labels[kind], probe)
                indirect = prediction.copy()
                counts["tentative"] = counts["right"]
                if probe is not None:
                    indirect[probe] = 0
                    counts["tentative"] += enabled*(2*reply-1)
                variants[arm] = indirect
                variants[arm+"_actual"] = prediction
                totals.setdefault(arm, Counter()).update(counts)
        replay = check_histories.replay(case.layout, case.facts, case.truths[kind],
                                        table["seed"], table["repeat"], variants)
        hashes.append([r["digest"] for r in replay.values()])
        for name, counts in totals.items():
            for suffix in ("", "_actual"):
                r = replay[name+suffix]
                counts["exact"+suffix] += r["exact"]
                counts["lost"+suffix] += r["lost_exact"]
                counts["gained"+suffix] += r["gained_exact"]
            counts["sequences"] += replay[name]["sequences"]
    for counts in totals.values():
        for suffix in ("", "_actual"):
            if (counts["exact"+suffix]-totals["fixed"]["exact"+suffix]
                    != counts["gained"+suffix]-counts["lost"+suffix]):
                raise ValueError("rollout accounting")
        for target, label in (("right", "net"), ("tentative", "before"), ("actual_right", "actual")):
            counts[label] = counts[target]-counts["fixed"]-sim.COST*counts["checked"]
    return dict(results=totals, traces=traces, history_hash=binding(np.array(hashes, dtype="S64")),
                variants=list(variants), schedule=binding(coins))


def evaluate(tables, cases, models, length=sim.LENGTH):
    if not cases or len(tables) != len(cases) or len(cases) % length:
        raise ValueError("incomplete streams")
    schedules = dict(partial=sim.scenarios(length)["partial"], blocks=["drop2"]*length, cells=["thin"]*length)
    rows = []
    for j in range(0, len(cases), length):
        pos = slice(j, j+length)
        coins = sim.schedule(950800+j//length, length)
        for scenario, kinds in schedules.items():
            results = evaluate_stream(tables[pos], cases[pos], kinds, coins, models)
            rows.append(dict(stream=j//length, scenario=scenario, **results))
    return rows


def run(folder=None):
    audit = folder is not None
    start, head = clock(), head_sha()
    folder = learn.setup(folder, DOMAIN)
    train = learn.training(learn.TRAIN)
    trained, models = [], {}
    for init in learn.INITS:
        model, record = learn.fit(folder, audit, "fold", init, train)
        models[record["name"]] = model
        trained.append(record)
    tables, cases = sim.inputs.generate(SEEDS)
    rows = evaluate(tables, cases, models)
    payload = dict(experiment_id=DOMAIN, rows=rows, tables=tables, seeds=SEEDS, trained=trained,
                   training=dict(seed=learn.TRAIN, digest=binding(train.numpy())),
                   active_modules=list(POLICIES)+list(models)+["opposite corner", "guarded completion"],
                   internal_steps="two core calls per learned update, 32 operations per trajectory",
                   length=sim.LENGTH, cost=sim.COST, simulated_observations="20 plus zero or one",
                   coverage="16 targets, each starts two trajectories, three paired schedules",
                   known_deviations=["hand-built local relation", "synthetic switches", "assumed cost"],
                   sources=sources(__file__, "stream-replay-protocol.md"))
    learn.save(folder, audit, start, head, payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
