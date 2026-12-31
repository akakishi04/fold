"""C371 integrity, detached scoring, and fresh independent numerical replay.

Saved wall times belong to the original producer. Replaying the numerical
trajectory verifies its identity but cannot reproduce a past wall clock.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import time
from typing import NamedTuple

import numpy as np

from . import c371_route_contract as c
from . import c371_route_data as data
from . import c371_route_metrics as metrics

require = c.require
SUMMARY_SCHEMA = "fold-c371-scientific-summary-v1"
RECEIPT_SCHEMA = "fold-c371-science-receipt-v1"
MANIFEST_SCHEMA = "fold-c371-artifact-manifest-v1"


def identity(dataset, head):
    require(type(head) is str and re.fullmatch(r"[0-9a-f]{40}", head), "scientific source HEAD")
    return dict(invocation_head=head, specification_sha256=c.digest(c.specification()),
                dataset_binding=dataset["binding"], test_fixture=dataset["configuration"]["fixture"])


def _check_envelope(payload, name, fields, ident):
    require(type(payload) is dict and set(payload) == fields | set(ident) | {"schema"}
            and payload["schema"] == f"fold-c371-{name}-v1"
            and c.digest({key: payload[key] for key in ident}) == c.digest(ident),
            "strict " + name + " envelope")


def _numeric(row, depth):
    output = row["outputs"]
    require(type(output) is list and len(output) == depth
            and all(type(item) is list and len(item) == 8 for item in output)
            and type(row["marginal"]) is list and len(row["marginal"]) == 3,
            "complete saved table and query shape")
    values = [value for item in output for value in item] + row["marginal"] + [row["log_z"]]
    require(all(type(x) is float and math.isfinite(x) for x in values)
            and all(0 <= x <= 1 for x in row["marginal"]), "finite float64 trajectory and legal probabilities")
    return np.asarray(values, dtype=np.float64)


def _match(left, right, name):
    difference = float(np.max(np.abs(left - right)))
    require(difference <= c.TOLERANCE, f"{name} maximum absolute difference {difference} exceeds {c.TOLERANCE}")
    return difference


class _Trace(NamedTuple):
    values: np.ndarray
    action: int
    gap: float


_RESULT = {"outputs", "marginal", "log_z", "action", "gap"}
_TIMING = {"case_id", "arm", "repeat", "wall_ns"}
_PROPOSAL = {"routed": "proposal", "dual": "dual_proposal"}


def _close_bits(trace):
    """Preserve each marginal flag, even when another flag already forces a rerun."""
    return tuple(abs(2.0 * float(p) - 1.0) < c.THRESHOLD for p in trace.values[-4:-1])


def _trigger(arm, proposal):
    return proposal.gap < c.THRESHOLD or (arm == "dual" and any(_close_bits(proposal)))


def _trace(case, row):
    values = _numeric(row, case["depth"])
    action, gap = metrics.rank(case, values)
    require(type(row["action"]) is int and row["action"] == action, "reconstructed MAP action")
    saved = row["gap"]
    require(type(saved) is float and 0.0 <= saved <= 1.0 and abs(saved - gap) <= c.TOLERANCE
            and (saved < c.THRESHOLD) == (gap < c.THRESHOLD)
            and (saved < 0.05) == (gap < 0.05), "reconstructed probability gap and bin")
    return _Trace(values, action, saved)


def _read_result(case, arm, row, traces, *, timed):
    fields = _RESULT | {"rerouted"}
    if arm in _PROPOSAL:
        fields.add("proposal")
    if timed:
        fields.update(_TIMING)
    require(type(row) is dict and set(row) == fields, "complete task evidence")
    traces[arm] = _trace(case, row)
    trigger = False
    if arm in _PROPOSAL:
        proposal = row["proposal"]
        require(type(proposal) is dict and set(proposal) == _RESULT, "complete " + arm + " proposal")
        trace = _trace(case, proposal)
        traces[_PROPOSAL[arm]] = trace
        trigger = _trigger(arm, trace)
    require(row["rerouted"] is trigger, "strict proposal-only reroute decision")
    return trigger


def _compare(left, right, name):
    """Numerical slack never permits a changed decision, even near a tie."""
    error = _match(left.values, right.values, name)
    require(abs(left.gap - right.gap) <= c.TOLERANCE, name + " gap difference")
    require(left.action == right.action and (left.gap < c.THRESHOLD) == (right.gap < c.THRESHOLD)
            and (left.gap < 0.05) == (right.gap < 0.05)
            and _close_bits(left) == _close_bits(right)
            and np.array_equal(left.values[-4:-1] >= 0.5, right.values[-4:-1] >= 0.5),
            name + " changed MAP, bit decisions, close flags or gap bin")
    return error


def _check_controls(traces, source):
    """Directly compare independently computed arms in this case and pass."""
    exact = max(_match(trace.values, traces[c.REFERENCE].values, f"{source} exact control {arm}")
                for arm, trace in traces.items() if arm in c.EXACT and arm != c.REFERENCE)
    route = 0.0
    for arm, name in _PROPOSAL.items():
        proposal = traces[name]
        selected = c.REFERENCE if _trigger(arm, proposal) else "product"
        route = max(route,
                    _compare(proposal, traces["product"], f"{source} {name} vs product"),
                    _compare(traces[arm], traces[selected], f"{source} {arm} vs {selected}"))
        if selected == "product":
            # Two comparisons to product alone permit twice the tolerance
            # between the result and the proposal actually retained.
            route = max(route, _compare(traces[arm], proposal, f"{source} {arm} retained proposal"))
    return exact, route


def _count(counters, arm, depth, rerouted):
    counters["tasks"] += 1
    counters[arm] += 1
    counters["local_calls"] += depth
    counters["final_queries"] += 1
    if rerouted:
        prefix = "dual_reroute" if arm == "dual" else "reroute"
        counters[f"{prefix}_{depth}"] += 1
        counters["local_calls"] += depth
        counters["final_queries"] += 1


def _check_work(cfg, observed, phase):
    reroutes = tuple(observed[f"reroute_{d}"] for d in c.DEPTHS)
    dual_reroutes = tuple(observed[f"dual_reroute_{d}"] for d in c.DEPTHS)
    require(observed == c.expected_work(cfg, phase=phase, reroutes=reroutes, dual_reroutes=dual_reroutes),
            "complete aggregate work from ordered " + phase + " records")


def _plans(cell, pos, rows, replay):
    from . import c371_route_experiment as experiment

    n = cell["n"]
    plans, setup = {}, {}
    for arm, row in zip(data.arm_order(n, pos, 0, 0), rows, strict=True):
        require(type(row) is dict and set(row) == {"seed", "n", "family", "arm", "setup_ns", "numeric_bytes"}
                and type(row["seed"]) is int and row["seed"] == cell["seed"]
                and type(row["n"]) is int and row["n"] == n
                and row["family"] == cell["family"] and row["arm"] == arm
                and type(row["setup_ns"]) is int and row["setup_ns"] > 0
                and type(row["numeric_bytes"]) is int and row["numeric_bytes"] >= 0,
                "ordered independent static setup")
        setup[arm] = row["setup_ns"]
        if replay:
            plans[arm] = experiment.compile_plan(arm, n, cell["edges"])
            require(plans[arm].numeric_bytes == row["numeric_bytes"], "reconstructed plan storage")
    return plans, setup


def _errors(values, reference):
    delta = np.abs(values - reference)
    return (float(delta[:-4].max()), float(delta[-1]), float(delta[-4:-1].max()))


def _match_choices(saved, fresh, cases=0):
    """Only regret fields allow absolute slack, summed over their own stratum."""
    require(type(saved) is dict and type(fresh) is dict and saved.keys() == fresh.keys(),
            "choice replay fields")
    cases = saved.get("cases", cases)
    for name, value in saved.items():
        other = fresh[name]
        if type(value) is dict:
            _match_choices(value, other, cases)
        elif name in ("regret_sum", "regret_max", "missed_regret_max", "bit_regret_sum", "bit_regret_max"):
            scale = cases if name.endswith("_sum") else 1
            if name.startswith("bit_"):
                # Three bits, each with absolute loss |2*p_exact - 1|.
                scale *= 6
            require(type(value) is float and type(other) is float
                    and abs(value - other) <= c.TOLERANCE * scale,
                    "choice replay " + name)
        else:
            require(c.canonical_bytes(value) == c.canonical_bytes(other),
                    "choice replay discrete field " + name)


def _check_cell(cell, pos, rows, setups, counters, verifier, replay):
    from . import c371_route_experiment as experiment

    n = cell["n"]
    arms = c.active_arms(n)
    plans, setup = _plans(cell, pos, setups, replay)
    primary, fresh_primary, initial = {}, {}, {}
    reroutes = {str(d): dict(reroutes=0, dual_reroutes=0, bit_only=0, both_flags=0) for d in c.DEPTHS}
    totals = {arm: [0] * len(arms) for arm in arms}
    nonconcentrated = {arm: [0] * len(arms) for arm in arms}
    repeat_error = exact_error = route_error = 0.0
    offset = 0
    for repeat in range(len(arms)):
        for idx, case in enumerate(cell["cases"]):
            current, fresh = {}, {}
            key, depth = case["id"], case["depth"]
            for arm in data.arm_order(n, pos, idx, repeat):
                row = rows[offset]
                offset += 1
                triggered = _read_result(case, arm, row, current, timed=True)
                require(row["case_id"] == key and row["arm"] == arm and
                        type(row["repeat"]) is int and row["repeat"] == repeat,
                        "exact timed task order and identity")
                require(type(row["wall_ns"]) is int and row["wall_ns"] > 0, "positive complete-task timing")
                totals[arm][repeat] += row["wall_ns"]
                if case["template"] in ("pair_cycle", "triple"):
                    nonconcentrated[arm][repeat] += row["wall_ns"]
                _count(counters, arm, depth, triggered)
                if repeat == 0:
                    primary[key, arm] = current[arm].values
                    counted = reroutes[str(depth)]
                    if arm == "routed":
                        counted["reroutes"] += int(triggered)
                    elif arm == "dual":
                        counted["dual_reroutes"] += int(triggered)
                        proposal = current[_PROPOSAL[arm]]
                        if any(_close_bits(proposal)):
                            counted["both_flags" if proposal.gap < c.THRESHOLD else "bit_only"] += 1
                    rebuilt = triggered
                    if replay:
                        result = experiment.execute_case(case, arm, plans[arm])
                        rebuilt = _read_result(case, arm, result, fresh, timed=False)
                        require(rebuilt == triggered, "independent replay changed reroute decision")
                        fresh_primary[key, arm] = fresh[arm].values
                    # Producer predicts first-pass verification work. In replay
                    # the same inventory is counted directly from rebuilt rows.
                    _count(verifier, arm, depth, rebuilt)
            exact, route = _check_controls(current, "producer")
            exact_error = max(exact_error, exact)
            route_error = max(route_error, route)
            if repeat:
                for name, trace in current.items():
                    error = _compare(trace, initial[key][name], "timing repeat " + name)
                    repeat_error = max(repeat_error, error)
                continue
            initial[key] = current
            if replay:
                _check_controls(fresh, "verifier")
                for name, trace in current.items():
                    _compare(trace, fresh[name], "independent replay " + name)
                saved = {arm: current[arm].values for arm in arms}
                rebuilt_values = {arm: fresh[arm].values for arm in arms}
                require(metrics.action_signature(case, saved) == metrics.action_signature(case, rebuilt_values),
                        "choice replay changed a MAP index, bit decision, close flag or gap bin")
    require(offset == len(rows), "complete cell inventory")
    choices = metrics.score_cell(cell, primary)
    for name in ("reroutes", "dual_reroutes", "bit_only", "both_flags"):
        require(choices["all"][name] == sum(row[name] for row in reroutes.values())
                and all(choices["by_depth"][d][name] == row[name] for d, row in reroutes.items()),
                "primary reroute decisions and choice breakdown by depth " + name)
    if replay:
        _match_choices(choices, metrics.score_cell(cell, fresh_primary))
    quality, costs = [], []
    count = len(cell["cases"])
    for arm in arms:
        ident = dict(seed=cell["seed"], n=n, family=cell["family"], arm=arm)
        errors = np.array([_errors(primary[case["id"], arm], primary[case["id"], c.REFERENCE])
                           for case in cell["cases"]])
        require(np.isfinite(errors).all(), "finite absolute errors")
        errors_by_metric = {}
        for column, name in enumerate(("trajectory", "logz", "marginal")):
            errors_by_metric[name + "_p95"] = float(np.quantile(errors[:, column], 0.95, method="linear"))
            errors_by_metric[name + "_max"] = float(errors[:, column].max())
        quality.append(dict(**ident, cases=count, **errors_by_metric))
        mean = sum(totals[arm]) / (count * len(arms))
        costs.append(dict(**ident, setup_ns=setup[arm], total_task_ns_by_pass=totals[arm],
                          nonconcentrated_task_ns_by_pass=nonconcentrated[arm],
                          mean_task_ns=mean, horizon_total_ns=[setup[arm] + h * mean for h in c.HORIZONS]))
    elapsed = sum(setup.values()) + sum(sum(v) for v in totals.values())
    return quality, costs, choices, repeat_error, exact_error, route_error, elapsed


def analyze(dataset, head, evaluations, resources, *, replay):
    cfg = c.validate_configuration(dataset["configuration"])
    ident = identity(dataset, head)
    _check_envelope(evaluations, "evaluations", {"records"}, ident)
    _check_envelope(resources, "resources", {"setups", "gpu_execution", "process_peak_rss_bytes",
                    "rss_source", "data_seconds", "seconds_through_measurement"}, ident)
    windows = "Windows process-lifetime PeakWorkingSetSize"
    require(resources["gpu_execution"] is False and type(resources["process_peak_rss_bytes"]) is int
            and resources["process_peak_rss_bytes"] > 0
            and (resources["rss_source"] == windows or
                 (cfg["fixture"] and resources["rss_source"] == "getrusage process-lifetime ru_maxrss")),
            "process memory evidence")
    for key in ("data_seconds", "seconds_through_measurement"):
        require(type(resources[key]) is float and math.isfinite(resources[key])
                and resources[key] > 0, "positive finite producer interval")

    rows, setups = evaluations["records"], resources["setups"]
    target = c.expected_work(cfg)
    require(type(rows) is list and len(rows) == target["tasks"], "complete timed task inventory")
    require(type(setups) is list and len(setups) == sum(len(c.active_arms(cell["n"]))
            for cell in dataset["cells"]), "complete setup inventory")
    observed = dict.fromkeys(target, 0)
    verifier = dict.fromkeys(target, 0)
    quality, costs, choices = [], [], []
    repeat_error = exact_error = route_error = 0.0
    start = setup_start = elapsed = 0
    for pos, cell in enumerate(dataset["cells"]):
        k = len(c.active_arms(cell["n"]))
        end = start + len(cell["cases"]) * k * k
        scores, timings, decisions, repeat, exact, route, wall_ns = _check_cell(
            cell, pos, rows[start:end], setups[setup_start:setup_start + k], observed, verifier, replay)
        quality.extend(scores)
        costs.extend(timings)
        choices.append(decisions)
        repeat_error = max(repeat_error, repeat)
        exact_error = max(exact_error, exact)
        route_error = max(route_error, route)
        elapsed += wall_ns
        start = end
        setup_start += k
    require(start == len(rows) and setup_start == len(setups), "complete row and setup inventory")
    _check_work(cfg, observed, "producer")
    _check_work(cfg, verifier, "verifier")
    require(elapsed / 1e9 + resources["data_seconds"] <= resources["seconds_through_measurement"] + 1e-9,
            "measured intervals inside producer timing")
    summary = dict(schema=SUMMARY_SCHEMA, experiment_id=c.EXPERIMENT_ID, revision=c.REVISION,
                   stage=c.STAGE, **ident, configuration=cfg, splits=dataset["record"]["splits"],
                   scientific_execution_valid=True, status="DIAGNOSTIC_COMPLETE",
                   work=observed, verifier_work=verifier,
                   reference=c.REFERENCE, quality=quality, costs=costs, choices=choices, resources=resources,
                   cost_horizons_complete_tasks=list(c.HORIZONS), max_repeat_difference=repeat_error,
                   max_exact_control_difference=exact_error, max_route_difference=route_error,
                   replay_absolute_tolerance=c.TOLERANCE,
                   learned_parameters=0, new_training=False, new_population=not cfg["fixture"],
                   learned_structure_formation=False, production_adoption=False,
                   novel_principle_proven=False, gate_f_passed=False)
    require(len(c.canonical_bytes(summary)) <= c.MAX_PUBLIC_SUMMARY_BYTES, "bounded public science summary")
    return summary


def safe_folder(root, folder, *, fresh):
    root, folder = Path(root).absolute(), Path(folder).absolute()
    require(root != folder and folder.is_relative_to(root) and ".." not in folder.parts,
            "canonical science directory inside the repository")
    cursor = folder
    while True:
        require(not cursor.is_symlink() and not (hasattr(cursor, "is_junction") and cursor.is_junction()),
                "unlinked science directory and parents")
        if cursor == root:
            break
        cursor = cursor.parent
    if fresh:
        require(not folder.exists(), "exclusive fresh science directory, no automatic retry")
        folder.mkdir(parents=True)
    else:
        require(folder.is_dir(), "saved science directory required")
        files = list(folder.iterdir())
        require({f.name for f in files} == set(c.science_file_names()) | {"receipt.json"},
                "exact saved output inventory")
        require(all(f.is_file() and not f.is_symlink() and f.stat().st_nlink == 1 for f in files),
                "regular unlinked output files")
        require(sum(f.stat().st_size for f in files) <= c.MAX_SCIENCE_BYTES, "complete science byte cap")
        require(all((folder / name).stat().st_size <= c.MAX_PUBLIC_SUMMARY_BYTES
                    for name in ("summary.json", "receipt.json")), "bounded public summary and receipt")
    return root, folder


def _descriptor(root, path):
    with path.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    return dict(path=path.relative_to(root).as_posix(), bytes=path.stat().st_size,
                sha256=sha, role=path.stem)


def _write(root, path, value):
    raw = c.canonical_bytes(value)
    require(len(raw) <= c.MAX_SCIENCE_BYTES, "bounded individual output")
    with path.open("xb") as stream:
        require(stream.write(raw) == len(raw), "complete science output write")
        stream.flush()
        os.fsync(stream.fileno())
    desc = _descriptor(root, path)
    require(desc["sha256"] == hashlib.sha256(raw).hexdigest(), "science byte identity after writing")
    return desc


def _load(path):
    raw = path.read_bytes()
    value = json.loads(raw)
    require(type(value) is dict and raw == c.canonical_bytes(value), "canonical unambiguous JSON object")
    return value


def _manifest(summary, files):
    return dict(schema=MANIFEST_SCHEMA, experiment_id=c.EXPERIMENT_ID, invocation_head=summary["invocation_head"],
                dataset_binding=summary["dataset_binding"], specification_sha256=summary["specification_sha256"],
                test_fixture=summary["test_fixture"], files=list(files))


def _receipt(summary, files, seconds):
    require(type(seconds) is float and math.isfinite(seconds)
            and seconds >= summary["resources"]["seconds_through_measurement"], "finite science elapsed time")
    return dict(schema=RECEIPT_SCHEMA, experiment_id=c.EXPERIMENT_ID, revision=c.REVISION,
                invocation_head=summary["invocation_head"], specification_sha256=summary["specification_sha256"],
                dataset_binding=summary["dataset_binding"], summary=summary, summary_sha256=c.digest(summary),
                files=files, work=summary["work"], science_seconds=seconds)


def save(root, folder, dataset_record, evaluations, resources, summary, started):
    contents = (dataset_record, evaluations, resources, summary)
    files = [_write(root, folder / name, value)
             for name, value in zip(c.science_file_names()[:-1], contents, strict=True)]
    files.append(_write(root, folder / "artifact-manifest.json", _manifest(summary, files)))
    receipt = _receipt(summary, files, time.perf_counter() - started)
    _write(root, folder / "receipt.json", receipt)
    safe_folder(root, folder, fresh=False)
    return receipt


def _verify(root, folder, head, fixture):
    root, folder = safe_folder(root, folder, fresh=False)
    record = _load(folder / "dataset.json")
    cfg = c.validate_configuration(record.get("configuration"))
    require(cfg["fixture"] is fixture, "native and invented evidence cannot be interchanged")
    dataset = data.build_dataset(cfg)
    require(c.digest(record) == dataset["binding"], "exact regenerated data and split bindings")
    evaluations = _load(folder / "evaluations.json")
    resources = _load(folder / "resources.json")
    summary = analyze(dataset, head, evaluations, resources, replay=True)
    require(c.digest(_load(folder / "summary.json")) == c.digest(summary),
            "saved summary differs from the fresh reconstruction")
    files = [_descriptor(root, folder / name) for name in c.science_file_names()]
    require(c.digest(_load(folder / "artifact-manifest.json")) == c.digest(_manifest(summary, files[:-1])),
            "exact manifest files and hashes")
    receipt = _load(folder / "receipt.json")
    require(c.digest(receipt) == c.digest(_receipt(summary, files, receipt.get("science_seconds"))),
            "exact saved receipt, summary and bytes")
    return summary


def verify_outputs(root, folder, head):
    return _verify(root, folder, head, False)


def verify_fixture_outputs(root, folder, head):
    return _verify(root, folder, head, True)
