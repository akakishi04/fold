"""Saved-only C358 evidence reconstruction. No models, tensors or inference."""
from __future__ import annotations

from collections import Counter, defaultdict
import math

from fold_lm.v05 import core_ablation_selector as selector
from . import c355_command_evidence as shared
from . import c358_command_data as data

require, blob, digest, same = shared.require, shared.blob, shared.digest, shared.same
keys, natural, duration, sha = shared.keys, shared.natural, shared.duration, shared.sha
artifact_descriptor, read_json = shared.artifact_descriptor, shared.read_json
EXPERIMENT_ID = "C358-v5f-command-core-ablation"
STAGE = "V5-F-COMMAND-CORE-ABLATION"
REVISION = "C358-R0"
SUMMARY_SCHEMA = "fold-c358-command-core-ablation-summary-v1"
LABELS, SPLITS = data.LABELS, data.SPLITS
ARMS = ("full", "gru_only")
SEEDS = tuple(range(358001, 358006))
STEPS, OWNERS, REPLAY_TOLERANCE = 400, 10, 1e-12
PARAMETERS = {"full": 9323, "gru_only": 5995}
OUTPUTS = shared.OUTPUTS
OWN = (
    "fold_lm/v05/core_ablation_selector.py",
    "fold_lm/v05_benchmarks/c358_command_frames.py",
    "fold_lm/v05_benchmarks/c358_command_data.py",
    "fold_lm/v05_benchmarks/c358_command_evidence.py",
    "fold_lm/v05_benchmarks/model_c358_command_core_ablation.py",
    "tests_lm/test_v05_c358_core_ablation_selector.py",
    "tests_lm/test_v05_c358_command_data.py",
    "tests_lm/test_v05_c358_command_evidence.py",
    "tests_lm/test_v05_c358_command_core_ablation_science.py",
)
EVAL_BATCHES = tuple((split, start, start + 64) for split in SPLITS
                    for start in range(0, data.EXPECTED_ROWS[split], 64))
EVAL_ROWS = sum(data.EXPECTED_ROWS.values())
PRIMARY = data.PRIMARY_SPLIT


def validate_identity(commit_sha, source_pins):
    require(sha(commit_sha, 40) and type(source_pins) is dict and set(OWN) <= set(source_pins),
            "complete C358 execution/source identities")
    for name, value in source_pins.items():
        require(type(name) is str and bool(name) and not name.startswith(("/", "\\"))
                and "\\" not in name and ":" not in name
                and all(p not in ("", ".", "..") for p in name.split("/")) and sha(value, 40),
                "canonical relative source/blob pin")


def registered_state_shapes(arm):
    require(arm in ARMS, "registered C358 state arm")
    result = shared.registered_state_shapes()
    if arm == "gru_only":
        result = {k: v for k, v in result.items() if not k.startswith("backbone.core.")}
    require(sum(math.prod(v) for v in result.values()) == PARAMETERS[arm], "C358 tensor allocation")
    return result


def common_state(state):
    return {k: v for k, v in state.items() if not k.startswith("backbone.core.")}


def state_fingerprint(records, arm):
    return shared.tensor_record_fingerprint(records, registered_state_shapes(arm))


def common_fingerprint(records):
    return shared.tensor_record_fingerprint(common_state(records), registered_state_shapes("gru_only"))


def parameter_usage(arm):
    return selector.parameter_usage(arm)


def inactive_state(state, arm):
    rows = (5, 6)
    result = {name: [state[name]["values"][row] for row in rows]
              for name in ("backbone.decoder.weight", "backbone.decoder.bias")}
    if arm == "full":
        result.update({k: v for k, v in state.items() if k.startswith("backbone.core.module_set.1.")})
    return result


def decode(logits, arm):
    require(arm in ARMS, "registered C358 decode arm")
    return shared.decode(logits, "flat_aux")


def _tokens(rows):
    return sum(len(r["text"].encode("utf-8")) + 2 for r in rows)


