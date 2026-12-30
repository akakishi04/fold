"""C368 instrumented full-task producer. Import performs no measurement."""
from __future__ import annotations

import re
import sys
import time

import numpy as np

from . import c364_factor_graph as graph
from . import c364_operator_data as reference
from . import c368_product_contract as c
from . import c368_product_data as data
from . import c368_product_evidence as evidence
from . import c368_product_kernels as kernels


def apply_step(plan, row, q):
    return plan.apply(row, q)


def finalize(q, outer):
    return reference.finalize(q, outer)


def execute_case(case, arm, plan):
    """Advance each arm independently with its own complete prior."""
    c.require(arm in c.active_arms(case["n"]), "registered active arm")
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


def measure(dataset, emit=None):
    """Rotate every active arm through every timing position per case."""
    c.require(kernels.ARMS == c.ARMS, "consistent kernel inventory")
    rows, setups = [], []
    for pos, cell in enumerate(dataset["cells"]):
        plans = {}
        n = cell["n"]
        for arm in data.arm_order(n, pos, 0, 0):
            started = time.perf_counter_ns()
            plan = kernels.compile_plan(arm, n, cell["edges"])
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
            emit("c368_cell_complete", dict(seed=cell["seed"], n=n, family=cell["family"],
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
        emit("c368_dataset_ready", dict(binding=dataset["binding"],
                                        splits=dataset["record"]["splits"], fixture=cfg["fixture"]))
    rows, setups = measure(dataset, emit)
    peak, source = _peak_rss()
    identity = evidence.identity(dataset, head)
    evaluations = dict(schema="fold-c368-evaluations-v1", records=rows, **identity)
    resources = dict(schema="fold-c368-resources-v1", setups=setups, gpu_execution=False,
                     process_peak_rss_bytes=peak, rss_source=source,
                     data_seconds=data_seconds, seconds_through_measurement=time.perf_counter() - started,
                     **identity)
    summary = evidence.analyze(dataset, head, evaluations, resources, replay=False)
    receipt = evidence.save(root, folder, dataset["record"], evaluations, resources, summary, started)
    if emit:
        emit("c368_scientific_summary", summary)
        emit("c368_science_elapsed_seconds", time.perf_counter() - started)
    return receipt


def run(root, folder, head, emit=None):
    c.require(sys.platform == "win32", "native C368 requires Windows")
    return _run(root, folder, head, c.native_configuration(), emit)


def run_fixture(root, folder, head, emit=None):
    return _run(root, folder, head, c.fixture_configuration(), emit)
