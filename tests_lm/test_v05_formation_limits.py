"""Synthetic key collisions without using any study layouts."""
import unittest

import numpy as np

from tools.formation_limits import limits


def fixture():
    cells = np.array([(2*b+i, 2*b+j, i ^ j, 1-(i ^ j)) for b in range(16)
                      for i in range(2) for j in range(2)], dtype=np.int64)
    # One observation from block 0, four complete blocks, three from block 5.
    seen = np.r_[0, 4:23]
    events = np.column_stack((cells[seen], np.arange(20) % 2))
    queries = np.delete(cells, seen, axis=0)
    return events, queries


class LimitTests(unittest.TestCase):
    def test_opposite_corner_collision(self):
        e, q = fixture()
        # Only (1,1) has a diagonal partner in its own block and no
        # observed row or column. Many other queries share its output.
        y = ((q[:, 0] == 1) & (q[:, 1] == 1)).astype(np.int64)
        expected = dict(bank_errors=1, local_errors=1, pair_errors=0)
        self.assertEqual(limits(e, q, y), expected)
        self.assertEqual(limits(e[::-1], q[::-1], y[::-1]), expected)
        self.assertEqual(limits(e, q, 1-y), expected)

    def test_cross_role_output_match(self):
        e, q = fixture()
        e[1:, 2:4] += 2
        q[(q[:, 0] >= 2) & (q[:, 0] < 12), 2:] += 2
        q[q[:, 0] >= 12, 2:] += 5
        # The first report's alternate 1 appears as a proposed symbol
        # in one untouched rectangle. A same-field-only key cannot see it.
        q[(q[:, 0] == 12) | (q[:, 0] == 13), 2:] = [[1, 4], [4, 1], [4, 1], [1, 4]]
        y = (q[:, 2] == 1).astype(np.int64)
        self.assertEqual(limits(e, q, y), dict(bank_errors=0, local_errors=2, pair_errors=2))

    def test_majority_and_exclusion_of_labels_from_keys(self):
        e, q = fixture()
        y = np.zeros(44, dtype=np.int64)
        for k in (0, 1, 3, 5):
            y.fill(0)
            y[np.flatnonzero((q[:, 0] >= 12) & (q[:, 2] == 0))[:k]] = 1
            self.assertEqual(limits(e, q, y), dict(bank_errors=k, local_errors=k, pair_errors=k))

    def test_invalid_inputs(self):
        e, q = fixture()
        y = np.zeros(44, dtype=np.int64)
        duplicate = q.copy()
        duplicate[0, :2] = e[0, :2]
        broken = q.copy()
        broken[[4, 8], 1] = broken[[8, 4], 1]
        for inputs in ((e[:19], q, y), (e, duplicate, y), (e, broken, y), (e, q, y+2),
                       (e, q, y.astype(float)), (e, q-1, y), (e+1, q, y)):
            with self.assertRaises(ValueError):
                limits(*inputs)
