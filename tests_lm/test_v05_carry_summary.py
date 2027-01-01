"""Synthetic paired decisions for the V5-B carry development study."""
import json
import unittest

import numpy as np

from tools import carry_summary as report


def _cell(seed=0, n=8, wire=0, depth=2, regime="carry", size=8):
    rows = []
    for repeat in (0, 1):
        for i in range(size):
            # Pair 0: missed change. Pair 1: false change (both answers wrong).
            # Pair 2: changed but in the wrong way. Pair 3: both correct.
            truth = [int(i == 1), 0, int(i == 5), 0]
            trial = {1: [0, 0, 0, 0], 2: [1, 0, 0, 1],
                     3: [0, 1, 1, 1], 5: [1, 1, 1, 1]}.get(i, truth)
            for arm in report.ARMS:
                tested = arm == "learned"
                cost = (50+wire*20+seed+int(n == 12)) if tested else (100+wire*10)
                rows.append(dict(arm=arm, i=i, repeat=repeat, ns=cost+2*repeat, cpu_ns=cost,
                                 decision=list(trial if tested and not wire else truth), steps=depth))
    return dict(seed=seed, stage="DEV", n=n, depth=depth, wiring_id=wire, family="ring_chord",
                regime=regime, digest="fixture", timings=rows)


class CarrySummaryTests(unittest.TestCase):
    def test_distinct_pair_and_query_denominators(self):
        cell = _cell()
        cell["timings"].reverse()
        totals = report.summarize([cell])
        self.assertEqual(totals["learned"], dict(count=8, runs=16, ns=816, cpu_ns=800, median_ns=51.,
                                                 pass_ns=[400, 416], steps=16, map_flip=3, bit_flip=3,
                                                 any_flip=4, pair_fail=3, sensitive=2, predicted_sensitive=2,
                                                 false_change=1, missed_change=1))
        self.assertEqual(totals["forward"]["pair_fail"], 0)
        self.assertEqual(totals["reduced"]["sensitive"], 2)
        self.assertEqual(totals["reduced"]["missed_change"], 0)
        self.assertEqual(json.loads(json.dumps(totals)), totals)
        self.assertEqual(report.summarize([_cell(size=16)])["paths"]["count"], 16)

    def test_unduplicated_and_paired_coverage(self):
        with self.assertRaises(ValueError):
            report.summarize([_cell(), _cell()])
        with self.assertRaises(ValueError):
            report.summarize([_cell(size=7)])
        with self.assertRaises(ValueError):
            report.paired([_cell(), _cell(depth=4), _cell(wire=1)])
        with self.assertRaises(ValueError):
            report.paired([_cell(), _cell(regime="reset"), _cell(wire=1)])
        for key, value in (("arm", "fake"), ("repeat", 2), ("i", 8), ("i", 1),
                           ("decision", [8, 0, 0, 0]), ("decision", [0, 0, 0, 2]),
                           ("decision", [0, True, 0, 0]), ("decision", [1, 0, 0, 0]),
                           ("ns", -1), ("cpu_ns", 0), ("steps", 1)):
            cell = _cell()
            cell["timings"][0][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                report.summarize([cell])
        cell = _cell()
        cell["timings"].pop()
        with self.assertRaises(ValueError):
            report.summarize([cell])

    def test_seed_size_stratification_and_complete_wirings(self):
        cells = [_cell(seed, n, wire, depth, regime)
                 for seed in (0, 1) for n in (8, 12) for wire in (0, 1)
                 for depth in (2, 4) for regime in ("carry", "reset")]
        result = report.paired(cells)
        self.assertEqual(result, report.paired(cells[::-1]))
        # All four cells on a wire share costs and error profiles, so
        # independently derive each draw from its count of wire-1 selections.
        rng = np.random.Generator(np.random.PCG64(918900))
        high = sum(rng.integers(2, size=(5000, 2)).sum(axis=1) for _ in range(4))
        h = np.r_[4, high]
        expected = {"pair_failure_difference": 3*(8-h)/32,
                    "ns_ratio": (416+20*h)/(808+10*h),
                    "cpu_ns_ratio": (408+20*h)/(800+10*h)}
        for k, values in expected.items():
            np.testing.assert_allclose(result[k], [values[0], *np.percentile(values[1:], (2.5, 97.5))])
        narrow = [c for c in cells if c["regime"] == "reset" and c["depth"] == 2]
        self.assertEqual(report.paired(narrow), result)

    def test_variable_size_weights_pairs_not_cells(self):
        cells = [_cell(), _cell(wire=1, size=16)]
        result = report.paired(cells)
        self.assertEqual(result["pair_failure_difference"][0], .25)
        reverse = report.paired(cells, arm="paths", base="learned")
        self.assertEqual(reverse["pair_failure_difference"][0], -.25)
        self.assertAlmostEqual(reverse["ns_ratio"][0]*result["ns_ratio"][0], 1.)
