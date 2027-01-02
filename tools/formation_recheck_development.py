"""One extra observation to audit a tentative extrapolation, with paired exclusions."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from fold_lm.v05_benchmarks import unseen_symbol, formation_recheck as policy
from fold_lm.v05_benchmarks.unseen_scope import Layout
from tools import formation_bank_data as data
from tools.revision_development import binding, clock, head_sha, save_or_audit, sources, logic


DOMAIN = "formation-recheck-v1"
DEV = tuple(range(942101, 942125))
ARMS = ("fixed", "keep", "random-all", "random-symbol", "target-all", "target-symbol")


def prepare(layout, facts, order):
    evidence = layout.encode(facts)
    empty = (evidence < 0).all(axis=1)
    coords = layout.coords[empty].reshape(-1, 2)
    if (len(coords) != 16 or not np.array_equal(np.sort((evidence >= 0).sum(1)), [0]*4+[1]*8+[3]*4)):
        raise ValueError("unexpected budget")
    symbols = layout.base[empty].reshape(-1)
    guarded = unseen_symbol.propose(layout, facts)[0]["guarded"]
    bits = (guarded[tuple(coords.T)] != symbols).astype(np.int64)
    return coords, symbols, bits, policy.select(bits, order)


def assess(layout, facts, order, truth):
    start = clock()
    coords, symbols, bits, selected = prepare(layout, facts, order)
    planning = clock()-start
    mask = np.ones(16, dtype=bool)
    mask[list(selected)] = False
    predictions = dict(fixed=np.zeros_like(bits), keep=bits)
    observations, times = {}, {}
    for name, idx in zip(("random", "target"), selected, strict=True):
        # One direct read per alternative policy. Its result never reaches the other.
        answer = int(truth[tuple(coords[idx])] != symbols[idx])
        observations[name] = answer
        for scope in ("all", "symbol"):
            key = name+"-"+scope
            start = clock()
            updated = policy.revise(bits, symbols, idx, answer, scope)
            times[key] = clock()-start
            if updated[idx] != answer:
                raise ValueError("lost direct observation")
            predictions[key] = updated
    # Remove both policies' checked locations from every score.
    labels = (truth[tuple(coords.T)] != symbols).astype(np.int64)
    if int(mask.sum()) not in (14, 15):
        raise ValueError("missing common questions")
    scores = {}
    for name, pred in predictions.items():
        scores[name] = dict(right=int((pred[mask] == labels[mask]).sum()),
                            recovered=int((mask & (labels == 1) & (pred == 1)).sum()),
                            damaged=int((mask & (labels == 0) & (pred == 1)).sum()),
                            revoked=int((mask & (bits == 1) & (pred == 0)).sum()))
    return dict(input=binding(facts, order, coords, symbols, bits), trial=binding(labels, *predictions.values()),
                selected=list(selected), observations=observations, eligible=int(bits.sum()), total=int(mask.sum()),
                scores=scores, ns=dict(prepare=planning, **times))


def study(seeds):
    tables, rows, seen = [], [], set()
    for seed in seeds:
        for repeat, family, observed, base, blocks in data.data.generate(seed):
            if family != data.prior.HOLDOUT:
                continue
            visible = binding(observed)
            if visible in seen:
                raise ValueError("repeated layout")
            seen.add(visible)
            prior, info = logic.infer(observed)
            table = dict(seed=seed, repeat=repeat, family=family, visible=visible, inference=info,
                         answered=prior is not None)
            tables.append(table)
            if prior is None:
                continue
            table["base_errors"] = int((prior != base).sum())
            layout = Layout(observed, prior)
            order = data.data.rng(seed, repeat, family, DOMAIN).permutation(16)
            by_kind = {}
            for kind, truth in data.conditions(seed, repeat, family, base, blocks, False):
                facts = data.disclose(observed, truth, data.data.plan(blocks), 20)
                row = assess(layout, facts, order, truth)
                row.update(seed=seed, repeat=repeat, kind=kind)
                rows.append(row)
                by_kind[kind] = row
            if tuple(by_kind) != data.KINDS or any(by_kind["symbol"][k] != by_kind["twin"][k]
                                                   for k in ("input", "selected")):
                raise ValueError("twin visibility mismatch or missing condition")
    if len(tables) != len(seeds)*data.data.REPEATS or not rows:
        raise ValueError("missing tables")
    return tables, rows


def normalized(rows):
    for r in rows:
        if set(r["ns"]) != {"prepare", *ARMS[2:]} or min(r["ns"].values()) <= 0:
            raise ValueError("invalid timing")
    return [{k: v for k, v in r.items() if k != "ns"} for r in rows]


def run(folder=None):
    start, head = clock(), head_sha()
    tables, rows = study(DEV)
    normalized(rows)
    payload = dict(dev=tables, rows=rows, seeds=DEV, active_modules=ARMS, simulated_observations=21,
                   coverage="intersection after both check addresses have been excluded",
                   known_deviations=["synthetic", "hand-coded transfer and revocation", "one sampled order",
                                     "fixed and keep ignore the extra fact outside its own address"],
                   sources=sources(__file__, "formation-recheck-protocol.md"))
    save_or_audit(payload, folder, DOMAIN, start, head, normalized)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
