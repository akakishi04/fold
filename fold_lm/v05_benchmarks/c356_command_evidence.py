"""Strict data-only reconstruction of C356 selector evidence.

This module never constructs a neural model, makes a tensor, trains or performs
inference. Saved logits are decoded again; stored predictions and summaries are
not accepted as their own evidence. Native receipts still attest the actual fit
and live replay: this verifier does not independently redo either computation.
"""
from __future__ import annotations

from collections import Counter
import math

from . import c355_command_evidence as prior
from . import c356_command_data as data

# Both arms deliberately retain the C355 flat_aux ABI and scorer. Its helpers
# have no dependence on old command membership, model weights or fit results.
LABELS, MENTIONED_LABELS, OUTPUTS = prior.LABELS, prior.MENTIONED_LABELS, prior.OUTPUTS
require, blob, digest, same = prior.require, prior.blob, prior.digest, prior.same
keys, natural, duration, sha = prior.keys, prior.natural, prior.duration, prior.sha
registered_state_shapes, state_fingerprint = prior.registered_state_shapes, prior.state_fingerprint
training_tensors_fingerprint = prior.training_tensors_fingerprint
artifact_descriptor, read_json = prior.artifact_descriptor, prior.read_json

EXPERIMENT_ID = "C356-v5f-command-frame-transfer"
STAGE = "V5-F-COMMAND-FRAME-TRANSFER"
REVISION = "C356-R0"
SUMMARY_SCHEMA = "fold-c356-command-frame-transfer-summary-v1"
ARMS = ("original", "mixed")
SEEDS = tuple(range(356001, 356006))
OWNERS = len(SEEDS) * len(ARMS)
SPLITS = ("TRAIN", "REGRESSION", "CONFIRMATION")
STEPS, PARAMETERS, REPLAY_TOLERANCE = 400, 9323, 1e-12
OWN = ("fold_lm/v05/frame_transfer_selector.py", "fold_lm/v05_benchmarks/c356_command_data.py",
       "fold_lm/v05_benchmarks/model_c356_command_frame_transfer.py", "fold_lm/v05_benchmarks/c356_command_evidence.py",
       "tests_lm/test_v05_c356_frame_transfer_selector.py", "tests_lm/test_v05_c356_command_data.py",
       "tests_lm/test_v05_c356_command_frame_transfer_science.py", "tests_lm/test_v05_c356_command_evidence.py")


def validate_identity(commit_sha, source_pins):
    require(sha(commit_sha, 40), "scientific execution commit identity")
    require(type(source_pins) is dict and set(OWN) <= set(source_pins), "complete deciding source pin map")
    for name, value in source_pins.items():
        require(type(name) is str and bool(name) and not name.startswith(("/", "\\"))
                and "\\" not in name and ":" not in name and all(part not in ("", ".", "..")
                for part in name.split("/")) and sha(value, 40), "canonical relative source/blob pin")


def _flat_aux(arm):
    require(type(arm) is str and arm in ARMS, "registered transfer arm")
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


def evaluation_rows(arm):
    return [row for split in SPLITS for row in data.rows(split, arm)]


def _tokens(rows):
    return sum(len(row["text"].encode("utf-8")) + 2 for row in rows)


def work_inventory():
    cohorts = {arm: evaluation_rows(arm) for arm in ARMS}
    unique = len({row["text"] for rows in cohorts.values() for row in rows})
    require(unique == 288 and all(len(rows) == len({r["text"] for r in rows}) == 256
                                 for rows in cohorts.values()), "registered per-arm and overall text coverage")
    train_tokens = sum(_tokens(data.rows("TRAIN", arm)) for arm in ARMS) * STEPS * len(SEEDS)
    tokens = sum(_tokens(rows) for rows in cohorts.values()) * len(SEEDS)
    return dict(unique_commands=unique, commands_per_arm=256, train_commands=64,
        regression_commands=64, confirmation_commands=128,
        arms=list(ARMS), new_selector_seeds=list(SEEDS), trained_selector_owners=OWNERS,
        initial_audit_model_constructions=OWNERS, training_model_constructions=OWNERS,
        reload_model_constructions=OWNERS, selector_model_constructions=3 * OWNERS,
        optimizer_creations=OWNERS, training_forward_calls=OWNERS * STEPS,
        training_backward_calls=OWNERS * STEPS, training_optimizer_steps=OWNERS * STEPS,
        training_row_presentations=64 * OWNERS * STEPS, training_nonpadding_tokens=train_tokens,
        direct_evaluation_forwards=3 * OWNERS, direct_evaluation_rows=256 * OWNERS,
        direct_evaluation_nonpadding_tokens=tokens, saved_replay_forwards=3 * OWNERS,
        saved_replay_rows=256 * OWNERS, saved_replay_nonpadding_tokens=tokens,
        saved_verifier_model_constructions=0, saved_verifier_neural_forwards=0,
        parent_weight_loads=0, parent_neural_forwards=0, memory_session_constructions=0,
        memory_dispatches=0, past_scientific_cohorts_reexecuted=False)


