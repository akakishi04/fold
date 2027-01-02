import unittest

import numpy as np

from tools.stream_metrics import cell_scores, switches


class StreamMetrics(unittest.TestCase):
    def test_direct_and_indirect_accounting(self):
        labels = np.array([1, 1, 0, 0]*4, dtype=np.int64)
        actual = np.array([1, 0, 1, 0]*4, dtype=np.int64)
        for probe, direct in ((None, 0), (0, 1), (15, 0)):
            score = cell_scores(actual, labels, probe)
            self.assertEqual(score, dict(fixed=8, actual_right=8, right=8-direct,
                                         direct=direct, recovered=4-direct, damaged=4,
                                         checked=int(probe is not None)))
            self.assertTrue(all(type(x) is int for x in score.values()))
        self.assertEqual(actual.tolist(), [1, 0, 1, 0]*4)
        self.assertEqual(labels.tolist(), [1, 1, 0, 0]*4)

    def test_invalid_cells_and_lost_fact(self):
        zero = np.zeros(16, dtype=np.int64)
        for x in (zero.tolist(), zero[:-1], zero.reshape(4, 4), zero.astype(np.int32), zero-1, zero+2):
            with self.assertRaises(ValueError):
                cell_scores(x, zero, None)
            with self.assertRaises(ValueError):
                cell_scores(zero, x, None)
        for idx in (-1, 16, False, np.int64(3), 1.0):
            with self.assertRaises(ValueError):
                cell_scores(zero, zero, idx)
        with self.assertRaises(ValueError):
            cell_scores(zero, zero+1, 15)

    def test_first_hit_and_censoring(self):
        desired = [True, True, False, False, True, True, True, False]
        enabled = [True, False, False, True, False, True, True, True]
        self.assertEqual(switches(enabled, desired), dict(
            on_errors=2, off_errors=2, stops=2, restarts=2,
            delays=[dict(start=2, desired=False, length=2, delay=0, missed=False),
                    dict(start=4, desired=True, length=3, delay=1, missed=False),
                    dict(start=7, desired=False, length=1, delay=1, missed=True)]))

    def test_no_transition_and_missed_middle(self):
        self.assertEqual(switches([False], [True]),
                         dict(on_errors=0, off_errors=1, stops=0, restarts=0, delays=[]))
        self.assertEqual(switches([True]*4, [True, False, False, True])["delays"],
                         [dict(start=1, desired=False, length=2, delay=2, missed=True),
                          dict(start=3, desired=True, length=1, delay=0, missed=False)])

    def test_invalid_histories(self):
        for x in (None, [], [False, True], (True,), [1], [np.bool_(True)]):
            with self.assertRaises(ValueError):
                switches(x, [True])
            with self.assertRaises(ValueError):
                switches([True], x)
