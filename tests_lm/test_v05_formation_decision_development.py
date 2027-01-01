"""Decision selection, budget and end-to-end checks on invented examples."""
import unittest

import numpy as np

from tools import formation_decision_development as dev


def _record(terms, cost, trajectory, loss, brier=.002):
    return dict(terms=list(terms), cost=cost, trajectory=trajectory, objective=.1,
                map_loss=loss, bit_loss=loss, brier=brier)


def _cells(split, depth):
    return dev.fd.data._paired_cells(141, split, 8, ("ring", "triangle_tail"),
                                     (depth,), ("triple",), 1)


class DevelopmentTests(unittest.TestCase):
    def test_cap_and_ties(self):
        fixed = _record(dev.fd.fitter.FIXED, 10, .01, .06)
        good = _record((0, 1, 2, 3, 7), 10, .03, .02)
        costly = _record((0, 1, 2, 4, 7), 11, .001, .001)
        tied = _record((0, 1, 2, 3, 6), 9, .04, .02, .003)
        chosen, count = dev.choose([tied, good, fixed, costly])
        self.assertEqual(count, 3)
        self.assertIs(chosen["limited_decision"], good)
        self.assertIs(chosen["limited_trajectory"], fixed)
        self.assertIs(chosen["decision"], costly)
        self.assertIs(chosen["trajectory"], costly)
        tied["brier"] = good["brier"]
        self.assertIs(dev.choose([fixed, good, tied])[0]["decision"], tied)
        with self.assertRaises(ValueError):
            dev.choose([fixed, dict(tied, trajectory=float("nan"))])

    def test_cost_and_order(self):
        ring = _cells("SELECT", 2)[0]
        plan = dev.fd.op.compile_formation(8, ring["edges"], (), ())
        self.assertEqual(dev._cost(plan, (0, 1, 2, 3, 7)), 24)
        self.assertEqual(dev._cost(plan, dev.fd.fitter.FIXED), 16)
        for repeat in (0, 1):
            rows = [dev._order(index, repeat) for index in range(10)]
            for column in zip(*rows):
                self.assertCountEqual(column, dev.TIMED)
            self.assertCountEqual([(i, j) for row in rows for i, j in zip(row, row[1:])],
                                  [(i, j) for i in dev.TIMED for j in dev.TIMED if i != j])

    def test_select_on_training_side_only(self):
        records = [dict(terms=list(dev.fd.fitter.FIXED), weights=[.1]*5, objective=.5)]
        for cells in (_cells("DEV", 2), _cells("TRAIN", 1), _cells("SELECT", 1)):
            with self.assertRaises(ValueError):
                dev.select(cells, records)
        cells = _cells("SELECT", 4)
        picked, report = dev.select(cells, records)
        self.assertEqual(report["cases"], 2)
        self.assertEqual(report["teacher_calls"], 8)
        self.assertEqual(picked["limited_decision"], picked["fixed"])
        self.assertEqual(picked["decision"], picked["trajectory"])
        self.assertEqual(dev._group({"n": 8, "family": "ring_chord"}, {"depth": 4}), "main")
        self.assertNotEqual(dev._group({"n": 16, "family": "ring_chord"}, {"depth": 4}), "main")

    def test_measurement_independent_of_multiple_lookups(self):
        model = (dev.fd.fitter.FIXED, (.95, -.72, -1., .1, -.75))
        cells = [dict(cell, wiring_id=0) for cell in _cells("DEV", 2)]
        results, plans, worst, enums = dev.measure(cells, dict.fromkeys(dev.LEARNERS, model))
        total = dev.summarize(results)
        self.assertEqual(len(plans), 20)
        self.assertLess(worst, 1.e-10)
        self.assertEqual((enums, total["cases"], total["queries"]), (2, 2, 256))
        self.assertEqual(total["arms"]["cutset"]["regret"], 0.)
        for arm in dev.LEARNERS:
            self.assertEqual(total["arms"][arm]["regret"], total["arms"]["fixed"]["regret"])
        for row in results:
            for arm in dev.TIMED:
                self.assertEqual(len(row["scores"][arm]["ns"]), 2)
                self.assertTrue(np.isfinite(row["scores"][arm]["trajectory"]))
        with self.assertRaises(ValueError):
            dev.measure([dict(cell, wiring_id=0) for cell in _cells("SELECT", 2)],
                        dict.fromkeys(dev.LEARNERS, model))