def training_tensors_fingerprint(rows):
    require(type(rows) is list and len(rows) == data.EXPECTED_ROWS["TRAIN"]
            and all(r["split"] == "TRAIN" for r in rows), "fixed TRAIN-only tensor binding")
    values = dict(
        tokens=[[257, *r["text"].encode("utf-8"), 258,
                 *([256] * (126 - len(r["text"].encode("utf-8"))))] for r in rows],
        targets=[LABELS.index(r["label"]) for r in rows],
        intent_targets=[int(r["label"] != "NOOP") for r in rows],
        mentioned_targets=[LABELS[:-1].index(r["mentioned_operation"]) for r in rows],
        weights=[1.0 / 12.0 if r["label"] == "NOOP" else 1.0 for r in rows])
    dtypes = {k: "torch.float64" if k == "weights" else "torch.int64" for k in values}
    shapes = {k: [len(rows), 128] if k == "tokens" else [len(rows)] for k in values}
    records = {k: dict(dtype=dtypes[k], shape=shapes[k], values=v) for k, v in values.items()}
    return shared.tensor_record_fingerprint(records, shapes, dtype=dtypes)


def evaluation_rows():
    all_rows = data.dataset()
    return [r for split in SPLITS for r in all_rows if r["split"] == split]


def work_inventory():
    train = data.rows("TRAIN")
    evaluation = evaluation_rows()
    return dict(unique_commands=EVAL_ROWS, split_commands=dict(data.EXPECTED_ROWS),
        arms=list(ARMS), new_selector_seeds=list(SEEDS), trained_selector_owners=OWNERS,
        initial_audit_model_constructions=OWNERS, training_model_constructions=OWNERS,
        reload_model_constructions=OWNERS, selector_model_constructions=3 * OWNERS,
        optimizer_creations=OWNERS, training_forward_calls=OWNERS * STEPS,
        training_backward_calls=OWNERS * STEPS, training_optimizer_steps=OWNERS * STEPS,
        training_row_presentations=OWNERS * STEPS * len(train),
        training_nonpadding_tokens=OWNERS * STEPS * _tokens(train),
        training_core_calls=len(SEEDS) * STEPS * 4,
        direct_evaluation_forwards=OWNERS * len(EVAL_BATCHES), direct_evaluation_rows=OWNERS * EVAL_ROWS,
        direct_evaluation_nonpadding_tokens=OWNERS * _tokens(evaluation),
        direct_evaluation_core_calls=len(SEEDS) * len(EVAL_BATCHES) * 4,
        saved_replay_forwards=OWNERS * len(EVAL_BATCHES), saved_replay_rows=OWNERS * EVAL_ROWS,
        saved_replay_nonpadding_tokens=OWNERS * _tokens(evaluation),
        saved_replay_core_calls=len(SEEDS) * len(EVAL_BATCHES) * 4,
        saved_verifier_model_constructions=0, saved_verifier_neural_forwards=0,
        parent_weight_loads=0, parent_neural_forwards=0,
        memory_session_constructions=0, memory_dispatches=0, past_scientific_cohorts_reexecuted=False)


def metrics(rows, arm):
    require(arm in ARMS, "C358 metric arm")
    result = shared.metrics(rows, "flat_aux")
    groups = defaultdict(list)
    for row in rows:
        groups[(row.get("seed", 0), row["contrast_group_id"])].append(row)
    pair_correct = group_correct = 0
    for group in groups.values():
        require(len(group) == 4 and {r["mode"] for r in group} == set(data.MODES), "complete scored contrast quartet")
        do = next(r for r in group if r["mode"] == "DO")
        pair_correct += sum(do["prediction"] == do["label"] and r["prediction"] == r["label"]
                            for r in group if r["mode"] != "DO")
        group_correct += int(all(r["prediction"] == r["label"] for r in group))
    result.update(correct_do=sum(r["label"] != "NOOP" and r["prediction"] == r["label"] for r in rows),
        contrast_pairs=3 * len(groups), contrast_pairs_correct=pair_correct,
        contrast_groups=len(groups), contrast_groups_all_correct=group_correct)
    result["errors"] = [dict(id=r["id"], seed=r.get("seed", 0), expected=r["label"],
        actual=r["prediction"], language=r["language"], mode=r["mode"],
        mentioned_operation=r["mentioned_operation"], frame_family=r["frame_family"])
        for r in rows if r["label"] != r["prediction"]]
    result["frame_groups"] = {f: shared._simple_metrics([r for r in rows if r["frame_family"] == f])
                              for f in sorted({r["frame_family"] for r in rows})}
    return result


