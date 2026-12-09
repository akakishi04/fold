"""C355 selector software contracts; fits use only five synthetic letters."""
from __future__ import annotations

import json
import math
import unittest
from unittest.mock import Mock, patch

import torch
from torch import nn

from fold_lm.v05 import factored_command_selector as selector
from fold_lm.v05 import language_task


TOY_TEXTS = list("abcde")
TOY_LABELS = list(selector.LABELS)
TOY_MENTIONED = ["ASSERT", "REPLACE", "RETRACT", "END_SCOPE", "ASSERT"]


class TinySelector(nn.Module):
    """Small injected table, never the registered model or command cohort."""

    def __init__(self, seed, arm):
        super().__init__()
        self.seed, self.arm = seed, arm
        self.table = nn.Parameter(torch.arange(1, 56, dtype=torch.float64).reshape(5, 11) / 100)
        self.calls = 0
        self.modes = []
        self.input_ids = []

    def forward(self, tokens):
        self.calls += 1
        self.modes.append((self.training, torch.is_grad_enabled()))
        self.input_ids.append(id(tokens))
        return self.table[tokens[:, 1] - ord("a")]


class FixedSelector(nn.Module):
    def __init__(self, arm="factored"):
        super().__init__()
        self.arm = arm
        self.output = torch.arange(11, dtype=torch.float64).reshape(1, 11)
        self.seen = []
        self.modes = []

    def forward(self, tokens):
        self.seen.append(tokens.detach().clone())
        self.modes.append((self.training, torch.is_grad_enabled()))
        return self.output


