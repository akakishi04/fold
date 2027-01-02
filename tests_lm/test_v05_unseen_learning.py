"""Synthetic feature controls. No study training or evaluation."""
import unittest

import numpy as np

from tools.unseen_learning import majority, tensor, cases, KINDS
from tests_lm.test_v05_exception_revision import fixture
from fold_lm.v05_benchmarks.unseen_scope import Layout


class LearningTests(unittest.TestCase):
    def test_majority_ties_and_new_keys(self):
        a = np.zeros((6, 2, 8), dtype=np.int64)
        a[3:, 1, 1] = 1
        a[5, 1, 1] = 2
        guess, report = majority(a[:5], np.array([1, 1, 0, 1, 0]), a[2:])
        self.assertEqual(report, dict(keys=2, matched=3))
        np.testing.assert_array_equal(guess, [1, 0, 0, 0])
        np.testing.assert_allclose(tensor(a).numpy(), np.log1p(a), atol=1.e-6)

    def test_no_stress_in_training(self):
        obs, base, _ = fixture(32)
        blocks = Layout(obs, base).coords
        for stress in (True, False):
            outputs = list(cases(73, 0, "ring", base, blocks, stress))
            self.assertEqual(tuple(k for k, _ in outputs), KINDS+(("twin",) if stress else ()))
            if stress:
                targets = dict(outputs)
                ix = tuple(blocks[:12].reshape(-1, 2).T)
                np.testing.assert_array_equal(targets["symbol"][ix], targets["twin"][ix])
