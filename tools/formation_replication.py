"""Paired V5-B follow-up with two fresh training sets and six initializations."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from time import perf_counter_ns as clock

import numpy as np
import torch

from fold_lm.v05_benchmarks.formation_guard import protect
from tools import formation_swap as swap, formation_initialization as init_study
from tools import formation_bank_data as data, formation_bank_development as bank
from tools import formation_relation_development as rel
from tools.replay_value_development import _store
from tools.revision_development import binding, head_sha, sources


DOMAIN = "formation-replication-v1"
DEV = tuple(range(941101, 941125))
GROUPS = ((tuple(range(941001, 941007)), (4101, 4102, 4103)),
          (tuple(range(941011, 941017)), (4104, 4105, 4106)))
ARMS = ("fold", "fold-pool", "dense", "dense-pool", "hand")


def build(arm):
    if arm not in ARMS:
        raise ValueError("unknown replication arm")
    if arm == "dense-pool":
        model, stats = rel.build("grid-dense")
        with torch.no_grad():
            model.pairs.weight.zero_()
        return model, stats
    return init_study.build(arm if arm == "hand" else "grid-"+arm)


def fit(folder, audit):
    models, trained, datasets, seen = {}, [], [], set()
    for seeds, inits in GROUPS:
        train = data.dataset(seeds, True, seen)
        seen.update(t["visible"] for t in train.tables)
        batch = rel.recode(train, rel.geometry(train))
        datasets.append(dict(seeds=seeds, inits=inits, train=train.tables, train_digest=train.digest,
                             links=binding(batch.events.numpy(), batch.queries.numpy())))
        for init in inits:
            for arm in ARMS:
                model, record = bank.fit(folder, audit, batch, arm, init, build)
                models[f"{arm}-{init}"] = model
                trained.append(record)
            if len({r["draws"] for r in trained if r["init"] == init}) != 1:
                raise ValueError("unmatched episode order")
            print("trained", init, flush=True)
    return models, trained, datasets, seen


@torch.inference_mode()
def predict(models, split):
    batch = rel.recode(split, rel.geometry(split))
    predictions = dict(fixed=np.zeros_like(split.y.numpy()))
    for name, model in models.items():
        logits = torch.cat([bank.call(model, batch, ix) for ix in bank.blocks(batch)])
        predictions[name] = bank.validate(logits)
    return predictions


def trial(layout, facts, truth, commands, predictions, target, count):
    predicted = dict(predictions)
    chosen = [k for k in predictions if k.startswith(("fold-pool-", "dense-pool-"))]
    guarded = protect(layout, facts, np.stack([predicted[k] for k in chosen]))
    for k, values in zip(chosen, guarded, strict=True):
        if not np.array_equal(values[count > 0], predicted[k][count > 0]):
            raise ValueError("changed covered location")
        predicted["guard-"+k] = values
    outputs = {}
    evidence = layout.encode(facts)
    for name, pred in predicted.items():
        bits = evidence.copy()
        bits[evidence < 0] = pred
        outputs[name] = layout.decode(facts, bits)
    histories = swap.unseen_rollout.evaluate(truth, outputs, commands)
    for k, v in histories.items():
        scores = data.score(target, predicted[k], count)
        v.update(scores["all"], untouched=scores["zero"]["right"],
                 untouched_recovered=scores["zero"]["recovered"], untouched_damaged=scores["zero"]["damaged"])
    return histories


def assess(seeds, split, predictions):
    lookup = {(r["seed"], r["repeat"]): i for i, r in enumerate(split.tables)}
    positions = {(r["table"], r["kind"]): i for i, r in enumerate(split.rows)}
    for seed in seeds:
        for repeat, family, observed, base, blocks in data.data.generate(seed):
            if family != data.prior.HOLDOUT:
                continue
            t = lookup[seed, repeat]
            if not split.tables[t]["answered"]:
                continue
            prior, _ = swap.logic.infer(observed)
            layout = swap.Layout(observed, prior)
            for kind, truth in data.conditions(seed, repeat, family, base, blocks, False):
                i = positions[t, kind]
                facts = data.disclose(observed, truth, data.data.plan(blocks), data.prior.BUDGET)
                coords = split.queries[i, :, :2].numpy()
                if not np.array_equal(coords, layout.coords[layout.encode(facts) < 0]):
                    raise ValueError("read alignment mismatch")
                cmd = swap.unseen_rollout.commands(seed, repeat, coords)
                answers = {k: vals[i] for k, vals in predictions.items()}
                scores = trial(layout, facts, truth, cmd, answers, split.y[i].numpy(), split.count[i])
                split.rows[i].update(commands=binding(*cmd), scores=scores)
                if kind == "twin":
                    ref = split.rows[positions[t, "symbol"]]["scores"]
                    if any(r["digest"] != ref[k]["digest"] for k, r in scores.items()):
                        raise ValueError("twin mismatch")
    if not split.rows or any("scores" not in r for r in split.rows):
        raise ValueError("missing assessment")


def run(folder=None):
    start, head = clock(), head_sha()
    audit = folder is not None
    folder = bank.setup(folder, DOMAIN)
    models, trained, datasets, seen = fit(folder, audit)
    dev = data.dataset(DEV, False, seen)
    assess(DEV, dev, predict(models, dev))
    payload = dict(experiment_id=DOMAIN, stage="V5-B development", native_test=False,
                   active_modules=list(dev.rows[0]["scores"]), trained=trained, datasets=datasets,
                   dev=dev.tables, rows=dev.rows, dev_digest=dev.digest, seeds=DEV,
                   simulated_observations=20, internal_steps=2, depth=32, retrieval=0, external_acquisition=0,
                   coverage="all 44 decisions, two histories per address, 16 in unobserved blocks",
                   training_steps=bank.STEPS, batch_tables=bank.BATCH,
                   known_deviations=["synthetic", "explicit equality and layout", "optional hand-coded guard"],
                   sources=sources(__file__, "formation-replication-protocol.md"))
    payload = json.loads(json.dumps(payload, allow_nan=False))
    if audit:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if any(saved[k] != v for k, v in payload.items()):
            raise ValueError("replication mismatch")
        print("verified", sha256(raw).hexdigest(), len(trained), len(dev.rows))
        return
    peak, method = bank._peak_rss()
    manifest = dict(**payload, commit_sha=head, seconds=(clock()-start)/1.e9, peak_ram_bytes=peak,
                    peak_method=method, precision="CPU float32", gpu_used=False, peak_vram_bytes=0,
                    python=platform.python_version(), torch=str(torch.__version__),
                    numpy=np.__version__, host=platform.system(), serialized_bytes=sum(r["bytes"] for r in trained))
    print(_store(folder/"manifest.json", manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
