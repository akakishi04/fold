"""C357: matched command coverage without memory integration.

The native entry point trains only new C357 selectors. No inherited weights,
memory sessions or accepted scientific cohorts are loaded or rerun. Importing
this module performs no fits, model constructions, inference or artifact IO.
"""
from __future__ import annotations

from pathlib import Path
import sys
import time

import torch

from fold_lm.v05 import coverage_selector as selector
from . import c357_command_data as data
from . import c357_command_evidence as evidence
from . import model_c355_factored_commands as prior

# Identical state/tensor ABI and exclusive output names. These four helpers
# neither invoke the old runner nor open a parent checkpoint.
torch_context, state_record = prior.torch_context, prior.state_record
tensor_state, write_json = prior.tensor_state, prior.write_json

EXPERIMENT_ID, STAGE, REVISION = evidence.EXPERIMENT_ID, evidence.STAGE, evidence.REVISION
SUMMARY_SCHEMA, OUTPUTS, OWN = evidence.SUMMARY_SCHEMA, evidence.OUTPUTS, evidence.OWN
LABELS, ARMS, SEEDS, STEPS = evidence.LABELS, evidence.ARMS, evidence.SEEDS, evidence.STEPS
require, blob, digest, same = evidence.require, evidence.blob, evidence.digest, evidence.same
registered_state_shapes = evidence.registered_state_shapes
work_inventory = evidence.work_inventory
verify_output = evidence.verify_output


def cases():
    """Return all ordered selector cohorts, including repeated occurrences."""
    return data.dataset()


def manifest():
    return dict(experiment_id=EXPERIMENT_ID, stage=STAGE, revision=REVISION,
        arms=list(ARMS), selector_seeds=list(SEEDS), labels=list(LABELS),
        selector_configuration=selector.configuration(), selector_state_shapes=registered_state_shapes(),
        data_contract=data.manifest(), dataset_sha256=digest(data.dataset()), cases_sha256=digest(cases()),
        work=work_inventory(), selector_inputs="command UTF-8 bytes only, excluding labels, row IDs, split, mode, language or memory",
        primary_comparison="union versus each of repeat_a and repeat_b on new common CONFIRMATION texts",
        scientific_intervention="A+B versus A+A and B+B, same frame inventory and balanced lexical marginals",
        objective="all arms use C355 flat_aux with identical labels, row weights and first argmax",
        matched_budget="128 rows, 128 padded slots, 6128 nonpadding tokens per update and same parameter allocation",
        nonpadding_tokens_matched=True, gate_is_mutation_authority=False,
        primary_gate=dict(fresh_pooled_macro_strict_improvement=True, fresh_pooled_false_noop_nonincrease=True,
            fresh_pooled_correct_do_nonregression=True, regression_pooled_macro_nonregression=True,
            fresh_macro_at_least_control_mean_four_seeds=True),
        seed_rule="2 * union macro numerator >= repeat_a + repeat_b on CONFIRMATION for at least four of five seeds",
        macro_rule="12*correct_DO + correct_NOOP per seed, denominator 480 CONFIRMATION and 240 REGRESSION",
        absolute_readiness="every union REGRESSION and CONFIRMATION executed label correct across all five seeds",
        regression_is_fresh_holdout=False, model_replay_tolerance=evidence.REPLAY_TOLERANCE,
        parent_weight_loads=0, parent_scientific_training_steps=0, memory_session_constructions=0,
        memory_trajectory_count=0, gate_f_candidate=False, automatic_operation_adoption=False,
        supervision_input="128 ordered arm-specific TRAIN rows with executed and mentioned operation labels",
        post_fit_batches=[dict(split=split, start=start, stop=stop) for split, start, stop in evidence.EVAL_BATCHES],
        final_step_only=True, confirmation_tuning=False, little_endian_tensors=True,
        outputs=list(OUTPUTS), own=list(OWN))


def evaluate(model, arm):
    """Evaluate both TRAIN halves independently at matched positions. No output reuse."""
    require(getattr(model, "arm", None) == arm and arm in ARMS, "evaluation model arm")
    model.eval()
    result, work = [], dict(forward_calls=0, rows=0, nonpadding_tokens=0)
    seen, batch_rows = {}, []
    cohorts = {split: data.rows(split, arm) for split in data.SPLITS}
    started = time.perf_counter()
    with torch.inference_mode():
        for split, start, stop in evidence.EVAL_BATCHES:
            rows = cohorts[split][start:stop]
            require(len(rows) == stop - start, "complete post-fit batch")
            tokens = selector.encode_commands([row["text"] for row in rows])
            observed = dict(calls=0)

            def counted(_model, args, _result):
                require(len(args) == 1 and args[0] is tokens, "evaluation sees only fixed command tokens")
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
            for row, logits in zip(rows, output.tolist(), strict=True):
                prediction = selector.decode(logits, arm)
                require(prediction == evidence.decode(logits, arm), "runtime/data-only decoder agreement")
                evidence.check_repeat(seen, row["text"], row["id"], prediction, logits, len(result), arm)
                result.append(dict(index=len(result), id=row["id"], logits=logits, prediction=prediction))
    elapsed = float(time.perf_counter() - started)
    evidence.duration(elapsed, "direct or reload evaluation")
    return dict(records=result, work=work, batch_rows=batch_rows, wall_seconds=elapsed)


