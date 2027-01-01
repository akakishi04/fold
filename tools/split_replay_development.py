"""V5-B two development comparisons. No activation or native TEST."""
from __future__ import annotations

from dataclasses import asdict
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
from fold_lm.v05_benchmarks import replay_inputs as source
from fold_lm.v05_benchmarks import replay_suffix as suffix
from fold_lm.v05_benchmarks import replay_targets as targets
from fold_lm.v05_benchmarks import replay_value as value
from fold_lm.v05_benchmarks import split_inputs as inputs
from fold_lm.v05_benchmarks import split_replay as policy
from tools import replay_value_development as core
from tools import split_replay_summary as summary
from tools import split_replay_timing as timing


ROOT = core.ROOT
FIELDS = ("map_flip", "bit_flip", "map_loss", "bit_loss")
CANDIDATES = ("split", "suffix", "cascade")


def learn(seed, folder):
    begin = clock()
    rows, fit, cal = [], [], []
    worst, steps = 0., 0
    for cell in inputs.generate(seed, "FIT"):
        proposal = core._run(cell, "product")
        reference = core._run(cell, "cutset")
        _, delta = core._guard(cell, proposal, reference)
        worst = max(worst, delta)
        x, amp, _ = value.features(cell, proposal[-1])
        residuals = targets.compare(proposal[-1], reference[-1])["residual"]
        rows.append((x, amp, residuals))
        steps += cell["depth"]*len(x)
        fit.append(cell["digest"])
    arrays = core._join(rows)
    del rows
    if len(arrays[0]) != core.TOTAL["FIT"]:
        raise ValueError("incomplete FIT split")
    tails = value.fit(*arrays)
    fitted = clock()
    calibration = []
    for cell in inputs.generate(seed, "CAL"):
        pred = core._run(cell, "product")
        _, delta = core._guard(cell, pred)
        worst = max(worst, delta)
        x, amp, margins = value.features(cell, pred[-1])
        calibration.append((value.risk(tails, x, amp, margins),
                            policy.coordinates(tails, x, amp, margins)))
        cal.append(cell["digest"])
    model, counts = policy.calibrate(tails, *core._join(calibration))
    if counts["count"] != core.TOTAL["CAL"]:
        raise ValueError("incomplete CAL split")
    path = folder / f"{seed}-policy.json"
    record = core._store(path, model.record())
    restored = policy.Policy.restore(json.loads(path.read_bytes()))
    if restored != model:
        raise ValueError("policy changed across storage")
    return restored, dict(fit_sha256=core._binding(fit), cal_sha256=core._binding(cal),
                          fit_cases=len(arrays[0]), teacher_steps=steps, max_delta=worst,
                          policy=record, calibration=counts, fit_array_bytes=sum(a.nbytes for a in arrays),
                          bit_rule_bytes=len(json.dumps(asdict(model.rule), separators=(",", ":")).encode()),
                          ns=dict(fit=fitted-begin, total=clock()-begin))


def _guard(cell, proposal, terminal, exact, model, flags, ref, patched, end):
    # Direct scalar checks on every disagreement with the full reference,
    # including hypothetical final-step repairs, even if no arm fired.
    indices = {0}
    for target in (ref, patched):
        indices.update(map(int, np.flatnonzero(target["map_flip"] | target["bit_flip"])))
    worst = 0.
    for i in sorted(indices):
        case = source.case(cell, i)
        guess, d1 = core._check(cell, proposal, i)
        _, d2 = core._check(cell, exact, i)
        patch = suffix.scalar(case, guess, terminal)
        error = float(np.max(np.abs(end[0][i]-patch["outputs"][-1])))
        if (not math.isfinite(error) or error > 1.e-10 or patch["action"] != end[1]["action"][i]
                or not np.array_equal(np.array(patch["marginal"]) >= .5, end[1]["marginal"][i] >= .5)):
            raise ValueError("terminal repair disagrees with direct path")
        dual = value._minimum(guess) < policy.THRESHOLD
        escalate = dual and value._minimum(patch) < policy.ESCALATE
        if (dual != flags["dual"][i] or escalate != flags["escalate"][i]
                or any(getattr(model, k)(case, guess) != flags[k][i]
                       for k in ("simple", "learned", "flat", "split"))):
            raise ValueError("routing differs from single query")
        worst = max(worst, d1, d2, error)
    return len(indices), worst


