"""V5-B DEV timing. No arm can see a precomputed decision or another arm's proposal."""
from __future__ import annotations

from time import perf_counter_ns, thread_time_ns

import numpy as np

from fold_lm.v05_benchmarks import c371_route_contract as contract
from fold_lm.v05_benchmarks import c371_route_experiment as replay
from fold_lm.v05_benchmarks import replay_inputs as inputs
from fold_lm.v05_benchmarks import replay_suffix, replay_value
from fold_lm.v05_benchmarks.split_replay import ESCALATE


ARMS = ("product", "cutset", "dual", "simple", "learned", "flat", "split", "suffix", "cascade")
SAMPLE = 18
_ROUTED = ARMS[2:]
_PARTIAL = ("suffix", "cascade")


def _order(i, repeat):
    offsets = (0, 1, -1, 2, -2, 3, -3, 4, -4)
    return tuple(ARMS[(i+shift) % len(ARMS)] for shift in (offsets[::-1] if repeat else offsets))


def _execute(case, arm, plan, policy):
    """Return the result, optional last-step repair and full restart indicator."""
    if arm in ("product", "cutset", "dual"):
        result = replay.execute_case(case, arm, plan)
        return result, None, result["rerouted"]
    contract.require("dual" in contract.active_arms(case["n"]) and arm in _ROUTED,
                     "expected a development replay policy")
    proposal = replay._trajectory(case, plan.product)
    partial = arm in _PARTIAL
    if partial:
        fired = replay_value._minimum(proposal) < contract.THRESHOLD
    else:
        fired = getattr(policy, arm)(case, proposal)
        if not isinstance(fired, (bool, np.bool_)):
            raise ValueError("expected a scalar Boolean selector")
    patch = None
    full = False
    chosen = proposal
    if fired:
        if partial:
            patch = replay_suffix.scalar(case, proposal, plan.cutset)
            chosen = patch
        if not partial or (arm == "cascade" and replay_value._minimum(patch) < ESCALATE):
            full = True
            chosen = replay.rerun_dual(case, plan.cutset)
    return dict(**chosen, rerouted=bool(fired), proposal=proposal), patch, full


def _check(traces, flags, count):
    for key in (*_ROUTED, "escalate"):
        values = np.asarray(flags[key])
        if values.dtype != np.bool_ or values.shape != (count,):
            raise ValueError("expected one Boolean per input row")
    for i in range(SAMPLE):
        results = traces[0, i]
        if results != traces[1, i]:
            raise ValueError("repeated scalar run changed")
        product = results["product"][0].copy()
        exact = results["cutset"][0].copy()
        if product.pop("rerouted") or exact.pop("rerouted"):
            raise ValueError("control arm replayed")
        suffix = results["suffix"][1]
        if flags["dual"][i]:
            if suffix is None or suffix["outputs"][:-1] != product["outputs"][:-1]:
                raise ValueError("suffix lost the approximate prefix")
        elif suffix is not None:
            raise ValueError("unexpected suffix repair")
        for arm in _ROUTED:
            raw, patch, full = results[arm]
            value = raw.copy()
            fired = value.pop("rerouted")
            if fired != flags[arm][i]:
                raise ValueError(f"{arm} scalar trigger disagrees with batch decision")
            if arm in _PARTIAL:
                if fired != flags["dual"][i] or patch != suffix:
                    raise ValueError("last-step repairs differ")
                if full != (arm == "cascade" and flags["escalate"][i]):
                    raise ValueError("scalar escalation disagrees with batch decision")
            elif full != fired or patch is not None:
                raise ValueError("incorrect full replay")
            expected = exact if full else suffix if fired else product
            if value.pop("proposal") != product or value != expected:
                raise ValueError(f"{arm} proposal or selected result changed")


def measure(cell, policy, flags):
    """Time two counterbalanced passes on the first 18 DEV queries.

    The clocks include every proposal, routing decision, terminal repair
    and restart. Setup, case extraction, accounting and checks are separate.
    Steps count cutset stages added after a product trajectory.
    """
    count = len(cell["incoming"])
    if cell["stage"] != "DEV" or count < SAMPLE or cell["depth"] < 2:
        raise ValueError("expected at least 18 DEV cases of depth >= 2")
    setup, plans = [], {}
    for arm in _order(cell["wiring_id"] + cell["n"], 0):
        kind = "dual" if arm in _ROUTED else arm
        start = perf_counter_ns()
        plan = replay.compile_plan(kind, cell["n"], cell["edges"])
        elapsed = perf_counter_ns() - start
        plans[arm] = plan
        setup.append(dict(arm=arm, ns=elapsed, numeric_bytes=plan.numeric_bytes))

    rows, traces = [], {}
    for repeat in range(2):
        for i in range(SAMPLE):
            case = inputs.case(cell, i)
            results = {}
            for arm in _order(i, repeat):
                cpu_start = thread_time_ns()
                start = perf_counter_ns()
                trace = _execute(case, arm, plans[arm], policy)
                elapsed = perf_counter_ns() - start
                cpu_elapsed = thread_time_ns() - cpu_start
                results[arm] = trace
                result, patch, full = trace
                steps = int(patch is not None) + int(full) * cell["depth"]
                rows.append(dict(i=i, arm=arm, repeat=repeat, ns=elapsed, cpu_ns=cpu_elapsed,
                                 rerouted=result["rerouted"], full=full, steps=steps))
            traces[repeat, i] = results
    _check(traces, flags, count)
    return rows, setup
