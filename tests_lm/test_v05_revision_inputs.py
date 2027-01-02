"""Synthetic V5-B revision coordinates. No development seed is opened."""
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import revision_inputs as data


class RevisionInputTests(unittest.TestCase):
    def test_disjoint_blocks_and_worlds(self):
        with patch.multiple(data, SEEDS=(38,), REPEATS=1):
            records = list(data.generate(38))
        self.assertEqual(len(records), 12)
        for repeat, n, family, obs, base, blocks in records:
            self.assertEqual(repeat, 0)
            self.assertIn(family, data.FAMILIES)
            self.assertEqual(blocks.shape, (n//2, 4, 2))
            self.assertEqual(blocks.dtype, np.int64)
            self.assertEqual(set(map(tuple, blocks.reshape(-1, 2))), set(map(tuple, np.argwhere(obs < 0))))
            known = obs >= 0
            np.testing.assert_array_equal(obs[known], base[known])
            for k in (0, 1, n//4, n//2):
                changed = data.world(base, blocks, k)
                self.assertFalse(np.shares_memory(changed, base))
                self.assertEqual(set(map(tuple, np.argwhere(base != changed))),
                                 set(map(tuple, blocks[:k].reshape(-1, 2))))
                for row in np.vstack((changed, changed.T)):
                    self.assertEqual(sorted(row), list(range(n)))
                np.testing.assert_array_equal(data.world(changed, blocks, k), base)

    def test_programs(self):
        with patch.object(data, "SEEDS", (31,)):
            for n in data.SIZES:
                cases = data.programs(31, 0, n, "chain")
                starts, dest, values = data.programs(31, 0, n, "mixed")
                self.assertEqual(starts.tolist(), [[a, b] for a in range(n) for b in range(n)]*2)
                self.assertEqual(dest.shape, (2*n*n, 32))
                self.assertEqual(dest.shape, values.shape)
                np.testing.assert_array_equal(cases[0], starts)
                np.testing.assert_array_equal(cases[1], dest)
                self.assertTrue(np.all(cases[2] == -1))
                self.assertTrue(np.all((values >= -1) & (values < n)))
                self.assertTrue(np.all((values >= 0).sum(axis=1) == 8))
                self.assertEqual(set(dest.ravel()), {0, 1})
                for a in (*cases, starts, dest, values):
                    self.assertEqual(a.dtype, np.int64)
                self.assertFalse(np.array_equal(data.programs(31, 1, n, "mixed")[1], dest))

    def test_independent_of_iteration_order(self):
        with patch.multiple(data, SEEDS=(64,), REPEATS=2, SIZES=(8, 16)):
            groups = {(r, n, f): (o, t, b) for r, n, f, o, t, b in data.generate(64)}
            commands = data.programs(64, 1, 8, "mixed")
            with patch.multiple(data, FAMILIES=data.FAMILIES[::-1], SIZES=(16, 8)):
                for r, n, f, o, t, b in data.generate(64):
                    for x, y in zip(groups[r, n, f], (o, t, b), strict=True):
                        np.testing.assert_array_equal(x, y)
                for x, y in zip(commands, data.programs(64, 1, 8, "mixed"), strict=True):
                    np.testing.assert_array_equal(x, y)

    def test_world_rejects_invalid_assignments(self):
        with patch.object(data, "SEEDS", (48,)):
            _, _, _, _, base, blocks = next(data.generate(48))
        for k in (-1, len(blocks)+1, 1., True):
            with self.assertRaises(ValueError):
                data.world(base, blocks, k)
        duplicate = blocks.copy()
        duplicate[1] = duplicate[0]
        repeated = blocks.copy()
        repeated[0, 0] = repeated[0, 1]
        for invalid in (duplicate, repeated, blocks[:1], blocks.astype(float), blocks+len(base)):
            with self.assertRaises(ValueError):
                data.world(base, invalid, 0)
        with self.assertRaises(ValueError):
            data.world(base % 2, blocks, 0)
        # A cyclic Latin table is valid by itself but adjacent row pairs
        # do not form alternating rectangles.
        adjacent = np.array([[(i, j) for i in (k, k+1) for j in (k, k+1)] for k in range(0, 8, 2)])
        with self.assertRaises(ValueError):
            data.world(np.add.outer(np.arange(8), np.arange(8)) % 8, adjacent, 0)

    def test_invalid_coordinates(self):
        with patch.object(data, "SEEDS", (42,)):
            for seed in (True, 42., 43):
                with self.assertRaises(ValueError):
                    next(data.generate(seed))
            for args in ((42, 0, 4, "mixed"), (42, 0, 8, "unknown"), (42, -1, 8, "mixed"),
                         (43, 1, 8, "chain"), (42, True, 8, "mixed")):
                with self.assertRaises(ValueError):
                    data.programs(*args)
