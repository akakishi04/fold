"""V5-B finite responses on fresh inputs with frozen carry operators."""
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

from fold_lm.v05_benchmarks import carry_inputs as inputs, carry_operator as op, carry_exact
from fold_lm.v05_benchmarks import replay_batch, replay_inputs, response_kernel
from tools import carry_development as prior, response_summary as summary


DOMAIN = "finite-response-v1"
PAIRS = 32
DEPTHS = (2, 4, 8, 16, 32, 64)
SEEDS = (919101, 919102, 919103)
FROZEN = (
    "f7d825a7110075a647ef0f5679fae1dea34a863057069b0ae0d530830e54abf6",
    "86abb41c68ee1a771943b690d28f0e1ba023d7fb81afe287d4bfddcf7ff9ee52",
    "cbc99bf16681b545edda9093b1087235bc9fa96f192ca7691191c7d01c18020c",
)
ARMS = ("bare", "shuffled", "paths", "learned", "reduced")
KEYS = ("seed", "n", "wiring_id", "depth", "regime", "digest")
BITS = (op._SPIN+1.)/2.


def generate(seed):
    if seed not in SEEDS:
        raise ValueError("unknown response seed")
    for n in (8, 12, 16):
        for wiring_id in range(6):
            edges = inputs._wiring(seed, "RESPONSE", n, wiring_id)["ring_chord"]
            for depth in DEPTHS:
                key = dict(seed=seed, stage="RESPONSE", n=n, wiring_id=wiring_id, depth=depth,
                           family="ring_chord", template="pair_cycle")
                base = next(inputs._cells(key, edges, PAIRS, False))
                rng = replay_inputs._stream(dict(**key, experiment=DOMAIN), "asymmetry")
                features = base["features"].copy()
                features[:, :, :3] = rng.uniform(-.15, .15, (PAIRS, depth, 3))
                outer = base["outer"] + rng.uniform(-.15, .15, (PAIRS, 3)) @ op._SPIN.T
                for regime in ("ordinary", "strong"):
                    if regime == "strong":
                        h = features[:, :, n+5:-6]
                        h[:] = np.copysign(.32+.18*np.abs(h)/.45, h)
                    cell = dict(base, features=replay_inputs._freeze(features),
                                outer=replay_inputs._freeze(outer), regime=regime)
                    cell["digest"] = inputs._binding(cell)
                    yield cell


def _subtract(matrix, q, orders, outer):
    """Control. Two separate normalized trajectories, final subtraction only."""
    indices = replay_batch._PORTS[orders[..., 0], orders[..., 1], orders[..., 2]]

    def one(x):
        p = np.exp(x)
        for j in range(matrix.shape[1]):
            if j:
                p = np.take_along_axis(p, indices[:, j-1], axis=1)
            p = (matrix[:, j] @ p[..., None])[..., 0]
            p /= p.sum(axis=1, keepdims=True)
        p *= np.exp(outer)
        p /= p.sum(axis=1, keepdims=True)
        return np.column_stack((p, p @ BITS))
    return one(q)-one(-q)


def _scalar(cell, plan):
    case = replay_inputs.case(cell, 0)

    def one(q):
        value = prior.route._trajectory(dict(case, incoming=q), plan)
        log = np.array(value["outputs"][-1])+case["outer"]
        p = np.exp(log-log.max())
        return np.r_[p/p.sum(), value["marginal"]]
    return one(case["incoming"])-one(-case["incoming"])


def _score(value, truth):
    if (truth.shape != value.shape or truth.ndim != 2 or truth.shape[1] != 11
            or not np.isfinite(value).all() or not np.isfinite(truth).all()):
        raise ValueError("invalid response")
    a, b = (np.linalg.norm(x, axis=1) for x in (value, truth))
    if np.any(a <= 0) or np.any(b <= 0):
        raise ValueError("zero response, angular error undefined")
    cosine = (value*truth).sum(axis=1)/(a*b)
    direction = np.arccos(np.clip(cosine, -1., 1.))/np.pi
    flips = np.sign(value) != np.sign(truth)
    mask = np.abs(truth) >= 1.e-8
    relative = np.linalg.norm(value-truth, axis=1)/b
    return dict(count=len(value), direction_sum=float(direction.sum()),
                relative_sum=float(relative.sum()), log_gain_sum=float(np.abs(np.log(a/b)).sum()),
                flip_count=int(flips.sum()), pairs_wrong=int(flips.any(axis=1).sum()),
                eligible=int(mask.sum()), resolved=int((mask & flips).sum()))


