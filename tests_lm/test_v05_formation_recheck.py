"""Synthetic provisional decisions and one direct response."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks.formation_recheck import revise, select


class RecheckTests(unittest.TestCase):
    def setUp(self):
        self.bits = np.zeros(16, dtype=np.int64)
        self.bits[[1, 6, 9]] = 1
        self.symbols = np.arange(16, dtype=np.int64) % 8
        self.order = np.arange(15, -1, -1, dtype=np.int64)

    def test_targets_first_flip_or_uniform_fallback(self):
        self.assertEqual(select(self.bits, self.order), (15, 9))
        self.assertEqual(select(self.bits, self.order[::-1]), (0, 1))
        self.assertEqual(select(self.bits*0, self.order), (15, 15))
        self.assertEqual(select(self.bits*0+1, self.order), (15, 15))

    def test_only_disproved_flips_propagate(self):
        for idx in range(16):
            for observed in (0, 1):
                for scope in ("all", "symbol"):
                    expected = self.bits.copy()
                    if idx in (1, 6, 9) and not observed:
                        for j in (1, 6, 9):
                            if scope == "all" or j % 8 == idx % 8:
                                expected[j] = 0
                    expected[idx] = observed
                    actual = revise(self.bits, self.symbols, idx, observed, scope)
                    self.assertFalse(np.shares_memory(actual, self.bits))
                    self.assertEqual(actual.dtype, np.int64)
                    np.testing.assert_array_equal(actual, expected)
        np.testing.assert_array_equal(np.flatnonzero(self.bits), [1, 6, 9])

    def test_bad_inputs(self):
        for bits in (self.bits+1, self.bits-1, self.bits.astype(float), self.bits[:15]):
            with self.assertRaises(ValueError):
                select(bits, self.order)
            with self.assertRaises(ValueError):
                revise(bits, self.symbols, 0, 1, "all")
        for order in (self.order*0, self.order+1, self.order.astype(np.int32)):
            with self.assertRaises(ValueError):
                select(self.bits, order)
        for idx, obs, scope in ((-1, 0, "all"), (16, 0, "all"), (True, 0, "all"),
                                (0, False, "all"), (0, 2, "symbol"), (0, 1, "unknown")):
            with self.assertRaises(ValueError):
                revise(self.bits, self.symbols, idx, obs, scope)
        with self.assertRaises(ValueError):
            revise(self.bits, self.symbols+32, 1, 0, "symbol")
