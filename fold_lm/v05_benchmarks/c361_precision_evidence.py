"""C361 fixed contract and saved-only numerical/resource reconstruction.

This module imports no Torch and performs no model execution. Raw comparison
details are returned separately so valid numerical negatives cannot overflow
the public console log merely because they contain many argmax flips.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
import re
import statistics

import numpy as np

from . import c360_core_evidence as parent

EXPERIMENT_ID = "C361-v5f-frozen-precision-runtime"
REVISION = "C361-R0"
STAGE = "V5-F-FROZEN-PRECISION-RUNTIME"
SEEDS, ARMS = parent.SEEDS, parent.ARMS
PATHWAYS = ("original_cpu64", "adapter_cpu64", "adapter_cpu32", "adapter_cuda32")
PREPARED_DIRECTORY = "data/c360-wikitext-byte-v1"
PREPARED_FILE_BYTES = {"archive.zip": 4721645, "documents.json": 345022, "manifest.json": 302128}
PREPARED_READ_BYTES = sum(PREPARED_FILE_BYTES.values())
PARENT_SCIENCE_DIRECTORY = "runs/c360-causal-byte-core-comparison-82cbf729ed194a38b4ae467d5e647aec/science"
PARENT_EVALUATIONS_BYTES = 178294
PARENT_EVALUATIONS_SHA256 = "8c32b6ccee542ab745ca59cefa73407d0c8acfc9db185ab8dad6e2ff832ef61d"
PARENT_MODELS_BYTES = 29765470
PARENT_MODELS_SHA256 = "f8ffc3d581dff816ea237a7ba49603b827d1ffeb0ab9d96d1153092254870a94"
MANIFEST_SHA256 = "715268f2866d3e05183b160efb351e0edfcc375accdca2f02e249ed1d4770f21"
VOCAB, TARGETS, BYTE_TARGETS, EOS_TARGETS, WINDOWS, BATCHES = 259, 8208, 8192, 16, 80, 10
PHASES = ("cold", "replay", "warmup-0", "warmup-1", *(f"timing-{i}" for i in range(5)))
PARAMETERS = {"gru64": 58499, "core64": 91971, "gru88": 93011}
HEX40, HEX64 = re.compile(r"[0-9a-f]{40}"), re.compile(r"[0-9a-f]{64}")
require, canonical_bytes, digest, read_json = parent.require, parent.canonical_bytes, parent.digest, parent.read_json
sha256_file = parent.sha256_file
PROCESS_MEMORY_SCOPE = "fresh job process lifetime; includes imports, JSON decoding, one owner and captured logits"
CUDA_MEMORY_SCOPE = "PyTorch allocated/reserved peaks; device free/total snapshots are device-wide and not attributed to this process"


def timing_scope():
    return dict(first_use="inside run_job before runtime configure through cold pass; process launch/import separately timed by supervisor",
        warm="preloaded input model/guard/valid-target selection; synchronized wall and CUDA events; no output D2H or file writes",
        capture="cold/replay additionally concatenate valid logits; output transfer/encoding/fsync are separate costs",
        transfers="explicit full tensor payloads only; guards also synchronize scalar results; not exhaustive CUDA/driver traffic",
        order="per-owner rotated pathways; fresh process, not untouched machine/driver/filesystem cache")


def jobs():
    result = []
    for ordinal, (seed, arm) in enumerate((s, a) for s in SEEDS for a in ARMS):
        shift = ordinal % len(PATHWAYS)
        for pathway in PATHWAYS[shift:] + PATHWAYS[:shift]:
            index = len(result)
            result.append(dict(index=index, seed=seed, arm=arm, pathway=pathway, directory=f"job-{index:02d}"))
    return result


def dtype_for(pathway):
    require(pathway in PATHWAYS, "registered execution pathway")
    return "<f8" if pathway.endswith("64") else "<f4"


def specification():
    return dict(schema="fold-c361-specification-v1", experiment_id=EXPERIMENT_ID,
        revision=REVISION, stage=STAGE, seeds=list(SEEDS), arms=list(ARMS), jobs=jobs(),
        pathways=list(PATHWAYS), exposed_c360_test=True, documents=16, byte_targets=BYTE_TARGETS,
        eos_targets=EOS_TARGETS, targets=TARGETS, windows=WINDOWS, window=128, batch_size=8,
        batches_per_pass=BATCHES, vocabulary=VOCAB, phases=list(PHASES), hidden_reset_every_window=True,
        model_constructions=36, parent_model_file_reads=36, parent_final_records_validated=324,
        prepared_file_reads=108, prepared_file_read_bytes=36 * PREPARED_READ_BYTES,
        selected_parent_owners=36, full_passes=324, forwards=3240, core_calls=2160,
        optimizers=0, backwards=0, updates=0, fits=0, saved_logits_files=72,
        saved_logits_bytes=918376704, replay_kind="same-restored-owner repeated inference",
        saved_verifier_forwards=0, original_requires_grad_flags_preserved=True,
        all_forwards_inference_mode=True, precision_policy="IEEE fp32; no AMP/TF32/compile/graphs",
        float64=dict(max_abs=1e-12, atol=1e-12, rtol=0.0, byte_nll=1e-12, eos_nll=1e-12),
        float32=dict(max_abs=1e-3, atol=1e-4, rtol=1e-4, byte_nll=1e-4, eos_nll=1e-3),
        replay_float64=dict(max_abs=1e-12, atol=1e-12, rtol=0.0, byte_nll=1e-12, eos_nll=1e-12),
        replay_float32=dict(max_abs=1e-6, atol=1e-6, rtol=0.0, byte_nll=1e-6, eos_nll=1e-6),
        replay_argmax_exact=True, cross_precision_argmax_gate=False,
        numerical_threshold_failure="VALID_NEGATIVE", nonfinite_or_integrity_failure="INVALID",
        speed_is_not_a_gate=True, memory_is_not_a_gate=True, automatic_retry=False,
        data_manifest_sha256=MANIFEST_SHA256, parent_evaluations_sha256=PARENT_EVALUATIONS_SHA256)


def _finite(value, name, *, positive=False):
    require(type(value) in (int, float) and math.isfinite(value)
            and (value > 0 if positive else value >= 0), "finite nonnegative " + name)


def _integer(value, name, *, positive=False):
    require(type(value) is int and (value > 0 if positive else value >= 0),
            "nonnegative integer " + name)


def _validate_memory(memory, gpu):
    require(type(memory) is dict and set(memory) == {"process_peak_rss_bytes", "before_owner",
        "after_cold", "after_all_passes", "process_scope", "cuda_scope"}, "exact memory inventory")
    require(memory["process_scope"] == PROCESS_MEMORY_SCOPE and memory["cuda_scope"] == CUDA_MEMORY_SCOPE,
            "explicit process and device memory scopes")
    peaks, totals = [], []
    for name in ("before_owner", "after_cold", "after_all_passes"):
        snapshot = memory[name]
        require(type(snapshot) is dict and set(snapshot) == {"process", "cuda"}, "exact memory snapshot")
        process = snapshot["process"]
        require(type(process) is dict and set(process) == {"peak_rss_bytes", "current_rss_bytes", "source"}
                and process["source"] == "Windows GetProcessMemoryInfo", "native process memory source")
        _integer(process["peak_rss_bytes"], "process peak RSS", positive=True)
        _integer(process["current_rss_bytes"], "process current RSS", positive=True)
        require(process["current_rss_bytes"] <= process["peak_rss_bytes"], "process current/peak ordering")
        peaks.append(process["peak_rss_bytes"])
        cuda = snapshot["cuda"]
        if not gpu:
            require(cuda is None, "CPU memory has no CUDA snapshot")
            continue
        require(type(cuda) is dict and set(cuda) == {"allocated_bytes", "reserved_bytes",
            "peak_allocated_bytes", "peak_reserved_bytes", "device_free_bytes", "device_total_bytes"},
            "exact CUDA memory snapshot")
        for key, value in cuda.items():
            _integer(value, "CUDA " + key, positive=key == "device_total_bytes")
        require(cuda["allocated_bytes"] <= cuda["reserved_bytes"] <= cuda["device_total_bytes"]
                and cuda["allocated_bytes"] <= cuda["peak_allocated_bytes"] <= cuda["peak_reserved_bytes"]
                and cuda["reserved_bytes"] <= cuda["peak_reserved_bytes"] <= cuda["device_total_bytes"]
                and cuda["device_free_bytes"] <= cuda["device_total_bytes"], "CUDA memory bounds and peaks")
        totals.append(cuda["device_total_bytes"])
    _integer(memory["process_peak_rss_bytes"], "reported process peak RSS", positive=True)
    require(peaks == sorted(peaks) and memory["process_peak_rss_bytes"] == peaks[-1],
            "process lifetime peak accounting")
    if gpu:
        require(len(set(totals)) == 1, "stable device memory capacity")
        for key in ("peak_allocated_bytes", "peak_reserved_bytes"):
            require(memory["after_cold"]["cuda"][key] <= memory["after_all_passes"]["cuda"][key],
                    "CUDA peak progression after one reset")


def _hex(value, pattern, name):
    require(type(value) is str and pattern.fullmatch(value) is not None, name)


def _regular(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), "regular evidence file")
    return path


def selected_windows(prepared):
    """Validate the exposed parent workload without changing article selection."""
    from .c360_wikitext_data import make_windows
    require(digest(prepared["manifest"]) == MANIFEST_SHA256, "C360 prepared manifest identity")
    docs = prepared["documents"]["TEST"]
    require(type(docs) is list and len(docs) == 16
            and sum(len(row["text"].encode("utf-8")) for row in docs) == BYTE_TARGETS,
            "fixed sixteen-document byte workload")
    windows = make_windows(docs)
    labels, _ = parent.ordered_targets(windows)
    require(len(windows) == WINDOWS and len(labels) == TARGETS
            and int((labels < 256).sum()) == BYTE_TARGETS
            and int((labels == 258).sum()) == EOS_TARGETS, "fixed window/byte/EOS counts")
    return windows


def window_contract(windows):
    labels, _ = parent.ordered_targets(windows)
    return dict(window_ids_sha256=digest([r["id"] for r in windows]),
                labels_sha256=hashlib.sha256(labels.astype("<i8").tobytes()).hexdigest(),
                windows=len(windows), targets=len(labels), byte_targets=int((labels < 256).sum()),
                eos_targets=int((labels == 258).sum()))


def parent_references(parent_science_dir, windows, hash_file=sha256_file):
    folder = Path(parent_science_dir)
    path = _regular(folder / "evaluations.json")
    require(path.stat().st_size == PARENT_EVALUATIONS_BYTES
            and hash_file(path) == PARENT_EVALUATIONS_SHA256, "accepted parent evaluations identity")
    saved = read_json(path)
    require(saved["schema"] == "fold-c360-evaluations-v1", "parent evaluations schema")
    rows = [r for r in saved["records"] if r["phase"] == "final" and r["split"] == "TEST"]
    require([(r["seed"], r["arm"]) for r in rows] == [(s, a) for s in SEEDS for a in ARMS],
            "complete ordered parent FINAL TEST references")
    result = {}
    for row in rows:
        name = f"seed-{row['seed']}-{row['arm']}-final-test.f64"
        require(row["logits_file"] == name and row["dtype"] == "<f8"
                and row["shape"] == [TARGETS, VOCAB] and row["bytes"] == TARGETS * VOCAB * 8
                and row["window_ids"] == [r["id"] for r in windows], "parent TEST layout and order")
        _hex(row["state_sha256"], HEX64, "parent final state hash")
        _hex(row["sha256"], HEX64, "parent raw logit hash")
        raw = _regular(folder / name)
        require(raw.stat().st_size == row["bytes"] and hash_file(raw) == row["sha256"],
                "accepted parent raw TEST bytes")
        result[row["seed"], row["arm"]] = row
    return result


def _losses(block, labels):
    maximum = block.max(axis=1)
    return maximum + np.log(np.exp(block - maximum[:, None]).sum(axis=1)) - block[np.arange(len(block)), labels]


def compare_logits(reference, candidate, labels, thresholds, *, require_same_argmax=False):
    """Stream arrays/memmaps in fixed blocks; return compact metrics and every flip."""
    require(reference.shape == candidate.shape == (len(labels), VOCAB), "comparison shapes")
    require(type(require_same_argmax) is bool, "explicit replay label gate")
    max_abs = sum_abs = sum_square = 0.0
    mixed_violations = absolute_violations = 0
    flip_indices, margins, row_errors = [], [], []
    large_margin_flips = 0
    sums = {"reference_byte": 0.0, "candidate_byte": 0.0,
            "reference_eos": 0.0, "candidate_eos": 0.0}
    for offset in range(0, len(labels), 256):
        left = np.asarray(reference[offset:offset + 256], dtype=np.float64)
        right = np.asarray(candidate[offset:offset + 256], dtype=np.float64)
        require(np.isfinite(left).all() and np.isfinite(right).all(), "nonfinite saved logits")
        delta = np.abs(right - left)
        max_abs = max(max_abs, float(delta.max()))
        sum_abs += float(delta.sum()); sum_square += float(np.square(delta).sum())
        mixed_violations += int((delta > thresholds["atol"] + thresholds["rtol"] * np.abs(left)).sum())
        absolute_violations += int((delta > thresholds["max_abs"]).sum())
        flip = left.argmax(axis=1) != right.argmax(axis=1)
        top_two = np.partition(left, -2, axis=1)[:, -2:]
        margin = top_two.max(axis=1) - top_two.min(axis=1)
        row_max = delta.max(axis=1)
        at = np.flatnonzero(flip)
        flip_indices.extend((at + offset).tolist())
        margins.extend(margin[at].tolist()); row_errors.extend(row_max[at].tolist())
        large_margin_flips += int((margin[at] > 2 * row_max[at]).sum())
        ys = labels[offset:offset + len(left)]
        losses_left, losses_right = _losses(left, ys), _losses(right, ys)
        for kind, mask in (("byte", ys < 256), ("eos", ys == 258)):
            sums["reference_" + kind] += float(losses_left[mask].sum())
            sums["candidate_" + kind] += float(losses_right[mask].sum())
    counts = {"byte": int((labels < 256).sum()), "eos": int((labels == 258).sum())}
    require(all(counts.values()), "both byte and EOS comparison targets")
    nll = {key: value / counts[key.split("_")[-1]] for key, value in sums.items()}
    byte_delta = abs(nll["candidate_byte"] - nll["reference_byte"])
    eos_delta = abs(nll["candidate_eos"] - nll["reference_eos"])
    passed = (absolute_violations == mixed_violations == 0
              and byte_delta <= thresholds["byte_nll"] and eos_delta <= thresholds["eos_nll"]
              and (not require_same_argmax or not flip_indices))
    values = len(labels) * VOCAB
    return dict(passed=passed, max_abs_logit_difference=max_abs,
                mean_abs_logit_difference=sum_abs / values, rms_logit_difference=math.sqrt(sum_square / values),
                absolute_violation_elements=absolute_violations, mixed_violation_elements=mixed_violations,
                byte_nll_abs_difference=byte_delta, eos_nll_abs_difference=eos_delta, nll=nll,
                argmax_flips=len(flip_indices), large_margin_argmax_flips=large_margin_flips,
                max_reference_margin_at_flip=max(margins, default=0.0),
                compared_positions=len(labels), compared_elements=values), dict(
                    flip_positions=flip_indices, reference_top_two_margins=margins,
                    row_max_abs_errors=row_errors)


def validate_job_receipt(record, job, windows, *, invocation_head, context_sha256):
    require(type(record) is dict and set(record) == {
        "schema", "experiment_id", "revision", "invocation_head", "context_sha256",
        "specification_sha256", "job", "runtime", "parent_models", "prepared",
        "source_state_sha256", "cast_state_sha256", "state_unchanged", "parameter_count",
        "parameter_bytes", "requires_grad_parameter_tensors", "all_forwards_inference_mode",
        "work", "phases", "outputs", "costs", "memory", "timing_scope", "transfers"},
        "exact job receipt fields")
    require(record["schema"] == "fold-c361-job-v1" and record["experiment_id"] == EXPERIMENT_ID
            and record["revision"] == REVISION and record["specification_sha256"] == digest(specification())
            and record["job"] == job and record["invocation_head"] == invocation_head
            and record["context_sha256"] == context_sha256, "C361 job identity")
    _hex(invocation_head, HEX40, "invocation HEAD"); _hex(context_sha256, HEX64, "execution context hash")
    _hex(record["source_state_sha256"], HEX64, "parent state hash")
    _hex(record["cast_state_sha256"], HEX64, "derived state hash")
    require(record["state_unchanged"] is True, "frozen state changed")
    require(type(record["prepared"]) is dict and set(record["prepared"]) == {"contract", "directory",
            "manifest_sha256", "file_read_operations", "file_read_bytes"}, "exact prepared input accounting")
    require(record["prepared"]["contract"] == window_contract(windows)
            and record["prepared"]["directory"] == PREPARED_DIRECTORY
            and record["prepared"]["manifest_sha256"] == MANIFEST_SHA256
            and type(record["prepared"]["file_read_operations"]) is int
            and record["prepared"]["file_read_operations"] == 3
            and type(record["prepared"]["file_read_bytes"]) is int
            and record["prepared"]["file_read_bytes"] == PREPARED_READ_BYTES, "fixed prepared workload")
    require(record["parent_models"] == dict(path=PARENT_SCIENCE_DIRECTORY + "/models.json",
            bytes=PARENT_MODELS_BYTES, sha256=PARENT_MODELS_SHA256, file_read_operations=1,
            final_records_validated=9, selected_owners=1), "one authenticated complete parent read")
    expected_work = dict(model_constructions=1, parent_state_restores=1, full_passes=9,
        forwards=90, core_calls=180 if job["arm"] == "core64" else 0,
        optimizers=0, backwards=0, updates=0, fits=0,
        input_rows=WINDOWS * 9, targets=TARGETS * 9, bytes=BYTE_TARGETS * 9)
    require(record["work"] == expected_work, "complete fixed job work")
    require(record["parameter_count"] == PARAMETERS[job["arm"]]
            and record["parameter_bytes"] == PARAMETERS[job["arm"]] * np.dtype(dtype_for(job["pathway"])).itemsize,
            "model parameter accounting")
    gradient_tensors = (22 if job["arm"] == "core64" else 9) if job["pathway"] == "original_cpu64" else 0
    require(record["requires_grad_parameter_tensors"] == gradient_tensors
            and record["all_forwards_inference_mode"] is True, "explicit original gradient flag boundary")
    require([p["name"] for p in record["phases"]] == list(PHASES), "ordered complete phase work")
    gpu = job["pathway"] == "adapter_cuda32"
    for phase in record["phases"]:
        require(type(phase) is dict and set(phase) == {"name", "forwards", "core_calls", "seconds",
                "cuda_event_seconds", "captured"}, "exact phase accounting")
        require(phase["forwards"] == BATCHES and phase["core_calls"] == (20 if job["arm"] == "core64" else 0)
                and phase["captured"] is (phase["name"] in ("cold", "replay")), "phase work and capture")
        _finite(phase["seconds"], "phase seconds")
        if gpu:
            _finite(phase["cuda_event_seconds"], "CUDA event seconds")
        else:
            require(phase["cuda_event_seconds"] is None, "no CPU CUDA timing")
    require(set(record["costs"]) == {"runtime_configuration_seconds", "parent_load_decode_seconds",
        "prepared_data_load_seconds", "model_construct_restore_cast_transfer_seconds",
        "batch_pack_transfer_validation_seconds", "initial_state_fingerprint_seconds",
        "final_state_fingerprint_seconds", "cold_first_inference_seconds",
        "cold_first_saved_output_seconds", "raw_output_transfer_seconds", "raw_output_encode_seconds",
        "raw_output_write_seconds", "worker_measured_seconds"}, "complete cost accounting")
    for key, value in record["costs"].items():
        _finite(value, "cost " + key)
    require(record["costs"]["cold_first_inference_seconds"] <= record["costs"]["cold_first_saved_output_seconds"]
            <= record["costs"]["worker_measured_seconds"], "monotonic first-use cost boundaries")
    require(record["timing_scope"] == timing_scope(), "registered complete timing scopes")
    _validate_memory(record["memory"], gpu)
    expected_output = []
    dtype = dtype_for(job["pathway"])
    for phase in ("cold", "replay"):
        expected_output.append((phase, phase + (".f64" if dtype == "<f8" else ".f32")))
    require([(o["phase"], o["path"]) for o in record["outputs"]] == expected_output,
            "exact cold/replay output inventory")
    for out in record["outputs"]:
        require(type(out) is dict and set(out) == {"phase", "path", "dtype", "shape", "bytes", "sha256"},
                "exact raw output descriptor")
        require(out["dtype"] == dtype and out["shape"] == [TARGETS, VOCAB]
                and out["bytes"] == TARGETS * VOCAB * np.dtype(dtype).itemsize, "raw output contract")
        _hex(out["sha256"], HEX64, "raw output SHA256")
    runtime = record["runtime"]
    require(runtime["execution_device"] == ("cuda:0" if gpu else "cpu")
            and runtime["intraop_threads"] == 2 and runtime["default_dtype"] == "torch.float32"
            and runtime["deterministic_algorithms"] is True and runtime["deterministic_warn_only"] is False
            and runtime["cudnn_benchmark"] is False and runtime["cudnn_deterministic"] is True
            and runtime["autocast_cpu"] is False and runtime["autocast_cuda"] is False
            and runtime["tf32_environment_override"] != "1"
            and runtime["fp32_precision"] == dict.fromkeys(
                ("global", "cuda_matmul", "cudnn", "cudnn_conv", "cudnn_rnn"), "ieee"),
            "recorded strict runtime policy")
    require((runtime["device_identity"] is not None and runtime["cublas_workspace_config"] == ":4096:8")
            if gpu else runtime["device_identity"] is None, "GPU identity and workspace policy")
    transfers = dict(model_parameters_to_device_bytes=record["parameter_bytes"] if gpu else 0,
        prepared_inputs_to_device_bytes=WINDOWS * 128 * 8 * 2 if gpu else 0,
        packed_labels_to_host_bytes=TARGETS * 8 if gpu else 0,
        captured_logits_to_host_bytes=sum(o["bytes"] for o in record["outputs"]) if gpu else 0,
        state_fingerprints_to_host_bytes=3 * record["parameter_bytes"] if gpu else 0)
    require(record["transfers"] == transfers, "complete explicitly counted device transfer bytes")
    return record


def validate_saved(science_dir, prepared_dir, parent_science_dir, *, expected_context_sha256,
                   expected_invocation_head, hash_file=sha256_file):
    """Reconstruct all decisions without constructing a model or calling Torch.

    Caller writes comparison_details to its own closed verifier artifact and
    publishes only the compact remainder plus that artifact's descriptor.
    """
    from .c360_wikitext_data import load_prepared
    folder = Path(science_dir)
    require(folder.is_dir() and not folder.is_symlink(), "complete science directory")
    require({p.name for p in folder.iterdir()} == {j["directory"] for j in jobs()}, "exact 36 job directories")
    windows = selected_windows(load_prepared(Path(prepared_dir), verify=False))
    labels, _ = parent.ordered_targets(windows)
    references = parent_references(parent_science_dir, windows, hash_file)
    records, outputs, receipt_descriptors = {}, {}, []
    read_bytes = 0
    for job in jobs():
        directory = folder / job["directory"]
        require(directory.is_dir() and not directory.is_symlink(), "regular job directory")
        record_path = _regular(directory / "receipt.json")
        require(record_path.stat().st_size <= 128 * 1024, "bounded job receipt")
        record = validate_job_receipt(read_json(record_path), job, windows,
            invocation_head=expected_invocation_head, context_sha256=expected_context_sha256)
        require({p.name for p in directory.iterdir()} == {"receipt.json", *(r["path"] for r in record["outputs"])},
                "no missing or unregistered job output")
        key = (job["seed"], job["arm"], job["pathway"])
        require(record["source_state_sha256"] == references[job["seed"], job["arm"]]["state_sha256"],
                "selected owner matches authenticated FINAL state")
        if dtype_for(job["pathway"]) == "<f8":
            require(record["cast_state_sha256"] == record["source_state_sha256"], "lossless float64 restoration")
        records[key] = record
        receipt_descriptors.append(dict(path=job["directory"] + "/receipt.json",
            bytes=record_path.stat().st_size, sha256=hash_file(record_path)))
        for out in record["outputs"]:
            path = _regular(directory / out["path"])
            require(path.stat().st_size == out["bytes"] and hash_file(path) == out["sha256"], "closed raw output bytes")
            outputs[key + (out["phase"],)] = (path, out["dtype"])
    comparisons, details = [], []

    def compare(identity, left, right, tolerance, same_labels=False):
        nonlocal read_bytes
        a = np.memmap(left[0], dtype=left[1], mode="r", shape=(TARGETS, VOCAB))
        b = np.memmap(right[0], dtype=right[1], mode="r", shape=(TARGETS, VOCAB))
        try:
            metrics, flips = compare_logits(a, b, labels, tolerance, require_same_argmax=same_labels)
            read_bytes += a.nbytes + b.nbytes
        finally:
            del a, b
        comparisons.append(dict(identity=identity, **metrics))
        details.append(dict(identity=identity, **flips))

    spec = specification()
    for seed in SEEDS:
        for arm in ARMS:
            raw = references[seed, arm]
            parent_path = (Path(parent_science_dir) / raw["logits_file"], "<f8")
            cold = {p: outputs[seed, arm, p, "cold"] for p in PATHWAYS}
            require(records[seed, arm, "adapter_cpu32"]["cast_state_sha256"]
                    == records[seed, arm, "adapter_cuda32"]["cast_state_sha256"], "identical CPU-cast float32 states")
            for name, left, right, tol in (
                ("accepted_parent_to_original", parent_path, cold["original_cpu64"], spec["float64"]),
                ("original_to_adapter64", cold["original_cpu64"], cold["adapter_cpu64"], spec["float64"]),
                ("adapter64_to_cpu32", cold["adapter_cpu64"], cold["adapter_cpu32"], spec["float32"]),
                ("adapter64_to_cuda32", cold["adapter_cpu64"], cold["adapter_cuda32"], spec["float32"]),
                ("cpu32_to_cuda32", cold["adapter_cpu32"], cold["adapter_cuda32"], spec["float32"])):
                compare(dict(seed=seed, arm=arm, comparison=name), left, right, tol)
            for pathway in PATHWAYS:
                tol = spec["replay_float64" if dtype_for(pathway) == "<f8" else "replay_float32"]
                compare(dict(seed=seed, arm=arm, comparison="replay", pathway=pathway),
                        cold[pathway], outputs[seed, arm, pathway, "replay"], tol, True)
    resources = []
    for job in jobs():
        record = records[job["seed"], job["arm"], job["pathway"]]
        timing = [p["seconds"] for p in record["phases"] if p["name"].startswith("timing-")]
        resources.append(dict(seed=job["seed"], arm=job["arm"], pathway=job["pathway"],
            median_warm_seconds=statistics.median(timing), warm_seconds=timing,
            cold_first_inference_seconds=record["costs"]["cold_first_inference_seconds"],
            cold_first_saved_output_seconds=record["costs"]["cold_first_saved_output_seconds"],
            worker_measured_seconds=record["costs"]["worker_measured_seconds"],
            parameter_bytes=record["parameter_bytes"], memory=record["memory"]))
    return dict(schema="fold-c361-validation-summary-v1", experiment_id=EXPERIMENT_ID,
        revision=REVISION, stage=STAGE, invocation_head=expected_invocation_head,
        context_sha256=expected_context_sha256, specification_sha256=digest(spec),
        status="PASS" if all(c["passed"] for c in comparisons) else "FAIL",
        scientific_execution_valid=True, numerical_compatibility=all(c["passed"] for c in comparisons),
        comparisons=comparisons, comparison_details=details, resources=resources,
        job_receipts=receipt_descriptors, workload=spec,
        saved_verifier=dict(model_constructions=0, forwards=0, core_calls=0,
            raw_logit_scan_bytes=read_bytes, raw_logit_scan_scope="logical input bytes scanned across 81 comparisons; excludes integrity hashing"),
        quality_evaluation_is_new_unseen=False, gate_f_candidate=False, production_adoption=False)
