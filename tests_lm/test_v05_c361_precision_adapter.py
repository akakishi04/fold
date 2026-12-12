"""C361 adapter checks: untrained fixtures and CPU execution, mocked CUDA only.

No test loads accepted weights, evaluates registered text, fits, or initializes
a real GPU. Passing these tests does not qualify the user's CUDA execution.
"""
from __future__ import annotations

from dataclasses import replace
import hashlib
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

from fold_lm.v05 import causal_byte_core_ablation as original
from fold_lm.v05 import c361_precision_adapter as adapter
from fold_lm.v05_benchmarks import c360_core_evidence as evidence
from fold_lm.v05_benchmarks.c360_final_parent import FinalOwner


def fixture_owner(seed, arm, record):
    raw = evidence.canonical_bytes(record)
    return FinalOwner(seed, arm, raw, hashlib.sha256(raw).hexdigest())


def fixture_windows(count=9):
    rows = []
    for index in range(count):
        raw = bytes([index, 255 - index, 65 + index])
        sequence = [original.BOS, *raw, original.EOS]
        rows.append(dict(id=f"invented-{index}", inputs=sequence[:-1], targets=sequence[1:]))
    return rows


def save_policy():
    precision_objects = (torch.backends, torch.backends.cuda.matmul, torch.backends.cudnn,
                         torch.backends.cudnn.conv, torch.backends.cudnn.rnn)
    return dict(threads=torch.get_num_threads(), deterministic=torch.are_deterministic_algorithms_enabled(),
                warn=torch.is_deterministic_algorithms_warn_only_enabled(),
                benchmark=torch.backends.cudnn.benchmark, cudnn_deterministic=torch.backends.cudnn.deterministic,
                precision=[(obj, obj.fp32_precision) for obj in precision_objects],
                configured=adapter._CONFIGURED, cuda_configured=adapter._CUDA_CONFIGURED)


def restore_policy(saved):
    torch.set_num_threads(saved["threads"])
    torch.use_deterministic_algorithms(saved["deterministic"], warn_only=saved["warn"])
    torch.backends.cudnn.benchmark = saved["benchmark"]
    torch.backends.cudnn.deterministic = saved["cudnn_deterministic"]
    for obj, value in saved["precision"]:
        obj.fp32_precision = value
    adapter._CONFIGURED = saved["configured"]
    adapter._CUDA_CONFIGURED = saved["cuda_configured"]


