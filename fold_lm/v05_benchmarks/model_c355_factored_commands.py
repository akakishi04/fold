"""C355: paired command-selector losses/decoders, without memory integration.

The native entry point trains only new C355 selectors. No inherited weights,
memory sessions or accepted scientific cohorts are loaded or rerun. Importing
this module performs no fits, model constructions, inference or artifact IO.
"""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sys
import time

import torch

from fold_lm.v05 import factored_command_selector as selector
from . import c355_command_data as data
from . import c355_command_evidence as evidence

EXPERIMENT_ID, STAGE, REVISION = evidence.EXPERIMENT_ID, evidence.STAGE, evidence.REVISION
SUMMARY_SCHEMA, OUTPUTS, OWN = evidence.SUMMARY_SCHEMA, evidence.OUTPUTS, evidence.OWN
LABELS, ARMS, SEEDS, STEPS = evidence.LABELS, evidence.ARMS, evidence.SEEDS, evidence.STEPS
require, blob, digest, same = evidence.require, evidence.blob, evidence.digest, evidence.same
registered_state_shapes = evidence.registered_state_shapes
work_inventory = evidence.work_inventory
verify_output = evidence.verify_output


def cases():
    """The sealed selector cohort; this is not a memory-trajectory case list."""
    return data.dataset()


def manifest():
    return dict(experiment_id=EXPERIMENT_ID, stage=STAGE, revision=REVISION,
        arms=list(ARMS), selector_seeds=list(SEEDS), labels=list(LABELS),
        selector_configuration=selector.configuration(), selector_state_shapes=registered_state_shapes(),
        data_contract=data.manifest(), dataset_sha256=digest(data.dataset()), cases_sha256=digest(cases()),
        work=work_inventory(), selector_inputs="command UTF-8 bytes only; no labels, row IDs, split, mode, language or memory",
        primary_comparison="factored versus flat_aux; same supervision information, paired initial state and fit budget",
        secondary_comparison="flat versus flat_aux; added mentioned-operation supervision with matching primary coefficient",
        scientific_intervention="head loss and decode structure; active output coordinates differ",
        primary_gate=dict(fresh_macro_nonregression_per_seed=True,
            fresh_pooled_macro_strict_improvement=True, factored_fresh_noop_false_proposals_zero=True),
        macro_rule="per-seed CONFIRMATION numerator = 12*correct_DO + correct_NOOP; denominator=480",
        absolute_readiness="every factored REGRESSION and CONFIRMATION executed label correct across all five seeds",
        regression_is_fresh_holdout=False, model_replay_tolerance=evidence.REPLAY_TOLERANCE,
        parent_weight_loads=0, parent_scientific_training_steps=0, memory_session_constructions=0,
        memory_trajectory_count=0, gate_f_candidate=False, automatic_operation_adoption=False,
        supervision_input="fixed 64 TRAIN texts, executed labels, mentioned-operation labels; intent derived from executed label",
        final_step_only=True, confirmation_tuning=False, little_endian_tensors=True,
        outputs=list(OUTPUTS), own=list(OWN))


@contextmanager
def torch_context():
    old_threads = torch.get_num_threads()
    try:
        torch.set_num_threads(2)
        with torch.random.fork_rng(devices=[]):
            yield
    finally:
        torch.set_num_threads(old_threads)


def state_record(model):
    result = {}
    for name, value in sorted(model.state_dict().items()):
        require(value.dtype == torch.float64 and value.device.type == "cpu"
                and bool(torch.isfinite(value).all()), "finite CPU float64 model state")
        result[name] = dict(dtype=str(value.dtype), shape=list(value.shape), values=value.detach().tolist())
    require(evidence.state_fingerprint(result) == selector.model_fingerprint(model), "canonical model state/fingerprint")
    return result


def tensor_state(record):
    evidence.state_fingerprint(record)
    return {name: torch.tensor(entry["values"], dtype=torch.float64, device="cpu")
            for name, entry in record.items()}


