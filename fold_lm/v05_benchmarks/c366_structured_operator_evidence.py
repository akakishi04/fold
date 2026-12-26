"""C366 integrity, detached scoring, and fresh independent numerical replay.

Saved wall times belong to the original producer. Replaying the numerical
trajectory verifies its identity but cannot reproduce a past wall clock.
"""
from __future__ import annotations

from collections import defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import re
import time

import numpy as np

from . import c364_factor_graph as graph
from . import c366_structured_operator_contract as c
from . import c366_structured_operator_data as data

require = c.require
SUMMARY_SCHEMA = "fold-c366-scientific-summary-v1"
RECEIPT_SCHEMA = "fold-c366-science-receipt-v1"
MANIFEST_SCHEMA = "fold-c366-artifact-manifest-v1"


def identity(dataset, head):
    require(type(head) is str and re.fullmatch(r"[0-9a-f]{40}", head), "scientific source HEAD")
    return dict(invocation_head=head, specification_sha256=c.digest(c.specification()),
                dataset_binding=dataset["binding"], test_fixture=dataset["configuration"]["fixture"])


def _check_envelope(payload, name, fields, ident):
    require(type(payload) is dict and set(payload) == fields | set(ident) | {"schema"}
            and payload["schema"] == f"fold-c366-{name}-v1"
            and c.digest({key: payload[key] for key in ident}) == c.digest(ident),
            "strict " + name + " envelope")


def _plans(resources, cfg, replay):
    from . import c366_structured_operator_experiment as experiment

    order = [(seed, arm) for pos, seed in enumerate(cfg["seeds"]) for arm in data.arm_order(pos, 0, 0)]
    rows = resources["setups"]
    require(type(rows) is list and len(rows) == len(order), "complete setup inventory")
    plans, times = {}, {}
    for row, (seed, arm) in zip(rows, order):
        require(type(row) is dict and set(row) == {"seed", "arm", "setup_ns", "storage"}
                and type(row["seed"]) is int and row["seed"] == seed and row["arm"] == arm
                and type(row["setup_ns"]) is int and row["setup_ns"] > 0, "ordered independent static setup")
        times[seed, arm] = row["setup_ns"]
        if replay:
            plan = experiment.compile_plan(arm)
            require(c.digest(row["storage"]) == c.digest(experiment.plan_record(plan)),
                    "reconstructed static plan and signed assignment map")
            plans[seed, arm] = plan
    return plans, times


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
    require(difference <= c.TOLERANCE, name + " differs from the primary numerical trajectory")
    return difference


def _check_tasks(dataset, rows, plans, replay):
    from . import c366_structured_operator_experiment as experiment

    cfg = dataset["configuration"]
    target = c.expected_work(cfg)
    require(type(rows) is list and len(rows) == target["tasks"], "complete timed task inventory")
    fields = {"seed", "case_id", "arm", "repeat", "wall_ns", "outputs", "marginal",
              "log_z", "exact_calls", "kernel_builds"}
    times, primary = defaultdict(list), {}
    counters = dict.fromkeys(target, 0)
    repeat_error, offset, wall_ns = 0.0, 0, 0
    for pos, seed in enumerate(cfg["seeds"]):
        for repeat in range(c.PASSES):
            for idx, case in enumerate(dataset["cases"][seed]):
                key = case["id"]
                for arm in data.arm_order(pos, idx, repeat):
                    row = rows[offset]
                    offset += 1
                    require(type(row) is dict and set(row) == fields and type(row["seed"]) is int
                            and row["seed"] == seed and row["arm"] == arm and row["case_id"] == key
                            and type(row["repeat"]) is int and row["repeat"] == repeat,
                            "exact timed task order and identity")
                    elapsed = row["wall_ns"]
                    require(type(elapsed) is int and elapsed > 0, "positive complete-task wall time")
                    wall_ns += elapsed
                    if case["split"] == "TEST":
                        times[seed, arm, repeat].append(elapsed)
                    depth = case["depth"]
                    builds = depth if case["motif"] == c.SELECTED and arm != "exact" else 0
                    require(type(row["kernel_builds"]) is int and row["kernel_builds"] == builds
                            and type(row["exact_calls"]) is int and row["exact_calls"] == depth - builds,
                            "every selected call builds a fresh kernel with explicit exact dispatch elsewhere")
                    counters["tasks"] += 1
                    counters["final_queries"] += 1
                    counters["local_calls"] += depth
                    counters["exact_calls"] += depth - builds
                    counters["kernel_builds"] += builds
                    if builds:
                        counters[arm + "_builds"] += builds
                    numbers = _numeric(row, depth)
                    if repeat == 0:
                        primary[key, arm] = numbers
                        if replay:
                            regenerated = experiment.execute_case(case, arm, plans[seed, arm])
                            require(regenerated["exact_calls"] == depth - builds
                                    and regenerated["kernel_builds"] == builds, "replay dispatch")
                            _match(numbers, _numeric(regenerated, depth), "independent replay")
                    else:
                        error = _match(numbers, primary[key, arm], "timing repeat")
                        repeat_error = max(repeat_error, error)
    require(offset == len(rows), "exhausted registered evaluation records")
    return primary, times, counters, repeat_error, wall_ns


