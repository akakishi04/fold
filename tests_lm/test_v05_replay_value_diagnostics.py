"""Checks of post hoc value diagnostics, with no study artifacts."""
import unittest

import numpy as np

from tools import replay_value_audit as audit
from tools import replay_value_cost as cost
from tools import replay_value_followup as follow


class DiagnosticTests(unittest.TestCase):
    def test_offline_budget_and_ties(self):
        arr = dict(map_flip=np.array([True, False, False, False]), bit_flip=np.zeros(4, bool),
                   map_loss=np.array([.01, 0., 0., 0.]), bit_loss=np.zeros(4),
                   minimum=np.array([.09, .05, .01, .02]), value=np.array([.07, .04, .01, .03]),
                   learned=np.array([True, True, False, False]), dual=np.array([False, True, True, True]))
        r = audit.allocation(arr)
        self.assertEqual(r["overlap"]["added"]["changed"], 1)
        self.assertEqual(r["same_count"]["learned"], dict(n=2, map_flip=0, bit_flip=0, mass=0.))
        self.assertEqual(r["same_count"]["simple"]["mass"], .005)
        arr["value"][3] = .04
        with self.assertRaises(ValueError):
            audit.allocation(arr)

    def test_training_cost(self):
        costs = dict(learned=dict(ns=57, runs=3), dual=dict(ns=40, runs=2))
        self.assertEqual(audit.break_even(7, costs), 7)
        costs["learned"]["ns"] = 60
        self.assertIsNone(audit.break_even(7, costs))

    def test_fast_rule_and_real_restarts(self):
        r = cost.run
        rng = np.random.default_rng(93)
        x = rng.normal(size=(200, 4, 6))
        x[:, :, 0] = 1.
        tails = r.value.fit(x, np.ones((200, 4)), rng.normal(scale=.03, size=(200, 4)))
        selector = r.value.Policy(*tails, threshold=.00025, simple_threshold=.008)
        for n, depth in ((8, 2), (12, 4)):
            wiring = r.inputs._wiring("timing-invented", 57, n)
            key = dict(stage="DEV", seed=57, n=n, depth=depth, wiring_id=1, template="triple")
            cell = next(r.inputs._paired(key, wiring, ("ring_chord",), 128))
            rule = cost.compile_rule(selector, n, depth)
            plan = r.replay.compile_plan("product", n, cell["edges"])
            masks = dict(dual=[], learned=[])
            for i in range(len(cell["incoming"])):
                case = r.inputs.case(cell, i)
                proposal = r.replay._trajectory(case, plan)
                flag = rule(case, proposal)
                self.assertEqual(flag, selector.value(case, proposal) > selector.threshold)
                masks["dual"].append(cost.dual(case, proposal))
                masks["learned"].append(flag)
            self.assertTrue(any(masks["learned"]) and not all(masks["learned"]))
            times = cost.measure(cell, selector, masks)
            self.assertEqual(len(times["fast"]["selector"]), 6)
            masks["simple"] = np.min(r._features(cell, r._run(cell, "product")[-1])[2], axis=1) < .008
            sample = follow.additional(cell, selector, {a: np.asarray(b) for a, b in masks.items()})
            self.assertEqual({v["i"] for v in sample["timings"]}, set(range(15, 30)))
            masks["learned"][0] = not masks["learned"][0]
            with self.assertRaises(ValueError):
                cost.measure(cell, selector, masks)
