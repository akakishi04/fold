"""C358 selector contracts on toy bytes only; every fit is at most two updates."""
from __future__ import annotations

import ctypes
import importlib
import math
import sys
import types
import unittest
from unittest.mock import Mock, patch

import torch
from torch import nn

from fold_lm.v05 import factored_command_selector as parent
from fold_lm.v05 import core_ablation_selector as selector


TEXTS = ["a", "b", "c", "d", "e!"]
LABELS = list(selector.LABELS)
MENTIONS = LABELS[:4] + ["REPLACE"]


class LetterTable(nn.Module):
    """Injected toy owner with independently countable synthetic core calls."""

    def __init__(self, seed, arm):
        super().__init__()
        self.seed, self.arm = seed, arm
        self.table = nn.Parameter(torch.arange(55, dtype=torch.float64).reshape(5, 11) / 50.0)
        self.backbone = nn.Module()
        if arm == "full":
            self.backbone.core = nn.Identity()
        self.observed = []
        self.core_repeats = 4

    def forward(self, tokens):
        self.observed.append((id(tokens), self.training, torch.is_grad_enabled()))
        values = self.table[tokens[:, 1] - ord("a")]
        if self.arm == "full":
            for _ in range(self.core_repeats):
                values = self.backbone.core(values)
        return values


def fit(arm="full", **kwargs):
    kwargs.setdefault("steps", 2)
    kwargs.setdefault("model_factory", LetterTable)
    return selector.train_selector(TEXTS, LABELS, MENTIONS, selector.SEEDS[0], arm, **kwargs)


