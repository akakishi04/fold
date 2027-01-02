"""Measure the benefit of sharing table context against exact query deduplication."""
from __future__ import annotations

import argparse
import copy
from hashlib import sha256
import json
from pathlib import Path
import platform
from time import perf_counter_ns as clock
import uuid

import numpy as np
import torch

from fold_lm.v05_benchmarks import unseen_inputs as data, selective_identity as logic
from fold_lm.v05_benchmarks.unseen_reuse import logits, macs
from fold_lm.v05_benchmarks.unseen_scope import Layout
from fold_lm.v05_benchmarks.unseen_features import features
from fold_lm.v05_benchmarks.c371_route_experiment import _peak_rss
from tools import unseen_learning as prior, unseen_replication as replication
from tools.replay_value_development import ROOT, _store
from tools.revision_development import binding, head_sha, sources
from tools.unseen_development import disclose

DOMAIN = "unseen-reuse-v1"
SEEDS = tuple(range(935101, 935113))
CORES = ("fold", "dense")
MODES = ("query", "query_unique", "table", "table_shared", "table_unique")


def train(parent, folder, audit):
    frozen, seen, size = replication.load_models(parent)
    saved = json.loads((parent/"manifest.json").read_bytes())
    saved_order = {r["init"]: r["draws"] for r in saved["trained"]}
    records, tx, ty, _ = prior.dataset(prior.TRAIN, True)
    if binding(tx, ty) != saved["train_digest"] or records != saved["train"]:
        raise ValueError("changed training data")
    x, y = prior.tensor(tx).flip(1), torch.from_numpy(ty)
    pairs, trained = {}, []
    for init in prior.INITS:
        for core in CORES:
            model, report = prior.fit(folder, audit, core, init, x, y)
            if report["draws"] != saved_order[init]:
                raise ValueError("different training draws")
            name = f"{core}-{init}"
            pairs[name] = (frozen[name], model)
            trained.append(report)
    return pairs, trained, seen, size


@torch.inference_mode()
def compare(pair, x, offset, timed):
    if len(x) != 44:
        raise ValueError("expected a complete batch of queries")
    order = MODES[offset:]+MODES[:offset]
    timings = {m: [] for m in MODES}
    answers = {}
    for modes in (order, order[::-1]) if timed else (order,):
        for mode in modes:
            model = pair[int(mode.startswith("table"))]
            start = clock()
            raw = logits(model, x, mode)
            elapsed = clock()-start
            if timed:
                timings[mode].append(elapsed)
            if mode in answers and not torch.equal(answers[mode], raw):
                raise ValueError("nonrepeatable inference")
            answers[mode] = raw
    gaps, changes = {}, {}
    for mode in MODES:
        ref = answers[mode.split("_")[0]]
        gaps[mode] = float((answers[mode]-ref).abs().max())
        changes[mode] = int((answers[mode].argmax(-1) != ref.argmax(-1)).sum())
    return answers, timings, gaps, changes


def assess(pair, x, coords, layout, facts, truth, offset, timed):
    unique = int(torch.unique(x[:, 0], dim=0).shape[0])
    answers, timings, gaps, changes = compare(pair, x, offset, timed)
    indices = tuple(coords.T)
    prior_answer = layout.prior[indices]
    correct_flip = truth[indices] != prior_answer
    if not np.array_equal(np.where(correct_flip, layout.alt[layout.encode(facts) < 0], prior_answer),
                          truth[indices]):
        raise ValueError("non-binary target")
    report = {}
    for key in MODES:
        flips = answers[key].argmax(-1).numpy().astype(bool)
        report[key] = dict(right=int((flips == correct_flip).sum()),
                           damaged=int((flips & ~correct_flip).sum()),
                           recovered=int((flips & correct_flip).sum()),
                           digest=binding(flips), max_error=gaps[key], differences=changes[key],
                           macs=macs(pair[int(key.startswith("table"))], key, len(x), unique))
    return dict(unique=unique, scores=report, timings=timings)


