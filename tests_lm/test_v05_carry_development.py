"""V5-B synthetic end-to-end checks. No study coordinates."""
from collections import Counter
import unittest
from unittest.mock import patch

from tools import carry_development as dev


class CarryDevelopmentTests(unittest.TestCase):
    def test_balanced_execution(self):
        orders = [dev._order(i, p) for p in (0, 1) for i in range(16)]
        for column in zip(*orders, strict=True):
            self.assertEqual(set(Counter(column).values()), {4})
        adjacent = Counter(pair for order in orders for pair in zip(order, order[1:]))
        self.assertEqual(len(adjacent), 56)
        self.assertEqual(set(adjacent.values()), {4})

    def test_decision_execution_and_oracle_separation(self):
        key = dict(seed=11, stage="DEV", depth=2, n=8, family="ring_chord",
                   template="pair_cycle", wiring_id=2)
        wire = dev.inputs._wiring(11, "synthetic", 8, 2)
        weights = dict(paths=dev.op.FIXED, learned=dev.op.FIXED, shuffled=(0.,)*dev.op.WIDTH)
        for cell in dev.inputs._cells(key, wire["ring_chord"], 8, True):
            plan = dev.compile_arm(cell, "learned")
            case = dev.inputs.case(cell, 0)
            with patch.object(dev.op, "teacher", side_effect=AssertionError("teacher during deployment")), \
                    patch.object(dev.route, "_trajectory", side_effect=AssertionError("reference called")):
                self.assertEqual(dev.execute(case, "learned", plan, weights)[1], 2)
            record = dev.measure(cell, weights)
            dev.validate(cell, record)
            report = dev.summary.summarize([record])
            self.assertEqual(report["reduced"]["any_flip"], 0)
            self.assertEqual(report["forward"]["sensitive"], 8 if cell["regime"] == "carry" else 0)
            self.assertEqual(report["learned"]["pair_fail"], report["paths"]["pair_fail"])
            record["timings"][0]["steps"] = 0
            with self.assertRaises(ValueError):
                dev.validate(cell, record)
