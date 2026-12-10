"""C357 selector invariants. Only synthetic letter tables are trained."""
from __future__ import annotations

import math
import unittest

import torch
from torch import nn

from fold_lm.v05 import factored_command_selector as parent
from fold_lm.v05 import coverage_selector as selector


TEXTS = ["a", "b", "c", "d", "e!"]
LABELS = list(selector.LABELS)
MENTIONS = LABELS[:4] + ["REPLACE"]


class LetterTable(nn.Module):
    def __init__(self, seed, arm):
        super().__init__()
        self.seed, self.arm = seed, arm
        self.table = nn.Parameter(torch.arange(55, dtype=torch.float64).reshape(5, 11) / 50.0)
        self.observed = []

    def forward(self, tokens):
        self.observed.append((id(tokens), self.training, torch.is_grad_enabled()))
        return self.table[tokens[:, 1] - ord("a")]


def fit(arm="repeat_a", **kwargs):
    return selector.train_selector(TEXTS, LABELS, MENTIONS, selector.SEEDS[0], arm, **kwargs)


class C357CoverageSelectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        old = torch.get_num_threads()
        cls.addClassCleanup(torch.set_num_threads, old)
        torch.set_num_threads(2)

    def test_public_config_matches_accepted_flat_aux_only(self):
        c = selector.configuration()
        reference = parent.configuration()
        self.assertEqual(c["arms"], ["repeat_a", "repeat_b", "union"])
        self.assertEqual(c["base_arm"], "flat_aux")
        self.assertEqual(c["training"]["objectives"], {
            a: reference["training"]["objectives"]["flat_aux"] for a in selector.ARMS})
        for field in ("token_slots", "max_command_bytes", "width", "modules", "internal_steps", "dtype",
                      "decoder_outputs", "head_rows", "parameters", "task_route", "tokenizer"):
            self.assertEqual(c[field], reference[field])
        for key, value in reference["training"].items():
            if key != "objectives":
                self.assertEqual(c["training"][key], value)
        self.assertEqual(selector.SEEDS, tuple(range(357001, 357006)))

    def test_all_arms_and_parent_share_initial_parameters_for_same_seed(self):
        seed = selector.SEEDS[0]
        models = [selector.CommandSelector(seed, a) for a in selector.ARMS] + [parent.CommandSelector(seed, "flat_aux")]
        self.assertEqual(len({selector.model_fingerprint(m) for m in models}), 1)
        pointers = [p.data_ptr() for model in models for p in model.parameters()]
        self.assertEqual(len(set(pointers)), len(pointers))
        self.assertNotEqual(selector.model_fingerprint(models[0]),
                            selector.model_fingerprint(selector.CommandSelector(selector.SEEDS[-1], "repeat_a")))

    def test_real_model_routes_only_tokens_and_matches_parent_on_toy_bytes(self):
        seed = selector.SEEDS[-1]
        tokens = selector.encode_commands(["a", "甲"])
        model = selector.CommandSelector(seed, "union")
        observed = []
        handle = model.backbone.register_forward_pre_hook(lambda _, args: observed.append(args))
        try:
            with torch.no_grad():
                actual = model(tokens)
                expected = parent.CommandSelector(seed, "flat_aux")(tokens)
        finally:
            handle.remove()
        self.assertTrue(torch.equal(actual, expected))
        self.assertEqual(tuple(actual.shape), (2, 11))
        self.assertEqual(len(observed), 1)
        self.assertIs(observed[0][0], tokens)
        self.assertEqual(observed[0][1].tolist(), [0, 0])
        self.assertEqual(actual.dtype, torch.float64)
        self.assertEqual(actual.device.type, "cpu")

    def test_constructor_preserves_global_rng_and_defaults(self):
        rng = torch.random.get_rng_state().clone()
        dtype, threads = torch.get_default_dtype(), torch.get_num_threads()
        selector.CommandSelector(selector.SEEDS[1], "repeat_a")
        self.assertTrue(torch.equal(rng, torch.random.get_rng_state()))
        self.assertEqual((torch.get_default_dtype(), torch.get_num_threads()), (dtype, threads))

    def test_allocation_distinguishes_inactive_intent_rows(self):
        for arm in selector.ARMS:
            model = selector.CommandSelector(selector.SEEDS[0], arm)
            self.assertEqual(sum(p.numel() for p in model.parameters()), 9323)
            self.assertTrue(all(p.requires_grad and p.dtype == torch.float64 for p in model.parameters()))
            self.assertEqual(selector.parameter_usage(arm), parent.parameter_usage("flat_aux"))
            self.assertEqual(selector.active_rows(arm), (0, 1, 2, 3, 4, 7, 8, 9, 10))
            self.assertEqual(selector.inactive_rows(arm), (5, 6))

    def test_invalid_arm_or_seed_rejected_before_model_work(self):
        for seed in (True, 357001.0, 355001, 357006):
            with self.assertRaises(ValueError):
                selector.CommandSelector(seed, "repeat_a")
        for arm in (None, 1, "flat_aux", "factored", "Union", "mixed", "original"):
            with self.assertRaises(ValueError):
                selector.CommandSelector(selector.SEEDS[0], arm)
            with self.assertRaises(ValueError):
                selector.decode([0.0] * 11, arm)
            with self.assertRaises(ValueError):
                selector.parameter_usage(arm)

    def test_decode_ignores_mention_and_intent_and_breaks_ties_by_first_index(self):
        for arm in selector.ARMS:
            for i, label in enumerate(LABELS):
                logits = [-1.0] * i + [1.0] * (5 - i) + [9000.0] * 6
                self.assertEqual(selector.decode(logits, arm), label)
            for bad in ([0.0] * 10, [0.0] * 10 + [float("inf")], [0.0] * 10 + [0]):
                with self.assertRaises(ValueError):
                    selector.decode(bad, arm)

    def test_predict_arm_tag_actual_work_and_mode_restoration(self):
        for arm in selector.ARMS:
            model = LetterTable(selector.SEEDS[0], arm)
            result = selector.predict(model, "a!")
            self.assertEqual(result["arm"], arm)
            self.assertEqual(result["prediction"], "NOOP")
            self.assertEqual((result["calls"], result["rows"], result["nonpadding_tokens"]), (1, 1, 4))
            self.assertEqual(model.observed[0][1:], (False, False))
            self.assertTrue(model.training)
            self.assertFalse(model._forward_hooks)

    def test_predict_failure_removes_hook_and_restores_train_mode(self):
        model = LetterTable(selector.SEEDS[0], "union")
        with torch.no_grad():
            model.table[0, 0] = float("nan")
        with self.assertRaises(ValueError):
            selector.predict(model, "a")
        self.assertTrue(model.training)
        self.assertFalse(model._forward_hooks)

    def test_weighted_loss_matches_independent_cross_entropy_and_gradients(self):
        tensors = selector.training_tensors(TEXTS, LABELS, MENTIONS)
        logits = torch.arange(55, dtype=torch.float64).reshape(5, 11) / 30.0
        weights = [1.0] * 4 + [1 / 12]
        self.assertEqual(tensors["weights"].tolist(), weights)
        total = 0.0
        for i, row in enumerate(logits.tolist()):
            first = math.log(sum(math.exp(x) for x in row[:5])) - row[i]
            second = math.log(sum(math.exp(x) for x in row[7:])) - row[7 + LABELS.index(MENTIONS[i])]
            total += (first + second) * weights[i] / (2 * sum(weights))
        grads = []
        for arm in selector.ARMS:
            values = logits.clone().requires_grad_(True)
            loss = selector.objective(values, tensors, arm)
            self.assertAlmostEqual(loss.item(), total, places=13)
            loss.backward()
            grads.append(values.grad)
            self.assertTrue(torch.all(values.grad[:, 5:7] == 0))
            self.assertTrue(torch.all(values.grad[:, selector.active_rows(arm)] != 0))
        self.assertTrue(all(torch.equal(grad, grads[0]) for grad in grads[1:]))

    def test_invalid_targets_and_reweighted_noop_rejected(self):
        with self.assertRaises(ValueError):
            selector.training_tensors(TEXTS, LABELS, ["REPLACE"] * 5)
        tensors = selector.training_tensors(TEXTS, LABELS, MENTIONS)
        tensors["weights"][-1] = 1.0
        for arm in selector.ARMS:
            with self.assertRaises(ValueError):
                selector.objective(torch.zeros(5, 11, dtype=torch.float64), tensors, arm)

    def test_toy_full_loop_work_fit_only_receipt_and_progress(self):
        messages = []
        model, record = fit("union", model_factory=LetterTable, emit=messages.append)
        self.assertEqual(record["measured_work"], dict(forward_calls=400, backward_calls=400,
            optimizer_steps=400, rows=2000, nonpadding_tokens=6400))
        self.assertEqual(record["optimizer_creations"], 1)
        self.assertEqual(record["evaluation_calls_during_fit"], 0)
        self.assertEqual(record["arm"], "union")
        self.assertEqual(record["seed"], selector.SEEDS[0])
        self.assertEqual(record["steps"], len(record["losses"]))
        self.assertEqual(len(model.observed), 400)
        self.assertEqual(len({x[0] for x in model.observed}), 1)
        self.assertTrue(all(training and grad for _, training, grad in model.observed))
        self.assertTrue(record["weights_changed"])
        self.assertFalse(model.training)
        self.assertFalse(model._forward_hooks)
        self.assertEqual(record["training_tensors_sha256"],
            selector.tensor_fingerprint(selector.training_tensors(TEXTS, LABELS, MENTIONS)))
        self.assertEqual(record["final_sha256"], selector.model_fingerprint(model))
        self.assertEqual(len(messages), 4)
        for step, message in zip((100, 200, 300, 400), messages, strict=True):
            self.assertTrue(message.startswith(f"[C357 selector] seed=357001 arm=union step={step}/400 train_loss="))

    def test_equal_toy_texts_produce_bitwise_equal_states_and_inactive_rows(self):
        before = LetterTable(selector.SEEDS[0], "union")
        fits = [fit(a, model_factory=LetterTable, steps=3) for a in selector.ARMS]
        for model, record in fits:
            self.assertEqual(record["losses"], fits[0][1]["losses"])
            self.assertTrue(torch.equal(model.table, fits[0][0].table))
            self.assertTrue(torch.equal(model.table[:, 5:7], before.table[:, 5:7]))
            self.assertNotEqual(record["initial_sha256"], record["final_sha256"])
            self.assertEqual(record["initial_sha256"], selector.model_fingerprint(before))

    def test_model_factory_cannot_silently_change_arm_or_seed(self):
        for factory in (lambda seed, arm: LetterTable(seed, "union"), lambda seed, arm: LetterTable(seed + 1, arm)):
            with self.assertRaises(ValueError):
                fit(steps=1, model_factory=factory)
        for steps in (False, 0, 401, 1.5):
            with self.assertRaises(ValueError):
                fit(steps=steps, model_factory=LetterTable)

    def test_fit_exception_removes_forward_hook(self):
        model = LetterTable(selector.SEEDS[0], "union")
        with torch.no_grad():
            model.table[0, 0] = float("inf")
        with self.assertRaises(ValueError):
            fit("union", model_factory=lambda *_: model, steps=1)
        self.assertFalse(model._forward_hooks)

    def test_toy_repeated_and_union_supervision_preserves_full_128_row_order(self):
        half = [f"{chr(97 + i % 5)}{i}" for i in range(64)]
        other = [t + "!" for t in half]
        labels = [LABELS[i % 5] for i in range(64)] * 2
        mentions = [MENTIONS[i % 5] for i in range(64)] * 2
        for arm, texts in (("repeat_a", half * 2), ("repeat_b", other * 2), ("union", half + other)):
            tensors = selector.training_tensors(texts, labels, mentions)
            self.assertEqual(tensors["tokens"].shape, (128, 128))
            self.assertEqual(tensors["targets"].tolist(), [i % 5 for i in range(64)] * 2)
            self.assertEqual(torch.equal(tensors["tokens"][:64], tensors["tokens"][64:]), arm != "union")
            model, record = selector.train_selector(texts, labels, mentions, selector.SEEDS[-1], arm,
                                                    steps=2, model_factory=LetterTable)
            self.assertEqual(record["train_rows"], 128)
            self.assertEqual(record["measured_work"]["rows"], 256)
            self.assertEqual(record["measured_work"]["nonpadding_tokens"], sum(len(t) + 2 for t in texts) * 2)
            self.assertEqual(record["training_tensors_sha256"], selector.tensor_fingerprint(tensors))
            self.assertEqual(len(model.observed), 2)

    def test_duplicate_half_means_equal_loss_and_summed_gradients(self):
        tensors = selector.training_tensors(TEXTS, LABELS, MENTIONS)
        repeated = selector.training_tensors(TEXTS * 2, LABELS * 2, MENTIONS * 2)
        values = torch.linspace(-1, 1, 55, dtype=torch.float64).view(5, 11).requires_grad_()
        baseline = selector.objective(values, tensors, "union")
        (gradient,) = torch.autograd.grad(baseline, values)
        for arm in ("repeat_a", "repeat_b"):
            twice = selector.objective(values.repeat(2, 1), repeated, arm)
            (actual,) = torch.autograd.grad(twice, values)
            torch.testing.assert_close(twice, baseline, rtol=0, atol=1e-14)
            torch.testing.assert_close(actual, gradient, rtol=0, atol=1e-14)
