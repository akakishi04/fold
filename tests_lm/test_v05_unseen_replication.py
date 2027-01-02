"""Synthetic controls on the paired resampling and decision threshold."""
import unittest

import numpy as np
import torch

from tests_lm.test_v05_exception_revision import fixture
from tools import unseen_replication as replication


class ReplicationTests(unittest.TestCase):
    def test_threshold(self):
        class LogOdds:
            def __call__(self, x):
                return torch.tensor([[0., 1.]]).repeat(len(x), 1)

        facts, prior, _ = fixture(8)
        layout = replication.Layout(facts, prior)
        coords, answers = replication.predict({"fold-1": LogOdds()}, layout, facts)
        self.assertEqual(len(coords), 16)
        np.testing.assert_array_equal(answers["strict-fold-1"], prior)
        self.assertEqual(np.count_nonzero(answers["fold-1"] != prior), 16)

    def test_bootstrap_unit(self):
        scores = {}
        for init in replication.prior.INITS:
            scores[f"fold-{init}"] = dict(all=dict(right=33), exact=44)
            scores[f"dense-{init}"] = dict(all=dict(right=22), exact=44)
        cases = {k: dict(scores=scores) for k in replication.prior.KINDS}
        rows = [dict(seed=s, cases=cases, answered=True) for s in replication.SEEDS]
        result = replication.intervals(rows)
        self.assertEqual(result["exact"]["interval"], [0., 0.])
        self.assertEqual(result["right"]["interval"], [.25, .25])
