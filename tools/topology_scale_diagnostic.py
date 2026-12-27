"""Post-hoc scale diagnostic for the already exposed topology development grid.

This follows inspection of the six-arm probe. There is no timing or new test
population. Run explicitly with python -m tools.topology_scale_diagnostic.
"""
from __future__ import annotations

from dataclasses import dataclass
import json

import numpy as np

from . import topology_transfer_development as dev


@dataclass(frozen=True, slots=True)
class CommonShift:
    """Keep fixed relative log weights. Only the mean fitted change survives."""

    fitted: dev.Correction

    def apply(self, base, terms):
        fixed = dev.Correction(0., 1., 1.).apply(base, terms)
        delta = self.fitted.apply(base, terms) - fixed
        return fixed + float(np.mean(delta))


def diagnose():
    layouts = dev.data.layouts()
    weights, _ = dev.fit(layouts)
    weights["common"] = CommonShift(weights["separate"])
    records = {condition: [] for condition in dev.data.CONDITIONS}
    worst = 0.
    for layout in layouts:
        exact = dev.CompiledExact(layout.edges)
        plan = dev.Approximation(layout.edges)
        for task in dev.data.queries_for_pair(layout.pair):
            fixed = dev._run(plan, "unit", weights, task)
            shifted = dev._run(plan, "common", weights, task)
            difference = float(np.abs(shifted[2] - fixed[2]).max())
            if not np.isfinite(difference) or difference > 1e-12:
                raise ValueError("scalar shift changed marginal probabilities")
            worst = max(worst, difference)
            target = dev._run(exact, "compiled", weights, task)[1]
            records[layout.condition].append((abs(fixed[1] - target), abs(shifted[1] - target)))
    summary = {}
    for group, pairs in records.items():
        fixed, shifted = np.array(pairs).T
        summary[group] = dict(tasks=len(pairs), fixed_mean=float(fixed.mean()),
                              common_mean=float(shifted.mean()), fixed_max=float(fixed.max()),
                              common_max=float(shifted.max()), improved=int(sum(shifted < fixed)),
                              worse=int(sum(shifted > fixed)), tied=int(sum(shifted == fixed)))
    return dict(domain=dev.data.DOMAIN, post_hoc=True, max_marginal_change=worst,
                absolute_log_z=summary)


if __name__ == "__main__":
    print(json.dumps(diagnose(), indent=2, allow_nan=False))
