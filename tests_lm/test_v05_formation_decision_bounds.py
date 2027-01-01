import unittest

import numpy as np

from tools import formation_decision_bounds as audit


class PostHocTests(unittest.TestCase):
    def test_scope_and_averaging_order(self):
        loss = np.array([[.4, .0, .1], [.0, .8, .1]])
        limited = audit.bounds(loss, np.array([True, True, False]))
        all_terms = audit.bounds(loss, np.ones(3, dtype=bool))
        self.assertEqual(limited, {"best_single": .2, "separate_per_task": 0.})
        self.assertEqual(all_terms, {"best_single": .1, "separate_per_task": 0.})

    def test_reject_missing_or_invalid_scores(self):
        for loss, mask in (([[.2]], [False]), ([[.1]], [1]), ([[-.2]], [True]),
                           ([[np.nan]], [True]), ([[.1, .2]], [True])):
            with self.assertRaises(ValueError):
                audit.bounds(np.array(loss), np.array(mask))
