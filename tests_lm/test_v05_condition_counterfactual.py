"""Counterfactual input invariants and joint scoring on synthetic streams."""
import unittest

from tools import condition_counterfactual as cf


class CounterfactualTests(unittest.TestCase):
    def test_enumerate(self):
        keep = {0, 1, 1034, 32767}
        x = cf._unseen(set(range(32768))-keep)
        self.assertEqual(cf._ids(x), keep)
        self.assertEqual(x.targets[3].tolist(), [7, 7, 7, 7])

    def test_shared_stream_and_scoring(self):
        for mode in ("hold", "early", "late", "mixed"):
            x = cf.paired_inputs(27, mode)
            out = cf.grouped(x, x.targets)
            self.assertEqual(out["complete"], 32)
            self.assertEqual(out["after"], 0 if mode == "hold" else 32)
            wrong = x.targets.clone()
            wrong[0, 0] = 7
            wrong[1, 0] = 7
            wrong[8, -1] = -1
            scores = cf.grouped(x, wrong)
            self.assertEqual(scores["complete"], 30)
            self.assertEqual(scores["before"], 30 if mode == "hold" else 31)
            self.assertEqual(scores["after"], 0 if mode == "hold" else 31)
            x.candidates[2, 1] = -1
            with self.assertRaises(ValueError):
                cf.grouped(x, wrong)
