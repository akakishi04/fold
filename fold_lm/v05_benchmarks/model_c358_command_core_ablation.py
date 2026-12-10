"""C358 V5-F paired core ablation on a prospective grouped command corpus.

Only new C358 owners are trained.  Common initial parameters are copied before
either paired fit; no accepted weights or memory sessions enter the run.  Import
performs no construction, fitting, inference or artifact IO.  The explicit
zero-fit path is software-fixture evidence and is rejected by native verification.
"""
from __future__ import annotations

from pathlib import Path
import sys
import time

import torch

from fold_lm.v05 import core_ablation_selector as selector
from . import c358_command_data as data
from . import c358_command_evidence as evidence
from . import model_c355_factored_commands as prior

# These context/serialization helpers invoke no accepted scientific runner.
torch_context, write_json = prior.torch_context, prior.write_json
EXPERIMENT_ID, STAGE, REVISION = evidence.EXPERIMENT_ID, evidence.STAGE, evidence.REVISION
SUMMARY_SCHEMA, OUTPUTS, OWN = evidence.SUMMARY_SCHEMA, evidence.OUTPUTS, evidence.OWN
LABELS, ARMS, SEEDS, STEPS = evidence.LABELS, evidence.ARMS, evidence.SEEDS, evidence.STEPS
require, blob, digest, same = evidence.require, evidence.blob, evidence.digest, evidence.same
registered_state_shapes = evidence.registered_state_shapes
work_inventory = evidence.work_inventory
verify_output = evidence.verify_output


def cases():
    """Return all ordered command rows, including explicitly secondary strata."""
    return data.dataset()


def manifest():
    return dict(experiment_id=EXPERIMENT_ID, stage=STAGE, revision=REVISION,
        arms=list(ARMS), selector_seeds=list(SEEDS), labels=list(LABELS),
        selector_configuration=selector.configuration(),
        selector_state_shapes={arm: registered_state_shapes(arm) for arm in ARMS},
        data_contract=data.manifest(), dataset_sha256=digest(data.dataset()), cases_sha256=digest(cases()),
        work=work_inventory(), selector_inputs="command UTF-8 bytes only; no labels, row IDs, split, mode, language or memory",
        primary_comparison="full versus gru_only on FRESH_FRAME: unseen frames with known operation phrases",
        secondary_comparison="FRESH_PHRASE and FRESH_BOTH are cold-semantic stress tests; DEV and exposed REGRESSION are descriptive",
        scientific_intervention="remove the iterative core while retaining identical common INITIAL embedding, causal GRU, norm and head",
        objective="both arms use C355 flat_aux, original sample weights and first flat-operation argmax",
        paired_initialization="new_pair copies all surviving initial tensors into independent storage before either fit",
        matched_budget="same 256 TRAIN rows, token order, 128 padded slots, 400 Adam updates and optimizer recipe",
        nonpadding_tokens_matched=True, parameter_budget_matched=False, compute_budget_matched=False,
        gate_is_mutation_authority=False,
        primary_gate=dict(both_arms_fit_train_every_seed=True, fresh_macro_gain_at_least_two_points=True,
            fresh_false_noop_nonincrease=True, fresh_correct_do_nonregression=True,
            fresh_contrast_pair_nonregression=True, fresh_macro_nonregression_four_seeds=True),
        train_qualification="each arm at every seed: TRAIN macro >=95% and final recorded fit loss < first recorded fit loss",
        fit_qualification_miss="valid finite execution remains valid; fixed-recipe trainability confounds transfer interpretation",
        primary_margin_percentage_points=2,
        seed_rule="full FRESH_FRAME macro numerator >= gru_only on at least four of five paired seeds",
        macro_rule="12*correct_DO + correct_NOOP; per-seed denominator 960 for each 256-row split and 240 for each 64-row split",
        absolute_readiness="all Full REGRESSION, FRESH_FRAME, FRESH_PHRASE and FRESH_BOTH labels correct across all five seeds; descriptive",
        cold_semantics_taught=False, regression_is_fresh_holdout=False,
        model_replay_tolerance=evidence.REPLAY_TOLERANCE,
        resource_scope="actual training/evaluation work and logical storage; RSS is process-lifetime high water, not an arm peak",
        parent_weight_loads=0, parent_scientific_training_steps=0, memory_session_constructions=0,
        memory_trajectory_count=0, gate_f_candidate=False, automatic_operation_adoption=False,
        supervision_input="fixed TRAIN text, executed operation and one mentioned operation; metadata is never a model input",
        post_fit_batches=[dict(split=split, start=start, stop=stop) for split, start, stop in evidence.EVAL_BATCHES],
        final_step_only=True, confirmation_tuning=False, little_endian_tensors=True,
        outputs=list(OUTPUTS), own=list(OWN))