class C358CoreAblationSelectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        previous = torch.get_num_threads()
        cls.addClassCleanup(torch.set_num_threads, previous)
        torch.set_num_threads(2)

    def test_01_registry_requires_no_tensor_or_model_construction(self):
        with patch.object(nn.Module, "__init__", side_effect=AssertionError("model construction")), \
                patch.object(torch, "empty", side_effect=AssertionError("tensor construction")):
            shapes = {arm: selector.shape_registry(arm) for arm in selector.ARMS}
            config = selector.configuration()
        for arm in selector.ARMS:
            self.assertEqual(sum(math.prod(shape) for shape in shapes[arm].values()), selector.PARAMETERS[arm])
            self.assertEqual(config["arm_parameter_usage"][arm]["allocated_parameters"], selector.PARAMETERS[arm])
        shapes["full"].clear()
        self.assertTrue(selector.shape_registry("full"))

    def test_02_actual_states_match_the_pure_registry(self):
        for arm in selector.ARMS:
            model = selector.CommandSelector(selector.SEEDS[0], arm)
            self.assertEqual({name: tuple(value.shape) for name, value in model.state_dict().items()},
                             selector.shape_registry(arm))
            self.assertEqual(sum(p.numel() for p in model.parameters()), selector.PARAMETERS[arm])
            self.assertTrue(all(p.requires_grad and p.dtype == torch.float64 and p.device.type == "cpu"
                                for p in model.parameters()))
        self.assertEqual(selector.PARAMETERS, {"full": 9323, "gru_only": 5995})

    def test_03_pair_copies_common_initial_state_with_independent_storage(self):
        pair = selector.new_pair(selector.SEEDS[0])
        full, baseline = pair["full"], pair["gru_only"]
        left, right = selector.common_state(full), baseline.state_dict()
        self.assertEqual(set(left), set(right))
        self.assertTrue(all(torch.equal(left[key], right[key]) for key in left))
        self.assertEqual(selector.common_fingerprint(full), selector.common_fingerprint(baseline))
        pointers = [p.data_ptr() for model in pair.values() for p in model.parameters()]
        self.assertEqual(len(pointers), len(set(pointers)))
        before = selector.model_fingerprint(baseline)
        with torch.no_grad():
            full.backbone.byte_embedding.weight[0, 0].add_(1)
        self.assertEqual(before, selector.model_fingerprint(baseline))
        expected = parent.CommandSelector(selector.SEEDS[0], "flat_aux")
        self.assertEqual(selector.common_fingerprint(expected), before)

    def test_04_pair_explicitly_overwrites_a_different_baseline_initial_state(self):
        original = selector.CommandSelector
        seen = []

        def construct(seed, arm):
            model = original(seed, arm)
            if arm == "gru_only":
                with torch.no_grad():
                    model.backbone.decoder.bias.add_(3)
                seen.append(selector.common_fingerprint(model))
            return model

        with patch.object(selector, "CommandSelector", side_effect=construct):
            pair = selector.new_pair(selector.SEEDS[1])
        self.assertNotEqual(seen[0], selector.common_fingerprint(pair["gru_only"]))
        self.assertEqual(selector.common_fingerprint(pair["full"]), selector.common_fingerprint(pair["gru_only"]))

    def test_05_constructor_and_import_preserve_torch_global_state(self):
        rng = torch.random.get_rng_state().clone()
        settings = (torch.get_default_dtype(), torch.get_num_threads(), torch.are_deterministic_algorithms_enabled())
        selector.new_pair(selector.SEEDS[2])
        with patch.object(parent.CommandSelector, "__init__", side_effect=AssertionError("import construction")):
            importlib.reload(selector)
        self.assertTrue(torch.equal(rng, torch.random.get_rng_state()))
        self.assertEqual(settings, (torch.get_default_dtype(), torch.get_num_threads(),
                                    torch.are_deterministic_algorithms_enabled()))

    def test_06_full_is_bitwise_equal_to_current_backbone_and_uses_four_core_calls(self):
        seed = selector.SEEDS[-1]
        tokens = selector.encode_commands(["a", "甲"])
        model = selector.CommandSelector(seed, "full")
        routes, core_calls = [], []
        handles = [model.backbone.register_forward_pre_hook(lambda _, args: routes.append(args)),
                   model.backbone.core.register_forward_hook(lambda *_: core_calls.append(True))]
        try:
            with torch.no_grad():
                actual = model(tokens)
                expected = parent.CommandSelector(seed, "flat_aux")(tokens)
        finally:
            for handle in handles:
                handle.remove()
        self.assertTrue(torch.equal(actual, expected))
        self.assertEqual(len(core_calls), 4)
        self.assertEqual(len(routes), 1)
        self.assertIs(routes[0][0], tokens)
        self.assertEqual(routes[0][1].tolist(), [0, 0])

    def test_07_gru_only_uses_causal_eos_and_has_no_core(self):
        model = selector.CommandSelector(selector.SEEDS[0], "gru_only")
        self.assertFalse(hasattr(model.backbone, "core"))
        self.assertFalse(any(".core." in name for name in model.state_dict()))
        tokens = selector.encode_commands(["ab", "甲乙"])
        with torch.no_grad():
            encoded, _ = model.backbone.local_encoder(model.backbone.byte_embedding(tokens))
            indices = (tokens != selector.PAD).sum(1) - 1
            pooled = encoded[torch.arange(len(tokens)), indices]
            expected = model.backbone.decoder(model.backbone.readout_norm(pooled))
            actual = model(tokens)
        self.assertTrue(torch.equal(expected, actual))
        self.assertEqual(tuple(actual.shape), (2, 11))
        self.assertEqual(actual.dtype, torch.float64)

    def test_08_configuration_retains_objective_and_marks_structural_cost_difference(self):
        config, previous = selector.configuration(), parent.configuration()
        self.assertEqual(selector.SEEDS, tuple(range(358001, 358006)))
        self.assertEqual(config["arms"], ["full", "gru_only"])
        self.assertFalse(config["identical_seed_state_across_arms"])
        self.assertTrue(config["identical_common_initial_state_across_arms"])
        self.assertEqual(config["core_calls_per_forward"], {"full": 4, "gru_only": 0})
        for arm in selector.ARMS:
            self.assertEqual(config["training"]["objectives"][arm], previous["training"]["objectives"]["flat_aux"])
        for key, value in previous["training"].items():
            if key != "objectives":
                self.assertEqual(config["training"][key], value)
        config["training"]["objectives"]["full"].clear()
        self.assertTrue(selector.configuration()["training"]["objectives"]["full"])

    def test_09_allocation_reports_inactive_head_and_unselected_route_separately(self):
        for arm, path_count, core_count in (("full", 8185, 3328), ("gru_only", 5961, 0)):
            usage = selector.parameter_usage(arm)
            self.assertEqual(usage["selected_loss_path_parameters"], path_count)
            self.assertEqual(usage["inactive_head_parameters"], 34)
            self.assertEqual(usage["inactive_head_rows"], [5, 6])
            self.assertEqual(usage["core_parameters"], core_count)
            self.assertEqual(usage["logical_parameter_bytes"], 8 * selector.PARAMETERS[arm])

    def test_10_invalid_seed_arm_and_steps_rejected_before_construction(self):
        for seed in (True, 358001.0, 357001, 358006, None):
            with self.assertRaises(ValueError):
                selector.CommandSelector(seed, "full")
            with self.assertRaises(ValueError):
                selector.new_pair(seed)
        for arm in (None, 1, "flat_aux", "FULL", "union"):
            for function in (selector.parameter_usage, selector.shape_registry):
                with self.assertRaises(ValueError):
                    function(arm)
            with self.assertRaises(ValueError):
                selector.CommandSelector(selector.SEEDS[0], arm)
        factory = Mock(side_effect=AssertionError("must not construct"))
        for steps in (False, 0, 401, 1.5):
            with self.assertRaises(ValueError):
                fit(steps=steps, model_factory=factory)
        factory.assert_not_called()

    def test_11_forward_accepts_only_canonical_command_tokens(self):
        tokens = selector.encode_commands(["abc"])
        invalid = [tokens.float(), tokens[:, :-1], tokens[:0], tokens.flatten()]
        for column, value in ((0, 0), (1, selector.BOS), (2, selector.PAD), (4, 12), (8, 65)):
            changed = tokens.clone()
            changed[0, column] = value
            invalid.append(changed)
        for arm in selector.ARMS:
            model = selector.CommandSelector(selector.SEEDS[0], arm)
            for value in invalid:
                with self.assertRaises(ValueError):
                    model(value)
            with self.assertRaises(TypeError):
                model(tokens, LABELS)

    def test_12_byte_encoding_is_lossless_and_does_not_truncate(self):
        texts = ["é", "甲", "a" * 126, "甲" * 42]
        for text, row in zip(texts, selector.encode_commands(texts).tolist(), strict=True):
            raw = text.encode("utf-8")
            self.assertEqual(row, [selector.BOS, *raw, selector.EOS, *([selector.PAD] * (126 - len(raw)))])
        for value in ("", "  ", "a\x00b", "a" * 127, "甲" * 43):
            with self.assertRaises(ValueError):
                selector.encode_commands([value])

    def test_13_flat_decode_ignores_auxiliary_rows_and_breaks_ties_first(self):
        for arm in selector.ARMS:
            for index, label in enumerate(LABELS):
                logits = [-1.0] * index + [1.0] * (5 - index) + [9000.0] * 6
                self.assertEqual(selector.decode(logits, arm), label)
            for logits in ([0.0] * 10, [0] * 11, [0.0] * 10 + [float("nan")]):
                with self.assertRaises(ValueError):
                    selector.decode(logits, arm)

    def test_14_objective_and_gradients_match_independent_weighted_cross_entropy(self):
        tensors = selector.training_tensors(TEXTS, LABELS, MENTIONS)
        logits = torch.arange(55, dtype=torch.float64).reshape(5, 11) / 30.0
        weights = [1.0] * 4 + [1 / 12]
        expected = 0.0
        for index, row in enumerate(logits.tolist()):
            flat = math.log(sum(math.exp(x) for x in row[:5])) - row[index]
            mention = math.log(sum(math.exp(x) for x in row[7:])) - row[7 + LABELS.index(MENTIONS[index])]
            expected += (flat + mention) * weights[index] / (2 * sum(weights))
        gradients = []
        for arm in selector.ARMS:
            values = logits.clone().requires_grad_()
            loss = selector.objective(values, tensors, arm)
            self.assertAlmostEqual(loss.item(), expected, places=13)
            loss.backward()
            gradients.append(values.grad)
            self.assertTrue(torch.all(values.grad[:, 5:7] == 0))
            self.assertTrue(torch.all(values.grad[:, selector.active_rows(arm)] != 0))
        self.assertTrue(torch.equal(*gradients))

    def test_15_target_consistency_and_original_noop_weights_are_enforced(self):
        with self.assertRaises(ValueError):
            selector.training_tensors(TEXTS, LABELS, ["ASSERT"] * 5)
        tensors = selector.training_tensors(TEXTS, LABELS, MENTIONS)
        tensors["weights"][-1] = 1.0
        for arm in selector.ARMS:
            with self.assertRaises(ValueError):
                selector.objective(torch.zeros(5, 11, dtype=torch.float64), tensors, arm)

    def test_16_real_toy_backward_reaches_shared_frontend_and_selected_core_only(self):
        tensors = selector.training_tensors(TEXTS, LABELS, MENTIONS)
        for arm, model in selector.new_pair(selector.SEEDS[0]).items():
            selector.objective(model(tensors["tokens"]), tensors, arm).backward()
            for name in ("byte_embedding", "local_encoder", "readout_norm", "decoder"):
                parameters = list(getattr(model.backbone, name).parameters())
                self.assertTrue(any(p.grad is not None and bool((p.grad != 0).any()) for p in parameters))
                self.assertTrue(all(p.grad is None or bool(torch.isfinite(p.grad).all()) for p in parameters))
            self.assertTrue(bool((model.backbone.decoder.weight.grad[5:7] == 0).all()))
            if arm == "full":
                for module in (model.backbone.core.shared, model.backbone.core.module_set[0]):
                    self.assertTrue(any(p.grad is not None and bool((p.grad != 0).any()) for p in module.parameters()))
                self.assertTrue(all(p.grad is None or bool((p.grad == 0).all())
                                    for p in model.backbone.core.module_set[1].parameters()))

    def test_17_two_toy_updates_count_actual_optimizer_core_and_token_work(self):
        for arm in selector.ARMS:
            messages = []
            model, receipt = fit(arm, emit=messages.append)
            self.assertEqual(receipt["measured_work"], dict(forward_calls=2, rows=10, backward_calls=2,
                optimizer_steps=2, nonpadding_tokens=32, core_calls=8 if arm == "full" else 0))
            self.assertEqual(receipt["optimizer_creations"], 1)
            self.assertEqual(receipt["evaluation_calls_during_fit"], 0)
            self.assertEqual(receipt["parameter_count"], 55)
            self.assertEqual(receipt["model_parameter_tensor_bytes"], 440)
            self.assertEqual(receipt["optimizer_state_tensor_count"], 3)
            self.assertEqual(receipt["optimizer_state_logical_bytes"], 884)
            self.assertEqual(len(receipt["losses"]), 2)
            self.assertEqual(len({row[0] for row in model.observed}), 1)
            self.assertTrue(all(training and grad for _, training, grad in model.observed))
            self.assertEqual(receipt["final_sha256"], selector.model_fingerprint(model))
            self.assertTrue(receipt["weights_changed"])
            self.assertFalse(model.training)
            self.assertFalse(model._forward_hooks)
            self.assertEqual(len(messages), 1)
            self.assertTrue(messages[0].startswith(f"[C358 selector] seed=358001 arm={arm} step=2/2 train_loss="))
            for key in ("process_memory_before", "process_memory_after"):
                self.assertFalse(receipt[key]["per_arm_peak"])
                self.assertEqual(receipt[key]["scope"], selector.MEMORY_SCOPE)

    def test_18_real_one_update_pair_keeps_owners_and_common_initial_fingerprints(self):
        pair = selector.new_pair(selector.SEEDS[0])
        common = selector.common_fingerprint(pair["full"])
        original_baseline = selector.model_fingerprint(pair["gru_only"])
        rng = torch.random.get_rng_state().clone()
        records = []
        for arm in selector.ARMS:
            model = pair[arm]
            inactive = model.backbone.decoder.weight[5:7].detach().clone()
            actual, receipt = fit(arm, steps=1, model_factory=lambda _seed, _arm: pair[_arm])
            self.assertIs(model, actual)
            self.assertEqual(receipt["initial_common_sha256"], common)
            self.assertEqual(receipt["parameter_count"], selector.PARAMETERS[arm])
            self.assertEqual(receipt["measured_work"]["core_calls"], 4 if arm == "full" else 0)
            self.assertTrue(torch.equal(inactive, model.backbone.decoder.weight[5:7]))
            if arm == "full":
                self.assertEqual(original_baseline, selector.model_fingerprint(pair["gru_only"]))
            records.append(receipt)
        self.assertTrue(torch.equal(rng, torch.random.get_rng_state()))
        self.assertEqual(records[0]["training_tensors_sha256"], records[1]["training_tensors_sha256"])
        self.assertGreater(records[0]["optimizer_state_logical_bytes"], records[1]["optimizer_state_logical_bytes"])

    def test_19_training_rejects_wrong_owner_metadata_and_precision(self):
        for factory in (lambda seed, arm: LetterTable(seed + 1, arm),
                        lambda seed, arm: LetterTable(seed, "gru_only"),
                        lambda seed, arm: LetterTable(seed, arm).float()):
            with self.assertRaises(ValueError):
                fit(model_factory=factory)
        for extra in ({"model_factory": 1}, {"emit": 1}):
            with self.assertRaises(ValueError):
                fit(**extra)

    def test_20_wrong_core_work_is_detected_instead_of_assumed(self):
        model = LetterTable(selector.SEEDS[0], "full")
        model.core_repeats = 3
        with self.assertRaisesRegex(ValueError, "complete actual selector training work"):
            fit(steps=1, model_factory=lambda *_: model)
        self.assertFalse(model._forward_hooks)
        self.assertFalse(model.backbone.core._forward_hooks)
        model = LetterTable(selector.SEEDS[0], "gru_only")
        model.backbone.core = nn.Identity()
        with self.assertRaisesRegex(ValueError, "must contain no core"):
            fit("gru_only", steps=1, model_factory=lambda *_: model)

    def test_21_training_failure_removes_only_its_own_hooks(self):
        class Broken(LetterTable):
            def forward(self, tokens):
                super().forward(tokens)
                raise RuntimeError("toy failure")

        model = Broken(selector.SEEDS[0], "full")
        observed = []
        handle = model.backbone.core.register_forward_hook(lambda *_: observed.append(True))
        try:
            with self.assertRaisesRegex(RuntimeError, "toy failure"):
                fit(steps=1, model_factory=lambda *_: model)
            self.assertFalse(model._forward_hooks)
            self.assertEqual(len(model.backbone.core._forward_hooks), 1)
            self.assertEqual(len(observed), 4)
        finally:
            handle.remove()

    def test_22_nonfinite_output_and_gradient_stop_before_optimizer_step(self):
        for kind in ("output", "gradient"):
            model = LetterTable(selector.SEEDS[0], "gru_only")
            if kind == "output":
                handle = model.register_forward_hook(lambda _m, _a, value: value * float("nan"))
            else:
                handle = model.table.register_hook(lambda gradient: gradient * float("nan"))
            before = selector.model_fingerprint(model)
            try:
                with self.assertRaises(ValueError):
                    fit("gru_only", steps=1, model_factory=lambda *_: model)
                self.assertEqual(before, selector.model_fingerprint(model))
            finally:
                handle.remove()
            self.assertFalse(model._forward_hooks)

    def test_23_memory_units_and_unavailable_measurement_are_explicit(self):
        fake = types.SimpleNamespace(RUSAGE_SELF=42, getrusage=Mock(return_value=types.SimpleNamespace(ru_maxrss=123)))
        for platform, expected in (("linux", 123 * 1024), ("darwin", 123)):
            with patch.object(selector.sys, "platform", platform), patch.dict(sys.modules, resource=fake):
                result = selector.process_peak_rss()
            self.assertTrue(result["available"])
            self.assertEqual(result["bytes"], expected)
            self.assertFalse(result["per_arm_peak"])
        with patch.object(selector.sys, "platform", "unsupported"):
            result = selector.process_peak_rss()
        self.assertFalse(result["available"])
        self.assertIsNone(result["bytes"])
        self.assertIsNotNone(result["reason"])

    def test_24_windows_memory_counter_returns_peak_working_set_bytes(self):
        def measure(_handle, pointer, _size):
            pointer._obj.PeakWorkingSetSize = 987654
            return 1

        kernel = types.SimpleNamespace(GetCurrentProcess=Mock(return_value=123))
        psapi = types.SimpleNamespace(GetProcessMemoryInfo=Mock(side_effect=measure))
        with patch.object(selector.sys, "platform", "win32"), \
                patch.object(ctypes, "WinDLL", create=True, side_effect=[kernel, psapi]):
            result = selector.process_peak_rss()
        self.assertTrue(result["available"])
        self.assertEqual(result["bytes"], 987654)
        self.assertEqual(result["source"], "Windows GetProcessMemoryInfo.PeakWorkingSetSize")
        self.assertFalse(result["per_arm_peak"])
