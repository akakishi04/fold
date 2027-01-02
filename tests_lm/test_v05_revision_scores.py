"""Synthetic V5-B revision checks using a separate scalar interpreter."""
import json
import unittest

import numpy as np

from tools.revision_scores import oracle, score


class RevisionScoreTests(unittest.TestCase):
    def test_read_order_unknown_and_recovery(self):
        table = np.array([[0, 1, 2], [2, 0, -1], [1, 2, 0]])
        initial = np.array([[1, 2], [1, 2]])
        dest = np.array([[0, 1, 0, 1, 0], [1, 1, 0, 1, 0]])
        value = np.array([[-1, -1, 2, 0, -1], [-1, 0, -1, -1, -1]])
        expected = [[[1, 2], [-1, 2], [-1, -1], [2, -1], [2, 0], [1, 0]],
                    [[1, 2], [1, 2], [1, 0], [2, 0], [2, 2], [0, 2]]]
        np.testing.assert_array_equal(oracle(table, initial, dest, value), expected)

    def test_scalar_equivalence_and_readonly(self):
        rng = np.random.default_rng(171)
        for n, steps in ((3, 0), (5, 1), (8, 64)):
            table = rng.integers(-1, n, (n, n))
            initial = rng.integers(n, size=(25, 2))
            dest = rng.integers(2, size=(25, steps))
            values = np.where(rng.random(dest.shape) < .7, -1, rng.integers(n, size=dest.shape))
            for a in (table, initial, dest, values):
                a.setflags(write=False)
            history = oracle(table, initial, dest, values)
            self.assertEqual(history.dtype, np.dtype("int64"))
            for k, row in enumerate(initial):
                state = row.tolist()
                expected = [state.copy()]
                for j, slot in enumerate(dest[k]):
                    x, y = state[slot], state[1-slot]
                    v = values[k, j]
                    if v < 0:
                        v = -1 if min(x, y) < 0 else table[x, y]
                    state[slot] = v
                    expected.append(state.copy())
                np.testing.assert_array_equal(history[k], expected)

    def test_table_transitions(self):
        truth = np.zeros((3, 3), dtype=np.int64)
        prior = np.repeat([0, 1, -1], 3).reshape(3, 3)
        after = prior.T
        actual = score(truth, prior, after)
        self.assertEqual(actual, dict(total=9, before_wrong=3, before_missing=3, wrong=3,
                                      missing=3, right=3, recovered=2, damaged=1, withdrawn=1))
        self.assertEqual(json.loads(json.dumps(actual)), actual)

    def test_trajectory_exactness_includes_initial_and_intermediate(self):
        truth = np.zeros((4, 3, 2), dtype=np.int64)
        prior = truth.copy()
        prior[0, 0, 1] = 1
        after = truth.copy()
        after[1, 1, 0] = -1
        after[2, 2, 1] = 1
        self.assertEqual(score(truth, prior, after), dict(
            total=24, before_wrong=1, before_missing=0, wrong=1, missing=1, right=22,
            recovered=1, damaged=1, withdrawn=1, sequences=4, exact=2, final=3,
            before_exact=3, lost_exact=2, gained_exact=1))

    def test_invalid_inputs(self):
        table = np.zeros((2, 2), dtype=np.int64)
        commands = np.zeros((2, 3), dtype=np.int64)
        for index, bad in ((0, table-2), (0, table+2), (0, table[:, :1]),
                           (1, table-1), (2, commands+2), (2, commands.astype(bool)),
                           (3, commands-2), (3, commands+2), (3, commands[:1])):
            args = [table, table, commands, commands]
            args[index] = bad
            with self.assertRaises(ValueError):
                oracle(*args)
        with self.assertRaises(ValueError):
            oracle(table, table, commands.repeat(22, axis=1), commands.repeat(22, axis=1))
        for args in ((table-1, table, table), (table, table[:, :1], table),
                     (table, table, table-2), (table, table+2, table),
                     (table, table, table.astype(float)), (commands,)*3,
                     (np.zeros((2, 3, 3), dtype=np.int64),)*3):
            with self.assertRaises(ValueError):
                score(*args)
