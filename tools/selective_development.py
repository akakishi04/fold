"""V5-B development. Short training and frozen two-slot interventions."""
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

from fold_lm.v05_benchmarks import selective_inputs as inputs, selective_model as net
from fold_lm.v05_benchmarks.c371_route_experiment import _peak_rss
from tools import selective_scores as metrics
from tools.replay_value_development import ROOT, _store


DOMAIN = "selective-update-v1"
STEPS = 480
BATCH = 96


def sources(protocol, module):
    files = {Path(mod.__file__).resolve() for name, mod in tuple(sys.modules.items())
             if name.startswith(("fold_lm.", "tools.")) and getattr(mod, "__file__", None)
             and Path(mod.__file__).resolve().is_relative_to(ROOT)}
    files.update((Path(module).resolve(), ROOT/"docs"/protocol))
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in files}


def binding(state):
    digest = sha256()
    for name, tensor in sorted(state.items()):
        array = tensor.detach().contiguous().numpy()
        digest.update(str((name, array.dtype.str, array.shape)).encode("ascii"))
        digest.update(array.tobytes())
    return digest.hexdigest()


def checkpoint(path, model, audit):
    expected = binding(model.state_dict())
    if not audit:
        with path.open("xb") as f:
            torch.save(model.state_dict(), f)
    restored = torch.load(path, weights_only=True, map_location="cpu")
    if binding(restored) != expected or any(not t.isfinite().all() for t in restored.values()):
        raise ValueError("checkpoint mismatch")
    model.load_state_dict(restored, strict=True)
    return dict(frozen=expected, sha256=sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size)


def direct(x):
    """Separate integer rule with no learned parameters and no access to labels."""
    a, b = x.initial.numpy().T
    out = [np.stack((a, b), axis=1)]
    for op, dst, v in zip(x.ops.numpy().T, x.dest.numpy().T, x.values.numpy().T, strict=True):
        a, b = (np.where((op == 0) | (dst == 1), a, np.where(op == 1, v, (a-b) & 7)),
                np.where((op == 0) | (dst == 0), b, np.where(op == 1, v, (b-a) & 7)))
        out.append(np.stack((a, b), axis=1))
    return torch.from_numpy(np.stack(out, axis=1))


def verify(x):
    if not torch.equal(direct(x), x.targets):
        raise ValueError("integer baseline disagrees with reference")


def fields(data):
    return data.initial, data.ops, data.dest, data.values


@torch.inference_mode()
def validation(model, data):
    model.eval()
    logits = model(*fields(data))
    nll = F.cross_entropy(logits.double().reshape(-1, 8), data.targets.flatten())
    if not nll.isfinite():
        raise ValueError("invalid short loss")
    exact = (logits.argmax(-1) == data.targets).flatten(1).all(1)
    return dict(count=data.size, exact=int(exact.sum()), nll=float(nll))