def state_record(model):
    """Serialize either arm under its own canonical finite CPU-float64 ABI."""
    arm = getattr(model, "arm", None)
    require(arm in ARMS, "registered model state arm")
    result = {}
    for name, value in sorted(model.state_dict().items()):
        require(value.dtype == torch.float64 and value.device.type == "cpu"
                and bool(torch.isfinite(value).all()), "finite CPU float64 model state")
        result[name] = dict(dtype=str(value.dtype), shape=list(value.shape), values=value.detach().tolist())
    require(evidence.state_fingerprint(result, arm) == selector.model_fingerprint(model),
            "canonical per-arm model state/fingerprint")
    return result


def tensor_state(record, arm):
    evidence.state_fingerprint(record, arm)
    result = {name: torch.tensor(entry["values"], dtype=torch.float64, device="cpu")
              for name, entry in record.items()}
    require(selector.tensor_fingerprint(result) == evidence.state_fingerprint(record, arm),
            "exact per-arm JSON tensor reconstruction")
    return result


def evaluate(model, arm):
    """Run all 18 fixed 64-row batches; record actual token-only/core work."""
    require(type(arm) is str and arm in ARMS and getattr(model, "arm", None) == arm, "evaluation model arm")
    model.eval()
    core = selector._core(model, arm)
    result, work = [], dict(forward_calls=0, rows=0, nonpadding_tokens=0, core_calls=0)
    batch_rows = []
    all_rows = data.dataset()
    cohorts = {split: [row for row in all_rows if row["split"] == split] for split in data.SPLITS}
    memory_before = selector.process_peak_rss()

    def core_counted(_core, _args, _result):
        work["core_calls"] += 1

    core_handle = core.register_forward_hook(core_counted) if core is not None else None
    started = time.perf_counter()
    try:
        with torch.inference_mode():
            for split, start, stop in evidence.EVAL_BATCHES:
                rows = cohorts[split][start:stop]
                require(len(rows) == stop - start, "complete post-fit batch")
                tokens = selector.encode_commands([row["text"] for row in rows])
                observed = dict(calls=0)
                core_before = work["core_calls"]

                def counted(current, args, _result):
                    require(len(args) == 1 and args[0] is tokens, "evaluation sees only fixed command tokens")
                    require(not current.training and not torch.is_grad_enabled(), "evaluation mode without gradients")
                    batch_rows.append(len(tokens))
                    observed["calls"] += 1
                    work["forward_calls"] += 1
                    work["rows"] += len(tokens)
                    work["nonpadding_tokens"] += int((tokens != selector.PAD).sum())

                handle = model.register_forward_hook(counted)
                try:
                    output = model(tokens)
                finally:
                    handle.remove()
                require(observed["calls"] == 1 and isinstance(output, torch.Tensor)
                        and output.dtype == torch.float64 and output.device.type == "cpu"
                        and tuple(output.shape) == (len(rows), 11) and bool(torch.isfinite(output).all()),
                        "one complete finite evaluation batch")
                require(work["core_calls"] - core_before == selector.CORE_CALLS_PER_FORWARD[arm],
                        "actual per-batch core call count")
                for row, logits in zip(rows, output.tolist(), strict=True):
                    prediction = selector.decode(logits, arm)
                    require(prediction == evidence.decode(logits, arm), "runtime/data-only decoder agreement")
                    result.append(dict(index=len(result), id=row["id"], logits=logits, prediction=prediction))
    finally:
        if core_handle is not None:
            core_handle.remove()
    elapsed = float(time.perf_counter() - started)
    evidence.duration(elapsed, "direct or reload evaluation")
    require(len(result) == evidence.EVAL_ROWS and batch_rows == [64] * len(evidence.EVAL_BATCHES),
            "complete ordered evaluation inventory")
    return dict(records=result, work=work, batch_rows=batch_rows, wall_seconds=elapsed,
                process_memory_before=memory_before, process_memory_after=selector.process_peak_rss())


def _zero_fit_receipt(model, seed, arm, train_rows):
    """An explicit software-only receipt: no optimizer, forward, backward or fit."""
    fingerprint = selector.model_fingerprint(model)
    common = selector.common_fingerprint(model)
    before = selector.process_peak_rss()
    return dict(seed=seed, arm=arm, steps=0, train_rows=len(train_rows),
        training_tensors_sha256=evidence.training_tensors_fingerprint(train_rows),
        initial_sha256=fingerprint, final_sha256=fingerprint,
        initial_common_sha256=common, final_common_sha256=common, weights_changed=False,
        parameter_count=sum(parameter.numel() for parameter in model.parameters()), losses=[],
        model_parameter_tensor_bytes=sum(p.numel() * p.element_size() for p in model.parameters()),
        optimizer_state_logical_bytes=0, optimizer_state_tensor_count=0,
        measured_work=dict(forward_calls=0, rows=0, backward_calls=0, optimizer_steps=0,
                           nonpadding_tokens=0, core_calls=0),
        optimizer_creations=0, evaluation_calls_during_fit=0, wall_seconds=0.0,
        wall_seconds_scope="explicit software zero-fit fixture; no optimizer or neural training work",
        process_memory_before=before, process_memory_after=selector.process_peak_rss())


