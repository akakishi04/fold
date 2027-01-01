"""Partial-table controls on invented coordinates only."""
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import selective_partial_inputs as data


class PartialInputTests(unittest.TestCase):
    def test_displacements_and_orientation(self):
        p = np.array([6, 3, 4, 0, 1, 7, 5, 2])
        q = np.array([5, 2, 0, 3, 6, 1, 4, 7])
        tables = data._tables(p, q, np.random.default_rng(7))
        for x in range(8):
            for y in range(8):
                result = tables["ring"][x, y]
                self.assertEqual((p[result]+q[y]) % 8, p[x])
                result = tables["grid"][x, y]
                a, b = divmod(p[result], 2)
                c, d = divmod(q[y], 2)
                self.assertEqual(((a+c) % 4, (b+d) % 2), divmod(p[x], 2))
        self.assertFalse(np.array_equal(tables["ring"], tables["grid"]))

    def test_matched_masks_and_control_families(self):
        with patch.object(data, "SEEDS", (41,)):
            cells = list(data.generate(41))
        self.assertEqual([(r, f) for r, f, _, _ in cells],
                         [(r, f) for r in range(3) for f in ("ring", "grid", "random")])
        expected = np.tile(np.arange(8), (8, 1))
        for r, family, table, visible in cells:
            self.assertEqual(table.dtype, np.int64)
            self.assertEqual(visible.dtype, np.bool_)
            self.assertEqual(visible.shape, (8, 8))
            self.assertEqual(table.shape, (8, 8))
            np.testing.assert_array_equal(visible, cells[3*r][3])
            np.testing.assert_array_equal(visible.sum(axis=0), np.full(8, 6))
            np.testing.assert_array_equal(visible.sum(axis=1), np.full(8, 6))
            np.testing.assert_array_equal(np.sort(table, axis=0), expected.T)
            if family != "random":
                np.testing.assert_array_equal(np.sort(table, axis=1), expected)
                # Column permutations have exponent 4 on the grid and 8 on the ring.
                image = expected.T.copy()
                for _ in range(4):
                    image = np.take_along_axis(table, image, axis=0)
                self.assertEqual(np.array_equal(image, expected.T), family == "grid")
                for _ in range(4):
                    image = np.take_along_axis(table, image, axis=0)
                np.testing.assert_array_equal(image, expected.T)
        cells[0][3][:] = False
        self.assertEqual(cells[1][3].sum(), 48)

    def test_coordinate_local_reproduction(self):
        with patch.object(data, "SEEDS", (42, 43)):
            seen = set()
            for seed in data.SEEDS:
                streams = [data.challenge(seed, r) for r in range(data.REPEATS)]
                first = list(data.generate(seed))
                with patch.object(data, "FAMILIES", data.FAMILIES[::-1]):
                    second = {(r, f): (t, m) for r, f, t, m in data.generate(seed)}
                for r, f, table, mask in first:
                    np.testing.assert_array_equal(table, second[r, f][0])
                    np.testing.assert_array_equal(mask, second[r, f][1])
                for r, a in enumerate(streams):
                    self.assertEqual(a.shape, (8, 64))
                    self.assertEqual(a.dtype, np.int64)
                    self.assertEqual(set(a.ravel()), {0, 1})
                    np.testing.assert_array_equal(a, data.challenge(seed, r))
                    seen.add(a.tobytes())
            self.assertEqual(len(seen), 6)

    def test_invalid_coordinates(self):
        with patch.object(data, "SEEDS", (43,)):
            for seed in (True, 43., 44):
                with self.assertRaises(ValueError):
                    next(data.generate(seed))
                with self.assertRaises(ValueError):
                    data.challenge(seed, 0)
            for repeat in (True, 1., -1, 3):
                with self.assertRaises(ValueError):
                    data.challenge(43, repeat)
