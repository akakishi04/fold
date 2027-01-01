"""Synthetic tests of scoring and independent last-write verification."""
from dataclasses import replace
import unittest

import torch

from fold_lm.v05.condition_task import ConditionExamples
from tools import condition_length_development as dev


class ConditionDevelopmentTests(unittest.TestCase):
    def test_verify_initial_and_last_write(self):
        x = ConditionExamples(torch.tensor([1, 2]), torch.tensor([[1, 0], [0, 1]]),
                              torch.tensor([[5, 2], [3, 4]]), torch.tensor([[1, 5, 5], [2, 2, 4]]))
        dev._verify(x)
        with self.assertRaises(ValueError):
            dev._verify(replace(x, targets=x.targets.flip(1)))
        with self.assertRaises(ValueError):
            dev._verify(replace(x, candidates=x.candidates+8))

    def test_trajectory_counts(self):
        x = ConditionExamples(torch.tensor([1, 2]), torch.tensor([[1, 0], [0, 1]]),
                              torch.tensor([[5, 2], [3, 4]]), torch.tensor([[1, 5, 5], [2, 2, 4]]))

        class Fixed(torch.nn.Module):
            def forward(self, initial, op, candidate, variant):
                return torch.nn.functional.one_hot(torch.tensor([[1, 2, 5], [2, 2, 4]]), 8).float()
        row = dev.score(Fixed(), x, "keep")
        self.assertEqual((row["exact"], row["final"], row["correct"], row["total"]), (1, 2, 5, 6))
