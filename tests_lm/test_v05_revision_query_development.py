"""Check the acquisition bound, including a lookup reached after a correction."""
import unittest

import numpy as np

from tests_lm.test_v05_exception_revision import fixture
from tools.revision_query_development import evaluate, random_cost


class QueryStudyTests(unittest.TestCase):
    def test_early_stopping(self):
        self.assertEqual([random_cost(i) for i in (0, 1, 3, 7)], [0, 12, 16, 18])

    def test_every_subset_of_addresses(self):
        observed, proposal, coords = fixture()
        truth = proposal.copy()
        truth[coords[0]] = proposal[coords[1]]
        for k in range(4):
            commands = (np.array(coords[:1+k]), np.zeros((1+k, 1), int), -np.ones((1+k, 1), int))
            out = evaluate(observed, proposal, np.array(coords), commands, truth)
            self.assertEqual(out["lower_bound"], k)
            self.assertEqual(out["steps"][0]["complete"], 1)
            self.assertEqual(out["after_one"], min(2, k+1))
            self.assertEqual(out["uniform_six"], 6+2*k)
            self.assertEqual(out["frontier_six"], 6*min(2, k+1))

    def test_newly_reachable_cell(self):
        observed, proposal, coords = fixture()
        a, b, c, d = coords
        truth = proposal.copy()
        truth[a] = proposal[b]
        truth[b] = d[0]
        truth[d] = proposal[c]
        commands = np.array([b]), np.array([[0, 0]]), np.array([[-1, -1]])
        result = evaluate(observed, proposal, np.array(coords), commands, truth)
        self.assertEqual([s["requested"] for s in result["steps"]], [b, d, None])
        self.assertEqual(result["after_one"], 0)
        self.assertEqual(result["lower_bound"], 2)