class C355FactoredCommandSelectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_threads = torch.get_num_threads()
        torch.set_num_threads(2)
        cls.loop_results = {}

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.old_threads)

    @classmethod
    def loop_fixture(cls, arm):
        if arm not in cls.loop_results:
            messages = []
            model, receipt = selector.train_selector(
                TOY_TEXTS, TOY_LABELS, TOY_MENTIONED, selector.SEEDS[0], arm,
                model_factory=TinySelector, emit=messages.append)
            cls.loop_results[arm] = model, receipt, messages
        return cls.loop_results[arm]

    def test_01_actual_architecture_shape_and_precision(self):
        for arm in selector.ARMS:
            with self.subTest(arm=arm):
                model = selector.CommandSelector(selector.SEEDS[0], arm)
                result = model(selector.encode_commands(["abc", "甲乙"]))
                self.assertEqual(tuple(result.shape), (2, 11))
                self.assertEqual(result.dtype, torch.float64)
                self.assertEqual(result.device.type, "cpu")
                self.assertTrue(bool(torch.isfinite(result).all()))
                self.assertEqual(sum(p.numel() for p in model.parameters()), 9323)
                self.assertTrue(all(p.dtype == torch.float64 and p.device.type == "cpu"
                                    and p.requires_grad for p in model.parameters()))
                self.assertEqual((model.seed, model.arm), (selector.SEEDS[0], arm))
                self.assertEqual((model.backbone.config.width, model.backbone.config.modules,
                                  model.backbone.config.internal_steps), (16, 2, 2))
                self.assertEqual(tuple(model.state_dict()["backbone.decoder.weight"].shape), (11, 16))
                self.assertEqual(tuple(model.state_dict()["backbone.decoder.bias"].shape), (11,))

    def test_02_same_seed_initial_state_is_identical_across_arms(self):
        models = [selector.CommandSelector(selector.SEEDS[0], arm) for arm in selector.ARMS]
        self.assertEqual(len({selector.model_fingerprint(model) for model in models}), 1)
        for i, left in enumerate(models):
            for right in models[i + 1:]:
                self.assertFalse({p.data_ptr() for p in left.parameters()}
                                 & {p.data_ptr() for p in right.parameters()})
        other = selector.CommandSelector(selector.SEEDS[1], selector.ARMS[0])
        self.assertNotEqual(selector.model_fingerprint(models[0]), selector.model_fingerprint(other))

    def test_03_constructor_preserves_global_torch_state(self):
        rng = torch.random.get_rng_state().clone()
        dtype, threads = torch.get_default_dtype(), torch.get_num_threads()
        selector.CommandSelector(selector.SEEDS[0], "factored")
        self.assertTrue(torch.equal(rng, torch.random.get_rng_state()))
        self.assertEqual((torch.get_default_dtype(), torch.get_num_threads()), (dtype, threads))
        ordinary = language_task.ShortByteLanguageModel(language_task.LanguageTaskConfig())
        self.assertEqual(ordinary.decoder.out_features, 256)

    def test_04_constructor_rejects_noncanonical_seed_and_arm(self):
        for seed in (True, False, 355001.0, "355001", -1, 2**63, None):
            with self.subTest(seed=seed), self.assertRaises(ValueError):
                selector.CommandSelector(seed, "flat")
        for arm in (True, 0, None, "FLAT", "", "other"):
            with self.subTest(arm=arm), self.assertRaises(ValueError):
                selector.CommandSelector(selector.SEEDS[0], arm)

    def test_05_every_input_uses_constant_task_route(self):
        model = selector.CommandSelector(selector.SEEDS[0], "factored")
        seen = []
        handle = model.backbone.register_forward_pre_hook(lambda _module, args: seen.append(args))
        try:
            tokens = selector.encode_commands(["x", "y"])
            model(tokens)
        finally:
            handle.remove()
        self.assertEqual(len(seen), 1)
        self.assertEqual(len(seen[0]), 2)
        self.assertIs(seen[0][0], tokens)
        self.assertTrue(torch.equal(seen[0][1], torch.zeros(2, dtype=torch.int64)))

    def test_06_effective_capacity_and_inactive_rows_are_explicit(self):
        expected = {"flat": ([0, 1, 2, 3, 4], [5, 6, 7, 8, 9, 10], 9221),
                    "flat_aux": ([0, 1, 2, 3, 4, 7, 8, 9, 10], [5, 6], 9289),
                    "factored": ([5, 6, 7, 8, 9, 10], [0, 1, 2, 3, 4], 9238)}
        for arm, (active, inactive, effective) in expected.items():
            with self.subTest(arm=arm):
                usage = selector.parameter_usage(arm)
                self.assertEqual(usage["active_head_rows"], active)
                self.assertEqual(usage["inactive_head_rows"], inactive)
                self.assertEqual(usage["allocated_parameters"], 9323)
                self.assertEqual(usage["backbone_parameters"], 9136)
                self.assertEqual(usage["active_head_parameters"], len(active) * 17)
                self.assertEqual(usage["inactive_head_parameters"], len(inactive) * 17)
                self.assertEqual(usage["backbone_plus_active_head_parameters"], effective)
                self.assertEqual(set(active) | set(inactive), set(range(11)))
                self.assertFalse(set(active) & set(inactive))

    def test_07_flat_decoding_uses_only_actual_flat_logits(self):
        for arm in ("flat", "flat_aux"):
            for index, label in enumerate(selector.LABELS):
                values = [-10.0] * 5 + [1000.0] * 6
                values[index] = 1.0
                self.assertEqual(selector.decode(values, arm), label)

    def test_08_factored_decoding_requires_execute_and_actual_mention_argmax(self):
        for index, label in enumerate(selector.MENTIONED_LABELS):
            values = [1000.0] * 5 + [-1.0, 1.0] + [-10.0] * 4
            values[7 + index] = 2.0
            self.assertEqual(selector.decode(values, "factored"), label)
            values[5] = 3.0
            self.assertEqual(selector.decode(values, "factored"), "NOOP")

    def test_09_decoding_ties_take_first_argmax(self):
        tied = [0.0] * 11
        self.assertEqual(selector.decode(tied, "flat"), "ASSERT")
        self.assertEqual(selector.decode(tied, "flat_aux"), "ASSERT")
        self.assertEqual(selector.decode(tied, "factored"), "NOOP")
        tied[6] = 1.0
        self.assertEqual(selector.decode(tied, "factored"), "ASSERT")

    def test_10_decode_rejects_noncanonical_numeric_inputs(self):
        invalid = [None, tuple([0.0] * 11), [0.0] * 10, [0.0] * 12,
                   [0] * 11, [False] * 11, torch.zeros(11, dtype=torch.float64)]
        invalid += [[0.0] * 10 + [value] for value in (float("nan"), float("inf"), -float("inf"), "0", True)]
        for values in invalid:
            with self.subTest(values=repr(values)), self.assertRaises(ValueError):
                selector.decode(values, "factored")
        for arm in (False, 0, None, "missing"):
            with self.subTest(arm=arm), self.assertRaises(ValueError):
                selector.decode([0.0] * 11, arm)

    def test_11_predict_receives_only_canonical_command_tokens(self):
        model = FixedSelector()
        result = selector.predict(model, "甲")
        self.assertEqual(result, dict(arm="factored", logits=[float(i) for i in range(11)],
                                     prediction="END_SCOPE", calls=1, rows=1, nonpadding_tokens=5))
        self.assertEqual(len(model.seen), 1)
        self.assertTrue(torch.equal(model.seen[0], selector.encode_commands(["甲"])))
        self.assertEqual(model.modes, [(False, False)])

    def test_12_predict_preserves_training_mode_and_existing_hooks(self):
        for training in (True, False):
            model = FixedSelector().train(training)
            calls = []
            handle = model.register_forward_hook(lambda *_args: calls.append(True))
            try:
                selector.predict(model, "x")
                self.assertEqual(model.training, training)
                self.assertEqual(calls, [True])
                self.assertEqual(len(model._forward_hooks), 1)
            finally:
                handle.remove()
            self.assertFalse(model._forward_hooks)

    def test_13_predict_rejects_malformed_outputs_and_cleans_hooks(self):
        invalid = [None, [0.0] * 11, torch.zeros((1, 10), dtype=torch.float64),
                   torch.zeros((2, 11), dtype=torch.float64), torch.zeros((1, 11), dtype=torch.float32),
                   torch.full((1, 11), float("nan"), dtype=torch.float64),
                   torch.full((1, 11), float("inf"), dtype=torch.float64)]
        for output in invalid:
            model = FixedSelector()
            model.output = output
            with self.subTest(output=repr(output)), self.assertRaises(ValueError):
                selector.predict(model, "x")
            self.assertTrue(model.training)
            self.assertFalse(model._forward_hooks)

    def test_14_predict_propagates_model_failure_and_restores_state(self):
        class Broken(FixedSelector):
            def forward(self, _tokens):
                raise RuntimeError("synthetic failure")
        model = Broken()
        with self.assertRaisesRegex(RuntimeError, "synthetic failure"):
            selector.predict(model, "x")
        self.assertTrue(model.training)
        self.assertFalse(model._forward_hooks)

    def test_15_utf8_encoding_is_lossless_and_bounded(self):
        texts = ["é", "登録する", "a b", "a" * 126, "甲" * 42]
        tokens = selector.encode_commands(texts)
        selector.validate_tokens(tokens)
        for text, row in zip(texts, tokens.tolist(), strict=True):
            raw = text.encode("utf-8")
            self.assertEqual(row[:len(raw) + 2], [selector.BOS, *raw, selector.EOS])
            self.assertEqual(row[len(raw) + 2:], [selector.PAD] * (126 - len(raw)))
        for value in (None, True, 3, b"a", "", "  ", "a\x00b", "\ud800", "a" * 127, "甲" * 43):
            with self.subTest(value=repr(value)), self.assertRaises(ValueError):
                selector.encode_commands([value])
        for sequence in ([], (), "abc", None):
            with self.subTest(sequence=sequence), self.assertRaises(ValueError):
                selector.encode_commands(sequence)

    def test_16_forward_rejects_noncanonical_token_frames(self):
        base = selector.encode_commands(["abc"])
        invalid = [base.float(), base.bool(), base[:, :-1], base[:0], base.flatten()]
        for column, value in ((0, 0), (2, selector.PAD), (1, selector.BOS), (4, 12), (8, 65), (2, -1)):
            changed = base.clone()
            changed[0, column] = value
            invalid.append(changed)
        model = selector.CommandSelector(selector.SEEDS[0], "flat")
        for tokens in invalid:
            with self.subTest(tokens=tokens), self.assertRaises(ValueError):
                model(tokens)

    def test_17_training_tensors_encode_all_supervision_without_model_input(self):
        tensors = selector.training_tensors(TOY_TEXTS, TOY_LABELS, TOY_MENTIONED)
        self.assertEqual(set(tensors), {"tokens", "targets", "intent_targets", "mentioned_targets", "weights"})
        self.assertTrue(torch.equal(tensors["tokens"], selector.encode_commands(TOY_TEXTS)))
        self.assertEqual(tensors["targets"].tolist(), [0, 1, 2, 3, 4])
        self.assertEqual(tensors["intent_targets"].tolist(), [1, 1, 1, 1, 0])
        self.assertEqual(tensors["mentioned_targets"].tolist(), [0, 1, 2, 3, 0])
        self.assertEqual(tensors["weights"].tolist(), [1.0, 1.0, 1.0, 1.0, 1.0 / 12.0])
        for name in ("tokens", "targets", "intent_targets", "mentioned_targets"):
            self.assertEqual(tensors[name].dtype, torch.int64)
        self.assertEqual(tensors["weights"].dtype, torch.float64)
        self.assertTrue(all(value.device.type == "cpu" for value in tensors.values()))

    def test_18_objectives_match_independent_weighted_logsumexp(self):
        tensors = selector.training_tensors(TOY_TEXTS, TOY_LABELS, TOY_MENTIONED)
        logits = torch.sin(torch.arange(55, dtype=torch.float64).reshape(5, 11))
        weights = torch.tensor([1.0, 1.0, 1.0, 1.0, 1.0 / 12.0], dtype=torch.float64)
        rows = torch.arange(5)
        values = {}
        for name, indices, targets in (("flat", range(5), [0, 1, 2, 3, 4]),
                                      ("intent", (5, 6), [1, 1, 1, 1, 0]),
                                      ("mentioned", range(7, 11), [0, 1, 2, 3, 0])):
            head = logits[:, tuple(indices)]
            per_row = torch.logsumexp(head, dim=1) - head[rows, targets]
            values[name] = float((per_row * weights).sum() / weights.sum())
        expected = {"flat": 0.5 * values["flat"],
                    "flat_aux": 0.5 * (values["flat"] + values["mentioned"]),
                    "factored": 0.5 * (values["intent"] + values["mentioned"])}
        for arm in selector.ARMS:
            self.assertAlmostEqual(float(selector.objective(logits, tensors, arm)), expected[arm], places=14)

    def test_19_objective_gradients_touch_only_registered_output_rows(self):
        tensors = selector.training_tensors(TOY_TEXTS, TOY_LABELS, TOY_MENTIONED)
        for arm in selector.ARMS:
            logits = torch.zeros((5, 11), dtype=torch.float64, requires_grad=True)
            selector.objective(logits, tensors, arm).backward()
            self.assertTrue(torch.equal(logits.grad[:, selector.inactive_rows(arm)],
                                        torch.zeros((5, len(selector.inactive_rows(arm))), dtype=torch.float64)))
            self.assertTrue(bool((logits.grad[:, selector.active_rows(arm)] != 0).all()))

    def test_20_objective_rejects_reweighted_or_inconsistent_supervision(self):
        base = selector.training_tensors(TOY_TEXTS, TOY_LABELS, TOY_MENTIONED)
        invalid = []
        for name in ("targets", "intent_targets", "mentioned_targets"):
            changed = dict(base)
            changed[name] = base[name].to(torch.float64)
            invalid.append(changed)
        changes = [("targets", 0, True), ("targets", 0, 5), ("intent_targets", 0, 0),
                   ("intent_targets", 4, 1), ("mentioned_targets", 0, 1), ("mentioned_targets", 4, 4),
                   ("weights", 0, 1.0 / 12.0), ("weights", 4, 1.0), ("weights", 0, float("nan"))]
        for name, index, value in changes:
            changed = {key: tensor.clone() for key, tensor in base.items()}
            if value is True:
                changed[name] = changed[name].bool()
            else:
                changed[name][index] = value
            invalid.append(changed)
        invalid.extend([dict(base, extra=torch.ones(1)), {k: v for k, v in base.items() if k != "weights"}])
        for tensors in invalid:
            with self.subTest(tensors=tensors), self.assertRaises(ValueError):
                selector.objective(torch.zeros((5, 11), dtype=torch.float64), tensors, "factored")

    def test_21_objective_rejects_wrong_shape_dtype_or_nonfinite_logits(self):
        tensors = selector.training_tensors(TOY_TEXTS, TOY_LABELS, TOY_MENTIONED)
        invalid = [torch.zeros((5, 10), dtype=torch.float64), torch.zeros((4, 11), dtype=torch.float64),
                   torch.zeros((5, 11), dtype=torch.float32), torch.zeros((5, 11), dtype=torch.int64),
                   torch.full((5, 11), float("nan"), dtype=torch.float64),
                   torch.full((5, 11), float("inf"), dtype=torch.float64)]
        for logits in invalid:
            with self.subTest(logits=logits), self.assertRaises(ValueError):
                selector.objective(logits, tensors, "flat")

    def test_22_real_backbone_has_finite_gradients_for_every_arm(self):
        tensors = selector.training_tensors(["x", "y"], ["ASSERT", "NOOP"], ["ASSERT", "RETRACT"])
        for arm in selector.ARMS:
            model = selector.CommandSelector(selector.SEEDS[0], arm)
            selector.objective(model(tensors["tokens"]), tensors, arm).backward()
            self.assertTrue(any(p.grad is not None and bool((p.grad != 0).any())
                                for p in model.backbone.core.parameters()))
            self.assertTrue(all(p.grad is None or bool(torch.isfinite(p.grad).all()) for p in model.parameters()))
            for parameter in (model.backbone.decoder.weight, model.backbone.decoder.bias):
                self.assertEqual(int(torch.count_nonzero(parameter.grad[list(selector.inactive_rows(arm))])), 0)

    def test_23_full_synthetic_loops_measure_actual_work_for_all_arms(self):
        for arm in selector.ARMS:
            model, receipt, _ = self.loop_fixture(arm)
            self.assertEqual((receipt["steps"], model.calls), (400, 400))
            self.assertEqual(receipt["measured_work"], dict(forward_calls=400, rows=2000, backward_calls=400,
                                                          optimizer_steps=400, nonpadding_tokens=6000))
            self.assertEqual((receipt["optimizer_creations"], receipt["parameter_count"]), (1, 55))
            self.assertEqual((receipt["seed"], receipt["arm"], receipt["train_rows"]), (selector.SEEDS[0], arm, 5))

    def test_24_fit_receives_only_one_training_tensor_without_evaluation(self):
        for arm in selector.ARMS:
            model, receipt, _ = self.loop_fixture(arm)
            self.assertEqual(model.modes, [(True, True)] * 400)
            self.assertEqual(len(set(model.input_ids)), 1)
            self.assertEqual(receipt["evaluation_calls_during_fit"], 0)
            self.assertFalse(model.training)
            self.assertFalse(model._forward_hooks)

    def test_25_receipts_bind_supplied_tensor_values_and_final_weights(self):
        expected = selector.tensor_fingerprint(selector.training_tensors(TOY_TEXTS, TOY_LABELS, TOY_MENTIONED))
        fingerprints = []
        for arm in selector.ARMS:
            model, receipt, _ = self.loop_fixture(arm)
            self.assertEqual(receipt["training_tensors_sha256"], expected)
            self.assertEqual(receipt["initial_sha256"], selector.model_fingerprint(TinySelector(selector.SEEDS[0], arm)))
            self.assertEqual(receipt["final_sha256"], selector.model_fingerprint(model))
            self.assertNotEqual(receipt["initial_sha256"], receipt["final_sha256"])
            self.assertTrue(receipt["weights_changed"])
            fingerprints.append(receipt["initial_sha256"])
            self.assertEqual(len(receipt["losses"]), 400)
            self.assertTrue(all(type(loss) is float and math.isfinite(loss) and loss >= 0 for loss in receipt["losses"]))
            self.assertLess(receipt["losses"][-1], receipt["losses"][0])
            self.assertTrue(math.isfinite(receipt["wall_seconds"]))
            self.assertGreaterEqual(receipt["wall_seconds"], 0)
            json.dumps(receipt, allow_nan=False)
        self.assertEqual(len(set(fingerprints)), 1)

    def test_26_inactive_rows_stay_exact_after_all_synthetic_adam_updates(self):
        for arm in selector.ARMS:
            model, _receipt, _ = self.loop_fixture(arm)
            initial = TinySelector(selector.SEEDS[0], arm).table
            inactive, active = list(selector.inactive_rows(arm)), list(selector.active_rows(arm))
            self.assertTrue(torch.equal(model.table[:, inactive], initial[:, inactive]))
            self.assertFalse(torch.equal(model.table[:, active], initial[:, active]))
            self.assertTrue(bool((initial[:, inactive] != 0).all()))

    def test_27_progress_occurs_at_the_four_registered_boundaries(self):
        for arm in selector.ARMS:
            _model, _receipt, messages = self.loop_fixture(arm)
            self.assertEqual(len(messages), 4)
            for step, message in zip((100, 200, 300, 400), messages, strict=True):
                self.assertIn(f"step={step}/400", message)
                self.assertIn(f"arm={arm}", message)

    def test_28_bad_fit_contract_fails_before_factory(self):
        base = dict(train_texts=["a"], train_labels=["ASSERT"], train_mentioned=["ASSERT"],
                    seed=selector.SEEDS[0], arm="flat", steps=1)
        changes = [dict(train_texts=[]), dict(train_labels=[]), dict(train_labels=["BAD"]),
                   dict(train_labels=[0]), dict(train_labels=[True]), dict(train_mentioned=["NOOP"]),
                   dict(train_mentioned=[False]), dict(train_mentioned=[]), dict(train_mentioned=["REPLACE"]),
                   dict(seed=True), dict(seed=355001.0), dict(seed=354001), dict(arm=False), dict(arm="other"),
                   dict(steps=True), dict(steps=1.0), dict(steps=0), dict(steps=401)]
        for changed in changes:
            factory = Mock()
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                selector.train_selector(**dict(base, **changed), model_factory=factory)
            factory.assert_not_called()

    def test_29_factory_and_optimizer_receive_exact_identity_and_all_parameters(self):
        model = TinySelector(selector.SEEDS[0], "flat_aux")
        factory = Mock(return_value=model)
        created = []
        real_adam = torch.optim.Adam

        def capture(parameters, **kwargs):
            copied = list(parameters)
            created.append((copied, kwargs))
            return real_adam(copied, **kwargs)

        with patch.object(selector.torch.optim, "Adam", side_effect=capture):
            selector.train_selector(["a"], ["ASSERT"], ["ASSERT"], selector.SEEDS[0], "flat_aux",
                                    steps=1, model_factory=factory)
        factory.assert_called_once_with(selector.SEEDS[0], "flat_aux")
        self.assertEqual(len(created), 1)
        self.assertEqual([id(p) for p in created[0][0]], [id(p) for p in model.parameters()])
        self.assertEqual(created[0][1], dict(lr=0.01, betas=(0.9, 0.999), eps=1e-8, weight_decay=0.0))

    def test_30_nonfinite_gradient_stops_before_optimizer_update(self):
        model = TinySelector(selector.SEEDS[0], "factored")
        handle = model.table.register_hook(lambda grad: torch.full_like(grad, float("inf")))
        before = selector.model_fingerprint(model)
        try:
            with self.assertRaisesRegex(ValueError, "gradients"):
                selector.train_selector(["a"], ["ASSERT"], ["ASSERT"], selector.SEEDS[0], "factored",
                                        steps=1, model_factory=lambda _seed, _arm: model)
        finally:
            handle.remove()
        self.assertEqual(selector.model_fingerprint(model), before)
        self.assertFalse(model._forward_hooks)

    def test_31_fit_failure_cleans_forward_and_optimizer_hooks(self):
        class Broken(TinySelector):
            def forward(self, _tokens):
                raise RuntimeError("synthetic fit failure")
        model = Broken(selector.SEEDS[0], "flat")
        optimizers = []
        real_adam = torch.optim.Adam

        def capture(parameters, **kwargs):
            optimizer = real_adam(parameters, **kwargs)
            optimizers.append(optimizer)
            return optimizer

        with patch.object(selector.torch.optim, "Adam", side_effect=capture):
            with self.assertRaisesRegex(RuntimeError, "synthetic fit failure"):
                selector.train_selector(["a"], ["ASSERT"], ["ASSERT"], selector.SEEDS[0], "flat",
                                        steps=1, model_factory=lambda _seed, _arm: model)
        self.assertFalse(model._forward_hooks)
        self.assertEqual(len(optimizers), 1)
        self.assertFalse(optimizers[0]._optimizer_step_post_hooks)

    def test_32_factory_model_type_arm_and_precision_are_checked(self):
        wrong_arm = TinySelector(selector.SEEDS[0], "factored")
        wrong_dtype = TinySelector(selector.SEEDS[0], "flat").float()
        frozen = TinySelector(selector.SEEDS[0], "flat").requires_grad_(False)
        empty = FixedSelector("flat")
        for model in (None, object(), wrong_arm, wrong_dtype, frozen, empty):
            with self.subTest(model=repr(model)), self.assertRaises(ValueError):
                selector.train_selector(["a"], ["ASSERT"], ["ASSERT"], selector.SEEDS[0], "flat",
                                        steps=1, model_factory=lambda _seed, _arm: model)

    def test_33_flat_objective_is_independent_of_noop_mentioned_target(self):
        models = []
        for mentioned in ("ASSERT", "END_SCOPE"):
            model, _receipt = selector.train_selector(["a"], ["NOOP"], [mentioned], selector.SEEDS[0], "flat",
                                                       steps=2, model_factory=TinySelector)
            models.append(selector.model_fingerprint(model))
        self.assertEqual(models[0], models[1])

    def test_34_tensor_hash_binds_name_shape_dtype_and_value(self):
        base = torch.tensor([1.0, 2.0], dtype=torch.float64)
        original = selector.tensor_fingerprint(dict(x=base))
        for value in (dict(y=base), dict(x=base.reshape(1, 2)), dict(x=base.float()), dict(x=base + 1)):
            self.assertNotEqual(original, selector.tensor_fingerprint(value))
        self.assertEqual(selector.tensor_fingerprint(dict(x=base, y=base + 1)),
                         selector.tensor_fingerprint(dict(y=base + 1, x=base)))

    def test_35_untrained_state_survives_pure_json_roundtrip(self):
        model = selector.CommandSelector(selector.SEEDS[0], "factored")
        state = model.state_dict()
        raw = json.loads(selector.blob({key: value.tolist() for key, value in state.items()}))
        restored = {key: torch.tensor(value, dtype=state[key].dtype) for key, value in raw.items()}
        replay = selector.CommandSelector(selector.SEEDS[1], "factored")
        replay.load_state_dict(restored, strict=True)
        self.assertEqual(selector.model_fingerprint(model), selector.model_fingerprint(replay))

    def test_36_configuration_locks_objectives_and_allocated_capacity(self):
        config = selector.configuration()
        self.assertEqual((config["parameters"], config["decoder_outputs"], config["task_route"]), (9323, 11, 0))
        self.assertEqual(config["labels"], ["ASSERT", "REPLACE", "RETRACT", "END_SCOPE", "NOOP"])
        self.assertEqual(config["intent_labels"], ["NO_EXECUTE", "EXECUTE"])
        self.assertEqual(config["arms"], ["flat", "flat_aux", "factored"])
        self.assertEqual(config["training"]["objectives"], {
            "flat": [{"head": "flat", "coefficient": 0.5}],
            "flat_aux": [{"head": "flat", "coefficient": 0.5}, {"head": "mentioned", "coefficient": 0.5}],
            "factored": [{"head": "intent", "coefficient": 0.5}, {"head": "mentioned", "coefficient": 0.5}]})
        self.assertEqual(config["training"]["class_weights"], [1.0, 1.0, 1.0, 1.0, 1.0 / 12.0])
        self.assertEqual(config["training"]["steps"], 400)
        self.assertFalse(config["training"]["evaluation_during_fit"])
        self.assertEqual(selector.SEEDS, (355001, 355002, 355003, 355004, 355005))
        self.assertEqual(config["inference_input"], "command bytes only")
        json.dumps(config, allow_nan=False)

    def test_37_synthetic_fit_preserves_global_torch_settings(self):
        dtype, threads = torch.get_default_dtype(), torch.get_num_threads()
        rng = torch.random.get_rng_state().clone()
        selector.train_selector(["a"], ["ASSERT"], ["ASSERT"], selector.SEEDS[0], "flat",
                                steps=1, model_factory=TinySelector)
        self.assertEqual((torch.get_default_dtype(), torch.get_num_threads()), (dtype, threads))
        self.assertTrue(torch.equal(rng, torch.random.get_rng_state()))


if __name__ == "__main__":
    unittest.main()
