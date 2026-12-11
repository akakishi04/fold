"""C360 registered causal byte-LM producer with saved-only reconstruction.

All nine new owners finish and their final JSON states are frozen before any
INITIAL/FINAL evaluation.  The midpoint is a same-owner JSON continuation, not
an extra fit.  Raw logits remain local.  Import performs no scientific work.
"""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import hashlib
import os
import re
import sys
import time

import numpy as np
import torch

from fold_lm.v05 import causal_byte_core_ablation as model_api
from . import c360_wikitext_data as data
from . import c360_core_evidence as evidence

EXPERIMENT_ID, STAGE, REVISION = evidence.EXPERIMENT_ID, evidence.STAGE, evidence.REVISION
SEEDS, SPLITS, PHASES = evidence.SEEDS, evidence.SPLITS, evidence.PHASES
ARMS = model_api.ARMS
require, digest = model_api.require, model_api.digest


def specification():
    return evidence.specification()


def _write_json(path, value):
    raw = model_api.blob(value)
    with Path(path).open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return _descriptor(path)


def _descriptor(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), "regular new evidence file")
    return dict(path=path.name, sha256=evidence.sha256_file(path), bytes=path.stat().st_size)


def _peak_process_rss():
    """Cumulative process high-water mark, not isolated model RAM."""
    value = dict(available=False, bytes=None,
        scope="process-lifetime cumulative high-water RSS, including prior fits and verification",
        per_model_peak=False, source=None, reason=None)
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class Counters(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                    (name, ctypes.c_size_t) for name in (
                        "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                        "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                        "PagefileUsage", "PeakPagefileUsage")]

            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.GetCurrentProcess.argtypes = ()
            kernel.GetCurrentProcess.restype = wintypes.HANDLE
            read = ctypes.WinDLL("psapi", use_last_error=True).GetProcessMemoryInfo
            read.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
            read.restype = wintypes.BOOL
            counters = Counters(); counters.cb = ctypes.sizeof(counters)
            if not read(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
                raise OSError(ctypes.get_last_error(), "GetProcessMemoryInfo failed")
            measured, source = int(counters.PeakWorkingSetSize), "Windows PeakWorkingSetSize"
        elif sys.platform.startswith("linux") or sys.platform == "darwin":
            import resource
            measured = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
            measured *= 1 if sys.platform == "darwin" else 1024
            source = "getrusage(RUSAGE_SELF).ru_maxrss"
        else:
            value["reason"] = "unsupported platform: " + sys.platform
            return value
        require(measured > 0, "positive observed RSS")
        value.update(available=True, bytes=measured, source=source)
    except (ImportError, AttributeError, ValueError, OverflowError, OSError) as exc:
        value["reason"] = type(exc).__name__ + ": " + str(exc)
    return value


def _export_logits(folder, model, windows, seed, arm, phase, split):
    require(model.seed == seed and model.arm == arm and phase in PHASES and split in SPLITS,
            "registered evaluation owner and phase identity")
    name = f"seed-{seed}-{arm}-{phase}-{split.lower()}.f64"
    path = folder / name
    before = digest(model_api.state_record(model))
    start_calls = model.forward_calls
    start_core_calls = model.core_calls
    rows = 0
    window_ids = []
    started = time.perf_counter()
    with path.open("xb") as stream:
        for output, targets, identities in model_api.evaluate_windows(model, windows):
            raw = output.numpy().astype("<f8", copy=False).tobytes(order="C")
            require(len(raw) == len(targets) * model_api.VOCAB * 8, "complete raw logits batch")
            stream.write(raw)
            rows += len(targets)
            window_ids.extend(identities)
        stream.flush()
        os.fsync(stream.fileno())
    require(before == digest(model_api.state_record(model)), "evaluation must not mutate model state")
    descriptor = _descriptor(path)
    require(descriptor["bytes"] == rows * model_api.VOCAB * 8, "raw logits exact length")
    return dict(seed=seed, arm=arm, phase=phase, split=split, logits_file=name,
        shape=[rows, model_api.VOCAB], dtype="<f8", sha256=descriptor["sha256"],
        bytes=descriptor["bytes"], window_ids=window_ids, replay=None,
        forwards=model.forward_calls - start_calls, core_calls=model.core_calls - start_core_calls,
        state_sha256=before,
        wall_seconds=time.perf_counter() - started), descriptor


def _replay_logits(folder, model, windows, record):
    before = digest(model_api.state_record(model))
    require((model.seed, model.arm, record["phase"]) == (record["seed"], record["arm"], "final")
            and before == record["state_sha256"], "replay owner matches saved final identity")
    first_calls = model.forward_calls
    first_core_calls = model.core_calls
    raw = np.memmap(folder / record["logits_file"], dtype="<f8", mode="r",
                    shape=tuple(record["shape"]))
    offset, maximum, labels_match = 0, 0.0, True
    replay_hash = hashlib.sha256()
    started = time.perf_counter()
    try:
        for output, targets, _ in model_api.evaluate_windows(model, windows):
            actual = output.numpy().astype("<f8", copy=False)
            expected = np.asarray(raw[offset:offset + len(targets)])
            require(actual.shape == expected.shape and np.isfinite(expected).all(),
                    "saved final raw logits match replay shape")
            maximum = max(maximum, float(np.max(np.abs(actual - expected))))
            labels_match = labels_match and bool(np.array_equal(actual.argmax(1), expected.argmax(1)))
            replay_hash.update(actual.tobytes(order="C"))
            offset += len(targets)
    finally:
        del raw
    unchanged = before == digest(model_api.state_record(model))
    require(offset == record["shape"][0] and maximum <= model_api.REPLAY_TOLERANCE
            and labels_match and unchanged, "strict final JSON logit/label replay")
    return dict(seed=model.seed, arm=model.arm, max_abs_logit_difference=maximum, labels_match=labels_match,
        state_unchanged=unchanged, forwards=model.forward_calls - first_calls,
        core_calls=model.core_calls - first_core_calls,
        decisions=offset, state_sha256=before, replay_sha256=replay_hash.hexdigest(),
        raw_bytes_identical=replay_hash.hexdigest() == record["sha256"],
        wall_seconds=time.perf_counter() - started)


def run(science_dir, prepared_dir, *, invocation_head, source_pins_sha256,
        fixture=False, config=None, emit=None):
    """Produce one fixed native run, or an explicitly marked synthetic fixture.

    Fixture callers must replace the complete data loader with invented data.
    The native saved verifier rejects fixture plans and shortened budgets.
    """
    require(type(fixture) is bool, "explicit fixture mode")
    require(type(invocation_head) is str and re.fullmatch(r"[0-9a-f]{40}", invocation_head),
            "complete invocation HEAD")
    require(type(source_pins_sha256) is str and re.fullmatch(r"[0-9a-f]{64}", source_pins_sha256),
            "complete source pin map digest")
    c = config or model_api.CausalCoreConfig()
    require(isinstance(c, model_api.CausalCoreConfig) and c.fixture is fixture,
            "config and fixture flag must agree")
    require(emit is None or callable(emit), "callable progress sink")
    require(torch.get_num_threads() == 2 and torch.are_deterministic_algorithms_enabled()
            and torch.get_default_dtype() == torch.float32,
            "qualified two-thread deterministic CPU runtime with float32 scalar counters")
    folder = Path(science_dir)
    require(not folder.is_symlink() and (not folder.exists() or
            (folder.is_dir() and not any(folder.iterdir()))), "new empty science directory")
    prepared = data.load_prepared(Path(prepared_dir), verify=True)
    manifest_hash = digest(prepared["manifest"])
    spec = specification()
    if fixture:
        require(prepared["manifest"].get("test_fixture") is True,
                "fixture must replace the complete registered corpus")
        spec = dict(spec, software_fixture_configuration=asdict(c))
    else:
        require(prepared["manifest"].get("test_fixture", False) is False
                and manifest_hash == spec["data_manifest_sha256"], "registered native corpus binding")
    train_windows = data.training_windows(prepared)
    eval_windows = data.evaluation_windows(prepared)
    if fixture:
        # A fixture uses the same alignment rules with a deliberately small
        # sequence length; the native adapter always uses registered 128 slots.
        train_windows = data.make_windows(prepared["documents"]["TRAIN"], c.window)
        eval_windows = {s: data.make_windows(prepared["documents"][s], c.window) for s in SPLITS}
    require(set(eval_windows) == set(SPLITS), "all registered evaluation strata")
    folder.mkdir(parents=True, exist_ok=True)
    artifacts = []
    plan = dict(schema="fold-c360-science-plan-v1", specification=spec,
        invocation_head=invocation_head, source_pins_sha256=source_pins_sha256,
        data_manifest_sha256=manifest_hash, test_fixture=fixture)
    artifacts.append(_write_json(folder / "science-plan.json", plan))
    identities = {k: plan[k] for k in ("invocation_head", "data_manifest_sha256", "source_pins_sha256")}
    model_rows, training_rows, owners, initial_pairing = [], [], {}, []
    train_work = dict(model_constructions=0, optimizer_constructions=0, optimizer_steps=0,
        training_forwards=0, backwards=0, training_core_calls=0,
        training_rows=0, training_targets=0, training_bytes=0)
    phase_events = []
    process_memory_before = _peak_process_rss()
    for seed in SEEDS:
        # Construct every comparator before fitting any owner in this seed.
        paired, pairing = model_api.initialize_seed_owners(seed, c)
        train_work["model_constructions"] += len(paired)
        initial_pairing.append(pairing)
        initial_states = {arm: model_api.state_record(paired[arm]) for arm in ARMS}
        fitted_models, fitted_training = {}, {}
        for arm in model_api.fit_order(seed):
            owner = paired[arm]
            session = model_api.TrainingSession(seed, train_windows, arm=arm, config=c,
                                               identities=identities, model=owner)
            train_work["optimizer_constructions"] += 1
            checkpoint_info = resume = None
            checkpoint_seconds = 0.0
            try:
                while session.completed_step < c.steps:
                    loss = session.update()
                    if session.completed_step == c.mid_step:
                        checkpoint_started = time.perf_counter()
                        checkpoint = session.checkpoint()
                        checkpoint_name = f"seed-{seed}-{arm}-step{c.mid_step}.json"
                        checkpoint_info = _write_json(folder / checkpoint_name, checkpoint)
                        artifacts.append(checkpoint_info)
                        saved = evidence.read_json(folder / checkpoint_name)
                        model_before = digest(model_api.state_record(owner))
                        optimizer_before = digest(session.optimizer_record())
                        rng_before = torch.get_rng_state().clone()
                        next_before = session.next_indices()
                        owner_ids = (id(session.model), id(session.optimizer))
                        session.restore_checkpoint(saved)
                        resume = dict(step=c.mid_step,
                            model_equal=model_before == digest(model_api.state_record(owner)),
                            optimizer_equal=optimizer_before == digest(session.optimizer_record()),
                            rng_equal=torch.equal(rng_before, torch.get_rng_state()),
                            next_batch_equal=next_before == session.next_indices(),
                            same_model_and_optimizer=owner_ids == (id(session.model), id(session.optimizer)),
                            mode="same-owner JSON checkpoint reload; no additional update")
                        require(all(resume[k] is True for k in ("model_equal", "optimizer_equal",
                            "rng_equal", "next_batch_equal", "same_model_and_optimizer")), "midpoint exact continuation")
                        checkpoint_seconds += time.perf_counter() - checkpoint_started
                    if emit is not None and (session.completed_step % 64 == 0
                                             or session.completed_step == c.steps):
                        emit(f"[C360 fit] seed={seed} arm={arm} step={session.completed_step}/{c.steps} loss={loss:.9f}")
                require(checkpoint_info is not None and resume is not None, "midpoint was saved and reloaded")
                actual = session.measured_work
                expected_core = c.steps * c.internal_steps if arm == "core64" else 0
                require(actual["optimizer_steps"] == actual["forwards"] == actual["backwards"] == c.steps
                        and owner.forward_calls == c.steps and owner.core_calls == expected_core
                        and actual["core_calls"] == expected_core, "exact observed new-owner fit work")
                final = model_api.state_record(owner)
                resource = session.resources()
                resource.update(parameters=resource.pop("parameter_count"),
                    parameter_bytes=resource.pop("parameter_logical_bytes"),
                    optimizer_bytes=resource.pop("optimizer_state_logical_bytes"))
                resource["checkpoint_seconds"] = checkpoint_seconds
                resource["checkpoint_timing_scope"] = (
                    "midpoint serialization, exclusive write/fsync, file hash, reread, "
                    "same-owner model/optimizer/RNG reload and equality verification")
                resource["process_memory_after_fit"] = _peak_process_rss()
                fitted_training[arm] = dict(seed=seed, arm=arm, updates=session.completed_step,
                    **session.history, checkpoint_file=checkpoint_info["path"],
                    checkpoint_sha256=checkpoint_info["sha256"], resume=resume, resources=resource)
                fitted_models[arm] = dict(seed=seed, arm=arm, initial=initial_states[arm], final=final)
                train_work["optimizer_steps"] += actual["optimizer_steps"]
                train_work["training_forwards"] += actual["forwards"]
                train_work["backwards"] += actual["backwards"]
                train_work["training_core_calls"] += actual["core_calls"]
                train_work["training_rows"] += actual["rows"]
                train_work["training_targets"] += actual["targets"]
                train_work["training_bytes"] += actual["bytes"]
                owner.eval()
                owners[(seed, arm)] = owner
                phase_events.append(f"fit_complete:{seed}:{arm}")
            finally:
                session.close()
        # Records always use canonical ARMS order; timing order is separately
        # observable from the rotated fit-complete event sequence.
        model_rows.extend(fitted_models[arm] for arm in ARMS)
        training_rows.extend(fitted_training[arm] for arm in ARMS)
    artifacts.append(_write_json(folder / "models.json",
        dict(schema="fold-c360-models-v1", owners=model_rows, initial_pairing=initial_pairing)))
    artifacts.append(_write_json(folder / "training.json",
        dict(schema="fold-c360-training-v1", owners=training_rows, work=train_work)))
    saved_models = evidence.read_json(folder / "models.json")
    require(saved_models == dict(schema="fold-c360-models-v1", owners=model_rows,
                                initial_pairing=initial_pairing), "all frozen state bytes reread exactly")
    # The frozen and reread nine-owner state document precedes every INITIAL,
    # TRAIN_PROBE, DEV and TEST evaluation. No optimizer step follows this event.
    phase_events.append("all_final_states_saved")
    evaluations = []
    eval_work = dict(model_constructions=0, initial_evaluation_forwards=0,
        final_evaluation_forwards=0, replay_forwards=0,
        evaluation_decisions=0, replay_decisions=0, initial_evaluation_core_calls=0,
        final_evaluation_core_calls=0, replay_core_calls=0)
    for saved in saved_models["owners"]:
        seed, arm = saved["seed"], saved["arm"]
        initial_owner = model_api.CausalByteCoreComparison(seed, arm, c)
        eval_work["model_constructions"] += 1
        model_api.restore_state(initial_owner, saved["initial"])
        for phase, current in (("initial", initial_owner), ("final", owners[(seed, arm)])):
            require(digest(model_api.state_record(current)) == digest(saved[phase]),
                    "evaluation owner matches frozen phase state")
            for split in SPLITS:
                phase_events.append(f"evaluate:{seed}:{arm}:{phase}:{split}")
                record, descriptor = _export_logits(folder, current, eval_windows[split], seed, arm, phase, split)
                evaluations.append(record); artifacts.append(descriptor)
                eval_work[phase + "_evaluation_forwards"] += record["forwards"]
                eval_work[phase + "_evaluation_core_calls"] += record["core_calls"]
                eval_work["evaluation_decisions"] += record["shape"][0]
                if emit is not None:
                    emit(f"[C360 evaluate] seed={seed} arm={arm} phase={phase} split={split} targets={record['shape'][0]}")
        replay_owner = model_api.CausalByteCoreComparison(seed, arm, c)
        eval_work["model_constructions"] += 1
        model_api.restore_state(replay_owner, saved["final"])
        for record in [r for r in evaluations if r["seed"] == seed and r["arm"] == arm and r["phase"] == "final"]:
            record["replay"] = _replay_logits(folder, replay_owner, eval_windows[record["split"]], record)
            eval_work["replay_forwards"] += record["replay"]["forwards"]
            eval_work["replay_core_calls"] += record["replay"]["core_calls"]
            eval_work["replay_decisions"] += record["replay"]["decisions"]
        del initial_owner, replay_owner
    artifacts.append(_write_json(folder / "evaluations.json", dict(
        schema="fold-c360-evaluations-v1", records=evaluations, work=eval_work,
        phase_events=phase_events, process_memory_before=process_memory_before,
        process_memory_after=_peak_process_rss())))
    require(len(artifacts) == 67 and len(artifacts) == len({r["path"] for r in artifacts}),
            "unique full 67-payload science inventory")
    require(sum(r["bytes"] for r in artifacts) <= 1536 * 1024 * 1024, "bounded science payload bytes")
    _write_json(folder / "artifacts-manifest.json", dict(schema="fold-c360-artifacts-v1",
        files=sorted(artifacts, key=lambda row: row["path"])))
    if fixture:
        # Never feed a shortened fixture into the native scientific gate.
        summary = dict(schema="fold-c360-software-fixture-v1", test_fixture=True,
            scientific_execution_valid=False, status="SOFTWARE_FIXTURE",
            invocation_head=invocation_head, source_pins_sha256=source_pins_sha256,
            training_work=train_work, evaluation_work=eval_work, phase_events=phase_events)
    else:
        summary = evidence.validate_saved(folder, prepared_dir)
    _write_json(folder / "validation-summary.json", summary)
    return summary
