"""V5-B change where 20 facts are collected. Keep all 16 target addresses fixed."""
from __future__ import annotations

import argparse
from pathlib import Path
import json
import platform
from time import perf_counter_ns as clock
import uuid

import numpy as np
import torch

from fold_lm.v05_benchmarks import formation_plan, unseen_symbol
from fold_lm.v05_benchmarks.unseen_scope import Layout
from tools import formation_swap as swap, formation_bank_data as data
from tools import formation_relation_development as rel, formation_bank_development as bank
from tools.replay_value_development import ROOT, _store
from tools.revision_development import binding, head_sha, sources

DOMAIN = "formation-plan-v1"
DEV = tuple(range(939101, 939125))
PLANS = ("original", "coverage", "repeat")
RULES = ("fixed", "linked", "guarded")
GROUPS = ("pair", "grid", "dense", "grid-dense", "hand")


def support(layout, probes):
    """Score coverage using distinct rectangles, before any labels are revealed."""
    known = np.zeros_like(layout.initial, dtype=bool)
    known[tuple(probes.T)] = True
    observed = known[layout.index]
    empty = ~observed.any(axis=1)
    coords = layout.coords[empty].reshape(-1, 2)
    if (len(coords) != 16 or not np.array_equal(np.sort(observed.sum(1)), [0]*4+[1]*8+[3]*4)
            or not known.sum() == 20):
        raise ValueError("invalid probe schedule")
    match = layout.base[None] == layout.base[empty].reshape(16, 1, 1)
    count = (match & observed).any(axis=2).sum(axis=1)
    return coords, count


def bits(values):
    if values.shape != (16,) or not np.isin(values, [0, 1]).all():
        raise ValueError("expected sixteen binary observations")
    return int.from_bytes(np.packbits(values.astype(np.uint8)).tobytes(), "big")


def samples(layout, blocks, choices, worlds, table_id):
    if tuple(choices) != PLANS or not np.array_equal(choices["original"], data.data.plan(blocks)):
        raise ValueError("changed baseline")
    ref, _ = support(layout, choices["original"])
    targets = {}
    rows, records, rules = [], [], []
    for name, probes in choices.items():
        coords, count = support(layout, probes)
        if not np.array_equal(ref, coords):
            raise ValueError("changed primary questions")
        for kind, truth in worlds:
            facts = data.disclose(layout.initial, truth, probes, 20)
            record = data.example(layout, facts, truth, blocks)
            events, query, hand, y, region = record
            mask = region == 0
            if not np.array_equal(query[mask, :2], ref) or bits(y[mask]) != targets.setdefault(kind, bits(y[mask])):
                raise ValueError("unpaired evaluation")
            if not np.array_equal(facts[tuple(ref.T)], np.full(16, -1)):
                raise ValueError("probed target")
            out, _ = unseen_symbol.propose(layout, facts)
            decisions = {}
            for rule in RULES:
                proposal = out[rule]
                if not np.array_equal(proposal[facts >= 0], facts[facts >= 0]):
                    raise ValueError("overwrote a fact")
                decisions[rule] = (proposal[tuple(query[:, :2].T)] != query[:, 2]).astype(np.int64)
            rules.append(decisions)
            records.append(record)
            rows.append(dict(table=table_id, plan=name, kind=kind, probes=binding(probes),
                             chosen=int((probes != choices["original"]).any(1).sum()),
                             covered=int((count >= 1).sum()), repeated=int((count >= 2).sum()),
                             support=count.tolist(), coords=binding(coords), labels=bits(y[mask]),
                             input=binding(events, query, hand), target=binding(truth, y, region)))
    return rows, records, rules