def comparative_decision(per_seed):
    require(type(per_seed) is list and [r["seed"] for r in per_seed] == list(SEEDS), "complete five paired seeds")
    paired = []
    fit = {}
    for entry in per_seed:
        seed = entry["seed"]
        a, b = (entry["arms"][arm][PRIMARY] for arm in ARMS)
        require(a["macro_denominator"] == b["macro_denominator"] == 960, "primary macro denominator")
        paired.append(dict(seed=seed, denominator=960,
            full_numerator=a["macro_numerator"], gru_only_numerator=b["macro_numerator"],
            difference=a["macro_numerator"] - b["macro_numerator"],
            full_false_noop=a["false_noop_proposals"], gru_only_false_noop=b["false_noop_proposals"],
            full_correct_do=a["correct_do"], gru_only_correct_do=b["correct_do"],
            full_contrast_pairs_correct=a["contrast_pairs_correct"],
            gru_only_contrast_pairs_correct=b["contrast_pairs_correct"]))
        fit[str(seed)] = {}
        for arm in ARMS:
            train = entry["arms"][arm]["TRAIN"]
            improved = entry["train_loss_improved"][arm]
            require(type(improved) is bool, "training-loss qualification flag")
            fit[str(seed)][arm] = bool(100 * train["macro_numerator"] >= 95 * train["macro_denominator"] and improved)
    pooled = {key: sum(r[key] for r in paired) for key in paired[0] if key != "seed"}
    qualified = all(v for arms in fit.values() for v in arms.values())
    gates = dict(
        both_arms_fit_train_every_seed=qualified,
        fresh_macro_gain_at_least_two_points=50 * pooled["difference"] >= pooled["denominator"],
        fresh_false_noop_nonincrease=pooled["full_false_noop"] <= pooled["gru_only_false_noop"],
        fresh_correct_do_nonregression=pooled["full_correct_do"] >= pooled["gru_only_correct_do"],
        fresh_contrast_pair_nonregression=pooled["full_contrast_pairs_correct"] >= pooled["gru_only_contrast_pairs_correct"],
        fresh_macro_nonregression_four_seeds=sum(r["difference"] >= 0 for r in paired) >= 4)
    primary_absolute = all(r["arms"]["full"][PRIMARY]["all_correct"] for r in per_seed)
    return dict(gates=gates, comparative_gate_pass=all(gates.values()),
        absolute_readiness=all(r["arms"]["full"][s]["all_correct"] for r in per_seed
                               for s in ("REGRESSION", PRIMARY, "FRESH_PHRASE", "FRESH_BOTH")),
        paired_comparison=dict(seeds=paired, pooled=pooled, train_qualification=fit,
            transfer_comparison_qualified=qualified,
            interpretation="qualified_core_contribution_test" if qualified else "fixed_recipe_trainability_confounded",
            primary_full_all_correct=primary_absolute, margin_percentage_points=2,
            seeds_full_at_least_gru=sum(r["difference"] >= 0 for r in paired)))


def validate_memory(value):
    keys(value, ("available", "bytes", "source", "scope", "per_arm_peak", "reason"), "process memory")
    require(type(value["available"]) is bool and value["scope"] == selector.MEMORY_SCOPE
            and value["per_arm_peak"] is False, "honest cumulative process-memory scope")
    if value["available"]:
        require(type(value["bytes"]) is int and value["bytes"] > 0
                and type(value["source"]) is str and bool(value["source"])
                and value["reason"] is None, "available process high-water memory")
    else:
        require(value["bytes"] is None and type(value["reason"]) is str and bool(value["reason"]),
                "unavailable process-memory measurement")


