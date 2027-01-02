"""Test an unseen out-of-scope exception and an observation-only reference."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from fold_lm.v05_benchmarks import exception_inputs as data, selective_identity as logic
from fold_lm.v05_benchmarks.evidence_replay import EvidenceReplay
from fold_lm.v05_benchmarks.revision_query import RevisionQuery
from tools.revision_development import binding, clock, head_sha, oracle, save_or_audit, sources

DOMAIN = "evidence-v1"
SEEDS = (928101, 928202, 928303)
SIZE = 16


def required(reference, commands, facts):
    """Scorer only. Distinct addresses missing on complete reference paths."""
    _, dest, values = commands
    rows, steps = np.where(values < 0)
    d = dest[rows, steps]
    x = reference[rows, steps, d]
    y = reference[rows, steps, 1-d]
    return {(i, j) for i, j in zip(x.tolist(), y.tolist()) if facts[i, j] < 0}


def collect(model, truth, reference, strict):
    initial = model.facts.copy()
    asked = []
    complete = []
    while True:
        known = model.history >= 0
        if strict and (model.history[known] != reference[known]).any():
            raise ValueError("unobserved value presented as a fact")
        complete.append(int(known.all(axis=(1, 2)).sum()))
        cell = model.suggest()
        if cell is None:
            break
        if cell in asked or initial[cell] >= 0 or len(asked) >= len(initial)*2:
            raise ValueError("redundant request or budget overrun")
        asked.append(cell)
        model.accept(*cell, truth[cell])
    if complete[-1] != len(reference) or (model.facts[model.facts >= 0] != truth[model.facts >= 0]).any():
        raise ValueError("lost facts or incomplete histories")
    return dict(asked=asked, complete=complete, state_bytes=model.state_bytes(),
                exact=int((model.history == reference).all(axis=(1, 2)).sum()),
                wrong=int((model.history != reference).sum()), digest=binding(model.history, model.facts))


def evaluate(observed, proposal, commands, first, truth):
    reference = oracle(truth, *commands)
    supplied = observed.copy()
    supplied[first] = truth[first]
    provisional = RevisionQuery(observed, proposal, commands, (*first, truth[first]))
    local = collect(provisional, truth, reference, False)
    if len(local["asked"]) > 3:
        raise ValueError("outside provisional scope")
    result = dict(local=local, reference=binding(truth, reference))
    for label, facts in (("supplied", supplied), ("cold", observed)):
        report = collect(EvidenceReplay(facts, commands), truth, reference, True)
        needed = required(reference, commands, facts)
        if set(report["asked"]) != needed or report["wrong"]:
            raise ValueError("path bound or value mismatch")
        result[label] = dict(**report, lower_bound=len(needed))
    return result


def compare(observed, proposal, commands, coords, outside):
    if observed[outside] >= 0 or outside in set(map(tuple, coords)):
        raise ValueError("expected a separate hidden cell")
    first = tuple(coords[0])
    results = []
    for mask, truth in data.worlds(proposal, coords):
        changed = truth.copy()
        changed[outside] = (int(changed[outside])+1) % len(truth)
        a = evaluate(observed, proposal, commands, first, truth)
        b = evaluate(observed, proposal, commands, first, changed)
        if (a["local"]["wrong"] or a["local"]["asked"] != b["local"]["asked"]
                or a["local"]["digest"] != b["local"]["digest"]
                or (outside in b["supplied"]["asked"]) != bool(b["local"]["wrong"])):
            raise ValueError("paired locality control failed")
        results.append(dict(mask=mask, control=a, outside=b))
    return results


def study():
    rows = []
    for seed in SEEDS:
        for repeat, family, observed, coords, commands in data.generate(seed):
            proposal, detail = logic.infer(observed)
            order = data._rng(seed, repeat, "evidence-workload-v1").permutation(len(commands[0]))
            subset = tuple(x[order[:SIZE]] for x in commands)
            eligible = observed < 0
            eligible[tuple(coords.T)] = False
            choices = np.argwhere(eligible)
            draw = data._rng(seed, repeat, "outside-v1/"+family).integers(len(choices))
            outside = tuple(map(int, choices[draw]))
            row = dict(seed=seed, repeat=repeat, family=family, inference=detail, outside=outside,
                       input=binding(observed, coords, *subset), answered=proposal is not None)
            if proposal is not None:
                row.update(initial=binding(proposal), pairs=compare(observed, proposal, subset, coords, outside))
                if [p["mask"] for p in row["pairs"]] != list(range(8)):
                    raise ValueError("missing pair")
            rows.append(row)
        print("measured", seed, flush=True)
    grid = {(s, r, f) for s in SEEDS for r in range(data.REPEATS) for f in data.FAMILIES}
    if len(rows) != len(grid) or {(r["seed"], r["repeat"], r["family"]) for r in rows} != grid:
        raise ValueError("incomplete proposal grid")
    return rows


def run(folder=None):
    start, head = clock(), head_sha()
    payload = dict(rows=study(), seeds=SEEDS, sources=sources(__file__, "evidence-protocol.md"),
                   active_modules=["local", "supplied", "cold"], internal_steps=data.DEPTH, batch=SIZE,
                   simulated_observations="0 or 1 supplied, remaining on demand",
                   coverage="all answered proposals, 8 paired worlds with and without extra exception",
                   known_deviations=["exact external observations", "synthetic single extra exception",
                                     "shared CPU", "independent missing facts for certification"])
    save_or_audit(payload, folder, DOMAIN, start, head)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