def evaluate(model, arm):
    """One observed forward per split. Only the text-token tensor enters forward."""
    require(getattr(model, "arm", None) == arm and arm in ARMS, "evaluation model arm")
    model.eval()
    result, work = [], dict(forward_calls=0, rows=0, nonpadding_tokens=0)
    started = time.perf_counter()
    with torch.inference_mode():
        for split in data.SPLITS:
            rows = data.rows(split)
            tokens = selector.encode_commands([row["text"] for row in rows])
            observed = dict(calls=0)

            def counted(_model, args, _result):
                require(len(args) == 1 and args[0] is tokens, "evaluation sees only fixed command tokens")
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
                result.append(dict(id=row["id"], logits=logits, prediction=prediction))
    elapsed = float(time.perf_counter() - started)
    evidence.duration(elapsed, "direct or reload evaluation")
    return dict(records=result, work=work, wall_seconds=elapsed)


def _zero_fit_receipt(model, seed, arm, train_rows):
    """Explicit software-fixture receipt: no optimizer, forward, backward or fit."""
    fingerprint = selector.model_fingerprint(model)
    return dict(seed=seed, arm=arm, steps=0, train_rows=64,
        training_tensors_sha256=evidence.training_tensors_fingerprint(train_rows),
        initial_sha256=fingerprint, final_sha256=fingerprint, weights_changed=False,
        parameter_count=sum(parameter.numel() for parameter in model.parameters()), losses=[],
        measured_work=dict(forward_calls=0, rows=0, backward_calls=0, optimizer_steps=0, nonpadding_tokens=0),
        optimizer_creations=0, evaluation_calls_during_fit=0, wall_seconds=0.0)


def write_json(folder, name, value):
    require(name in OUTPUTS, "registered scientific output")
    path = Path(folder) / name
    with path.open("xb") as stream:
        stream.write(blob(value))


def run(folder, *, commit_sha, source_pins, emit=None, zero_fit=False):
    """Write one complete C355 cohort; the native/default path never permits a fixture."""
    evidence.validate_identity(commit_sha, source_pins)
    require(type(zero_fit) is bool, "explicit zero-fit fixture flag")
    require(emit is None or callable(emit), "text-only progress callback")
    require(sys.byteorder == "little", "registered tensor endian ABI")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    require(not folder.is_symlink() and all(not (folder / name).exists() and not (folder / name).is_symlink()
            for name in OUTPUTS), "fresh scientific output slots; retained evidence cannot be overwritten")
    planned = manifest()
    plan = dict(schema="fold-c355-command-plan-v1", commit_sha=commit_sha, source_pins=dict(source_pins),
                test_fixture=zero_fit, manifest=planned)
    dataset = dict(schema="fold-c355-command-dataset-v1", rows=data.dataset(), manifest=data.manifest())
    write_json(folder, OUTPUTS[0], plan)
    write_json(folder, OUTPUTS[1], dataset)
    constructions = dict(initial_audit=0, training=0, replay=0)
    initial, training_rows, model_rows, evaluation_records = {}, [], [], []
    train_rows = data.rows("TRAIN")
    train_texts = [row["text"] for row in train_rows]
    train_labels = [row["label"] for row in train_rows]
    train_mentioned = [row["mentioned_operation"] for row in train_rows]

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
                if emit is not None:
                    emit(f"[C355] seed={seed} arm={arm} phase={'test-fixture-zero-fit' if zero_fit else 'fit'} start")
                if zero_fit:
                    model = training_factory(seed, arm)
                    fit = _zero_fit_receipt(model, seed, arm, train_rows)
                else:
                    model, fit = selector.train_selector(train_texts, train_labels, train_mentioned, seed, arm,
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
        # Reload the actual bytes, not the pre-serialization Python objects.
        models = dict(schema="fold-c355-selector-models-v1", test_fixture=zero_fit, records=model_rows)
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
                emit(f"[C355] seed={seed} arm={arm} direct_rows=256 replay_rows=256 max_abs_error={drift:.12g}")
            del model
    require(constructions == dict(initial_audit=15, training=15, replay=15), "exact actual model construction inventory")
    training = dict(schema="fold-c355-selector-training-v1", test_fixture=zero_fit,
                    model_constructions=constructions, records=training_rows)
    evaluations = dict(schema="fold-c355-command-evaluations-v1", test_fixture=zero_fit, records=evaluation_records)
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
        emit(f"[C355] scientific_status={summary['status']} comparative_gate={summary['comparative_gate_pass']} "
             f"absolute_selector_readiness={summary['absolute_readiness']}")
    return checked