def run(folder, *, commit_sha, source_pins, emit=None, zero_fit=False):
    """Produce one complete paired comparison; native/default mode forbids fixtures."""
    evidence.validate_identity(commit_sha, source_pins)
    require(type(zero_fit) is bool, "explicit zero-fit fixture flag")
    require(emit is None or callable(emit), "text-only progress callback")
    require(sys.byteorder == "little", "registered tensor endian ABI")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    require(not folder.is_symlink() and all(not (folder / name).exists() and not (folder / name).is_symlink()
            for name in OUTPUTS), "fresh scientific output slots; retained evidence cannot be overwritten")
    planned = manifest()
    plan = dict(schema="fold-c358-command-plan-v1", commit_sha=commit_sha, source_pins=dict(source_pins),
                test_fixture=zero_fit, manifest=planned)
    dataset = dict(schema="fold-c358-command-dataset-v1", rows=data.dataset(), manifest=data.manifest())
    write_json(folder, OUTPUTS[0], plan)
    write_json(folder, OUTPUTS[1], dataset)
    constructions = dict(initial_audit=0, training=0, replay=0)
    initial, training_rows, model_rows, evaluation_records = {}, [], [], []

    def validate_owner(model, seed, arm):
        require(getattr(model, "seed", None) == seed and getattr(model, "arm", None) == arm
                and sum(parameter.numel() for parameter in model.parameters()) == evidence.PARAMETERS[arm],
                "complete allocated model owner")
        require({name: list(value.shape) for name, value in model.state_dict().items()} == registered_state_shapes(arm),
                "allocated owner matches per-arm state ABI")

    def create_pair(seed, stage):
        pair = selector.new_pair(seed)
        require(type(pair) is dict and tuple(pair) == ARMS, "ordered paired model owners")
        for arm in ARMS:
            validate_owner(pair[arm], seed, arm)
            constructions[stage] += 1
        require(selector.common_fingerprint(pair["full"]) == selector.common_fingerprint(pair["gru_only"]),
                "paired INITIAL common parameters must match")
        pointers = [{p.data_ptr() for p in pair[arm].parameters()} for arm in ARMS]
        require(not pointers[0] & pointers[1], "paired owners must have independent parameter storage")
        return pair

    with torch_context():
        for seed in SEEDS:
            pair = create_pair(seed, "initial_audit")
            for arm in ARMS:
                initial[(seed, arm)] = state_record(pair[arm])
            require(same(evidence.common_state(initial[(seed, "full")]),
                         evidence.common_state(initial[(seed, "gru_only")])), "audited common initial tensors")
            del pair
        for seed in SEEDS:
            # Both initial owners exist before either arm is fitted or evaluated.
            pair = create_pair(seed, "training")
            for arm in ARMS:
                require(same(state_record(pair[arm]), initial[(seed, arm)]), "fresh training pair matches initial audit")
            issued = set()

            def training_factory(requested_seed, requested_arm, *, owners=pair, expected_seed=seed, obtained=issued):
                require(requested_seed == expected_seed and requested_arm in owners and requested_arm not in obtained,
                        "one training acquisition per paired owner")
                obtained.add(requested_arm)
                return owners[requested_arm]

            for arm in ARMS:
                train_rows = data.rows("TRAIN")
                if emit is not None:
                    emit(f"[C358] seed={seed} arm={arm} phase={'test-fixture-zero-fit' if zero_fit else 'fit'} start")
                if zero_fit:
                    model = training_factory(seed, arm)
                    fit = _zero_fit_receipt(model, seed, arm, train_rows)
                else:
                    model, fit = selector.train_selector([r["text"] for r in train_rows],
                        [r["label"] for r in train_rows], [r["mentioned_operation"] for r in train_rows], seed, arm,
                        steps=STEPS, model_factory=training_factory, emit=emit)
                require(model is pair[arm] and arm in issued, "fit returned its preconstructed paired owner")
                first, final = initial[(seed, arm)], state_record(model)
                first_hash, final_hash = evidence.state_fingerprint(first, arm), evidence.state_fingerprint(final, arm)
                require(fit["initial_sha256"] == first_hash and fit["final_sha256"] == final_hash,
                        "fresh trained owner matches audited seed and retained final state")
                require(fit["initial_common_sha256"] == evidence.common_fingerprint(first)
                        and fit["final_common_sha256"] == evidence.common_fingerprint(final),
                        "common initial/final fit identity")
                inactive_before, inactive_after = evidence.inactive_state(first, arm), evidence.inactive_state(final, arm)
                require(same(inactive_before, inactive_after), "inactive intent rows or unselected route changed during fit")
                require(same(selector.parameter_usage(arm), evidence.parameter_usage(arm)), "parameter inventory agreement")
                model_rows.append(dict(seed=seed, arm=arm, initial=first, final=final,
                    initial_sha256=first_hash, final_sha256=final_hash, parameter_usage=evidence.parameter_usage(arm),
                    inactive_initial_sha256=digest(inactive_before), inactive_final_sha256=digest(inactive_after)))
                training_rows.append(fit)
                before = selector.model_fingerprint(model)
                direct = evaluate(model, arm)
                after = selector.model_fingerprint(model)
                require(before == after == final_hash, "evaluation changed final selector state")
                evaluation_records.append(dict(seed=seed, arm=arm, final_sha256=final_hash,
                    direct_before_sha256=before, direct_after_sha256=after, direct=direct))
                del model
            require(issued == set(ARMS), "both paired training owners were used exactly once")
            del training_factory, pair
        # Replay the actual bytes read from the exclusive saved-state document.
        models = dict(schema="fold-c358-selector-models-v1", test_fixture=zero_fit, records=model_rows)
        write_json(folder, OUTPUTS[3], models)
        restored, _descriptor = evidence.read_json(folder, OUTPUTS[3])
        require(same(restored, models), "saved final model document")
        for record, saved in zip(evaluation_records, restored["records"], strict=True):
            seed, arm = saved["seed"], saved["arm"]
            model = selector.CommandSelector(seed, arm)
            validate_owner(model, seed, arm)
            constructions["replay"] += 1
            model.load_state_dict(tensor_state(saved["final"], arm), strict=True)
            before = selector.model_fingerprint(model)
            replay = evaluate(model, arm)
            after = selector.model_fingerprint(model)
            require(before == after == saved["final_sha256"], "strict JSON load or replay changed selector state")
            require(len(record["direct"]["records"]) == len(replay["records"]) == evidence.EVAL_ROWS,
                    "complete final/reload decision inventory")
            drift = max(abs(left - right)
                for direct_row, replay_row in zip(record["direct"]["records"], replay["records"], strict=True)
                for left, right in zip(direct_row["logits"], replay_row["logits"], strict=True))
            require(drift <= evidence.REPLAY_TOLERANCE and all(d["prediction"] == r["prediction"]
                for d, r in zip(record["direct"]["records"], replay["records"], strict=True)),
                "final model JSON replay changed logits or actual decisions")
            record.update(replay_before_sha256=before, replay_after_sha256=after,
                          replay=replay, replay_max_abs_error=float(drift))
            if emit is not None:
                emit(f"[C358] seed={seed} arm={arm} direct_rows={record['direct']['work']['rows']} "
                     f"replay_rows={replay['work']['rows']} max_abs_error={drift:.12g}")
            del model
    owners = len(SEEDS) * len(ARMS)
    require(constructions == dict(initial_audit=owners, training=owners, replay=owners),
            "exact actual model construction inventory")
    training = dict(schema="fold-c358-selector-training-v1", test_fixture=zero_fit,
                    model_constructions=constructions, records=training_rows)
    evaluations = dict(schema="fold-c358-command-evaluations-v1", test_fixture=zero_fit, records=evaluation_records)
    write_json(folder, OUTPUTS[2], training)
    write_json(folder, OUTPUTS[4], evaluations)
    values, artifacts = [], []
    for name in OUTPUTS[:-1]:
        value, descriptor = evidence.read_json(folder, name)
        values.append(value)
        artifacts.append(descriptor)
    summary = evidence.summarize(*values, artifacts, expected_commit_sha=commit_sha, source_pins=source_pins,
                                 allow_test_fixture=zero_fit)
    write_json(folder, OUTPUTS[-1], summary)
    checked = evidence.verify_output(folder, expected_commit_sha=commit_sha, source_pins=source_pins,
                                     allow_test_fixture=zero_fit)
    require(same(summary, checked), "complete saved evidence reconstruction")
    if emit is not None:
        emit(f"[C358] scientific_status={summary['status']} comparative_gate={summary['comparative_gate_pass']} "
             f"absolute_selector_readiness={summary['absolute_readiness']}")
    return checked
