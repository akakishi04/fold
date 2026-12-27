"""Development-only V5-B probe of two shared correction coefficients.

Run with python -m tools.topology_transfer_development. All cases are exposed
invented fixtures. No formal split, automatic promotion or scientific gate.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from time import perf_counter_ns

import numpy as np

from fold_lm.v05_benchmarks import c364_factor_graph as graph
from fold_lm.v05_benchmarks import c364_operator_data as queries
from fold_lm.v05_benchmarks import topology_tasks as data
from fold_lm.v05_benchmarks.topology_exact import CompiledExact, MinFill
from fold_lm.v05_benchmarks.topology_kernels import Approximation

ARMS = ("compiled", "min_fill", "isolated", "unit", "affine", "separate")


@dataclass(frozen=True, slots=True)
class Correction:
    bias: float
    pair: float
    loop: float

    def __post_init__(self):
        if not np.isfinite((self.bias, self.pair, self.loop)).all():
            raise ValueError("nonfinite coefficients")

    def apply(self, base, terms):
        return base + self.bias + self.pair * terms[..., 0] + self.loop * terms[..., 1]


def _solve(design, target):
    weights, _, rank, _ = np.linalg.lstsq(design, target, rcond=None)
    if rank != 2 or not np.isfinite(weights).all():
        raise ValueError("expected two identifiable coefficients")
    return tuple(map(float, weights))


def fit(layouts):
    """Fit on training kernels only. No exteriors or query inputs are visible."""
    samples = []
    start = perf_counter_ns()
    for layout in layouts:
        if layout.condition == "coefficients":
            samples.append((CompiledExact(layout.edges), Approximation(layout.edges),
                            data.fitting_rows(layout)))
    if len(samples) != 5 or len({a.edges for a, _, _ in samples}) != 5:
        raise ValueError("expected each training topology exactly once")
    prepared = perf_counter_ns()
    teacher = np.stack([exact.log_kernel(row) for exact, _, rows in samples for row in rows])
    taught = perf_counter_ns()
    pairs = [plan.terms(row) for _, plan, rows in samples for row in rows]
    base, terms = (np.stack(column) for column in zip(*pairs, strict=True))
    target = (teacher - base).reshape(-1)
    design = terms.reshape(-1, 2)
    ready = perf_counter_ns()
    # Equal two-scalar budget. One control scales the entire correction and
    # learns an offset. The other shares one gain per kind, with zero bias.
    bias, gain = _solve(np.column_stack((np.ones(len(target)), design.sum(axis=1))), target)
    affine = perf_counter_ns()
    adjacent, cycle = _solve(design, target)
    done = perf_counter_ns()
    coefficients = dict(unit=Correction(0., 1., 1.), affine=Correction(bias, gain, gain),
                        separate=Correction(0., adjacent, cycle))
    stats = dict(teacher_rows=len(teacher), teacher_bytes=teacher.nbytes,
                 setup_and_input_ns=prepared-start, teacher_ns=taught-prepared,
                 feature_ns=ready-taught, affine_ns=affine-ready, separate_ns=done-affine,
                 coefficients={k: asdict(v) for k, v in coefficients.items()})
    return coefficients, stats


def _plan(arm, edges):
    if arm not in ARMS:
        raise ValueError("unknown arm")
    constructor = {"compiled": CompiledExact, "min_fill": MinFill}.get(arm, Approximation)
    return constructor(edges)


def _run(plan, arm, weights, task):
    """Each trajectory consumes its own previous output in the requested order."""
    q = task.incoming
    outputs = []
    for step, local in enumerate(task.local):
        if step:
            q = graph.permute_boundary_table(q[None, :], task.orders[step - 1])[0]
        if arm == "min_fill":
            q = plan.apply(local, q)
        else:
            if arm == "compiled":
                kernel = plan.log_kernel(local)
            elif arm == "isolated":
                kernel = plan.isolated(local)
            else:
                kernel = weights[arm].apply(*plan.terms(local))
            q = np.logaddexp.reduce(kernel + q, axis=1)
        if not np.isfinite(q).all():
            raise ValueError("nonfinite local output")
        outputs.append(q)
    query = queries.finalize(q, task.exterior)
    return np.stack(outputs), query["log_z"], np.array(query["marginal"])


def _order(index, repeat):
    # Every ordered adjacent pair occurs once in this task's six passes.
    return tuple(ARMS[(i + index + repeat) % 6] for i in (0, 1, 5, 2, 4, 3))


def _delta(actual, exact):
    return [float(np.max(np.abs(a - b))) for a, b in zip(actual, exact, strict=True)]


def _check_relabel(layout, task, weights, primary):
    edges, rows = data.relabel(layout.edges, task.local, (5, 7, 4, 3, 6))
    remapped = data.Query(task.key, rows, task.incoming, task.orders, task.exterior)
    return max(max(_delta(_run(_plan(arm, edges), arm, weights, remapped), primary[arm]))
               for arm in ARMS)


def _summary(errors, ns):
    x = np.array(errors)
    return dict(tasks=len(x), mean_us=float(np.mean(ns) / 1000),
                pass_us=(np.mean(ns, axis=0) / 1000).tolist(),
                error={name: dict(mean=float(col.mean()), p95=float(np.quantile(col, 0.95)),
                                   maximum=float(col.max()))
                       for name, col in zip(("trajectory", "log_z", "marginal"), x.T, strict=True)})


def measure():
    then = perf_counter_ns()
    layouts = data.layouts()
    topology_ns = perf_counter_ns() - then
    weights, calibration = fit(layouts)
    start = perf_counter_ns()
    panels = {i: tuple(data.queries_for_pair(i)) for i in range(5)}
    input_ns = perf_counter_ns() - start
    costs = {a: [] for a in ARMS}
    records = []
    max_relabel = max_exact = 0.
    for layout in layouts:
        plans = {}
        tasks = panels[layout.pair]
        for arm in ARMS:
            start = perf_counter_ns()
            plans[arm] = _plan(arm, layout.edges)
            costs[arm].append(perf_counter_ns() - start)
            _run(plans[arm], arm, weights, tasks[0])
        for index, task in enumerate(tasks):
            primary = {}
            timings = {a: [] for a in ARMS}
            for repeat in range(6):
                for arm in _order(index, repeat):
                    plan = plans[arm]
                    start = perf_counter_ns()
                    result = _run(plan, arm, weights, task)
                    elapsed = perf_counter_ns() - start
                    timings[arm].append(elapsed)
                    if repeat == 0:
                        primary[arm] = result
                    elif max(_delta(result, primary[arm])) > 1e-12:
                        raise ValueError("inconsistent repeated output")
            if index == len(tasks) - 1:
                max_relabel = max(max_relabel, _check_relabel(layout, task, weights, primary))
            errors = {a: _delta(primary[a], primary["compiled"]) for a in ARMS}
            max_exact = max(max_exact, max(errors["min_fill"]))
            records.append((layout, len(task.local), errors, timings))
    if max_exact > 1e-12 or max_relabel > 1e-12:
        raise ValueError("exact or relabel control disagrees")
    summary = {}
    for condition in data.CONDITIONS:
        rows = [r for r in records if r[0].condition == condition]
        summary[condition] = {}
        for depth in (None, 1, 2, 4):
            block = [r for r in rows if depth is None or r[1] == depth]
            summary[condition][str(depth or "all")] = {
                a: _summary([r[2][a] for r in block], [r[3][a] for r in block]) for a in ARMS}
    return dict(domain=data.DOMAIN, development_only=True, topology_ns=topology_ns,
                calibration=calibration, query_input_ns=input_ns,
                setup_ns_by_layout=costs, max_relabel=max_relabel, max_exact=max_exact,
                unique_numeric_inputs=sum(map(len, panels.values())), tasks=len(records),
                passes=6, summary=summary)


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, allow_nan=False))
