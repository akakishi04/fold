"""Synthetic checks of the compact global intervention policy."""
from dataclasses import replace
import unittest
from unittest.mock import patch

import numpy as np
import torch

from fold_lm.v05_benchmarks import check_compact as compact
from fold_lm.v05_benchmarks.check_runtime import Decision
from fold_lm.v05_benchmarks.check_value import view
from fold_lm.v05_benchmarks.unseen_core import Model
from fold_lm.v05_benchmarks.unseen_scope import Layout


class CompactTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(torch.random.fork_rng(devices=[]))
        torch.manual_seed(73)
        i, j = np.indices((32, 32))
        self.base = (i-j+5) % 32
        self.facts = np.where((i-j) % 16 == 0, -1, self.base)
        self.layout = Layout(self.facts, self.base)
        for k, block in enumerate(self.layout.coords):
            for r, c in block[:(3, 0, 1, 1)[k % 4]]:
                self.facts[r, c] = 21
        self.order = np.roll(np.arange(16, dtype=np.int64), -1)
        self.v = view(self.layout, self.facts, self.order)

    def test_mean_before_log_and_empty(self):
        raw = np.arange(256, dtype=np.int64).reshape(16, 2, 8)
        raw[self.v.bits == 0] = 10000
        raw[0] += 1
        out = compact.features(replace(self.v, x=raw))
        self.assertEqual(out.dtype, np.float32)
        np.testing.assert_array_equal(out, raw[self.v.bits == 1].sum(0)/8)
        empty = compact.features(replace(self.v, bits=self.v.bits*0))
        np.testing.assert_array_equal(empty, np.zeros((2, 8), dtype=np.float32))

    def test_caps_ties_and_costs(self):
        first = int(next(j for j in self.order if self.v.bits[j]))+1
        for values, cost, action in (((3., 1.), 1., first), ((3., 1.), 2., -first),
                                     ((50., 8.), 0., -first), ((50., -1.), 7., 0),
                                     ((2., 0.), 2., 0), ((0., 0.), 0., 0)):
            result = compact.select(self.v, np.array(values), cost)
            self.assertEqual(result, action)
            self.assertIs(type(result), int)
        for count in (0, 1):
            single = replace(self.v, bits=(self.order < count).astype(np.int64))
            self.assertEqual(compact.select(single, np.array([100., -1.]), 0.), 0)

    def test_one_forward_and_raw_symbol_snapshot(self):
        expected = torch.log1p(torch.from_numpy(compact.features(self.v))[None])
        for core in ("linear", "fold", "dense", "shared"):
            model = Model(core).eval()
            with torch.no_grad():
                for parameter in model.parameters():
                    parameter.zero_()
                head = model.classifier if core == "linear" else model.classifier[-1]
                head.bias[0] = 3
            seen = []
            model.register_forward_pre_hook(lambda m, args: seen.append(args[0]))
            d = compact.decide(self.layout, self.facts, self.order, model, .5)
            self.assertIsInstance(d, Decision)
            self.assertEqual(len(seen), 1)
            torch.testing.assert_close(seen[0], expected)
            self.assertGreater(d.action, 0)
            self.assertEqual(d.probe, tuple(self.v.coords[d.action-1]))
            self.assertFalse(d.complete(5).any())
            np.testing.assert_array_equal(d.complete(21), self.v.bits)
            with self.assertRaises(ValueError):
                d.complete(1)
        self.facts.fill(0)
        self.order.fill(0)
        self.layout.alt.fill(0)
        np.testing.assert_array_equal(d.complete(21), self.v.bits)

    def test_no_forward_when_empty_and_invalid_inputs(self):
        model = Model("linear")
        with self.assertRaises(ValueError):
            compact.decide(self.layout, self.facts, self.order, model, 0.)
        model.eval()
        for bad in (np.zeros(3), np.array([np.nan, 1]), np.array([0, 1])):
            with self.assertRaises(ValueError):
                compact.select(self.v, bad, 0.)
        self.facts[self.facts >= 0] = self.base[self.facts >= 0]
        with patch.object(Model, "forward", side_effect=AssertionError("unexpected inference")):
            d = compact.decide(self.layout, self.facts, self.order, model, 0.)
            self.assertEqual(d.action, 0)
            self.assertIsNone(d.probe)
            self.assertFalse(d.complete().any())
            for cost in (True, -1, np.nan, np.inf):
                with self.assertRaises(ValueError):
                    compact.decide(self.layout, self.facts, self.order, model, cost)
            with self.assertRaises(ValueError):
                compact.decide(self.layout, self.facts, self.order*0, model, 0.)
