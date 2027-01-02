"""Calibration must hold out the very cell it scores."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks.unseen_scope import CANDIDATES, Layout
from tests_lm.test_v05_exception_revision import fixture
from tools.unseen_development import disclose, assess


class UnseenScopeTests(unittest.TestCase):
    def setUp(self):
        self.obs, self.prior, _ = fixture()
        self.layout = Layout(self.obs, self.prior)

    def test_leave_one_out_matches_physical_deletion(self):
        rng = np.random.default_rng(175)
        for _ in range(10):
            e = rng.integers(-1, 2, (4, 4))
            facts = self.layout.decode(self.obs, e)
            out, decision = self.layout.propose(facts)
            np.testing.assert_array_equal(out["adaptive"], out[decision["chosen"]])
            costs, damage = np.zeros((2, len(CANDIDATES)), int)
            for k, j in np.argwhere(e >= 0):
                p = tuple(self.layout.coords[k, j])
                fewer = facts.copy()
                fewer[p] = -1
                answers, _ = self.layout.propose(fewer)
                for i, name in enumerate(CANDIDATES):
                    costs[i] += int(answers[name][p] != facts[p])
                    damage[i] += int(answers[name][p] != facts[p] == self.prior[p])
            self.assertEqual(costs.tolist(), decision["errors"])
            self.assertEqual(damage.tolist(), decision["damage"])

    def test_pair_relations_and_remaining_mask(self):
        layout = self.layout
        for code in (1, 2, 3):
            bits = np.zeros((4, 4), int)
            bits[:, [0, code]] = 1
            truth = layout.decode(self.obs, bits)
            coords = np.concatenate((layout.coords[0, [0, code, 1 if code != 1 else 2]], layout.coords[1:3, 0]))
            facts = disclose(self.obs, truth, coords, len(coords))
            out, info = layout.propose(facts)
            self.assertEqual(info["chosen"], CANDIDATES[code])
            result = assess(truth, self.prior, facts, layout.coords, out)
            self.assertEqual(result["adaptive"]["touched"]["wrong"], 0)
            self.assertEqual(result["adaptive"]["untouched"]["changed"], 0)
            self.assertEqual(result["memory"]["all"]["missing"], 11)

    def test_out_of_domain(self):
        answers, decision = self.layout.propose(self.obs)
        self.assertEqual(decision["chosen"], "fixed")
        np.testing.assert_array_equal(answers["adaptive"], self.prior)
        altered = self.obs.copy()
        altered[altered >= 0] = -1
        with self.assertRaises(ValueError):
            self.layout.propose(altered)
        malformed = self.obs.copy()
        malformed[self.layout.index] = 100
        with self.assertRaises(ValueError):
            self.layout.propose(malformed)
