"""Independent full forward checks on a single synthetic table."""
import unittest
from unittest.mock import patch

import numpy as np
import torch

from fold_lm.v05_benchmarks.formation_bank import Bank
from fold_lm.v05_benchmarks.formation_inputs import pack
from fold_lm.v05_benchmarks.formation_links import links
from fold_lm.v05_benchmarks.formation_relation import Relation
from fold_lm.v05_benchmarks.unseen_core import Model
from fold_lm.v05_benchmarks.unseen_features import features
from fold_lm.v05_benchmarks.unseen_scope import Layout
from tools.formation_timing import measure, predict
from tools.unseen_learning import tensor


class TimingTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(torch.random.fork_rng(devices=[]))
        torch.manual_seed(931)
        i, j = np.indices((32, 32))
        base = (i-j) % 32
        self.holes = (i-j) % 16 == 0
        self.facts = np.where(self.holes, -1, base)
        self.layout = Layout(self.facts, base)
        rows, cols = self.layout.coords.reshape(-1, 2)[::3][:20].T
        self.facts[rows, cols] = (base[rows, cols]+16*(np.arange(20) % 2)) % 32

    def test_prediction_timing_matches_complete_forward(self):
        arms = dict(bank=(Bank("fold"), "bank"), pair=(Relation("fold"), "pair"),
                    grid=(Relation("dense"), "grid"), hand=(Model("fold"), "hand"))
        measured = measure(arms, self.layout, self.facts, self.holes, 5)
        events, queries, _ = pack(self.layout, self.facts)
        e, q = torch.from_numpy(events)[None], torch.from_numpy(queries)[None]
        with torch.inference_mode():
            for name, (model, mode) in arms.items():
                if mode == "bank":
                    out = model(e, q)[0]
                elif mode == "hand":
                    out = model(tensor(features(self.layout, self.facts)[1]))
                else:
                    mask = torch.from_numpy(self.holes)[None] if mode == "grid" else None
                    out = model(*links(e, q, mask))[0]
                row = measured[name]
                np.testing.assert_array_equal(row["bits"], out.argmax(-1).numpy())
                self.assertEqual(row["bits"].dtype, np.int64)
                self.assertEqual(len(row["ns"]), 2)
                for ns in row["ns"]:
                    self.assertEqual(set(ns), {"pack", "form", "answer"})
                    self.assertGreater(ns["pack"], 0)
                    self.assertGreater(ns["answer"], 0)
                    self.assertEqual(ns["form"] == 0, mode == "hand")

    def test_rotation_and_disagreement(self):
        arms = {k: (k, "bank") for k in "abc"}
        bits = np.zeros(44, dtype=np.int64)
        with patch("tools.formation_timing.predict", return_value=(bits, {})) as p:
            measure(arms, self.layout, self.facts, self.holes, 4)
            self.assertEqual([call.args[0] for call in p.call_args_list], list("bcaacb"))
        with patch("tools.formation_timing.predict", side_effect=[(bits, {}), (1-bits, {})]):
            with self.assertRaises(ValueError):
                measure({"a": arms["a"]}, self.layout, self.facts, self.holes, 0)

    def test_bad_mode_or_mask(self):
        for mode, mask in (("grid", ~self.holes), ("grid", self.facts < 0), ("other", self.holes)):
            with self.assertRaises(ValueError):
                predict(None, mode, self.layout, self.facts, mask)
