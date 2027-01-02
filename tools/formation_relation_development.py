"""V5-B preserve the joint identity of each event when constructing table state."""
from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

import numpy as np
import torch

from fold_lm.v05_benchmarks.formation_links import links
from fold_lm.v05_benchmarks.formation_relation import Relation
from tools import formation_bank_data as data, formation_bank_development as bank
from tools.revision_development import binding, clock, head_sha, sources

DOMAIN = "formation-relation-v1"
DEV = tuple(range(937101, 937113))
ARMS = ("fold", "dense", "shared", "local", "grid-fold", "grid-dense", "grid-shared", "grid-local", "hand")


def build(arm):
    if arm == "hand":
        return bank.build(arm)
    kind = arm.removeprefix("grid-")
    model = Relation("fold", False) if kind == "local" else Relation(kind)
    return model, model.costs()


def geometry(split):
    """Reconstruct the originally visible mask, without any new answer."""
    by_id = {(t["seed"], t["repeat"], t["family"]): t["visible"] for t in split.tables}
    masks = {}
    for seed in sorted({t["seed"] for t in split.tables}):
        for repeat, family, observed, _, _ in data.data.generate(seed):
            key = seed, repeat, family
            if key in by_id:
                if binding(observed) != by_id[key]:
                    raise ValueError("initial mask mismatch")
                masks[key] = observed < 0
    table_masks = np.stack([masks[t["seed"], t["repeat"], t["family"]] for t in split.tables])
    return torch.from_numpy(table_masks[[r["table"] for r in split.rows]])


def recode(split, holes):
    pairs, reads = links(split.events, split.queries, holes)
    return replace(split, events=pairs, queries=reads)


def layout_from_records(events, queries):
    """For controls only, all 64 addresses reproduce the initial mask."""
    addr = torch.cat((events[:, :, :2], queries[:, :, :2]), dim=1)
    holes = torch.zeros((len(events), 32, 32), dtype=torch.bool)
    holes[torch.arange(len(addr))[:, None], addr[:, :, 0], addr[:, :, 1]] = True
    return holes


@torch.inference_mode()
def evaluate(models, split, holes):
    renamed = bank.rename(split)
    if not torch.equal(layout_from_records(split.events, split.queries), holes):
        raise ValueError("packed records did not cover the original mask")
    controls = {}
    outputs = dict(fixed=np.zeros_like(split.y.numpy()))
    for grid in (False, True):
        current = holes if grid else None
        ordinary = recode(split, current)
        renamed_mask = layout_from_records(*renamed) if grid else None
        permuted = recode(replace(split, events=renamed[0], queries=renamed[1]), renamed_mask)
        reverse = recode(replace(split, events=split.events.flip(1)), current)
        if not torch.equal(ordinary.events, permuted.events) or not torch.equal(ordinary.queries, permuted.queries):
            raise ValueError("symbol identity leaked")
        for name, model in models.items():
            if name.startswith("grid-") != grid:
                continue
            def infer(batch):
                return torch.cat([bank.call(model, batch, ix) for ix in bank.blocks(batch)])
            z = infer(ordinary)
            out = bank.validate(z)
            outputs[name] = out
            if not name.startswith("hand-"):
                flipped = infer(reverse)
                controls[name] = dict(rename=0, reverse=int((out != bank.validate(flipped)).sum()),
                                      rename_max=0., reverse_max=float((z-flipped).abs().max()))
    symbols = {}
    for i, row in enumerate(split.rows):
        answers = {name: pred[i] for name, pred in outputs.items()}
        row["prediction"] = binding(*answers.values())
        row["scores"] = {name: data.score(split.y[i].numpy(), pred, split.count[i])
                         for name, pred in answers.items()}
        if row["kind"] == "symbol":
            symbols[row["table"]] = row["prediction"]
        if row["kind"] == "twin" and row["prediction"] != symbols[row["table"]]:
            raise ValueError("a counterfactual with the same observations changed the decision")
    return controls


def execute(folder, audit):
    train = data.dataset(bank.prior.TRAIN, True)
    variants = [recode(train, None), recode(train, geometry(train))]
    models, trained = {}, []
    for init in bank.prior.INITS:
        for arm in ARMS:
            batch = variants[int(arm.startswith("grid-"))]
            model, info = bank.fit(folder, audit, batch, arm, init, build)
            models[f"{arm}-{init}"] = model
            trained.append(info)
        print("trained", init, flush=True)
    dev = data.dataset(DEV, False, [t["visible"] for t in train.tables])
    controls = evaluate(models, dev, geometry(dev))
    return dict(trained=trained, train=train.tables, train_digest=train.digest, train_cases=train.rows,
                link_digest=[binding(v.events.numpy(), v.queries.numpy()) for v in variants],
                dev=dev.tables, dev_digest=dev.digest, rows=dev.rows, controls=controls,
                sources=sources(__file__, "formation-relation-protocol.md"))


def run(folder=None):
    audit = folder is not None
    start, head = clock(), head_sha()
    folder = bank.setup(folder, DOMAIN)
    result = execute(folder, audit)
    bank.save(folder, audit, DOMAIN, result, head, start, seeds=DEV,
              extra=("explicit equality codes", "grid additionally tests original missing-address mask"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
