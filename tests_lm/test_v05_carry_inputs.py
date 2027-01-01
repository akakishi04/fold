"""Invented C367 coordinates, independent of all carry study populations."""
import unittest
from itertools import permutations

import numpy as np

from fold_lm.v05_benchmarks import carry_inputs as data
from fold_lm.v05_benchmarks import c371_route_experiment as replay


def _fixture(n=8, depth=4, family="ring_chord", paired=True):
    key = dict(seed=27, stage="invented" if paired else "FIT", n=n, wiring_id=1, depth=depth,
               family=family, template="pair_cycle")
    layout = data._wiring(key["seed"], key["stage"], n, 1)
    return list(data._cells(key, layout[family], 5, paired))


class CarryInputTests(unittest.TestCase):
    def test_edges_couplings_and_ports(self):
        for n in (8, 12, 16):
            for family in ("ring", "triangle_tail", "ring_chord"):
                c, _ = _fixture(n=n, family=family)
                k, x, edges = n+3, c["features"], c["edges"]
                plan = replay.compile_plan("cutset", n, edges)
                self.assertEqual(x.shape, (10, 4, plan.width))
                counts = np.bincount([u for u, _ in edges[2:n+2]])
                self.assertEqual(len(counts), 3)
                self.assertLessEqual(np.ptp(counts), 1)
                self.assertEqual(edges[-6:], ((0, k), (1, k), (1, k+1), (2, k+1), (0, k+2), (2, k+2)))
                self.assertFalse(x[:, :, :k].any())
                self.assertTrue((np.abs(x[:, :, k:k+2]) <= .25).all())
                self.assertTrue((np.abs(x[:, :, k+2:-6]) <= .45).all())
                main = np.abs(x[:, :, [-6, -4, -1]])
                self.assertTrue(((main >= .46) & (main <= .50)).all())
                self.assertTrue((np.abs(x[:, :, [-5, -3, -2]]) <= .18).all())
                allowed = set(permutations(range(3)))
                self.assertTrue(all(tuple(p) in allowed for p in c["orders"].reshape(-1, 3)))

    def test_matched_intervention_and_ids(self):
        for depth in (2, 4, 8, 16):
            a, b = _fixture(depth=depth)
            self.assertEqual((a["regime"], b["regime"]), ("carry", "reset"))
            self.assertEqual(a["edges"], b["edges"])
            for key in ("incoming", "orders", "outer"):
                np.testing.assert_array_equal(a[key], b[key])
            for c in (a, b):
                for key in ("features", "incoming", "orders", "outer"):
                    self.assertFalse(c[key].flags.writeable)
                    sign = -1 if key == "incoming" else 1
                    np.testing.assert_array_equal(c[key][::2], sign*c[key][1::2])
                np.testing.assert_array_equal(c["outer"], c["outer"][:, ::-1])
                np.testing.assert_array_equal(c["incoming"], -c["incoming"][:, ::-1])
                self.assertLessEqual(np.abs(c["incoming"]).max(), .75)
                self.assertNotEqual(c["digest"], data._binding(dict(c, regime="other")))
                rows = [data.case(c, i) for i in range(10)]
                self.assertEqual(len({r["pair_id"] for r in rows}), 5)
                self.assertEqual(len({r["id"] for r in rows}), 10)
                self.assertEqual(rows[0]["pair_id"], rows[1]["pair_id"])
            self.assertNotEqual(data.case(a, 0)["pair_id"], data.case(b, 0)["pair_id"])
            expected = a["features"].copy()
            expected[:, depth//2-1, -6:] = 0.
            field = b["features"][:, depth//2, :3]
            self.assertTrue(((np.abs(field) >= .35) & (np.abs(field) <= .55)).all())
            expected[:, depth//2, :3] = field
            np.testing.assert_array_equal(expected, b["features"])

    def test_exact_reset_and_sign_symmetry(self):
        for c in _fixture():
            plan = replay.compile_plan("cutset", c["n"], c["edges"])
            for i in range(0, 10, 2):
                x, y = (replay._trajectory(data.case(c, j), plan) for j in (i, i+1))
                expected = x["marginal"] if c["regime"] == "reset" else 1.-np.array(x["marginal"])
                np.testing.assert_allclose(y["marginal"], expected, atol=1.e-12, rtol=0.)
                if c["regime"] == "reset":
                    self.assertLess(np.ptp(x["outputs"][1]), 1.e-12)
                    self.assertEqual(x["action"], y["action"])
                else:
                    self.assertEqual(x["action"]+y["action"], 7)

    def test_independent_training_and_guard(self):
        first, = _fixture(depth=1, family="ring", paired=False)
        second, = _fixture(depth=1, family="triangle_tail", paired=False)
        again, = _fixture(depth=1, family="ring", paired=False)
        self.assertEqual(first["orders"].shape, (5, 0, 3))
        self.assertEqual(len({data.case(first, i)["pair_id"] for i in range(5)}), 5)
        self.assertEqual(first["digest"], again["digest"])
        self.assertFalse(np.array_equal(first["incoming"], second["incoming"]))
        with self.assertRaises(ValueError):
            next(data.generate(27, "DEV"))
        with self.assertRaises(ValueError):
            next(data.generate(data.SEEDS[0], "TEST"))
