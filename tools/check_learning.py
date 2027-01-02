"""Fit matched regressors for the value of checking and of passive rollback."""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
import json
import platform
from time import perf_counter_ns as clock

import numpy as np
import torch

from fold_lm.v05_benchmarks import unseen_core as net
from tools import check_examples as data, formation_bank_development as bank
from tools.replay_value_development import _store
from tools.revision_development import binding
from tools.selective_development import checkpoint

STEPS, BATCH = 320, 64
CORES = ("fold", "dense", "linear")


def key(row):
    # Number of current flips, count for that symbol, conservative gate,
    # one supporting block versus repeated support.
    x = row[1]
    return int(x[2]), int(x[1]), int(x[4]), int(min(2, x[0]))


def empirical(x, y, query):
    groups = defaultdict(list)
    for j, f in enumerate(x):
        groups[key(f)].append(j)
    means = {k: y[:, idx].mean(axis=1) for k, idx in groups.items()}
    estimates = np.zeros((len(query), 2, 16, 2), dtype=np.float32)
    for i, rows in enumerate(query):
        for j, f in enumerate(rows):
            estimates[i, :, j] = means.get(key(f), 0.)
    return estimates, len(means)


def fit_one(folder, audit, name, core, init, x, y, draws):
    torch.manual_seed(init)
    model = net.Model(core)
    opt = torch.optim.AdamW(model.parameters(), lr=.003, weight_decay=0.)
    loss = torch.nn.functional.mse_loss
    with torch.no_grad():
        before = float(loss(model(x), y))
    for ix in draws:
        opt.zero_grad(set_to_none=True)
        objective = loss(model(x[ix]), y[ix])
        if not torch.isfinite(objective):
            raise ValueError("nonfinite objective")
        objective.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        opt.step()
    model.eval()
    record = checkpoint(folder/(name+".pt"), model, audit)
    with torch.no_grad():
        after = float(loss(model(x), y))
    return model, dict(name=name, core=core, init=init, draws=binding(draws.numpy()),
                       before=before, after=after, **net.stats(model), **record)


def fit(folder, audit, seeds, inits, cores=CORES):
    tables, train = data.dataset(seeds, True)
    raw, target = data.training_arrays(train)
    x, y = bank.prior.tensor(raw), torch.from_numpy(target)
    models, trained = {}, []
    for init in inits:
        gen = torch.Generator().manual_seed(init+8000)
        draws = torch.randint(len(x), (STEPS, BATCH), generator=gen)
        for core in cores:
            keyname = f"{core}-{init}"
            models[keyname] = []
            for i, objective in enumerate(("check", "passive")):
                name = keyname+"-"+objective
                model, rec = fit_one(folder, audit, name, core, init, x, y[i], draws)
                trained.append(rec)
                models[keyname].append(model)
        print("trained", init, flush=True)
    summary = dict(train=tables, train_examples=len(train), train_eligible=sum(int(s.v.bits.any()) for s in train),
                   train_rows=len(raw), train_digest=binding(raw, target), trained=trained,
                   train_seeds=list(seeds), inits=list(inits), training_steps=STEPS, batch_rows=BATCH)
    return models, raw, target, summary


@torch.inference_mode()
def predict(models, raw, target, samples):
    inputs = np.stack([s.v.x for s in samples])
    dev = bank.prior.tensor(inputs.reshape(-1, 2, 8))
    table, groups = empirical(raw, target, inputs)
    result = dict(table=table)
    for name, pair in models.items():
        predictions = [torch.cat([model(t) for t in dev.split(2048)]).reshape(-1, 16, 2) for model in pair]
        result[name] = torch.stack(predictions, dim=1).numpy()
    return result, groups


def save(folder, audit, start, head, payload):
    payload = json.loads(json.dumps(dict(stage="V5-B development", native_test=False, retrieval=0,
                                        external_acquisition=0, **payload), allow_nan=False))
    if audit:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if any(saved[k] != v for k, v in payload.items()):
            raise ValueError("run does not reproduce")
        print("verified", sha256(raw).hexdigest(), len(payload["rows"]))
        return
    peak, method = bank._peak_rss()
    manifest = dict(**payload, commit_sha=head, seconds=(clock()-start)/1.e9, peak_ram_bytes=peak,
                    peak_method=method, precision="CPU float32", gpu_used=False, peak_vram_bytes=0,
                    python=platform.python_version(), torch=str(torch.__version__), numpy=np.__version__,
                    host=platform.system(), serialized_bytes=sum(r["bytes"] for r in payload.get("trained", [])))
    print(_store(folder/"manifest.json", manifest))
