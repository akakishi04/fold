"""Independent fixtures for partial-table fitting and repeated writes."""
import unittest
from unittest.mock import patch

import numpy as np
import torch

from tools import selective_partial as dev


class PartialDevelopmentTests(unittest.TestCase):
    def setUp(self):
        a, b = np.indices((8, 8))
        self.table = (a+3*b) % 8
        self.visible = ((a-b) % 8) >= 2
        self.observed = np.where(self.visible, self.table, -1)

    def test_simultaneous_old_reads(self):
        dest = np.array([[1, 1, 0, 1], [0, 1, 0, 0]])
        out = dev.roll(self.table, dest)
        for stream, events in enumerate(dest):
            for x in range(64):
                pair = list(divmod(x, 8))
                for j, slot in enumerate(events):
                    pair[slot] = (pair[slot]+3*pair[1-slot]) % 8
                    self.assertEqual(out[j, stream, x], 8*pair[0]+pair[1])

    def test_candidate_closure(self):
        choices, info = dev.propose(self.observed, {"test": np.zeros((8, 8, 8))})
        self.assertEqual(info["min_commute"], 0)
        for key, array in choices.items():
            if key != "test":
                np.testing.assert_array_equal(array[self.visible], self.table[self.visible])
        results = dev.evaluate(self.table, self.visible, np.zeros((8, 64), dtype=int),
                               {"test": self.table})
        self.assertEqual(results["test"]["exact"], 512)
        self.assertEqual(results["test"]["held"], 16)

    def test_train_on_visible_only(self):
        self.addCleanup(torch.set_rng_state, torch.get_rng_state())
        with patch.object(dev, "STEPS", 2):
            model = dev.fit(self.observed, "fold", 71)
            scores, _ = dev.logits(model)
            self.assertEqual(scores.shape, (8, 8, 8))
            with self.assertRaises(ValueError):
                dev.fit(self.table, "fold", 71)
