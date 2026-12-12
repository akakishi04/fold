"""C361 CPU isolation and CUDA metadata ordering at explicit dependency boundaries.

Every case starts before any runtime configuration in a fresh process. CUDA
boundaries are instrumented, never executed; these tests do not qualify a GPU.
Real Torch precision configuration/readback remains active in every case.
"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


_CHILD = r'''
from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch
import torch

assert sys.flags.isolated == 1 and sys.dont_write_bytecode
assert sys.pycache_prefix and not Path(sys.pycache_prefix).exists()
assert not torch.cuda.is_initialized()
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
scenario = sys.argv[2]
from fold_lm.v05 import c361_precision_adapter as adapter

assert not adapter._CONFIGURED and not adapter._CUDA_CONFIGURED
assert not torch.cuda.is_initialized()

def policy_is_strict():
    assert set(adapter._precision_flags().values()) == {"ieee"}
    assert torch.get_num_threads() == 2
    assert torch.get_default_dtype() == torch.float32
    assert torch.are_deterministic_algorithms_enabled()
    assert not torch.is_deterministic_algorithms_warn_only_enabled()
    assert torch.backends.cudnn.deterministic
    assert not torch.backends.cudnn.benchmark

@contextmanager
def cuda_fixture(*, available=True, version_failure=False):
    events = []
    initialized = False
    props = SimpleNamespace(name="invented-device", total_memory=123456,
                            major=9, minor=1, multi_processor_count=7,
                            uuid="invented-uuid")

    def is_available():
        events.append("available")
        assert not initialized
        policy_is_strict()
        return available

    def initialize():
        nonlocal initialized
        events.append("init")
        assert not initialized and not adapter._CUDA_CONFIGURED
        assert os.environ["CUBLAS_WORKSPACE_CONFIG"] == ":4096:8"
        policy_is_strict()
        initialized = True

    def properties(device):
        events.append("properties")
        assert initialized and device == torch.device("cuda:0")
        return props

    def version():
        events.append("cudnn-version")
        assert initialized and adapter._CUDA_CONFIGURED
        policy_is_strict()
        if version_failure:
            raise RuntimeError("invented cuDNN metadata failure")
        return 91100

    with patch.dict(os.environ, {"CUBLAS_WORKSPACE_CONFIG": ":4096:8"}), \
         patch.object(torch.cuda, "is_initialized", side_effect=lambda: initialized), \
         patch.object(torch.cuda, "is_available", side_effect=is_available), \
         patch.object(torch.cuda, "init", side_effect=initialize), \
         patch.object(torch.cuda, "get_device_properties", side_effect=properties), \
         patch.object(torch.backends.cudnn, "version", side_effect=version):
        yield events

@contextmanager
def forbid_gpu_queries(calls):
    def forbidden(name):
        def call(*args, **kwargs):
            calls.append(name)
            raise AssertionError("CPU configuration reached forbidden dependency: " + name)
        return call

    with ExitStack() as stack:
        stack.enter_context(patch.object(torch.backends.cudnn, "version",
                                         side_effect=forbidden("cudnn.version")))
        for name in ("is_available", "device_count", "get_device_capability",
                     "get_device_properties", "init", "_lazy_init"):
            stack.enter_context(patch.object(torch.cuda, name,
                                             side_effect=forbidden("cuda." + name)))
        yield

if scenario == "first-cpu-configuration":
    calls = []
    # Install guards before the first configure call. The real cuDNN version
    # function may return a cached answer later, masking its cold CUDA probes.
    with forbid_gpu_queries(calls):
        for _ in range(2):
            info = adapter.configure_runtime("cpu")
            assert info["execution_device"] == "cpu"
            assert info["device_identity"] is None
            assert info["cudnn_version"] is None  # Unqueried, not an invented version.
            assert info["cuda_runtime_version"] == torch.version.cuda
            assert info["fp32_precision"] == adapter._precision_flags()
            assert not adapter._CUDA_CONFIGURED
            policy_is_strict()
            assert not torch.cuda.is_initialized()
    assert calls == []
elif scenario == "cpu-after-cuda-configuration":
    calls = []
    with cuda_fixture() as events:
        adapter.configure_runtime("cuda:0")
        assert torch.cuda.is_initialized() and adapter._CUDA_CONFIGURED
        with forbid_gpu_queries(calls):
            info = adapter.configure_runtime("cpu")
            assert info["execution_device"] == "cpu"
            assert info["device_identity"] is None and info["cudnn_version"] is None
            assert torch.cuda.is_initialized() and adapter._CUDA_CONFIGURED
            policy_is_strict()
    assert calls == []
    assert events == ["available", "init", "properties", "cudnn-version"], events
elif scenario == "cuda-metadata-after-init":
    with cuda_fixture() as events:
        info = adapter.configure_runtime("cuda:0")
    assert events == ["available", "init", "properties", "cudnn-version"], events
    assert info["execution_device"] == "cuda:0"
    assert info["cudnn_version"] == 91100
    assert info["device_identity"] == dict(index=0, name="invented-device",
        total_memory=123456, major=9, minor=1, multi_processor_count=7,
        uuid="invented-uuid")
elif scenario == "cuda-unavailable":
    with cuda_fixture(available=False) as events:
        try:
            adapter.configure_runtime("cuda:0")
        except ValueError as error:
            assert "CUDA device is unavailable" in str(error), str(error)
        else:
            raise AssertionError("unavailable CUDA request was accepted")
    assert events == ["available"], events
    assert not adapter._CUDA_CONFIGURED
elif scenario == "cuda-metadata-failure":
    with cuda_fixture(version_failure=True) as events:
        try:
            adapter.configure_runtime("cuda:0")
        except RuntimeError as error:
            assert str(error) == "invented cuDNN metadata failure", str(error)
        else:
            raise AssertionError("CUDA metadata failure was suppressed")
    assert events == ["available", "init", "properties", "cudnn-version"], events
else:
    raise AssertionError("unknown CPU-isolation scenario")

assert not torch.cuda.is_initialized()
assert sys.flags.isolated == 1 and sys.dont_write_bytecode
assert sys.pycache_prefix and not Path(sys.pycache_prefix).exists()
print(json.dumps(dict(scenario=scenario, cuda_initialized=False,
                      torch_version=str(torch.__version__))))
'''


class C361CPURuntimeIsolationTests(unittest.TestCase):
    def run_fresh(self, scenario):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix="fold-c361-cpu-isolation-") as temporary:
            unused_prefix = Path(temporary) / "unused-bytecode"
            self.assertFalse(unused_prefix.exists())
            completed = subprocess.run(
                [sys.executable, "-I", "-B", "-X", "faulthandler", "-X",
                 "pycache_prefix=" + str(unused_prefix), "-c", _CHILD, str(root), scenario],
                cwd=root, text=True, capture_output=True, encoding="utf-8", timeout=60)
            self.assertFalse(unused_prefix.exists())
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        result = json.loads(completed.stdout)
        self.assertEqual(result["scenario"], scenario)
        self.assertFalse(result["cuda_initialized"])

    def test_first_cpu_configuration_does_not_query_cudnn_or_cuda(self):
        self.run_fresh("first-cpu-configuration")

    def test_cpu_configuration_preserves_existing_cuda_state_without_metadata_queries(self):
        self.run_fresh("cpu-after-cuda-configuration")

    def test_cuda_metadata_query_occurs_after_explicit_policy_and_initialization(self):
        self.run_fresh("cuda-metadata-after-init")

    def test_unavailable_cuda_never_queries_cudnn_metadata(self):
        self.run_fresh("cuda-unavailable")

    def test_cuda_cudnn_metadata_failure_is_not_suppressed(self):
        self.run_fresh("cuda-metadata-failure")


if __name__ == "__main__":
    unittest.main()
