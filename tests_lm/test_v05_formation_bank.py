"""Synthetic address and end-to-end split contracts."""
import unittest

import numpy as np
import torch

from fold_lm.v05_benchmarks.formation_bank import Bank
from tools import formation_bank_data as data
from tools import formation_bank_development as dev


class BankTests(unittest.TestCase):
    def setUp(self):
        self.events = torch.tensor([[[1, 1, 2, 3, 1], [1, 4, 3, 2, 0]]])
        self.queries = torch.tensor([[[2, 3, 2, 3], [5, 6, 3, 2]]])

    def test_addresses(self):
        model = Bank("fold")
        bank, summary = model.form(self.events)
        weight = model.write.weight
        torch.testing.assert_close(bank[0, 1], weight[1]+weight[0])
        torch.testing.assert_close(bank[0, 33], weight[3])
        torch.testing.assert_close(bank[0, 66], weight[5]+weight[6])
        self.assertEqual((bank.numel()+summary.numel())*4, model.costs()["state_bytes"])
        self.assertEqual(torch.count_nonzero(bank[0, 2]).item(), 0)
        with self.assertRaises(ValueError):
            model.form(self.events+32)
        with self.assertRaises(ValueError):
            model(self.events, self.queries.repeat(2, 1, 1))

    def test_reuse_and_derivatives(self):
        for kind in ("fold", "dense", "shared"):
            model = Bank(kind)
            state = model.form(self.events)
            result = model.answer(state, self.queries)
            torch.testing.assert_close(result, model(self.events.flip(1), self.queries))
            torch.testing.assert_close(result, torch.cat(
                [model.answer(state, q) for q in self.queries.split(1, 1)], 1))
            result.square().sum().backward()
            for param in model.parameters():
                self.assertIsNotNone(param.grad)
                self.assertTrue(torch.isfinite(param.grad).all())

    def test_synthetic_split(self):
        small = data.dataset((73,), False)
        self.assertEqual(len(small.tables), 4)
        self.assertTrue(small.rows)
        for arm in dev.ARMS:
            model, costs = dev.build(arm)
            self.assertEqual(costs["params"], sum(p.numel() for p in model.parameters()))
            ix = slice(0, 2)
            self.assertEqual(tuple(dev.call(model, small, ix).shape), (2, 44, 2))
        y = small.y[0].numpy()
        scores = data.score(y, np.zeros_like(y), small.count[0])
        self.assertEqual(scores["all"]["right"], 44-int(y.sum()))
        self.assertEqual([v["total"] for v in scores.values()], [44, 4, 24, 16])
        self.assertEqual(scores["all"]["damaged"], 0)
        with self.assertRaises(ValueError):
            data.dataset((73,), False, [small.tables[0]["visible"]])
