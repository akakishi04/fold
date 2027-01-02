"""Synthetic linked diagonal transfers, including duplicate support."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks.unseen_scope import Layout
from fold_lm.v05_benchmarks.unseen_symbol import propose
from tools.unseen_symbol_development import split


class SymbolTests(unittest.TestCase):
    def setUp(self):
        i, j = np.indices((8, 8))
        self.base = (i-j) % 8
        self.obs = np.where((i-j) % 4 == 0, -1, self.base)
        self.layout = Layout(self.obs, self.base)

    def test_transfer_needs_two_different_support_blocks_for_guard(self):
        facts = self.obs.copy()
        facts[0, 0] = facts[4, 4] = 4
        a, info = propose(self.layout, facts)
        self.assertFalse(info["allow"])
        self.assertEqual(a["linked"][3, 3], 4)
        self.assertEqual(a["guarded"][3, 3], 0)
        facts[2, 2] = 4
        a, info = propose(self.layout, facts)
        self.assertTrue(info["allow"])
        self.assertEqual(a["guarded"][3, 3], 4)
        self.assertEqual(a["guarded"][3, 7], 4)
        masks = split(self.layout, facts, self.layout.coords)
        self.assertTrue(masks["seen_output"][3, 3])
        self.assertTrue(masks["novel_output"][3, 7])
        facts[1, 1] = 0
        a, info = propose(self.layout, facts)
        self.assertFalse(info["allow"])
        self.assertEqual(a["linked"][3, 3], 0)
        self.assertEqual(a["linked"][5, 5], 0)
        with self.assertRaises(ValueError):
            facts[3, 3] = 1
            propose(self.layout, facts)

    def test_invariant_to_relabelling(self):
        change = np.array([2, 3, 6, 0, 4, 1, 5, 7, -1])
        facts = self.obs.copy()
        facts[1, 1] = 4
        a, d = propose(self.layout, facts)
        b, e = propose(Layout(change[self.obs], change[self.base]), change[facts])
        self.assertEqual(d, e)
        for name in a:
            np.testing.assert_array_equal(change[a[name]], b[name])
