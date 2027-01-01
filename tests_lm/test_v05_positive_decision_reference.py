"""Decision-only API tests on invented input, without experimental data."""
from dataclasses import FrozenInstanceError
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c371_route_data as data
from fold_lm.v05_benchmarks import c371_route_experiment as c371
from fold_lm.v05_benchmarks.positive_decision_reference import PositiveDecisionReference


class DecisionReferenceTests(unittest.TestCase):
    def setUp(self):
        self.edges = data._wiring("decision-api-fixture", 431, 8)["ring_chord"]
        self.ref = PositiveDecisionReference(8, self.edges)
        self.x = np.zeros((4, 11+len(self.edges)))
        self.q = np.zeros(8)
        self.orders = [[2, 0, 1]]*3
        self.outer = np.arange(8)*.2

    def test_fixed_direction_and_omission(self):
        a = self.ref.decide(self.x, self.q, self.orders, self.outer)
        b = self.ref.decide(self.x, self.q, self.orders, self.outer, mode="fixed")
        self.assertEqual((a.direction, a.stages, a.omitted_stages), ("forward", 4, 0))
        self.assertEqual((b.direction, b.stages, b.omitted_stages), ("backward", 1, 3))
        self.assertEqual((b.action, b.bits), (7, (1, 1, 1)))
        self.assertGreater(self.ref.plan_numeric_bytes, 0)
        self.assertFalse(hasattr(b, "log_z"))
        with self.assertRaises(FrozenInstanceError):
            b.action = 1
        short = self.ref.decide(self.x[:2], self.q, self.orders[:1], self.outer, mode="fixed")
        self.assertEqual(short.direction, "forward")

    def test_terminal_tie_and_reuse(self):
        for mode in ("fixed", "backward", "forward"):
            tied = self.ref.decide(self.x.tolist(), self.q, self.orders, self.q, mode=mode)
            self.assertTrue(tied.numerical_fallback)
            self.assertEqual((tied.stages, tied.omitted_stages), (8, 0))
            self.assertEqual((tied.action, tied.bits), (0, (1, 1, 1)))
        rng = np.random.default_rng(332)
        x = rng.uniform(-.48, .48, self.x.shape)
        out = c371._trajectory(dict(features=x, incoming=self.q, permutations=self.orders,
                                    outer=self.outer), c371.compile_plan("cutset", 8, self.edges))
        for mode in ("fixed", "backward", "forward"):
            a = self.ref.decide(x, self.q, self.orders, self.outer, mode=mode)
            self.assertEqual(a.action, out["action"])
            self.assertEqual(a.bits, tuple(int(p >= .5) for p in out["marginal"]))

    def test_validate_unread_prefix_and_wiring(self):
        for invalid in (.61, np.nan, np.inf):
            self.x[0, 0] = invalid
            with self.assertRaises(ValueError):
                self.ref.decide(self.x, self.q, self.orders, self.outer, mode="backward")
        self.x.fill(0)
        for rows, orders, mode in ((self.x, self.orders, "unknown"), (self.x, [[1, 1, 0]]*3, "fixed"),
                                   (self.x[:3], self.orders[:2], "fixed"),
                                   (self.x[:, :-1], self.orders, "forward")):
            with self.assertRaises(ValueError):
                self.ref.decide(rows, self.q, orders, self.outer, mode=mode)
        with self.assertRaises(ValueError):
            PositiveDecisionReference(8, self.edges[:-1])
