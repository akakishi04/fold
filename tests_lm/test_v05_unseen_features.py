"""Synthetic evidence counts, including conflicting reports and duplicate labels."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks.unseen_features import features
from fold_lm.v05_benchmarks.unseen_scope import Layout


class FeatureTests(unittest.TestCase):
    def setUp(self):
        i, j = np.indices((8, 8))
        self.base = (i-j) % 8
        self.obs = np.where((i-j) % 4 == 0, -1, self.base)
        self.layout = Layout(self.obs, self.base)

    def test_pair_counts_by_hand(self):
        # Each block lists top left, top right, bottom left, bottom right.
        flags = np.array([[-1, 1, 0, 1], [1, 0, 1, 1], [0, -1, 1, -1], [1, 0, -1, 0]])
        facts = self.obs.copy()
        facts[self.layout.index] = np.where(flags < 0, -1, np.where(flags == 1, 4-self.layout.base,
                                                                   self.layout.base))
        coords, x = features(self.layout, facts)
        np.testing.assert_array_equal(coords, self.layout.coords[flags < 0])
        self.assertEqual(x.dtype, np.int64)
        self.assertEqual(coords.dtype, np.int64)
        self.assertEqual(x.shape, (4, 2, 8))
        # For (0,0), row/column/diagonal carry 1,0,1. Across the other
        # rectangles we have flip, keep, conflict for output 0.
        np.testing.assert_array_equal(coords[0], [0, 0])
        np.testing.assert_array_equal(x[0, 0], [0, 1, 1, 0, 0, 1, 2, 2])
        # Output 0 contributes one joint flip and two disagreements.
        # Output 4 contributes just one disagreement after excluding conflicts.
        np.testing.assert_array_equal(x[:, 1], np.tile([1, 3, 2, 2, 1, 3, 1, 3], (4, 1)))

    def test_no_probes_no_queries_and_bad_reports(self):
        coords, x = features(self.layout, self.obs)
        self.assertEqual(len(coords), 16)
        self.assertFalse(x.any())
        coords, x = features(self.layout, self.base)
        self.assertEqual(coords.shape, (0, 2))
        self.assertEqual(x.shape, (0, 2, 8))
        for position in ((0, 0), (0, 1)):
            facts = self.obs.copy()
            facts[position] = 3
            with self.assertRaises(ValueError):
                features(self.layout, facts)

    def test_duplicate_local_report_excluded_and_relabelled(self):
        facts = self.obs.copy()
        facts[0, 0] = 4
        coords, x = features(self.layout, facts)
        self.assertFalse((coords == [0, 0]).all(axis=1).any())
        local = x[(coords == [4, 4]).all(axis=1)]
        np.testing.assert_array_equal(local[0, 0], [0, 0, 0, 0, 0, 1, 0, 0])
        self.assertFalse(x[:, 1].any())
        relabel = np.array([2, 4, 0, 3, 1, 7, 6, 5, -1])
        y, z = features(Layout(relabel[self.obs], relabel[self.base]), relabel[facts])
        np.testing.assert_array_equal(y, coords)
        np.testing.assert_array_equal(z, x)