def train(core, seed, data, short):
    torch.manual_seed(seed)
    model = net.Model(core)
    initial = binding(model.state_dict())
    before = validation(model, short)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.006, weight_decay=0.)
    generator = torch.Generator().manual_seed(seed+500)
    model.train()
    for _ in range(STEPS):
        ix = torch.randint(data.size, (BATCH,), generator=generator)
        optimizer.zero_grad(set_to_none=True)
        logits = model(*(t[ix] for t in fields(data)))
        loss = F.cross_entropy(logits.flatten(0, 2), data.targets[ix].flatten())
        if not loss.isfinite():
            raise ValueError("nonfinite training loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        optimizer.step()
    macs = net.WIDTH**2*8 if core == "fold" else model.core.stats().active_linear_macs_per_slot_step
    return model, dict(initial=initial, before=before, after=validation(model, short),
                       parameters=sum(p.numel() for p in model.parameters()), macs_per_route=macs)


@torch.inference_mode()
def transitions(model):
    """Exhaust all local transitions at clean input embeddings, ignoring distractors."""
    initial = torch.cartesian_prod(torch.arange(8), torch.arange(8)).repeat(16, 1)
    dest = torch.arange(2).repeat_interleave(8*64)[:, None]
    values = torch.arange(8).repeat_interleave(64).repeat(2)[:, None]
    out = {}
    for i, name in enumerate(("hold", "set", "sub")):
        ops = torch.full_like(dest, i)
        target = inputs.oracle(initial, ops, dest, values)
        v = model(initial, ops, dest, values)
        if not v.isfinite().all():
            raise ValueError("nonfinite transition")
        out[name] = int((v.argmax(-1) != target).flatten(1).any(1).sum())
    return out


def fit(folder, audit):
    models, evidence = {}, []
    seen = set()
    for seed in inputs.SEEDS:
        data, short = inputs.training(seed)
        for x in (data, short):
            verify(x)
            seen.update(map(tuple, torch.column_stack(fields(x)).tolist()))
        for core in net.CORES:
            model, report = train(core, seed, data, short)
            stored = checkpoint(folder/f"{seed}-{core}.pt", model, audit)
            models[seed, core] = model.eval()
            evidence.append(dict(seed=seed, core=core, train=inputs.binding(data),
                                 short=inputs.binding(short), report=report, checkpoint=stored))
            print(seed, core, report["after"], flush=True)
    if len(seen) != len(inputs.SEEDS)*(4096+1024):
        raise ValueError("overlapping short splits")
    for row in evidence:
        row["local_errors"] = transitions(models[row["seed"], row["core"]])
    return models, evidence


@torch.inference_mode()
def measure(models):
    records = []
    for seed in inputs.SEEDS:
        coverage = set()
        for pattern, data in inputs.generate(seed):
            depth = data.ops.shape[1]
            if data.size != inputs.COUNT or (pattern, depth) in coverage:
                raise ValueError("repeated or incomplete cell")
            coverage.add((pattern, depth))
            verify(data)
            scores = {}
            for core in net.CORES:
                model = models[seed, core]
                scores[core] = {m: metrics.score(data, model(*fields(data), mode=m)) for m in net.MODES}
            records.append(dict(seed=seed, depth=depth, pattern=pattern, digest=inputs.binding(data),
                                scores=scores, direct_exact=data.size))
        if coverage != {(p, d) for p in inputs.PATTERNS for d in inputs.DEPTHS}:
            raise ValueError("incomplete development grid")
    return records


def aggregate(rows):
    return {core: {m: metrics.merge(r["scores"][core][m] for r in rows) for m in net.MODES}
            for core in net.CORES}


def run(folder=None):
    audit = folder is not None
    start = perf_counter()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if audit:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if saved["experiment_id"] != DOMAIN or saved["native_test"] is not False:
            raise ValueError("unexpected experiment")
    else:
        folder = ROOT/"runs"/(DOMAIN+"-"+uuid.uuid4().hex)
        folder.mkdir(parents=True, exist_ok=False)
        print(folder, flush=True)
    models, trained = fit(folder, audit)
    rows = measure(models)
    primary = aggregate([r for r in rows if r["pattern"] == "mixed" and r["depth"] == 64])
    payload = dict(trained=trained, rows=rows, primary=primary,
                   sources=sources("selective-update-protocol.md", __file__))
    if audit:
        if not all(saved[k] == v for k, v in payload.items()):
            raise ValueError("source, training or measurement mismatch")
        print("verified", sha256(raw).hexdigest(), len(trained), len(rows))
        return
    peak, method = _peak_rss()
    manifest = dict(**payload, experiment_id=DOMAIN, stage="V5-B development", commit_sha=head,
                    python=platform.python_version(), torch=str(torch.__version__), numpy=np.__version__,
                    host=platform.system(), precision="CPU float32, float64 scoring loss", gpu_used=False,
                    peak_ram_bytes=peak, peak_method=method, seconds=perf_counter()-start,
                    active_modules=list(net.CORES), variants=net.MODES, internal_steps=inputs.DEPTHS,
                    native_test=False, training_steps=STEPS, coverage="every slot at every step",
                    retrieval=0, external_acquisition=0, known_deviations=[
                        "teacher routes and destinations", "complete local symbol tables",
                        "shared CPU", "8 starts per slot, dependent trajectories within streams"])
    print(_store(folder/"manifest.json", manifest))
    print("primary", {k: {m: r["exact"] for m, r in v.items()} for k, v in primary.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
