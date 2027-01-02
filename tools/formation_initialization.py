"""Isolate initial relation weights, keeping the core, links and training order fixed."""
from __future__ import annotations

import argparse
from pathlib import Path

import torch

from tools import formation_bank_development as bank, formation_bank_data as data
from tools import formation_relation_development as rel
from tools.revision_development import binding, clock, head_sha, sources


DOMAIN = "formation-initialization-v1"
DEV = tuple(range(940101, 940125))
SCALE = {"original": (1., 1.), "pool": (0., 1.), "read": (1., 0.),
         "small": (.05, .05), "zero": (0., 0.)}
ARMS = ("grid-fold", "grid-fold-pool", "grid-fold-read", "grid-fold-small", "grid-fold-zero",
        "grid-dense", "grid-dense-zero", "grid-shared-zero", "grid-local-zero", "fold", "fold-zero", "hand")


def build(arm):
    if arm not in ARMS:
        raise ValueError("unknown comparator")
    suffix = arm.rsplit("-", 1)[-1]
    if suffix not in SCALE:
        return rel.build(arm)
    model, costs = rel.build(arm.rsplit("-", 1)[0])
    # Construct everything before scaling, preserving every other random draw.
    p, r = SCALE[suffix]
    with torch.no_grad():
        model.pairs.weight.mul_(p)
        model.reads.weight.mul_(r)
    return model, costs


def run(folder=None):
    audit = folder is not None
    start, head = clock(), head_sha()
    folder = bank.setup(folder, DOMAIN)
    train = data.dataset(bank.prior.TRAIN, True)
    variants = [rel.recode(train, None), rel.recode(train, rel.geometry(train))]
    models, records = {}, []
    for init in bank.prior.INITS:
        for arm in ARMS:
            batch = variants[int(arm.startswith("grid-"))]
            model, info = bank.fit(folder, audit, batch, arm, init, build)
            if arm != "hand":
                for field in ("pairs", "reads"):
                    weight = getattr(model, field).weight.detach()
                    if torch.count_nonzero(weight[0]) or not torch.isfinite(weight).all():
                        raise ValueError("corrupt relation embedding")
                    info[field+"_norm"] = float(weight.norm())
            models[f"{arm}-{init}"] = model
            records.append(info)
        print("trained", init, flush=True)
    dev = data.dataset(DEV, False, [t["visible"] for t in train.tables])
    controls = rel.evaluate(models, dev, rel.geometry(dev))
    payload = dict(trained=records, train=train.tables, train_digest=train.digest, train_cases=train.rows,
                   link_digest=[binding(v.events.numpy(), v.queries.numpy()) for v in variants],
                   dev=dev.tables, dev_digest=dev.digest, rows=dev.rows, controls=controls,
                   scales=SCALE, sources=sources(__file__, "formation-initialization-protocol.md"))
    bank.save(folder, audit, DOMAIN, payload, head, start, seeds=DEV,
              extra=("explicit equality codes", "grid adds original missing-address mask",
                     "scaling occurs once before training"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