def _evaluation(entry, expected_rows, arm):
    keys(entry, ("records", "work", "wall_seconds", "batch_rows", "process_memory_before", "process_memory_after"),
         "evaluation")
    duration(entry["wall_seconds"], "evaluation")
    validate_memory(entry["process_memory_before"])
    validate_memory(entry["process_memory_after"])
    require(same(entry["batch_rows"], [stop - start for _, start, stop in EVAL_BATCHES]), "observed batch layout")
    require(type(entry["records"]) is list and len(entry["records"]) == EVAL_ROWS, "complete evaluation rows")
    scored = []
    for index, (row, saved) in enumerate(zip(expected_rows, entry["records"], strict=True)):
        keys(saved, ("index", "id", "logits", "prediction"), "evaluation row")
        require(type(saved["index"]) is int and saved["index"] == index and saved["id"] == row["id"], "row binding")
        actual = decode(saved["logits"], arm)
        require(saved["prediction"] == actual, "prediction must decode from saved raw logits")
        scored.append(dict(row, logits=saved["logits"], prediction=actual))
    expected = dict(forward_calls=len(EVAL_BATCHES), rows=EVAL_ROWS, nonpadding_tokens=_tokens(expected_rows),
                    core_calls=4 * len(EVAL_BATCHES) if arm == "full" else 0)
    require(same(entry["work"], expected) and all(type(v) is int for v in entry["work"].values()),
            "actual evaluation work")
    return scored


def _training(receipt, model, train_rows, fixture):
    required = ("seed", "arm", "steps", "train_rows", "training_tensors_sha256",
        "initial_sha256", "final_sha256", "initial_common_sha256", "final_common_sha256",
        "weights_changed", "parameter_count", "losses", "model_parameter_tensor_bytes",
        "measured_work", "optimizer_creations", "evaluation_calls_during_fit", "wall_seconds",
        "wall_seconds_scope", "process_memory_before", "process_memory_after",
        "optimizer_state_logical_bytes", "optimizer_state_tensor_count")
    keys(receipt, required, "training receipt")
    arm = model["arm"]
    steps = 0 if fixture else STEPS
    for key in ("steps", "train_rows", "parameter_count", "optimizer_creations", "evaluation_calls_during_fit",
                "model_parameter_tensor_bytes", "optimizer_state_logical_bytes", "optimizer_state_tensor_count"):
        natural(receipt[key], "training " + key)
    require(type(receipt["seed"]) is int and receipt["seed"] == model["seed"] and receipt["arm"] == arm
            and receipt["steps"] == steps and receipt["train_rows"] == len(train_rows)
            and receipt["parameter_count"] == PARAMETERS[arm], "fit owner and allocation")
    require(receipt["training_tensors_sha256"] == training_tensors_fingerprint(train_rows), "TRAIN-only supervision")
    require(receipt["initial_sha256"] == model["initial_sha256"] and receipt["final_sha256"] == model["final_sha256"]
            and receipt["initial_common_sha256"] == common_fingerprint(model["initial"])
            and receipt["final_common_sha256"] == common_fingerprint(model["final"]), "fit/checkpoint bindings")
    changed = model["initial_sha256"] != model["final_sha256"]
    require(type(receipt["weights_changed"]) is bool and receipt["weights_changed"] == changed == (not fixture),
            "fit changed parameters or explicit zero-fit fixture")
    require(type(receipt["losses"]) is list and len(receipt["losses"]) == steps
            and all(type(v) is float and math.isfinite(v) and v >= 0 for v in receipt["losses"]), "finite full loss trace")
    expected = dict(forward_calls=steps, rows=steps * len(train_rows), backward_calls=steps,
        optimizer_steps=steps, nonpadding_tokens=steps * _tokens(train_rows), core_calls=4 * steps if arm == "full" else 0)
    require(same(receipt["measured_work"], expected) and all(type(v) is int for v in receipt["measured_work"].values()),
            "complete actual training work")
    require(receipt["optimizer_creations"] == int(not fixture) and receipt["evaluation_calls_during_fit"] == 0,
            "single optimizer and no evaluation during fit")
    require(receipt["model_parameter_tensor_bytes"] == PARAMETERS[arm] * 8, "logical parameter bytes")
    tensors = len(registered_state_shapes(arm))
    if fixture:
        require(receipt["optimizer_state_logical_bytes"] == receipt["optimizer_state_tensor_count"] == 0,
                "zero-fit optimizer state")
    else:
        require(receipt["optimizer_state_tensor_count"] == 3 * tensors
                and 16 * PARAMETERS[arm] + 4 * tensors <= receipt["optimizer_state_logical_bytes"]
                    <= 16 * PARAMETERS[arm] + 8 * tensors, "complete Adam state including step counters")
    require(type(receipt["wall_seconds_scope"]) is str and bool(receipt["wall_seconds_scope"]), "fit time scope")
    duration(receipt["wall_seconds"], "training")
    validate_memory(receipt["process_memory_before"])
    validate_memory(receipt["process_memory_after"])



