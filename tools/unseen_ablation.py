"""V5-B separate supplied table statistics from recurrent core capacity."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from time import perf_counter
import uuid

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from fold_lm.v05_benchmarks import unseen_core as net, unseen_inputs as data, selective_identity as logic
from fold_lm.v05_benchmarks.unseen_scope import Layout
from fold_lm.v05_benchmarks.unseen_features import features
from fold_lm.v05_benchmarks.c371_route_experiment import _peak_rss
from tools import unseen_learning as prior, unseen_replication as replication
from tools.replay_value_development import ROOT, _store
from tools.revision_development import binding, head_sha, sources
from tools.selective_development import checkpoint
from tools.unseen_development import disclose

DOMAIN = "unseen-ablation-v1"
SEEDS = tuple(range(934101, 934125))
TRAINED = ("fold-query", "fold-context", "dense-query", "tiny-full", "tiny-query")


def mask(x, mode):
    if mode not in ("full", "query", "context") or x.ndim != 3 or x.shape[1:] != (2, 8):
        raise ValueError("unknown feature subset")
    if mode == "full":
        return x
    result = x.clone()
    result[:, 1 if mode == "query" else 0] = 0.
    return result


def build(core):
    if core == "tiny":
        model = nn.Sequential(nn.Flatten(1), nn.Linear(16, 16), nn.GELU(), nn.Linear(16, 2))
        return model, dict(params=sum(p.numel() for p in model.parameters()), active_macs=16*16+16*2)
    model = net.Model(core)
    return model, net.stats(model)


def fit(folder, audit, variant, init, x, y):
    core, mode = variant.split("-")
    x = mask(x, mode)
    torch.manual_seed(init)
    model, size = build(core)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.004, weight_decay=0.)
    generator = torch.Generator().manual_seed(init+9000)
    batches = torch.randint(len(x), (prior.STEPS, prior.BATCH), generator=generator)
    before = prior.loss(model, x, y)
    for ids in batches:
        optimizer.zero_grad(set_to_none=True)
        loss = F.cross_entropy(model(x[ids]), y[ids])
        if not torch.isfinite(loss):
            raise ValueError("nonfinite loss")
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        optimizer.step()
    model.eval()
    stored = checkpoint(folder/f"{variant}-{init}.pt", model, audit)
    return model, dict(**size, **stored, variant=variant, init=init, draws=binding(batches.numpy()),
                       before=before, after=prior.loss(model, x, y))


def evaluation(seen):
    records, xs, samples = [], [], []
    for seed in SEEDS:
        for repeat, family, observed, base, blocks in data.generate(seed):
            if family != prior.HOLDOUT:
                continue
            visible = binding(observed)
            if visible in seen:
                raise ValueError("repeated observation table")
            seen.add(visible)
            proposal, info = logic.infer(observed)
            plan = data.plan(blocks)
            item = dict(seed=seed, repeat=repeat, family=family, inference=info, visible=visible,
                        initial=binding(observed, base, blocks, plan), answered=proposal is not None)
            records.append(item)
            if proposal is None:
                continue
            model = Layout(observed, proposal)
            item.update(base_errors=int((base != proposal).sum()), cases={})
            for kind, truth in prior.cases(seed, repeat, family, base, blocks, True):
                facts = disclose(observed, truth, plan, prior.BUDGET)
                coords, x = features(model, facts)
                if len(coords) != 44 or (facts[tuple(coords.T)] >= 0).any():
                    raise ValueError("invalid prediction set")
                xs.append(x)
                samples.append((item, kind, model, facts, coords, blocks, truth))
                item["cases"][kind] = dict(input=binding(facts, coords, x), truth=binding(truth))
            if tuple(item["cases"]) != prior.KINDS+("twin",):
                raise ValueError("incomplete worlds")
    grid = {(s, i) for s in SEEDS for i in range(data.REPEATS)}
    if {(r["seed"], r["repeat"]) for r in records} != grid or len(records) != len(grid):
        raise ValueError("incomplete tables")
    return records, np.concatenate(xs), samples


def execute(parent, folder, audit):
    frozen, seen, size = replication.load_models(parent)
    saved = json.loads((parent/"manifest.json").read_bytes())
    order = {r["init"]: r["draws"] for r in saved["trained"]}
    records, train_x, train_y, _ = prior.dataset(prior.TRAIN, True)
    if binding(train_x, train_y) != saved["train_digest"] or records != saved["train"]:
        raise ValueError("changed training split")
    x, y = prior.tensor(train_x), torch.from_numpy(train_y)
    models = {k: (v, "full") for k, v in frozen.items() if k.startswith(("fold-", "dense-"))}
    trained = []
    for init in prior.INITS:
        for variant in TRAINED:
            model, item = fit(folder, audit, variant, init, x, y)
            if order[init] != item["draws"]:
                raise ValueError("unpaired minibatches")
            trained.append(item)
            models[f"{variant}-{init}"] = (model, variant.split("-")[1])
        print("trained", init, flush=True)
    rows, dev_x, samples = evaluation(seen)
    predictions = {}
    with torch.inference_mode():
        features_t = prior.tensor(dev_x)
        for name, (model, mode) in models.items():
            logits = model(mask(features_t, mode))
            if not torch.isfinite(logits).all():
                raise ValueError("nonfinite predictions")
            predictions[name] = logits.argmax(-1).numpy()
    prior.measure(samples, predictions)
    return dict(rows=rows, trained=trained, parent_bytes=size, parent=replication.FROZEN,
                train_digest=saved["train_digest"], inputs=binding(dev_x), active_modules=list(models),
                sources=sources(__file__, "unseen-ablation.md"))


def run(parent, folder=None):
    audit = folder is not None
    start, head = perf_counter(), head_sha()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    if not audit:
        folder = ROOT/"runs"/(DOMAIN+"-"+uuid.uuid4().hex)
        folder.mkdir(parents=True, exist_ok=False)
        print(folder, flush=True)
    payload = dict(**execute(parent, folder, audit), experiment_id=DOMAIN, native_test=False,
                   stage="V5-B development", seeds=list(SEEDS), initializations=list(prior.INITS),
                   train_seeds=list(prior.TRAIN), training_steps=prior.STEPS, batch=prior.BATCH,
                   internal_steps=2, retrieval=0, external_acquisition=0, simulated_observations=prior.BUDGET,
                   coverage="44 unseen pairs including 16 on untouched rectangles, all proposals",
                   known_deviations=["handwritten features", "shared CPU", "held-out composition",
                                     "same exception generator", "twin stress excluded"])
    if audit:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if any(saved[k] != v for k, v in payload.items()):
            raise ValueError("ablation mismatch")
        print("verified", sha256(raw).hexdigest(), len(payload["trained"]), len(payload["rows"]))
        return
    peak, method = _peak_rss()
    manifest = dict(**payload, commit_sha=head, seconds=perf_counter()-start, peak_ram_bytes=peak,
                    peak_method=method, precision="CPU float32 with float64 loss", gpu_used=False,
                    peak_vram_bytes=0, python=platform.python_version(), torch=str(torch.__version__),
                    numpy=np.__version__, host=platform.system(),
                    serialized_bytes=sum(r["bytes"] for r in payload["trained"]))
    print(_store(folder/"manifest.json", manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    run(args.parent, args.audit)
