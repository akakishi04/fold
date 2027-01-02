"""Direct evidence across batches, a silent value change, and a return to A."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from fold_lm.v05_benchmarks import exception_inputs as data, selective_identity as logic
from fold_lm.v05_benchmarks.scoped_evidence import ScopedEvidence
from tools.evidence_development import required
from tools.revision_development import binding, clock, head_sha, oracle, save_or_audit, sources

DOMAIN = "scoped-evidence-v1"
SEEDS = (929101, 929202, 929303)
SIZE = 16
ORDER = "AAAABBBBAAAA"
ARMS = ("fresh", "blind", "flush", "keyed")


def batches(observed, commands, order, a, b, arm):
    """Only the simulated observer and scorer see a and b."""
    if arm not in ARMS:
        raise ValueError("unknown evidence policy")
    bank = None
    results = []
    for t, revision in enumerate(ORDER):
        if bank is None or arm == "fresh":
            bank = ScopedEvidence(observed, "stream", capacity=2 if arm == "keyed" else 1)
        key = "A" if arm == "blind" else revision
        indices = order[t*SIZE:(t+1)*SIZE]
        if len(indices) != SIZE:
            raise ValueError("incomplete batch")
        subset = tuple(x[indices] for x in commands)
        bank.start(key, subset)
        before = bank.facts.copy()
        ready = int((bank.history >= 0).all(axis=(1, 2)).sum())
        truth = a if revision == "A" else b
        reference = oracle(truth, *subset)
        asked = []
        while (p := bank.suggest()) is not None:
            if before[p] >= 0 or p in asked or len(asked) >= len(observed)*2:
                raise ValueError("repeated or unnecessary observation")
            asked.append(p)
            bank.accept(key, *p, truth[p])
        exact = int((bank.history == reference).all(axis=(1, 2)).sum())
        if (bank.history < 0).any():
            raise ValueError("incomplete history")
        if arm != "blind" and (exact != SIZE or set(asked) != required(reference, subset, before)
                               or (bank.facts[bank.facts >= 0] != truth[bank.facts >= 0]).any()):
            raise ValueError("unsafe evidence or excess questions")
        results.append(dict(asked=asked, ready=ready, exact=exact, state_bytes=bank.state_bytes(),
                            wrong=int((bank.history != reference).sum()),
                            digest=binding(before, bank.facts, bank.history)))
    if arm == "keyed":
        for key in ("A", "B"):
            positions = [i for i, k in enumerate(ORDER) if k == key]
            requested = [p for i in positions for p in results[i]["asked"]]
            ix = np.concatenate([order[i*SIZE:(i+1)*SIZE] for i in positions])
            cmd = tuple(x[ix] for x in commands)
            needed = required(oracle(a if key == "A" else b, *cmd), cmd, observed)
            if len(requested) != len(needed) or set(requested) != needed:
                raise ValueError("distinct per-version path count not attained")
    return results


def study():
    rows = []
    for seed in SEEDS:
        for repeat, family, observed, coords, commands in data.generate(seed):
            proposal, detail = logic.infer(observed)
            order = data._rng(seed, repeat, "reuse-order-v1").permutation(len(commands[0]))[:SIZE*len(ORDER)]
            if len(np.unique(order)) != SIZE*len(ORDER):
                raise ValueError("reused program index")
            row = dict(seed=seed, repeat=repeat, family=family, inference=detail,
                       input=binding(observed, coords, *commands, order), answered=proposal is not None)
            if proposal is not None:
                _, a = next(data.worlds(proposal, coords))
                b = a.copy()
                eligible = observed < 0
                eligible[tuple(coords.T)] = False
                choices = np.argwhere(eligible)
                draw = data._rng(seed, repeat, "change-v1/"+family).integers(len(choices))
                outside = tuple(map(int, choices[draw]))
                b[outside] = (a[outside]+1) % len(a)
                row.update(worlds=binding(a, b), changed=outside, arms={
                    arm: batches(observed, commands, order, a, b, arm) for arm in ARMS})
            rows.append(row)
        print("measured", seed, flush=True)
    grid = {(s, r, f) for s in SEEDS for r in range(data.REPEATS) for f in data.FAMILIES}
    if len(rows) != len(grid) or {(r["seed"], r["repeat"], r["family"]) for r in rows} != grid:
        raise ValueError("incomplete proposal grid")
    return rows


def run(folder=None):
    start, head = clock(), head_sha()
    payload = dict(rows=study(), seeds=SEEDS, sources=sources(__file__, "scoped-evidence-protocol.md"),
                   active_modules=ARMS, internal_steps=data.DEPTH, batch=SIZE, revisions=ORDER,
                   simulated_observations="only on demand", coverage="all answered proposals, 12 batches",
                   known_deviations=["external version labels", "synthetic drift", "shared CPU",
                                     "only two revisions", "exact responses"])
    save_or_audit(payload, folder, DOMAIN, start, head)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
