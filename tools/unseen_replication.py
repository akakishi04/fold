"""Independent composition layouts and downstream trajectories with frozen models."""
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

from fold_lm.v05_benchmarks import unseen_inputs as data, unseen_core as net, selective_identity as logic
from fold_lm.v05_benchmarks.unseen_scope import Layout
from fold_lm.v05_benchmarks.unseen_features import features
from fold_lm.v05_benchmarks.c371_route_experiment import _peak_rss
from tools import unseen_learning as prior, unseen_rollout as rollout
from tools.replay_value_development import ROOT, _store
from tools.revision_development import binding, head_sha, sources
from tools.selective_development import binding as weights
from tools.unseen_development import disclose
from tools.unseen_scores import score, regions

DOMAIN = "unseen-replication-v1"
FROZEN = "105024dd1031330fb2c255be6de596b552c7aa248de989eeed30a14423e0a0a5"
SEEDS = tuple(range(933101, 933125))
BOOTSTRAP = 10000
THRESHOLD = .90


def load_models(folder):
    saved = json.loads((folder/"manifest.json").read_bytes())
    records = saved["trained"]
    digest = sha256(json.dumps([r["frozen"] for r in records]).encode()).hexdigest()
    expected = [(core, init) for init in prior.INITS for core in net.CORES]
    if (saved["experiment_id"] != prior.DOMAIN or saved["native_test"] is not False
            or digest != FROZEN or [(r["kind"], r["init"]) for r in records] != expected):
        raise ValueError("unexpected parent models")
    for path, fingerprint in saved["sources"].items():
        file = (ROOT/path).resolve()
        if not file.is_relative_to(ROOT) or sha256(file.read_bytes()).hexdigest() != fingerprint:
            raise ValueError("parent source mismatch")
    models = {}
    for r in records:
        name = f"{r['kind']}-{r['init']}"
        path = folder/(name+".pt")
        if sha256(path.read_bytes()).hexdigest() != r["sha256"]:
            raise ValueError("wrong checkpoint bytes")
        model = net.Model(r["kind"])
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True), strict=True)
        if weights(model.state_dict()) != r["frozen"]:
            raise ValueError("different learned weights")
        models[name] = model.eval()
    seen = {r["visible"] for key in ("train", "dev") for r in saved[key]}
    return models, seen, saved["serialized_bytes"]


@torch.inference_mode()
def predict(models, layout, facts):
    addresses, raw = features(layout, facts)
    x = prior.tensor(raw)
    candidates, _ = layout.propose(facts)
    outputs = {k: candidates[k] for k in ("fixed", "adaptive")}
    for name, model in models.items():
        logits = model(x)
        choices = {name: logits.argmax(-1)}
        if name.split("-")[0] in ("fold", "dense"):
            choices["strict-"+name] = logits.double().softmax(-1)[:, 1] >= THRESHOLD
        for key, decisions in choices.items():
            e = layout.encode(facts)
            e[e == -1] = decisions.numpy()
            outputs[key] = layout.decode(facts, e)
    return addresses, outputs


def evaluate(models, seed, repeat, observed, base, blocks):
    proposal, info = logic.infer(observed)
    plan = data.plan(blocks)
    entry = dict(seed=seed, repeat=repeat, input=binding(observed, base, blocks, plan),
                 inference=info, answered=proposal is not None)
    if proposal is None:
        return entry
    layout = Layout(observed, proposal)
    entry.update(cases={}, base_errors=int((proposal != base).sum()), prior=binding(proposal))
    for kind, truth in prior.cases(seed, repeat, prior.HOLDOUT, base, blocks, True):
        facts = disclose(observed, truth, plan, prior.BUDGET)
        coords, outputs = predict(models, layout, facts)
        masks = regions(blocks, facts)
        if (len(coords) != 44 or not np.all(masks["all"][tuple(coords.T)])
                or len(np.unique(coords, axis=0)) != 44):
            raise ValueError("invalid test queries")
        cmd = rollout.commands(seed, repeat, coords)
        results = rollout.evaluate(truth, outputs, cmd)
        for name, answer in outputs.items():
            record = results[name]
            for key in ("all", "untouched"):
                q = score(truth, proposal, answer, facts, masks[key])
                record[key] = {k: q[k] for k in ("right", "recovered", "damaged")}
            if record["exact"] > 2*record["all"]["right"]:
                raise ValueError("prefix exceeds first-step accuracy")
        item = dict(facts=binding(facts), answers=binding(*outputs.values()), target=binding(truth),
                    commands=binding(*cmd), scores=results)
        if kind == "twin":
            control = entry["cases"]["symbol"]
            if (any(item[k] != control[k] for k in ("facts", "commands", "answers"))
                    or any(s["digest"] != control["scores"][n]["digest"] for n, s in results.items())):
                raise ValueError("twin inputs should give identical histories")
        entry["cases"][kind] = item
    if tuple(entry["cases"]) != prior.KINDS+("twin",):
        raise ValueError("condition coverage")
    return entry


