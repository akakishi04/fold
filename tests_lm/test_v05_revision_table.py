"""Synthetic alternating rectangles independent of development splits."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks.revision_table import Belief, MODES


def _fixture(n=8):
    # Shift the column matching so each hidden rectangle has its own row
    # and column pairs. The intended table differs at two of these blocks.
    i, j = np.indices((n, n))
    h = n//2
    proposal = (i+j) % n
    missing = (i+1-j) % h == 0
    swapped = missing & (i % h < 2)
    truth = np.where(swapped, (proposal+h) % n, proposal)
    return np.where(missing, -1, proposal), proposal, truth


class RevisionTableTests(unittest.TestCase):
    def update(self, model, i, j, v):
        old = model.table.copy()
        changes = model.observe(i, j, v)
        self.assertEqual(changes.dtype, np.int64)
        np.testing.assert_array_equal(changes, np.argwhere(model.table != old))
        return len(changes)

    def test_all_cells_all_modes(self):
        for n in (8, 16, 32):
            visible, proposal, truth = _fixture(n)
            hidden = np.argwhere(visible == -1)
            for mode in MODES:
                model = Belief(visible, proposal, mode)
                raw = visible.copy()
                for i, j in hidden[::-1]:
                    self.update(model, i, j, truth[i, j])
                    raw[i, j] = truth[i, j]
                    np.testing.assert_array_equal(model.facts, raw)
                    np.testing.assert_array_equal(model.table[model.confirmed], truth[model.confirmed])
                    self.assertEqual(self.update(model, i, j, truth[i, j]), 0)
                np.testing.assert_array_equal(model.table, proposal if mode == "frozen" else truth)
                np.testing.assert_array_equal(model.confirmed, model.table == truth)

    def test_reset_keeps_previously_supported_predictions(self):
        visible, proposal, truth = _fixture()
        model = Belief(visible, proposal, "reset")
        self.assertEqual(self.update(model, 2, 3, truth[2, 3]), 0)
        self.assertEqual(model.confirmed.sum(), 52)
        self.assertEqual(self.update(model, 0, 1, truth[0, 1]), 12)
        self.assertEqual(model.confirmed.sum(), 56)
        self.assertEqual((model.table == -1).sum(), 8)
        self.assertEqual((model.facts == -1).sum(), 14)
        self.assertEqual(model.table[6, 7], truth[6, 7])
        self.assertEqual(model.facts[6, 7], -1)
        self.assertEqual(self.update(model, 1, 6, truth[1, 6]), 4)
        self.assertEqual(self.update(model, 7, 4, truth[7, 4]), 4)
        np.testing.assert_array_equal(model.table, truth)
        self.assertTrue(model.confirmed.all())

    def test_single_observation_changes_exact_support(self):
        visible, proposal, truth = _fixture()
        for mode, expected in (("point", 1), ("block", 4), ("frozen", 0)):
            model = Belief(visible, proposal, mode)
            self.assertEqual(self.update(model, 0, 1, truth[0, 1]), expected)
            self.assertEqual(int(model.confirmed.sum()), 48+expected)
            self.assertEqual(int((model.facts >= 0).sum()), 49)
            self.assertEqual(model.facts[0, 1], truth[0, 1])
            self.assertFalse(model.confirmed[1, 2])
            self.assertEqual(model.table[1, 2], proposal[1, 2])

    def test_conflicts_rejected_atomically(self):
        visible, proposal, truth = _fixture()
        for mode in MODES:
            model = Belief(visible, proposal, mode)
            self.update(model, 0, 1, truth[0, 1])
            for args in ((0, 1, proposal[0, 1]), (4, 5, proposal[4, 5]), (0, 0, 1),
                         (1, 2, 4), (-1, 0, 0), (False, 1, 1), (1, np.bool_(1), 3),
                         (np.uint64(2**64-1), 1, 3), (1, 2., 3), (1, 2, 8), (1, 2, None)):
                before = tuple(x.copy() for x in (model.table, model.facts, model.confirmed))
                with self.assertRaises(ValueError):
                    model.observe(*args)
                for a, b in zip(before, (model.table, model.facts, model.confirmed), strict=True):
                    np.testing.assert_array_equal(a, b)

    def test_state_ownership_and_accounting(self):
        visible, proposal, truth = _fixture()
        first = Belief(visible, proposal, "block")
        second = Belief(visible, proposal, "block")
        before = first.state_bytes()
        self.assertEqual(before, 8*8*17+8*5+1)
        table, mask, facts = first.table, first.confirmed, first.facts
        for output in (table, mask, facts):
            with self.assertRaises(ValueError):
                output[0, 0] = 0
            with self.assertRaises(ValueError):
                output.setflags(write=True)
        visible.fill(-1)
        proposal.fill(-1)
        self.update(first, 0, 1, truth[0, 1])
        self.assertEqual(table[0, 1], truth[0, 1])
        self.assertTrue(mask[4, 5])
        self.assertEqual(facts[0, 1], truth[0, 1])
        self.assertEqual(facts[0, 0], 0)
        self.assertEqual(second.facts[0, 1], -1)
        self.assertNotEqual(second.table[0, 1], first.table[0, 1])
        self.assertEqual(first.state_bytes(), before)

    def test_invalid_initial_state(self):
        visible, proposal, _ = _fixture()
        bad = proposal.copy()
        bad[0, 1] = 7
        for source, guess, mode in ((visible, bad, "reset"), (visible, proposal, "other"),
                                    (visible, (proposal+1) % 8, "point"), (visible, None, "point"),
                                    (visible, proposal.astype(float), "point"),
                                    (visible, proposal[:, :4], "frozen"), (proposal, proposal, "block")):
            with self.assertRaises(ValueError):
                Belief(source, guess, mode)