def evaluate_cell(cell, model):
    if cell["stage"] not in ("DEV", "CHECK"):
        raise ValueError("evaluation split required")
    pred = core._run(cell, "product")
    flags = model.batch(*value.features(cell, pred[-1]))
    first = flags["dual"]
    flags.update(suffix=first, cascade=first)
    terminal = replay.compile_plan("cutset", cell["n"], cell["edges"])
    last = suffix.batch(cell, pred[1], terminal)
    patch = targets.observe(last, cell["outer"])
    flags["escalate"] = first & (np.minimum(patch["gap"], patch["margins"].min(axis=1)) < policy.ESCALATE)

    # Reference arrives after every routing choice, including escalation.
    truth = core._run(cell, "cutset")
    ref = targets.compare(pred[-1], truth[-1])
    fixed = targets.compare(patch, truth[-1])
    count, delta = _guard(cell, pred, terminal, truth, model, flags, ref, fixed, (last, patch))
    zeros = np.zeros_like(first)
    raw = {k: ref[k] for k in FIELDS}
    raw.update({"patch_"+k: fixed[k] for k in FIELDS}, **flags)
    scores, work = {}, {}
    for arm in timing.ARMS:
        repair = arm in ("suffix", "cascade")
        fired = flags.get(arm, zeros)
        full = (flags["escalate"] if arm == "cascade" else zeros if repair else fired)
        # Score the selected distribution, not the provisional one.
        selected = {}
        for k in ("prob", "action", "marginal", "margins", "gap"):
            expand = np.s_[:] if pred[-1][k].ndim == 1 else np.s_[:, None]
            approx = np.where(fired[expand], patch[k], pred[-1][k]) if repair else pred[-1][k]
            selected[k] = truth[-1][k] if arm == "cutset" else np.where(full[expand], truth[-1][k], approx)
        score = targets.summarize(targets.compare(selected, truth[-1]), zeros)
        score["reroutes"] = int(fired.sum())
        scores[arm] = score
        work[arm] = dict(full=int(full.sum()), steps=int(full.sum())*cell["depth"]
                         + (score["reroutes"] if repair else 0))
    result = {k: cell[k] for k in ("n", "seed", "stage", "wiring_id", "depth", "template", "family", "digest")}
    result.update(scores=scores, work=work, checked=count, max_delta=delta)
    return result, raw


def work(cells):
    return {arm: {k: sum(c["work"][arm][k] for c in cells) for k in ("steps", "full")}
            for arm in timing.ARMS}


def evaluate(seed, stage, model, folder):
    begin = clock()
    cells, audit = [], []
    for cell in inputs.generate(seed, stage):
        record, raw = evaluate_cell(cell, model)
        cells.append(record)
        audit.append(raw)
    scores = summary.summarize(cells)
    if scores["split"]["count"] != core.TOTAL[stage]:
        raise ValueError("evaluation coverage")
    file = core._write_audit(folder / f"{seed}-{stage}.npz", audit)
    print(seed, stage, {a: [r["reroutes"], r["map_flip"], r["bit_flip"], round(r["loss"]*1.e9, 3)]
                        for a, r in scores.items()}, flush=True)
    elapsed = clock() - begin
    if stage == "DEV":
        for cell, record, raw in zip(inputs.generate(seed, stage), cells, audit, strict=True):
            if cell["digest"] != record["digest"]:
                raise ValueError("inputs changed before timing")
            rows, setup = timing.measure(cell, model, raw)
            record.update(timings=rows, setup=setup)
    return cells, dict(scores=scores, work=work(cells), audit=file,
                       inputs_sha256=core._binding([r["digest"] for r in cells]),
                       checked=sum(r["checked"] for r in cells), max_delta=max(r["max_delta"] for r in cells),
                       quality_ns=elapsed, total_ns=clock()-begin)


def fingerprint(doc):
    files = {Path(mod.__file__).resolve() for name, mod in tuple(sys.modules.items())
             if name.startswith(("fold_lm.", "tools.")) and getattr(mod, "__file__", None)
             and Path(mod.__file__).resolve().is_relative_to(ROOT)}
    files.update((Path(__file__).resolve(), ROOT / doc))
    return {str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in files}


def main():
    begin = clock()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    folder = ROOT / "runs" / ("split-replay-" + uuid.uuid4().hex)
    folder.mkdir(parents=True, exist_ok=False)
    print(folder, flush=True)
    primary, secondary, seeds = [], [], []
    for seed in inputs.SEEDS:
        model, train = learn(seed, folder)
        print(seed, "frozen", train["calibration"], flush=True)
        dev, d = evaluate(seed, "DEV", model, folder)
        check, c = evaluate(seed, "CHECK", model, folder)
        cells = core._store(folder / f"{seed}-cells.json", dev + check)
        seeds.append(dict(seed=seed, train=train, dev=d, check=c, cells=cells, time=summary.timing(dev)))
        primary.extend(dev)
        secondary.extend(check)
    intervals = {arm: summary.paired(primary, arm) for arm in CANDIDATES}
    peak, method = replay._peak_rss()
    result = dict(experiment_id=inputs.DOMAIN, stage="V5-B developer study", commit_sha=head,
                  source_files=fingerprint("docs/split-replay-protocol.md"),
                  seeds=seeds, dev=summary.summarize(primary), check=summary.summarize(secondary),
                  dev_work=work(primary), check_work=work(secondary),
                  intervals=intervals, time=summary.timing(primary),
                  python=platform.python_version(), numpy=np.__version__, host=platform.system(),
                  precision="CPU float64", gpu_used=False, peak_ram_bytes=peak, peak_method=method,
                  active_modules=timing.ARMS, internal_steps=source.DEPTHS, timed_rows_per_cell=timing.SAMPLE,
                  coverage="one query per row, complete DEV and CHECK", external_acquisition=0,
                  retrieval=0, native_test=False, known_deviations=["shared CPU", "single-query timing subset",
                  "bootstrap conditional on fitted models", "batch counterfactuals for quality only"],
                  seconds=(clock()-begin)/1e9)
    core._store(folder / "manifest.json", result)
    print("paired", {a: r["ns_ratio"] for a, r in intervals.items()}, flush=True)


if __name__ == "__main__":
    main()
