"""C366 full-task timing and saved results. Imports perform no experiment."""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import re
import sys
import time

import numpy as np

from fold_lm.v05 import c366_positive_transfer as transfer
from . import c364_factor_graph as graph
from . import c366_structured_operator_contract as c
from . import c366_structured_operator_data as data
from . import c366_structured_operator_evidence as evidence


def compile_plan(arm):
    """Give each seed/arm its own plans, bypassing only the global schedule cache."""
    c.require(arm in c.ARMS, "registered operator")
    schedules = {}
    for motif in c.MOTIFS:
        if arm != "exact" and motif == c.SELECTED:
            continue
        scopes = tuple((v,) for v in graph.INTERNAL) + graph.MOTIFS[motif] + (graph.INCOMING_SCOPE,)
        schedules[motif] = graph._compile_schedule.__wrapped__(graph.INTERNAL, graph.BOUNDARY, scopes)
    tables = None if arm == "exact" else transfer.compile_tables()
    return schedules, tables


def plan_record(plan):
    """Report serialized logical plans and numeric assets separately from RSS."""
    schedules, tables = plan
    encoded = c.canonical_bytes({motif: asdict(schedule) for motif, schedule in schedules.items()})
    table_bytes = b"" if tables is None else np.asarray(tables, dtype="<f8").tobytes(order="C")
    return dict(exact_motifs=list(schedules), canonical_schedule_bytes=len(encoded),
                schedule_sha256=hashlib.sha256(encoded).hexdigest(),
                assignment_map_bytes=len(table_bytes), assignment_map_sha256=hashlib.sha256(table_bytes).hexdigest())


def execute_case(case, arm, plan):
    """Each arm receives only its own last table, with the case's port order."""
    schedules, tables = plan
    motif = case["motif"]
    outputs, previous = [], None
    builds = exact = 0
    for step in range(case["depth"]):
        features = case["features"][step:step + 1].copy()
        if step:
            features[:, graph.INCOMING_SLICE] = graph.permute_boundary_table(
                previous, case["permutations"][step - 1])
        if arm != "exact" and motif == c.SELECTED:
            c.require(tables is not None, "missing owned assignment map")
            previous = transfer.predict(features, arm, tables)
            builds += 1
        else:
            factors = graph.factors_from_features(motif, features)
            previous = graph._execute(schedules[motif], [item.log_values for item in factors], 1)
            exact += 1
        c.require(previous.shape == (1, 8) and previous.dtype == np.float64
                  and np.isfinite(previous).all(), "complete finite float64 boundary")
        outputs.append(previous[0].tolist())
    return dict(outputs=outputs, kernel_builds=builds, exact_calls=exact,
                **data.finalize(previous[0], case["outer"]))


def measure(dataset, emit=None):
    """All three arms run adjacently and occupy each position once per case."""
    rows, setups = [], []
    cfg = dataset["configuration"]
    for seed_index, seed in enumerate(cfg["seeds"]):
        plans = {}
        for arm in data.arm_order(seed_index, 0, 0):
            started = time.perf_counter_ns()
            plan = compile_plan(arm)
            elapsed = time.perf_counter_ns() - started
            plans[arm] = plan
            setups.append(dict(seed=seed, arm=arm, setup_ns=elapsed, storage=plan_record(plan)))
        for repeat in range(c.PASSES):
            for case_index, case in enumerate(dataset["cases"][seed]):
                for arm in data.arm_order(seed_index, case_index, repeat):
                    started = time.perf_counter_ns()
                    result = execute_case(case, arm, plans[arm])
                    elapsed = time.perf_counter_ns() - started
                    rows.append(dict(seed=seed, case_id=case["id"], arm=arm, repeat=repeat,
                                     wall_ns=elapsed, **result))
            if emit:
                emit("c366_pass_complete", dict(seed=seed, repeat=repeat, cumulative_tasks=len(rows)))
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
        emit("c366_dataset_ready", dict(binding=dataset["binding"],
                                        splits=dataset["record"]["splits"], fixture=cfg["fixture"]))
    rows, setups = measure(dataset, emit)
    peak, source = _peak_rss()
    identity = evidence.identity(dataset, head)
    evaluations = dict(schema="fold-c366-evaluations-v1", records=rows, **identity)
    resources = dict(schema="fold-c366-resources-v1", setups=setups, gpu_execution=False,
                     process_peak_rss_bytes=peak, rss_source=source,
                     data_seconds=data_seconds, seconds_through_measurement=time.perf_counter() - started,
                     **identity)
    summary = evidence.analyze(dataset, head, evaluations, resources, replay=False)
    receipt = evidence.save(root, folder, dataset["record"], evaluations, resources, summary, started)
    if emit:
        emit("c366_scientific_summary", summary)
        emit("c366_science_elapsed_seconds", time.perf_counter() - started)
    return receipt


def run(root, folder, head, emit=None):
    c.require(sys.platform == "win32", "native C366 requires Windows")
    return _run(root, folder, head, c.native_configuration(), emit)


def run_fixture(root, folder, head, emit=None):
    return _run(root, folder, head, c.fixture_configuration(), emit)
