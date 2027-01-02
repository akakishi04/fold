import tempfile
import unittest
from pathlib import Path

import torch

from tools import stream_learning as study


class OnlineDecisionTests(unittest.TestCase):
    def test_filter_posterior_and_initialization(self):
        gate = study.Filter()
        self.assertTrue(gate.enabled)
        gate.observe(False)
        self.assertAlmostEqual(gate.prior, .26)
        self.assertFalse(gate.enabled)
        gate.observe(True)
        self.assertTrue(gate.enabled)
        with self.assertRaises(ValueError):
            gate.observe(None)

    def test_fixed_checkpoint_and_new_stream(self):
        x = study.training(8, 2, 7, 5)
        self.assertEqual(x.shape, (2, 7, 6))
        with tempfile.TemporaryDirectory() as path:
            m, record = study.fit(Path(path), False, "fold", 9, x)
            _, copy = study.fit(Path(path), True, "fold", 9, x)
            self.assertEqual(copy, record)
            online = study.Learned(m)
            online.observe(False)
            self.assertFalse(online.state.requires_grad)
            new = study.Learned(m)
            self.assertTrue(new.enabled)
            self.assertEqual(new.state.count_nonzero(), 0)
            self.assertEqual(online.enabled, m(torch.tensor([[0]])).item() >= 0.)
            with self.assertRaises(ValueError):
                online.observe(0)

    def test_paired_feedback(self):
        _, cases = study.sim.inputs.generate((63, 64, 65))
        active = next(c for c in cases if c.v.bits.any())
        model = study.Predictor("dense")
        rows = study.evaluate([active]*24, {"dense": model}, length=12)
        self.assertEqual(len(rows), 12)
        for row in rows:
            r = row["results"]
            self.assertEqual(r["filter"]["checked"], r["dense"]["checked"])
            self.assertEqual(r["dense"]["trace"][0][0], 1)
            self.assertEqual(r["static"]["checked"], 0)
        self.assertEqual(len(rows[4]["results"]["last"]["delays"]), 5)
