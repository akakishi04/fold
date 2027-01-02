"""Synthetic frozen runtime decisions. All responses use actual symbol values."""
import unittest
from unittest.mock import patch

import numpy as np
import torch

from fold_lm.v05_benchmarks import check_actions, check_value
from fold_lm.v05_benchmarks.check_runtime import decide
from fold_lm.v05_benchmarks.unseen_core import Model
from fold_lm.v05_benchmarks.unseen_scope import Layout


class CheckRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(torch.random.fork_rng(devices=[]))
        torch.manual_seed(91)
        i, j = np.indices((32, 32))
        self.base = (i-j+5) % 32
        self.facts = np.where((i-j) % 16 == 0, -1, self.base)
        self.layout = Layout(self.facts, self.base)
        for k, block in enumerate(self.layout.coords):
            for r, c in block[:(3, 0, 1, 1)[k % 4]]:
                self.facts[r, c] = 21  # Change 5, keep 21.
        self.order = np.arange(15, -1, -1, dtype=np.int64)

    @staticmethod
    def pair(core):
        return [Model(core).eval(), Model(core).eval()]

    def run_case(self, pair, cost=.25):
        return decide(self.layout, self.facts, self.order, pair, cost)

    def test_reference_decisions(self):
        v = check_value.view(self.layout, self.facts, self.order)
        x = torch.log1p(torch.from_numpy(v.x).float())
        for core in ("linear", "fold", "dense", "shared"):
            pair = self.pair(core)
            with torch.inference_mode():
                values = torch.stack([model(x) for model in pair]).numpy()
            for cost in (0., .5, 100):
                a, b = check_value.select(v, values, cost)
                decision = self.run_case(pair, cost)
                self.assertIs(type(decision.action), int)
                self.assertEqual(decision.action, a-b)
                if a:
                    self.assertEqual(decision.probe, tuple(v.coords[(a-1) % 16]))
                    for flag, symbol in enumerate((5, 21)):
                        expected = check_actions.apply(v.bits, v.symbols, a, flag)
                        np.testing.assert_array_equal(decision.complete(symbol), expected)
                else:
                    self.assertIsNone(decision.probe)
                    expected = check_value.blind(v.bits, v.symbols, b)
                    np.testing.assert_array_equal(decision.complete(), expected)

    def test_direct_reply_and_snapshot(self):
        pair = self.pair("linear")
        with torch.no_grad():
            for model in pair:
                model.classifier.weight.zero_()
                model.classifier.bias.zero_()
            pair[0].classifier.bias[1] = 4
        decision = self.run_case(pair)
        self.assertGreater(decision.action, 16)
        self.assertTrue(all(type(x) is int for x in decision.probe))
        for symbol in (None, 1, 0, True, 5., np.int64(5), 30):
            with self.assertRaises(ValueError):
                decision.complete(symbol)
        self.layout.alt.fill(0)
        self.layout.prior.fill(0)
        self.facts.fill(0)
        self.order.fill(0)
        self.assertFalse(decision.complete(5).any())
        restored = decision.complete(21)
        self.assertEqual(restored.dtype, np.int64)
        self.assertEqual(restored.shape, (16,))
        self.assertEqual(restored.sum(), 8)
        restored.fill(0)
        self.assertEqual(decision.complete(21).sum(), 8)

    def test_passive_or_skip_never_accepts_an_observation(self):
        pair = self.pair("linear")
        with torch.no_grad():
            for model in pair:
                model.classifier.weight.zero_()
                model.classifier.bias.zero_()
            pair[1].classifier.bias[0] = 3
        passive = self.run_case(pair)
        self.assertLess(passive.action, 0)
        self.assertFalse(passive.complete().any())
        mask = self.facts >= 0
        self.facts[mask] = self.base[mask]
        with patch.object(Model, "forward", side_effect=AssertionError("unexpected inference")):
            skip = self.run_case(pair)
            self.assertEqual(skip.action, 0)
            self.assertFalse(skip.complete().any())
            for cost in (np.nan, -1, True):
                with self.assertRaises(ValueError):
                    self.run_case(pair, cost)
            self.order.fill(0)
            with self.assertRaises(ValueError):
                self.run_case(pair)
        for d in (skip, passive):
            self.assertIsNone(d.probe)
            with self.assertRaises(ValueError):
                d.complete(5)

    def test_invalid_layout_and_model_configuration(self):
        pair = self.pair("linear")
        for models in ([pair[0]], [pair[0], Model("fold").eval()], [pair[0], Model("linear")]):
            with self.assertRaises(ValueError):
                self.run_case(models)
        for facts in (self.facts[:16], self.facts.astype(float), self.layout.initial):
            with self.assertRaises(ValueError):
                decide(self.layout, facts, self.order, pair, 0.)
