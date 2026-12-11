"""V5-F CPU reference software checks using invented, untrained owners only.

The source models are freshly initialized with an explicit fixture flag.
Nothing here reads a native C360 artifact, fits weights, or uses corpus text.
These checks establish component behavior, not a scientific or GPU verdict.
"""
from __future__ import annotations

from dataclasses import replace
import hashlib
import json
import unittest
from unittest.mock import patch

import torch

from fold_lm.v05 import causal_byte_core_ablation as original
from fold_lm.v05 import c360_cpu_reference as adapter
from fold_lm.v05_benchmarks import c360_core_evidence as evidence
from fold_lm.v05_benchmarks.c360_final_parent import FinalOwner


def invented_owner(seed, arm, record):
    raw = evidence.canonical_bytes(record)
    return FinalOwner(seed, arm, raw, hashlib.sha256(raw).hexdigest())


def invented_windows():
    rows = []
    for index, raw in enumerate((b"ab\x00", b"\xffcd", b"qq", b"xyz12", b"ab\x00")):
        sequence = [original.BOS, *raw, original.EOS]
        rows.append(dict(id=f"invented-window-{index}",
                         inputs=sequence[:-1], targets=sequence[1:]))
    # A window in the middle of an invented document has no BOS. Its hidden
    # still resets during evaluation, matching the original window contract.
    rows[2] = dict(id="invented-continuation-window", inputs=[91, 92, 93],
                   targets=[92, 93, 94])
    return rows


