"""V5-B decision-based formation study on fresh development inputs only.

Run with python -B -m tools.formation_decision_development. No TEST, activation,
published run log, fallback inside a learner, or update after inference.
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

from fold_lm.v05_benchmarks import formation_decision_data as inputs
from fold_lm.v05_benchmarks import formation_decisions as decisions
from fold_lm.v05_benchmarks import formation_pool as pool
from tools import formation_development as fd


LEARNERS = ("fixed", "local", "trajectory", "decision", "limited_trajectory", "limited_decision")
TIMED = ("cutset", "min_fill", "product", "analytic") + LEARNERS
MEANS = ("map_loss", "bit_loss", "brier")
COUNTS = ("map_flip", "bit_flip")
PRIMARY = "main"


def _cost(plan, terms):
    """Selected term occurrences per step, with one unit per (term, embedding)."""
    sizes = [len(group[0]) if group else 0 for group in plan.embeddings]
    return sum(sizes[0 if i < 3 else 1 if i < 5 else 2] for i in terms)


def _regret(row):
    return (row["map_loss"] + row["bit_loss"]) / 2


def choose(records):
    """Paired selection. Same coefficients, selection inputs and pool on each side."""
    if not records or any(not math.isfinite(row[k]) or row[k] < 0 for row in records
                          for k in ("cost", "objective", "trajectory", *MEANS)):
        raise ValueError("incomplete or invalid pool scores")
    fixed, = [r for r in records if tuple(r["terms"]) == fd.fitter.FIXED]
    limited = [r for r in records if r["cost"] <= fixed["cost"]]
    selected = dict(fixed=fixed, local=min(records, key=lambda r: (r["objective"], r["terms"])))
    for prefix, choices in (("", records), ("limited_", limited)):
        selected[prefix + "trajectory"] = min(choices, key=lambda r: (r["trajectory"], r["terms"]))
        selected[prefix + "decision"] = min(choices, key=lambda r: (_regret(r), r["brier"], r["terms"]))
    return selected, len(limited)


def select(cells, candidates):
    """All exact targets here belong to the internal selection partition."""
    count = len(candidates)
    totals = {k: np.zeros(count) for k in (*MEANS, *COUNTS, "trajectory", "cost")}
    cases = calls = 0
    for cell in cells:
        if cell["family"] not in ("ring", "triangle_tail") or cell["n"] not in (8, 12):
            raise ValueError("unexpected selection geometry")
        args = cell["n"], cell["edges"]
        design = fd.op.compile_formation(*args, (), ())
        costs = np.array([_cost(design, c["terms"]) for c in candidates])
        exact = fd.kernels.compile_plan("cutset", *args)
        for case in cell["cases"]:
            if case["split"] != "SELECT" or case["depth"] not in (2, 4):
                raise ValueError("internal multistep selection examples only")
            pred = pool.predict(case, design, candidates)
            truth = np.asarray(fd.replay._trajectory(case, exact)["outputs"])
            for k, values in decisions.evaluate(truth[-1], pred[:, -1], inputs.bank(case)).items():
                totals[k] += values
            totals["trajectory"] += np.max(np.abs(pred - truth), axis=(1, 2))
            totals["cost"] += case["depth"] * costs
            cases += 1
            calls += case["depth"]
    if not cases:
        raise ValueError("empty selection")
    scores = [dict(terms=c["terms"], objective=c["objective"],
                   **{k: int(arr[i]) if k in (*COUNTS, "cost") else float(arr[i]) / cases
                      for k, arr in totals.items()}) for i, c in enumerate(candidates)]
    picked, eligible = choose(scores)
    return picked, dict(cases=cases, teacher_calls=calls, eligible=eligible,
                        candidate_steps=count * calls, selected=picked, candidates=scores)


def learn(seed, folder):
    start = clock()
    fit_cells, fit_hash = inputs.build(seed, "FIT")
    selection_cells, select_hash = inputs.build(seed, "SELECT")
    generated = clock()
    arrays, stages, worst = fd._teach(fit_cells)
    trained = clock()
    candidates = pool.pool(*arrays)
    fitted = clock()
    picked, report = select(selection_cells, candidates)
    chosen = clock()
    if len(arrays[0]) != 288 or report["cases"] != 256 or report["teacher_calls"] != 768:
        raise ValueError("development training budget changed")
    by_terms = {tuple(c["terms"]): c for c in candidates}
    models, descriptors = {}, {}
    for arm in LEARNERS:
        record = by_terms[tuple(picked[arm]["terms"])]
        path = folder / f"{seed}-{arm}.json"
        descriptors[arm] = fd._write(path, record)
        models[arm] = fd.fitter.restore(json.loads(path.read_bytes()))
        if models[arm] != fd.fitter.restore(record):
            raise ValueError("saved candidate changed")
    return models, dict(fit_hash=fit_hash, selection_hash=select_hash, selection=report,
                        fit_cases=len(arrays[0]), fit_teacher_calls=8 * len(arrays[0]),
                        fit_check_calls=2 * len(arrays[0]), fit_check_max=worst,
                        fit_array_bytes=sum(a.nbytes for a in arrays), models=descriptors,
                        ns=dict(generate=generated-start, prepare_fit=trained-generated,
                                fit_detail=stages, pool=fitted-trained, selection=chosen-fitted,
                                total=clock()-start))


def _group(cell, case):
    if cell["n"] == 16:
        return "scale_chord" if cell["family"] == "ring_chord" else "scale_known"
    if cell["family"] != "ring_chord":
        return "retention"
    return PRIMARY if case["depth"] > 1 else "single"


def _order(index, repeat):
    offsets = (0, 1, -1, 2, -2, 3, -3, 4, -4, 5)
    return tuple(TIMED[(index + k) % len(TIMED)] for k in (offsets[::-1] if repeat else offsets))


def _prepare(cell, models, index):
    plans, times = {}, []
    for arm in _order(index, 0):
        begin = clock()
        plan = (fd.op.compile_formation(cell["n"], cell["edges"], *models[arm])
                if arm in LEARNERS else fd._compile(arm, cell, {}))
        times.append(dict(n=cell["n"], family=cell["family"], wiring=cell["wiring_id"],
                          arm=arm, ns=clock()-begin, numeric_bytes=plan.numeric_bytes))
        plans[arm] = plan
    return plans, times


def _scores(case, cell, plans, traces, elapsed, dual_plan):
    truth = np.asarray(traces["cutset"]["outputs"])
    predicted = np.asarray([traces[a]["outputs"] for a in TIMED])
    bank = inputs.bank(case)
    metrics = decisions.evaluate(truth[-1], predicted[:, -1], bank)
    scores = {}
    for i, arm in enumerate(TIMED):
        trace, exact = traces[arm], traces["cutset"]
        scores[arm] = dict(**{k: v[i].item() for k, v in metrics.items()},
                           trajectory=float(np.max(np.abs(predicted[i]-truth))),
                           primary_map_flip=int(trace["action"] != exact["action"]),
                           primary_bit_flip=int(np.any((np.array(trace["marginal"]) >= .5)
                                                       != (np.array(exact["marginal"]) >= .5))),
                           ns=[elapsed[arm]])
        if arm in LEARNERS or arm == "analytic":
            scores[arm]["occurrences"] = case["depth"] * _cost(plans[arm], plans[arm].terms)
    scores["dual"] = decisions.dual_reference(case, dual_plan, truth[-1], bank)
    return dict(id=case["id"], pair_id=case["pair_id"], n=cell["n"], wiring=cell["wiring_id"],
                depth=case["depth"], family=cell["family"], template=case["template"],
                group=_group(cell, case), scores=scores)


def measure(cells, models):
    rows, plan_info = [], []
    worst = 0.
    enums = 0
    for index, cell in enumerate(cells):
        plans, times = _prepare(cell, models, index)
        plan_info.extend(times)
        args = cell["n"], cell["edges"]
        enum = fd.kernels.compile_plan("enumerate", *args) if cell["n"] == 8 else None
        dual_plan = fd.replay.compile_plan("dual", *args)
        first = []
        offset = len(rows)
        for repeat in range(2):
            for i, case in enumerate(cell["cases"]):
                if case["split"] != "DEV":
                    raise ValueError("measurement requires separate DEV examples")
                elapsed, traces = {}, {}
                for arm in _order(offset+i, repeat):
                    begin = clock()
                    value = fd.replay._trajectory(case, plans[arm])
                    elapsed[arm] = clock() - begin
                    traces[arm] = value
                worst = max(worst, fd._compare(traces["cutset"], traces["min_fill"]))
                if repeat:
                    if traces != first[i]:
                        raise ValueError("repeated task changed")
                    for arm in TIMED:
                        rows[offset+i]["scores"][arm]["ns"].append(elapsed[arm])
                else:
                    first.append(traces)
                    if enum is not None:
                        enums += 1
                        worst = max(worst, fd._compare(traces["cutset"], fd.replay._trajectory(case, enum)))
                    rows.append(_scores(case, cell, plans, traces, elapsed, dual_plan))
    return rows, plan_info, worst, enums


def summarize(rows):
    summary = {}
    for arm in (*TIMED, "dual"):
        vals = [row["scores"][arm] for row in rows]
        result = {k: math.fsum(v[k] for v in vals)/len(vals) for k in MEANS}
        result.update({k: sum(v[k] for v in vals) for k in COUNTS})
        result["regret"] = _regret(result)
        if arm == "dual":
            result["reroutes"] = sum(v["reroutes"] for v in vals)
        else:
            result["mean_ns"] = math.fsum(sum(v["ns"]) for v in vals)/(2*len(vals))
            result["trajectory"] = math.fsum(v["trajectory"] for v in vals)/len(vals)
            for key in ("occurrences", "primary_map_flip", "primary_bit_flip"):
                if key in vals[0]:
                    result[key] = sum(v[key] for v in vals)
        summary[arm] = result
    return dict(cases=len(rows), queries=len(rows)*inputs.QUERIES, arms=summary)


def study(seed, folder):
    begin = clock()
    models, learning = learn(seed, folder)
    frozen = clock()
    dev, dev_hash = inputs.build(seed, "DEV")
    prepared = clock()
    rows, plans, worst, enums = measure(dev, models)
    end = clock()
    raw = fd._write(folder / f"{seed}-scores.json", rows)
    groups = {name: summarize([row for row in rows if row["group"] == name])
              for name in sorted({row["group"] for row in rows})}
    if (len(rows) != 1728 or len(set(r["id"] for r in rows)) != len(rows)
            or groups[PRIMARY]["cases"] != 256 or len(plans) != 360 or enums != 576):
        raise ValueError("unexpected DEV coverage")
    primary = groups[PRIMARY]["arms"]
    candidate = primary["limited_decision"]
    return dict(seed=seed, train=learning, dev_hash=dev_hash, groups=groups, all=summarize(rows),
                below_both=all(candidate["regret"] < primary[a]["regret"]
                               for a in ("fixed", "limited_trajectory")),
                below_exact_time=candidate["mean_ns"] < min(primary[a]["mean_ns"]
                                                             for a in ("cutset", "min_fill")),
                exact_check_max=worst, enum_cases=enums, plans=plans, scores=raw,
                timed_calls=2 * len(TIMED) * sum(r["depth"] for r in rows),
                dual_calls=sum(r["depth"] * (1 + int(r["scores"]["dual"]["reroutes"] > 0))
                               for r in rows),
                dev_generation_ns=prepared-frozen, dev_measure_and_check_ns=end-prepared,
                elapsed_ns=clock()-begin)


def main():
    begin = clock()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=fd.ROOT, text=True).strip()
    folder = fd.ROOT / "runs" / ("formation-decisions-" + uuid.uuid4().hex)
    folder.mkdir(parents=True, exist_ok=False)
    print(folder, flush=True)
    results = []
    for seed in inputs.SEEDS:
        result = study(seed, folder)
        results.append(result)
        print(seed, result["below_both"], result["below_exact_time"], flush=True)
    peak, method = fd.replay._peak_rss()
    paths = {Path(module.__file__).resolve() for name, module in tuple(sys.modules.items())
             if name.startswith(("fold_lm.", "tools.")) and getattr(module, "__file__", None)
             and Path(module.__file__).resolve().is_relative_to(fd.ROOT)}
    paths.update((Path(__file__).resolve(), fd.ROOT / "docs/formation-decision-protocol.md"))
    manifest = dict(experiment_id=inputs.DOMAIN, commit_sha=head, stage="V5-B development",
                    source_files={str(p.relative_to(fd.ROOT)): sha256(p.read_bytes()).hexdigest() for p in paths},
                    python=platform.python_version(), numpy=np.__version__, host=platform.system(),
                    precision="CPU float64", gpu_used=False, peak_ram_bytes=peak, peak_method=method,
                    active_modules=[*TIMED, "dual"], internal_steps=[1, 2, 4], queries=inputs.QUERIES,
                    coverage="all DEV, 2 timed single-query passes, dual separate", external_acquisition=0,
                    retrieval=0, learned_fallback=0, native_test=False, seeds=results,
                    known_deviations=["developer study only", "shared CPU", "queries nested in trajectories",
                                      "term occurrence cap only during selection", "dual untimed, shared replay"],
                    through_scoring_seconds=(clock()-begin)/1e9)
    fd._write(folder / "manifest.json", manifest)


if __name__ == "__main__":
    main()
