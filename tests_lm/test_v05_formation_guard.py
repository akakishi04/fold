"""Opt-in protection on a synthetic table with interleaved untouched rectangles."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks.formation_guard import protect
from fold_lm.v05_benchmarks.unseen_scope import Layout
from fold_lm.v05_benchmarks.unseen_symbol import propose


class GuardTests(unittest.TestCase):
    def setUp(self):
        i, j = np.indices((32, 32))
        base = (i-j) % 32
        observed = np.where((i-j) % 16 == 0, -1, base)
        self.layout = Layout(observed, base)
        self.facts = observed.copy()
        for k, block in enumerate(self.layout.coords):
            count = (3, 0, 1, 1)[k % 4]
            for r, c in block[:count]:
                self.facts[r, c] = 16  # Flip 0, keep 16.
        self.pred = np.repeat(np.arange(2, dtype=np.int64)[:, None], 44, axis=1)

    def test_replaces_exactly_sixteen_and_preserves_sources(self):
        coords = self.layout.coords[self.layout.encode(self.facts) < 0]
        outside = coords[:, 0] % 4 == 1
        self.assertEqual(int(outside.sum()), 16)
        for conflict in (False, True):
            facts = self.facts.copy()
            if conflict:
                facts[2, 2] = 0
            before = [a.copy() for a in (facts, self.pred, self.layout.prior, self.layout.initial)]
            result = protect(self.layout, facts, self.pred)
            self.assertEqual(result.dtype, np.int64)
            self.assertFalse(np.shares_memory(result, self.pred))
            np.testing.assert_array_equal(result[:, ~outside], self.pred[:, ~outside])
            rule = propose(self.layout, facts)[0]["guarded"]
            cells = tuple(coords[outside].T)
            expected = rule[cells] != self.layout.prior[cells]
            self.assertEqual(int(expected.sum()), 0 if conflict else 8)
            np.testing.assert_array_equal(result[:, outside], np.tile(expected, (2, 1)))
            after = (facts, self.pred, self.layout.prior, self.layout.initial)
            for a, b in zip(before, after, strict=True):
                np.testing.assert_array_equal(a, b)

    def test_bad_predictions(self):
        p = self.pred
        for bad in (p[0], p[:0], p[:, :43], p.astype(float), p.astype(np.int32), p+1, p-1):
            with self.assertRaises(ValueError):
                protect(self.layout, self.facts, bad)

    def test_rejects_wrong_observation_distribution_or_values(self):
        bad = self.facts.copy()
        bad[0, 0] = -1
        bad[1, 1] = 0  # Still 20 facts but a different distribution.
        for facts in (bad, self.layout.initial, self.layout.prior):
            with self.assertRaises(ValueError):
                protect(self.layout, facts, self.pred)
        bad = self.facts.copy()
        bad[0, 0] = 5
        with self.assertRaises(ValueError):
            protect(self.layout, bad, self.pred)
