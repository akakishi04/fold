"""V5-B score only unseen pairs after equal and exogenous observations."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from fold_lm.v05_benchmarks import unseen_inputs as data, selective_identity as logic
from fold_lm.v05_benchmarks.unseen_scope import ARMS, Layout
from tools.revision_development import binding, clock, head_sha, save_or_audit, sources
from tools.unseen_scores import regions, score

SEEDS = (930101, 930202, 930303)
BUDGETS = (0, 12, 20)
DOMAIN = "unseen-scope-v1"


def disclose(observed, truth, plan, budget):
    coords = plan[:budget]
    facts = observed.copy()
    ix = tuple(coords.T)
    facts[ix] = truth[ix]
    if (int((observed < 0).sum()-(facts < 0).sum()) != budget
            or not np.array_equal(facts[facts >= 0], truth[facts >= 0])):
        raise ValueError("invalid evidence prefix")
    return facts


def assess(truth, prior, facts, blocks, answers):
    masks = regions(blocks, facts)
    # Isolate transfer beyond the rectangles supplying calibration contrasts.
    gaps = facts[tuple(blocks.transpose(2, 0, 1))] < 0
    singles = np.zeros_like(facts, dtype=bool)
    singles[tuple(blocks[gaps.sum(axis=1) == 3].reshape(-1, 2).T)] = True
    masks["single"] = singles & masks["touched"]
    masks["calibration"] = ~singles & masks["touched"]
    metrics = {}
    for name, prediction in answers.items():
        counts = {k: score(truth, prior, prediction, facts, mask) for k, mask in masks.items()}
        for key, total in counts["all"].items():
            if counts["touched"][key]+counts["untouched"][key] != total:
                raise ValueError("invalid partition")
        metrics[name] = dict(**counts, digest=binding(prediction))
    return metrics


def table(seed, repeat, family, observed, base, blocks):
    prior, info = logic.infer(observed)
    plan = data.plan(blocks)
    row = dict(seed=seed, repeat=repeat, family=family, initial=binding(observed, base, blocks, plan),
               inference=info, answered=prior is not None)
    if prior is None:
        return row
    row.update(prior=binding(prior), base_errors=int((prior != base).sum()), worlds=[])
    model = Layout(observed, prior)
    states = {}
    for kind, truth in data.worlds(seed, repeat, family, base, blocks):
        budgets = []
        for budget in BUDGETS:
            facts = disclose(observed, truth, plan, budget)
            marker = binding(facts)
            outputs, selection = model.propose(facts)
            if tuple(outputs) != ARMS or binding(facts) != marker:
                raise ValueError("arm set or facts changed")
            marker2 = binding(*outputs.values())
            if states.setdefault(marker, marker2) != marker2:
                raise ValueError("same observations but different predictions")
            results = assess(truth, prior, facts, blocks, outputs)
            if (results["memory"]["all"]["missing"] != 64-budget
                    or any(results[k]["untouched"]["changed"] for k in ARMS if k != "memory")):
                raise ValueError("unearned cross-block transfer")
            budgets.append(dict(budget=budget, facts=marker, selection=selection, scores=results))
        row["worlds"].append(dict(kind=kind, target=binding(truth), budgets=budgets))
    if tuple(w["kind"] for w in row["worlds"]) != data.KINDS:
        raise ValueError("incomplete condition grid")
    return row


def study():
    rows = []
    for seed in SEEDS:
        rows.extend(table(seed, *args) for args in data.generate(seed))
        print("measured", seed, flush=True)
    grid = {(s, r, f) for s in SEEDS for r in range(data.REPEATS) for f in data.FAMILIES}
    if len(rows) != len(grid) or {(r["seed"], r["repeat"], r["family"]) for r in rows} != grid:
        raise ValueError("incomplete table grid")
    return rows


def run(folder=None):
    start, head = clock(), head_sha()
    payload = dict(rows=study(), seeds=SEEDS, sources=sources(__file__, "unseen-scope-protocol.md"),
                   active_modules=ARMS, internal_steps=1, simulated_observations=BUDGETS,
                   coverage="all initial proposals, every unseen pair, all seven conditions",
                   known_deviations=["handwritten scopes", "binary alternatives", "shared base",
                                     "fixed disclosure order independent of truth", "CPU only"])
    save_or_audit(payload, folder, DOMAIN, start, head)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
