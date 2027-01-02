"""Learn a common state from individual corrections. V5-B CPU development only."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from time import perf_counter_ns as clock
import uuid

import numpy as np
import torch
from torch.nn import functional as F

from fold_lm.v05_benchmarks import formation_inputs as raw, unseen_core as net
from fold_lm.v05_benchmarks.formation_bank import Bank
from fold_lm.v05_benchmarks.c371_route_experiment import _peak_rss
from tools import formation_bank_data as data, unseen_learning as prior
from tools.replay_value_development import ROOT, _store
from tools.revision_development import binding, head_sha, sources
from tools.selective_development import checkpoint

DOMAIN = "formation-bank-v1"
DEV = tuple(range(936101, 936113))
STEPS = 320
BATCH = 8
ARMS = ("fold", "dense", "shared", "local", "hand")


def build(arm):
    if arm == "hand":
        model = net.Model("fold")
        stats = net.stats(model)
        return model, dict(params=stats["params"], mac_form=0, mac_answer=44*stats["active_macs"],
                           state_bytes=0, adds=0)
    model = Bank("fold", False) if arm == "local" else Bank(arm)
    return model, model.costs()


def call(model, split, ix):
    if isinstance(model, net.Model):
        return model(split.hand[ix].reshape(-1, 2, 8)).reshape(-1, 44, 2)
    return model(split.events[ix], split.queries[ix])


def blocks(split, step=32):
    return (slice(i, i+step) for i in range(0, len(split.rows), step))


@torch.inference_mode()
def loss(model, split):
    z = torch.cat([call(model, split, ix) for ix in blocks(split)])
    return float(F.cross_entropy(z.double().reshape(-1, 2), split.y.flatten()))


def draws(init, count):
    rng = torch.Generator().manual_seed(init+8000)
    return torch.randint(count, (STEPS, BATCH), generator=rng)


def fit(folder, audit, split, arm, init, builder=build):
    torch.manual_seed(init)
    model, costs = builder(arm)
    batches = draws(init, len(split.rows))
    optimizer = torch.optim.AdamW(model.parameters(), lr=.004, weight_decay=0.)
    before = loss(model, split)
    for ix in batches:
        optimizer.zero_grad(set_to_none=True)
        ce = F.cross_entropy(call(model, split, ix).reshape(-1, 2), split.y[ix].flatten())
        if not torch.isfinite(ce):
            raise ValueError("nonfinite objective")
        ce.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        optimizer.step()
    model.eval()
    stored = checkpoint(folder/f"{arm}-{init}.pt", model, audit)
    return model, dict(arm=arm, init=init, before=before, after=loss(model, split),
                       draws=binding(batches.numpy()), **costs, **stored)


def validate(z):
    if not torch.isfinite(z).all():
        raise ValueError("nonfinite classifier output")
    return z.argmax(-1).numpy()


def rename(split):
    pairs = [raw.relabel(a.numpy(), b.numpy(), 9360000+i//len(data.KINDS))
             for i, (a, b) in enumerate(zip(split.events, split.queries, strict=True))]
    return tuple(torch.from_numpy(np.stack(xs)) for xs in zip(*pairs, strict=True))


@torch.inference_mode()
def evaluate_model(model, split, renamed):
    if isinstance(model, net.Model):
        z = torch.cat([call(model, split, ix) for ix in blocks(split)])
        return validate(z), {}
    results = []
    errors = dict(rename=0, reverse=0, rename_max=0., reverse_max=0.)
    for ix in blocks(split):
        e, q = split.events[ix], split.queries[ix]
        z = model(e, q)
        baseline = validate(z)
        for label, trial in (("rename", model(renamed[0][ix], renamed[1][ix])),
                             ("reverse", model(e.flip(1), q))):
            errors[label] += int((baseline != validate(trial)).sum())
            errors[label+"_max"] = max(errors[label+"_max"], float((z-trial).abs().max()))
        results.append(baseline)
    return np.concatenate(results), errors


def evaluate(models, split, evaluator=evaluate_model):
    renamed = rename(split)
    controls = {}
    outputs = {"fixed": np.zeros_like(split.y.numpy())}
    for name, model in models.items():
        outputs[name], controls[name] = evaluator(model, split, renamed)
    symbols = {}
    for i, row in enumerate(split.rows):
        answers = {key: a[i] for key, a in outputs.items()}
        row["prediction"] = binding(*answers.values())
        row["scores"] = {key: data.score(split.y[i].numpy(), p, split.count[i])
                         for key, p in answers.items()}
        if row["kind"] == "symbol":
            symbols[row["table"]] = row["prediction"]
        if row["kind"] == "twin" and row["prediction"] != symbols[row["table"]]:
            raise ValueError("hidden answers influenced model")
    return controls


def execute(folder, audit, module, protocol, arms=ARMS, builder=build, seeds=DEV,
            evaluator=evaluate_model):
    train = data.dataset(prior.TRAIN, True)
    models, records = {}, []
    for init in prior.INITS:
        for arm in arms:
            model, info = fit(folder, audit, train, arm, init, builder)
            models[f"{arm}-{init}"] = model
            records.append(info)
        print("trained", init, flush=True)
    dev = data.dataset(seeds, False, [t["visible"] for t in train.tables])
    controls = evaluate(models, dev, evaluator)
    return dict(trained=records, train=train.tables, train_digest=train.digest, train_cases=train.rows,
                dev=dev.tables, dev_digest=dev.digest, rows=dev.rows, controls=controls,
                sources=sources(module, protocol))


def save(folder, audit, domain, result, head, start, seeds=DEV, steps=2, extra=()):
    payload = dict(**result, experiment_id=domain, stage="V5-B development", native_test=False,
                   train_seeds=list(prior.TRAIN), dev_seeds=list(seeds), inits=list(prior.INITS),
                   active_modules=sorted({r["arm"] for r in result["trained"]}),
                   training_steps=STEPS, batch_tables=BATCH, internal_steps=steps, simulated_observations=20,
                   retrieval=0, external_acquisition=0, coverage="all 44 unseen cells on every initial proposal",
                   known_deviations=["binary alternatives", "explicit field types and symbol addresses",
                                     "oracle-correct observations", "synthetic tasks", *extra])
    payload = json.loads(json.dumps(payload, allow_nan=False))
    if audit:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if any(saved[k] != v for k, v in payload.items()):
            raise ValueError("source, training or evaluation mismatch")
        print("verified", sha256(raw).hexdigest(), len(result["trained"]), len(result["rows"]))
        return
    peak, method = _peak_rss()
    manifest = dict(**payload, commit_sha=head, seconds=(clock()-start)/1.e9, peak_ram_bytes=peak,
                    peak_method=method, precision="CPU float32, float64 reporting loss", gpu_used=False,
                    peak_vram_bytes=0, python=platform.python_version(), numpy=np.__version__,
                    torch=str(torch.__version__), host=platform.system(),
                    serialized_bytes=sum(r["bytes"] for r in result["trained"]))
    print(_store(folder/"manifest.json", manifest))


def setup(folder, domain):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    if folder is None:
        folder = ROOT/"runs"/(domain+"-"+uuid.uuid4().hex)
        folder.mkdir(parents=True, exist_ok=False)
        print(folder, flush=True)
    return folder


def run(folder=None):
    audit = folder is not None
    start, head = clock(), head_sha()
    folder = setup(folder, DOMAIN)
    result = execute(folder, audit, __file__, "formation-bank-protocol.md")
    save(folder, audit, DOMAIN, result, head, start)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
