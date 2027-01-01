"""Synthetic paired wiring checks for V5-B backward decisions."""
import copy
import json
import unittest

import numpy as np

from tools import backward_summary as report


def _cell(seed=0, n=8, wire=0, depth=4, template="triple"):
    rows = []
    for p in (0, 1):
        for i in (0, 1):
            for arm in report.ARMS:
                # Distinguish a wrong joint state from a wrong marginal.
                wrong = arm == "tail2" and depth > 2
                top, bit = wrong and i == 0, wrong and i == 1
                decision = [int(top), 0, int(bit), 0]
                cost = 100+10*wire
                steps = depth
                fallback = arm == "dual" and i == 1
                if arm == "backward":
                    cost = 50+seed+int(n == 12)+20*wire
                    steps = 1+i
                elif arm == "tail2":
                    steps = 2
                elif fallback:
                    steps += depth
                rows.append(dict(arm=arm, i=i, repeat=p, ns=cost+p*2, cpu_ns=cost, steps=steps,
                                 decision=decision, map_flip=top, bit_flip=bit, fallback=fallback))
    return dict(seed=seed, n=n, wiring_id=wire, depth=depth, template=template, timings=rows)


def _cells():
    return [_cell(seed, n, wire, depth, template)
            for seed in (0, 1) for n in (8, 12) for wire in (0, 1, 2)
            for depth in (2, 4, 8, 16) for template in ("pair_cycle", "triple")]


class BackwardSummaryTests(unittest.TestCase):
    def test_unique_query_and_both_pass_costs(self):
        totals = report.summarize([_cell()])
        self.assertEqual(totals["backward"], dict(count=2, runs=4, ns=204, cpu_ns=200, steps=3,
                                                  early=2, fallback=0, map_flip=0, bit_flip=0,
                                                  median_ns=51., pass_ns=[100, 104]))
        self.assertEqual(totals["tail2"]["map_flip"], 1)
        self.assertEqual(totals["tail2"]["bit_flip"], 1)
        self.assertEqual(totals["dual"]["fallback"], 1)
        self.assertEqual(totals["dual"]["early"], 0)
        self.assertEqual(totals["dual"]["steps"], 12)

    def test_stratified_draws_and_ratios_after_pooling(self):
        cells = _cells()
        original = copy.deepcopy(cells)
        got = report.paired(cells)
        self.assertEqual(cells, original)
        self.assertEqual(got, report.paired(cells[::-1]))
        self.assertEqual(got, json.loads(json.dumps(got, allow_nan=False)))
        # Four seed × size groups retain fixed offsets, which average to 1.
        rng = np.random.Generator(np.random.PCG64(916900))
        wire = rng.integers(0, 3, size=(4, 5000, 3)).mean(axis=(0, 2))
        for name, extra in (("ns_ratio", 1), ("cpu_ns_ratio", 0)):
            sampled = (51+20*wire+extra)/(100+10*wire+extra)
            expected = [(71+extra)/(110+extra), *np.percentile(sampled, [2.5, 97.5])]
            np.testing.assert_allclose(got[name], expected)
        np.testing.assert_allclose(got["steps_ratio"], [3/15]*3)
        subset = [c for c in cells if c["depth"] == 4 and c["wiring_id"] <= c["seed"]]
        np.testing.assert_allclose(report.paired(subset, "cutset", "backward")["steps_ratio"], [8/3]*3)

    def test_reject_invalid_or_unpaired_records(self):
        for mutate in (lambda rows: rows.pop(), lambda rows: rows.append(rows[0]),
                       lambda rows: rows[0].update(i=4), lambda rows: rows[0].update(arm="other"),
                       lambda rows: rows[0].update(ns=0), lambda rows: rows[0].update(cpu_ns=-1),
                       lambda rows: rows[0].update(steps=-1), lambda rows: rows[0].update(steps=2),
                       lambda rows: rows[0].update(fallback=True),
                       lambda rows: rows[0].update(decision=[0, 1, 0, 0]),
                       lambda rows: rows[0].update(decision=[8, 0, 0, 0]),
                       lambda rows: rows[0].update(decision=[0, 0, 2, 0])):
            cell = _cell()
            mutate(cell["timings"])
            with self.assertRaises(ValueError):
                report.summarize([cell])
        for field in ("map_flip", "bit_flip"):
            cell = _cell()
            for r in cell["timings"]:
                if r["arm"] == "tail2":
                    r[field] = False
            with self.assertRaisesRegex(ValueError, "cutset"):
                report.summarize([cell])

    def test_reject_missing_template_depth_or_duplicate_condition(self):
        cells = _cells()
        for bad in ([], cells[:1], cells[1:], cells[2:], cells+[cells[0]]):
            with self.assertRaises(ValueError):
                report.paired(bad)
        for base in ("not-scored", "backward"):
            with self.assertRaises(ValueError):
                report.paired(cells, base=base)
