"""C363 frozen C362 FINAL owners on the fixed, previously unscored TEST set.

Import does not read data, import Torch, construct models or perform neural
work. The native entry point has no selectable population or fit budget.
Explicit invented fixtures exercise the identical producer path.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import json
import math
import os
import re
import sys
import time

from . import c363_frozen_contract as contract

EXPERIMENT_ID, STAGE, REVISION = contract.EXPERIMENT_ID, contract.STAGE, contract.REVISION
require, digest = contract.require, contract.digest
DIRECT_DEPENDENCY_PATHS = (
    "fold_lm/v05_benchmarks/c363_frozen_contract.py",
    "fold_lm/v05_benchmarks/c363_frozen_inputs.py",
    "fold_lm/v05_benchmarks/c363_frozen_evidence.py",
    "fold_lm/v05/causal_byte_shared_basis.py",
)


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
        require(stream.write(raw) == len(raw), "complete canonical JSON write")
        stream.flush()
        os.fsync(stream.fileno())
    record = _descriptor(root, path, role)
    require(record["bytes"] == len(raw) and record["sha256"] == hashlib.sha256(raw).hexdigest(),
            "saved canonical JSON bytes")
    return record


def _decode_parent_state(raw):
    require(type(raw) is bytes, "immutable canonical parent state bytes")

    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate parent state JSON key")
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError("nonfinite parent state JSON constant: " + value)

    state = json.loads(raw, object_pairs_hook=pairs, parse_constant=reject_constant)
    require(type(state) is dict and contract.canonical_bytes(state) == raw,
            "strict canonical parent state JSON")
    return state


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
        raise ValueError("C363 requires observed process high-water RSS")
    require(measured > 0, "positive measured process RSS")
    return measured, source


def _export_logits(root, folder, owner, dataset, stage):
    import numpy as np
    import torch
    from fold_lm.v05 import causal_byte_shared_basis as model_api

    require(stage in contract.STAGES and owner.seed in contract.SEEDS and owner.arm in contract.ARMS,
            "registered frozen evaluation owner")
    require(owner.training is False and (owner.arm == "dense"
            or owner.core.execution_mode == "materialized"), "frozen materialized evaluation")
    windows = dataset["windows"]
    before = digest(model_api.state_record(owner))
    counters = (owner.forward_calls, owner.core_calls)
    path = folder / "logits" / f"{owner.seed}-{owner.arm}-{stage.lower()}-test.f64"
    rows, labels, window_ids = 0, [], []
    forward_seconds = output_seconds = 0.0
    iterator = iter(model_api.evaluate_windows(owner, windows))
    expected_rows = dataset["record"]["counts"]["targets"]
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
            require(logits.dtype == torch.float64 and logits.device.type == "cpu"
                    and tuple(logits.shape) == (len(targets), contract.VOCAB),
                    "all CPU-double output classes at every valid target")
            array = logits.numpy().astype("<f8", copy=False)
            require(np.isfinite(array).all(), "finite raw logits")
            require(rows + len(targets) <= expected_rows, "bounded registered raw target count")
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
    require(rows == expected_rows and labels == dataset["labels"]
            and window_ids == [window["id"] for window in windows], "exact TEST evaluation ordering")
    require(before == digest(model_api.state_record(owner)), "evaluation preserves every parent tensor")
    descriptor = _descriptor(root, path, "logits")
    require(descriptor["bytes"] == rows * contract.VOCAB * 8, "complete little-endian float64 payload")
    forwards, calls = owner.forward_calls - counters[0], owner.core_calls - counters[1]
    require(forwards == dataset["record"]["counts"]["batches"]
            == math.ceil(len(windows) / owner.config.batch_size)
            and calls == len(contract.ROUTES) * forwards, "actual frozen evaluation calls")
    return dict(seed=owner.seed, arm=owner.arm, stage=stage, split="TEST", model_state_sha256=before,
        labels_sha256=digest(labels), windows_sha256=digest(windows), rows=rows,
        columns=contract.VOCAB, dtype="<f8", logits=descriptor,
        forwards=forwards, core_calls=calls, forward_seconds=forward_seconds,
        output_seconds=output_seconds)


def _run(root, folder, head, *, fixture_documents=None, fixture_models=None,
         configuration=None, emit=None):
    from . import c363_frozen_inputs as inputs
    from . import c363_frozen_evidence as evidence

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
    configuration = contract.native_configuration() if configuration is None else dict(configuration)
    contract.validate_configuration(configuration)
    fixture = configuration["fixture"]
    require((fixture_documents is not None) is fixture and (fixture_models is not None) is fixture,
            "explicit invented documents and parent fixture boundary")
    require(emit is None or callable(emit), "callable progress sink")
    # All parent bytes and input selection are authenticated before any owner exists.
    dataset = inputs.build_dataset(root, fixture_documents=fixture_documents, configuration=configuration)
    parent = inputs.load_parent(root, fixture_models=fixture_models, configuration=configuration)
    require(dataset["record"]["test_fixture"] is fixture and parent["record"]["test_fixture"] is fixture,
            "input native/fixture boundary")
    expected_keys = {(seed, arm) for seed in contract.SEEDS for arm in contract.ARMS}
    require(set(parent["states"]) == expected_keys
            and all(type(raw) is bytes for raw in parent["states"].values()),
            "exact six immutable accepted FINAL states")

    import torch
    from fold_lm.v05 import causal_byte_shared_basis as model_api

    require(torch.get_num_threads() == 2 and torch.are_deterministic_algorithms_enabled()
            and torch.get_default_dtype() == torch.float32, "qualified deterministic two-thread CPU runtime")
    config = model_api.SharedBasisConfig(**configuration)
    binding, parent_binding, spec_hash = dataset["binding"], parent["binding"], digest(specification())
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "logits").mkdir()
    artifacts = [_write_json(root, folder / "parents.json", parent["record"], "parents"),
                 _write_json(root, folder / "dataset.json", dataset["record"], "dataset")]
    all_owners, owners, evaluations = [], [], []
    work = dict(model_constructions=0, parent_model_restores=0, unique_parent_models=len(expected_keys),
        optimizer_constructions=0, backward_calls=0, optimizer_updates=0, training_forwards=0,
        evaluation_forwards=0, neural_forwards=0, core_calls=0, memory_sessions_executed=0)

    for stage in contract.STAGES:
        for seed in contract.SEEDS:
            for arm in contract.ARMS:
                started = time.perf_counter()
                owner = model_api.CausalByteSharedBasis(seed, arm, config)
                construction_seconds = time.perf_counter() - started
                all_owners.append(owner)
                work["model_constructions"] += 1
                require(owner.forward_calls == owner.core_calls == 0, "no constructor forward")
                started = time.perf_counter()
                raw_state = parent["states"][seed, arm]
                state = _decode_parent_state(raw_state)
                parent_sha = hashlib.sha256(raw_state).hexdigest()
                model_api.restore_state(owner, state)
                work["parent_model_restores"] += 1
                restored_sha = digest(model_api.state_record(owner))
                require(restored_sha == parent_sha, "exact accepted FINAL restore")
                restore_seconds = time.perf_counter() - started
                owner.eval()
                row = _export_logits(root, folder, owner, dataset, stage)
                evaluations.append(row)
                artifacts.append(row["logits"])
                work["evaluation_forwards"] += row["forwards"]
                after_sha = digest(model_api.state_record(owner))
                require(parent_sha == restored_sha == after_sha, "frozen parent before and after TEST")
                owners.append(dict(seed=seed, arm=arm, stage=stage, parent_state_sha256=parent_sha,
                    restored_state_sha256=restored_sha, after_state_sha256=after_sha,
                    forwards=row["forwards"], core_calls=row["core_calls"],
                    construction_seconds=construction_seconds, restore_seconds=restore_seconds))
                if emit is not None:
                    emit(f"[C363 frozen] stage={stage} seed={seed} arm={arm} "
                         f"batches={row['forwards']} targets={row['rows']} complete={len(owners)}/12")

    require(len({id(owner) for owner in all_owners}) == work["model_constructions"]
            == work["parent_model_restores"] == 12, "twelve distinct freshly restored wrappers")
    pointers = [parameter.data_ptr() for owner in all_owners for parameter in owner.parameters()]
    require(len(set(pointers)) == len(pointers), "independent parameter storage across all twelve owners")
    work["neural_forwards"] = sum(owner.forward_calls for owner in all_owners)
    work["core_calls"] = sum(owner.core_calls for owner in all_owners)
    require(work["neural_forwards"] == work["evaluation_forwards"]
            == 12 * dataset["record"]["counts"]["batches"]
            and work["core_calls"] == len(contract.ROUTES) * work["neural_forwards"],
            "closed observed frozen work budget")
    if not fixture:
        require(work == contract.native_work(), "exact native frozen work")
    envelope = dict(test_fixture=fixture, configuration=configuration,
                    parent_binding=parent_binding, dataset_binding=binding)
    artifacts.append(_write_json(root, folder / "owners.json",
        dict(schema="fold-c363-owner-bindings-v1", records=owners, **envelope), "owners"))
    artifacts.append(_write_json(root, folder / "evaluations.json",
        dict(schema="fold-c363-evaluations-v1", records=evaluations, **envelope), "evaluations"))
    peak_rss, rss_source = _peak_process_rss()
    resources = dict(science_seconds=time.perf_counter() - started_science,
        peak_rss_bytes=peak_rss, rss_source=rss_source,
        rss_scope="process-lifetime high-water RSS through work snapshot; includes all owners and IO; not per arm",
        owner_construction_seconds=sum(row["construction_seconds"] for row in owners),
        restore_seconds=sum(row["restore_seconds"] for row in owners),
        raw_logit_bytes=sum(row["logits"]["bytes"] for row in evaluations))
    artifacts.append(_write_json(root, folder / "work.json", dict(schema="fold-c363-work-v1",
        specification_sha256=spec_hash, invocation_head=head, work=work, resources=resources,
        **envelope), "work"))
    require(len(artifacts) == len({row["path"] for row in artifacts}) == 17,
            "complete unique frozen payload set")
    artifacts.sort(key=lambda row: row["path"])
    manifest = dict(schema="fold-c363-artifact-manifest-v1", invocation_head=head,
        specification_sha256=spec_hash, test_fixture=fixture, files=artifacts)
    manifest_descriptor = _write_json(root, folder / "artifact-manifest.json", manifest, "artifact_manifest")
    summary = (evidence.verify_fixture_outputs(root, folder, head,
               fixture_documents, fixture_models, configuration) if fixture
               else evidence.verify_outputs(root, folder, head))
    require(len(contract.canonical_bytes(summary)) <= contract.MAX_PUBLIC_SUMMARY_BYTES,
            "bounded public summary")
    summary_descriptor = _write_json(root, folder / "summary.json", summary, "summary")
    receipt = dict(schema="fold-c363-science-receipt-v1", experiment_id=EXPERIMENT_ID,
        revision=REVISION, invocation_head=head, specification_sha256=spec_hash,
        dataset_binding=binding, parent_binding=parent_binding, summary=summary,
        summary_sha256=digest(summary),
        files=sorted(artifacts + [manifest_descriptor, summary_descriptor], key=lambda row: row["path"]),
        work=work, science_seconds=time.perf_counter() - started_science)
    require(len(contract.canonical_bytes(receipt)) <= contract.MAX_PUBLIC_SUMMARY_BYTES,
            "bounded public receipt")
    _write_json(root, folder / "receipt.json", receipt, "receipt")
    files = [path for path in folder.rglob("*") if path.is_file()]
    require(len(files) == 20 and sum(path.stat().st_size for path in files) <= contract.MAX_SCIENCE_BYTES,
            "closed bounded science output")
    return receipt


def run(root, folder, head):
    """Native fixed-parent TEST work with no fitting or selectable settings."""
    return _run(root, folder, head, emit=lambda line: print(line, flush=True))


def run_fixture(root, folder, head, fixture_documents, fixture_models, configuration):
    """Invented software fixture only; it cannot qualify as a native result."""
    contract.validate_configuration(configuration)
    require(configuration["fixture"] is True, "explicit invented fixture required")
    return _run(root, folder, head, fixture_documents=fixture_documents,
                fixture_models=fixture_models, configuration=configuration)
