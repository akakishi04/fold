"""Synthetic V5-B checks of ambiguous rectangular exceptions."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks import exception_inputs as data


class ExceptionInputTests(unittest.TestCase):
    def test_coverage_and_matched_commands(self):
        records = list(data.generate(77))
        self.assertEqual([(r, f) for r, f, *_ in records],
                         [(r, f) for r in range(4) for f in ("ring", "grid", "transpose", "composition")])
        for repeat, family, observed, cells, commands in records:
            self.assertEqual(observed.shape, (16, 16))
            self.assertEqual(cells.shape, (4, 2))
            self.assertEqual(cells.dtype, np.int64)
            self.assertEqual(len(set(map(tuple, cells))), 4)
            self.assertEqual([len(set(x)) for x in cells.T], [2, 2])
            self.assertTrue((observed[tuple(cells.T)] == -1).all())
            self.assertEqual(int((observed == -1).sum()), 32)
            initial, dest, values = commands
            self.assertEqual(initial.tolist(), [[a, b] for a in range(16) for b in range(16)]*2)
            self.assertEqual(dest.shape, (512, 32))
            self.assertEqual(values.shape, dest.shape)
            self.assertEqual(set(dest.ravel()), {0, 1})
            self.assertTrue(((values >= 0).sum(axis=1) == 8).all())
            self.assertTrue(((values >= -1) & (values < 16)).all())
            for x, y in zip(commands, records[4*repeat][4], strict=True):
                self.assertEqual(x.dtype, np.int64)
                np.testing.assert_array_equal(x, y)
                if family != "ring":
                    self.assertFalse(np.shares_memory(x, y))
            if repeat:
                self.assertFalse(np.array_equal(dest, records[0][4][1]))

    def test_reproducible(self):
        for a, b in zip(data.generate(77), data.generate(77), strict=True):
            for left, right in zip((*a[2:4], *a[4]), (*b[2:4], *b[4]), strict=True):
                np.testing.assert_array_equal(left, right)

    def test_worlds_use_proposal_and_order(self):
        # All worlds retain the same first observation, even when the hole
        # orientation in the input proposal is reversed.
        cells = np.array([[8, 9], [0, 1], [0, 9], [8, 1]])
        base = np.add.outer(np.arange(16), np.arange(16)) % 16
        for shift in (0, 8):
            proposal = (base+shift) % 16
            proposal.setflags(write=False)
            cases = list(data.worlds(proposal, cells))
            self.assertEqual([k for k, _ in cases], list(range(8)))
            self.assertEqual(len({a.tobytes() for _, a in cases}), 8)
            for mask, table in cases:
                expected = proposal.copy()
                for i, (r, c) in enumerate(cells):
                    if i == 0 or (mask >> (i-1)) % 2:
                        expected[r, c] = (expected[r, c]+8) % 16
                np.testing.assert_array_equal(table, expected)
                self.assertFalse(np.shares_memory(proposal, table))
                latin = all(len(set(row)) == 16 for row in np.vstack((table, table.T)))
                self.assertEqual(latin, mask == 7)

    def test_invalid(self):
        for seed in (True, -1, 0, 77.):
            with self.assertRaises(ValueError):
                next(data.generate(seed))
        table = np.add.outer(np.arange(16), np.arange(16)) % 16
        cells = np.array([[0, 0], [0, 8], [8, 0], [8, 8]])
        for invalid in (cells[:3], cells.astype(float), cells-1, cells+16, cells//8, cells[[0, 1, 2, 2]]):
            with self.assertRaises(ValueError):
                next(data.worlds(table, invalid))
        for invalid in (table[:8], table % 8, table.astype(float)):
            with self.assertRaises(ValueError):
                next(data.worlds(invalid, cells))
