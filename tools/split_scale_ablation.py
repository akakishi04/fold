"""Post-hoc quality diagnostic on two exposed V5-B developer grids.

Run as python -m tools.split_scale_ablation. No timing or gate. Estimate the
two centered gains only on the new training rows, once. Reuse them unchanged
on both grids, including the older four-cycle probes.
"""
from __future__ import annotations

from dataclasses import dataclass
import json

import numpy as np

from . import split_scale_development as study
from . import topology_transfer_development as dev


@dataclass(frozen=True, slots=True)
class Anchored:
    """Keep the mean of B+P+z, where z is the zero-field cycle correction.

    The pair parameter is the change from unit gain. The loop parameter
    is the gain itself, so (0, 0) removes all state dependence of the loop.
    """

    pair_change: float
    loop_gain: float

    def apply(self, base, terms, z):
        pair, loop = terms[..., 0], terms[..., 1]
        correction = self.pair_change * pair + self.loop_gain * loop
        return base + pair + z + (correction - correction.mean())


def variants(contrast):
    a, b = contrast.contrast
    return dict(zero=study.ZeroField(), flat=Anchored(0., 0.),
                pair_only=Anchored(a, 0.), cycle_only=Anchored(0., 1. + b),
                hybrid=Anchored(a, 1. + b))


def _summarize(rows):
    errors = {arm: np.array([row[2][arm] for row in rows]) for arm in rows[0][2]}
    return {arm: dict(tasks=len(rows), mean=dict(zip(study.METRICS, x.mean(axis=0).tolist())),
                      maximum=dict(zip(study.METRICS, x.max(axis=0).tolist())),
                      vs={k: study.paired(x, errors[k]) for k in ("unit", "zero", "flat")
                          if k != arm})
            for arm, x in errors.items()}


def evaluate(source, layouts, contrast):
    weights = variants(contrast)
    panels = {i: tuple(source.queries_for_pair(i)) for i in range(5)}
    records = []
    worst = drift = 0.
    for graph in layouts:
        plan = study.CyclePlan(graph.edges)
        base = dev.Approximation(graph.edges)
        exact = dev.CompiledExact(graph.edges)
        control = dev.MinFill(graph.edges)
        for task in panels[graph.pair]:
            target = dev._run(exact, "compiled", {}, task)
            other = dev._run(control, "min_fill", {}, task)
            worst = max(worst, *dev._delta(target, other))
            unit = dev._run(base, "unit", {"unit": study.UNIT}, task)
            relative = dev._run(base, "contrast", {"contrast": contrast}, task)
            outputs = {k: dev._run(plan, k, weights, task) for k in weights}
            drift = max(drift, dev._delta(outputs["zero"], unit)[2],
                        dev._delta(outputs["hybrid"], relative)[2])
            errors = {k: dev._delta(v, target) for k, v in dict(unit=unit, **outputs).items()}
            records.append((graph.condition, task.key.split("/")[2], errors))
    if max(worst, drift) > study.TOL:
        raise ValueError("exact controls or common-shift identities disagree")
    return dict(domain=source.DOMAIN, max_exact=worst, max_marginal_change=drift,
                overall=_summarize(records),
                by_condition={k: _summarize([r for r in records if r[0] == k])
                              for k in study.topology.CONDITIONS},
                by_exterior={k: _summarize([r for r in records if r[1] == k])
                             for k in sorted({row[1] for row in records})})


def diagnose():
    layouts = study.data.layouts()
    weights, _ = study.fit(layouts)
    contrast = weights["contrast"]
    return dict(post_hoc=True, development_only=True, fit_domain=study.data.DOMAIN,
                split=evaluate(study.data, layouts, contrast),
                previous=evaluate(study.topology, study.topology.layouts(), contrast))


if __name__ == "__main__":
    print(json.dumps(diagnose(), indent=2, allow_nan=False))
