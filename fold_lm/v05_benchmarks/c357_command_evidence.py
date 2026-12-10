"""Strict data-only reconstruction of C357 selector evidence.

This module never constructs a neural model, makes a tensor, trains or performs
inference. Saved logits are decoded again; stored predictions and summaries are
not accepted as their own evidence. Native receipts still attest the actual fit
and live replay: this verifier does not independently redo either computation.
"""
from __future__ import annotations

from collections import Counter
import math

from . import c355_command_evidence as prior
from . import c357_command_data as data

# All arms deliberately retain the C355 flat_aux ABI and scorer. Its helpers
# have no dependence on old command membership, model weights or fit results.
LABELS, MENTIONED_LABELS, OUTPUTS = prior.LABELS, prior.MENTIONED_LABELS, prior.OUTPUTS
require, blob, digest, same = prior.require, prior.blob, prior.digest, prior.same
keys, natural, duration, sha = prior.keys, prior.natural, prior.duration, prior.sha
registered_state_shapes, state_fingerprint = prior.registered_state_shapes, prior.state_fingerprint
artifact_descriptor, read_json = prior.artifact_descriptor, prior.read_json

EXPERIMENT_ID = "C357-v5f-command-coverage"
STAGE = "V5-F-COMMAND-COVERAGE"
REVISION = "C357-R1"
SUMMARY_SCHEMA = "fold-c357-command-coverage-summary-v1"
ARMS = ("repeat_a", "repeat_b", "union")
CONTROLS = ARMS[:2]
TRAIN_ROWS, EVAL_ROWS = 128, 320
# Post-fit only. Both TRAIN halves occupy the same positions in independent calls.
EVAL_BATCHES = (("TRAIN", 0, 64), ("TRAIN", 64, 128), ("REGRESSION", 0, 64), ("CONFIRMATION", 0, 128))
SEEDS = tuple(range(357001, 357006))
OWNERS = len(SEEDS) * len(ARMS)
SPLITS = ("TRAIN", "REGRESSION", "CONFIRMATION")
STEPS, PARAMETERS, REPLAY_TOLERANCE = 400, 9323, 1e-12
OWN = ("fold_lm/v05/coverage_selector.py", "fold_lm/v05_benchmarks/c357_command_data.py",
       "fold_lm/v05_benchmarks/model_c357_command_coverage.py", "fold_lm/v05_benchmarks/c357_command_evidence.py",
       "tests_lm/test_v05_c357_coverage_selector.py", "tests_lm/test_v05_c357_command_data.py",
       "tests_lm/test_v05_c357_command_coverage_science.py", "tests_lm/test_v05_c357_command_evidence.py")


def validate_identity(commit_sha, source_pins):
    require(sha(commit_sha, 40), "scientific execution commit identity")
    require(type(source_pins) is dict and set(OWN) <= set(source_pins), "complete deciding source pin map")
    for name, value in source_pins.items():
        require(type(name) is str and bool(name) and not name.startswith(("/", "\\"))
                and "\\" not in name and ":" not in name and all(part not in ("", ".", "..")
                for part in name.split("/")) and sha(value, 40), "canonical relative source/blob pin")


def _flat_aux(arm):
    require(type(arm) is str and arm in ARMS, "registered coverage arm")
    return "flat_aux"


def parameter_usage(arm):
    return prior.parameter_usage(_flat_aux(arm))


def inactive_state(state, arm):
    return prior.inactive_state(state, _flat_aux(arm))


def decode(logits, arm):
    return prior.decode(logits, _flat_aux(arm))


def metrics(rows, arm):
    result = prior.metrics(rows, _flat_aux(arm))
    result["correct_do"] = sum(result["confusion"][label][label] for label in MENTIONED_LABELS)
    return result


