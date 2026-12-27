"""Invented V5-B cases for development only. No experiment or native data access.

Run from the checkout with python -m tools.positive_transfer_development.
The output describes this process and host only. There is no scientific gate.
"""
from __future__ import annotations

from itertools import product
import json
import platform
from time import perf_counter_ns

import numpy as np

from fold_lm.v05_benchmarks import c364_factor_graph as graph
from fold_lm.v05_benchmarks import c364_operator_data as queries
from fold_lm.v05_benchmarks.positive_transfer_reference import PositiveTransferReference


DOMAIN = "invented-positive-transfer-control-v1"
ARMS = (("min_fill", "exact"), ("min_fill", "cluster1"),
        ("compiled", "exact"), ("compiled", "cluster1"))


def cases():
    """A disjoint development grid. No C366 seeds, files or native generator."""
    for motif, depth, template, index in product(
            graph.MOTIFS, (1, 2, 4), ("pair_cycle", "triple", "concentrated"), range(16)):
        key = f"{DOMAIN}/{motif}/{depth}/{template}/{index}"
        x = graph.generate_features(key, 1941, depth, motif)
        outer = queries.outer_log_factor(DOMAIN, "invented", key, template, index)
        orders = [queries.PORT_PERMUTATIONS[(index + i) % 6] for i in range(depth - 1)]
        yield motif, x[:, :26].copy(), x[0, 26:].copy(), orders, outer


def order(index, repeat):
    """Rotate a four-arm balanced order so every arm occupies each slot."""
    return tuple((i + index + repeat) % 4 for i in (0, 1, 3, 2))


def measure():
    tasks = list(cases())
    plans, setup_ns = [], []
    for exact, ring in ARMS:
        start = perf_counter_ns()
        plan = PositiveTransferReference(exact=exact, ring=ring)
        setup_ns.append(perf_counter_ns() - start)
        plans.append(plan)
    for plan in plans:
        for task in tasks:
            plan.run(*task)
    timings = np.empty((4, len(tasks), 4), dtype=np.int64)
    worst = 0.0
    for repeat in range(4):
        for index, task in enumerate(tasks):
            results = [None] * 4
            for arm in order(index, repeat):
                plan = plans[arm]
                start = perf_counter_ns()
                result = plan.run(*task)
                timings[repeat, index, arm] = perf_counter_ns() - start
                results[arm] = result
            # Compare like policies only, outside the timing window.
            for a, b in ((0, 2), (1, 3)):
                left, right = results[a], results[b]
                worst = max(worst, abs(left.log_z - right.log_z),
                            float(np.max(np.abs(np.subtract(left.marginal, right.marginal)))),
                            float(np.max(np.abs(np.subtract(left.outputs, right.outputs)))))
    if not np.isfinite(worst) or worst > 1e-12:
        raise ValueError("exact controls disagree")
    ring = np.array([task[0] == "ring_chords" for task in tasks])
    rows = []
    for arm, (exact, policy) in enumerate(ARMS):
        values = timings[:, :, arm] / 1000.0
        rows.append(dict(exact=exact, ring=policy, setup_ns=setup_ns[arm],
                         sign_bytes=plans[arm].sign_bytes, mixed_us=float(values.mean()),
                         ring_us=float(values[:, ring].mean()),
                         mixed_pass_us=values.mean(axis=1).tolist(),
                         ring_pass_us=values[:, ring].mean(axis=1).tolist()))
    return dict(domain=DOMAIN, system=platform.system(), python=platform.python_version(),
                numpy=np.__version__, cases=len(tasks), ring_cases=int(ring.sum()),
                passes=4, max_abs_difference=worst, arms=rows)


if __name__ == "__main__":
    print(json.dumps(measure(), allow_nan=False, indent=2))
