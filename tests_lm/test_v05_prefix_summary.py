"""Synthetic opposite input pairs for V5-B timing and sensitivity summaries."""
import copy
import json
import unittest

import numpy as np

from tools import prefix_summary as report


def _cell(seed=0, n=8, wire=0, depth=4, family="ring_chord", regime="ordinary"):
    rows = []
    for p in (0, 1):
        for i in range(10):
            # Pair 0 differs in top state. Pair 1 differs in one bit.
            # Pair 2 has the same correct decision but one incorrect trial.
            exact = [int(i == 1), 0, int(i == 3), 0]
            for arm in report.ARMS:
                trial = arm == "learned"
                wrong = trial and i == 5
                reverse = arm == "backward" or (trial and i < 6)
                early = reverse and i in (1, 2, 3, 4)
                decision = [1, 0, 0, 1] if wrong else exact.copy()
                cost = (50+seed+int(n == 12)+20*wire) if trial else (100+10*wire)
                rows.append(dict(arm=arm, i=i, repeat=p, ns=cost+2*p, cpu_ns=cost,
                                 steps=1 if early else depth, fallback=False, reverse=reverse,
                                 decision=decision, map_flip=wrong, bit_flip=wrong))
    return dict(seed=seed, n=n, wiring_id=wire, depth=depth, template="triple",
                family=family, regime=regime, timings=rows)


def _cells():
    return [_cell(seed, n, wire, depth, family, regime)
            for seed in (0, 1) for n in (8, 12) for wire in (0, 1)
            for depth in (2, 16) for family in ("triangle_tail", "ring_chord")
            for regime in ("relay", "biased", "ordinary")]


class PrefixSummaryTests(unittest.TestCase):
    def test_cutset_sensitivity_and_unique_exits(self):
        cell = _cell(family="ring")
        cell["timings"].reverse()
        totals = report.summarize([cell])
        self.assertEqual(totals["learned"], dict(count=10, runs=20, ns=1020, cpu_ns=1000,
                                                 steps=28, early=4, fallback=0, map_flip=1,
                                                 bit_flip=1, reverse=6, sensitive=2,
                                                 early_sensitive=3, median_ns=51., pass_ns=[500, 520]))
        self.assertEqual({r["sensitive"] for r in totals.values()}, {2})
        self.assertEqual(totals["cutset"]["early_sensitive"], 0)
        self.assertEqual(totals["backward"]["reverse"], 10)

    def test_stratified_wiring_ratios(self):
        cells = _cells()
        original = copy.deepcopy(cells)
        got = report.paired(cells)
        self.assertEqual(cells, original)
        self.assertEqual(report.paired(cells[::-1]), got)
        self.assertEqual(got, json.loads(json.dumps(got, allow_nan=False)))
        # The fixed mean offsets from seed and size add one to the trial cost.
        rng = np.random.Generator(np.random.PCG64(917900))
        wire = rng.integers(0, 2, size=(4, 5000, 2)).mean(axis=(0, 2))
        for name, extra in (("ns_ratio", 1), ("cpu_ns_ratio", 0)):
            draws = (51+20*wire+extra)/(100+10*wire+extra)
            expected = [(61+extra)/(105+extra), *np.percentile(draws, [2.5, 97.5])]
            np.testing.assert_allclose(got[name], expected)
        subset = [c for c in cells if c["regime"] == "biased" and c["depth"] == 2]
        inverse = report.paired(subset, "fixed", "learned")
        self.assertAlmostEqual(inverse["ns_ratio"][0], 106/62)

    def test_reject_inconsistent_observations(self):
        for mutate in (lambda r: r.pop(), lambda r: r.append(r[0]), lambda r: r[0].update(i=10),
                       lambda r: r[0].update(ns=0), lambda r: r[0].update(steps=-1),
                       lambda r: r[0].update(arm="other"), lambda r: r[0].update(cpu_ns=0),
                       lambda r: r[0].update(reverse=1), lambda r: r[0].update(reverse=True),
                       lambda r: r[0].update(fallback=True), lambda r: r[0].update(steps=2),
                       lambda r: r[0].update(decision=[0, 0, 1, 1]),
                       lambda r: r[0].update(decision=[0, 0, 1, 2])):
            cell = _cell()
            mutate(cell["timings"])
            with self.assertRaises(ValueError):
                report.summarize([cell])
        for name in ("bit_flip", "map_flip"):
            cell = _cell()
            for row in cell["timings"]:
                if row["arm"] == "learned":
                    row[name] = False
            with self.assertRaisesRegex(ValueError, "cutset"):
                report.summarize([cell])

    def test_reject_incomplete_wiring_or_unknown_coordinate(self):
        cells = _cells()
        for bad in ([], cells[:-1], cells[3:], cells[6:], cells+[cells[0]]):
            with self.assertRaises(ValueError):
                report.paired(bad)
        for key in ("family", "regime", "template"):
            with self.assertRaises(ValueError):
                report.summarize([dict(cells[0], **{key: "other"})])
        for base in ("other", "learned"):
            with self.assertRaises(ValueError):
                report.paired(cells, base=base)