def summarize(plan, dataset, training, models, evaluations, artifacts, *, expected_commit_sha, source_pins,
              allow_test_fixture=False):
    from . import model_c358_command_core_ablation as science
    validate_identity(expected_commit_sha, source_pins)
    require(type(allow_test_fixture) is bool, "fixture permission")
    keys(plan, ("schema", "commit_sha", "source_pins", "test_fixture", "manifest"), "command plan")
    require(plan["schema"] == "fold-c358-command-plan-v1" and plan["commit_sha"] == expected_commit_sha
            and same(plan["source_pins"], source_pins), "plan execution/source binding")
    fixture = plan["test_fixture"]
    require(type(fixture) is bool and (not fixture or allow_test_fixture), "native rejects zero-fit fixture")
    require(same(plan["manifest"], science.manifest()), "fixed prospective manifest")
    keys(dataset, ("schema", "rows", "manifest"), "dataset")
    require(dataset["schema"] == "fold-c358-command-dataset-v1"
            and same(dataset["rows"], data.dataset()) and same(dataset["manifest"], data.manifest()),
            "sealed corpus rendering, groups and labels")
    keys(training, ("schema", "test_fixture", "model_constructions", "records"), "training artifact")
    keys(models, ("schema", "test_fixture", "records"), "model artifact")
    keys(evaluations, ("schema", "test_fixture", "records"), "evaluation artifact")
    for value, schema in ((training, "fold-c358-selector-training-v1"), (models, "fold-c358-selector-models-v1"),
                          (evaluations, "fold-c358-command-evaluations-v1")):
        require(value["schema"] == schema and type(value["test_fixture"]) is bool
                and value["test_fixture"] == fixture and type(value["records"]) is list
                and len(value["records"]) == OWNERS, "complete seed/arm artifact inventory")
    expected_constructions = dict(initial_audit=OWNERS, training=OWNERS, replay=OWNERS)
    require(same(training["model_constructions"], expected_constructions)
            and all(type(v) is int for v in training["model_constructions"].values()), "model construction stages")
    values = (plan, dataset, training, models, evaluations)
    require(same(artifacts, [artifact_descriptor(n, blob(v)) for n, v in zip(OUTPUTS[:-1], values, strict=True)]),
            "canonical raw artifact hashes and bytes")
    expected_rows, train_rows = evaluation_rows(), data.rows("TRAIN")
    per_seed, fingerprints = [], {}
    pooled = {arm: {split: [] for split in SPLITS} for arm in ARMS}
    measured, max_drift, index = Counter(), 0.0, 0
    resources = {arm: [] for arm in ARMS}
    for seed in SEEDS:
        entry = dict(seed=seed, arms={}, train_loss_improved={})
        initial_common = None
        for arm in ARMS:
            model, fit, evaluation = (obj["records"][index] for obj in (models, training, evaluations))
            index += 1
            keys(model, ("seed", "arm", "initial", "final", "initial_sha256", "final_sha256",
                "parameter_usage", "inactive_initial_sha256", "inactive_final_sha256"), "saved model")
            require(type(model["seed"]) is int and model["seed"] == seed and model["arm"] == arm, "model order")
            initial_hash = state_fingerprint(model["initial"], arm)
            final_hash = state_fingerprint(model["final"], arm)
            require(model["initial_sha256"] == initial_hash and model["final_sha256"] == final_hash,
                    "saved initial/final model identity")
            require(same(model["parameter_usage"], parameter_usage(arm)), "per-arm allocation and selected path")
            common = common_state(model["initial"])
            require(initial_common is None or same(common, initial_common), "identical surviving initial weights")
            initial_common = common
            before, after = inactive_state(model["initial"], arm), inactive_state(model["final"], arm)
            require(same(before, after) and model["inactive_initial_sha256"] == digest(before)
                    and model["inactive_final_sha256"] == digest(after), "unused output rows and route unchanged")
            _training(fit, model, train_rows, fixture)
            entry["train_loss_improved"][arm] = bool(len(fit["losses"]) >= 2 and fit["losses"][-1] < fit["losses"][0])
            keys(evaluation, ("seed", "arm", "final_sha256", "direct_before_sha256", "direct_after_sha256",
                "replay_before_sha256", "replay_after_sha256", "direct", "replay", "replay_max_abs_error"),
                "evaluation owner")
            require(type(evaluation["seed"]) is int and evaluation["seed"] == seed and evaluation["arm"] == arm,
                    "evaluation owner order")
            for key in ("final_sha256", "direct_before_sha256", "direct_after_sha256",
                        "replay_before_sha256", "replay_after_sha256"):
                require(evaluation[key] == final_hash, "evaluation state preservation")
            direct = _evaluation(evaluation["direct"], expected_rows, arm)
            replay = _evaluation(evaluation["replay"], expected_rows, arm)
            drift = max(abs(a - b) for x, y in zip(direct, replay, strict=True)
                        for a, b in zip(x["logits"], y["logits"], strict=True))
            require(type(evaluation["replay_max_abs_error"]) is float and math.isfinite(drift)
                    and evaluation["replay_max_abs_error"] == drift and drift <= REPLAY_TOLERANCE,
                    "strict final JSON reload")
            require(all(x["prediction"] == y["prediction"] for x, y in zip(direct, replay, strict=True)),
                    "replay decisions unchanged")
            max_drift = max(max_drift, drift)
            direct = [dict(r, seed=seed) for r in direct]
            entry["arms"][arm] = {}
            for split in SPLITS:
                part = [r for r in direct if r["split"] == split]
                entry["arms"][arm][split] = metrics(part, arm)
                pooled[arm][split].extend(part)
            for key, value in fit["measured_work"].items():
                measured["training_" + key] += value
            measured["optimizer_creations"] += fit["optimizer_creations"]
            for mode in ("direct", "replay"):
                for key, value in evaluation[mode]["work"].items():
                    measured[mode + "_" + key] += value
            fingerprints[f"{seed}/{arm}"] = dict(initial_sha256=initial_hash, final_sha256=final_hash,
                                                 initial_common_sha256=common_fingerprint(model["initial"]))
            resources[arm].append(dict(seed=seed, training_seconds=fit["wall_seconds"],
                training_seconds_scope=fit["wall_seconds_scope"],
                direct_evaluation_seconds=evaluation["direct"]["wall_seconds"],
                replay_evaluation_seconds=evaluation["replay"]["wall_seconds"],
                parameter_logical_bytes=fit["model_parameter_tensor_bytes"],
                optimizer_state_logical_bytes=fit["optimizer_state_logical_bytes"],
                final_state_json_bytes=len(blob(model["final"])),
                fit_memory_before=fit["process_memory_before"], fit_memory_after=fit["process_memory_after"],
                direct_memory_after=evaluation["direct"]["process_memory_after"],
                replay_memory_after=evaluation["replay"]["process_memory_after"]))
        per_seed.append(entry)
    decision = comparative_decision(per_seed)
    work = work_inventory()
    work.update(trained_selector_owners=0 if fixture else OWNERS,
        optimizer_creations=measured["optimizer_creations"], training_forward_calls=measured["training_forward_calls"],
        training_backward_calls=measured["training_backward_calls"], training_optimizer_steps=measured["training_optimizer_steps"],
        training_row_presentations=measured["training_rows"], training_nonpadding_tokens=measured["training_nonpadding_tokens"],
        training_core_calls=measured["training_core_calls"],
        direct_evaluation_forwards=measured["direct_forward_calls"], direct_evaluation_rows=measured["direct_rows"],
        direct_evaluation_nonpadding_tokens=measured["direct_nonpadding_tokens"],
        direct_evaluation_core_calls=measured["direct_core_calls"], saved_replay_forwards=measured["replay_forward_calls"],
        saved_replay_rows=measured["replay_rows"], saved_replay_nonpadding_tokens=measured["replay_nonpadding_tokens"],
        saved_replay_core_calls=measured["replay_core_calls"])
    if not fixture:
        require(same(work, work_inventory()), "complete native work matches fixed budget")
    retained_bytes = len(SEEDS) * sum(PARAMETERS.values()) * 8
    return dict(schema=SUMMARY_SCHEMA, experiment_id=EXPERIMENT_ID, stage=STAGE, revision=REVISION,
        commit_sha=expected_commit_sha, source_pins=source_pins, test_fixture=fixture,
        status="TEST_FIXTURE" if fixture else "PASS" if decision["comparative_gate_pass"] else "FAIL",
        scientific_execution_valid=not fixture, **decision,
        metrics=dict(per_seed=per_seed, pooled={a: {s: metrics(pooled[a][s], a) for s in SPLITS} for a in ARMS}),
        work=work, models=dict(allocated_parameters_per_model=dict(PARAMETERS),
            parameter_usage={a: parameter_usage(a) for a in ARMS},
            initial_states=OWNERS, final_states=OWNERS, final_parameter_logical_bytes=retained_bytes,
            all_retained_parameter_logical_bytes=2 * retained_bytes, fingerprints=fingerprints,
            replay_max_abs_error=max_drift, saved_model_json_bytes=artifacts[3]["serialized_bytes"],
            initial_common_state_equal_across_arms=True, inactive_rows_unchanged=True,
            unused_route_parameters_unchanged=True),
        resources=dict(per_arm=resources, memory_scope=selector.MEMORY_SCOPE,
            isolated_per_arm_peak_ram_measured=False, device="cpu", gpu_used=False,
            timing_scope="instrumented fixed-order work; full before gru_only; not an isolated speed benchmark"),
        artifacts=artifacts,
        claims=dict(primary_comparison="full versus core-free common-initial GRU on unseen command frames",
            intervention="remove core parameters and computation; same surviving initial state, TRAIN and recipe",
            regression_is_fresh_holdout=False, automatic_operation_adoption=False, memory_integration=False,
            full_session_noop_state_preservation=False, gate_f_passed=False, c357_verdict_changed=False,
            parent_model_training=False, parent_weight_loading=False, general_language=False,
            parameter_matched=False, compute_matched=False, pure_core_causal_proof=False,
            superiority_population_significance=False, cold_phrase_semantics_taught=False,
            verification="saved canonical bytes and arithmetic; no independent fitting or neural replay",
            test_fixture_only=fixture))


def verify_output(folder, *, expected_commit_sha, source_pins, allow_test_fixture=False):
    values, artifacts = [], []
    for name in OUTPUTS:
        value, descriptor = read_json(folder, name)
        values.append(value)
        artifacts.append(descriptor)
    rebuilt = summarize(*values[:-1], artifacts[:-1], expected_commit_sha=expected_commit_sha,
                        source_pins=source_pins, allow_test_fixture=allow_test_fixture)
    require(same(rebuilt, values[-1]), "saved summary differs from canonical evidence reconstruction")
    return rebuilt