class C361PrecisionAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        saved = save_policy()
        cls.addClassCleanup(restore_policy, saved)
        adapter.configure_runtime("cpu")
        cls.sources, cls.owners = {}, {}
        config = original.CausalCoreConfig(fixture=True)
        for seed in original.SEEDS:
            for arm in original.ARMS:
                source = original.CausalByteCoreComparison(seed, arm, config).eval()
                cls.sources[seed, arm] = source
                cls.owners[seed, arm] = fixture_owner(seed, arm, original.state_record(source))

    def setUp(self):
        adapter.configure_runtime("cpu")

    def model(self, arm="core64", dtype=torch.float64, seed=360001):
        return adapter.FrozenC361Adapter(self.owners[seed, arm], dtype=dtype, device="cpu")

    def test_cpu_policy_readback_never_probes_or_initializes_cuda(self):
        with patch.object(torch.cuda, "is_available", side_effect=AssertionError("no CUDA probe")), \
             patch.object(torch.cuda, "init", side_effect=AssertionError("no CUDA init")):
            info = adapter.configure_runtime("cpu")
        self.assertEqual(info["execution_device"], "cpu")
        self.assertEqual(info["intraop_threads"], 2)
        self.assertEqual(info["default_dtype"], "torch.float32")
        self.assertTrue(info["deterministic_algorithms"])
        self.assertFalse(info["deterministic_warn_only"] or info["cudnn_benchmark"])
        self.assertTrue(info["cudnn_deterministic"])
        self.assertEqual(set(info["fp32_precision"]),
                         {"global", "cuda_matmul", "cudnn", "cudnn_conv", "cudnn_rnn"})
        self.assertEqual(set(info["fp32_precision"].values()), {"ieee"})
        self.assertIsNone(info["device_identity"])

    def test_cuda_policy_requires_workspace_and_uninitialized_device(self):
        with patch.dict(os.environ, {}, clear=False), \
             patch.object(torch.cuda, "init") as initialize, \
             patch.object(torch.cuda, "is_available") as available:
            os.environ.pop("CUBLAS_WORKSPACE_CONFIG", None)
            with patch.object(torch.cuda, "is_initialized", return_value=False):
                with self.assertRaisesRegex(ValueError, "workspace"):
                    adapter.configure_runtime("cuda:0")
            os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
            with patch.object(torch.cuda, "is_initialized", return_value=True):
                with self.assertRaisesRegex(ValueError, "before CUDA"):
                    adapter.configure_runtime("cuda:0")
            initialize.assert_not_called()
            available.assert_not_called()

    def test_unavailable_cuda_is_an_error_without_fallback(self):
        with patch.dict(os.environ, {"CUBLAS_WORKSPACE_CONFIG": ":4096:8"}), \
             patch.object(torch.cuda, "is_initialized", return_value=False), \
             patch.object(torch.cuda, "is_available", return_value=False), \
             patch.object(torch.cuda, "init") as initialize:
            with self.assertRaisesRegex(ValueError, "unavailable"):
                adapter.configure_runtime("cuda:0")
            initialize.assert_not_called()

    def test_mocked_cuda_policy_precedes_initialization_and_records_device(self):
        initialized = False
        seen = []

        def initialize():
            nonlocal initialized
            self.assertEqual(set(adapter._precision_flags().values()), {"ieee"})
            self.assertTrue(torch.are_deterministic_algorithms_enabled())
            self.assertFalse(torch.is_deterministic_algorithms_warn_only_enabled())
            self.assertFalse(torch.backends.cudnn.benchmark)
            self.assertEqual(os.environ["CUBLAS_WORKSPACE_CONFIG"], ":4096:8")
            seen.append("initialized-after-policy")
            initialized = True

        props = SimpleNamespace(name="invented-device", total_memory=123456, major=9, minor=1,
                                multi_processor_count=7, uuid="invented-uuid")
        with patch.dict(os.environ, {"CUBLAS_WORKSPACE_CONFIG": ":4096:8"}), \
             patch.object(adapter, "_CUDA_CONFIGURED", False), \
             patch.object(torch.cuda, "is_initialized", side_effect=lambda: initialized), \
             patch.object(torch.cuda, "is_available", return_value=True), \
             patch.object(torch.cuda, "init", side_effect=initialize), \
             patch.object(torch.backends.cudnn, "version", return_value=91100), \
             patch.object(torch.cuda, "get_device_properties", return_value=props) as get_props:
            info = adapter.configure_runtime("cuda:0")
        self.assertEqual(seen, ["initialized-after-policy"])
        get_props.assert_called_once_with(torch.device("cuda:0"))
        self.assertEqual(info["device_identity"], dict(index=0, name="invented-device", total_memory=123456,
                                                      major=9, minor=1, multi_processor_count=7,
                                                      uuid="invented-uuid"))
        self.assertEqual(info["execution_device"], "cuda:0")

    def test_gpu_adapter_cannot_allocate_before_explicit_runtime_configuration(self):
        with patch.object(adapter, "_CUDA_CONFIGURED", False), \
             patch.object(adapter, "_decode_owner") as decode, \
             patch.object(torch.cuda, "init") as initialize:
            with self.assertRaisesRegex(ValueError, "configured"):
                adapter.FrozenC361Adapter(self.owners[360001, "gru64"],
                                         dtype=torch.float32, device="cuda:0")
            decode.assert_not_called()
            initialize.assert_not_called()

    def test_nine_cpu_double_owners_match_original_outputs_and_hidden(self):
        tokens = torch.tensor([[original.BOS, 65, 0, 255, original.PAD], [21, 22, 23, 24, 25]],
                              dtype=torch.int64)
        for (seed, arm), source in self.sources.items():
            with self.subTest(seed=seed, arm=arm):
                model = self.model(arm, torch.float64, seed)
                hidden = torch.arange(2 * source.width, dtype=torch.float64).reshape(
                    1, 2, source.width) / (2 * source.width)
                with torch.inference_mode():
                    expected, expected_hidden = source(tokens, hidden)
                actual, actual_hidden = model(tokens, hidden)
                torch.testing.assert_close(actual, expected, rtol=0, atol=1e-12)
                torch.testing.assert_close(actual_hidden, expected_hidden, rtol=0, atol=1e-12)
                self.assertEqual((model.seed, model.arm, model.width, model.dtype, str(model.device)),
                                 (seed, arm, source.width, torch.float64, "cpu"))
                self.assertEqual(model.cast_state_sha256, model.source_state_sha256)
                self.assertEqual(adapter.state_fingerprint(model), model.cast_state_sha256)
                self.assertEqual((model.forward_calls, model.core_calls),
                                 (1, 2 if arm == "core64" else 0))

    def test_float32_cast_matches_independent_numpy_conversion_and_hash(self):
        for arm in original.ARMS:
            with self.subTest(arm=arm):
                owner = self.owners[360001, arm]
                model = self.model(arm, torch.float32)
                expected = {}
                for name, record in owner.state_record().items():
                    values = np.asarray(record["values"], dtype=np.float64).astype(np.float32)
                    expected[name] = dict(shape=record["shape"], dtype="float32", values=values.tolist())
                    actual = dict(model.named_parameters())[name].detach().reshape(-1).numpy()
                    self.assertTrue(np.array_equal(actual, values), name)
                self.assertEqual(model.cast_state_sha256, evidence.digest(expected))
                self.assertEqual(adapter.state_fingerprint(model), evidence.digest(expected))
                self.assertEqual(model.source_state_sha256, owner.state_sha256)
                self.assertNotEqual(model.cast_state_sha256, model.source_state_sha256)

    def test_construction_preserves_cpu_rng_and_independent_storage(self):
        rng = torch.get_rng_state().clone()
        left, right = self.model(dtype=torch.float32), self.model(dtype=torch.float32)
        self.assertTrue(torch.equal(rng, torch.get_rng_state()))
        pools = [{p.data_ptr() for p in model.parameters()}
                 for model in (left, right, self.sources[360001, "core64"])]
        self.assertFalse(pools[0] & pools[1] or pools[0] & pools[2] or pools[1] & pools[2])
        before = adapter.state_fingerprint(right)
        with torch.no_grad():
            left.decoder.bias[0] += .25
        self.assertEqual(adapter.state_fingerprint(right), before)
        self.assertNotEqual(adapter.state_fingerprint(left), left.cast_state_sha256)
        self.assertEqual(self.owners[360001, "core64"].state_record(),
                         original.state_record(self.sources[360001, "core64"]))

    def test_frozen_forward_disallows_gradients_training_and_autocast(self):
        model = self.model(dtype=torch.float32)
        tokens = torch.tensor([[original.BOS, 1, 2]], dtype=torch.int64)
        with self.assertRaises(ValueError):
            model.train(True)
        with patch.object(torch.optim, "Adam", side_effect=AssertionError("optimizer forbidden")):
            logits, hidden = model(tokens)
        self.assertFalse(logits.requires_grad or hidden.requires_grad)
        self.assertTrue(all(not p.requires_grad and p.grad is None for p in model.parameters()))
        self.assertTrue(all(not part.training for part in model.modules()))
        with torch.autocast(device_type="cpu", dtype=torch.bfloat16):
            with self.assertRaisesRegex(ValueError, "autocast"):
                model(tokens)

    def test_future_suffix_does_not_change_prefix_in_either_precision(self):
        first = torch.tensor([[original.BOS, 10, 11, 12, 13]], dtype=torch.int64)
        second = torch.tensor([[original.BOS, 10, 11, 77, 78]], dtype=torch.int64)
        for dtype in (torch.float64, torch.float32):
            for arm in original.ARMS:
                with self.subTest(dtype=dtype, arm=arm):
                    model = self.model(arm, dtype)
                    a, _ = model(first)
                    b, _ = model(second)
                    torch.testing.assert_close(a[:, :3], b[:, :3], rtol=0, atol=0)
                    self.assertGreater(float((a[:, 3:] - b[:, 3:]).abs().max()), 1e-7)

    def test_padding_hidden_and_chunk_continuation_hold_in_both_precisions(self):
        short = torch.tensor([[original.BOS, 31, 32]], dtype=torch.int64)
        padded = torch.tensor([[original.BOS, 31, 32, original.PAD, original.PAD]], dtype=torch.int64)
        continuation = torch.tensor([[42, 43]], dtype=torch.int64)
        for dtype, tolerance in ((torch.float64, 1e-12), (torch.float32, 1e-5)):
            for arm in original.ARMS:
                with self.subTest(dtype=dtype, arm=arm):
                    model = self.model(arm, dtype)
                    first, first_hidden = model(short)
                    padded_logits, padded_hidden = model(padded)
                    rest, final_hidden = model(continuation, padded_hidden)
                    whole, whole_hidden = model(torch.cat((short, continuation), dim=1))
                    # Float32's tolerance is only a bounded software fixture
                    # across matrix shapes, not the C361 scientific criterion.
                    for a, b in ((first, padded_logits[:, :3]), (first_hidden, padded_hidden),
                                 (torch.cat((first, rest), dim=1), whole),
                                 (final_hidden, whole_hidden)):
                        torch.testing.assert_close(a, b, rtol=0, atol=tolerance)

    def test_core_working_state_resets_for_exactly_two_route_zero_calls(self):
        for dtype in (torch.float64, torch.float32):
            with self.subTest(dtype=dtype):
                model = self.model(dtype=dtype)
                seen = []

                def capture(_module, args, kwargs):
                    seen.append((args[0].clone(), args[1].clone(), kwargs["route_index"]))

                handle = model.core.register_forward_pre_hook(capture, with_kwargs=True)
                try:
                    model(torch.tensor([[original.BOS, 1, 2], [3, 4, 5]], dtype=torch.int64))
                    model(torch.tensor([[original.BOS, 7, 8], [9, 10, 11]], dtype=torch.int64))
                finally:
                    handle.remove()
                self.assertEqual(len(seen), 4)
                for offset in (0, 2):
                    first, second = seen[offset:offset + 2]
                    self.assertEqual(first[0].shape, (6, 1, 64))
                    self.assertTrue(bool((first[0] == 0).all()))
                    self.assertGreater(float(second[0].abs().max()), 0)
                    self.assertEqual(first[0].dtype, dtype)
                    self.assertTrue(torch.equal(first[1], second[1]))
                    self.assertEqual((first[2], second[2]), (0, 0))
                self.assertEqual((model.forward_calls, model.core_calls), (2, 4))

    def test_prepared_batches_use_native_dimensions_order_and_mask(self):
        rows = fixture_windows()
        batches = adapter.prepare_batches(rows, "cpu")
        self.assertEqual([tokens.shape for tokens, _, _ in batches], [(8, 128), (1, 128)])
        self.assertEqual([item for _, _, ids in batches for item in ids], [row["id"] for row in rows])
        actual_targets = []
        for tokens, targets, _ in batches:
            self.assertEqual(tokens.dtype, torch.int64)
            self.assertEqual(targets.dtype, torch.int64)
            self.assertEqual(tokens.device, torch.device("cpu"))
            self.assertTrue(bool((tokens[:, 4:] == original.PAD).all()))
            self.assertTrue(bool((targets[:, 4:] == original.IGNORE).all()))
            actual_targets.extend(targets[targets != original.IGNORE].tolist())
        self.assertEqual(actual_targets, [x for row in rows for x in row["targets"]])
        rows[0]["inputs"][0] = 42
        self.assertEqual(int(batches[0][0][0, 0]), original.BOS)

    def test_repeated_and_fresh_restoration_preserve_output_and_cast_hash(self):
        tokens = torch.tensor([[original.BOS, 255, 0, 32]], dtype=torch.int64)
        for dtype in (torch.float64, torch.float32):
            for arm in original.ARMS:
                with self.subTest(dtype=dtype, arm=arm):
                    left, right = self.model(arm, dtype), self.model(arm, dtype)
                    first, hidden = left(tokens)
                    second, second_hidden = left(tokens)
                    restored, restored_hidden = right(tokens)
                    for a, b in ((first, second), (first, restored), (hidden, second_hidden),
                                 (hidden, restored_hidden)):
                        torch.testing.assert_close(a, b, rtol=0, atol=0)
                    self.assertEqual(adapter.state_fingerprint(left), left.cast_state_sha256)
                    self.assertEqual(adapter.state_fingerprint(right), right.cast_state_sha256)
                    self.assertEqual(left.cast_state_sha256, right.cast_state_sha256)

    def test_invalid_inputs_and_hidden_stop_before_forward_work(self):
        model = self.model(dtype=torch.float32)
        cases = [torch.tensor([[original.PAD]]), torch.tensor([[1, original.PAD, 2]]),
                 torch.tensor([[-1]]), torch.tensor([[original.VOCAB]]),
                 torch.zeros((1, 1), dtype=torch.float32), torch.tensor([1, 2]),
                 torch.empty((0, 1), dtype=torch.int64), torch.empty((1, 0), dtype=torch.int64),
                 torch.zeros((9, 1), dtype=torch.int64), torch.zeros((1, 129), dtype=torch.int64),
                 torch.empty((1, 1), dtype=torch.int64, device="meta")]
        for index, tokens in enumerate(cases):
            with self.subTest(case=index), self.assertRaises((TypeError, ValueError)):
                model(tokens)
        tokens = torch.tensor([[1, 2]], dtype=torch.int64)
        hidden_cases = [torch.zeros((1, 1, 64), dtype=torch.float64),
                        torch.zeros((1, 1, 63), dtype=torch.float32),
                        torch.full((1, 1, 64), float("nan"), dtype=torch.float32),
                        torch.empty((1, 1, 64), dtype=torch.float32, device="meta")]
        for index, hidden in enumerate(hidden_cases):
            with self.subTest(hidden=index), self.assertRaises((TypeError, ValueError)):
                model(tokens, hidden)
        self.assertEqual((model.forward_calls, model.core_calls), (0, 0))

    def test_bad_parent_digest_identity_and_layout_are_rejected(self):
        owner = self.owners[360001, "gru64"]
        for bad in (replace(owner, seed=True), replace(owner, seed=99), replace(owner, arm="core64"),
                    replace(owner, state_sha256="0" * 64)):
            with self.subTest(seed=bad.seed, arm=bad.arm), self.assertRaises(ValueError):
                adapter.FrozenC361Adapter(bad, dtype=torch.float32, device="cpu")

    def test_finite_double_parameters_that_overflow_float32_are_rejected(self):
        record = self.owners[360001, "gru64"].state_record()
        record["decoder.bias"]["values"][0] = 1e300
        owner = fixture_owner(360001, "gru64", record)
        with self.assertRaisesRegex(ValueError, "cast produces"):
            adapter.FrozenC361Adapter(owner, dtype=torch.float32, device="cpu")

    def test_unregistered_dtype_and_device_paths_are_rejected(self):
        owner = self.owners[360001, "gru64"]
        for dtype, device in ((torch.float16, "cpu"), (torch.bfloat16, "cpu"),
                              (torch.float64, "cuda:0"), (torch.float32, "cuda:1"),
                              (torch.float32, "cuda"), (torch.float32, "cpu:0"),
                              (torch.float32, "meta")):
            with self.subTest(dtype=dtype, device=device), self.assertRaises(ValueError):
                adapter.FrozenC361Adapter(owner, dtype=dtype, device=device)

    def test_runtime_precision_drift_is_rejected_before_computation(self):
        model = self.model(dtype=torch.float32)
        torch.backends.cudnn.rnn.fp32_precision = "tf32"
        try:
            with self.assertRaisesRegex(ValueError, "IEEE"):
                model(torch.tensor([[1, 2]], dtype=torch.int64))
        finally:
            adapter.configure_runtime("cpu")
        self.assertEqual((model.forward_calls, model.core_calls), (0, 0))

    def test_runtime_rejects_tf32_environment_override(self):
        with patch.dict(os.environ, {"TORCH_ALLOW_TF32_CUBLAS_OVERRIDE": "1"}):
            with self.assertRaisesRegex(ValueError, "override"):
                adapter.configure_runtime("cpu")

    def test_validator_rejects_precision_gradient_buffers_and_topology_changes(self):
        for mode in ("precision", "gradient", "buffer", "nonfinite", "training", "topology"):
            with self.subTest(mode=mode):
                model = self.model(dtype=torch.float32)
                if mode == "precision":
                    model.double()
                elif mode == "gradient":
                    model.decoder.bias.requires_grad_(True)
                elif mode == "buffer":
                    model.register_buffer("unexpected", torch.zeros(1))
                elif mode == "nonfinite":
                    with torch.no_grad():
                        model.decoder.bias[0] = float("inf")
                elif mode == "training":
                    model.gru.train(True)
                else:
                    model.gru.bidirectional = True
                with self.assertRaises(ValueError):
                    adapter.validate_adapter(model)

    def test_prepare_batches_rejects_malformed_or_duplicate_windows(self):
        duplicate = fixture_windows(2)
        duplicate[1]["id"] = duplicate[0]["id"]
        bad_rows = [[], duplicate, [dict(id="bad", inputs=[1, 2], targets=[9, 3])],
                    [dict(id="bad", inputs=[original.PAD], targets=[1])],
                    [dict(id="bad", inputs=[1], targets=[original.BOS])],
                    [dict(id=3, inputs=[1], targets=[2])]]
        for index, rows in enumerate(bad_rows):
            with self.subTest(case=index), self.assertRaises(ValueError):
                adapter.prepare_batches(rows, "cpu")


if __name__ == "__main__":
    unittest.main()