def comparative_decision(per_seed):
    """Keep the training-data decision separate from absolute selector correctness."""
    require(type(per_seed) is list and [r["seed"] for r in per_seed] == list(SEEDS), "complete paired seeds")
    paired = []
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
        pair["difference"] = pair["mixed_numerator"] - pair["original_numerator"]
        paired.append(pair)
    pooled = {key: sum(pair[key] for pair in paired)
              for key in paired[0] if key != "seed"}
    gates = dict(fresh_macro_nonregression_per_seed=all(pair["difference"] >= 0 for pair in paired),
        fresh_pooled_macro_strict_improvement=pooled["difference"] > 0,
        fresh_pooled_false_noop_strict_reduction=(
            pooled["mixed_false_noop_proposals"] < pooled["original_false_noop_proposals"]),
        fresh_pooled_correct_do_nonregression=pooled["mixed_correct_do"] >= pooled["original_correct_do"],
        regression_pooled_macro_nonregression=(
            pooled["mixed_regression_numerator"] >= pooled["original_regression_numerator"]))
    absolute = all(row["arms"]["mixed"][split]["all_correct"]
                   for row in per_seed for split in ("REGRESSION", "CONFIRMATION"))
    return dict(gates=gates, comparative_gate_pass=all(gates.values()), absolute_readiness=absolute,
        paired_comparison=dict(seeds=paired, pooled=pooled, pooled_macro_denominator=pooled["denominator"],
            pooled_difference=pooled["difference"],
            strictly_better_seeds=sum(row["difference"] > 0 for row in paired),
            tied_seeds=sum(row["difference"] == 0 for row in paired),
            worse_seeds=sum(row["difference"] < 0 for row in paired),
            original_confirmation_ceiling=pooled["original_numerator"] == pooled["denominator"],
            mixed_fresh_false_noop_zero=pooled["mixed_false_noop_proposals"] == 0))


def _training(receipt, model, train_rows, fixture):
    required = ("seed", "arm", "steps", "train_rows", "training_tensors_sha256", "initial_sha256", "final_sha256",
        "weights_changed", "parameter_count", "losses", "measured_work", "optimizer_creations",
        "evaluation_calls_during_fit", "wall_seconds")
    keys(receipt, required, "training receipt")
    steps = 0 if fixture else STEPS
    for key in ("steps", "train_rows", "parameter_count", "optimizer_creations", "evaluation_calls_during_fit"):
        natural(receipt[key], "training " + key)
    require(type(receipt["seed"]) is int and receipt["seed"] == model["seed"] and receipt["arm"] == model["arm"] and receipt["steps"] == steps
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
    from . import model_c356_command_frame_transfer as science
    validate_identity(expected_commit_sha, source_pins)
    require(type(allow_test_fixture) is bool, "explicit fixture permission type")
    keys(plan, ("schema", "commit_sha", "source_pins", "test_fixture", "manifest"), "command plan")
    require(plan["schema"] == "fold-c356-command-plan-v1" and plan["commit_sha"] == expected_commit_sha
            and same(plan["source_pins"], source_pins), "execution/source plan binding")
    require(type(plan["test_fixture"]) is bool and (not plan["test_fixture"] or allow_test_fixture),
            "native verifier rejects zero-fit test fixture")
    fixture = plan["test_fixture"]
    require(same(plan["manifest"], science.manifest()), "registered prospective manifest")
    keys(dataset, ("schema", "rows", "manifest"), "dataset")
    require(dataset["schema"] == "fold-c356-command-dataset-v1" and same(dataset["rows"], data.dataset())
            and same(dataset["manifest"], data.manifest()), "complete frozen dataset membership/labels/splits")
    keys(training, ("schema", "test_fixture", "model_constructions", "records"), "training artifact")
    keys(models, ("schema", "test_fixture", "records"), "model artifact")
    keys(evaluations, ("schema", "test_fixture", "records"), "evaluation artifact")
    for value, schema in ((training, "fold-c356-selector-training-v1"), (models, "fold-c356-selector-models-v1"),
                          (evaluations, "fold-c356-command-evaluations-v1")):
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
            direct = prior._evaluation(evaluation["direct"], expected_rows[arm], _flat_aux(arm))
            replay = prior._evaluation(evaluation["replay"], expected_rows[arm], _flat_aux(arm))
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
        claims=dict(primary_comparison="mixed versus original training frames on fresh confirmation",
            intervention="32 paired TRAIN replacements, with different frame exposure, wording and nonpadding lengths",
            regression_is_fresh_holdout=False, automatic_operation_adoption=False, memory_integration=False,
            full_session_noop_state_preservation=False, gate_f_passed=False, c355_verdict_changed=False,
            parent_model_training=False, parent_weight_loading=False, general_language=False,
            pure_frame_diversity_causal_proof=False, superiority_population_significance=False,
            verification="saved schema/bytes/arithmetic reconstruction; no independent fit or neural replay",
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
