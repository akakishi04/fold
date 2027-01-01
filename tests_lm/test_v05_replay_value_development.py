"""V5-B single-query developer pipeline on tiny invented wirings."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from tools import replay_value_development as dev


def _draw(seed, stage):
    wiring = dev.inputs._wiring("tiny-pipeline-" + stage, seed, 8)
    key = dict(seed=seed, stage=stage, wiring_id=0, depth=4, template="triple", n=8)
    return dev.inputs._paired(key, wiring, ("ring_chord" if stage == "DEV" else "ring",), 128)


class ReplayPipelineTests(unittest.TestCase):
    def test_smoke_and_information_order(self):
        calls = []
        run, risk = dev._run, dev.value.risk

        def traced(cell, arm):
            calls.append((cell["stage"], arm))
            return run(cell, arm)

        def score(*args):
            calls.append("predict")
            return risk(*args)

        with TemporaryDirectory() as tmp, patch.object(dev.inputs, "generate", _draw), \
                patch.object(dev, "_run", traced), patch.object(dev.value, "risk", score), \
                patch.dict(dev.TOTAL, {k: 128 for k in dev.TOTAL}):
            model, report = dev.learn(82, Path(tmp))
            self.assertEqual(calls, [("FIT", "product"), ("FIT", "cutset"), ("CAL", "product"), "predict"])
            cells, info = dev.evaluate(82, "DEV", model, Path(tmp))
            self.assertEqual(calls[-3:], [("DEV", "product"), "predict", ("DEV", "cutset")])
            self.assertEqual(report["calibration"]["simple"], report["calibration"]["learned"])
            self.assertEqual(len(cells[0]["timings"]), 150)
            self.assertEqual(info["scores"]["learned"]["count"], 128)
            with np.load(Path(tmp) / "82-DEV.npz", allow_pickle=False) as audit:
                for a in ("product", "dual", "simple", "learned"):
                    self.assertEqual(int(audit[a].sum()), info["scores"][a]["reroutes"])
                    self.assertAlmostEqual(.5 * np.mean((audit["map_loss"] + audit["bit_loss"])
                                                       * ~audit[a]), info["scores"][a]["loss"])

    def test_reject_in_sample(self):
        for stage in ("FIT", "CAL"):
            with self.assertRaises(ValueError):
                dev._evaluate(next(_draw(82, stage)), None)
