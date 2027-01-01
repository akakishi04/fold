"""V5-B held-out symbol combinations. Keep prediction blind to the reference."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
from time import perf_counter
import uuid

import numpy as np
import torch
from torch.nn import functional as F

from fold_lm.v05_benchmarks import selective_completion as rules, selective_partial_inputs as inputs
from tools import selective_development as prior


STEPS = 160
DOMAIN = inputs.DOMAIN


def digest(array):
    x = np.ascontiguousarray(array, dtype="<i8")
    return sha256(str(x.shape).encode()+x.tobytes()).hexdigest()


def commands(coordinates):
    # Both destinations see the same operand roles. No command carries a label.
    x = torch.as_tensor(coordinates, dtype=torch.long)
    initial = torch.cat((x, x.flip(1)))
    dest = torch.arange(2).repeat_interleave(len(x))[:, None]
    return initial, torch.full_like(dest, 2), dest, torch.zeros_like(dest)


def fit(observed, core, init):
    coords = np.argwhere(observed >= 0)
    if coords.shape != (48, 2):
        raise ValueError("expected 48 observations")
    args = commands(coords)
    y = torch.from_numpy(observed[tuple(coords.T)]).repeat(2)
    final = args[0].scatter(1, args[2], y[:, None])
    labels = torch.stack((args[0], final), 1)
    torch.manual_seed(init)
    model = prior.net.Model(core)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.006, weight_decay=0.)
    for _ in range(STEPS):
        optimizer.zero_grad(set_to_none=True)
        loss = F.cross_entropy(model(*args).reshape(-1, 8), labels.flatten())
        if not loss.isfinite():
            raise ValueError("nonfinite training loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        optimizer.step()
    return model.eval()


@torch.inference_mode()
def logits(model):
    args = commands(np.indices((8, 8)).reshape(2, -1).T)
    result = model(*args)
    if not result.isfinite().all():
        raise ValueError("invalid predictions")
    left, right = result[:64, 1, 0], result[64:, 1, 1]
    if not torch.equal(left.argmax(-1), right.argmax(-1)):
        raise ValueError("destination asymmetry")
    initial_errors = int((result[:, 0].argmax(-1) != args[0]).sum())
    return left.double().numpy().reshape(8, 8, 8), initial_errors


def propose(observed, neural):
    tables = rules.candidates(observed)
    latin, commute = rules.violations(tables)
    zero = np.zeros_like(commute)
    choices = dict(columns=0, latin=rules.choice(tables, latin), commute=rules.choice(tables, commute))
    predictions = {}
    for name, scores in neural.items():
        predictions[name] = scores.argmax(axis=-1)
        choices[name+"_columns"] = rules.choice(tables, zero, scores)
        choices[name+"_commute"] = rules.choice(tables, commute, scores)
    predictions.update({k: tables[i] for k, i in choices.items()})
    return predictions, dict(indices=choices, min_latin=int(latin.min()), min_commute=int(commute.min()),
                             zeros_latin=int((latin == 0).sum()), zeros_commute=int((commute == 0).sum()))


def roll(table, dest):
    # Vectorize 8 streams of 64 starts. A failure at any step invalidates the trajectory.
    a, b = np.indices((8, 8)).reshape(2, 1, 64)
    path = []
    for j in dest.T:
        a, b = (np.where(j[:, None] == 0, table[a, b], a),
                np.where(j[:, None] == 1, table[b, a], b))
        path.append(8*a+b)
    return np.stack(path)


def evaluate(table, visible, dest, predictions):
    truth = roll(table, dest)
    result = {}
    for name, candidate in predictions.items():
        correct = candidate == table
        ok = roll(candidate, dest) == truth
        result[name] = dict(observed=int(correct[visible].sum()), held=int(correct[~visible].sum()),
                            full=bool(correct.all()), exact=int(ok.all(axis=0).sum()),
                            final=int(ok[-1].sum()), digest=digest(candidate))
    return result


def study(folder, audit):
    rows = []
    for seed in inputs.SEEDS:
        for repeat, family, table, visible in inputs.generate(seed):
            observed = np.where(visible, table, -1)
            scores, models = {}, {}
            for core in prior.net.CORES:
                model = fit(observed, core, seed+repeat)
                path = folder/f"{seed}-{repeat}-{family}-{core}.pt"
                record = prior.checkpoint(path, model, audit)
                scores[core], record["initial_errors"] = logits(model)
                models[core] = record
            predictions, search = propose(observed, scores)
            dest = inputs.challenge(seed, repeat)
            results = evaluate(table, visible, dest, predictions)
            rows.append(dict(seed=seed, repeat=repeat, family=family, models=models,
                             observed=digest(observed), reference=digest(table), commands=digest(dest),
                             search=search, results=results))
        print("complete", seed, flush=True)
    if len(rows) != len(inputs.SEEDS)*inputs.REPEATS*len(inputs.FAMILIES):
        raise ValueError("incomplete development comparison")
    return rows


def pool(rows):
    return {key: {stat: sum(r["results"][key][stat] for r in rows)
                  for stat in ("observed", "held", "full", "exact", "final")}
            for key in rows[0]["results"]}


def main(folder=None):
    audit = folder is not None
    begin = perf_counter()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=prior.ROOT, text=True).strip()
    if audit:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if saved["experiment_id"] != DOMAIN or saved["native_test"] is not False:
            raise ValueError("wrong experiment")
    else:
        folder = prior.ROOT/"runs"/(DOMAIN+"-"+uuid.uuid4().hex)
        folder.mkdir(parents=True, exist_ok=False)
        print(folder, flush=True)
    rows = study(folder, audit)
    primary = pool([r for r in rows if r["family"] != "random"])
    payload = dict(rows=rows, primary=primary, sources=prior.sources("selective-partial-protocol.md", __file__))
    if audit:
        if not all(v == saved[k] for k, v in payload.items()):
            raise ValueError("sources, learning, or comparison mismatch")
        print("verified", sha256(raw).hexdigest(), len(rows))
        return
    peak, method = prior._peak_rss()
    manifest = dict(**payload, experiment_id=DOMAIN, stage="V5-B development", commit_sha=head,
                    python=platform.python_version(), torch=str(torch.__version__), numpy=np.__version__,
                    host=platform.system(), precision="CPU float32, float64 table tie resolution",
                    peak_ram_bytes=peak, peak_method=method, seconds=perf_counter()-begin, gpu_used=False,
                    active_modules=list(primary), internal_steps=[1, 64], native_test=False,
                    training_steps=STEPS, coverage="48 observed, 16 held per table, 512 chains",
                    retrieval=0, external_acquisition=0, known_deviations=[
                        "known permutation columns", "handcrafted structural priors",
                        "rollout through discrete tables", "shared CPU"])
    print(prior._store(folder/"manifest.json", manifest))
    print({k: v["held"] for k, v in primary.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    main(parser.parse_args().audit)
