"""Fresh layouts, frozen state swaps and timing from disclosed facts to answers."""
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

from fold_lm.v05_benchmarks import unseen_inputs as inputs, selective_identity as logic
from fold_lm.v05_benchmarks.unseen_scope import Layout
from tools import formation_bank_data as data, formation_bank_development as bank
from tools import formation_relation_development as rel, formation_timing, unseen_rollout
from tools.replay_value_development import ROOT, _store
from tools.revision_development import binding, head_sha, sources
from tools.selective_development import binding as fingerprint

DOMAIN = "formation-swap-v1"
PARENTS = {bank.DOMAIN: "0006e58635af7ca122c562befcdf67eb3a580709bb99c5ae0becb3a6e83960c3",
           rel.DOMAIN: "d8a9e32dea56b97be3c50b8b5bf0a7d3c04f994c8de1d743adfaeade25eab833"}
DEV = tuple(range(938101, 938125))
NORMAL = data.prior.KINDS


def restore(folder, parent):
    saved = json.loads((folder/"manifest.json").read_bytes())
    ordered = [x["frozen"] for x in saved["trained"]]
    if (saved["experiment_id"] != parent.DOMAIN or saved["native_test"] is not False
            or sha256(json.dumps(ordered).encode()).hexdigest() != PARENTS[parent.DOMAIN]):
        raise ValueError("unexpected source run")
    for name, expected in saved["sources"].items():
        path = (ROOT/name).resolve()
        if not path.is_relative_to(ROOT) or sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("wrong source fingerprint")
    arms = {}
    for r in saved["trained"]:
        name = f"{r['arm']}-{r['init']}"
        file = folder/(name+".pt")
        if sha256(file.read_bytes()).hexdigest() != r["sha256"]:
            raise ValueError("checkpoint file mismatch")
        model, _ = parent.build(r["arm"])
        model.load_state_dict(torch.load(file, map_location="cpu", weights_only=True))
        if fingerprint(model.state_dict()) != r["frozen"]:
            raise ValueError("unexpected state")
        mode = ("hand" if r["arm"] == "hand" else "bank" if parent is bank
                else "grid" if name.startswith("grid-") else "pair")
        arms[name] = model.eval(), mode
    return arms, saved


def frozen(first, second):
    left, a = restore(first, bank)
    right, b = restore(second, rel)
    if a["train_digest"] != b["train_digest"]:
        raise ValueError("incomparable training sets")
    arms = {}
    for init in bank.prior.INITS:
        if fingerprint(left[f"hand-{init}"][0].state_dict()) != fingerprint(right[f"hand-{init}"][0].state_dict()):
            raise ValueError("hand baseline drift")
        for group, models, arm in (("bank", left, "fold"), ("pair", right, "fold"),
                                   ("grid", right, "grid-fold"), ("hand", right, "hand"),
                                   ("dense", right, "dense"), ("grid-dense", right, "grid-dense"),
                                   ("local", right, "local"), ("grid-local", right, "grid-local")):
            arms[f"{group}-{init}"] = models[f"{arm}-{init}"]
    seen = {t["visible"] for run in (a, b) for t in run["train"]+run["dev"]}
    return arms, seen, a["serialized_bytes"]+b["serialized_bytes"]


def donors(split):
    """A different base and either same condition or balanced nonzero rotation."""
    positions = [i for i, r in enumerate(split.rows) if r["kind"] in NORMAL]
    count = len(positions)//len(NORMAL)
    if count < 2:
        raise ValueError("need multiple tables")
    index = np.array(positions).reshape(count, len(NORMAL))
    same, other = [torch.arange(len(split.rows)) for _ in range(2)]
    for j, row in enumerate(index):
        source = index[(j+1) % count]
        same[row] = torch.from_numpy(source)
        other[row] = torch.from_numpy(np.roll(source, 1+j % (len(NORMAL)-1)))
    return same, other


@torch.inference_mode()
def predict(arms, split):
    holes = rel.geometry(split)
    batches = dict(bank=split, hand=split, pair=rel.recode(split, None), grid=rel.recode(split, holes))
    same, other = donors(split)
    predictions = dict(fixed=np.zeros_like(split.y.numpy()))
    for name, (model, mode) in arms.items():
        batch = batches[mode]
        if name.rsplit("-", 1)[0] not in ("bank", "pair", "grid"):
            z = torch.cat([bank.call(model, batch, ix) for ix in bank.blocks(batch)])
            predictions[name] = bank.validate(z)
            continue
        groups = [model.form(batch.events[ix]) for ix in bank.blocks(batch)]
        if mode == "bank":
            memory = torch.cat([g[0] for g in groups])
            state = torch.cat([g[1] for g in groups])
        else:
            state = torch.cat(groups)
        for prefix, donor in (("", torch.arange(len(split.rows))), ("same-", same), ("other-", other)):
            result = []
            for ix in bank.blocks(batch):
                chosen = state[donor[ix]]
                old = (memory[ix], chosen) if mode == "bank" else chosen
                result.append(model.answer(old, batch.queries[ix]))
            predictions[prefix+name] = bank.validate(torch.cat(result))
    return predictions