def study(pairs, seen):
    rows = []
    for seed in SEEDS:
        for repeat, family, observed, base, blocks in data.generate(seed):
            if family != prior.HOLDOUT:
                continue
            if binding(observed) in seen:
                raise ValueError("duplicate layout")
            seen.add(binding(observed))
            plan = data.plan(blocks)
            proposal, info = logic.infer(observed)
            row = dict(seed=seed, repeat=repeat, input=binding(observed, base, blocks, plan),
                       inference=info, answered=proposal is not None)
            rows.append(row)
            if proposal is None:
                continue
            layout = Layout(observed, proposal)
            row.update(cases={}, base_errors=int((proposal != base).sum()))
            for j, (kind, truth) in enumerate(prior.cases(seed, repeat, family, base, blocks, False)):
                facts = disclose(observed, truth, plan, prior.BUDGET)
                coords, raw = features(layout, facts)
                x = prior.tensor(raw)
                reports = {name: assess(pair, x, coords, layout, facts, truth, (len(rows)+j+i) % len(MODES),
                                        repeat == 0) for i, (name, pair) in enumerate(pairs.items())}
                row["cases"][kind] = dict(features=binding(coords, raw, facts), truth=binding(truth), arms=reports)
            if tuple(row["cases"]) != prior.KINDS:
                raise ValueError("missing condition")
        if (seed-SEEDS[0]+1) % 4 == 0:
            print("measured", seed, flush=True)
    grid = {(s, r) for s in SEEDS for r in range(data.REPEATS)}
    if {(r["seed"], r["repeat"]) for r in rows} != grid or len(rows) != len(grid):
        raise ValueError("incomplete grid")
    return rows


def normalize(rows):
    result = copy.deepcopy(rows)
    for row in result:
        for cell in row.get("cases", {}).values():
            for arm in cell["arms"].values():
                times = arm.pop("timings")
                for key in MODES:
                    values = times[key]
                    if len(values) != (2 if row["repeat"] == 0 else 0) or any(t <= 0 for t in values):
                        raise ValueError("invalid measurement")
    return result


def run(parent, folder=None):
    audit = folder is not None
    start, head = clock(), head_sha()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    if not audit:
        folder = ROOT/"runs"/(DOMAIN+"-"+uuid.uuid4().hex)
        folder.mkdir(parents=True, exist_ok=False)
        print(folder, flush=True)
    pairs, trained, seen, size = train(parent, folder, audit)
    rows = study(pairs, seen)
    clean = normalize(rows)
    payload = dict(trained=trained, parent=replication.FROZEN, parent_bytes=size,
                   experiment_id=DOMAIN, native_test=False, stage="V5-B development",
                   training_steps=prior.STEPS, seeds=list(SEEDS), train_seeds=list(prior.TRAIN),
                   initializations=list(prior.INITS), active_modules=list(pairs), internal_steps=2,
                   simulated_observations=prior.BUDGET, retrieval=0, external_acquisition=0,
                   coverage="all 44 hidden queries per table, timing on first repeat",
                   known_deviations=["common feature stage excluded from timing", "shared CPU",
                                     "synthetic composition", "table already grouped"],
                   sources=sources(__file__, "unseen-reuse-protocol.md"))
    if audit:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if any(saved[k] != v for k, v in payload.items()) or normalize(saved["rows"]) != clean:
            raise ValueError("reproduction mismatch")
        print("verified", sha256(raw).hexdigest(), len(trained), len(rows))
        return
    peak, method = _peak_rss()
    manifest = dict(**payload, rows=rows, commit_sha=head, seconds=(clock()-start)/1.e9,
                    peak_ram_bytes=peak, peak_method=method, precision="CPU float32, float64 loss",
                    gpu_used=False, peak_vram_bytes=0, python=platform.python_version(),
                    torch=str(torch.__version__), numpy=np.__version__, host=platform.system(),
                    serialized_bytes=sum(r["bytes"] for r in trained))
    print(_store(folder/"manifest.json", manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    run(args.parent, args.audit)
