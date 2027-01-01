"""Synthetic tests of paired response pooling and complete-wiring draws."""
from itertools import product
import unittest

import numpy as np

from tools.response_summary import paired, summarize


def _cell(seed=0, n=8, wire=0, depth=2, regime="ordinary", count=2):
    paths = dict(count=count, direction_sum=.5*count, relative_sum=.8*count,
                 flip_count=2*count, pairs_wrong=count, log_gain_sum=2.*count,
                 resolved=count, eligible=10*count)
    perfect = dict(count=count, direction_sum=0., relative_sum=0.,
                   flip_count=0, pairs_wrong=0, log_gain_sum=0.,
                   resolved=0, eligible=10*count)
    scores = dict(paths=paths, learned=dict(paths if wire else perfect), extra=perfect)
    return dict(seed=seed, n=n, wiring_id=wire, depth=depth, regime=regime, scores=scores)


class ResponseSummaryTest(unittest.TestCase):
    def test_pool_by_pairs_and_charge_all_signs(self):
        cells = [_cell(), _cell(wire=1, count=6)]
        result = summarize(cells)
        self.assertEqual(set(result), {"learned", "paths", "extra"})
        row = result["learned"]
        self.assertEqual((row["count"], row["pairs_wrong"], row["flip_count"],
                          row["resolved"], row["eligible"]), (8, 6, 12, 6, 80))
        self.assertAlmostEqual(row["direction"], .375)
        self.assertAlmostEqual(row["relative"], .6)
        self.assertAlmostEqual(row["log_gain"], 1.5)
        self.assertAlmostEqual(row["flip_rate"], 12/88)
        differences = paired(cells)
        self.assertAlmostEqual(differences["direction_difference"][0], -.125)
        self.assertAlmostEqual(differences["relative_difference"][0], -.2)
        self.assertAlmostEqual(differences["flip_rate_difference"][0], -4/88)

    def test_matched_wirings_across_depths_and_regimes(self):
        cells = [_cell(*args) for args in product((0, 1), (8, 12), (0, 1),
                                                   (2, 4), ("ordinary", "strong"))]
        result = paired(cells)
        self.assertEqual(result, paired(cells[::-1]))
        # Each of four strata supplies two wires per draw. Only wire zero
        # improves, with the same gain at every depth and regime.
        rng = np.random.Generator(np.random.PCG64(919900))
        wins = sum((rng.integers(2, size=(5000, 2)) == 0).sum(axis=1) for _ in range(4))
        gains = np.r_[.5, np.percentile(wins/8, [97.5, 2.5])]
        for key, factor in (("direction", .5), ("relative", .8), ("flip_rate", 2/11)):
            np.testing.assert_allclose(result[key+"_difference"], -factor*gains)
        subset = [c for c in cells if c["depth"] == 2 and c["regime"] == "strong"]
        self.assertEqual(result, paired(subset))
        self.assertEqual(paired(subset, "paths", "extra")["direction_difference"], [.5]*3)
        with self.assertRaises(ValueError):
            paired(cells[1:])

    def test_unmatched_or_absent_arms(self):
        for kwargs in (dict(arm="paths"), dict(arm="missing"), dict(base="missing")):
            with self.assertRaises(ValueError):
                paired([_cell()], **kwargs)
        c = _cell(wire=1)
        del c["scores"]["extra"]
        with self.assertRaises(ValueError):
            summarize([_cell(), c])
        for change in (dict(count=3), dict(eligible=19)):
            c = _cell()
            c["scores"]["learned"].update(change)
            with self.assertRaises(ValueError):
                summarize([c])

    def test_coordinates(self):
        for invalid in ([], [_cell(), _cell()], [_cell(seed=-1)], [_cell(n=0)],
                        [_cell(wire=True)], [_cell(depth=2.)], [_cell(regime="carry")]):
            for operation in (summarize, paired):
                with self.assertRaises(ValueError):
                    operation(invalid)

    def test_reject_impossible_scores(self):
        for changes in (dict(count=0), dict(flip_count=1), dict(pairs_wrong=0),
                        dict(flip_count=23), dict(pairs_wrong=3), dict(resolved=5),
                        dict(resolved=1), dict(eligible=1), dict(eligible=23),
                        dict(pairs_wrong=True), dict(flip_count=4.0), dict(resolved=-1),
                        dict(direction_sum=2.1), dict(direction_sum=False),
                        dict(relative_sum=float("nan")), dict(log_gain_sum=float("inf")),
                        dict(log_gain_sum=-.1)):
            c = _cell()
            c["scores"]["paths"].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                summarize([c])
