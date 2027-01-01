"""V5-B DEV scalar timing. Batched quality results are checked only after timing."""
from __future__ import annotations

from time import perf_counter_ns, thread_time_ns

import numpy as np

from fold_lm.v05_benchmarks import c371_route_contract as contract
from fold_lm.v05_benchmarks import c371_route_experiment as replay
from fold_lm.v05_benchmarks import replay_inputs as inputs


ARMS = ("product", "cutset", "dual", "simple", "learned")
_ROUTED = ARMS[2:]
SAMPLE = 15


def _order(i, repeat):
    offsets = (0, 1, -1, 2, -2)
    return tuple(ARMS[(i+shift) % len(ARMS)] for shift in (offsets[::-1] if repeat else offsets))


def _execute(case, arm, plan, model):
    if arm in ("product", "cutset", "dual"):
        return replay.execute_case(case, arm, plan)
    contract.require("dual" in contract.active_arms(case["n"]) and arm in ("simple", "learned"),
                     "expected a development replay policy")
    proposal = replay._trajectory(case, plan.product)
    reroute = model.learned(case, proposal) if arm == "learned" else model.simple(case, proposal)
    if not isinstance(reroute, (bool, np.bool_)):
        raise ValueError("scalar selector must return a boolean")
    selected = replay.rerun_dual(case, plan.cutset) if reroute else proposal
    return dict(**selected, rerouted=bool(reroute), proposal=proposal)


def _check(traces, flags, count):
    for arm in _ROUTED:
        values = np.asarray(flags[arm])
        if values.dtype != np.bool_ or values.shape != (count,):
            raise ValueError("expected one Boolean per input row")
    for i in range(SAMPLE):
        results = traces[0, i]
        if results != traces[1, i]:
            raise ValueError("repeated scalar run changed")
        product = results["product"].copy()
        exact = results["cutset"].copy()
        if product.pop("rerouted") or exact.pop("rerouted"):
            raise ValueError("control arm replayed")
        for arm in _ROUTED:
            value = results[arm].copy()
            fired = value.pop("rerouted")
            if fired != flags[arm][i]:
                raise ValueError(f"{arm} scalar trigger disagrees with batch decision")
            if value.pop("proposal") != product or value != (exact if fired else product):
                raise ValueError(f"{arm} proposal or selected result changed")


def measure(cell, model, flags):
    """Run the first 15 DEV rows twice with fresh plans per arm and cell.

    The clocks include producing a proposal, the actual choice and any full
    recomputation from the original input. Setup, input unpacking, recording
    and quality checks are separate. Each row summarises one arm invocation.
    """
    count = len(cell["incoming"])
    if cell["stage"] != "DEV" or count < SAMPLE:
        raise ValueError("expected at least 15 DEV cases")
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
                result = _execute(case, arm, plans[arm], model)
                elapsed = perf_counter_ns() - start
                cpu_elapsed = thread_time_ns() - cpu_start
                results[arm] = result
                rows.append(dict(i=i, arm=arm, repeat=repeat, ns=elapsed, cpu_ns=cpu_elapsed,
                                 rerouted=result["rerouted"]))
            traces[repeat, i] = results
    _check(traces, flags, count)
    return rows, setup
