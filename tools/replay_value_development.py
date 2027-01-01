"""V5-B author study. Run python -B -m tools.replay_value_development.

Single queries only. Never launch or publish a native experiment.
"""
from __future__ import annotations

from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter_ns as clock
import uuid

import numpy as np

from fold_lm.v05_benchmarks import c371_route_experiment as replay
from fold_lm.v05_benchmarks import replay_batch as batch
from fold_lm.v05_benchmarks import replay_inputs as inputs
from fold_lm.v05_benchmarks import replay_targets as targets
from fold_lm.v05_benchmarks import replay_value as value
from tools import replay_value_summary as reporting
from tools import replay_value_timing as timing


ROOT = Path(__file__).resolve().parents[1]
TOTAL = {"FIT": 24576, "CAL": 12288, "DEV": 147456, "CHECK": 9216}
CHUNK = 64


def _store(path, payload):
    raw = (json.dumps(payload, allow_nan=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
    with path.open("xb") as f:
        f.write(raw)
    if path.read_bytes() != raw:
        raise ValueError("write verification failed")
    return dict(sha256=sha256(raw).hexdigest(), bytes=len(raw))


def _run(cell, arm):
    plan = replay.compile_plan(arm, cell["n"], cell["edges"])
    traces = []
    for start in range(0, len(cell["incoming"]), CHUNK):
        arrays = [cell[k][start:start+CHUNK] for k in ("features", "incoming", "orders")]
        traces.append(batch.run(plan, *arrays))
    out = np.concatenate(traces)
    return plan, out, targets.observe(out[:, -1], cell["outer"])


def _check(cell, data, index):
    plan, out, observed = data
    direct = replay._trajectory(inputs.case(cell, index), plan)
    delta = float(np.max(np.abs(out[index]-direct["outputs"])))
    if (not math.isfinite(delta) or delta > 1.e-10
            or abs(direct["gap"]-observed["gap"][index]) > 1.e-10
            or direct["action"] != observed["action"][index]
            or not np.array_equal(np.asarray(direct["marginal"]) >= .5,
                                  observed["marginal"][index] >= .5)):
        raise ValueError("batch and direct results differ")
    return direct, delta


def _guard(cell, pred, truth=None, model=None, scores=None, flags=None, risk=None):
    indices = {0}
    if scores is not None:
        indices.update(map(int, np.flatnonzero(scores["map_flip"] | scores["bit_flip"])))
    worst = 0.
    for i in sorted(indices):
        proposal, delta = _check(cell, pred, i)
        worst = max(worst, delta)
        if truth is not None:
            _, delta = _check(cell, truth, i)
            worst = max(worst, delta)
        if model is not None:
            task = inputs.case(cell, i)
            if (abs(model.value(task, proposal)-risk[i]) > 1.e-10
                    or model.learned(task, proposal) != flags["learned"][i]
                    or model.simple(task, proposal) != flags["simple"][i]
                    or (value._minimum(proposal) < .01) != flags["dual"][i]):
                raise ValueError("single-query replay choice mismatch")
    return len(indices), worst


def _join(blocks):
    return tuple(np.concatenate(items) for items in zip(*blocks, strict=True))


def _features(cell, pred):
    x, amplitude, margins = value.features(cell, pred)
    return x, amplitude, margins, margins.min(axis=1)


def _binding(records):
    return sha256("".join(records).encode("ascii")).hexdigest()


def learn(seed, folder):
    begin = clock()
    train, digests = [], []
    teacher_steps = 0
    worst = 0.
    for cell in inputs.generate(seed, "FIT"):
        teacher_steps += cell["depth"] * len(cell["incoming"])
        pred, truth = _run(cell, "product"), _run(cell, "cutset")
        _, delta = _guard(cell, pred, truth)
        worst = max(worst, delta)
        obs = pred[-1]
        x, amplitude, _, _ = _features(cell, obs)
        train.append((x, amplitude, targets.compare(obs, truth[-1])["residual"]))
        digests.append(cell["digest"])
    arrays = _join(train)
    del train
    if len(arrays[0]) != TOTAL["FIT"]:
        raise ValueError("FIT coverage")
    ready = clock()
    tails = value.fit(*arrays)
    estimated = clock()

    calibration, cal_digests = [], []
    for cell in inputs.generate(seed, "CAL"):
        pred = _run(cell, "product")
        _, delta = _guard(cell, pred)
        worst = max(worst, delta)
        x, amplitude, margin, minima = _features(cell, pred[-1])
        calibration.append((value.risk(tails, x, amplitude, margin), minima))
        cal_digests.append(cell["digest"])
    model, counts = value.calibrate(tails, *_join(calibration))
    if counts["count"] != TOTAL["CAL"] or counts["learned"] != counts["simple"]:
        raise ValueError("incomplete or unmatched CAL")
    selected = clock()
    path = folder / f"{seed}-policy.json"
    record = _store(path, model.record())
    restored = value.Policy.restore(json.loads(path.read_bytes()))
    if restored != model:
        raise ValueError("policy changed across storage")
    return restored, dict(fit_sha256=_binding(digests), cal_sha256=_binding(cal_digests),
                          fit_cases=TOTAL["FIT"], fit_cells=len(digests), cal_cells=len(cal_digests),
                          calibration=counts, teacher_steps=teacher_steps, policy=record,
                          fit_array_bytes=sum(a.nbytes for a in arrays), max_delta=worst,
                          ns=dict(teachers=ready-begin, estimation=estimated-ready,
                                  calibration=selected-estimated, total=clock()-begin))


def _evaluate(cell, model):
    if cell["stage"] not in ("DEV", "CHECK"):
        raise ValueError("evaluation inputs only")
    pred = _run(cell, "product")
    x, amplitude, margin, minima = _features(cell, pred[-1])
    risk = value.risk((model.joint, model.bits), x, amplitude, margin)
    flags = dict(product=np.zeros_like(risk, dtype=np.bool_), dual=minima < .01,
                 simple=minima < model.simple_threshold, learned=risk > model.threshold)
    # Only now expose the reference to the scorer. Full-batch scoring
    # computes all counterfactuals, not an estimate of operational speed.
    truth = _run(cell, "cutset")
    target = targets.compare(pred[-1], truth[-1])
    scores = {a: targets.summarize(target, mask) for a, mask in flags.items()}
    guards, worst = _guard(cell, pred, truth, model, target, flags, risk)
    identity = {k: cell[k] for k in ("n", "seed", "stage", "wiring_id", "depth",
                                     "template", "family", "digest")}
    record = dict(**identity, scores=scores, checked=guards, max_delta=worst)
    raw = {k: target[k] for k in ("map_flip", "bit_flip", "map_loss", "bit_loss")}
    raw.update(flags, value=risk, minimum=minima)
    return record, raw


def _write_audit(path, blocks):
    arrays = {k: np.concatenate([b[k] for b in blocks]) for k in blocks[0]}
    with path.open("xb") as f:
        np.savez(f, **arrays)
    with np.load(path, allow_pickle=False) as reload:
        if set(reload) != set(arrays) or any(not np.array_equal(reload[k], v) for k, v in arrays.items()):
            raise ValueError("score readback failed")
    return dict(sha256=sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size)


def evaluate(seed, stage, model, folder):
    start = clock()
    cells, audit = [], []
    for cell in inputs.generate(seed, stage):
        record, raw = _evaluate(cell, model)
        audit.append(raw)
        cells.append(record)
    summary = reporting.summarize(cells)
    if summary["learned"]["count"] != TOTAL[stage]:
        raise ValueError("incomplete evaluation")
    file = _write_audit(folder / f"{seed}-{stage}.npz", audit)
    elapsed = clock() - start
    print(seed, stage, "quality", summary["learned"], flush=True)
    if stage == "DEV":
        # Input reconstruction is excluded for every arm. Assertions
        # compare measured actions to the prior full-batch decisions.
        for cell, record, raw in zip(inputs.generate(seed, stage), cells, audit, strict=True):
            if cell["digest"] != record["digest"]:
                raise ValueError("reconstructed inputs differ")
            rows, setup = timing.measure(cell, model, raw)
            record.update(timings=rows, setup=setup)
    return cells, dict(scores=summary, audit=file, inputs_sha256=_binding([r["digest"] for r in cells]),
                       checked=sum(r["checked"] for r in cells), max_delta=max(r["max_delta"] for r in cells),
                       quality_ns=elapsed, total_ns=clock()-start)


def main():
    begin = clock()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    folder = ROOT / "runs" / ("replay-value-" + uuid.uuid4().hex)
    folder.mkdir(parents=True, exist_ok=False)
    print(folder, flush=True)
    primary, secondary, seeds = [], [], []
    for seed in inputs.SEEDS:
        model, train = learn(seed, folder)
        print(seed, "frozen", train["calibration"], flush=True)
        dev, d = evaluate(seed, "DEV", model, folder)
        check, c = evaluate(seed, "CHECK", model, folder)
        cells = _store(folder / f"{seed}-cells.json", dev + check)
        seeds.append(dict(seed=seed, train=train, dev=d, check=c, cells=cells, time=reporting.timing(dev)))
        primary.extend(dev)
        secondary.extend(check)
    peak, method = replay._peak_rss()
    sources = {Path(mod.__file__).resolve() for name, mod in tuple(sys.modules.items())
               if name.startswith(("fold_lm.", "tools.")) and getattr(mod, "__file__", None)
               and Path(mod.__file__).resolve().is_relative_to(ROOT)}
    sources.update((Path(__file__).resolve(), ROOT / "docs/replay-value-development-protocol.md"))
    result = dict(experiment_id=inputs.DOMAIN, stage="V5-B developer pilot", commit_sha=head,
                  source_files={str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in sources},
                  seeds=seeds, dev=reporting.summarize(primary), check=reporting.summarize(secondary),
                  intervals=reporting.paired(primary), time=reporting.timing(primary),
                  python=platform.python_version(), numpy=np.__version__, host=platform.system(),
                  precision="CPU float64", gpu_used=False, peak_ram_bytes=peak, peak_method=method,
                  active_modules=timing.ARMS, internal_steps=inputs.DEPTHS, timed_rows_per_cell=timing.SAMPLE,
                  coverage="one query per row, complete DEV and CHECK", external_acquisition=0,
                  retrieval=0, native_test=False, known_deviations=["shared CPU", "single-query timing subset",
                  "bootstrap conditional on fitted models", "batch reference for quality only"],
                  seconds=(clock()-begin)/1e9)
    _store(folder / "manifest.json", result)
    print("paired", result["intervals"], flush=True)


if __name__ == "__main__":
    main()
