"""V5-B C371 joint and marginal replay policies. Import performs no measurement."""
from __future__ import annotations

import math
import re
import sys
import time
from typing import NamedTuple

import numpy as np

from . import c364_factor_graph as graph
from . import c364_operator_data as reference
from . import c371_route_contract as c
from . import c371_route_data as data
from . import c371_route_evidence as evidence
from . import c368_product_kernels as kernels


class _RoutedPlan(NamedTuple):
    product: object
    cutset: object

    @property
    def numeric_bytes(self):
        return self.product.numeric_bytes + self.cutset.numeric_bytes


def compile_plan(arm, n, edges):
    """Charge both independent plans at setup, even when no task reroutes."""
    c.require(arm in c.active_arms(n), "registered active arm")
    if arm in ("routed", "dual"):
        return _RoutedPlan(kernels.compile_plan("product", n, edges),
                           kernels.compile_plan("cutset", n, edges))
    return kernels.compile_plan(arm, n, edges)


def apply_step(plan, row, q):
    return plan.apply(row, q)


def finalize(q, outer):
    """Query and rank every completed trajectory inside the task timer."""
    query = reference.finalize(q, outer)
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        joint = q + outer
        # Break ties in log space before softmax can round distinct scores together.
        action = int(np.argmax(joint))
        weights = np.exp(joint - joint[action])
        probabilities = weights / math.fsum(weights)
    gap = float(probabilities[action] - np.partition(probabilities, -2)[-2])
    return dict(**query, action=action, gap=gap)


def _trajectory(case, plan):
    q = case["incoming"].copy()
    outputs = []
    for step, row in enumerate(case["features"]):
        if step:
            q = graph.permute_boundary_table(q[None, :], case["permutations"][step - 1])[0]
        q = apply_step(plan, row, q)
        c.require(q.shape == (8,) and q.dtype == np.float64 and np.isfinite(q).all(),
                  "complete finite float64 boundary")
        outputs.append(q.tolist())
    return dict(outputs=outputs, **finalize(q, case["outer"]))


def rerun_exact(case, plan):
    """Restart from the original incoming table with the routed arm's cutset plan."""
    return _trajectory(case, plan)


def rerun_dual(case, plan):
    """Restart with the dual arm's own plan and count this replay separately."""
    return _trajectory(case, plan)


def execute_case(case, arm, plan):
    c.require(arm in c.active_arms(case["n"]), "registered active arm")
    if arm not in ("routed", "dual"):
        return dict(**_trajectory(case, plan), rerouted=False)
    proposal = _trajectory(case, plan.product)
    rerouted = proposal["gap"] < c.THRESHOLD
    if arm == "dual":
        rerouted = rerouted or any(abs(2.0 * p - 1.0) < c.THRESHOLD for p in proposal["marginal"])
        selected = rerun_dual(case, plan.cutset) if rerouted else proposal
    else:
        selected = rerun_exact(case, plan.cutset) if rerouted else proposal
    return dict(**selected, rerouted=rerouted, proposal=proposal)


def measure(dataset, emit=None):
    """Time each arm once at each position for every case."""
    c.require({"routed", "dual"} <= set(c.ARMS) and set(c.ARMS) - {"routed", "dual"} <= set(kernels.ARMS),
              "consistent kernel inventory")
    rows, setups = [], []
    for pos, cell in enumerate(dataset["cells"]):
        plans = {}
        n = cell["n"]
        for arm in data.arm_order(n, pos, 0, 0):
            started = time.perf_counter_ns()
            plan = compile_plan(arm, n, cell["edges"])
            elapsed = time.perf_counter_ns() - started
            plans[arm] = plan
            setups.append(dict(seed=cell["seed"], n=n, family=cell["family"], arm=arm,
                               setup_ns=elapsed, numeric_bytes=plan.numeric_bytes))
        for repeat in range(len(plans)):
            for index, case in enumerate(cell["cases"]):
                for arm in data.arm_order(n, pos, index, repeat):
                    started = time.perf_counter_ns()
                    result = execute_case(case, arm, plans[arm])
                    elapsed = time.perf_counter_ns() - started
                    rows.append(dict(case_id=case["id"], arm=arm, repeat=repeat, wall_ns=elapsed, **result))
        if emit:
            emit("c371_cell_complete", dict(seed=cell["seed"], n=n, family=cell["family"],
                                            cumulative_tasks=len(rows)))
    return rows, setups


def _peak_rss():
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in (
                    "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                    "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                    "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.argtypes = ()
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        read = ctypes.WinDLL("psapi", use_last_error=True).GetProcessMemoryInfo
        read.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
        read.restype = wintypes.BOOL
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        if not read(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            raise OSError(ctypes.get_last_error(), "GetProcessMemoryInfo")
        return int(counters.PeakWorkingSetSize), "Windows process-lifetime PeakWorkingSetSize"
    import resource
    value = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return value * (1 if sys.platform == "darwin" else 1024), "getrusage process-lifetime ru_maxrss"


def _run(root, folder, head, config, emit):
    started = time.perf_counter()
    c.require(type(head) is str and re.fullmatch(r"[0-9a-f]{40}", head), "full scientific source HEAD")
    c.require(emit is None or callable(emit), "registered progress callback")
    cfg = c.validate_configuration(config)
    root, folder = evidence.safe_folder(root, folder, fresh=True)
    before = time.perf_counter()
    dataset = data.build_dataset(cfg)
    data_seconds = time.perf_counter() - before
    if emit:
        emit("c371_dataset_ready", dict(binding=dataset["binding"],
                                        splits=dataset["record"]["splits"], fixture=cfg["fixture"]))
    rows, setups = measure(dataset, emit)
    peak, source = _peak_rss()
    identity = evidence.identity(dataset, head)
    evaluations = dict(schema="fold-c371-evaluations-v1", records=rows, **identity)
    resources = dict(schema="fold-c371-resources-v1", setups=setups, gpu_execution=False,
                     process_peak_rss_bytes=peak, rss_source=source,
                     data_seconds=data_seconds, seconds_through_measurement=time.perf_counter() - started,
                     **identity)
    summary = evidence.analyze(dataset, head, evaluations, resources, replay=False)
    receipt = evidence.save(root, folder, dataset["record"], evaluations, resources, summary, started)
    if emit:
        emit("c371_scientific_summary", summary)
        emit("c371_science_elapsed_seconds", time.perf_counter() - started)
    return receipt


def run(root, folder, head, emit=None):
    c.require(sys.platform == "win32", "native C371 requires Windows")
    return _run(root, folder, head, c.native_configuration(), emit)


def run_fixture(root, folder, head, emit=None):
    return _run(root, folder, head, c.fixture_configuration(), emit)
