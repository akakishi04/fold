"""V5-B development only. Run explicitly with python -m tools.split_scale_development.

See docs/split-scale-design.md. Reuse the existing own-trajectory evaluator,
exact controls and error definitions. No formal data, publication or gate.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from time import perf_counter_ns as clock

import numpy as np

from fold_lm.v05_benchmarks import split_scale_tasks as data
from fold_lm.v05_benchmarks import topology_tasks as topology
from . import topology_transfer_development as dev


ARMS = ("compiled", "min_fill", "unit", "zero", "half", "pooled",
        "projected", "scale", "contrast", "joint")
METRICS = ("trajectory", "log_z", "marginal")
TOL = 1e-12
UNIT = dev.Correction(0., 1., 1.)


class CyclePlan(dev.Approximation):
    """Supply the zero-field cycle term from the actual graph, including after relabeling."""

    def terms(self, local):
        base, terms = super().terms(local)
        h = self._hidden
        indices = [h.features[i] for i in h.cycle_edges]
        cycle = np.log1p(np.tanh(np.asarray(local, dtype=np.float64)[indices]).prod())
        return base, terms, cycle


class ZeroField:
    def apply(self, base, terms, cycle):
        return UNIT.apply(base, terms) + (cycle - terms[..., 1].mean())


@dataclass(frozen=True, slots=True)
class Split:
    """Gains are changes from unit. None keeps the corresponding component fixed."""

    scale: tuple[float, float] | None = None
    contrast: tuple[float, float] | None = None

    def __post_init__(self):
        for gains in (self.scale, self.contrast):
            if gains is not None and (len(gains) != 2 or not np.isfinite(gains).all()):
                raise ValueError("expected two finite gains")

    def apply(self, base, terms):
        result = UNIT.apply(base, terms)
        if self.scale is not None:
            a, b = self.scale
            result += a * terms[..., 0].mean() + b * terms[..., 1].mean()
        if self.contrast is not None:
            a, b = self.contrast
            relative = a * terms[..., 0] + b * terms[..., 1]
            result += relative - relative.mean()
        return result


def estimate(x, d, mode):
    """Use one table per row, averaging over its boundary and input axes only."""
    if x.shape != d.shape + (2,) or d.ndim != 3 or d.shape[1:] != (8, 8):
        raise ValueError("expected a batch of 8 by 8 tables and two features")
    if not np.isfinite(x).all() or not np.isfinite(d).all():
        raise ValueError("nonfinite fit data")
    if mode == "scale":
        x, d = x.mean(axis=(1, 2)), d.mean(axis=(1, 2))
    elif mode == "contrast":
        x = x - x.mean(axis=(1, 2), keepdims=True)
        d = d - d.mean(axis=(1, 2), keepdims=True)
    elif mode != "pooled":
        raise ValueError("unknown fit")
    return dev._solve(x.reshape(-1, 2), d.ravel())


def fit(layouts):
    start = clock()
    training = [layout for layout in layouts if layout.condition == "coefficients"]
    if len(training) != 5 or {layout.pair for layout in training} != set(range(5)):
        raise ValueError("expected the five training graphs once each")
    samples = [(dev.CompiledExact(g.edges), dev.Approximation(g.edges), data.fitting_rows(g))
               for g in training]
    ready = clock()
    teacher = np.stack([exact.log_kernel(row) for exact, _, rows in samples for row in rows])
    taught = clock()
    tables = [plan.terms(row) for _, plan, rows in samples for row in rows]
    base, x = (np.stack(column) for column in zip(*tables, strict=True))
    d = teacher - UNIT.apply(base, x)
    built = clock()
    gains, solve_ns = {}, {}
    for name in ("pooled", "scale", "contrast"):
        then = clock()
        gains[name] = estimate(x, d, name)
        solve_ns[name] = clock() - then
    w, s, r = (gains[k] for k in ("pooled", "scale", "contrast"))
    weights = dict(unit=UNIT, zero=ZeroField(), half=Split(scale=(0., .5)),
                   pooled=dev.Correction(0., 1. + w[0], 1. + w[1]),
                   projected=Split(scale=w), scale=Split(scale=s),
                   contrast=Split(contrast=r), joint=Split(scale=s, contrast=r))
    return weights, dict(teacher_rows=len(teacher), teacher_bytes=teacher.nbytes,
                         setup_and_input_ns=ready-start, teacher_ns=taught-ready,
                         feature_ns=built-taught, solve_ns=solve_ns, gains_from_unit=gains)


def plan(arm, edges):
    if arm not in ARMS:
        raise ValueError("unknown method")
    factory = {"compiled": dev.CompiledExact, "min_fill": dev.MinFill,
               "zero": CyclePlan}.get(arm, dev.Approximation)
    return factory(edges)


def order(index, repeat):
    # Even-order balanced Latin square. Offsets traverse each nonzero step once.
    return tuple(ARMS[(index + repeat + i) % len(ARMS)]
                 for i in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5))


def check_controls(results):
    diff = max(dev._delta(results["min_fill"], results["compiled"]))
    # The joint method changes contrast, so its reference here is contrast alone.
    pairs = [(k, "unit") for k in ("zero", "half", "projected", "scale")]
    pairs.append(("joint", "contrast"))
    drift = max(float(np.max(abs(results[k][2] - results[ref][2]))) for k, ref in pairs)
    if not (diff <= TOL and drift <= TOL):
        raise ValueError("exact or common-scale invariant failed")
    return diff, drift


def _evaluate(layout, tasks, weights, setup):
    plans = {}
    for arm in ARMS:
        then = clock()
        plans[arm] = plan(arm, layout.edges)
        setup[arm].append(clock() - then)
        dev._run(plans[arm], arm, weights, tasks[0])
    for index, task in enumerate(tasks):
        times = {arm: [] for arm in ARMS}
        results = {}
        for repeat in range(len(ARMS)):
            for arm in order(index, repeat):
                current = plans[arm]
                then = clock()
                out = dev._run(current, arm, weights, task)
                times[arm].append(clock() - then)
                if repeat == 0:
                    results[arm] = out
                elif max(dev._delta(out, results[arm])) > TOL:
                    raise ValueError("inconsistent repeated output")
        exact, drift = check_controls(results)
        change = 0.
        if index == len(tasks) - 1:
            edges, rows = topology.relabel(layout.edges, task.local, (5, 7, 4, 3, 6))
            other = topology.Query(task.key, rows, task.incoming, task.orders, task.exterior)
            for arm in ARMS:
                out = dev._run(plan(arm, edges), arm, weights, other)
                change = max(change, *dev._delta(out, results[arm]))
            if change > TOL:
                raise ValueError("hidden relabeling changed results")
        errors = {arm: dev._delta(results[arm], results["compiled"]) for arm in ARMS}
        yield layout.condition, len(task.local), errors, times, exact, drift, change


def paired(actual, baseline):
    delta = actual - baseline
    if delta.ndim != 2 or delta.shape[1] != 3 or not np.isfinite(delta).all():
        raise ValueError("invalid paired errors")
    return {key: dict(improved=int((col < -TOL).sum()), worse=int((col > TOL).sum()),
                      tied=int((abs(col) <= TOL).sum()))
            for key, col in zip(METRICS, delta.T, strict=True)}


def summarize(records):
    errors = {arm: np.array([row[2][arm] for row in records]) for arm in ARMS}
    result = {}
    for arm in ARMS:
        stats = dev._summary(errors[arm], [row[3][arm] for row in records])
        stats["vs"] = {ref: paired(errors[arm], errors[ref])
                       for ref in ("unit", "zero", "half", "projected") if arm != ref}
        result[arm] = stats
    return result


def measure():
    start = clock()
    layouts = data.layouts()
    topology_ns = clock() - start
    weights, calibration = fit(layouts)
    then = clock()
    panels = {i: tuple(data.queries_for_pair(i)) for i in range(5)}
    input_ns = clock() - then
    setup = {arm: [] for arm in ARMS}
    records = [row for layout in layouts
               for row in _evaluate(layout, panels[layout.pair], weights, setup)]
    summary = {}
    for condition in ("all", *topology.CONDITIONS):
        rows = [row for row in records if condition == "all" or row[0] == condition]
        summary[condition] = {}
        for depth in (None, 1, 2, 4):
            block = [row for row in rows if depth is None or row[1] == depth]
            summary[condition][str(depth or "all")] = summarize(block)
    return dict(development_only=True, domain=data.DOMAIN, topology_ns=topology_ns,
                calibration=calibration, query_input_ns=input_ns, setup_ns_by_layout=setup,
                unique_numeric_inputs=sum(map(len, panels.values())), tasks=len(records),
                passes=len(ARMS), max_exact=max(row[4] for row in records),
                max_marginal_change=max(row[5] for row in records),
                max_relabel=max(row[6] for row in records), summary=summary,
                measurement_and_summary_ns=clock() - start)


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, allow_nan=False))
