"""C354 command selector/data contracts; no scientific cohort is fitted.

The complete 400-update helper loop is exercised on five single-character toy
rows and a 25-parameter synthetic model. Real FOLD checks are untrained forward
and gradient smoke checks only. No accepted native input/checkpoint is opened.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
import unittest
from unittest.mock import Mock

import torch
from torch import nn

from fold_lm.v05 import language_task
from fold_lm.v05 import memory_command_selector as selector
from fold_lm.v05_benchmarks import c354_command_data as data


class FixedSelector(nn.Module):
    def __init__(self, output=None):
        super().__init__()
        self.output = (torch.tensor([[0.0, 1.0, 2.0, 3.0, 4.0]], dtype=torch.float64)
                       if output is None else output)
        self.seen = []

    def forward(self, tokens):
        self.seen.append(tokens.detach().clone())
        return self.output


class TinySelector(nn.Module):
    def __init__(self, _seed):
        super().__init__()
        self.table = nn.Parameter(torch.zeros((5, 5), dtype=torch.float64))
        self.calls = 0
        self.modes = []

    def forward(self, tokens):
        self.calls += 1
        self.modes.append((self.training, torch.is_grad_enabled()))
        return self.table[tokens[:, 1] - ord("a")]


class C354CommandSelectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_threads = torch.get_num_threads()
        torch.set_num_threads(2)
        cls._loop_result = None

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.old_threads)

    @classmethod
    def loop_fixture(cls):
        if cls._loop_result is None:
            messages = []
            model, trace = selector.train_selector(list("abcde"), list(selector.LABELS), selector.SEEDS[0],
                                                   model_factory=TinySelector, emit=messages.append)
            cls._loop_result = model, trace, messages
        return cls._loop_result

    def test_01_complete_unique_dataset(self):
        rows = data.dataset()
        self.assertEqual(len(rows), 128)
        self.assertEqual(len({r["text"] for r in rows}), 128)
        self.assertEqual(len({r["id"] for r in rows}), 128)
        self.assertEqual(set(rows[0]), {"id", "text", "label", "language", "lexical_variant", "mode", "frame", "split"})

    def test_02_split_is_disjoint_checkerboard(self):
        rows = data.dataset()
        train = {r["text"] for r in rows if r["split"] == "TRAIN"}
        heldout = {r["text"] for r in rows if r["split"] == "HOLDOUT"}
        self.assertEqual((len(train), len(heldout)), (64, 64))
        self.assertFalse(train & heldout)
        for row in rows:
            self.assertEqual(row["split"] == "TRAIN", row["lexical_variant"] == row["frame"])

    def test_03_known_components_but_held_combinations(self):
        rows = data.dataset()
        for split in data.SPLITS:
            subset = [r for r in rows if r["split"] == split]
            self.assertEqual({r["language"] for r in subset}, set(data.LANGUAGES))
            self.assertEqual({r["mode"] for r in subset}, set(data.MODES))
            for key in ("frame", "lexical_variant"):
                self.assertEqual({r[key] for r in subset}, {0, 1})
            self.assertEqual(Counter(r["mode"] for r in subset), dict.fromkeys(data.MODES, 16))

    def test_04_keyword_mentions_are_not_all_commands(self):
        rows = data.dataset()
        for language in data.LANGUAGES:
            for action in selector.LABELS[:-1]:
                for phrase in data.PHRASES[language][action]:
                    subset = [r for r in rows if phrase in r["text"]]
                    self.assertEqual(len(subset), 8)
                    self.assertEqual(Counter(r["label"] for r in subset), {action: 2, "NOOP": 6})
                    self.assertTrue(all(r["label"] == "NOOP" for r in subset if r["mode"] != "DO"))

    def test_05_weighted_classes_have_equal_mass(self):
        for split in data.SPLITS:
            counts = Counter(r["label"] for r in data.dataset() if r["split"] == split)
            self.assertEqual(counts, {"ASSERT": 4, "REPLACE": 4, "RETRACT": 4, "END_SCOPE": 4, "NOOP": 48})
            self.assertEqual([counts[k] * w for k, w in zip(selector.LABELS, selector.CLASS_WEIGHTS)], [4.0] * 5)

    def test_06_manifest_hashes_actual_data(self):
        rows, manifest = data.dataset(), data.manifest()
        self.assertEqual(manifest["sha256"], hashlib.sha256(selector.blob(rows)).hexdigest())
        for split in data.SPLITS:
            subset = [r for r in rows if r["split"] == split]
            self.assertEqual(manifest["splits"][split]["sha256"], hashlib.sha256(selector.blob(subset)).hexdigest())
            self.assertEqual(manifest["splits"][split]["nonpadding_tokens"],
                             sum(len(r["text"].encode()) + 2 for r in subset))

    def test_07_dataset_returns_independent_rows(self):
        first, second = data.dataset(), data.dataset()
        first[0]["label"] = "NOOP"
        first.pop()
        self.assertEqual(second, data.dataset())

    def test_08_utf8_roundtrip_and_padding(self):
        texts = ["é", "登録する", "a b"]
        tokens = selector.encode_commands(texts)
        self.assertEqual(tuple(tokens.shape), (3, 128))
        selector.validate_tokens(tokens)
        for text, row in zip(texts, tokens.tolist()):
            raw = text.encode()
            self.assertEqual(row[:len(raw) + 2], [selector.BOS, *raw, selector.EOS])
            self.assertEqual(row[len(raw) + 2:], [selector.PAD] * (126 - len(raw)))

    def test_09_no_truncation_byte_limit(self):
        self.assertEqual(selector.encode_commands(["a" * 126])[0, -1].item(), selector.EOS)
        self.assertEqual(len(selector.command_bytes("甲" * 42)), 126)
        for text in ("a" * 127, "甲" * 43):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "byte limit"):
                selector.encode_commands([text])

    def test_10_invalid_commands_rejected(self):
        for value in (None, 3, True, b"a", "", "  ", "a\x00b", "\ud800"):
            with self.subTest(value=repr(value)), self.assertRaises(ValueError):
                selector.encode_commands([value])
        for values in ([], (), "abc", None):
            with self.subTest(values=values), self.assertRaises(ValueError):
                selector.encode_commands(values)

    def test_11_real_architecture_has_five_outputs(self):
        model = selector.CommandSelector(selector.SEEDS[0])
        result = model(selector.encode_commands(["abc", "甲乙"]))
        self.assertEqual(tuple(result.shape), (2, 5))
        self.assertTrue(bool(torch.isfinite(result).all()))
        self.assertEqual(sum(p.numel() for p in model.parameters()), 9221)
        self.assertTrue(all(p.dtype == torch.float64 and p.device.type == "cpu" for p in model.parameters()))
        self.assertEqual((model.backbone.config.modules, model.backbone.config.internal_steps), (2, 2))

    def test_12_constructor_preserves_global_state(self):
        rng, dtype, threads = torch.random.get_rng_state().clone(), torch.get_default_dtype(), torch.get_num_threads()
        selector.CommandSelector(selector.SEEDS[0])
        self.assertTrue(torch.equal(rng, torch.random.get_rng_state()))
        self.assertEqual(torch.get_default_dtype(), dtype)
        self.assertEqual(torch.get_num_threads(), threads)
        ordinary = language_task.ShortByteLanguageModel(language_task.LanguageTaskConfig())
        self.assertEqual(ordinary.decoder.out_features, 256)

    def test_13_seed_reproducibility_without_shared_storage(self):
        a, b = (selector.CommandSelector(selector.SEEDS[0]) for _ in range(2))
        other = selector.CommandSelector(selector.SEEDS[1])
        self.assertEqual(selector.model_fingerprint(a), selector.model_fingerprint(b))
        self.assertNotEqual(selector.model_fingerprint(a), selector.model_fingerprint(other))
        self.assertFalse({p.data_ptr() for p in a.parameters()} & {p.data_ptr() for p in b.parameters()})

    def test_14_real_backward_smoke(self):
        model = selector.CommandSelector(selector.SEEDS[0])
        logits = model(selector.encode_commands(["x", "y"]))
        torch.nn.functional.cross_entropy(logits, torch.tensor([0, 1])).backward()
        self.assertTrue(any(p.grad is not None and bool((p.grad != 0).any()) for p in model.backbone.core.parameters()))
        self.assertTrue(all(p.grad is None or bool(torch.isfinite(p.grad).all()) for p in model.parameters()))

    def test_15_predict_only_receives_command_tokens(self):
        model = FixedSelector()
        result = selector.predict(model, "甲")
        self.assertEqual(set(result), {"logits", "prediction", "calls", "rows", "nonpadding_tokens"})
        self.assertEqual(result, dict(logits=[0.0, 1.0, 2.0, 3.0, 4.0], prediction="NOOP", calls=1, rows=1,
                                     nonpadding_tokens=5))
        self.assertEqual(len(model.seen), 1)
        self.assertTrue(torch.equal(model.seen[0], selector.encode_commands(["甲"])))

    def test_16_predict_tie_uses_first_actual_argmax(self):
        result = selector.predict(FixedSelector(torch.ones((1, 5), dtype=torch.float64)), "x")
        self.assertEqual(result["prediction"], "ASSERT")

    def test_17_predict_restores_mode_and_hooks(self):
        for training in (True, False):
            model = FixedSelector().train(training)
            selector.predict(model, "x")
            self.assertEqual(model.training, training)
            self.assertFalse(model._forward_hooks)

    def test_18_predict_rejects_malformed_outputs(self):
        bad = [None, [0] * 5, torch.zeros((1, 4), dtype=torch.float64),
               torch.zeros((2, 5), dtype=torch.float64), torch.zeros((1, 5), dtype=torch.float32),
               torch.full((1, 5), float("nan"), dtype=torch.float64),
               torch.full((1, 5), float("inf"), dtype=torch.float64)]
        for output in bad:
            model = FixedSelector()
            model.output = output
            with self.subTest(output=repr(output)), self.assertRaises(ValueError):
                selector.predict(model, "x")
            self.assertTrue(model.training)
            self.assertFalse(model._forward_hooks)

    def test_19_predict_exception_cleans_hook(self):
        class Broken(nn.Module):
            def forward(self, _tokens):
                raise RuntimeError("synthetic failure")
        model = Broken()
        with self.assertRaisesRegex(RuntimeError, "synthetic failure"):
            selector.predict(model, "x")
        self.assertTrue(model.training)
        self.assertFalse(model._forward_hooks)

    def test_20_forward_rejects_noncanonical_frames(self):
        base = selector.encode_commands(["abc"])
        cases = [base.float(), base[:, :-1], base[:0], base.flatten()]
        for column, value in ((0, 0), (2, selector.PAD), (1, selector.BOS), (4, 12), (8, 65), (2, -1)):
            changed = base.clone()
            changed[0, column] = value
            cases.append(changed)
        model = selector.CommandSelector(selector.SEEDS[0])
        for tokens in cases:
            with self.subTest(tokens=tokens), self.assertRaises(ValueError):
                model(tokens)

    def test_21_full_400_step_loop_counts_actual_work(self):
        model, trace, _ = self.loop_fixture()
        self.assertEqual(trace["steps"], 400)
        self.assertEqual(model.calls, 400)
        self.assertEqual(trace["measured_work"], dict(forward_calls=400, rows=2000, backward_calls=400,
                                                    optimizer_steps=400, nonpadding_tokens=6000))
        self.assertEqual(trace["optimizer_creations"], 1)
        self.assertEqual(trace["parameter_count"], 25)

    def test_22_full_loop_has_no_fit_evaluation(self):
        model, trace, _ = self.loop_fixture()
        self.assertEqual(model.modes, [(True, True)] * 400)
        self.assertEqual(trace["evaluation_calls_during_fit"], 0)
        self.assertFalse(model.training)
        self.assertFalse(model._forward_hooks)

    def test_23_trace_binds_exact_supplied_training_tensors(self):
        _, trace, _ = self.loop_fixture()
        expected = selector.tensor_fingerprint(dict(tokens=selector.encode_commands(list("abcde")),
                    targets=torch.arange(5, dtype=torch.int64),
                    weights=torch.tensor(selector.CLASS_WEIGHTS, dtype=torch.float64)))
        self.assertEqual(trace["training_tensors_sha256"], expected)
        self.assertEqual(trace["train_rows"], 5)

    def test_24_trace_binds_changed_final_weights(self):
        model, trace, _ = self.loop_fixture()
        self.assertTrue(trace["weights_changed"])
        self.assertNotEqual(trace["initial_sha256"], trace["final_sha256"])
        self.assertEqual(trace["final_sha256"], selector.model_fingerprint(model))
        self.assertEqual(len(trace["losses"]), 400)
        self.assertTrue(all(math.isfinite(x) and x >= 0 for x in trace["losses"]))
        self.assertGreaterEqual(trace["wall_seconds"], 0)
        json.dumps(trace, allow_nan=False)

    def test_25_fit_progress_is_bounded(self):
        _, _, messages = self.loop_fixture()
        self.assertEqual(len(messages), 4)
        for step, text in zip((100, 200, 300, 400), messages):
            self.assertIn(f"step={step}/400", text)

    def test_26_bad_training_contract_fails_before_factory(self):
        cases = [(["a"], [], selector.SEEDS[0], 1), (["a"], ["BAD"], selector.SEEDS[0], 1),
                 (["a"], [0], selector.SEEDS[0], 1), (["a"], ["NOOP"], 2, 1),
                 (["a"], ["NOOP"], selector.SEEDS[0], 0), (["a"], ["NOOP"], selector.SEEDS[0], 401)]
        for texts, labels, seed, steps in cases:
            factory = Mock()
            with self.subTest(seed=seed, labels=labels, steps=steps), self.assertRaises(ValueError):
                selector.train_selector(texts, labels, seed, steps=steps, model_factory=factory)
            factory.assert_not_called()

    def test_27_nonfinite_gradient_stops_before_update(self):
        model = TinySelector(0)
        model.table.register_hook(lambda grad: torch.full_like(grad, float("inf")))
        before = selector.model_fingerprint(model)
        with self.assertRaisesRegex(ValueError, "gradients"):
            selector.train_selector(["a"], ["ASSERT"], selector.SEEDS[0], steps=1,
                                    model_factory=lambda _seed: model)
        self.assertEqual(selector.model_fingerprint(model), before)
        self.assertFalse(model._forward_hooks)

    def test_28_tensor_hash_binds_shape_dtype_and_values(self):
        base = torch.tensor([1.0, 2.0], dtype=torch.float64)
        original = selector.tensor_fingerprint(dict(x=base))
        for changed in (base.reshape(1, 2), base.float(), base + 1):
            self.assertNotEqual(original, selector.tensor_fingerprint(dict(x=changed)))

    def test_29_configuration_is_fixed_and_data_free(self):
        config = selector.configuration()
        self.assertEqual(config["labels"], list(selector.LABELS))
        self.assertEqual(config["training"], dict(optimizer="Adam", lr=0.01, betas=[0.9, 0.999], eps=1e-8,
                         weight_decay=0.0, steps=400, batch="all supplied TRAIN rows",
                         evaluation_during_fit=False, clipping=False))
        self.assertEqual(config["task_route"], 0)
        self.assertNotIn("source", config)
        self.assertNotIn("state", config)

    def test_30_fit_does_not_modify_global_torch_settings(self):
        dtype, threads = torch.get_default_dtype(), torch.get_num_threads()
        rng = torch.random.get_rng_state().clone()
        selector.train_selector(["a"], ["ASSERT"], selector.SEEDS[0], steps=1, model_factory=TinySelector)
        self.assertEqual(torch.get_default_dtype(), dtype)
        self.assertEqual(torch.get_num_threads(), threads)
        self.assertTrue(torch.equal(rng, torch.random.get_rng_state()))


if __name__ == "__main__":
    unittest.main()
