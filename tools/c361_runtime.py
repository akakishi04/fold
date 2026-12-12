"""C361 native runtime extension: explicit child policy and loaded-image sealing.

The accepted Q1 CPU fingerprint is unchanged. GPU evidence is acquired in a
separate fresh process using invented inputs before any registered model job.
"""
from __future__ import annotations

import ctypes
import hashlib
import importlib
import os
from pathlib import Path
import time

from tools import verification_boundary as b

WORKSPACE_CONFIG = ":4096:8"
MAX_IMAGES = 4096


def child_base_identity(qualified):
    """The only declared environment delta from Q1 is the cuBLAS workspace."""
    expected = b.strict_loads(b.canonical_bytes(qualified).decode("utf-8"))
    expected["environment"]["CUBLAS_WORKSPACE_CONFIG"] = WORKSPACE_CONFIG
    return expected


def loaded_images():
    """Enumerate stable same-process loaded images; borrowed handles stay open."""
    b.require(os.name == "nt" and ctypes.sizeof(ctypes.c_void_p) == 8,
              "native 64-bit Windows image enumeration required")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel.GetCurrentProcess.argtypes = []
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    kernel.GetModuleFileNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint32]
    kernel.GetModuleFileNameW.restype = ctypes.c_uint32
    psapi.EnumProcessModulesEx.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p),
                                         ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32), ctypes.c_uint32]
    psapi.EnumProcessModulesEx.restype = ctypes.c_int32
    process = kernel.GetCurrentProcess()
    previous = None
    for _ in range(4):
        handles = (ctypes.c_void_p * MAX_IMAGES)()
        needed = ctypes.c_uint32()
        if not psapi.EnumProcessModulesEx(process, handles, ctypes.sizeof(handles),
                                          ctypes.byref(needed), 3):
            raise ctypes.WinError(ctypes.get_last_error())
        b.require(0 < needed.value <= ctypes.sizeof(handles)
                  and needed.value % ctypes.sizeof(ctypes.c_void_p) == 0, "loaded-image count bound")
        paths = {}
        for handle in handles[:needed.value // ctypes.sizeof(ctypes.c_void_p)]:
            buf = ctypes.create_unicode_buffer(32768)
            size = kernel.GetModuleFileNameW(handle, buf, len(buf))
            if not size:
                raise ctypes.WinError(ctypes.get_last_error())
            b.require(size < len(buf) - 1, "truncated loaded-image path")
            path = Path(buf.value).resolve(strict=True)
            b.require(path.is_file(), "loaded image is not a regular file")
            paths[os.path.normcase(str(path))] = str(path)
        current = [paths[key] for key in sorted(paths)]
        if current == previous:
            return current
        previous = current
    raise ValueError("loaded-image inventory did not stabilize")


def image_records(hash_file=b.sha256_file):
    return [dict(path=path, bytes=Path(path).stat().st_size, sha256=hash_file(Path(path)))
            for path in loaded_images()]


def check_images(expected, *, hash_file=b.sha256_file):
    """Reject any newly loaded unprotected image; never extend after measurement."""
    registry = {os.path.normcase(row["path"]): row for row in expected}
    observed = loaded_images()
    b.require(len(registry) == len(expected), "duplicate protected loaded image")
    for name in observed:
        key = os.path.normcase(name)
        b.require(key in registry, "unprotected loaded image: " + name)
        row = registry[key]
        b.require(Path(name).stat().st_size == row["bytes"] and hash_file(Path(name)) == row["sha256"],
                  "loaded image changed: " + name)
    return dict(images=len(observed), inventory_sha256=b.digest([registry[os.path.normcase(p)] for p in observed]))


def hold_images(rows, cache):
    b.require(len({os.path.normcase(row["path"]) for row in rows}) == len(rows),
              "duplicate protected image lease")
    for row in rows:
        path = Path(row["path"])
        b.require(path.is_absolute() and path.stat().st_size == row["bytes"]
                  and cache.sha(path) == row["sha256"], "runtime image lease/hash mismatch")


def _qualification_cases():
    """Deciding fixtures; the caller must already hold every loaded image."""
    from fold_lm.v05 import causal_byte_core_ablation as original
    from fold_lm.v05 import c361_precision_adapter as adapter
    from fold_lm.v05_benchmarks.c360_final_parent import FinalOwner
    import torch
    tokens = torch.tensor([[257] + [int((i + j) % 256) for j in range(127)]
                           for i in range(8)], dtype=torch.int64, device="cpu")
    tokens[1, 90:] = 256
    tokens[2, 113:] = 256
    changed = tokens.clone()
    changed[0, 100:] = (changed[0, 100:] + 37) % 256
    results = []
    total_forwards, total_core = 0, 0
    for arm in original.ARMS:
        source = original.CausalByteCoreComparison(360001, arm, original.CausalCoreConfig(fixture=True)).eval()
        state = original.state_record(source)
        raw = original.blob(state)
        owner = FinalOwner(360001, arm, raw, hashlib.sha256(raw).hexdigest())
        cpu = adapter.FrozenC361Adapter(owner, dtype=torch.float32, device="cpu")
        gpu = adapter.FrozenC361Adapter(owner, dtype=torch.float32, device="cuda:0")
        before = adapter.state_fingerprint(gpu)
        with torch.inference_mode():
            ref, ref_hidden = source(tokens)
            ref_changed, _ = source(changed)
            low, _ = cpu(tokens)
            cpu(changed)
            actual, actual_hidden = gpu(tokens.to("cuda:0"))
            actual_changed, _ = gpu(changed.to("cuda:0"))
            replay, _ = gpu(tokens.to("cuda:0"))
        torch.cuda.synchronize()
        observed = actual.to(device="cpu", dtype=torch.float64)
        difference = (observed - ref).abs()
        replay_difference = float((replay - actual).abs().max().item())
        prefix_difference = float((actual_changed[0, :100] - actual[0, :100]).abs().max().item())
        hidden_difference = float((actual_hidden.to(device="cpu", dtype=torch.float64) - ref_hidden).abs().max())
        b.require(bool(torch.isfinite(observed).all()) and float(difference.max()) <= 1e-3
                  and bool((difference <= 1e-4 + 1e-4 * ref.abs()).all())
                  and float((low.double() - ref).abs().max()) <= 1e-3
                  and replay_difference <= 1e-6 and prefix_difference <= 1e-6
                  and hidden_difference <= 1e-3
                  and torch.equal(ref[0, :100], ref_changed[0, :100]), "GPU invented fixture mismatch")
        b.require(adapter.state_fingerprint(gpu) == before == gpu.cast_state_sha256
                  and adapter.state_fingerprint(cpu) == cpu.cast_state_sha256
                  and cpu.cast_state_sha256 == gpu.cast_state_sha256
                  and original.digest(original.state_record(source)) == owner.state_sha256,
                  "GPU qualification fixture weights changed")
        counts = [source.forward_calls, cpu.forward_calls, gpu.forward_calls]
        cores = [source.core_calls, cpu.core_calls, gpu.core_calls]
        b.require(counts == [2, 2, 3] and cores == ([4, 4, 6] if arm == "core64" else [0, 0, 0]),
                  "GPU software probe accounting")
        total_forwards += sum(counts)
        total_core += sum(cores)
        results.append(dict(arm=arm, max_logit_abs=float(difference.max()),
                            max_hidden_abs=hidden_difference, replay_max_abs=replay_difference,
                            prefix_max_abs=prefix_difference, forward_calls=counts, core_calls=cores))
        del source, cpu, gpu
    torch.cuda.synchronize()
    return dict(cases=results, forwards=total_forwards, core_calls=total_core, model_constructions=9)


def _discovery_cases():
    """Load width/arm-dependent libraries; discard every numerical output."""
    from fold_lm.v05 import causal_byte_core_ablation as original
    from fold_lm.v05 import c361_precision_adapter as adapter
    from fold_lm.v05_benchmarks.c360_final_parent import FinalOwner
    import torch
    tokens = torch.tensor([[257] + [int((i + j) % 256) for j in range(127)]
                           for i in range(8)], dtype=torch.int64, device="cpu")
    forwards = core_calls = 0
    for arm in original.ARMS:
        source = original.CausalByteCoreComparison(360001, arm, original.CausalCoreConfig(fixture=True)).eval()
        raw = original.blob(original.state_record(source))
        owner = FinalOwner(360001, arm, raw, hashlib.sha256(raw).hexdigest())
        cpu = adapter.FrozenC361Adapter(owner, dtype=torch.float32, device="cpu")
        model = adapter.FrozenC361Adapter(owner, dtype=torch.float32, device="cuda:0")
        with torch.inference_mode():
            source(tokens)
            cpu(tokens)
            model(tokens.to("cuda:0"))
        forwards += source.forward_calls + cpu.forward_calls + model.forward_calls
        core_calls += source.core_calls + cpu.core_calls + model.core_calls
        del source, cpu, model
    torch.cuda.synchronize()
    b.require(forwards == 9 and core_calls == 6, "bounded library discovery work")
    return dict(forwards=forwards, core_calls=core_calls, model_constructions=9, deciding=False)


def _driver_api_version():
    """Supported CUDA API, not the display-driver version label."""
    driver = ctypes.WinDLL("nvcuda", use_last_error=True)
    driver.cuDriverGetVersion.argtypes = [ctypes.POINTER(ctypes.c_int)]
    driver.cuDriverGetVersion.restype = ctypes.c_int
    version = ctypes.c_int()
    b.require(driver.cuDriverGetVersion(ctypes.byref(version)) == 0, "CUDA driver API query")
    return version.value


def gpu_probe(root, folder):
    """Discover libraries, then qualify under leases using separately built models."""
    from fold_lm.v05 import c361_precision_adapter as adapter
    from tools import verification_baseline as shared
    importlib.import_module("fold_lm.v05_benchmarks.model_c361_precision_bridge")
    started = time.perf_counter()
    runtime = adapter.configure_runtime("cuda:0")
    discovery = _discovery_cases()
    driver_api = _driver_api_version()
    images = image_records()
    b.require(any(Path(r["path"]).name.lower() == "nvcuda.dll" for r in images), "CUDA driver not sealed")
    # Discovery outputs are never judged or reused. The separate deciding
    # models/forwards start only after all discovered native images are leased.
    with shared.locked_cache(root, folder, "c361-gpu-prerequisite") as cache:
        hold_images(images, cache)
        qualified = _qualification_cases()
        check_images(images, hash_file=cache.sha)
        b.require(_driver_api_version() == driver_api, "driver API identity changed")
        # Cache closure rereads every protected image before PASS can return.
    return dict(schema="fold-c361-gpu-probe-v1", status="PASS", runtime=runtime,
                supported_cuda_driver_api=driver_api, images=images, discovery=discovery, **qualified,
                learned_parent_files_read=0, corpus_files_read=0, optimizer_constructions=0,
                seconds=time.perf_counter() - started,
                claim="current-run invented GPU prerequisite, not inherited Q1 GPU qualification")
