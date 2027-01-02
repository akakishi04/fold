"""Public history stays fixed as the transferable part of the task changes."""
import unittest
from unittest.mock import patch

import numpy as np

from tools import stream_cases as run


class StreamCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables, cls.cases = run.generate((73, 61))

    def test_coverage_order_and_digests(self):
        tables, _ = run.generate(iter((73, 61)))
        self.assertEqual(self.tables, tables)
        self.assertEqual([(t["seed"], t["repeat"]) for t in tables],
                         [(s, r) for s in (73, 61) for r in range(4)])
        self.assertEqual(len({t["visible"] for t in tables}), 8)
        for t, c in zip(tables, self.cases, strict=True):
            self.assertEqual(t["family"], "composition")
            self.assertEqual(t["visible"], run.binding(c.layout.initial))
            self.assertEqual(t["target"], run.binding(*c.labels.values(), *c.truths.values()))
            order = run.unseen_inputs.rng(t["seed"], t["repeat"], t["family"], "stream-order-v1")
            np.testing.assert_array_equal(c.v.order, order.permutation(16))

    def test_same_view_even_when_targets_differ(self):
        self.assertTrue(any(c.labels["symbol"].any() for c in self.cases))
        for t, c in zip(self.tables, self.cases, strict=True):
            self.assertEqual(tuple(c.labels), run.KINDS)
            self.assertEqual(tuple(c.truths), run.KINDS)
            self.assertFalse(c.labels["twin"].any())
            visible = c.facts >= 0
            self.assertEqual(int(((c.layout.initial < 0) & visible).sum()), 20)
            empty = (c.layout.encode(c.facts) < 0).all(axis=1)
            for name, truth in c.truths.items():
                facts = np.where(visible, truth, -1)
                np.testing.assert_array_equal(facts, c.facts)
                v = run.check_value.view(c.layout, facts, c.v.order)
                self.assertEqual(t["input"], run.binding(facts, v.x, v.coords, v.symbols, v.order, v.bits, v.guarded))
                y = c.labels[name]
                self.assertEqual((y.shape, y.dtype), ((16,), np.dtype(np.int64)))
                np.testing.assert_array_equal(y, c.layout.encode(truth)[empty].ravel())

    def test_invalid_inputs(self):
        for seeds in ((), (73, 73)):
            with self.assertRaises(ValueError):
                run.generate(seeds)
        with patch.object(run.logic, "infer", return_value=(None, {})):
            with self.assertRaisesRegex(ValueError, "proposal"):
                run.generate((73,))
        with patch.object(run.logic, "infer", return_value=(np.zeros((32, 32)), {})):
            with self.assertRaisesRegex(ValueError, "proposal"):
                run.generate((73,))

    def test_tampered_counterfactual_rejected(self):
        original = run.check_worlds.stress

        def altered(*args):
            for name, truth in original(*args):
                truth[tuple(args[-1][0, 0])] = -1
                yield name, truth

        with patch.object(run.check_worlds, "stress", altered):
            with self.assertRaisesRegex(ValueError, "public evidence"):
                run.generate((73,))
