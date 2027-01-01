"""Independent invariants on synthetic identity-study coordinates."""
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import selective_identity_inputs as data


class SelectiveIdentityTests(unittest.TestCase):
    def test_latin_and_hidden_blocks(self):
        with patch.multiple(data, SEEDS=(51,), REPEATS=2):
            cells = list(data.generate(51))
        self.assertEqual(len(cells), 2*3*5)
        for repeat, n, family, table, mask in cells:
            self.assertIn(repeat, (0, 1))
            self.assertEqual(table.shape, (n, n))
            self.assertEqual(table.dtype, np.int64)
            self.assertEqual(mask.shape, table.shape)
            self.assertEqual(mask.dtype, np.bool_)
            expected = np.tile(np.arange(n), (n, 1))
            np.testing.assert_array_equal(np.sort(table, axis=0), expected.T)
            np.testing.assert_array_equal(np.sort(table, axis=1), expected)
            np.testing.assert_array_equal(mask.sum(axis=0), np.full(n, n-2))
            np.testing.assert_array_equal(mask.sum(axis=1), np.full(n, n-2))
            pairs = {}
            for i, row in enumerate(mask):
                missing = tuple(np.flatnonzero(~row))
                pairs.setdefault(missing, []).append(i)
            self.assertEqual(len(pairs), n//2)
            for cols, rows in pairs.items():
                self.assertEqual(len(rows), 2)
                block = table[np.ix_(rows, cols)]
                self.assertEqual(block[0, 0], block[1, 1])
                self.assertEqual(block[0, 1], block[1, 0])
                self.assertNotEqual(block[0, 0], block[0, 1])

    def test_antipodes_and_coordinates(self):
        for n in data.SIZES:
            tables, mask = data._cell(53, 1, n)
            p = data._rng(53, 1, n, "dest").permutation(n)
            q = data._rng(53, 1, n, "source").permutation(n)
            for i in range(n):
                a, b = np.flatnonzero(~mask[i])
                self.assertEqual(abs(q[a]-q[b]), n//2)
                a, b = np.flatnonzero(~mask[:, i])
                self.assertEqual(abs(p[a]-p[b]), n//2)
                for j in range(n):
                    self.assertEqual((p[tables["ring"][i, j]]+q[j]) % n, p[i])
                    u, v = divmod(p[tables["grid"][i, j]], 2)
                    c, d = divmod(q[j], 2)
                    self.assertEqual(((u+c) % (n//2), (v+d) % 2), divmod(p[i], 2))

    def test_twin_and_controls(self):
        with patch.multiple(data, SEEDS=(54,), REPEATS=1):
            cells = {(n, f): (table, visible) for _, n, f, table, visible in data.generate(54)}
        for n in data.SIZES:
            ring, mask = cells[n, "ring"]
            trans, tr_mask = cells[n, "transpose"]
            np.testing.assert_array_equal(trans, ring.T)
            np.testing.assert_array_equal(tr_mask, mask.T)
            for k in ("grid", "relabel", "twin"):
                np.testing.assert_array_equal(cells[n, k][1], mask)
                self.assertFalse(np.shares_memory(cells[n, k][1], mask))
            other = cells[n, "relabel"][0]
            output = other[0, np.argsort(ring[0])]
            np.testing.assert_array_equal(np.sort(output), np.arange(n))
            np.testing.assert_array_equal(output[ring], other)
            twin = cells[n, "twin"][0]
            np.testing.assert_array_equal(twin[mask], ring[mask])
            changed = np.argwhere(twin != ring)
            self.assertEqual(len(changed), 4)
            a, b = np.unique(changed[:, 0])
            c, d = np.unique(changed[:, 1])
            np.testing.assert_array_equal(twin[[a, b]][:, [c, d]], ring[[b, a]][:, [c, d]])

    def test_coordinate_local_reproduction_and_invalid_seeds(self):
        with patch.multiple(data, SEEDS=(56, 57), REPEATS=2, SIZES=(8, 16)):
            cells = list(data.generate(56))
            with patch.multiple(data, SIZES=(16, 8), FAMILIES=data.FAMILIES[::-1]):
                again = {(r, n, f): (t, m) for r, n, f, t, m in data.generate(56)}
            for r, n, f, t, m in cells:
                np.testing.assert_array_equal(t, again[r, n, f][0])
                np.testing.assert_array_equal(m, again[r, n, f][1])
            for seed in (True, 56., 58):
                with self.assertRaises(ValueError):
                    next(data.generate(seed))
