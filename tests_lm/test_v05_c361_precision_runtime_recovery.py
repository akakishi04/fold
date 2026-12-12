"""C361-R1 real Torch lazy-import regressions in fresh CPU-only processes.

These tests import the actual cudnn.rnn submodule; they do not replace it
with a fake module. No GPU, native learned weights, corpus or fit is used.
The C-side precision getter is an independent oracle in these tests only;
production configuration uses Torch's existing Python precision proxies.
"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


_CHILD = r'''
import importlib
import json
from pathlib import Path
import sys
import torch

assert sys.flags.isolated == 1 and sys.dont_write_bytecode
assert sys.pycache_prefix and not Path(sys.pycache_prefix).exists()
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
scenario = sys.argv[2]
assert not torch.cuda.is_initialized()
from fold_lm.v05 import c361_precision_adapter as adapter

def actual_precision(operator):
    return torch._C._get_fp32_precision_getter("cuda", operator)

def check_policy():
    flags = adapter._precision_flags()
    assert set(flags.values()) == {"ieee"}, flags
    for operator in ("conv", "rnn"):
        assert actual_precision(operator) == "ieee", operator
    adapter._check_runtime(torch.device("cpu"))
    return flags

def import_collision():
    retained_proxy = type(torch.backends.cudnn).rnn
    module = importlib.import_module("torch.backends.cudnn.rnn")
    assert torch.backends.cudnn.rnn is module
    assert type(torch.backends.cudnn).rnn is retained_proxy
    assert not hasattr(module, "fp32_precision")
    return module

def fixture_model():
    from fold_lm.v05 import causal_byte_core_ablation as original
    from fold_lm.v05_benchmarks.c360_final_parent import FinalOwner
    source = original.CausalByteCoreComparison(360001, "core64", original.CausalCoreConfig(fixture=True))
    record = original.state_record(source)
    owner = FinalOwner(360001, "core64", original.blob(record), original.digest(record))
    return adapter.FrozenC361Adapter(owner, dtype=torch.float32, device="cpu")

if scenario == "import-before-configure":
    module = import_collision()
    # Explicitly select the other real backend state so a fake module
    # attribute claiming IEEE cannot make this test pass.
    type(torch.backends.cudnn).rnn.fp32_precision = "tf32"
    assert actual_precision("rnn") == "tf32"
    runtime = adapter.configure_runtime("cpu")
    assert runtime["fp32_precision"] == check_policy()
    assert not hasattr(module, "fp32_precision")
elif scenario == "import-after-configure":
    before = adapter.configure_runtime("cpu")["fp32_precision"]
    module = import_collision()
    assert check_policy() == before
    assert adapter.configure_runtime("cpu")["fp32_precision"] == before
    assert not hasattr(module, "fp32_precision")
elif scenario == "import-after-construction":
    adapter.configure_runtime("cpu")
    model = fixture_model()
    tokens = torch.tensor([[257, 0, 255, 32]], dtype=torch.int64, device="cpu")
    before_logits, before_hidden = model(tokens)
    before_fingerprint = adapter.state_fingerprint(model)
    module = import_collision()
    after_logits, after_hidden = model(tokens)
    assert torch.equal(before_logits, after_logits)
    assert torch.equal(before_hidden, after_hidden)
    assert adapter.state_fingerprint(model) == before_fingerprint == model.cast_state_sha256
    assert (model.forward_calls, model.core_calls) == (2, 4)
    assert not hasattr(module, "fp32_precision")
    check_policy()
elif scenario == "native-state-drift":
    adapter.configure_runtime("cpu")
    model = fixture_model()
    module = import_collision()
    # Mutate the actual backend through an independent C-side entry point.
    # Runtime checks must notice this after the public name is shadowed.
    torch._C._set_fp32_precision_setter("cuda", "rnn", "tf32")
    assert actual_precision("rnn") == "tf32"
    assert adapter._precision_flags()["cudnn_rnn"] == "tf32"
    tokens = torch.tensor([[257, 1, 2]], dtype=torch.int64, device="cpu")
    try:
        model(tokens)
    except ValueError as error:
        assert "IEEE precision" in str(error), str(error)
    else:
        raise AssertionError("real backend precision drift was accepted")
    assert (model.forward_calls, model.core_calls) == (0, 0)
    adapter.configure_runtime("cpu")
    check_policy()
    model(tokens)
    assert (model.forward_calls, model.core_calls) == (1, 2)
    assert not hasattr(module, "fp32_precision")
else:
    raise AssertionError("unknown recovery scenario")

assert not torch.cuda.is_initialized()
assert sys.flags.isolated == 1 and sys.dont_write_bytecode
assert sys.pycache_prefix and not Path(sys.pycache_prefix).exists()
print(json.dumps(dict(scenario=scenario, torch_version=str(torch.__version__),
                      precision=check_policy(), backend_rnn=actual_precision("rnn"),
                      cuda_initialized=False, fake_module_attribute=False)))
'''


class C361PrecisionRuntimeRecoveryTests(unittest.TestCase):
    def run_fresh(self, scenario):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix="fold-c361-r1-import-") as temporary:
            unused_prefix = Path(temporary) / "unused-bytecode"
            self.assertFalse(unused_prefix.exists())
            completed = subprocess.run([sys.executable, "-I", "-B", "-X", "faulthandler", "-X",
                                        "pycache_prefix=" + str(unused_prefix), "-c",
                                        _CHILD, str(root), scenario], cwd=root,
                                       text=True, capture_output=True, encoding="utf-8", timeout=60)
            self.assertFalse(unused_prefix.exists())
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        result = json.loads(completed.stdout)
        self.assertEqual(result["scenario"], scenario)
        self.assertEqual(result["backend_rnn"], "ieee")
        self.assertEqual(set(result["precision"].values()), {"ieee"})
        self.assertFalse(result["cuda_initialized"] or result["fake_module_attribute"])

    def test_real_submodule_import_before_configuration_sets_backend_state(self):
        self.run_fresh("import-before-configure")

    def test_real_submodule_import_after_configuration_preserves_readback(self):
        self.run_fresh("import-after-configure")

    def test_real_submodule_import_after_model_construction_preserves_forward(self):
        self.run_fresh("import-after-construction")

    def test_real_backend_drift_after_import_is_rejected_before_forward(self):
        self.run_fresh("native-state-drift")


if __name__ == "__main__":
    unittest.main()