def evaluate(arms, split, predictions):
    times = []
    lookup = {(r["seed"], r["repeat"]): i for i, r in enumerate(split.tables)}
    positions = {(r["table"], r["kind"]): i for i, r in enumerate(split.rows)}
    for seed in DEV:
        for repeat, family, observed, base, blocks in inputs.generate(seed):
            if family != data.prior.HOLDOUT:
                continue
            t = lookup[seed, repeat]
            if not split.tables[t]["answered"]:
                continue
            prior, _ = logic.infer(observed)
            layout = Layout(observed, prior)
            for j, (kind, truth) in enumerate(data.conditions(seed, repeat, family, base, blocks, False)):
                i = positions[t, kind]
                facts = data.disclose(observed, truth, inputs.plan(blocks), data.prior.BUDGET)
                coords = split.queries[i, :, :2].numpy()
                if kind not in NORMAL:
                    keys = ["fixed", *arms]
                else:
                    keys = list(predictions)
                outputs = {}
                for name in keys:
                    bits = layout.encode(facts)
                    bits[bits < 0] = predictions[name][i]
                    outputs[name] = layout.decode(facts, bits)
                if repeat == 0 and kind in NORMAL:
                    subset = {k: v for k, v in arms.items() if not k.startswith(("local-", "grid-local-"))}
                    timed = formation_timing.measure(subset, layout, facts, observed < 0, t+j)
                    if any(not np.array_equal(r["bits"], predictions[k][i]) for k, r in timed.items()):
                        raise ValueError("single-table and batch decisions differ")
                    times.append(dict(index=i, arms={k: r["ns"] for k, r in timed.items()}))
                commands = unseen_rollout.commands(seed, repeat, coords)
                results = unseen_rollout.evaluate(truth, outputs, commands)
                for name, record in results.items():
                    scores = data.score(split.y[i].numpy(), predictions[name][i], split.count[i])
                    record.update(scores["all"], untouched=scores["zero"]["right"])
                split.rows[i].update(commands=binding(*commands), scores=results)
                if kind == "twin":
                    ref = split.rows[positions[t, "symbol"]]["scores"]
                    if any(record["digest"] != ref[k]["digest"] for k, record in results.items()):
                        raise ValueError("twin leakage")
    if any("scores" not in x for x in split.rows):
        raise ValueError("missing scores")
    return times


def normalized(payload):
    stripped = copy.deepcopy(payload)
    for row in stripped["timings"]:
        for k, times in row["arms"].items():
            if len(times) != 2 or any(rec["pack"] <= 0 or rec["answer"] <= 0 or
                                      (rec["form"] != 0 if k.startswith("hand-") else rec["form"] <= 0)
                                      for rec in times):
                raise ValueError("invalid measurements")
            row["arms"][k] = True
    return stripped


def run(first, second, folder=None):
    start, head = clock(), head_sha()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    arms, exclude, size = frozen(first, second)
    split = data.dataset(DEV, False, exclude)
    predictions = predict(arms, split)
    times = evaluate(arms, split, predictions)
    payload = dict(experiment_id=DOMAIN, stage="V5-B development", native_test=False,
                   parents=PARENTS, dev=split.tables, dev_digest=split.digest, rows=split.rows,
                   timings=times, serialized_bytes=size, active_modules=list(arms), seeds=list(DEV),
                   simulated_observations=20, internal_steps=2, depth=32, retrieval=0, external_acquisition=0,
                   coverage="all proposals and all 44 unknowns twice", known_deviations=[
                       "synthetic", "controlled donor interventions", "shared CPU", "excludes initial inference"],
                   sources=sources(__file__, "formation-swap-protocol.md"))
    clean = normalized(payload)
    if folder is not None:
        raw = (folder/"manifest.json").read_bytes()
        saved = normalized(json.loads(raw))
        if any(saved[k] != v for k, v in clean.items()):
            raise ValueError("reproduction mismatch")
        print("verified", sha256(raw).hexdigest(), len(split.rows))
        return
    peak, method = bank._peak_rss()
    folder = ROOT/"runs"/(DOMAIN+"-"+uuid.uuid4().hex)
    folder.mkdir(parents=True, exist_ok=False)
    print(folder, flush=True)
    manifest = dict(**payload, commit_sha=head, seconds=(clock()-start)/1.e9, peak_ram_bytes=peak,
                    peak_method=method, precision="CPU float32", gpu_used=False,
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
