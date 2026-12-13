"""Saved-only C364 verification using NumPy and deterministic local data.

This module never constructs or invokes a learned model, loads a framework
checkpoint, or performs fitting.  It independently reconstructs each saved
trajectory's exact local comparison and final retained-variable queries.
Actual neural execution and update ownership remain the execution guard's
responsibility; saved numerical predictions alone do not prove their origin.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np

from . import c364_factor_graph as core
from . import c364_local_operator_contract as contract
from . import c364_operator_data as data


PAYLOAD_NAMES = ("dataset", "models", "training", "evaluations", "resources")
ENVELOPE_SCHEMAS = {name: f"fold-c364-{name}-v1" for name in PAYLOAD_NAMES[1:]}
SUMMARY_SCHEMA = "fold-c364-scientific-summary-v1"
MANIFEST_SCHEMA = "fold-c364-artifact-manifest-v1"
RECEIPT_SCHEMA = "fold-c364-science-receipt-v1"
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
TOLERANCE = contract.REPLAY_TOLERANCE
require = contract.require


def _number(value, name, minimum=None):
    require(type(value) in (int, float) and math.isfinite(value), f"finite {name} required")
    require(minimum is None or value >= minimum, f"{name} below allowed minimum")
    return float(value)


def _integer(value, name, minimum=0):
    require(type(value) is int and value >= minimum, f"integer {name} required")
    return value


def _hash(value, name):
    require(type(value) is str and HEX64.fullmatch(value), f"SHA256 {name} required")
    return value


def _array(value, shape, name):
    try:
        raw = np.asarray(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"rectangular numeric {name} required") from exc
    require(raw.dtype.kind in "iuf" and raw.shape == tuple(shape),
            f"numeric {name} shape {tuple(shape)} required")
    result = np.asarray(raw, dtype=np.float64)
    require(bool(np.isfinite(result).all()), f"finite {name} required")
    return result


def _close(left, right, name):
    require(bool(np.allclose(left, right, rtol=0, atol=TOLERANCE)),
            f"saved {name} differs from independent recomputation")


def _logsumexp(values, axis=-1, keepdims=False):
    peak = np.max(values, axis=axis, keepdims=True)
    result = peak + np.log(np.sum(np.exp(values - peak), axis=axis, keepdims=True))
    return result if keepdims else np.squeeze(result, axis=axis)


def dev_loss(outputs, targets, outer):
    """Mean log-factor squared error plus one-quarter mean exterior KL."""
    target = np.asarray(targets)
    require(target.ndim == 2 and target.shape[0] > 0 and target.shape[1] == 8,
            "nonempty DEV boundary tables required")
    target = _array(target, target.shape, "DEV targets")
    prediction = _array(outputs, target.shape, "DEV outputs")
    exterior = _array(outer, target.shape, "DEV exterior factors")
    with np.errstate(over="raise", invalid="raise"):
        true_joint, learned_joint = target + exterior, prediction + exterior
        true_log_q = true_joint - _logsumexp(true_joint, keepdims=True)
        learned_log_q = learned_joint - _logsumexp(learned_joint, keepdims=True)
        kl = np.sum(np.exp(true_log_q) * (true_log_q - learned_log_q), axis=1)
        result = float(np.mean((prediction - target) ** 2) + .25 * np.mean(kl))
    require(math.isfinite(result) and result >= -1e-12, "finite nonnegative DEV loss required")
    return max(0.0, result)


def _parameter_shapes(arm):
    require(arm in contract.ARMS, "registered neural arm required")
    width = contract.WIDTHS[arm]
    shapes = {"input.weight": [width, 34], "input.bias": [width],
              "head.weight": [9, width], "head.bias": [9]}
    names = ["recurrent"] if arm == "tied" else [f"stages.{i}" for i in range(5)]
    for name in names:
        shapes[name + ".weight"], shapes[name + ".bias"] = [width, width], [width]
    require(sum(math.prod(shape) for shape in shapes.values()) == contract.PARAMETERS,
            "pure architecture parameter count")
    return dict(sorted(shapes.items()))


def _validate_state(state, arm):
    shapes = _parameter_shapes(arm)
    require(type(state) is dict and set(state) == set(shapes), "exact saved parameter names")
    for name, shape in shapes.items():
        item = state[name]
        require(type(item) is dict and set(item) == {"shape", "dtype", "values"},
                "exact saved tensor fields")
        require(type(item["shape"]) is list and all(type(v) is int for v in item["shape"])
                and item["shape"] == shape and item["dtype"] == "float64",
                "exact saved tensor shape and dtype")
        values = item["values"]
        require(type(values) is list and len(values) == math.prod(shape)
                and all(type(v) is float and math.isfinite(v) for v in values),
                "finite explicit saved tensor values")


def _envelope(payload, name, dataset, head):
    require(type(payload) is dict and payload.get("schema") == ENVELOPE_SCHEMAS[name],
            f"{name} schema")
    require(payload.get("configuration") == dataset["configuration"]
            and payload.get("invocation_head") == head
            and payload.get("specification_sha256") == contract.digest(contract.specification())
            and payload.get("dataset_binding") == dataset["binding"], f"{name} identity binding")


def _models(payload, cfg, selected):
    rows = payload.get("owners")
    plan = contract.owner_plan(cfg)
    require(type(rows) is list and len(rows) == len(plan), "complete saved owner inventory")
    expected = {(p["seed"], p["arm"], p["role"]): p for p in plan}
    owners = {}
    fields = {"seed", "arm", "motif", "role", "parameters", "state", "state_sha256",
              "before_evaluation_sha256", "after_evaluation_sha256", "construction_seconds",
              "load_seconds", "state_capture_seconds"}
    for row in rows:
        require(type(row) is dict and set(row) == fields, "exact owner record fields")
        require(type(row["seed"]) is int and type(row["arm"]) is str and type(row["role"]) is str,
                "typed owner identity")
        key = (row["seed"], row["arm"], row["role"])
        require(key in expected and key not in owners, "unique registered owner identity")
        require(row["motif"] == selected and type(row["parameters"]) is int
                and row["parameters"] == contract.PARAMETERS, "owner motif and parameter count")
        _validate_state(row["state"], row["arm"])
        state_hash = contract.digest(row["state"])
        require(row["state_sha256"] == row["before_evaluation_sha256"]
                == row["after_evaluation_sha256"] == state_hash,
                "evaluation must preserve the final saved state")
        for name in ("construction_seconds", "load_seconds", "state_capture_seconds"):
            _number(row[name], name, 0)
        if row["role"] == "TRAINED":
            require(row["load_seconds"] == 0, "trained owners cannot load parent weights")
        owners[key] = row
    for seed in cfg["seeds"]:
        for arm in contract.ARMS:
            require(owners[seed, arm, "TRAINED"]["state_sha256"]
                    == owners[seed, arm, "REPLAY"]["state_sha256"], "replay FINAL state identity")
    return owners


def _training(payload, dataset, owners):
    cfg, selected = dataset["configuration"], dataset["selected_motif"]
    gates = contract.specification()["gates"]
    rows = payload.get("records")
    require(type(rows) is list and len(rows) == len(cfg["seeds"]) * len(contract.ARMS),
            "complete training record inventory")
    fields = {"seed", "arm", "motif", "initial_state_sha256", "final_state_sha256",
              "initial_dev_outputs", "final_dev_outputs", "initial_dev_loss", "final_dev_loss",
              "losses", "batch_schedule_sha256", "updates", "training_seconds",
              "initial_dev_seconds", "final_dev_seconds"}
    records, metrics = {}, []
    train_scale = _logsumexp(dataset["train_x"][:, core.INCOMING_SLICE], keepdims=True)
    mean_shape = np.mean(dataset["train_y"] - train_scale, axis=0)
    dev_scale = _logsumexp(dataset["dev_x"][:, core.INCOMING_SLICE], keepdims=True)
    mean_predictions = mean_shape[None, :] + dev_scale
    mean_loss = dev_loss(mean_predictions, dataset["dev_y"], dataset["dev_outer"])
    schedules = {seed: contract.digest([contract.sample_indices(
        seed, step, cfg["train_count"], cfg["batch_size"])
        for step in range(1, cfg["steps"] + 1)]) for seed in cfg["seeds"]}
    for row in rows:
        require(type(row) is dict and set(row) == fields, "exact training record fields")
        require(type(row["seed"]) is int and type(row["arm"]) is str, "typed training identity")
        key = (row["seed"], row["arm"])
        require(key not in records and (key[0], key[1], "TRAINED") in owners,
                "unique registered training identity")
        require(row["motif"] == selected, "training motif")
        _hash(row["initial_state_sha256"], "initial state")
        require(row["final_state_sha256"] == owners[key + ("TRAINED",)]["state_sha256"],
                "training FINAL saved state identity")
        require(type(row["updates"]) is int and row["updates"] == cfg["steps"]
                and row["batch_schedule_sha256"] == schedules[key[0]],
                "fixed complete updates and paired minibatch schedule")
        require(type(row["losses"]) is list and len(row["losses"]) == cfg["steps"],
                "one saved loss per training update")
        for value in row["losses"]:
            _number(value, "training loss", 0)
        for name in ("training_seconds", "initial_dev_seconds", "final_dev_seconds"):
            _number(row[name], name, 0)
        losses = {}
        for stage in ("initial", "final"):
            output = _array(row[stage + "_dev_outputs"], (cfg["dev_count"], 8), stage + " DEV outputs")
            loss = dev_loss(output, dataset["dev_y"], dataset["dev_outer"])
            _close(_number(row[stage + "_dev_loss"], stage + " DEV loss", 0), loss, stage + " DEV loss")
            losses[stage] = loss
        initial, final = losses["initial"], losses["final"]
        passed = initial > 0 and final <= gates["dev_loss_ratio_max"] * initial
        metrics.append(dict(seed=key[0], arm=key[1], initial_dev_loss=initial,
                            final_dev_loss=final, final_initial_ratio=final / initial if initial > 0 else None,
                            scale_preserving_train_mean_dev_loss=mean_loss,
                            final_mean_baseline_ratio=final / mean_loss if mean_loss > 0 else None,
                            mean_baseline_gate=mean_loss > 0
                                and final <= gates["dedicated_train_mean_loss_ratio_max"] * mean_loss,
                            learning_gate=passed))
        records[key] = row
    return records, sorted(metrics, key=lambda row: (row["seed"], row["arm"]))


def _evaluation(payload, dataset):
    cfg, selected = dataset["configuration"], dataset["selected_motif"]
    gates = contract.specification()["gates"]
    cases = {case["id"]: case for case in dataset["cases"]}
    require(len(cases) == len(dataset["cases"]), "unique deterministic case IDs")
    rows = payload.get("records")
    expected = {(seed, "exact", "REFERENCE", case_id) for seed in cfg["seeds"] for case_id in cases}
    expected.update((seed, arm, stage, case_id) for seed in cfg["seeds"]
                    for arm in contract.ARMS for stage in ("FINAL", "REPLAY") for case_id in cases)
    require(type(rows) is list and len(rows) == len(expected), "complete evaluation inventory")
    fields = {"seed", "arm", "stage", "case_id", "outputs", "marginal", "log_z",
              "wall_seconds", "cpu_seconds", "neural_calls", "exact_calls"}
    records, arrays, local = {}, {}, {}
    for row in rows:
        require(type(row) is dict and set(row) == fields, "exact evaluation record fields")
        require(type(row["seed"]) is int and all(type(row[name]) is str
                for name in ("arm", "stage", "case_id")), "typed evaluation identity")
        key = (row["seed"], row["arm"], row["stage"], row["case_id"])
        require(key in expected and key not in records, "unique registered evaluation identity")
        case = cases[row["case_id"]]
        depth = case["depth"]
        output = _array(row["outputs"], (depth, 8), "trajectory outputs")
        marginal = _array(row["marginal"], (3,), "retained marginals")
        require(bool(((marginal >= 0) & (marginal <= 1)).all()), "valid retained probabilities")
        _number(row["log_z"], "log normalizer")
        for name in ("wall_seconds", "cpu_seconds"):
            _number(row[name], name, 0)
        neural = depth if row["arm"] != "exact" and case["motif"] == selected else 0
        require(type(row["neural_calls"]) is int and row["neural_calls"] == neural
                and type(row["exact_calls"]) is int and row["exact_calls"] == depth - neural,
                "all eligible calls and only registered exact fallback")
        errors = []
        for step in range(depth):
            features = case["features"][step:step + 1].copy()
            if step:
                features[:, core.INCOMING_SLICE] = core.permute_boundary_table(
                    output[step - 1:step], case["permutations"][step - 1])
            oracle = core.exact_log_boundary(case["motif"], features)[0]
            if not neural:
                _close(output[step], oracle, "exact local output")
            errors.append(float(np.max(np.abs(output[step] - oracle))))
        final = data.finalize(output[-1], case["outer"])
        _close(marginal, final["marginal"], "final retained marginals")
        _close(row["log_z"], final["log_z"], "final log normalizer")
        records[key], arrays[key], local[key] = row, output, errors
    for seed in cfg["seeds"]:
        for arm in contract.ARMS:
            for case_id in cases:
                key = (seed, arm, "FINAL", case_id)
                replay = (seed, arm, "REPLAY", case_id)
                _close(arrays[key], arrays[replay], "replayed complete trajectory")
                _close(records[key]["marginal"], records[replay]["marginal"], "replayed marginals")
                _close(records[key]["log_z"], records[replay]["log_z"], "replayed log normalizer")
    groups = {}
    for key, row in records.items():
        seed, arm, stage, case_id = key
        case = cases[case_id]
        if stage != "FINAL" or case["motif"] != selected:
            continue
        group = (seed, arm, case["split"], case["template"], case["depth"])
        observed = groups.setdefault(group, dict(probability=[], logz=[], local=[], calls=0))
        reference = records[seed, "exact", "REFERENCE", case_id]
        observed["probability"].append(float(np.max(np.abs(
            np.asarray(row["marginal"]) - np.asarray(reference["marginal"])))))
        observed["logz"].append(abs(row["log_z"] - reference["log_z"]))
        observed["local"].extend(local[key])
        observed["calls"] += row["neural_calls"]
    metrics = []
    for group, values in sorted(groups.items()):
        probability, logz, error = values["probability"], values["logz"], values["local"]
        result = dict(seed=group[0], arm=group[1], split=group[2], template=group[3], depth=group[4],
            cases=len(probability), neural_calls=values["calls"], eligible_coverage=1.0,
            probability_error_mean=float(np.mean(probability)),
            probability_error_p95=float(np.quantile(probability, .95)),
            probability_error_max=float(np.max(probability)),
            logz_error_p95=float(np.quantile(logz, .95)), logz_error_max=float(np.max(logz)),
            local_logfactor_error_p95=float(np.quantile(error, .95)),
            local_logfactor_error_max=float(np.max(error)))
        result["quality_gate"] = (result["probability_error_mean"] <= gates["probability_mean_max"]
            and result["probability_error_p95"] <= gates["probability_p95_max"]
            and result["probability_error_max"] <= gates["probability_max"]
            and result["logz_error_p95"] <= gates["logz_p95_max"]
            and result["logz_error_max"] <= gates["logz_max"]
            and result["local_logfactor_error_p95"] <= gates["local_logfactor_p95_max"]
            and result["local_logfactor_error_max"] <= gates["local_logfactor_max"])
        metrics.append(result)
    require(len(metrics) == len(cfg["seeds"]) * len(contract.ARMS)
            * (len(contract.TEST_TEMPLATES) * len(contract.DEPTHS) + 1),
            "complete selected-motif quality strata")
    return records, metrics


def _break_even(candidate_setup, reference_setup, candidate_mean, reference_mean):
    savings = reference_mean - candidate_mean
    if savings <= 0:
        return None
    quotient = max(0.0, candidate_setup - reference_setup) / savings
    return math.ceil(quotient) if math.isfinite(quotient) else None


def _costs(resources, dataset, owners, training, evaluations):
    preparation = resources.get("preparation")
    keys = {"discovery", "train_teacher_and_data", "dev_teacher_and_data", "case_generation", "total"}
    require(type(preparation) is dict and set(preparation) == keys, "complete preparation timing scope")
    for name, value in preparation.items():
        _number(value, "preparation " + name, 0)
    require(sum(value for name, value in preparation.items() if name != "total")
            <= preparation["total"] + 1e-9, "preparation total includes all phases")
    validation = _number(resources.get("validation_seconds"), "validation time", 0)
    _integer(resources.get("process_peak_rss_bytes"), "peak resident bytes", 1)
    require(type(resources.get("rss_source")) is str and 0 < len(resources["rss_source"]) <= 256,
            "resident-memory measurement source")
    _number(resources.get("producer_seconds"), "producer time", 0)
    require(resources.get("gpu_execution") is False, "no GPU execution in CPU64 experiment")
    test_ids = {case["id"] for case in dataset["cases"] if case["split"] == "TEST"}
    metrics = []
    for seed in dataset["configuration"]["seeds"]:
        acquisition = {"exact": float(preparation["discovery"])}
        means = {}
        for arm in ("exact",) + contract.ARMS:
            stage = "REFERENCE" if arm == "exact" else "FINAL"
            times = [row["wall_seconds"] for key, row in evaluations.items()
                     if key[:3] == (seed, arm, stage) and key[3] in test_ids]
            require(len(times) == len(test_ids), "complete full-mixture TEST timing")
            means[arm] = float(np.mean(times))
            require(means[arm] > 0, "positive measured task timing required")
            if arm == "exact":
                continue
            setup = preparation["total"] + validation
            for role in ("TRAINED", "REPLAY"):
                owner = owners[seed, arm, role]
                setup += sum(owner[name] for name in (
                    "construction_seconds", "load_seconds", "state_capture_seconds"))
            fit = training[seed, arm]
            setup += sum(fit[name] for name in ("training_seconds", "initial_dev_seconds", "final_dev_seconds"))
            setup += sum(row["wall_seconds"] for key, row in evaluations.items()
                         if key[0] == seed and key[1] == arm and key[2] in ("FINAL", "REPLAY"))
            acquisition[arm] = float(setup)
        totals = {arm: acquisition[arm] + contract.HORIZON * means[arm] for arm in means}
        ratios = {reference: totals["dedicated"] / totals[reference] for reference in ("exact", "tied")}
        metrics.append(dict(seed=seed, horizon_complete_tasks=contract.HORIZON,
            test_tasks_per_arm=len(test_ids), acquisition_seconds=acquisition,
            mean_complete_test_task_seconds=means, total_horizon_seconds=totals,
            dedicated_amortized_ratios=ratios,
            dedicated_inference_ratios={arm: means["dedicated"] / means[arm] for arm in ("exact", "tied")},
            break_even_complete_tasks={arm: _break_even(acquisition["dedicated"], acquisition[arm],
                                                       means["dedicated"], means[arm])
                                       for arm in ("exact", "tied")},
            cost_gate=all(value <= contract.specification()["gates"]["amortized_cost_ratio_max"]
                          for value in ratios.values())))
    return metrics


def analyze_payloads(payloads, dataset, head):
    """Validate five payloads and independently produce the deterministic summary."""
    require(type(head) is str and HEX40.fullmatch(head), "invocation commit SHA required")
    require(type(payloads) is dict and set(payloads) == set(PAYLOAD_NAMES), "exact science payload set")
    cfg = contract.validate_configuration(dataset["configuration"])
    require(all(type(cfg[name]) is int for name in ("steps", "batch_size", "train_count", "dev_count",
                "cases_per_template", "retention_count")) and type(cfg["seeds"]) is list
            and all(type(seed) is int for seed in cfg["seeds"]), "typed fixed configuration")
    require(payloads["dataset"] == dataset["record"]
            and contract.digest(payloads["dataset"]) == dataset["binding"], "deterministic dataset binding")
    require(dataset["selected_motif"] == contract.selected_motif(), "TRAIN-selected motif")
    for name in PAYLOAD_NAMES[1:]:
        _envelope(payloads[name], name, dataset, head)
    owners = _models(payloads["models"], cfg, dataset["selected_motif"])
    training, learning = _training(payloads["training"], dataset, owners)
    evaluations, quality = _evaluation(payloads["evaluations"], dataset)
    costs = _costs(payloads["resources"], dataset, owners, training, evaluations)
    conditions = dict(dedicated_quality=all(row["quality_gate"] for row in quality if row["arm"] == "dedicated"),
        both_arms_learned=all(row["learning_gate"] for row in learning),
        dedicated_beats_train_mean=all(row["mean_baseline_gate"] for row in learning if row["arm"] == "dedicated"),
        dedicated_cost_repaid=all(row["cost_gate"] for row in costs), eligible_coverage=True)
    specification = contract.specification()
    result = dict(schema=SUMMARY_SCHEMA, experiment_id=contract.EXPERIMENT_ID,
        revision=contract.REVISION, invocation_head=head,
        specification_sha256=contract.digest(contract.specification()), dataset_binding=dataset["binding"],
        configuration=cfg, test_fixture=cfg["fixture"], scientific_execution_valid=True,
        status="PASS" if all(conditions.values()) else "FAIL", selected_motif=dataset["selected_motif"],
        architecture=dict(activation=specification["activation"], residual_scale=.2,
                          hidden_stages=specification["hidden_stages"],
                          intermediate_uses=specification["hidden_intermediate_uses"], widths=dict(contract.WIDTHS),
                          parameters_per_arm=contract.PARAMETERS,
                          difference=specification["architecture_difference"]),
        work=contract.expected_work(cfg), conditions=conditions, learning=learning, quality=quality, costs=costs,
        resources=dict(preparation=payloads["resources"]["preparation"],
                       validation_seconds=payloads["resources"]["validation_seconds"],
                       process_peak_rss_bytes=payloads["resources"]["process_peak_rss_bytes"],
                       rss_source=payloads["resources"]["rss_source"],
                       producer_seconds=payloads["resources"]["producer_seconds"], gpu_execution=False),
        cost_scope="instrumented-single-complete-task-including-native-forward-guard; full-TEST-motif-mixture",
        acquisition_scope="shared-preparation-and-first-independent-validation-plus-owner-fit-FINAL-and-REPLAY",
        exclusions=list(specification["cost_exclusions"]),
        overall_runtime_reporting=("receipt.science_seconds before producer saved verification; "
            "c364_science_elapsed_seconds after producer verification; full invocation elapsed in execution record"),
        learned_structure_formation=False, novel_principle_proven=False, gate_f_passed=False)
    require(len(contract.canonical_bytes(result)) <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded public summary")
    return result


def _read_json(path):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON object key")
            result[key] = value
        return result

    def nonfinite(value):
        raise ValueError(f"nonfinite JSON constant: {value}")

    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=pairs, parse_constant=nonfinite)


def _descriptor(root, path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(root).as_posix(), bytes=len(raw),
                sha256=hashlib.sha256(raw).hexdigest(), role=path.stem)


def _verify(root, folder, head, fixture):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    require(folder.is_relative_to(root) and folder != root, "science folder must be beneath repository root")
    require(".." not in folder.parts, "canonical science folder without parent traversal")
    cursor = folder
    while cursor != root:
        require(not cursor.is_symlink()
                and not (hasattr(cursor, "is_junction") and cursor.is_junction()), "unlinked science path")
        cursor = cursor.parent
    require(folder.is_dir(), "saved science directory required")
    names = set(contract.science_file_names()) | {"receipt.json"}
    children = list(folder.iterdir())
    require({path.name for path in children} == names, "exact saved artifact closure")
    require(all(path.is_file() and not path.is_symlink() for path in children), "regular saved artifact files")
    require(sum(path.stat().st_size for path in children) <= contract.MAX_SCIENCE_BYTES, "bounded artifact bytes")
    require((folder / "summary.json").stat().st_size <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded summary bytes")
    payloads = {name: _read_json(folder / (name + ".json")) for name in PAYLOAD_NAMES}
    cfg = contract.validate_configuration(payloads["dataset"].get("configuration"))
    require(cfg["fixture"] is fixture, "native verifier cannot accept fixture evidence")
    dataset = data.build_dataset(cfg)
    summary = analyze_payloads(payloads, dataset, head)
    require(_read_json(folder / "summary.json") == summary, "saved summary independently recomputed")
    manifest = _read_json(folder / "artifact-manifest.json")
    require(type(manifest) is dict and set(manifest) == {
        "schema", "invocation_head", "specification_sha256", "test_fixture", "files"}, "exact artifact manifest fields")
    require(manifest["schema"] == MANIFEST_SCHEMA and manifest["invocation_head"] == head
            and manifest["specification_sha256"] == summary["specification_sha256"]
            and manifest["test_fixture"] is fixture, "artifact manifest identity")
    descriptors = [_descriptor(root, folder / (name + ".json")) for name in PAYLOAD_NAMES]
    require(manifest["files"] == descriptors, "exact manifest payload bytes and order")
    receipt = _read_json(folder / "receipt.json")
    require(type(receipt) is dict and set(receipt) == {"schema", "experiment_id", "revision",
        "invocation_head", "specification_sha256", "dataset_binding", "summary", "summary_sha256",
        "files", "work", "science_seconds"}, "exact science receipt fields")
    require(receipt["schema"] == RECEIPT_SCHEMA and receipt["experiment_id"] == contract.EXPERIMENT_ID
            and receipt["revision"] == contract.REVISION and receipt["invocation_head"] == head
            and receipt["specification_sha256"] == summary["specification_sha256"]
            and receipt["dataset_binding"] == dataset["binding"]
            and receipt["summary"] == summary and receipt["summary_sha256"] == contract.digest(summary)
            and receipt["work"] == contract.expected_work(cfg), "science receipt identity, work, and summary")
    require(receipt["files"] == [_descriptor(root, folder / name) for name in contract.science_file_names()],
            "receipt exact saved file inventory and bytes")
    _number(receipt["science_seconds"], "science elapsed time", 0)
    return summary


def verify_outputs(root, folder, head):
    return _verify(root, folder, head, False)


def verify_fixture_outputs(root, folder, head):
    return _verify(root, folder, head, True)
