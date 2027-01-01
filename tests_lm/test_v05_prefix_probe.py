"""One invented group of input pairs. Never open the development splits."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks import backward_decision as b
from fold_lm.v05_benchmarks import c371_route_data as wiring
from fold_lm.v05_benchmarks import c371_route_experiment as replay
from fold_lm.v05_benchmarks import prefix_probe as probe


class PrefixProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        key = dict(seed=5137, n=8, depth=2, stage="fixture", wiring_id=0, template="triple")
        graph = wiring._wiring("fixture-only-prefix", key["seed"], key["n"])
        cls.cells = tuple(probe._paired(key, graph, ("ring",), 3))

    def test_paired_rows_and_hashes(self):
        self.assertEqual(tuple(c["regime"] for c in self.cells), probe.REGIMES)
        self.assertEqual(len({c["digest"] for c in self.cells}), 3)
        ids = set()
        for cell in self.cells:
            self.assertEqual(cell["features"].shape, (6, 2, 11+len(cell["edges"])))
            self.assertEqual(cell["orders"].shape, (6, 1, 3))
            for field in ("features", "outer", "orders"):
                a = cell[field]
                self.assertFalse(a.flags.writeable)
                np.testing.assert_array_equal(a[::2], a[1::2])
            x = cell["incoming"]
            self.assertFalse(x.flags.writeable)
            self.assertLessEqual(np.abs(x).max(), .8)
            np.testing.assert_array_equal(x[::2], -x[1::2])
            for i in range(3):
                left, right = (probe.case(cell, k) for k in (2*i, 2*i+1))
                self.assertEqual(left["pair_id"], right["pair_id"])
                self.assertEqual(sorted(left["permutations"][0]), [0, 1, 2])
                ids.update((left["id"], right["id"]))
            self.assertEqual(probe._binding(cell), cell["digest"])
            for change in (dict(regime="other"), dict(edges=cell["edges"][::-1]),
                           dict(incoming=-x), dict(outer=cell["outer"]+1.)):
                self.assertNotEqual(probe._binding(dict(cell, **change)), cell["digest"])
        self.assertEqual(len(ids), 18)
        with self.assertRaises(ValueError):
            next(probe.generate("TEST"))

    def test_direct_links_and_paired_decisions(self):
        stock, relay, biased = self.cells
        spins = 2*((np.arange(8)[:, None] >> [2, 1, 0]) & 1)-1
        np.testing.assert_array_equal(stock["incoming"][::2], .7*spins.T)
        for key in ("edges", "features", "orders", "incoming"):
            np.testing.assert_array_equal(relay[key], biased[key])
        np.testing.assert_array_equal(stock["orders"], relay["orders"])
        np.testing.assert_array_equal(relay["outer"], 0.)
        features = relay["features"]
        np.testing.assert_array_equal(features[:, :, :3], 0.)
        np.testing.assert_array_equal(features[:, :, 11:21], 0.)
        np.testing.assert_array_equal(features[:, :, -5::2], 0.)
        links = features[:, :, -6::2]
        self.assertTrue(((links >= .46) & (links <= .5)).all())
        biases = (biased["outer"] @ spins)/8
        self.assertTrue(((np.abs(biases) >= .35) & (np.abs(biases) <= .65)).all())
        plan = replay.compile_plan("cutset", 8, relay["edges"])
        for i in range(6):
            start = np.array(list(map(int, f'{relay["incoming"][i].argmax():03b}')))
            end = start[relay["orders"][i, 0]]
            expected = (int(end @ [4, 2, 1]), tuple(end))
            for cell, answer in ((relay, expected), (biased, (5, (1, 0, 1)))):
                case = probe.case(cell, i)
                self.assertEqual(b.decision(replay._trajectory(case, plan)), answer)
                self.assertEqual(b.backward(case, plan)["decision"], answer)
