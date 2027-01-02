"""Check one-table shortcuts against both complete inference orders."""
import unittest
import weakref

import torch
from torch import nn

from fold_lm.v05_benchmarks.unseen_core import Model
from fold_lm.v05_benchmarks.unseen_reuse import MODES, logits, macs


class ReuseTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(torch.random.fork_rng(devices=[]))
        torch.manual_seed(17)
        self.x = torch.randn(6, 2, 8)
        self.x[:, 1] = torch.arange(8)
        self.x[3:, 0] = self.x[[1, 2, 0], 0]

    def test_matched_order_and_executed_macs(self):
        for core in ("fold", "dense", "shared"):
            model = Model(core)
            costs = []

            def count(layer, args, output):
                costs.append(layer.in_features*output.numel())

            for layer in model.modules():
                if isinstance(layer, nn.Linear):
                    layer.register_forward_hook(count)
            for x in (self.x, self.x[:1], self.x[:3], self.x[:1].expand(7, -1, -1)):
                unique = len(torch.unique(x[:, 0], dim=0))
                for mode in MODES:
                    with self.subTest(core=core, batch=len(x), mode=mode):
                        expected = model(x if mode.startswith("query") else x.flip(1))
                        costs.clear()
                        result = logits(model, x, mode)
                        torch.testing.assert_close(result, expected, rtol=1e-5, atol=1e-6)
                        self.assertFalse(result.requires_grad)
                        self.assertEqual(sum(costs), macs(model, mode, len(x), unique))

    def test_no_retained_batches_or_state(self):
        model = Model("fold")
        before = {k: v.clone() for k, v in model.state_dict().items()}
        for mode in MODES:
            x = self.x.clone().requires_grad_()
            y = logits(model, x, mode)
            refs = weakref.ref(x), weakref.ref(y)
            del x, y
            self.assertTrue(all(ref() is None for ref in refs))
        self.assertTrue(model.training)
        for key, param in model.state_dict().items():
            self.assertTrue(torch.equal(before[key], param))

    def test_invalid_feature_groups_and_counts(self):
        model = Model("dense")
        mixed = self.x.clone()
        mixed[-1, 1, 0] = 17
        for x in (self.x[0], self.x[:0], self.x.double(), self.x.to("meta"), mixed,
                  torch.full_like(self.x, float("nan")), torch.full_like(self.x, float("inf"))):
            for mode in MODES:
                with self.assertRaises(ValueError):
                    logits(model, x, mode)
        for m, mode in ((model, "unknown"), (Model("linear"), "query")):
            with self.assertRaises(ValueError):
                logits(m, self.x, mode)
            with self.assertRaises(ValueError):
                macs(m, mode, 6, 3)
        for count, unique in ((0, 0), (5, 0), (5, 6), (5, True)):
            with self.assertRaises(ValueError):
                macs(model, "table_unique", count, unique)
