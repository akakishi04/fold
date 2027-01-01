"""Synthetic response scoring, independent scalar check and matched inputs."""
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import carry_operator as op
from tools import response_development as dev


class ResponseDevelopmentTests(unittest.TestCase):
    def test_scale_direction_and_threshold(self):
        v = np.ones((2, 11))
        v[0, :2] = [1.e-8, 1.e-9]
        r = dev._score(v*np.array([[2.], [-1.]]), v)
        self.assertAlmostEqual(r["direction_sum"], 1.)
        self.assertAlmostEqual(r["relative_sum"], 3.)
        self.assertAlmostEqual(r["log_gain_sum"], np.log(2.))
        self.assertEqual([r[k] for k in ("flip_count", "pairs_wrong", "resolved", "eligible")],
                         [11, 1, 11, 21])
        with self.assertRaises(ValueError):
            dev._score(np.zeros_like(v), v)

    def test_matched_generation_and_scoring(self):
        with patch.object(dev, "SEEDS", (41,)), patch.object(dev, "PAIRS", 3):
            stream = dev.generate(41)
            ordinary, strong = next(stream), next(stream)
        n = ordinary["n"]
        for k in ("orders", "outer", "incoming"):
            np.testing.assert_array_equal(ordinary[k], strong[k])
        a, b = ordinary["features"], strong["features"]
        np.testing.assert_array_equal(a[:, :, :n+5], b[:, :, :n+5])
        np.testing.assert_array_equal(a[:, :, -6:], b[:, :, -6:])
        self.assertGreaterEqual(np.abs(b[:, :, n+5:-6]).min(), .32)
        self.assertLessEqual(np.abs(b[:, :, n+5:-6]).max(), .5)
        self.assertNotEqual(ordinary["digest"], strong["digest"])
        for c in (ordinary, strong):
            result = dev.measure(c, dict(learned=op.FIXED, paths=op.FIXED, shuffled=(0.,)*9))
            self.assertEqual(result["scores"]["paths"], result["scores"]["learned"])
            self.assertEqual(result["scores"]["bare"], result["scores"]["shuffled"])
            self.assertLess(result["scores"]["reduced"]["relative_sum"], 1.e-12)
            self.assertLess(max(result["checks"].values()), 1.e-12)