def training_tensors_fingerprint(rows):
    require(type(rows) is list and len(rows) == TRAIN_ROWS and all(row["split"] == "TRAIN" for row in rows),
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
    shapes = {name: [TRAIN_ROWS, 128] if name == "tokens" else [TRAIN_ROWS] for name in values}
    records = {name: dict(dtype=dtypes[name], shape=shapes[name], values=value) for name, value in values.items()}
    return prior.tensor_record_fingerprint(records, shapes, dtype=dtypes)


def evaluation_rows(arm):
    return [row for split in SPLITS for row in data.rows(split, arm)]


def _tokens(rows):
    return sum(len(row["text"].encode("utf-8")) + 2 for row in rows)


def work_inventory():
    cohorts = {arm: evaluation_rows(arm) for arm in ARMS}
    unique = len({row["text"] for rows in cohorts.values() for row in rows})
    batches = {arm: data.rows("TRAIN", arm) for arm in ARMS}
    a, b = (batches[arm][:TRAIN_ROWS // 2] for arm in CONTROLS)
    require(same(batches, dict(repeat_a=a + a, repeat_b=b + b, union=a + b)),
            "ordered complementary and repeated training halves")
    require(unique == EVAL_ROWS and all(len(rows) == EVAL_ROWS for rows in cohorts.values())
            and len({row["id"] for row in cohorts["union"]}) == EVAL_ROWS
            and len({row["text"] for row in cohorts["union"]}) == EVAL_ROWS,
            "unique union texts and row IDs including both out-of-fit splits")
    require(all(len(rows) == TRAIN_ROWS and _tokens(rows) == 6128 for rows in batches.values()),
            "matched training rows and nonpadding tokens")
    train_tokens = sum(_tokens(data.rows("TRAIN", arm)) for arm in ARMS) * STEPS * len(SEEDS)
    tokens = sum(_tokens(rows) for rows in cohorts.values()) * len(SEEDS)
    return dict(unique_commands=unique, commands_per_arm=EVAL_ROWS, train_commands=TRAIN_ROWS,
        distinct_train_commands={arm: len({r["text"] for r in batch}) for arm, batch in batches.items()},
        regression_commands=64, confirmation_commands=128,
        arms=list(ARMS), new_selector_seeds=list(SEEDS), trained_selector_owners=OWNERS,
        initial_audit_model_constructions=OWNERS, training_model_constructions=OWNERS,
        reload_model_constructions=OWNERS, selector_model_constructions=3 * OWNERS,
        optimizer_creations=OWNERS, training_forward_calls=OWNERS * STEPS,
        training_backward_calls=OWNERS * STEPS, training_optimizer_steps=OWNERS * STEPS,
        training_row_presentations=TRAIN_ROWS * OWNERS * STEPS, training_nonpadding_tokens=train_tokens,
        direct_evaluation_forwards=len(EVAL_BATCHES) * OWNERS, direct_evaluation_rows=EVAL_ROWS * OWNERS,
        direct_evaluation_nonpadding_tokens=tokens, saved_replay_forwards=len(EVAL_BATCHES) * OWNERS,
        saved_replay_rows=EVAL_ROWS * OWNERS, saved_replay_nonpadding_tokens=tokens,
        saved_verifier_model_constructions=0, saved_verifier_neural_forwards=0,
        parent_weight_loads=0, parent_neural_forwards=0, memory_session_constructions=0,
        memory_dispatches=0, past_scientific_cohorts_reexecuted=False)


def comparative_decision(per_seed):
    """Keep the training-data decision separate from absolute selector correctness."""
    require(type(per_seed) is list and [r["seed"] for r in per_seed] == list(SEEDS), "complete paired seeds")
    paired = []
    differences = ("numerator", "false_noop_proposals", "correct_do", "regression_numerator")
    for row in per_seed:
        pair = dict(seed=row["seed"], denominator=480, regression_denominator=240)
        for arm in ARMS:
            fresh = row["arms"][arm]["CONFIRMATION"]
            regression = row["arms"][arm]["REGRESSION"]
            require(fresh["macro_denominator"] == 480 and regression["macro_denominator"] == 240,
                    "paired per-seed class macro denominators")
            pair[arm + "_numerator"] = fresh["macro_numerator"]
            pair[arm + "_false_noop_proposals"] = fresh["false_noop_proposals"]
            pair[arm + "_correct_do"] = fresh["correct_do"]
            pair[arm + "_regression_numerator"] = regression["macro_numerator"]
        for control in CONTROLS:
            for field in differences:
                pair["union_minus_" + control + "_" + field] = pair["union_" + field] - pair[control + "_" + field]
        pair["twice_union_minus_controls"] = (2 * pair["union_numerator"] - pair["repeat_a_numerator"]
                                               - pair["repeat_b_numerator"])
        paired.append(pair)
    pooled = {key: sum(pair[key] for pair in paired) for key in paired[0] if key != "seed"}
    noninferior = sum(pair["twice_union_minus_controls"] >= 0 for pair in paired)
    gates = dict(
        fresh_pooled_macro_strict_improvement=all(
            pooled["union_numerator"] > pooled[c + "_numerator"] for c in CONTROLS),
        fresh_pooled_false_noop_nonincrease=all(
            pooled["union_false_noop_proposals"] <= pooled[c + "_false_noop_proposals"] for c in CONTROLS),
        fresh_pooled_correct_do_nonregression=all(
            pooled["union_correct_do"] >= pooled[c + "_correct_do"] for c in CONTROLS),
        regression_pooled_macro_nonregression=all(
            pooled["union_regression_numerator"] >= pooled[c + "_regression_numerator"] for c in CONTROLS),
        fresh_macro_at_least_control_mean_four_seeds=noninferior >= 4)
    absolute = all(row["arms"]["union"][split]["all_correct"]
                   for row in per_seed for split in ("REGRESSION", "CONFIRMATION"))
    return dict(gates=gates, comparative_gate_pass=all(gates.values()), absolute_readiness=absolute,
        paired_comparison=dict(seeds=paired, pooled=pooled, pooled_macro_denominator=pooled["denominator"],
            seeds_at_least_control_mean=noninferior,
            control_confirmation_ceiling={c: pooled[c + "_numerator"] == pooled["denominator"] for c in CONTROLS},
            union_fresh_false_noop_zero=pooled["union_false_noop_proposals"] == 0))


def check_repeat(seen, text, row_id, prediction, logits, index, arm):
    """Demand exact canonical agreement even below the separate JSON replay tolerance."""
    binding = (row_id, prediction, logits)
    previous, first = seen.setdefault(text, (binding, index))
    if not same(previous, binding):
        delta = max(abs(x - y) for x, y in zip(previous[2], logits, strict=True))
        raise ValueError(f"inconsistent repeated text evidence arm={arm} positions={first},{index} "
                         f"same_id={previous[0] == row_id} same_prediction={previous[1] == prediction} "
                         f"max_abs_error={delta:.17g}")


def _evaluation(entry, expected_rows, arm):
    """Bind each occurrence by position, including both copies of each repeated command."""
    keys(entry, ("records", "work", "wall_seconds", "batch_rows"), "evaluation")
    require(same(entry["batch_rows"], [stop - start for _, start, stop in EVAL_BATCHES]),
            "measured post-fit evaluation batch layout")
    duration(entry["wall_seconds"], "evaluation")
    require(type(entry["records"]) is list and len(entry["records"]) == len(expected_rows) == EVAL_ROWS,
            "complete evaluation cohort")
    scored, seen = [], {}
    for index, (row, saved) in enumerate(zip(expected_rows, entry["records"], strict=True)):
        keys(saved, ("index", "id", "logits", "prediction"), "evaluation row")
        require(type(saved["index"]) is int and saved["index"] == index and saved["id"] == row["id"],
                "evaluation row membership/order")
        prediction = decode(saved["logits"], arm)
        require(saved["prediction"] == prediction, "saved decision differs from actual decoded logits")
        check_repeat(seen, row["text"], row["id"], prediction, saved["logits"], index, arm)
        scored.append(dict(row, logits=saved["logits"], prediction=prediction))
    expected_work = dict(forward_calls=len(EVAL_BATCHES), rows=EVAL_ROWS, nonpadding_tokens=_tokens(expected_rows))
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
    require(type(receipt["seed"]) is int and receipt["seed"] == model["seed"] and receipt["arm"] == model["arm"] and receipt["steps"] == steps
            and receipt["train_rows"] == TRAIN_ROWS and receipt["parameter_count"] == PARAMETERS,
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
    expected = dict(forward_calls=steps, rows=TRAIN_ROWS * steps, backward_calls=steps, optimizer_steps=steps,
                    nonpadding_tokens=_tokens(train_rows) * steps)
    keys(receipt["measured_work"], expected, "training work")
    for value in receipt["measured_work"].values():
        natural(value, "training work")
    require(same(receipt["measured_work"], expected) and receipt["optimizer_creations"] == int(not fixture)
            and receipt["evaluation_calls_during_fit"] == 0, "complete measured training/optimizer work")
    duration(receipt["wall_seconds"], "training")


def summarize(plan, dataset, training, models, evaluations, artifacts, *, expected_commit_sha, source_pins,
              allow_test_fixture=False):
    # Importing the specification is data-only. Its manifest constructs no models/tensors.
    from . import model_c357_command_coverage as science
    validate_identity(expected_commit_sha, source_pins)
    require(type(allow_test_fixture) is bool, "explicit fixture permission type")
    keys(plan, ("schema", "commit_sha", "source_pins", "test_fixture", "manifest"), "command plan")
    require(plan["schema"] == "fold-c357-command-plan-v1" and plan["commit_sha"] == expected_commit_sha
            and same(plan["source_pins"], source_pins), "execution/source plan binding")
    require(type(plan["test_fixture"]) is bool and (not plan["test_fixture"] or allow_test_fixture),
            "native verifier rejects zero-fit test fixture")
    fixture = plan["test_fixture"]
    require(same(plan["manifest"], science.manifest()), "registered prospective manifest")
    keys(dataset, ("schema", "rows", "manifest"), "dataset")
    require(dataset["schema"] == "fold-c357-command-dataset-v1" and same(dataset["rows"], data.dataset())
            and same(dataset["manifest"], data.manifest()), "complete frozen dataset membership/labels/splits")
    keys(training, ("schema", "test_fixture", "model_constructions", "records"), "training artifact")
    keys(models, ("schema", "test_fixture", "records"), "model artifact")
    keys(evaluations, ("schema", "test_fixture", "records"), "evaluation artifact")
    for value, schema in ((training, "fold-c357-selector-training-v1"), (models, "fold-c357-selector-models-v1"),
                          (evaluations, "fold-c357-command-evaluations-v1")):
        require(value["schema"] == schema and type(value["test_fixture"]) is bool and value["test_fixture"] == fixture,
                "artifact schema/fixture provenance")
        require(type(value["records"]) is list and len(value["records"]) == OWNERS, "complete seed/arm record inventory")
    expected_constructions = dict(initial_audit=OWNERS, training=OWNERS, replay=OWNERS)
    keys(training["model_constructions"], expected_constructions, "model construction counts")
    for value in training["model_constructions"].values():
        natural(value, "model constructions")
    require(same(training["model_constructions"], expected_constructions), "actual selector construction stages")
    raw_values = (plan, dataset, training, models, evaluations)
    require(type(artifacts) is list and same(artifacts, [artifact_descriptor(name, blob(value))
        for name, value in zip(OUTPUTS[:-1], raw_values, strict=True)]), "canonical output hashes/byte inventory")
    expected_rows = {arm: evaluation_rows(arm) for arm in ARMS}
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
            _training(fit, model, dataset["rows"][arm], fixture)
            keys(evaluation, ("seed", "arm", "final_sha256", "direct_before_sha256", "direct_after_sha256",
                "replay_before_sha256", "replay_after_sha256", "direct", "replay", "replay_max_abs_error"), "evaluation owner")
            require(type(evaluation["seed"]) is int and evaluation["seed"] == seed and evaluation["arm"] == arm,
                    "evaluation seed/arm membership/order")
            for name in ("final_sha256", "direct_before_sha256", "direct_after_sha256", "replay_before_sha256", "replay_after_sha256"):
                require(evaluation[name] == final_hash, "evaluation/reload state identity and immutability")
            direct = _evaluation(evaluation["direct"], expected_rows[arm], arm)
            replay = _evaluation(evaluation["replay"], expected_rows[arm], arm)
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
    work.update(trained_selector_owners=0 if fixture else OWNERS,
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
            initial_states=OWNERS, final_states=OWNERS, final_parameter_logical_bytes=OWNERS * PARAMETERS * 8,
            all_retained_parameter_logical_bytes=2 * OWNERS * PARAMETERS * 8, fingerprints=fingerprints,
            replay_max_abs_error=max_drift, saved_model_json_bytes=artifacts[3]["serialized_bytes"],
            initial_state_equal_across_arms=True, inactive_rows_unchanged=True), artifacts=artifacts,
        claims=dict(primary_comparison="union versus each repeated half on fresh confirmation",
            intervention="128 distinct combinations versus 64 repeated twice, same frame inventory and token budget",
            regression_is_fresh_holdout=False, automatic_operation_adoption=False, memory_integration=False,
            full_session_noop_state_preservation=False, gate_f_passed=False, c356_verdict_changed=False,
            parent_model_training=False, parent_weight_loading=False, general_language=False,
            pure_coverage_causal_proof=False, superiority_population_significance=False,
            verification="saved schema/bytes/arithmetic reconstruction without an independent fit or neural replay",
            test_fixture_only=fixture))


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