def intervals(rows):
    """Average the initialization differences inside each seed before resampling."""
    rng = np.random.default_rng(933000)
    choice = rng.integers(len(SEEDS), size=(BOOTSTRAP, len(SEEDS)))
    result = {}
    for metric in ("right", "exact"):
        def read(item):
            return item["all"]["right"] if metric == "right" else item["exact"]

        per_seed = []
        for seed in SEEDS:
            samples = [r["cases"][k]["scores"] for r in rows if r["answered"] and r["seed"] == seed
                       for k in prior.KINDS]
            if not samples:
                raise ValueError("no valid tables for seed")
            scale = (44 if metric == "right" else 88)*len(samples)
            per_seed.append([sum(read(a[f"fold-{i}"])-read(a[f"dense-{i}"]) for a in samples)/scale
                             for i in prior.INITS])
        values = np.array(per_seed).mean(axis=1)
        means = values[choice].mean(axis=1)
        result[metric] = dict(mean=float(values.mean()), per_init=np.mean(per_seed, axis=0).tolist(),
                              interval=np.quantile(means, [.025, .975]).tolist())
    return result


def run(parent, folder=None):
    start, head = perf_counter(), head_sha()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    models, seen, size = load_models(parent)
    rows = []
    for seed in SEEDS:
        for repeat, family, observed, base, blocks in data.generate(seed):
            if family != prior.HOLDOUT:
                continue
            key = binding(observed)
            if key in seen:
                raise ValueError("duplicate layout")
            seen.add(key)
            rows.append(evaluate(models, seed, repeat, observed, base, blocks))
        if (seed-SEEDS[0]+1) % 8 == 0:
            print("measured through", seed, flush=True)
    cells = {(s, r) for s in SEEDS for r in range(data.REPEATS)}
    if len(rows) != len(cells) or {(r["seed"], r["repeat"]) for r in rows} != cells:
        raise ValueError("incomplete replication")
    payload = dict(rows=rows, comparison=intervals(rows), sources=sources(__file__, "unseen-replication.md"),
                   experiment_id=DOMAIN, stage="V5-B development", native_test=False, frozen=FROZEN,
                   seeds=list(SEEDS), active_modules=list(models), serialized_bytes=size,
                   simulated_observations=prior.BUDGET, internal_steps=2, depth=32, retrieval=0,
                   external_acquisition=0, coverage="all accepted proposals, 44 unseen pairs twice",
                   known_deviations=["synthetic composition", "same patterns", "shared CPU",
                                     "twin excluded from primary", "handmade features"])
    if folder is not None:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if any(saved[key] != value for key, value in payload.items()):
            raise ValueError("replication mismatch")
        print("verified", sha256(raw).hexdigest(), len(rows))
        return
    peak, method = _peak_rss()
    folder = ROOT/"runs"/(DOMAIN+"-"+uuid.uuid4().hex)
    folder.mkdir(parents=True, exist_ok=False)
    print(folder, flush=True)
    manifest = dict(**payload, commit_sha=head, seconds=perf_counter()-start, peak_ram_bytes=peak,
                    peak_method=method, precision="CPU float32 with float64 scoring", gpu_used=False,
                    peak_vram_bytes=0, python=platform.python_version(), torch=str(torch.__version__),
                    numpy=np.__version__, host=platform.system())
    print(_store(folder/"manifest.json", manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    run(args.parent, args.audit)
