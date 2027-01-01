"""V5-B TRAIN/DEV study after C371. python -B -m tools.formation_development

No TEST data, activation, publication, adoption or automatic retry. Each
invocation creates a new ignored runs/ directory for the development record.
"""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import subprocess
from time import perf_counter_ns as clock
import uuid

import numpy as np

from fold_lm.v05_benchmarks import c368_product_kernels as kernels
from fold_lm.v05_benchmarks import c371_route_experiment as replay
from fold_lm.v05_benchmarks import formation_data as data
from fold_lm.v05_benchmarks import formation_fit as fitter
from fold_lm.v05_benchmarks import formation_terms as op


ROOT = Path(__file__).resolve().parents[1]
ARMS = ("cutset", "min_fill", "product", "routed", "dual", "analytic", "fixed", "formed")
ANALYTIC = ((0, 1, 2, 3, 4, 7, 8), (1., -1., 1., -2., 2., -1., 2.))
LEARNED = ("fixed", "formed")
_TOL = 1e-10


def _dump(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def _write(path, value):
    raw = _dump(value)
    with path.open("xb") as out:
        out.write(raw)
    if path.read_bytes() != raw:
        raise ValueError("development record readback failed")
    return dict(sha256=sha256(raw).hexdigest(), bytes=len(raw))


def _close(a, b):
    delta = float(np.max(np.abs(np.asarray(a) - np.asarray(b))))
    if not math.isfinite(delta) or delta > _TOL:
        raise ValueError(f"reference comparison failed ({delta})")
    return delta


def _joint(log_kernel, incoming, outer):
    joint = log_kernel + incoming[None, :] + outer[:, None]
    mass = np.exp(joint - joint.max())
    return mass / mass.sum()


def _teach(cells):
    """Use finite one-hot log probes only on TRAIN to expose 64 teacher entries."""
    cols, targets, contexts = [], [], []
    times = defaultdict(int)
    worst = 0.
    probes = np.full((8, 8), -1000.)
    np.fill_diagonal(probes, 0.)
    for cell in cells:
        args = cell["n"], cell["edges"]
        start = clock()
        exact = kernels.compile_plan("cutset", *args)
        plain = kernels.compile_plan("product", *args)
        design = op.compile_formation(*args, (), ())
        times["prepare"] += clock() - start
        for case in cell["cases"]:
            if case["split"] != "TRAIN" or case["depth"] != 1 or cell["family"] == "ring_chord":
                raise ValueError("teacher requires single-step training examples only")
            row, q = case["features"][0], case["incoming"]
            start = clock()
            truth = np.column_stack([exact.apply(row, v) for v in probes])
            contexts.append(_joint(truth, q, case["outer"]))
            times["teacher"] += clock() - start
            start = clock()
            base, features = design.design(row)
            cols.append(features)
            targets.append(truth - base)
            times["features"] += clock() - start
            start = clock()
            for kernel, plan in ((truth, exact), (base, plain)):
                recovered = np.logaddexp.reduce(kernel + q[None, :], axis=1)
                worst = max(worst, _close(recovered, plan.apply(row, q)))
            times["crosscheck"] += clock() - start
    return tuple(map(np.stack, (cols, targets, contexts))), dict(times), worst


def train(seed, folder):
    started = clock()
    cells, digest = data.build(seed, "TRAIN")
    generated = clock() - started
    arrays, stages, error = _teach(cells)
    start = clock()
    fitted = fitter.fit(*arrays)
    fit_ns = clock() - start
    start = clock()
    records, model = {}, {}
    for arm in LEARNED:
        path = folder / f"{seed}-{arm}.json"
        records[arm] = _write(path, fitted[arm])
        model[arm] = fitter.restore(json.loads(path.read_bytes()))
        if model[arm] != fitter.restore(fitted[arm]):
            raise ValueError("restored terms or weights changed")
    storage_ns = clock() - start
    return model, dict(seed=seed, split_hash=digest, cases=len(arrays[0]),
                       plans=len(cells), teacher_columns=8 * len(arrays[0]), controls=2 * len(arrays[0]),
                       array_bytes=sum(a.nbytes for a in arrays), crosscheck_max=error,
                       models=records, fit=fitted, ns=dict(generate=generated, **stages, fit=fit_ns,
                       save_and_restore=storage_ns, total=clock() - started))


def _compile(arm, cell, models):
    args = cell["n"], cell["edges"]
    if arm in LEARNED or arm == "analytic":
        terms, weights = ANALYTIC if arm == "analytic" else models[arm]
        return op.compile_formation(*args, terms, weights)
    return replay.compile_plan(arm, *args)


def _execute(arm, plan, case):
    if arm in LEARNED or arm == "analytic":
        return dict(**replay._trajectory(case, plan), rerouted=False)
    return replay.execute_case(case, arm, plan)


def _order(index, repeat):
    # Eight rows balance every position and ordered adjacency within a
    # 16-example depth-template group. Reverse the order on the second pass.
    offsets = (0, 1, -1, 2, -2, 3, -3, 4)
    return tuple(ARMS[(index + i) % 8] for i in (offsets[::-1] if repeat else offsets))


def _errors(result, exact):
    marginal = np.asarray(result["marginal"])
    reference = np.asarray(exact["marginal"])
    table = np.array(result["outputs"]) - np.array(exact["outputs"])
    if not np.isfinite(table).all() or not np.isfinite(marginal).all():
        raise ValueError("invalid trajectory")
    return dict(trajectory=float(np.max(np.abs(table))), log_z=abs(result["log_z"] - exact["log_z"]),
                marginal=float(np.max(np.abs(marginal - reference))),
                map_flip=int(result["action"] != exact["action"]),
                bit_flip=int(np.any((marginal >= .5) != (reference >= .5))),
                rerun=int(result["rerouted"]))


def _compare(left, right):
    return max(_close(left[field], right[field]) for field in ("outputs", "marginal", "log_z"))


def _bucket(cell):
    return ("larger" if cell["n"] == 16 else "same") + (
        "_combined" if cell["family"] == "ring_chord" else "_known")


def evaluate(cells, models):
    """Only independent frozen plans see DEV. Score after completing each timed task."""
    rows, plans = [], []
    worst = 0.
    enumerations = 0
    for pos, cell in enumerate(cells):
        current = {}
        for arm in _order(pos, 0):
            start = clock()
            plan = _compile(arm, cell, models)
            dt = clock() - start
            plans.append(dict(n=cell["n"], family=cell["family"], arm=arm,
                              ns=dt, numeric_bytes=plan.numeric_bytes))
            current[arm] = plan
        enum = kernels.compile_plan("enumerate", cell["n"], cell["edges"]) if cell["n"] == 8 else None
        first = {}
        for repeat in range(2):
            for i, case in enumerate(cell["cases"]):
                if case["split"] != "DEV":
                    raise ValueError("DEV data required")
                traces, elapsed = {}, {}
                for arm in _order(pos + i, repeat):
                    start = clock()
                    result = _execute(arm, current[arm], case)
                    elapsed[arm] = clock() - start
                    traces[arm] = result
                exact = traces["cutset"]
                worst = max(worst, _compare(exact, traces["min_fill"]))
                if repeat:
                    if traces != first[i][0]:
                        raise ValueError("repeat changed a decision or trajectory")
                    for arm in ARMS:
                        first[i][1][arm]["ns"].append(elapsed[arm])
                    continue
                if enum is not None:
                    enumerations += 1
                    worst = max(worst, _compare(exact, _execute("enumerate", enum, case)))
                for arm in ("routed", "dual"):
                    proposed = traces[arm]["proposal"]
                    worst = max(worst, _compare(proposed, traces["product"]))
                    rerun = proposed["gap"] < .01 or (arm == "dual" and any(
                        abs(2 * p - 1) < .01 for p in proposed["marginal"]))
                    selected = exact if rerun else traces["product"]
                    if traces[arm]["rerouted"] != rerun or traces[arm]["action"] != selected["action"]:
                        raise ValueError("reference replay choice changed")
                    worst = max(worst, _compare(traces[arm], selected))
                scores = {arm: dict(**_errors(traces[arm], exact), ns=[elapsed[arm]]) for arm in ARMS}
                first[i] = traces, scores
                rows.append(dict(id=case["id"], family=cell["family"], n=cell["n"], group=_bucket(cell),
                                 depth=case["depth"], template=case["template"], scores=scores))
    return rows, plans, worst, enumerations


def summarize(rows):
    totals = {}
    for arm in ARMS:
        scores = [row["scores"][arm] for row in rows]
        metrics = {}
        for name in ("trajectory", "log_z", "marginal"):
            values = np.array([s[name] for s in scores])
            metrics[name] = dict(mean=float(values.mean()), p95=float(np.quantile(values, .95)),
                                 maximum=float(values.max()))
        metrics.update({key: sum(x[key] for x in scores) for key in ("bit_flip", "map_flip", "rerun")})
        metrics["mean_ns"] = math.fsum(sum(x["ns"]) for x in scores) / (2 * len(rows))
        metrics["local_calls"] = 2 * sum(row["depth"] * (1 + score["rerun"])
                                          for row, score in zip(rows, scores, strict=True))
        totals[arm] = metrics
    return dict(cases=len(rows), arms=totals)


def study(seed, folder):
    start = clock()
    models, trained = train(seed, folder)
    before = clock()
    cells, digest = data.build(seed, "DEV")
    generated = clock() - before
    before = clock()
    rows, plans, worst, enums = evaluate(cells, models)
    measured = clock() - before
    if len(rows) != 1296 or len({r["id"] for r in rows}) != len(rows) or len(plans) != 72:
        raise ValueError("incomplete development inventory")
    raw = _write(folder / f"{seed}-scores.json", rows)
    groups = {name: summarize([r for r in rows if r["group"] == name]) for name in sorted({r["group"] for r in rows})}
    return dict(seed=seed, train=trained, dev_hash=digest, groups=groups, all=summarize(rows), plans=plans,
                scores=raw, exact_and_route_max=worst, enum_checks=enums, dev_generate_ns=generated,
                evaluation_ns=measured, elapsed_ns=clock() - start)


def main():
    started = clock()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    folder = ROOT / "runs" / ("formation-dev-" + uuid.uuid4().hex)
    folder.mkdir(parents=True, exist_ok=False)
    print(folder, flush=True)
    results = []
    for seed in data.SEEDS:
        result = study(seed, folder)
        results.append(result)
        print(seed, result["train"]["fit"], flush=True)
    peak, peak_source = replay._peak_rss()
    manifest = dict(experiment_id=data.DOMAIN, stage="V5-B development", commit_sha=head,
                    source_files={str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in
                                  (Path(module.__file__).resolve() for module in (data, op, fitter, replay, kernels))
                                  } | {"tools/formation_development.py": sha256(Path(__file__).read_bytes()).hexdigest()},
                    python=platform.python_version(), numpy=np.__version__, host=platform.system(),
                    precision="CPU float64", peak_ram_bytes=peak, peak_method=peak_source, gpu_used=False,
                    active_modules=list(ARMS), internal_steps=[1, 2, 4], coverage="all DEV cases for every arm",
                    external_acquisition=0, retrieval=0, learned_fallback=0, native_test=False,
                    known_deviations=["author TRAIN/DEV only", "shared host timing", "no deployment promotion"],
                    seeds=results, through_scoring_seconds=(clock() - started) / 1e9)
    _write(folder / "manifest.json", manifest)


if __name__ == "__main__":
    main()