def _zero_fit_receipt(model, seed, arm, train_rows):
    """Explicit software-fixture receipt with no optimizer, forward, backward or fit."""
    fingerprint = selector.model_fingerprint(model)
    return dict(seed=seed, arm=arm, steps=0, train_rows=len(train_rows),
        training_tensors_sha256=evidence.training_tensors_fingerprint(train_rows),
        initial_sha256=fingerprint, final_sha256=fingerprint, weights_changed=False,
        parameter_count=sum(parameter.numel() for parameter in model.parameters()), losses=[],
        measured_work=dict(forward_calls=0, rows=0, backward_calls=0, optimizer_steps=0, nonpadding_tokens=0),
        optimizer_creations=0, evaluation_calls_during_fit=0, wall_seconds=0.0)


def run(folder, *, commit_sha, source_pins, emit=None, zero_fit=False):
    """Write one complete C357 cohort; the native/default path never permits a fixture."""
    evidence.validate_identity(commit_sha, source_pins)
    require(type(zero_fit) is bool, "explicit zero-fit fixture flag")
    require(emit is None or callable(emit), "text-only progress callback")
    require(sys.byteorder == "little", "registered tensor endian ABI")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    require(not folder.is_symlink() and all(not (folder / name).exists() and not (folder / name).is_symlink()
            for name in OUTPUTS), "fresh scientific output slots; retained evidence cannot be overwritten")
    planned = manifest()
    plan = dict(schema="fold-c357-command-plan-v1", commit_sha=commit_sha, source_pins=dict(source_pins),
                test_fixture=zero_fit, manifest=planned)
    dataset = dict(schema="fold-c357-command-dataset-v1", rows=data.dataset(), manifest=data.manifest())
    write_json(folder, OUTPUTS[0], plan)
    write_json(folder, OUTPUTS[1], dataset)
    constructions = dict(initial_audit=0, training=0, replay=0)
    initial, training_rows, model_rows, evaluation_records = {}, [], [], []

    def create(seed, arm, stage):
        model = selector.CommandSelector(seed, arm)
        constructions[stage] += 1
        require(sum(parameter.numel() for parameter in model.parameters()) == evidence.PARAMETERS,
                "complete allocated model owner")
        return model

    def training_factory(seed, arm):
        return create(seed, arm, "training")

    with torch_context():
        for seed in SEEDS:
            shared = None
            for arm in ARMS:
                model = create(seed, arm, "initial_audit")
                record = state_record(model)
                require(shared is None or same(shared, record), "identical initial seed state across all arms")
                shared = record
                initial[(seed, arm)] = record
                del model
        for seed in SEEDS:
            for arm in ARMS:
                train_rows = data.rows("TRAIN", arm)
                if emit is not None:
                    emit(f"[C357] seed={seed} arm={arm} phase={'test-fixture-zero-fit' if zero_fit else 'fit'} start")
                if zero_fit:
                    model = training_factory(seed, arm)
                    fit = _zero_fit_receipt(model, seed, arm, train_rows)
                else:
                    model, fit = selector.train_selector([r["text"] for r in train_rows],
                        [r["label"] for r in train_rows], [r["mentioned_operation"] for r in train_rows], seed, arm,
                        steps=STEPS, model_factory=training_factory, emit=emit)
                first, final = initial[(seed, arm)], state_record(model)
                first_hash, final_hash = evidence.state_fingerprint(first), evidence.state_fingerprint(final)
                require(fit["initial_sha256"] == first_hash and fit["final_sha256"] == final_hash,
                        "fresh trained owner matches audited seed and retained final state")
                inactive_before, inactive_after = evidence.inactive_state(first, arm), evidence.inactive_state(final, arm)
                require(same(inactive_before, inactive_after), "inactive output parameters changed during fit")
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
        # Read back the written model document before the reload pass.
        models = dict(schema="fold-c357-selector-models-v1", test_fixture=zero_fit, records=model_rows)
        write_json(folder, OUTPUTS[3], models)
        restored, _descriptor = evidence.read_json(folder, OUTPUTS[3])
        require(same(restored, models), "saved final model document")
        for record, saved in zip(evaluation_records, restored["records"], strict=True):
            seed, arm = saved["seed"], saved["arm"]
            model = create(seed, arm, "replay")
            model.load_state_dict(tensor_state(saved["final"]), strict=True)
            before = selector.model_fingerprint(model)
            replay = evaluate(model, arm)
            after = selector.model_fingerprint(model)
            require(before == after == saved["final_sha256"], "strict JSON load or replay changed selector state")
            drift = max(abs(left - right)
                for direct_row, replay_row in zip(record["direct"]["records"], replay["records"], strict=True)
                for left, right in zip(direct_row["logits"], replay_row["logits"], strict=True))
            require(drift <= evidence.REPLAY_TOLERANCE and all(d["prediction"] == r["prediction"]
                for d, r in zip(record["direct"]["records"], replay["records"], strict=True)),
                "final model JSON replay changed logits or actual decisions")
            record.update(replay_before_sha256=before, replay_after_sha256=after,
                          replay=replay, replay_max_abs_error=float(drift))
            if emit is not None:
                emit(f"[C357] seed={seed} arm={arm} direct_rows={record['direct']['work']['rows']} "
                     f"replay_rows={replay['work']['rows']} max_abs_error={drift:.12g}")
            del model
    owners = len(SEEDS) * len(ARMS)
    require(constructions == dict(initial_audit=owners, training=owners, replay=owners),
            "exact actual model construction inventory")
    training = dict(schema="fold-c357-selector-training-v1", test_fixture=zero_fit,
                    model_constructions=constructions, records=training_rows)
    evaluations = dict(schema="fold-c357-command-evaluations-v1", test_fixture=zero_fit, records=evaluation_records)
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
        emit(f"[C357] scientific_status={summary['status']} comparative_gate={summary['comparative_gate_pass']} "
             f"absolute_selector_readiness={summary['absolute_readiness']}")
    return checked