class C360CPUReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_threads = torch.get_num_threads()
        torch.set_num_threads(2)
        cls.addClassCleanup(torch.set_num_threads, cls.previous_threads)
        cls.sources, cls.owners = {}, {}
        config = original.CausalCoreConfig(fixture=True)
        for seed in original.SEEDS:
            for arm in original.ARMS:
                model = original.CausalByteCoreComparison(seed, arm, config).eval()
                cls.sources[seed, arm] = model
                cls.owners[seed, arm] = invented_owner(seed, arm, original.state_record(model))

    def model(self, arm="core64", seed=360001):
        return adapter.FrozenC360CPUReference(self.owners[seed, arm])

    def assert_close(self, left, right, *, atol=1e-12):
        torch.testing.assert_close(left, right, rtol=0, atol=atol)

    def test_nine_owners_preserve_state_logits_and_hidden(self):
        tokens = torch.tensor([[original.BOS, 65, 0, 255, original.PAD],
                               [21, 22, 23, 24, 25]], dtype=torch.int64)
        for (seed, arm), source in self.sources.items():
            with self.subTest(seed=seed, arm=arm):
                model = self.model(arm, seed)
                hidden = torch.arange(2 * source.width, dtype=torch.float64).reshape(
                    1, 2, source.width) / (2 * source.width)
                with torch.inference_mode():
                    expected_logits, expected_hidden = source(tokens, hidden)
                actual_logits, actual_hidden = model(tokens, hidden)
                self.assert_close(actual_logits, expected_logits)
                self.assert_close(actual_hidden, expected_hidden)
                self.assertEqual((model.seed, model.arm, model.width),
                                 (seed, arm, source.width))
                self.assertEqual(model.source_state_sha256,
                                 self.owners[seed, arm].state_sha256)
                self.assertEqual(adapter.frozen_state_record(model),
                                 self.owners[seed, arm].state_record())
                self.assertEqual((model.forward_calls, model.core_calls),
                                 (1, 2 if arm == "core64" else 0))
                adapter.assert_parent_state(model)

    def test_future_suffix_cannot_change_prefix_logits(self):
        left = torch.tensor([[original.BOS, 10, 11, 12, 13]], dtype=torch.int64)
        right = torch.tensor([[original.BOS, 10, 11, 77, 78]], dtype=torch.int64)
        for arm in original.ARMS:
            with self.subTest(arm=arm):
                model = self.model(arm)
                a, _ = model(left)
                b, _ = model(right)
                self.assert_close(a[:, :3], b[:, :3], atol=0)
                self.assertGreater(float((a[:, 3:] - b[:, 3:]).abs().max()), 1e-7)

    def test_right_padding_stops_hidden_at_last_observed_token(self):
        short = torch.tensor([[original.BOS, 31, 32]], dtype=torch.int64)
        padded = torch.tensor([[original.BOS, 31, 32, original.PAD, original.PAD]],
                              dtype=torch.int64)
        continuation = torch.tensor([[42, 43]], dtype=torch.int64)
        for arm in original.ARMS:
            with self.subTest(arm=arm):
                model = self.model(arm)
                a, ha = model(short)
                b, hb = model(padded)
                self.assert_close(a, b[:, :3])
                self.assert_close(ha, hb)
                ca, hca = model(continuation, ha)
                cb, hcb = model(continuation, hb)
                self.assert_close(ca, cb)
                self.assert_close(hca, hcb)
                whole, final = model(torch.cat((short, continuation), dim=1))
                self.assert_close(whole, torch.cat((a, ca), dim=1))
                self.assert_close(final, hca)

    def test_core_has_two_route_zero_updates_and_resets_local_work(self):
        model = self.model("core64")
        observed = []

        def capture(_module, args, kwargs):
            observed.append((args[0].clone(), args[1].clone(), kwargs["route_index"]))

        handle = model.core.register_forward_pre_hook(capture, with_kwargs=True)
        try:
            tokens = torch.tensor([[original.BOS, 11, 12], [13, 14, 15]], dtype=torch.int64)
            model(tokens)
            model(tokens + 1)
        finally:
            handle.remove()
        self.assertEqual(len(observed), 4)
        for start in (0, 2):
            first, second = observed[start:start + 2]
            self.assertEqual(tuple(first[0].shape), (6, 1, 64))
            self.assertTrue(bool((first[0] == 0).all()))
            self.assertGreater(float(second[0].abs().max()), 0)
            self.assert_close(first[1], second[1], atol=0)
            self.assertEqual((first[2], second[2]), (0, 0))
        self.assertEqual((model.forward_calls, model.core_calls), (2, 4))

    def test_evaluation_masks_targets_preserves_order_and_resets_hidden(self):
        rows = invented_windows()
        all_targets = [token for row in rows for token in row["targets"]]
        for arm in original.ARMS:
            with self.subTest(arm=arm):
                model = self.model(arm)
                seen_hidden = []

                def capture(_module, args, kwargs):
                    seen_hidden.append(args[1] if len(args) > 1 else kwargs.get("hidden"))

                handle = model.register_forward_pre_hook(capture, with_kwargs=True)
                try:
                    actual = list(adapter.evaluate_windows(model, rows, batch_size=2))
                finally:
                    handle.remove()
                expected = list(original.evaluate_windows(self.sources[360001, arm],
                                                           rows, batch_size=2))
                self.assertEqual(len(actual), 3)
                self.assertEqual(seen_hidden, [None, None, None])
                self.assertEqual([i for _, _, ids in actual for i in ids],
                                 [row["id"] for row in rows])
                self.assertEqual(torch.cat([y for _, y, _ in actual]).tolist(), all_targets)
                for (a, ay, ai), (b, by, bi) in zip(actual, expected, strict=True):
                    self.assert_close(a, b)
                    self.assertEqual(a.shape[1], original.VOCAB)
                    self.assertTrue(torch.equal(ay, by))
                    self.assertEqual(ai, bi)
                self.assertEqual((model.forward_calls, model.core_calls),
                                 (3, 6 if arm == "core64" else 0))
                adapter.assert_parent_state(model)

    def test_construction_preserves_rng_and_has_independent_storage(self):
        before_rng = torch.get_rng_state().clone()
        before_dtype = torch.get_default_dtype()
        left, right = self.model(), self.model()
        source = self.sources[360001, "core64"]
        self.assertTrue(torch.equal(before_rng, torch.get_rng_state()))
        self.assertEqual(before_dtype, torch.get_default_dtype())
        stores = [{p.data_ptr() for p in model.parameters()} for model in (left, right, source)]
        self.assertFalse(stores[0] & stores[1] or stores[0] & stores[2] or stores[1] & stores[2])
        self.assertEqual(len(stores[0]), len(list(left.parameters())))
        with torch.no_grad():
            left.decoder.bias[0] += 0.25
        self.assertEqual(adapter.frozen_state_record(right), original.state_record(source))
        self.assertEqual(self.owners[360001, "core64"].state_record(), original.state_record(source))
        with self.assertRaises(ValueError):
            adapter.assert_parent_state(left)

    def test_frozen_inference_has_no_gradients_or_training_mode(self):
        with patch.object(torch.optim, "Adam", side_effect=AssertionError("no optimizer")), \
             patch.object(original, "TrainingSession", side_effect=AssertionError("no fitting")):
            model = self.model()
            with self.assertRaises(ValueError):
                model.train(True)
            self.assertIs(model.eval(), model)
            logits, hidden = model(torch.tensor([[original.BOS, 1, 2]], dtype=torch.int64))
        self.assertFalse(logits.requires_grad or hidden.requires_grad)
        self.assertTrue(all(not p.requires_grad and p.grad is None for p in model.parameters()))
        self.assertTrue(all(not child.training for child in model.modules()))
        self.assertEqual(list(model.buffers()), [])
        adapter.validate_reference(model)

    def test_serialized_restore_replays_and_returned_records_do_not_alias(self):
        tokens = torch.tensor([[original.BOS, 255, 0, 32]], dtype=torch.int64)
        for arm in original.ARMS:
            with self.subTest(arm=arm):
                model = self.model(arm)
                before = adapter.frozen_state_record(model)
                copied = json.loads(evidence.canonical_bytes(before))
                restored = adapter.FrozenC360CPUReference(invented_owner(model.seed, arm, copied))
                first, first_hidden = model(tokens)
                second, second_hidden = restored(tokens)
                self.assert_close(first, second, atol=0)
                self.assert_close(first_hidden, second_hidden, atol=0)
                copied["decoder.bias"]["values"][0] += 0.5
                before["decoder.bias"]["values"][1] += 0.5
                self.assertEqual(adapter.frozen_state_record(model),
                                 self.owners[360001, arm].state_record())
                adapter.assert_parent_state(model)
                adapter.assert_parent_state(restored)

    def test_forged_owner_identity_digest_and_noncanonical_json_are_rejected(self):
        owner = self.owners[360001, "gru64"]
        malformed = [replace(owner, seed=360001.0), replace(owner, seed=True),
                     replace(owner, seed=99), replace(owner, arm="unknown"),
                     replace(owner, arm="core64"), replace(owner, state_sha256="0" * 64),
                     replace(owner, state_json=bytearray(owner.state_json))]
        for raw in (b" " + owner.state_json, b'{"decoder.bias":0,' + owner.state_json[1:]):
            malformed.append(replace(owner, state_json=raw,
                                     state_sha256=hashlib.sha256(raw).hexdigest()))
        for index, item in enumerate(malformed):
            with self.subTest(case=index), self.assertRaises((TypeError, ValueError)):
                adapter.FrozenC360CPUReference(item)

    def test_malformed_tensor_records_and_nonzero_padding_are_rejected(self):
        for mode in ("name", "shape", "dtype", "length", "bool", "nan", "padding"):
            with self.subTest(mode=mode):
                record = self.owners[360001, "gru64"].state_record()
                field = record["decoder.bias"]
                if mode == "name":
                    record["unexpected"] = field
                elif mode == "shape":
                    field["shape"] = [1, 259]
                elif mode == "dtype":
                    field["dtype"] = "float32"
                elif mode == "length":
                    field["values"].pop()
                elif mode == "bool":
                    field["values"][0] = True
                elif mode == "nan":
                    field["values"][0] = float("nan")
                else:
                    record["embedding.weight"]["values"][original.PAD * 64] = 0.25
                raw = (json.dumps(record, sort_keys=True, separators=(",", ":"),
                                  allow_nan=True) + "\n").encode("utf-8")
                owner = FinalOwner(360001, "gru64", raw, hashlib.sha256(raw).hexdigest())
                with self.assertRaises((TypeError, ValueError)):
                    adapter.FrozenC360CPUReference(owner)

    def test_invalid_tokens_are_rejected_without_forward_work(self):
        model = self.model()
        cases = [torch.tensor([[original.PAD]]), torch.tensor([[1, original.PAD, 2]]),
                 torch.tensor([[-1]]), torch.tensor([[original.VOCAB]]),
                 torch.zeros((1, 1), dtype=torch.float32), torch.tensor([1, 2]),
                 torch.empty((0, 1), dtype=torch.int64), torch.empty((1, 0), dtype=torch.int64),
                 torch.zeros((1, original.WINDOW + 1), dtype=torch.int64)]
        for index, tokens in enumerate(cases):
            with self.subTest(case=index), self.assertRaises((TypeError, ValueError)):
                model(tokens)
        self.assertEqual((model.forward_calls, model.core_calls), (0, 0))

    def test_invalid_hidden_is_rejected_without_forward_work(self):
        model = self.model()
        tokens = torch.tensor([[1, 2]], dtype=torch.int64)
        cases = [torch.zeros((1, 1, 64), dtype=torch.float32),
                 torch.zeros((1, 1, 63), dtype=torch.float64),
                 torch.zeros((1, 2, 64), dtype=torch.float64),
                 torch.full((1, 1, 64), float("nan"), dtype=torch.float64),
                 torch.full((1, 1, 64), float("inf"), dtype=torch.float64)]
        for index, hidden in enumerate(cases):
            with self.subTest(case=index), self.assertRaises((TypeError, ValueError)):
                model(tokens, hidden)
        self.assertEqual((model.forward_calls, model.core_calls), (0, 0))

    def test_validator_rejects_precision_gradient_buffer_and_nonfinite_changes(self):
        for mode in ("float32", "requires_grad", "buffer", "nonfinite", "child_training"):
            with self.subTest(mode=mode):
                model = self.model()
                if mode == "float32":
                    model.float()
                elif mode == "requires_grad":
                    model.decoder.bias.requires_grad_(True)
                elif mode == "buffer":
                    model.register_buffer("unexpected", torch.zeros(1, dtype=torch.float64))
                elif mode == "nonfinite":
                    with torch.no_grad():
                        model.decoder.bias[0] = float("inf")
                else:
                    model.gru.train(True)
                with self.assertRaises((TypeError, ValueError)):
                    adapter.validate_reference(model)

    def test_evaluation_rejects_invalid_windows_and_batch_sizes(self):
        model = self.model("gru64")
        for batch_size in (0, -1, True, 1.5):
            with self.subTest(batch_size=batch_size), self.assertRaises((TypeError, ValueError)):
                list(adapter.evaluate_windows(model, invented_windows(), batch_size=batch_size))
        malformed = [[], [dict(id="bad", inputs=[1, 2], targets=[9, 3])],
                     [dict(id="bad", inputs=[original.BOS], targets=[original.PAD])],
                     [dict(id="bad", inputs=[original.PAD], targets=[1])]]
        for index, windows in enumerate(malformed):
            with self.subTest(case=index), self.assertRaises((TypeError, ValueError)):
                list(adapter.evaluate_windows(model, windows))
        self.assertEqual((model.forward_calls, model.core_calls), (0, 0))


if __name__ == "__main__":
    unittest.main()
