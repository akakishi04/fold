"""One bounded C362 training pilot and its complete saved evidence bundle.

Import performs no data access, model construction, fit, or CUDA work.  Native
execution uses six new owners.  The explicit fixture entry point accepts only
invented data and cannot produce an acceptable native result.
"""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import hashlib
import json
import math
import os
import re
import sys
import time

import numpy as np
import torch

from fold_lm.v05 import causal_byte_shared_basis as model_api
from . import c362_shared_basis_contract as contract
from . import c362_shared_basis_evidence as evidence

EXPERIMENT_ID, STAGE, REVISION = contract.EXPERIMENT_ID, contract.STAGE, contract.REVISION
require, digest = contract.require, contract.digest


def specification():
    return contract.specification()


def _file_hash(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def _descriptor(root, path, role):
    require(path.is_file() and not path.is_symlink(), "regular evidence file")
    return dict(path=path.relative_to(root).as_posix(), bytes=path.stat().st_size,
                sha256=_file_hash(path), role=role)


def _write_json(root, path, value, role):
    raw = contract.canonical_bytes(value)
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    record = _descriptor(root, path, role)
    require(record["bytes"] == len(raw) and record["sha256"] == hashlib.sha256(raw).hexdigest(),
            "saved canonical JSON bytes")
    return record


def _read_saved_json(root, descriptor):
    path = root / descriptor["path"]
    require(_descriptor(root, path, descriptor["role"]) == descriptor, "unchanged checkpoint file")
    raw = path.read_bytes()
    value = json.loads(raw)
    require(contract.canonical_bytes(value) == raw, "canonical checkpoint JSON")
    return value


def _peak_process_rss():
    """Observed process-lifetime high water, including all owners and IO."""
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
        current = Counters()
        current.cb = ctypes.sizeof(current)
        if not read(kernel.GetCurrentProcess(), ctypes.byref(current), current.cb):
            raise OSError(ctypes.get_last_error(), "GetProcessMemoryInfo failed")
        measured, source = int(current.PeakWorkingSetSize), "Windows PeakWorkingSetSize"
    elif sys.platform.startswith("linux") or sys.platform == "darwin":
        import resource
        measured = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        measured *= 1 if sys.platform == "darwin" else 1024
        source = "getrusage(RUSAGE_SELF).ru_maxrss"
    else:
        raise ValueError("C362 requires observed process high-water RSS")
    require(measured > 0, "positive measured process RSS")
    return measured, source


def _export_logits(root, folder, owner, windows, seed, arm, stage, split):
    require((owner.seed, owner.arm) == (seed, arm), "evaluation owner identity")
    require(stage in ("INITIAL", "FINAL", "REPLAY", "GEMM_NATIVE")
            and split in contract.SPLITS, "registered evaluation phase")
    require(stage != "GEMM_NATIVE" or (arm == "shared"
            and owner.core.execution_mode == "gemm_native"), "explicit GEMM evaluation")
    before = digest(model_api.state_record(owner))
    counters = (owner.forward_calls, owner.core_calls)
    path = folder / "logits" / f"{seed}-{arm}-{stage.lower()}-{split.lower()}.f64"
    rows, labels, window_ids = 0, [], []
    forward_seconds = output_seconds = 0.0
    iterator = iter(model_api.evaluate_windows(owner, windows))
    with path.open("xb") as stream:
        while True:
            started = time.perf_counter()
            try:
                logits, targets, identities = next(iterator)
            except StopIteration:
                forward_seconds += time.perf_counter() - started
                break
            forward_seconds += time.perf_counter() - started
            started = time.perf_counter()
            require(logits.dtype == torch.float64 and tuple(logits.shape) == (len(targets), contract.VOCAB),
                    "all output classes at every valid target")
            array = logits.numpy().astype("<f8", copy=False)
            require(np.isfinite(array).all(), "finite raw logits")
            raw = array.tobytes(order="C")
            require(stream.write(raw) == len(raw), "complete raw-logit write")
            labels.extend(targets.tolist())
            window_ids.extend(identities)
            rows += len(targets)
            output_seconds += time.perf_counter() - started
        started = time.perf_counter()
        stream.flush()
        os.fsync(stream.fileno())
        output_seconds += time.perf_counter() - started
    require(labels == [target for window in windows for target in window["targets"]]
            and window_ids == [window["id"] for window in windows], "exact evaluation ordering")
    require(before == digest(model_api.state_record(owner)), "evaluation preserves all model tensors")
    descriptor = _descriptor(root, path, "logits")
    require(descriptor["bytes"] == rows * contract.VOCAB * 8, "complete little-endian float64 payload")
    forwards, calls = owner.forward_calls - counters[0], owner.core_calls - counters[1]
    require(forwards == math.ceil(len(windows) / owner.config.batch_size)
            and calls == len(contract.ROUTES) * forwards, "actual evaluation calls")
    return dict(seed=seed, arm=arm, stage=stage, split=split, model_state_sha256=before,
        labels_sha256=digest(labels), windows_sha256=digest(windows), rows=rows,
        columns=contract.VOCAB, dtype="<f8", logits=descriptor,
        forwards=forwards, core_calls=calls, forward_seconds=forward_seconds,
        output_seconds=output_seconds)


def _run(root, folder, head, *, prepared=None, config=None, emit=None):
    started_science = time.perf_counter()
    root, folder = Path(root).resolve(), Path(folder)
    require(type(head) is str and re.fullmatch(r"[0-9a-f]{40}", head), "complete invocation HEAD")
    require(not folder.is_symlink(), "science directory cannot be a symlink")
    folder = folder.absolute()
    relative = folder.relative_to(root)
    require(relative.parts and all(part not in ("..", ".") for part in relative.parts),
            "science output is inside repository")
    cursor = root
    for part in relative.parts:
        cursor = cursor / part
        require(not cursor.is_symlink(), "no output ancestor symlink")
    require(not folder.exists() or (folder.is_dir() and not any(folder.iterdir())),
            "fresh empty science output; no retry or overwrite")
    config = model_api.SharedBasisConfig() if config is None else config
    require(isinstance(config, model_api.SharedBasisConfig), "registered configuration type")
    configuration = asdict(config)
    contract.validate_configuration(configuration)
    require((prepared is not None) is config.fixture, "invented-data fixture boundary")
    require(emit is None or callable(emit), "callable progress sink")
    require(torch.get_num_threads() == 2 and torch.are_deterministic_algorithms_enabled()
            and torch.get_default_dtype() == torch.float32, "qualified deterministic two-thread CPU runtime")
    dataset = evidence.build_dataset(root, prepared=prepared, configuration=configuration)
    require(dataset["record"]["test_fixture"] is config.fixture, "dataset fixture boundary")
    binding, spec_hash = dataset["binding"], digest(specification())
    identities = dict(invocation_head=head, specification_sha256=spec_hash, dataset_binding=binding)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "checkpoints").mkdir()
    (folder / "logits").mkdir()
    artifacts = [_write_json(root, folder / "dataset.json", dataset["record"], "dataset")]
    owners, all_owners, models, pairing = {}, [], [], []
    fits, evaluations, replay_rows, gemm_rows = [], [], [], []
    work = dict(model_constructions=0, optimizer_constructions=0, backward_calls=0,
        optimizer_updates=0, training_forwards=0, evaluation_forwards=0, neural_forwards=0,
        core_calls=0, parent_models_loaded=0, test_neural_evaluations=0, memory_sessions_executed=0)
    construction_seconds = checkpoint_seconds_total = 0.0

    def evaluate(owner, stage):
        for split in contract.SPLITS:
            row = _export_logits(root, folder, owner, dataset["evaluation_windows"][split],
                                 owner.seed, owner.arm, stage, split)
            evaluations.append(row)
            artifacts.append(row["logits"])
            work["evaluation_forwards"] += row["forwards"]

    # Every paired initial owner is constructed and saved before any learning.
    for seed in contract.SEEDS:
        started = time.perf_counter()
        pair, pair_record = model_api.initialize_seed_owners(seed, config)
        construction_seconds += time.perf_counter() - started
        pairing.append(pair_record)
        for arm in contract.ARMS:
            owner = pair[arm]
            owner.eval()
            require(owner.forward_calls == owner.core_calls == 0, "no constructor forward")
            owners[(seed, arm)] = owner
            all_owners.append(owner)
            work["model_constructions"] += 1
            state = model_api.state_record(owner)
            models.append(dict(seed=seed, arm=arm, stage="INITIAL", state=state, state_sha256=digest(state)))
    for seed in contract.SEEDS:
        for arm in contract.ARMS:
            evaluate(owners[(seed, arm)], "INITIAL")

    for seed in contract.SEEDS:
        for arm in contract.fit_order(seed):
            owner = owners[(seed, arm)]
            started = time.perf_counter()
            session = model_api.TrainingSession(seed, dataset["train_windows"], arm=arm,
                                                config=config, identities=identities, model=owner)
            session_construction_seconds = time.perf_counter() - started
            work["optimizer_constructions"] += 1
            checkpoint_info, reload = None, None
            checkpoint_seconds = 0.0
            try:
                while session.completed_step < config.steps:
                    loss = session.update()
                    if session.completed_step == config.mid_step:
                        started = time.perf_counter()
                        checkpoint = session.checkpoint()
                        checkpoint_info = _write_json(root, folder / "checkpoints" / f"{seed}-{arm}.json",
                                                      checkpoint, "checkpoint")
                        artifacts.append(checkpoint_info)
                        saved = _read_saved_json(root, checkpoint_info)
                        before_model = digest(model_api.state_record(owner))
                        before_optimizer = digest(session.optimizer_record())
                        before_rng = digest(model_api.tensor_record(torch.get_rng_state(), "uint8"))
                        objects = (id(session.model), id(session.optimizer))
                        next_indices = session.next_indices()
                        session.restore_checkpoint(saved)
                        reload = dict(model_before_sha256=before_model,
                            model_after_sha256=digest(model_api.state_record(owner)),
                            optimizer_before_sha256=before_optimizer,
                            optimizer_after_sha256=digest(session.optimizer_record()),
                            rng_before_sha256=before_rng,
                            rng_after_sha256=digest(model_api.tensor_record(torch.get_rng_state(), "uint8")))
                        require(objects == (id(session.model), id(session.optimizer))
                                and next_indices == session.next_indices()
                                and all(reload[key + "_before_sha256"] == reload[key + "_after_sha256"]
                                        for key in ("model", "optimizer", "rng")),
                                "same-owner exact midpoint continuation")
                        checkpoint_seconds = time.perf_counter() - started
                        checkpoint_seconds_total += checkpoint_seconds
                    if emit is not None and (session.completed_step % 64 == 0
                                              or session.completed_step == config.steps):
                        emit(f"[C362 fit] seed={seed} arm={arm} step={session.completed_step}/{config.steps} loss={loss:.9f}")
                require(checkpoint_info is not None and reload is not None, "one midpoint checkpoint and reload")
                actual = session.measured_work
                require(actual["forwards"] == actual["backwards"] == actual["optimizer_steps"] == config.steps
                        and actual["core_calls"] == config.steps * len(contract.ROUTES), "complete actual fit budget")
                state = model_api.state_record(owner)
                state_hash = digest(state)
                models.append(dict(seed=seed, arm=arm, stage="FINAL", state=state, state_sha256=state_hash))
                fits.append(dict(seed=seed, arm=arm, completed_step=session.completed_step,
                    history=json.loads(contract.canonical_bytes(session.history)), measured_work=dict(actual),
                    optimizer=session.optimizer_record(), resources=session.resources(),
                    final_state_sha256=state_hash, checkpoint=checkpoint_info, reload=reload,
                    checkpoint_seconds=checkpoint_seconds, construction_seconds=session_construction_seconds))
                work["backward_calls"] += actual["backwards"]
                work["optimizer_updates"] += actual["optimizer_steps"]
                work["training_forwards"] += actual["forwards"]
            finally:
                session.close()
            owner.eval()
    for seed in contract.SEEDS:
        for arm in contract.ARMS:
            evaluate(owners[(seed, arm)], "FINAL")

    # These files are closed and reread before fresh replay owners are built.
    artifacts.append(_write_json(root, folder / "models.json", dict(schema="fold-c362-models-v1",
        test_fixture=config.fixture, configuration=configuration, records=models), "models"))
    saved_models = _read_saved_json(root, artifacts[-1])
    finals = {(row["seed"], row["arm"]): row for row in saved_models["records"] if row["stage"] == "FINAL"}
    for seed in contract.SEEDS:
        for arm in contract.ARMS:
            owner = model_api.CausalByteSharedBasis(seed, arm, config)
            all_owners.append(owner)
            work["model_constructions"] += 1
            state = finals[(seed, arm)]
            require(digest(state["state"]) == state["state_sha256"], "saved final state digest")
            model_api.restore_state(owner, state["state"])
            restored = digest(model_api.state_record(owner))
            owner.eval()
            evaluate(owner, "REPLAY")
            replay_rows.append(dict(seed=seed, arm=arm, restored_state_sha256=restored,
                                    unchanged_state_sha256=digest(model_api.state_record(owner))))

    for seed in contract.SEEDS:
        owner = owners[(seed, "shared")]
        before = digest(model_api.state_record(owner))
        require(owner.core.execution_mode == "materialized", "unchanged training arithmetic")
        owner.core.set_execution_mode("gemm_native")
        try:
            evaluate(owner, "GEMM_NATIVE")
        finally:
            owner.core.set_execution_mode("materialized")
        gemm_rows.append(dict(seed=seed, arm="shared", before_sha256=before,
                              after_sha256=digest(model_api.state_record(owner))))

    require(len({id(owner) for owner in all_owners}) == work["model_constructions"] == 12,
            "twelve distinct model-wrapper owners")
    work["neural_forwards"] = sum(owner.forward_calls for owner in all_owners)
    work["core_calls"] = sum(owner.core_calls for owner in all_owners)
    require(work["neural_forwards"] == work["training_forwards"] + work["evaluation_forwards"]
            and work["core_calls"] == work["neural_forwards"] * len(contract.ROUTES), "closed observed work budget")
    artifacts.append(_write_json(root, folder / "initialization.json",
        dict(schema="fold-c362-initialization-v1", records=pairing), "initialization"))
    artifacts.append(_write_json(root, folder / "fits.json", dict(schema="fold-c362-fits-v1",
        test_fixture=config.fixture, configuration=configuration, dataset_binding=binding, records=fits), "fits"))
    artifacts.append(_write_json(root, folder / "evaluations.json", dict(schema="fold-c362-evaluations-v1",
        test_fixture=config.fixture, configuration=configuration, dataset_binding=binding,
        records=evaluations), "evaluations"))
    peak_rss, rss_source = _peak_process_rss()
    resources = dict(science_seconds=time.perf_counter() - started_science,
        peak_rss_bytes=peak_rss, rss_source=rss_source,
        rss_scope="process-lifetime high-water RSS through work snapshot; includes all owners and IO; not per arm",
        initial_construction_seconds=construction_seconds, checkpoint_seconds=checkpoint_seconds_total,
        raw_logit_bytes=sum(row["logits"]["bytes"] for row in evaluations))
    artifacts.append(_write_json(root, folder / "work.json", dict(schema="fold-c362-work-v1",
        test_fixture=config.fixture, configuration=configuration, specification_sha256=spec_hash,
        invocation_head=head, dataset_binding=binding, work=work, replay=replay_rows,
        gemm_state=gemm_rows, resources=resources), "work"))
    require(len(artifacts) == 54 and len({row["path"] for row in artifacts}) == 54, "complete unique payload set")
    artifacts.sort(key=lambda row: row["path"])
    manifest = dict(schema="fold-c362-artifact-manifest-v1", invocation_head=head,
        specification_sha256=spec_hash, test_fixture=config.fixture, files=artifacts)
    manifest_descriptor = _write_json(root, folder / "artifact-manifest.json", manifest, "artifact-manifest")
    summary = (evidence.verify_fixture_outputs(root, folder, head, prepared, configuration)
               if config.fixture else evidence.verify_outputs(root, folder, head))
    require(len(contract.canonical_bytes(summary)) <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded public summary")
    summary_descriptor = _write_json(root, folder / "summary.json", summary, "summary")
    receipt = dict(schema="fold-c362-science-receipt-v1", experiment_id=EXPERIMENT_ID,
        revision=REVISION, invocation_head=head, specification_sha256=spec_hash, dataset_binding=binding,
        summary=summary, summary_sha256=digest(summary),
        files=sorted(artifacts + [manifest_descriptor, summary_descriptor], key=lambda row: row["path"]),
        work=work, science_seconds=time.perf_counter() - started_science)
    require(len(contract.canonical_bytes(receipt)) <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded public receipt")
    _write_json(root, folder / "receipt.json", receipt, "receipt")
    files = [path for path in folder.rglob("*") if path.is_file()]
    require(len(files) == 57 and sum(path.stat().st_size for path in files) <= contract.MAX_SCIENCE_BYTES,
            "closed bounded science output")
    return receipt


def run(root, folder, head):
    """Registered native work; no selectable budgets, ranks, seeds or retries."""
    return _run(root, folder, head, emit=lambda line: print(line, flush=True))


def run_fixture(root, folder, head, prepared, configuration):
    """Invented software fixtures only; the native verifier rejects the result."""
    contract.validate_configuration(configuration)
    require(configuration["fixture"] is True, "explicit invented fixture required")
    return _run(root, folder, head, prepared=prepared,
                config=model_api.SharedBasisConfig(**configuration))