def measure(cell, weights):
    n, edges = cell["n"], cell["edges"]
    plan = op.compile_plan(n, edges)
    exact = carry_exact.compile_plan(n, edges)
    oracle = prior.route.compile_plan("cutset", n, edges)
    rows = cell["features"].reshape(-1, plan.width)
    batch = len(cell["incoming"])
    shape = (batch, cell["depth"], 8, 8)
    common = (cell["incoming"], cell["orders"], cell["outer"])
    with np.errstate(over="raise", divide="raise", invalid="raise", under="raise"):
        x = plan.features(rows)
        interactions = {a: x @ w for a, w in weights.items()}
        interactions.update(bare=np.zeros((len(rows), 3)), reduced=exact.apply(rows))
        direct = (rows[:, -6:] @ plan.contacts).reshape(-1, 8, 8)
        unary = rows[:, :3] @ op._SPIN.T + rows[:, n+3:n+5] @ op._PAIR[:, :2].T
        predictions = {}
        for a in ARMS:
            log = direct + (unary + interactions[a] @ op._PAIR.T)[:, None, :]
            predictions[a] = response_kernel.propagate(np.exp(log).reshape(shape), *common)
        matrices = np.concatenate([replay_batch._cutset(oracle, rows[i:i+64])
                                   for i in range(0, len(rows), 64)]).reshape(shape)
        truth = response_kernel.propagate(matrices, *common)
        subtract = _subtract(matrices, *common)
        checks = dict(scalar=float(np.abs(_scalar(cell, oracle)-truth[0]).max()),
                      direct=float(np.abs(subtract-truth).max()),
                      reduced=float(np.abs(predictions["reduced"]-truth).max()))
        if not np.isfinite(list(checks.values())).all() or max(checks.values()) > 1.e-10:
            raise ValueError("disagreement with exact control")
        scores = {a: _score(predictions[a], truth) for a in ARMS}
        return dict(**{k: cell[k] for k in KEYS}, scores=scores, checks=checks,
                    norms=np.linalg.norm(truth, axis=1).tolist(),
                    zero_subtractions=int((subtract == 0).sum()),
                    wrong_subtractions=int((np.sign(subtract) != np.sign(truth)).sum()))


def compare(records):
    out = {}
    for regime in ("ordinary", "strong"):
        for size, sizes in (("seen", (8, 12)), ("larger", (16,))):
            block = [r for r in records if r["regime"] == regime and r["n"] in sizes]
            sample = [r for r in block if r["depth"] in (8, 16)]
            out[regime+"_"+size] = dict(
                scores=summary.summarize(sample),
                paired={a: summary.paired(sample, base=a) for a in ("paths", "shuffled")},
                seeds=[summary.paired([r for r in sample if r["seed"] == s]) for s in SEEDS],
                by_depth={str(d): summary.summarize([r for r in block if r["depth"] == d])
                          for d in DEPTHS})
    return out


def _sources():
    files = prior.sources()
    for path in (Path(__file__).resolve(), prior.ROOT / "docs/response-protocol.md"):
        files[path.relative_to(prior.ROOT).as_posix()] = sha256(path.read_bytes()).hexdigest()
    return files


def study(folder=None):
    audit = folder is not None
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=prior.ROOT, text=True).strip()
    start = perf_counter()
    if audit:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if (saved["sources"] != _sources() or saved["experiment_id"] != DOMAIN
                or saved["native_test"] is not False or len(saved["seeds"]) != len(SEEDS)):
            raise ValueError("response provenance")
    else:
        folder = prior.ROOT / "runs" / ("finite-response-" + uuid.uuid4().hex)
        folder.mkdir(parents=True, exist_ok=False)
        print(folder, flush=True)
    items, models, records = [], [], []
    for i, seed in enumerate(SEEDS):
        trained = inputs.SEEDS[i]
        fitted, metadata = prior.fit(trained)
        path = folder/f"{trained}-weights.json"
        if audit:
            model = saved["seeds"][i]["model"]
            prior.read_file(path, model)
        else:
            model = prior.core._store(path, fitted)
        model_weights = prior._restore(folder, trained)
        if model["sha256"] != FROZEN[i] or model_weights != dict(fitted, paths=op.FIXED):
            raise ValueError("different weights from carry study")
        models.append(model_weights)
        items.append(dict(seed=seed, trained=trained, model=model, fit=metadata))
    for i, item in enumerate(items):
        seed = item["seed"]
        data = [measure(cell, models[i]) for cell in generate(seed)]
        if len(data) != 3*6*len(DEPTHS)*2 or summary.summarize(data)["paths"]["count"] != len(data)*PAIRS:
            raise ValueError("missing response cases")
        path = folder/f"{seed}-responses.json"
        if audit:
            entry = saved["seeds"][i]["file"]
            if prior.read_file(path, entry) != data:
                raise ValueError("response reproduction failed")
        else:
            entry = prior.core._store(path, data)
        item.update(file=entry, inputs_sha256=prior.core._binding([r["digest"] for r in data]))
        records.extend(data)
        print("evaluated", seed, len(data)*PAIRS, flush=True)
    result = compare(records)
    if audit:
        if items != saved["seeds"] or result != saved["result"]:
            raise ValueError("inconsistent response manifest")
        print("verified", sha256(raw).hexdigest(), len(saved["sources"]), len(records))
        return
    peak, method = prior.route._peak_rss()
    manifest = dict(experiment_id=DOMAIN, stage="V5-B development", commit_sha=head,
                    sources=_sources(), seeds=items, python=platform.python_version(), numpy=np.__version__,
                    host=platform.system(), gpu_used=False, precision="CPU float64", peak_ram_bytes=peak,
                    peak_method=method, active_modules=ARMS, internal_steps=DEPTHS, native_test=False,
                    coverage="32 paired interventions per wiring, depth and regime",
                    external_acquisition=0, retrieval=0, seconds=perf_counter()-start, result=result,
                    known_deviations=["synthetic inputs", "shared CPU", "conditional on three frozen fits",
                                      "batched quality only", "very weak deep responses"])
    prior.core._store(folder/"manifest.json", manifest)
    print("primary", result["ordinary_seen"]["paired"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    study(args.audit)
