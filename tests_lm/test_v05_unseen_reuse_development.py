"""Synthetic measurement checks without development cases."""
import unittest

import torch

from fold_lm.v05_benchmarks.unseen_core import Model
from tools.unseen_reuse_development import compare, MODES, normalize


class TimingTests(unittest.TestCase):
    def test_measurement(self):
        pair = Model("fold").eval(), Model("fold").eval()
        x = torch.zeros(44, 2, 8)
        x[:, 0, 1] = torch.arange(44) % 3
        for timed in (False, True):
            answers, times, gaps, changes = compare(pair, x, 3, timed)
            self.assertEqual(set(answers), set(MODES))
            self.assertLess(max(gaps.values()), 1.e-4)
            self.assertFalse(any(changes.values()))
            rows = [dict(repeat=0 if timed else 1, cases={"test": dict(arms={"a": dict(timings=times)})})]
            self.assertEqual(normalize(rows)[0]["cases"]["test"]["arms"]["a"], {})
            times["query"].append(0)
            with self.assertRaises(ValueError):
                normalize(rows)
