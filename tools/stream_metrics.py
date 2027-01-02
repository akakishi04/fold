"""V5-B scorer-only metrics for transfer and delayed response to regime changes."""
from __future__ import annotations

from itertools import pairwise

import numpy as np


def cell_scores(actual, labels, probe):
    """Score sixteen predictions with and without credit for the observation.

    Zero denotes the unperturbed prior. For indirect scoring, the inspected
    address uses this same prior regardless of the policy's tentative answer.
    """
    for flags in (actual, labels):
        if (not isinstance(flags, np.ndarray) or flags.shape != (16,) or flags.dtype != np.int64
                or (flags < 0).any() or (flags > 1).any()):
            raise ValueError("expected sixteen binary int64 flags")
    indirect = actual.copy()
    if probe is not None:
        if type(probe) is not int or not 0 <= probe < 16:
            raise ValueError("invalid probe index")
        if actual[probe] != labels[probe]:
            raise ValueError("prediction did not retain the observed fact")
        indirect[probe] = 0
    right = int((indirect == labels).sum())
    actual_right = int((actual == labels).sum())
    return dict(fixed=int((labels == 0).sum()), right=right, direct=actual_right-right,
                actual_right=actual_right, recovered=int(((labels == 1) & (indirect == 1)).sum()),
                damaged=int(((labels == 0) & (indirect == 1)).sum()), checked=int(probe is not None))


def switches(enabled, desired):
    """Compare pre-feedback states to the hidden regime on each step.

    Each transition after the initial phase starts a new delay interval.
    Censor at the phase length when no state inside the interval is correct.
    """
    for states in (enabled, desired):
        if not isinstance(states, list) or not states or any(type(x) is not bool for x in states):
            raise ValueError("expected a nonempty list of boolean states")
    if len(enabled) != len(desired):
        raise ValueError("state histories must align")
    starts = [i for i, (before, after) in enumerate(pairwise(desired), 1) if before != after]
    delays = []
    for start, end in pairwise(starts+[len(desired)]):
        target = desired[start]
        hit = next((i for i in range(start, end) if enabled[i] == target), end)
        delays.append(dict(start=start, desired=target, length=end-start,
                           delay=hit-start, missed=hit == end))
    return dict(on_errors=sum(on and not want for on, want in zip(enabled, desired)),
                off_errors=sum(want and not on for on, want in zip(enabled, desired)),
                stops=sum(a and not b for a, b in pairwise(enabled)),
                restarts=sum(not a and b for a, b in pairwise(enabled)), delays=delays)