def _quality(dataset, primary, counters):
    """Compare final queries to exact rollouts and every local call on its own prior."""
    groups = defaultdict(lambda: ([], [], []))
    controls = 0
    for seed, cases in dataset["cases"].items():
        for case in cases:
            key, depth = case["id"], case["depth"]
            reference = primary[key, "exact"]
            for arm in c.CANDIDATES:
                values = primary[key, arm]
                if case["motif"] != c.SELECTED:
                    _match(values, reference, "unchanged exact-dispatch control")
                    controls += 1
                    continue
                group = seed, arm, case["split"], case["template"], depth
                probability, logz, local = groups[group]
                probability.append(float(np.max(np.abs(values[-4:-1] - reference[-4:-1]))))
                logz.append(abs(float(values[-1] - reference[-1])))
                outputs = values[:-4].reshape(depth, 8)
                for step in range(depth):
                    features = case["features"][step:step + 1].copy()
                    if step:
                        features[:, graph.INCOMING_SLICE] = graph.permute_boundary_table(
                            outputs[step - 1:step], case["permutations"][step - 1])
                    oracle = graph.exact_log_boundary(case["motif"], features)[0]
                    counters["conditional_oracle_calls"] += 1
                    local.append(float(np.max(np.abs(outputs[step] - oracle))))
    gates = c.gates()
    rows = []
    for (seed, arm, split, template, depth), (p, z, local) in sorted(groups.items()):
        expected = dataset["configuration"]["cases_per_template" if split == "TEST" else "retention_count"]
        require(len(p) == len(z) == expected and len(local) == expected * depth, "complete quality cell")
        metric = dict(seed=seed, arm=arm, split=split, template=template, depth=depth,
                      cases=len(p), kernel_builds=len(local), eligible_coverage=1.0,
                      probability_error_mean=float(np.mean(p)),
                      probability_error_p95=float(np.quantile(p, 0.95)), probability_error_max=max(p),
                      logz_error_p95=float(np.quantile(z, 0.95)), logz_error_max=max(z),
                      local_logfactor_error_p95=float(np.quantile(local, 0.95)),
                      local_logfactor_error_max=max(local))
        metric["quality_gate"] = (
            metric["probability_error_mean"] <= gates["probability_mean_max"]
            and metric["probability_error_p95"] <= gates["probability_p95_max"]
            and metric["probability_error_max"] <= gates["probability_max"]
            and metric["logz_error_p95"] <= gates["logz_p95_max"]
            and metric["logz_error_max"] <= gates["logz_max"]
            and metric["local_logfactor_error_p95"] <= gates["local_logfactor_p95_max"]
            and metric["local_logfactor_error_max"] <= gates["local_logfactor_max"]
            and metric["eligible_coverage"] == gates["eligible_coverage"])
        rows.append(metric)
    require(len(rows) == len(dataset["cases"]) * len(c.CANDIDATES)
            * (len(c.DEPTHS) * len(c.TEST_TEMPLATES) + 1), "complete selected quality strata")
    return rows, controls


