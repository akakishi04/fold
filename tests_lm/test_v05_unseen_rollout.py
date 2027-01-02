"""Synthetic verification against individual full-history replays."""
import unittest

import numpy as np

from tools.revision_development import binding
from tools.revision_scores import oracle, score
from tools.unseen_rollout import commands, evaluate


class RolloutTests(unittest.TestCase):
    def setUp(self):
        self.coords = np.array([[0, 4], [4, 0], [10, 10], [31, 2]], dtype=np.int64)
        self.cmd = commands(73, 1, self.coords)
        i, j = np.indices((32, 32))
        self.truth = (i-3*j) % 32

    def test_first_lookup_addresses_and_reproducibility(self):
        start, dest, value = self.cmd
        for a, b in zip(self.cmd, commands(73, 1, self.coords), strict=True):
            self.assertEqual(a.dtype, np.int64)
            np.testing.assert_array_equal(a, b)
        self.assertFalse(np.array_equal(value, commands(73, 2, self.coords)[2]))
        self.assertEqual(dest.shape, (8, 32))
        np.testing.assert_array_equal(dest[:, 0], [0]*4+[1]*4)
        self.assertTrue((value[:, 0] == -1).all())
        self.assertTrue(((value >= 0).sum(axis=1) == 8).all())
        self.assertTrue((value < 32).all())
        s = oracle(self.truth, start, dest, value)
        first = s[np.arange(8), 1, dest[:, 0]]
        np.testing.assert_array_equal(first, np.tile(self.truth[tuple(self.coords.T)], 2))

    def test_all_metrics_match_separate_oracles(self):
        fixed = self.truth.copy()
        fixed[0, 4] = 7
        proposals = {"correct": self.truth, "fixed": fixed, "transposed": self.truth.T,
                     "offset": (self.truth+1) % 32}
        result = evaluate(self.truth, proposals, self.cmd)
        before = oracle(fixed, *self.cmd)
        target = oracle(self.truth, *self.cmd)
        for name, table in proposals.items():
            predicted = oracle(table, *self.cmd)
            counts = score(target, before, predicted)
            expected = {k: counts[k] for k in ("sequences", "exact", "final", "lost_exact",
                                               "gained_exact", "wrong")}
            self.assertEqual(result[name], dict(**expected, digest=binding(predicted)))
        self.assertGreater(result["correct"]["gained_exact"], 0)
        self.assertGreater(result["offset"]["lost_exact"], 0)

    def test_invalid_addresses_missing_tables_and_wrong_commands(self):
        for coords in (self.coords[:0], self.coords.astype(float), self.coords+1,
                       self.coords[[0, 0]], self.coords[:, :1]):
            with self.assertRaises(ValueError):
                commands(73, 1, coords)
        bad = self.truth.copy()
        bad[5, 5] = -1
        for proposals in ({}, {"other": self.truth}, {"fixed": bad}, {"fixed": self.truth[:8]},
                          {"fixed": self.truth.astype(float)}):
            with self.assertRaises(ValueError):
                evaluate(self.truth, proposals, self.cmd)
        with self.assertRaises(ValueError):
            evaluate(bad, {"fixed": self.truth}, self.cmd)
        self.cmd[2][2, 0] = 0
        with self.assertRaises(ValueError):
            evaluate(self.truth, {"fixed": self.truth}, self.cmd)
