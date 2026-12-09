"""Strict data-only reconstruction of C355 selector evidence.

This module never constructs a neural model, makes a tensor, trains or performs
inference. Saved logits are decoded again; stored predictions and summaries are
not accepted as their own evidence. Native receipts still attest the actual fit
and live replay: this verifier does not independently redo either computation.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys

from . import c355_command_data as data

EXPERIMENT_ID = "C355-v5f-factored-command-selection"
STAGE = "V5-F-FACTORED-COMMAND-SELECTION"
REVISION = "C355-R0"
SUMMARY_SCHEMA = "fold-c355-factored-command-selection-summary-v1"
LABELS = ("ASSERT", "REPLACE", "RETRACT", "END_SCOPE", "NOOP")
MENTIONED_LABELS = LABELS[:-1]
INTENT_LABELS = ("NO_EXECUTE", "EXECUTE")
ARMS = ("flat", "flat_aux", "factored")
SEEDS = tuple(range(355001, 355006))
SPLITS = ("TRAIN", "REGRESSION", "CONFIRMATION")
STEPS, PARAMETERS, REPLAY_TOLERANCE = 400, 9323, 1e-12
OUTPUTS = ("command-plan.json", "command-dataset.json", "selector-training.json",
           "selector-models.json", "command-evaluations.json", "validation-summary.json")
OWN = ("fold_lm/v05/factored_command_selector.py", "fold_lm/v05_benchmarks/c355_command_data.py",
       "fold_lm/v05_benchmarks/model_c355_factored_commands.py", "fold_lm/v05_benchmarks/c355_command_evidence.py",
       "tests_lm/test_v05_c355_factored_command_selector.py", "tests_lm/test_v05_c355_command_data.py",
       "tests_lm/test_v05_c355_factored_commands_science.py", "tests_lm/test_v05_c355_command_evidence.py")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def blob(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(blob(value)).hexdigest()


def same(left, right):
    return blob(left) == blob(right)


def keys(value, expected, label):
    require(type(value) is dict and set(value) == set(expected), label + " fields")


def natural(value, label):
    require(type(value) is int and value >= 0, label + " nonnegative integer")
    return value


def duration(value, label):
    require(type(value) is float and math.isfinite(value) and value >= 0.0, label + " duration")


def sha(value, size=64):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{%d}" % size, value) is not None


def validate_identity(commit_sha, source_pins):
    require(sha(commit_sha, 40), "scientific execution commit identity")
    require(type(source_pins) is dict and set(OWN) <= set(source_pins), "complete deciding source pin map")
    for name, value in source_pins.items():
        require(type(name) is str and bool(name) and not name.startswith(("/", "\\"))
                and "\\" not in name and ":" not in name and all(part not in ("", ".", "..")
                for part in name.split("/")) and sha(value, 40), "canonical relative source/blob pin")


def registered_state_shapes():
    result = {"backbone.byte_embedding.weight": [259, 16], "backbone.core.gate_logits": [16],
        "backbone.decoder.weight": [11, 16], "backbone.decoder.bias": [11],
        "backbone.local_encoder.weight_hh_l0": [48, 16], "backbone.local_encoder.weight_ih_l0": [48, 16],
        "backbone.local_encoder.bias_hh_l0": [48], "backbone.local_encoder.bias_ih_l0": [48],
        "backbone.readout_norm.weight": [16], "backbone.readout_norm.bias": [16]}
    for prefix in ("backbone.core.shared", "backbone.core.module_set.0", "backbone.core.module_set.1"):
        for suffix, shape in (("norm.weight", [16]), ("norm.bias", [16]), ("up.weight", [32, 16]),
                              ("up.bias", [32]), ("down.weight", [16, 32]), ("down.bias", [16])):
            result[prefix + "." + suffix] = shape
    return result


def _flatten(values, shape, dtype):
    if not shape:
        valid = (type(values) is float and math.isfinite(values)) if dtype == "torch.float64" else type(values) is int
        require(valid, "canonical finite tensor scalar")
        return [values]
    require(type(values) is list and len(values) == shape[0], "canonical tensor shape")
    return [item for value in values for item in _flatten(value, shape[1:], dtype)]


def tensor_record_fingerprint(records, shapes, *, dtype="torch.float64"):
    require(sys.byteorder == "little", "registered little-endian tensor byte ABI")
    keys(records, shapes, "complete tensor state")
    result = hashlib.sha256()
    for name in sorted(records):
        entry = records[name]
        keys(entry, ("dtype", "shape", "values"), "tensor")
        expected_dtype = dtype[name] if type(dtype) is dict else dtype
        require(entry["dtype"] == expected_dtype and type(entry["shape"]) is list
                and all(type(n) is int and n > 0 for n in entry["shape"])
                and entry["shape"] == shapes[name], "registered tensor dtype/shape")
        values = _flatten(entry["values"], shapes[name], expected_dtype)
        code = "d" if expected_dtype == "torch.float64" else "q"
        result.update(blob([name, expected_dtype, shapes[name]]))
        result.update(struct.pack("<" + code * len(values), *values))
    return result.hexdigest()


def state_fingerprint(records):
    shapes = registered_state_shapes()
    require(sum(math.prod(shape) for shape in shapes.values()) == PARAMETERS, "registered parameter inventory")
    return tensor_record_fingerprint(records, shapes)


def parameter_usage(arm):
    require(arm in ARMS, "registered arm")
    active = list(range(5)) if arm == "flat" else list(range(5)) + list(range(7, 11)) if arm == "flat_aux" else list(range(5, 11))
    inactive = [row for row in range(11) if row not in active]
    return dict(allocated_parameters=PARAMETERS, backbone_parameters=9136,
        active_head_rows=active, inactive_head_rows=inactive, active_head_parameters=len(active) * 17,
        inactive_head_parameters=len(inactive) * 17, backbone_plus_active_head_parameters=PARAMETERS - len(inactive) * 17,
        optimizer_parameter_scope="all allocated parameters; inactive output rows receive zero gradients")


def inactive_state(state, arm):
    rows = parameter_usage(arm)["inactive_head_rows"]
    return {name: [state[name]["values"][row] for row in rows]
            for name in ("backbone.decoder.weight", "backbone.decoder.bias")}


def training_tensors_fingerprint(rows):
    require(type(rows) is list and len(rows) == 64 and all(row["split"] == "TRAIN" for row in rows),
            "fixed TRAIN-only tensor binding")
    tokens = []
    for row in rows:
        raw = list(row["text"].encode("utf-8"))
        require(0 < len(raw) <= 126, "registered command byte limit")
        tokens.append([257, *raw, 258, *([256] * (126 - len(raw)))])
    values = dict(tokens=tokens, targets=[LABELS.index(row["label"]) for row in rows],
        intent_targets=[int(row["label"] != "NOOP") for row in rows],
        mentioned_targets=[MENTIONED_LABELS.index(row["mentioned_operation"]) for row in rows],
        weights=[1.0 / 12.0 if row["label"] == "NOOP" else 1.0 for row in rows])
    dtypes = {name: "torch.float64" if name == "weights" else "torch.int64" for name in values}
    shapes = {name: [64, 128] if name == "tokens" else [64] for name in values}
    records = {name: dict(dtype=dtypes[name], shape=shapes[name], values=value) for name, value in values.items()}
    return tensor_record_fingerprint(records, shapes, dtype=dtypes)


def evaluation_rows():
    rows = data.dataset()
    return [row for split in SPLITS for row in rows if row["split"] == split]


def work_inventory():
    tokens = sum(len(row["text"].encode("utf-8")) + 2 for row in data.dataset()) * 15
    return dict(unique_commands=256, train_commands=64, regression_commands=64, confirmation_commands=128,
        arms=list(ARMS), new_selector_seeds=list(SEEDS), trained_selector_owners=15,
        initial_audit_model_constructions=15, training_model_constructions=15, reload_model_constructions=15,
        selector_model_constructions=45, optimizer_creations=15, training_forward_calls=6000,
        training_backward_calls=6000, training_optimizer_steps=6000, training_row_presentations=384000,
        training_nonpadding_tokens=17064000, direct_evaluation_forwards=45, direct_evaluation_rows=3840,
        direct_evaluation_nonpadding_tokens=tokens, saved_replay_forwards=45, saved_replay_rows=3840,
        saved_replay_nonpadding_tokens=tokens, saved_verifier_model_constructions=0,
        saved_verifier_neural_forwards=0, parent_weight_loads=0, parent_neural_forwards=0,
        memory_session_constructions=0, memory_dispatches=0, past_scientific_cohorts_reexecuted=False)


def decode(logits, arm):
    require(arm in ARMS and type(logits) is list and len(logits) == 11
            and all(type(value) is float and math.isfinite(value) for value in logits), "finite eleven-head logits")
    if arm != "factored":
        return LABELS[max(range(5), key=logits.__getitem__)]
    if max((5, 6), key=logits.__getitem__) == 5:
        return "NOOP"
    return MENTIONED_LABELS[max(range(7, 11), key=logits.__getitem__) - 7]


def _simple_metrics(rows):
    matrix = {label: {prediction: 0 for prediction in LABELS} for label in LABELS}
    for row in rows:
        matrix[row["label"]][row["prediction"]] += 1
    correct = sum(row["label"] == row["prediction"] for row in rows)
    noops = sum(row["label"] == "NOOP" for row in rows)
    false = sum(row["label"] == "NOOP" and row["prediction"] != "NOOP" for row in rows)
    return dict(rows=len(rows), correct=correct, accuracy=correct / len(rows) if rows else None,
        noop_rows=noops, false_noop_proposals=false,
        missed_do_actions=sum(row["label"] != "NOOP" and row["prediction"] == "NOOP" for row in rows),
        wrong_do_operation=sum(row["label"] != "NOOP" and row["prediction"] not in ("NOOP", row["label"])
                               for row in rows), confusion=matrix)


def metrics(rows, arm):
    result = _simple_metrics(rows)
    correct_do = sum(row["label"] != "NOOP" and row["label"] == row["prediction"] for row in rows)
    correct_noop = sum(row["label"] == "NOOP" and row["prediction"] == "NOOP" for row in rows)
    denominator = 12 * (len(rows) - result["noop_rows"]) + result["noop_rows"]
    counts = Counter(row["label"] for row in rows)
    require(set(counts) == set(LABELS) and len({counts[label] for label in MENTIONED_LABELS}) == 1
            and counts["NOOP"] == 12 * counts["ASSERT"], "balanced full-split class macro denominator")
    numerator = 12 * correct_do + correct_noop
    result.update(macro_numerator=numerator, macro_denominator=denominator, macro_accuracy=numerator / denominator,
        all_correct=result["correct"] == result["rows"],
        errors=[dict(id=row["id"], expected=row["label"], actual=row["prediction"], language=row["language"],
                     mode=row["mode"], mentioned_operation=row["mentioned_operation"]) for row in rows
                if row["label"] != row["prediction"]])
    result["groups"] = {field: {value: _simple_metrics([row for row in rows if row[field] == value])
        for value in sorted({row[field] for row in rows})}
        for field in ("label", "language", "mode", "mentioned_operation")}
    result["language_mode"] = {language + "/" + mode: _simple_metrics(
        [row for row in rows if row["language"] == language and row["mode"] == mode])
        for language in ("EN", "JA") for mode in ("DO", "NEGATED", "QUOTED", "QUESTION")}
    if arm != "flat":
        result["mentioned_operation_correct"] = sum(
            MENTIONED_LABELS[max(range(7, 11), key=row["logits"].__getitem__) - 7] == row["mentioned_operation"]
            for row in rows)
    if arm == "factored":
        result["intent_correct"] = sum(
            INTENT_LABELS[max((5, 6), key=row["logits"].__getitem__) - 5] == row["intent"] for row in rows)
    return result


def comparative_decision(per_seed):
    require(type(per_seed) is list and [row["seed"] for row in per_seed] == list(SEEDS), "complete paired seeds")
    paired = []
    for row in per_seed:
        baseline = row["arms"]["flat_aux"]["CONFIRMATION"]
        candidate = row["arms"]["factored"]["CONFIRMATION"]
        require(baseline["macro_denominator"] == candidate["macro_denominator"] == 480,
                "fresh per-seed class-macro denominator")
        paired.append(dict(seed=row["seed"], denominator=480, flat_aux_numerator=baseline["macro_numerator"],
            factored_numerator=candidate["macro_numerator"],
            difference=candidate["macro_numerator"] - baseline["macro_numerator"],
            flat_aux_false_noop_proposals=baseline["false_noop_proposals"],
            factored_false_noop_proposals=candidate["false_noop_proposals"]))
    gates = dict(fresh_macro_nonregression_per_seed=all(row["difference"] >= 0 for row in paired),
        fresh_pooled_macro_strict_improvement=sum(row["difference"] for row in paired) > 0,
        factored_fresh_noop_false_proposals_zero=all(row["factored_false_noop_proposals"] == 0 for row in paired))
    absolute = all(row["arms"]["factored"][split]["all_correct"]
                   for row in per_seed for split in ("REGRESSION", "CONFIRMATION"))
    return dict(gates=gates, comparative_gate_pass=all(gates.values()), absolute_readiness=absolute,
        paired_comparison=dict(seeds=paired, pooled_macro_denominator=2400,
            pooled_difference=sum(row["difference"] for row in paired),
            strictly_better_seeds=sum(row["difference"] > 0 for row in paired),
            tied_seeds=sum(row["difference"] == 0 for row in paired),
            worse_seeds=sum(row["difference"] < 0 for row in paired),
            flat_aux_confirmation_ceiling=all(row["flat_aux_numerator"] == 480 for row in paired)))


def _evaluation(entry, expected_rows, arm):
    keys(entry, ("records", "work", "wall_seconds"), "evaluation")
    duration(entry["wall_seconds"], "evaluation")
    require(type(entry["records"]) is list and len(entry["records"]) == 256, "complete evaluation cohort")
    scored = []
    for row, saved in zip(expected_rows, entry["records"], strict=True):
        keys(saved, ("id", "logits", "prediction"), "evaluation row")
        require(saved["id"] == row["id"], "evaluation row membership/order")
        prediction = decode(saved["logits"], arm)
        require(saved["prediction"] == prediction, "saved decision differs from actual decoded logits")
        scored.append(dict(row, logits=saved["logits"], prediction=prediction))
    expected_work = dict(forward_calls=3, rows=256,
        nonpadding_tokens=sum(len(row["text"].encode("utf-8")) + 2 for row in expected_rows))
    keys(entry["work"], expected_work, "evaluation work")
    for value in entry["work"].values():
        natural(value, "evaluation work")
    require(same(entry["work"], expected_work), "complete measured evaluation work")
    return scored


def _training(receipt, model, train_rows, fixture):
    required = ("seed", "arm", "steps", "train_rows", "training_tensors_sha256", "initial_sha256", "final_sha256",
        "weights_changed", "parameter_count", "losses", "measured_work", "optimizer_creations",
        "evaluation_calls_during_fit", "wall_seconds")
    keys(receipt, required, "training receipt")
    steps = 0 if fixture else STEPS
    for key in ("steps", "train_rows", "parameter_count", "optimizer_creations", "evaluation_calls_during_fit"):
        natural(receipt[key], "training " + key)
    require(receipt["seed"] == model["seed"] and receipt["arm"] == model["arm"] and receipt["steps"] == steps
            and receipt["train_rows"] == 64 and receipt["parameter_count"] == PARAMETERS,
            "registered training owner/budget")
    require(receipt["training_tensors_sha256"] == training_tensors_fingerprint(train_rows), "TRAIN supervision tensor binding")
    require(receipt["initial_sha256"] == model["initial_sha256"] and receipt["final_sha256"] == model["final_sha256"],
            "training/checkpoint identity")
    require(type(receipt["weights_changed"]) is bool and receipt["weights_changed"] ==
            (receipt["initial_sha256"] != receipt["final_sha256"]) and receipt["weights_changed"] == (not fixture),
            "fit changed weights / explicit zero-fit fixture")
    require(type(receipt["losses"]) is list and len(receipt["losses"]) == steps
            and all(type(value) is float and math.isfinite(value) and value >= 0 for value in receipt["losses"]),
            "complete finite training loss trace")
    expected = dict(forward_calls=steps, rows=64 * steps, backward_calls=steps, optimizer_steps=steps,
                    nonpadding_tokens=2844 * steps)
    keys(receipt["measured_work"], expected, "training work")
    for value in receipt["measured_work"].values():
        natural(value, "training work")
    require(same(receipt["measured_work"], expected) and receipt["optimizer_creations"] == int(not fixture)
            and receipt["evaluation_calls_during_fit"] == 0, "complete measured training/optimizer work")
    duration(receipt["wall_seconds"], "training")


def artifact_descriptor(name, raw):
    return dict(file=name, sha256=hashlib.sha256(raw).hexdigest(), serialized_bytes=len(raw))


def summarize(plan, dataset, training, models, evaluations, artifacts, *, expected_commit_sha, source_pins,
              allow_test_fixture=False):
    # Importing the specification is data-only. Its manifest constructs no models/tensors.
    from . import model_c355_factored_commands as science
    validate_identity(expected_commit_sha, source_pins)
    require(type(allow_test_fixture) is bool, "explicit fixture permission type")
    keys(plan, ("schema", "commit_sha", "source_pins", "test_fixture", "manifest"), "command plan")
    require(plan["schema"] == "fold-c355-command-plan-v1" and plan["commit_sha"] == expected_commit_sha
            and same(plan["source_pins"], source_pins), "execution/source plan binding")
    require(type(plan["test_fixture"]) is bool and (not plan["test_fixture"] or allow_test_fixture),
            "native verifier rejects zero-fit test fixture")
    fixture = plan["test_fixture"]
    require(same(plan["manifest"], science.manifest()), "registered prospective manifest")
    keys(dataset, ("schema", "rows", "manifest"), "dataset")
    require(dataset["schema"] == "fold-c355-command-dataset-v1" and same(dataset["rows"], data.dataset())
            and same(dataset["manifest"], data.manifest()), "complete frozen dataset membership/labels/splits")
    keys(training, ("schema", "test_fixture", "model_constructions", "records"), "training artifact")
    keys(models, ("schema", "test_fixture", "records"), "model artifact")
    keys(evaluations, ("schema", "test_fixture", "records"), "evaluation artifact")
    for value, schema in ((training, "fold-c355-selector-training-v1"), (models, "fold-c355-selector-models-v1"),
                          (evaluations, "fold-c355-command-evaluations-v1")):
        require(value["schema"] == schema and type(value["test_fixture"]) is bool and value["test_fixture"] == fixture,
                "artifact schema/fixture provenance")
        require(type(value["records"]) is list and len(value["records"]) == 15, "complete seed/arm record inventory")
    expected_constructions = dict(initial_audit=15, training=15, replay=15)
    keys(training["model_constructions"], expected_constructions, "model construction counts")
    for value in training["model_constructions"].values():
        natural(value, "model constructions")
    require(same(training["model_constructions"], expected_constructions), "actual selector construction stages")
    raw_values = (plan, dataset, training, models, evaluations)
    require(type(artifacts) is list and same(artifacts, [artifact_descriptor(name, blob(value))
        for name, value in zip(OUTPUTS[:-1], raw_values, strict=True)]), "canonical output hashes/byte inventory")
    expected_rows = evaluation_rows()
    train_rows = [row for row in dataset["rows"] if row["split"] == "TRAIN"]
    per_seed = []
    pooled = {arm: {split: [] for split in SPLITS} for arm in ARMS}
    fingerprints, max_drift, measured = {}, 0.0, Counter()
    index = 0
    for seed in SEEDS:
        seed_record = dict(seed=seed, arms={})
        initial_common = None
        for arm in ARMS:
            model, fit, evaluation = models["records"][index], training["records"][index], evaluations["records"][index]
            index += 1
            keys(model, ("seed", "arm", "initial", "final", "initial_sha256", "final_sha256", "parameter_usage",
                         "inactive_initial_sha256", "inactive_final_sha256"), "saved model")
            require(type(model["seed"]) is int and model["seed"] == seed and model["arm"] == arm,
                    "model seed/arm membership/order")
            initial_hash, final_hash = state_fingerprint(model["initial"]), state_fingerprint(model["final"])
            require(model["initial_sha256"] == initial_hash and model["final_sha256"] == final_hash,
                    "saved state fingerprint")
            require(same(model["parameter_usage"], parameter_usage(arm)), "allocated/backbone-plus-head/inactive parameter inventory")
            if initial_common is None:
                initial_common = model["initial"]
            else:
                require(same(initial_common, model["initial"]), "identical complete initial state within each paired seed")
            before, after = inactive_state(model["initial"], arm), inactive_state(model["final"], arm)
            require(same(before, after) and model["inactive_initial_sha256"] == digest(before)
                    and model["inactive_final_sha256"] == digest(after), "inactive output rows remain immutable")
            _training(fit, model, train_rows, fixture)
            keys(evaluation, ("seed", "arm", "final_sha256", "direct_before_sha256", "direct_after_sha256",
                "replay_before_sha256", "replay_after_sha256", "direct", "replay", "replay_max_abs_error"), "evaluation owner")
            require(type(evaluation["seed"]) is int and evaluation["seed"] == seed and evaluation["arm"] == arm,
                    "evaluation seed/arm membership/order")
            for name in ("final_sha256", "direct_before_sha256", "direct_after_sha256", "replay_before_sha256", "replay_after_sha256"):
                require(evaluation[name] == final_hash, "evaluation/reload state identity and immutability")
            direct = _evaluation(evaluation["direct"], expected_rows, arm)
            replay = _evaluation(evaluation["replay"], expected_rows, arm)
            drift = max(abs(left - right) for d, r in zip(direct, replay, strict=True)
                        for left, right in zip(d["logits"], r["logits"], strict=True))
            require(type(evaluation["replay_max_abs_error"]) is float and math.isfinite(drift)
                    and evaluation["replay_max_abs_error"] == drift and drift <= REPLAY_TOLERANCE,
                    "strict final JSON replay tolerance")
            require(all(d["prediction"] == r["prediction"] for d, r in zip(direct, replay, strict=True)),
                    "reloaded decoded decisions changed")
            max_drift = max(max_drift, drift)
            seed_record["arms"][arm] = {}
            for split in SPLITS:
                subset = [row for row in direct if row["split"] == split]
                seed_record["arms"][arm][split] = metrics(subset, arm)
                pooled[arm][split].extend(subset)
            for key, value in fit["measured_work"].items():
                measured["training_" + key] += value
            measured["optimizer_creations"] += fit["optimizer_creations"]
            for mode in ("direct", "replay"):
                for key, value in evaluation[mode]["work"].items():
                    measured[mode + "_" + key] += value
            fingerprints[str(seed) + "/" + arm] = dict(initial_sha256=initial_hash, final_sha256=final_hash)
        per_seed.append(seed_record)
    decision = comparative_decision(per_seed)
    work = work_inventory()
    work.update(trained_selector_owners=0 if fixture else 15,
        initial_audit_model_constructions=training["model_constructions"]["initial_audit"],
        training_model_constructions=training["model_constructions"]["training"],
        reload_model_constructions=training["model_constructions"]["replay"],
        selector_model_constructions=sum(training["model_constructions"].values()),
        optimizer_creations=measured["optimizer_creations"], training_forward_calls=measured["training_forward_calls"],
        training_backward_calls=measured["training_backward_calls"], training_optimizer_steps=measured["training_optimizer_steps"],
        training_row_presentations=measured["training_rows"], training_nonpadding_tokens=measured["training_nonpadding_tokens"],
        direct_evaluation_forwards=measured["direct_forward_calls"], direct_evaluation_rows=measured["direct_rows"],
        direct_evaluation_nonpadding_tokens=measured["direct_nonpadding_tokens"], saved_replay_forwards=measured["replay_forward_calls"],
        saved_replay_rows=measured["replay_rows"], saved_replay_nonpadding_tokens=measured["replay_nonpadding_tokens"])
    if not fixture:
        require(same(work, work_inventory()), "complete registered native work")
    return dict(schema=SUMMARY_SCHEMA, experiment_id=EXPERIMENT_ID, stage=STAGE, revision=REVISION,
        commit_sha=expected_commit_sha, source_pins=source_pins, test_fixture=fixture,
        status="TEST_FIXTURE" if fixture else "PASS" if decision["comparative_gate_pass"] else "FAIL",
        scientific_execution_valid=not fixture, **decision, metrics=dict(per_seed=per_seed,
            pooled={arm: {split: metrics(pooled[arm][split], arm) for split in SPLITS} for arm in ARMS}),
        work=work, models=dict(allocated_parameters_per_model=PARAMETERS, parameter_usage={arm: parameter_usage(arm) for arm in ARMS},
            initial_states=15, final_states=15, final_parameter_logical_bytes=15 * PARAMETERS * 8,
            all_retained_parameter_logical_bytes=30 * PARAMETERS * 8, fingerprints=fingerprints,
            replay_max_abs_error=max_drift, saved_model_json_bytes=artifacts[3]["serialized_bytes"],
            initial_state_equal_across_arms=True, inactive_rows_unchanged=True), artifacts=artifacts,
        claims=dict(primary_comparison="factored versus equal-information flat_aux on fresh confirmation",
            intervention="head loss and decoding structure; not isolated representation or parameter-count causality",
            regression_is_fresh_holdout=False, automatic_operation_adoption=False, memory_integration=False,
            full_session_noop_state_preservation=False, gate_f_passed=False, c354_verdict_changed=False,
            parent_model_training=False, parent_weight_loading=False, general_language=False,
            pure_factorization_causal_proof=False, superiority_population_significance=False,
            verification="saved schema/bytes/arithmetic reconstruction; no independent fit or neural replay",
            test_fixture_only=fixture))


def _pairs(items):
    result = {}
    for name, value in items:
        require(name not in result, "duplicate JSON object key")
        result[name] = value
    return result


def read_json(folder, name):
    require(name in OUTPUTS, "registered scientific output name")
    folder = Path(folder)
    path = folder / name
    require(path.is_file() and not path.is_symlink() and path.resolve().parent == folder.resolve(),
            "regular local scientific output")
    raw = path.read_bytes()
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                       parse_constant=lambda value: (_ for _ in ()).throw(ValueError("nonfinite JSON " + value)))
    require(blob(value) == raw, "canonical UTF-8 scientific JSON bytes")
    return value, artifact_descriptor(name, raw)


def verify_output(folder, *, expected_commit_sha, source_pins, allow_test_fixture=False):
    values, artifacts = [], []
    for name in OUTPUTS:
        value, descriptor = read_json(folder, name)
        values.append(value)
        artifacts.append(descriptor)
    rebuilt = summarize(*values[:-1], artifacts[:-1], expected_commit_sha=expected_commit_sha,
                        source_pins=source_pins, allow_test_fixture=allow_test_fixture)
    require(same(rebuilt, values[-1]), "saved summary reconstruction differs from raw evidence")
    return rebuilt
