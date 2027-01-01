"""V5-B teacher-routed condition retention across lengths. Development only."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter
import uuid

import numpy as np
import torch
from torch.nn import functional as F

from fold_lm.v05 import condition_task as old
from fold_lm.v05_benchmarks import condition_intervention as net, condition_length_inputs as inputs
from fold_lm.v05_benchmarks.c371_route_experiment import _peak_rss
from tools.replay_value_development import ROOT, _store


DOMAIN = "condition-length-v1"
CORES = ("fold", "dense", "shared")
TRAIN = ("original", "both")
VARIANTS = ("original", "keep", "clear", "both", "trained")
STEPS = 240


def _source():
    files = {Path(mod.__file__).resolve() for name, mod in tuple(sys.modules.items())
             if name.startswith(("fold_lm.", "tools.")) and getattr(mod, "__file__", None)
             and Path(mod.__file__).resolve().is_relative_to(ROOT)}
    files.update((Path(__file__).resolve(), ROOT/"docs/condition-length-protocol.md"))
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in files}


def _verify(data):
    # Independent integer reference. Locate the last write or use the initializer.
    b, length = data.operations.shape
    x = torch.cat((data.initial_values[:, None], data.candidates), dim=1)
    if torch.any((data.operations < 0) | (data.operations > 1)) or torch.any((x < 0) | (x >= 8)):
        raise ValueError("condition symbols outside task")
    k = torch.arange(1, length+1)*data.operations
    k = torch.cat((torch.zeros((b, 1), dtype=torch.int64), k), dim=1).cummax(dim=1).values
    if not torch.equal(x.gather(1, k), data.targets):
        raise ValueError("incorrect target history")


@torch.inference_mode()
def score(model, data, variant):
    model.eval()
    logits = model(data.initial_values, data.operations, data.candidates, variant=variant)
    if not torch.isfinite(logits).all() or logits.shape != (*data.targets.shape, 8):
        raise ValueError("invalid trajectory")
    nll = F.cross_entropy(logits.double().flatten(0, 1), data.targets.flatten())
    hits = logits.argmax(dim=2) == data.targets
    return dict(count=data.size, nll=float(nll), correct=int(hits.sum()), total=hits.numel(),
                final=int(hits[:, -1].sum()), exact=int(hits.all(dim=1).sum()))


def _binding(state):
    return sha256(b"".join(name.encode()+v.detach().contiguous().numpy().tobytes()
                           for name, v in state.items())).hexdigest()


def fit(core, seed, variant, train, short):
    torch.manual_seed(seed)
    model = net.Model(core, 3)
    initial = _binding(model.state_dict())
    before = score(model, short, variant)
    model.train()
    opt = torch.optim.AdamW(model.parameters(), lr=.01, weight_decay=0.)
    sampler = torch.Generator().manual_seed(seed+200)
    for _ in range(STEPS):
        idx = torch.randint(train.size, (64,), generator=sampler)
        opt.zero_grad(set_to_none=True)
        logits = model(train.initial_values[idx], train.operations[idx], train.candidates[idx],
                       variant=variant)
        loss = F.cross_entropy(logits.flatten(0, 1), train.targets[idx].flatten())
        if not torch.isfinite(loss):
            raise ValueError("nonfinite training loss")
        loss.backward()
        opt.step()
    state = model.state_dict()
    if not all(torch.isfinite(t).all() for t in state.values()):
        raise ValueError("nonfinite model")
    macs = 2048 if core == "fold" else model.core.stats().active_linear_macs_per_slot_step
    return state, dict(initial=initial, frozen=_binding(state), before=before, after=score(model, short, variant),
                       parameters=sum(p.numel() for p in model.parameters()), active_macs=macs,
                       trainable_used=sum(p.numel() for p in model.parameters() if p.grad is not None))


def _models(folder, audit):
    trained, states = [], {}
    for seed in inputs.SEEDS:
        train, short = old.make_condition_splits(old.ConditionTaskConfig(), train_examples=1024,
                                                validation_examples=512, seed=seed+100)
        _verify(train)
        _verify(short)
        for core in CORES:
            keys = []
            for variant in TRAIN:
                path = folder/f"{seed}-{core}-{variant}.pt"
                state, stats = fit(core, seed, variant, train, short)
                keys.append(stats["initial"])
                if not audit:
                    with path.open("xb") as f:
                        torch.save(state, f)
                restored = torch.load(path, map_location="cpu", weights_only=True)
                if _binding(restored) != stats["frozen"]:
                    raise ValueError("checkpoint mismatch")
                states[seed, core, variant] = restored
                trained.append(dict(seed=seed, core=core, variant=variant, stats=stats,
                                    train=inputs.binding(train), short=inputs.binding(short),
                                    checkpoint=sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size))
            if keys[0] != keys[1]:
                raise ValueError("unmatched initial weights")
        print("trained", seed, flush=True)
    return trained, states


def _evaluate(states):
    rows = []
    for seed in inputs.SEEDS:
        seen = set()
        for pattern, data in inputs.generate(seed):
            _verify(data)
            depth = data.operations.shape[1]
            if (data.size != inputs.COUNT or (pattern, depth) in seen
                    or (data.candidates == data.targets[:, :-1]).any()):
                raise ValueError("incorrect length probe")
            seen.add((pattern, depth))
            scores = {}
            for core in CORES:
                model = net.Model(core, depth)
                model.load_state_dict(states[seed, core, "original"], strict=True)
                scores[core] = {v: score(model, data, v) for v in VARIANTS[:-1]}
                model.load_state_dict(states[seed, core, "both"], strict=True)
                scores[core]["trained"] = score(model, data, "both")
            rows.append(dict(seed=seed, depth=depth, pattern=pattern, digest=inputs.binding(data),
                             duplicate=inputs.duplicate_count(data), scores=scores))
        if seen != {(p, d) for p in inputs.PATTERNS for d in inputs.DEPTHS}:
            raise ValueError("incomplete length comparison")
    return rows


def aggregate(rows):
    totals = {}
    for depth in inputs.DEPTHS:
        totals[str(depth)] = {}
        for core in CORES:
            group = {}
            for variant in VARIANTS:
                entries = [row["scores"][core][variant] for row in rows if row["depth"] == depth]
                merged = {k: sum(r[k] for r in entries) for k in ("count", "correct", "total", "final", "exact")}
                merged["nll"] = sum(r["nll"]*r["total"] for r in entries)/merged["total"]
                group[variant] = merged
            totals[str(depth)][core] = group
    return totals


def run(folder=None):
    audit = folder is not None
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    start = perf_counter()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if audit:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if saved["experiment_id"] != DOMAIN or saved["native_test"] is not False:
            raise ValueError("unexpected experiment")
    else:
        folder = ROOT/"runs"/("condition-length-"+uuid.uuid4().hex)
        folder.mkdir(parents=True, exist_ok=False)
        print(folder, flush=True)
    trained, states = _models(folder, audit)
    rows = _evaluate(states)
    result = aggregate(rows)
    payload = dict(trained=trained, rows=rows, result=result, sources=_source())
    if audit:
        if not all(v == saved[k] for k, v in payload.items()):
            raise ValueError("training, evaluation or source mismatch")
        print("verified", sha256(raw).hexdigest(), len(trained), len(rows))
        return
    peak, method = _peak_rss()
    manifest = dict(**payload, experiment_id=DOMAIN, stage="V5-B development", commit_sha=head,
                    host=platform.system(), python=platform.python_version(), torch=str(torch.__version__),
                    numpy=np.__version__, precision="CPU float32, float64 evaluation NLL", gpu_used=False,
                    peak_ram_bytes=peak, peak_method=method, seconds=perf_counter()-start,
                    internal_steps=inputs.DEPTHS, active_modules=CORES, variants=VARIANTS,
                    coverage="all positions including initial value", training_steps=STEPS, native_test=False,
                    retrieval=0, external_acquisition=0, known_deviations=[
                        "teacher routing", "small categorical task", "long inputs use different distractors",
                        "all-row branch evaluation", "shared CPU"])
    _store(folder/"manifest.json", manifest)
    print("64", {a: {v: n["exact"] for v, n in s.items()} for a, s in result["64"].items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
