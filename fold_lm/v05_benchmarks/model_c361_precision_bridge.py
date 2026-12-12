"""One C361 frozen-owner process: restore, measure and save complete logits.

The supervisor launches each of the 36 jobs in a fresh native process and holds
all source/runtime/input leases. This producer never fits, updates, downloads,
or relaxes a numerical gate. A distinct NumPy-only verifier judges its outputs.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import sys
import time

import numpy as np
import torch

from fold_lm.v05 import causal_byte_core_ablation as original
from fold_lm.v05 import c361_precision_adapter as adapter
from . import c360_final_parent as parent_loader
from . import c360_wikitext_data as data
from . import c361_precision_evidence as evidence

require = evidence.require


def _write_json(path, record):
    raw = evidence.canonical_bytes(record)
    require(len(raw) <= 128 * 1024, "bounded job receipt")
    with Path(path).open("xb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())


def _process_memory():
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
        require(bool(read(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb)),
                "native process memory measurement failed")
        return dict(peak_rss_bytes=int(counters.PeakWorkingSetSize),
                    current_rss_bytes=int(counters.WorkingSetSize), source="Windows GetProcessMemoryInfo")
    if sys.platform.startswith("linux") or sys.platform == "darwin":
        import resource
        peak = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        return dict(peak_rss_bytes=peak * (1 if sys.platform == "darwin" else 1024),
                    current_rss_bytes=None, source="software-fixture getrusage")
    raise ValueError("unsupported process memory measurement")


def _cuda_memory(device):
    if torch.device(device).type != "cuda":
        return None
    free, total = torch.cuda.mem_get_info(device)
    return dict(allocated_bytes=int(torch.cuda.memory_allocated(device)),
                reserved_bytes=int(torch.cuda.memory_reserved(device)),
                peak_allocated_bytes=int(torch.cuda.max_memory_allocated(device)),
                peak_reserved_bytes=int(torch.cuda.max_memory_reserved(device)),
                device_free_bytes=int(free), device_total_bytes=int(total))


def _synchronize(device):
    if torch.device(device).type == "cuda":
        torch.cuda.synchronize(device)


def _state_fingerprint(model, pathway):
    if pathway == "original_cpu64":
        return original.digest(original.state_record(model))
    return adapter.state_fingerprint(model)


def _restore_owner(owner, pathway):
    if pathway == "original_cpu64":
        # The accepted validator requires trainable parameter flags. Preserve
        # them, but execute only eval/inference-mode forwards with no optimizer.
        model = original.CausalByteCoreComparison(owner.seed, owner.arm)
        original.restore_state(model, owner.state_record())
        model.eval()
        return model
    dtype = torch.float64 if pathway == "adapter_cpu64" else torch.float32
    device = "cuda:0" if pathway == "adapter_cuda32" else "cpu"
    return adapter.FrozenC361Adapter(owner, dtype=dtype, device=device)


@torch.inference_mode()
def _forward_pass(model, batches, *, device, phase, capture):
    """Time model/validation/valid-target selection; exclude D2H and file I/O."""
    require(type(capture) is bool and batches, "explicit capture and prepared batches")
    require(torch.is_inference_mode_enabled() and not torch.is_grad_enabled(), "inference-only pass")
    first_calls, first_core = model.forward_calls, model.core_calls
    saved = []
    _synchronize(device)
    gpu = torch.device(device).type == "cuda"
    begin = torch.cuda.Event(enable_timing=True) if gpu else None
    end = torch.cuda.Event(enable_timing=True) if gpu else None
    started = time.perf_counter()
    if begin is not None:
        begin.record()
    for tokens, targets, _ in batches:
        output, _ = model(tokens, hidden=None)
        valid = output[targets != original.IGNORE]
        require(valid.ndim == 2 and valid.shape[1] == original.VOCAB
                and bool(torch.isfinite(valid).all()), "finite valid-target logits")
        if capture:
            saved.append(valid)
    output = torch.cat(saved, dim=0) if capture else None
    if end is not None:
        end.record()
    _synchronize(device)
    seconds = time.perf_counter() - started
    event_seconds = float(begin.elapsed_time(end)) / 1000.0 if gpu else None
    record = dict(name=phase, forwards=model.forward_calls - first_calls,
                  core_calls=model.core_calls - first_core, seconds=seconds,
                  cuda_event_seconds=event_seconds, captured=capture)
    require(record["forwards"] == len(batches)
            and record["core_calls"] == (2 * len(batches) if model.arm == "core64" else 0),
            "observed pass work")
    return output, record


def _save_logits(folder, phase, output, pathway, device):
    require(phase in ("cold", "replay") and isinstance(output, torch.Tensor), "captured output")
    dtype = evidence.dtype_for(pathway)
    started = time.perf_counter()
    host = output.detach().to(device="cpu", non_blocking=False)
    _synchronize(device)
    transfer_seconds = time.perf_counter() - started
    started = time.perf_counter()
    raw = host.numpy().astype(dtype, copy=False).tobytes(order="C")
    encoding_seconds = time.perf_counter() - started
    name = phase + (".f64" if dtype == "<f8" else ".f32")
    started = time.perf_counter()
    with (Path(folder) / name).open("xb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    write_seconds = time.perf_counter() - started
    require(len(raw) == output.shape[0] * original.VOCAB * np.dtype(dtype).itemsize,
            "complete captured raw output")
    return dict(phase=phase, path=name, dtype=dtype, shape=list(output.shape),
                bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()), dict(
                    raw_output_transfer_seconds=transfer_seconds,
                    raw_output_encode_seconds=encoding_seconds,
                    raw_output_write_seconds=write_seconds)


def _measure_owner(model, batches, folder, *, pathway, device, started, costs):
    """Bounded numerical work; also exercised on invented software fixtures."""
    phases, outputs = [], []
    fingerprint_started = time.perf_counter()
    before = _state_fingerprint(model, pathway)
    costs["initial_state_fingerprint_seconds"] = time.perf_counter() - fingerprint_started
    require(model.forward_calls == model.core_calls == 0, "fresh owner before measured work")
    memory_after_cold = None
    for phase in evidence.PHASES:
        captured = phase in ("cold", "replay")
        output, record = _forward_pass(model, batches, device=device, phase=phase, capture=captured)
        phases.append(record)
        if phase == "cold":
            costs["cold_first_inference_seconds"] = time.perf_counter() - started
        if captured:
            descriptor, phase_costs = _save_logits(folder, phase, output, pathway, device)
            outputs.append(descriptor)
            for key, seconds in phase_costs.items():
                costs[key] = costs.get(key, 0.0) + seconds
            del output
        if phase == "cold":
            costs["cold_first_saved_output_seconds"] = time.perf_counter() - started
            memory_after_cold = dict(process=_process_memory(), cuda=_cuda_memory(device))
    fingerprint_started = time.perf_counter()
    after = _state_fingerprint(model, pathway)
    costs["final_state_fingerprint_seconds"] = time.perf_counter() - fingerprint_started
    require(after == before and all(p.grad is None for p in model.parameters()), "frozen model state/gradients changed")
    require(model.forward_calls == len(evidence.PHASES) * len(batches)
            and model.core_calls == (2 * model.forward_calls if model.arm == "core64" else 0),
            "complete observed model work")
    return dict(phases=phases, outputs=outputs, state_unchanged=True,
                cast_state_sha256=after, memory_after_cold=memory_after_cold)


def run_job(root, output_dir, *, job_index, invocation_head, context_sha256):
    """Run one fixed native job; there is no shortened/fixture production option."""
    require(sys.platform == "win32", "native Windows job required")
    require(type(job_index) is int and 0 <= job_index < len(evidence.jobs()), "registered job index")
    require(type(invocation_head) is str and evidence.HEX40.fullmatch(invocation_head)
            and type(context_sha256) is str and evidence.HEX64.fullmatch(context_sha256), "execution identities")
    root, folder = Path(root).resolve(), Path(output_dir)
    require(not folder.is_symlink() and (not folder.exists() or (folder.is_dir() and not any(folder.iterdir()))),
            "new empty job output directory")
    folder.mkdir(parents=True, exist_ok=True)
    job = evidence.jobs()[job_index]
    pathway = job["pathway"]
    device = "cuda:0" if pathway == "adapter_cuda32" else "cpu"
    started = time.perf_counter()
    runtime = adapter.configure_runtime(device)
    costs = dict(runtime_configuration_seconds=time.perf_counter() - started)
    memory_before = dict(process=_process_memory(), cuda=_cuda_memory(device))
    if device == "cuda:0":
        torch.cuda.reset_peak_memory_stats(device)
    stage_started = time.perf_counter()
    owners = parent_loader.load_c360_final_states(root)
    selected = [o for o in owners if (o.seed, o.arm) == (job["seed"], job["arm"])]
    require(len(owners) == 9 and len(selected) == 1, "exact authenticated parent owner selection")
    owner = selected[0]
    del owners, selected
    costs["parent_load_decode_seconds"] = time.perf_counter() - stage_started
    stage_started = time.perf_counter()
    prepared = data.load_prepared(root / evidence.PREPARED_DIRECTORY, verify=False)
    windows = evidence.selected_windows(prepared)
    workload = evidence.window_contract(windows)
    costs["prepared_data_load_seconds"] = time.perf_counter() - stage_started
    stage_started = time.perf_counter()
    model = _restore_owner(owner, pathway)
    _synchronize(device)
    costs["model_construct_restore_cast_transfer_seconds"] = time.perf_counter() - stage_started
    stage_started = time.perf_counter()
    batches = adapter.prepare_batches(windows, device)
    _synchronize(device)
    labels = torch.cat([targets[targets != original.IGNORE].cpu() for _, targets, _ in batches])
    require(len(batches) == evidence.BATCHES and len(labels) == evidence.TARGETS
            and hashlib.sha256(labels.numpy().astype("<i8", copy=False).tobytes()).hexdigest()
                == workload["labels_sha256"], "packed target sequence equals fixed workload")
    costs["batch_pack_transfer_validation_seconds"] = time.perf_counter() - stage_started
    require([r for _, _, ids in batches for r in ids] == [w["id"] for w in windows], "packed window order")
    measured = _measure_owner(model, batches, folder, pathway=pathway, device=device, started=started, costs=costs)
    memory_final = dict(process=_process_memory(), cuda=_cuda_memory(device))
    costs["worker_measured_seconds"] = time.perf_counter() - started
    parameter_bytes = sum(p.numel() * p.element_size() for p in model.parameters())
    gpu = device == "cuda:0"
    record = dict(schema="fold-c361-job-v1", experiment_id=evidence.EXPERIMENT_ID,
        revision=evidence.REVISION, invocation_head=invocation_head, context_sha256=context_sha256,
        specification_sha256=evidence.digest(evidence.specification()), job=job, runtime=runtime,
        parent_models=dict(path=parent_loader.PARENT_MODELS_PATH.as_posix(), bytes=parent_loader.PARENT_MODELS_BYTES,
            sha256=parent_loader.PARENT_MODELS_SHA256, file_read_operations=1, final_records_validated=9, selected_owners=1),
        prepared=dict(directory=evidence.PREPARED_DIRECTORY, manifest_sha256=evidence.MANIFEST_SHA256,
            contract=workload, file_read_operations=3,
            file_read_bytes=sum((root / evidence.PREPARED_DIRECTORY / name).stat().st_size
                                for name in ("archive.zip", "documents.json", "manifest.json"))),
        source_state_sha256=owner.state_sha256, cast_state_sha256=measured["cast_state_sha256"],
        state_unchanged=measured["state_unchanged"],
        parameter_count=sum(p.numel() for p in model.parameters()),
        parameter_bytes=parameter_bytes,
        requires_grad_parameter_tensors=sum(int(p.requires_grad) for p in model.parameters()),
        all_forwards_inference_mode=True,
        work=dict(model_constructions=1, parent_state_restores=1, full_passes=len(evidence.PHASES),
            forwards=model.forward_calls, core_calls=model.core_calls, optimizers=0, backwards=0,
            updates=0, fits=0, input_rows=len(windows) * len(evidence.PHASES),
            targets=len(labels) * len(evidence.PHASES), bytes=evidence.BYTE_TARGETS * len(evidence.PHASES)),
        phases=measured["phases"], outputs=measured["outputs"], costs=costs,
        transfers=dict(model_parameters_to_device_bytes=parameter_bytes if gpu else 0,
            prepared_inputs_to_device_bytes=sum(x.numel() * x.element_size() + y.numel() * y.element_size()
                                               for x, y, _ in batches) if gpu else 0,
            packed_labels_to_host_bytes=labels.numel() * labels.element_size() if gpu else 0,
            captured_logits_to_host_bytes=sum(o["bytes"] for o in measured["outputs"]) if gpu else 0,
            state_fingerprints_to_host_bytes=3 * parameter_bytes if gpu else 0),
        memory=dict(process_peak_rss_bytes=memory_final["process"]["peak_rss_bytes"],
            before_owner=memory_before, after_cold=measured["memory_after_cold"], after_all_passes=memory_final,
            process_scope=evidence.PROCESS_MEMORY_SCOPE, cuda_scope=evidence.CUDA_MEMORY_SCOPE),
        timing_scope=evidence.timing_scope())
    evidence.validate_job_receipt(record, job, windows, invocation_head=invocation_head, context_sha256=context_sha256)
    _write_json(folder / "receipt.json", record)
    return record
