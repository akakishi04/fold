"""Smoke tests on invented inputs outside the registered evaluation seeds."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import torch

from tools import selective_development as dev


class DevelopmentTests(unittest.TestCase):
    def test_labels_are_independent(self):
        x = dev.inputs._cell(177, 8, "mixed")
        dev.verify(x)
        bad = replace(x, targets=(x.targets+1) % 8)
        self.assertTrue(torch.equal(dev.direct(bad), x.targets))
        with self.assertRaises(ValueError):
            dev.verify(bad)

    def test_synthetic_roundtrip(self):
        self.addCleanup(torch.set_rng_state, torch.get_rng_state())
        data = dev.inputs._cell(138, 4, "mixed")
        short = dev.inputs._cell(139, 4, "mixed")
        with patch.object(dev, "STEPS", 2), TemporaryDirectory() as folder:
            for core in dev.net.CORES:
                model, report = dev.train(core, 138, data, short)
                self.assertGreater(report["parameters"], 0)
                self.assertNotEqual(report["initial"], dev.binding(model.state_dict()))
                path = Path(folder)/f"{core}.pt"
                saved = dev.checkpoint(path, model, False)
                self.assertEqual(saved, dev.checkpoint(path, model, True))
                self.assertEqual(set(dev.transitions(model)), {"hold", "set", "sub"})
                with torch.no_grad():
                    model.source.weight.add_(.1)
                with self.assertRaises(ValueError):
                    dev.checkpoint(path, model, True)
