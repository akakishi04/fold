"""Small synthetic end-to-end evaluation, no FIT or real DEV draws."""
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import replay_inputs, replay_value
from tools import split_replay_audit as audit
from tools import split_replay_development as driver
from tools import split_replay_timing as timing


class DriverTests(unittest.TestCase):
    def test_predictions_before_oracle(self):
        w = replay_inputs._wiring("synthetic-split-run", 931, 8)
        key = dict(seed=931, stage="DEV", wiring_id=0, depth=2, template="triple", n=8)
        cell = next(replay_inputs._paired(key, w, ("ring_chord",), 64))
        tail = replay_value.Tail((-5., 0., 0., 0., 0., 0.), -5., -5., 3.,
                                 tuple(np.linspace(.5, 0., 513)))
        model = driver.policy.Policy(replay_value.Policy(tail, tail, .00025, .007), .004,
                                     driver.policy.BitRule(tail.weights, -5., -5., .6))
        events = []

        def log(fn, label):
            def call(*a, **kw):
                events.append(label if label else a[1])
                return fn(*a, **kw)
            return call

        with patch.object(driver.core, "_run", log(driver.core._run, None)), \
                patch.object(driver.policy.Policy, "batch", log(driver.policy.Policy.batch, "decide")), \
                patch.object(driver.suffix, "batch", log(driver.suffix.batch, "patch")):
            record, raw = driver.evaluate_cell(cell, model)
        self.assertEqual(events, ["product", "decide", "patch", "cutset"])
        record["timings"], record["setup"] = timing.measure(cell, model, raw)
        audit._check_cells([record], raw)
        self.assertEqual(set(record["scores"]), set(timing.ARMS))
        self.assertEqual(record["scores"]["cutset"]["loss"], 0)
        self.assertGreater(record["scores"]["dual"]["reroutes"], 0)
        self.assertTrue(np.array_equal(raw["cascade"], raw["suffix"]))

    def test_refuse_training_split(self):
        with self.assertRaises(ValueError):
            driver.evaluate_cell(dict(stage="FIT"), None)
