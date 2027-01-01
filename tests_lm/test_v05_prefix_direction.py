"""Test direction choice on invented costs and end-to-end synthetic queries."""
import unittest
import numpy as np

from tools import prefix_development as run
from fold_lm.v05_benchmarks import prefix_direction as direction


class DirectionTests(unittest.TestCase):
    def test_cpu_fit_and_exclusions(self):
        rows = [dict(stage="FIT", depth=d, span=s, forward=10,
                     backward=1 if d >= 4 and s > .125 else 30)
                for d in (2, 4, 8, 16) for s in (0., .125, .25)]
        rule, cost = direction.fit(rows)
        self.assertEqual((rule, cost), (direction.Direction(4, .125), 93))
        for row in rows:
            self.assertEqual(rule.reverse(dict(depth=row["depth"], outer=np.array([0., row["span"]]))),
                             row["backward"] == 1)
        with self.assertRaises(ValueError):
            direction.fit([dict(rows[0], stage="DEV")])

    def test_synthetic_opposites(self):
        key = dict(seed=90, stage="DEV", n=8, depth=4, wiring_id=0, template="triple")
        wire = run.inputs._wiring("synthetic-reversal", 90, 8)
        cells = []
        for c in run.inputs._paired(key, wire, ("ring_chord",), 5):
            entry = run.measure(c, direction.FIXED)
            run._validate(c, entry, direction.FIXED)
            cells.append(entry)
        totals = run.aggregate(cells)
        relay = totals["groups"]["relay"]["scores"]["backward"]
        self.assertEqual((relay["sensitive"], relay["early_sensitive"]), (5, 0))
        self.assertEqual(totals["scores"]["fixed"]["steps"], totals["scores"]["learned"]["steps"])
        entry["timings"][0]["steps"] = 0
        with self.assertRaises(ValueError):
            run._validate(c, entry, direction.FIXED)