def costs(cfg, times, setup_ns):
    """Pool all TEST samples. Each seed pays its own cold static plans once."""
    count = len(c.MOTIFS) * len(c.DEPTHS) * len(c.TEST_TEMPLATES) * cfg["cases_per_template"]
    rows = []
    limit = c.gates()["amortized_cost_ratio_max"]
    for seed in cfg["seeds"]:
        samples = {arm: [times[seed, arm, i] for i in range(c.PASSES)] for arm in c.ARMS}
        require(all(len(part) == count for parts in samples.values() for part in parts),
                "full TEST mixture in every timing pass")
        sums = {arm: [sum(part) for part in parts] for arm, parts in samples.items()}
        means = {arm: sum(totals) / (count * c.PASSES) for arm, totals in sums.items()}
        setup = {arm: setup_ns[seed, arm] for arm in c.ARMS}
        totals = {arm: setup[arm] + c.HORIZON * means[arm] for arm in c.ARMS}
        for arm in c.CANDIDATES:
            ratios = [a / b for a, b in zip(sums[arm], sums["exact"])]
            ratio = totals[arm] / totals["exact"]
            rows.append(dict(seed=seed, arm=arm, horizon_complete_tasks=c.HORIZON,
                             test_tasks_per_arm_per_pass=count,
                             setup_ns=setup[arm], exact_setup_ns=setup["exact"],
                             total_test_ns_by_pass=sums[arm], exact_total_test_ns_by_pass=sums["exact"],
                             test_mean_ns=means[arm], exact_test_mean_ns=means["exact"],
                             inference_ratio=means[arm] / means["exact"],
                             inference_ratios_by_pass=ratios, ratio_spread=max(ratios) - min(ratios),
                             total_horizon_seconds=totals[arm] / 1e9,
                             exact_total_horizon_seconds=totals["exact"] / 1e9,
                             amortized_ratio=ratio, cost_gate=ratio <= limit))
    return rows


def decision(quality, timing):
    conditions = {}
    for arm in c.CANDIDATES:
        strata = [row["quality_gate"] for row in quality if row["arm"] == arm]
        seeds = [row["cost_gate"] for row in timing if row["arm"] == arm]
        require(strata and seeds, "nonempty candidate comparison")
        conditions[arm] = dict(quality=all(strata), cost=all(seeds),
                               passing_strata=sum(strata), strata=len(strata),
                               passing_cost_seeds=sum(seeds), seeds=len(seeds))
    candidate = next((arm for arm in c.CANDIDATES
                      if conditions[arm]["quality"] and conditions[arm]["cost"]), "exact")
    return candidate, conditions


def analyze(dataset, head, evaluations, resources, *, replay):
    cfg = c.validate_configuration(dataset["configuration"])
    ident = identity(dataset, head)
    _check_envelope(evaluations, "evaluations", {"records"}, ident)
    _check_envelope(resources, "resources", {"setups", "gpu_execution", "process_peak_rss_bytes",
                    "rss_source", "data_seconds", "seconds_through_measurement"}, ident)
    require(resources["gpu_execution"] is False and type(resources["process_peak_rss_bytes"]) is int
            and resources["process_peak_rss_bytes"] > 0
            and resources["rss_source"] in ("Windows process-lifetime PeakWorkingSetSize",
                                            "getrusage process-lifetime ru_maxrss"), "process memory evidence")
    for key in ("data_seconds", "seconds_through_measurement"):
        require(type(resources[key]) is float and math.isfinite(resources[key])
                and resources[key] > 0, "positive finite producer interval")
    plans, setup = _plans(resources, cfg, replay)
    primary, times, observed, error, wall_ns = _check_tasks(dataset, evaluations["records"], plans, replay)
    require((wall_ns + sum(setup.values())) / 1e9 + resources["data_seconds"]
            <= resources["seconds_through_measurement"] + 1e-9, "measured intervals inside producer timing")
    quality, controls = _quality(dataset, primary, observed)
    require(observed == c.expected_work(cfg), "aggregate work from saved producer rows and conditional scoring")
    timing = costs(cfg, times, setup)
    candidate, conditions = decision(quality, timing)
    summary = dict(schema=SUMMARY_SCHEMA, experiment_id=c.EXPERIMENT_ID, revision=c.REVISION,
                   stage=c.STAGE, **ident, configuration=cfg, splits=dataset["record"]["splits"],
                   scientific_execution_valid=True, status="FAIL" if candidate == "exact" else "PASS",
                   candidate=candidate, conditions=conditions, selected_motif=c.SELECTED,
                   work=observed, verifier_work=c.expected_work(cfg, "verifier"),
                   quality=quality, costs=timing, resources=resources, gates=c.gates(),
                   exact_dispatch_control_trajectories=controls, max_repeat_difference=error,
                   replay_absolute_tolerance=c.TOLERANCE, timing_passes=c.PASSES,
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
