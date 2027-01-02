"""Invented observations, including cases outside both Latin orientations."""
import itertools
import unittest

import numpy as np

from fold_lm.v05_benchmarks.exception_revision import ExceptionBelief, MODES


def fixture(n=8):
    rng = np.random.default_rng(173+n)
    p, q = rng.permutation(n), rng.permutation(n)
    proposal = np.argsort(p)[(p[:, None]+q) % n]
    missing = (p[:, None]-q) % (n//2) == 0
    observed = np.where(missing, -1, proposal)
    a, b = np.flatnonzero(missing[0])
    i, j = np.flatnonzero(missing[:, a])
    return observed, proposal, [(i, a), (i, b), (j, a), (j, b)]


class ExceptionRevisionTests(unittest.TestCase):
    def update(self, model, cell, value):
        before = model.table.copy()
        changed = model.observe(*cell, value)
        self.assertEqual(changed.dtype, np.int64)
        np.testing.assert_array_equal(changed, np.argwhere(before != model.table))
        self.assertEqual(model.facts[cell], value)
        np.testing.assert_array_equal(model.table[model.facts >= 0], model.facts[model.facts >= 0])
        return len(changed)

    def test_threshold_and_withdrawal(self):
        visible, table, (a, b, c, d) = fixture()
        for mode, changes in (("point", [1, 1, 0]), ("block", [4, 0, 2]),
                              ("two", [1, 3, 2]), ("defer", [4, 1, 1])):
            with self.subTest(mode=mode):
                model = ExceptionBelief(visible, table, mode)
                self.assertEqual(self.update(model, a, table[b]), changes[0])
                self.assertEqual(self.update(model, a, table[b]), 0)
                if mode == "two":
                    self.assertEqual(model.table[d], table[d])
                self.assertEqual(self.update(model, b, table[a]), changes[1])
                self.assertEqual(model.facts[d], -1)
                if mode in ("block", "two"):
                    self.assertEqual(model.table[d], table[b])
                self.assertEqual(self.update(model, c, table[c]), changes[2])
                self.assertEqual(model.table[d], -1 if mode == "defer" else table[d])

    def test_permutation_invariance_with_non_latin_observations(self):
        visible, table, block = fixture()
        facts = [table[block[1]], table[block[0]], (table[block[2]]+1) % 8, table[block[3]]]
        for mode in MODES:
            for order in itertools.permutations(range(4)):
                model = ExceptionBelief(visible, table, mode)
                for index in order:
                    self.update(model, block[index], facts[index])
                expected = table.copy()
                for cell, fact in zip(block, facts, strict=True):
                    expected[cell] = fact
                np.testing.assert_array_equal(model.table, expected)

    def test_no_cross_rectangle_side_effects(self):
        for n in (8, 16, 32):
            visible, table, block = fixture(n)
            for mode in MODES:
                model = ExceptionBelief(visible, table, mode)
                for i, j in np.argwhere(visible == -1):
                    if (i, j) not in block:
                        self.update(model, (i, j), (table[i, j]+1) % n)
                self.assertTrue(all(model.table[x] == table[x] for x in block))
                self.update(model, block[-1], (table[block[-1]]+1) % n)
                for x in block[:-1]:
                    self.assertEqual(model.table[x], -1 if mode == "defer" else table[x])

    def test_conflicts_indices_and_state(self):
        visible, table, block = fixture()
        model = ExceptionBelief(visible, table, "two")
        live = model.table
        i, j = block[0]
        before = model.state_bytes()
        self.assertEqual(before, 16*64+5*8+1)
        self.update(model, (i, j), table[block[1]])
        self.assertEqual(live[i, j], table[block[1]])
        for array in (live, model.facts):
            with self.assertRaises(ValueError):
                array.setflags(write=True)
        row, col = np.argwhere(visible >= 0)[0]
        original = visible[row, col]
        visible.fill(-1)
        table.fill(0)
        self.assertEqual(model.facts[row, col], original)
        old_table, old_facts = model.table.copy(), model.facts.copy()
        for args in ((row, col, (original+1) % 8), (i, j, (old_facts[i, j]+1) % 8),
                     (0, 0, True), (8, 0, 1), (0, -1, 0), (1., 1, 1), (1, 1, 8)):
            with self.assertRaises(ValueError):
                model.observe(*args)
            np.testing.assert_array_equal(model.table, old_table)
            np.testing.assert_array_equal(model.facts, old_facts)
        self.assertEqual(model.state_bytes(), before)

    def test_invalid_constructor(self):
        visible, table, _ = fixture()
        for args in ((visible, table, "frozen"), (visible, (table+1) % 8, "two"),
                     (visible, None, "point"), (table, table, "defer")):
            with self.assertRaises(ValueError):
                ExceptionBelief(*args)