@torch.inference_mode()
def score(rows, records, rules, arms):
    arrays = [np.stack(items) for items in zip(*records, strict=True)]
    e, q, hand, y, count = arrays
    split = data.Split([], rows, torch.from_numpy(e), torch.from_numpy(q),
                       data.prior.tensor(hand), torch.from_numpy(y), count, binding(*arrays))
    holes = rel.layout_from_records(split.events, split.queries)
    batches = dict(hand=split, pair=rel.recode(split, None), grid=rel.recode(split, holes))
    predictions = {k: np.stack([r[k] for r in rules]) for k in RULES}
    for name, (model, mode) in arms.items():
        logits = torch.cat([bank.call(model, batches[mode], ix) for ix in bank.blocks(split)])
        predictions[name] = bank.validate(logits)
    symbols = {}
    for i, row in enumerate(rows):
        choices = {name: values[i] for name, values in predictions.items()}
        row["prediction"] = binding(*choices.values())
        row["scores"] = {}
        for name, v in choices.items():
            regions = data.score(y[i], v, count[i])
            row["scores"][name] = dict(**regions["zero"], all_right=regions["all"]["right"],
                                       choices=bits(v[count[i] == 0]))
        if row["kind"] == "symbol":
            symbols[row["plan"]] = (row["input"], row["prediction"])
        if row["kind"] == "twin" and symbols[row["plan"]] != (row["input"], row["prediction"]):
            raise ValueError("counterfactual mismatch")
    return split.digest


def study(seeds, arms, seen):
    tables, rows, timing = [], [], []
    seen = set(seen)
    for seed in seeds:
        for repeat, family, observed, base, blocks in data.data.generate(seed):
            if family != data.prior.HOLDOUT:
                continue
            visible = binding(observed)
            if visible in seen:
                raise ValueError("reused layout")
            seen.add(visible)
            proposal, info = swap.logic.infer(observed)
            t = dict(seed=seed, repeat=repeat, family=family, visible=visible, inference=info,
                     answered=proposal is not None)
            tables.append(t)
            if proposal is None:
                continue
            layout = Layout(observed, proposal)
            original = data.data.plan(blocks)
            start = clock()
            choices = formation_plan.plans(layout, original)
            timing.append(clock()-start)
            worlds = list(data.conditions(seed, repeat, family, base, blocks, False))
            if tuple(w[0] for w in worlds) != data.KINDS:
                raise ValueError("missing conditions")
            current, records, rules = samples(layout, blocks, choices, worlds, len(tables)-1)
            t.update(base_errors=int((base != proposal).sum()), proposal=binding(proposal),
                     batch=score(current, records, rules, arms))
            rows.extend(current)
    expected = [(seed, rep) for seed in seeds for rep in range(data.data.REPEATS)]
    if ([(t["seed"], t["repeat"]) for t in tables] != expected
            or len(rows) != len(timing)*len(PLANS)*len(data.KINDS) or not timing or min(timing) <= 0):
        raise ValueError("invalid coverage")
    return tables, rows, timing


def run(first, second, folder=None):
    start, head = clock(), head_sha()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    models, seen, _ = swap.frozen(first, second)
    arms = {k: v for k, v in models.items() if k.rsplit("-", 1)[0] in GROUPS}
    tables, rows, timing = study(DEV, arms, seen)
    payload = dict(experiment_id=DOMAIN, stage="V5-B development", native_test=False, dev=tables, rows=rows,
                   parents=swap.PARENTS, active_modules=[*RULES, *arms], seeds=list(DEV), plans=list(PLANS),
                   simulated_observations=20, internal_steps=2, retrieval=0, external_acquisition=0,
                   coverage="16 matched unobserved cells per answered table and condition",
                   known_deviations=["synthetic", "fixed rectangle allocation", "supplied probe policy",
                                     "secondary 44-cell comparisons change questions"],
                   sources=sources(__file__, "formation-plan-protocol.md"))
    if folder is not None:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if (any(saved[k] != v for k, v in payload.items()) or len(saved["planner_ns"]) != len(timing)
                or min(saved["planner_ns"]) <= 0):
            raise ValueError("reproduction mismatch")
        print("verified", swap.sha256(raw).hexdigest(), len(rows))
        return
    peak, method = bank._peak_rss()
    folder = ROOT/"runs"/(DOMAIN+"-"+uuid.uuid4().hex)
    folder.mkdir(parents=True, exist_ok=False)
    print(folder, flush=True)
    manifest = dict(**payload, commit_sha=head, seconds=(clock()-start)/1.e9, planner_ns=timing,
                    peak_ram_bytes=peak, peak_method=method, precision="CPU float32", gpu_used=False,
                    peak_vram_bytes=0, python=platform.python_version(), torch=str(torch.__version__),
                    numpy=np.__version__, host=platform.system())
    print(_store(folder/"manifest.json", manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    run(args.first, args.second, args.audit)
