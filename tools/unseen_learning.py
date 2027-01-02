"""V5-B learned binary revision on held-out cells and a held-out table family."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
from time import perf_counter
import uuid

import numpy as np
import torch
from torch.nn import functional as F

from fold_lm.v05_benchmarks import selective_identity as logic, unseen_inputs as data
from fold_lm.v05_benchmarks import unseen_symbol_inputs as symbol, unseen_symbol as rules
from fold_lm.v05_benchmarks import unseen_core as net
from fold_lm.v05_benchmarks.unseen_features import features
from fold_lm.v05_benchmarks.unseen_scope import Layout
from fold_lm.v05_benchmarks.c371_route_experiment import _peak_rss
from tools.replay_value_development import ROOT, _store
from tools.revision_development import binding, head_sha, sources
from tools.selective_development import checkpoint
from tools.unseen_development import disclose
from tools.unseen_scores import regions, score

DOMAIN = "unseen-learning-v1"
TRAIN = (932001, 932002, 932003, 932004, 932005, 932006)
DEV = (932101, 932202, 932303)
INITS = (3901, 3902, 3903)
STEPS, BATCH, BUDGET = 240, 256, 20
HOLDOUT = "composition"
KINDS = (*data.KINDS, "symbol", "independent", "symbol_mixed")


def cases(seed, repeat, family, base, blocks, stress):
    yield from data.worlds(seed, repeat, family, base, blocks)
    for name, table in symbol.worlds(seed, repeat, family, base, blocks):
        if name == "clean" or (not stress and name == "twin"):
            continue
        yield "symbol_mixed" if name == "mixed" else name, table


def dataset(seeds, training):
    records, xs, ys, samples = [], [], [], []
    for seed in seeds:
        for repeat, family, observed, base, blocks in data.generate(seed):
            if training and family == HOLDOUT:
                continue
            plan = data.plan(blocks)
            proposal, info = logic.infer(observed)
            item = dict(seed=seed, repeat=repeat, family=family, input=binding(observed, base, blocks, plan),
                        visible=binding(observed), inference=info, answered=proposal is not None)
            records.append(item)
            if proposal is None:
                continue
            model = Layout(observed, proposal)
            item.update(base_errors=int((base != proposal).sum()), cases={})
            for kind, truth in cases(seed, repeat, family, base, blocks, not training):
                facts = disclose(observed, truth, plan, BUDGET)
                coords, features_raw = features(model, facts)
                ix = tuple(coords.T)
                if (coords.shape != (44, 2) or len(np.unique(coords, axis=0)) != 44
                        or not np.all(facts[ix] == -1)):
                    raise ValueError("invalid held-out coordinates")
                target = (truth[ix] != proposal[ix]).astype(np.int64)
                if not np.array_equal(np.where(target, model.alt[model.encode(facts) < 0], proposal[ix]),
                                      truth[ix]):
                    raise ValueError("non-binary target")
                marker = binding(coords, features_raw, facts)
                item["cases"][kind] = dict(input=marker, target=binding(truth, target))
                if kind == "twin" and item["cases"]["symbol"]["input"] != marker:
                    raise ValueError("twin leakage")
                xs.append(features_raw)
                ys.append(target)
                if not training:
                    samples.append((item, kind, model, facts, coords, blocks, truth))
            if tuple(item["cases"]) != KINDS+(() if training else ("twin",)):
                raise ValueError("incomplete conditions")
    expected = {(s, r, f) for s in seeds for r in range(data.REPEATS)
                for f in data.FAMILIES if not training or f != HOLDOUT}
    if (len(records) != len(expected)
            or {(x["seed"], x["repeat"], x["family"]) for x in records} != expected):
        raise ValueError("incomplete training or evaluation split")
    return records, np.concatenate(xs), np.concatenate(ys), samples


def majority(train_x, train_y, dev_x):
    """Empirical exact-feature baseline. Ties and unseen feature tuples keep the prior."""
    tally = Counter()
    for x, y in zip(train_x, train_y, strict=True):
        tally[x.tobytes()] += 2*int(y)-1
    matched = [x.tobytes() in tally for x in dev_x]
    pred = [tally[x.tobytes()] > 0 for x in dev_x]
    return np.asarray(pred, dtype=np.int64), dict(keys=len(tally), matched=sum(matched))


def tensor(x):
    # A common monotone transform compresses the range of integer counts.
    return torch.log1p(torch.from_numpy(x).float())


@torch.inference_mode()
def loss(model, x, y):
    return float(F.cross_entropy(model(x).double(), y))


def fit(path, audit, kind, init, x, y):
    torch.manual_seed(init)
    model = net.Model(kind)
    params = net.stats(model)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.004, weight_decay=0.)
    stream = torch.Generator().manual_seed(init+9000)
    batches = torch.randint(len(x), (STEPS, BATCH), generator=stream)
    before = loss(model, x, y)
    for ids in batches:
        optimizer.zero_grad(set_to_none=True)
        ce = F.cross_entropy(model(x[ids]), y[ids])
        if not torch.isfinite(ce):
            raise ValueError("non-finite objective")
        ce.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        optimizer.step()
    model.eval()
    saved = checkpoint(path/f"{kind}-{init}.pt", model, audit)
    return model, dict(kind=kind, init=init, before=before, after=loss(model, x, y),
                       draws=binding(batches.numpy()), **params, **saved)


def measure(samples, predictions):
    for i, (item, kind, model, facts, coords, blocks, truth) in enumerate(samples):
        masks = regions(blocks, facts)
        candidates, _ = model.propose(facts)
        common, _ = rules.propose(model, facts)
        answers = dict(fixed=candidates["fixed"], adaptive=candidates["adaptive"],
                       linked=common["linked"], guarded=common["guarded"])
        for name, vector in predictions.items():
            bits = model.encode(facts)
            if not np.array_equal(coords, model.coords[bits < 0]):
                raise ValueError("mismatched feature order")
            bits[bits < 0] = vector[44*i:44*(i+1)]
            answers[name] = model.decode(facts, bits)
        case = item["cases"][kind]
        case["predictions"] = binding(*answers.values())
        if kind == "twin" and item["cases"]["symbol"]["predictions"] != case["predictions"]:
            raise ValueError("model differentiated identical evidence")
        case["scores"] = {name: {k: score(truth, model.prior, answer, facts, m)
                                 for k, m in masks.items() if k != "touched"}
                          for name, answer in answers.items()}


def execute(folder, audit):
    train, tx, ty, _ = dataset(TRAIN, True)
    tx_t, ty_t = tensor(tx), torch.from_numpy(ty)
    trained, models = [], {}
    for init in INITS:
        for kind in net.CORES:
            model, record = fit(folder, audit, kind, init, tx_t, ty_t)
            models[f"{kind}-{init}"] = model
            trained.append(record)
        print("trained", init, flush=True)
    dev, dx, dy, samples = dataset(DEV, False)
    if {r["visible"] for r in train} & {r["visible"] for r in dev}:
        raise ValueError("repeated visible table across splits")
    empirical, tally = majority(tx, ty, dx)
    predictions = dict(empirical=empirical)
    with torch.inference_mode():
        x = tensor(dx)
        for name, model in models.items():
            predictions[name] = model(x).argmax(-1).numpy()
    measure(samples, predictions)
    return dict(trained=trained, train=train, dev=dev, train_digest=binding(tx, ty),
                dev_digest=binding(dx, dy), train_count=len(tx), dev_count=len(dx), empirical=tally,
                sources=sources(__file__, "unseen-learning-protocol.md"))


def run(folder=None):
    audit = folder is not None
    start, head = perf_counter(), head_sha()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    if not audit:
        folder = ROOT/"runs"/(DOMAIN+"-"+uuid.uuid4().hex)
        folder.mkdir(parents=True, exist_ok=False)
        print(folder, flush=True)
    result = execute(folder, audit)
    payload = dict(**result, experiment_id=DOMAIN, stage="V5-B development", native_test=False,
                   train_seeds=list(TRAIN), dev_seeds=list(DEV), initializations=list(INITS),
                   active_modules=list(net.CORES), training_steps=STEPS, batch_size=BATCH, internal_steps=2,
                   simulated_observations=BUDGET, retrieval=0, external_acquisition=0,
                   coverage="all proposed tables, never-observed pairs", known_deviations=[
                       "handmade features and initial proposal", "two possible labels", "shared CPU",
                       "same pattern generator", "twin is stress only"])
    if audit:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if any(saved[k] != value for k, value in payload.items()):
            raise ValueError("training, source or evaluation mismatch")
        print("verified", sha256(raw).hexdigest(), len(result["trained"]), len(result["dev"]))
        return
    peak, method = _peak_rss()
    manifest = dict(**payload, commit_sha=head, seconds=perf_counter()-start, peak_ram_bytes=peak,
                    peak_method=method, precision="CPU float32, float64 loss reporting", gpu_used=False,
                    peak_vram_bytes=0, python=platform.python_version(), torch=str(torch.__version__),
                    numpy=np.__version__, host=platform.system(),
                    serialized_bytes=sum(r["bytes"] for r in result["trained"]))
    print(_store(folder/"manifest.json", manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
