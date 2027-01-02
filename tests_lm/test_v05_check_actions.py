"""Synthetic observation actions with direct evidence excluded from reward."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks.check_actions import apply, choose, legal, targets


class CheckActionTests(unittest.TestCase):
    def setUp(self):
        self.bits = np.zeros(16, dtype=np.int64)
        self.bits[[0, 3, 4, 7, 8, 15]] = 1
        self.symbols = np.arange(16, dtype=np.int64) % 4
        self.order = np.arange(15, -1, -1, dtype=np.int64)

    def test_legal_cost_and_tie_order(self):
        expected = [0, 1, 4, 5, 8, 9, 16, 17, 20, 21, 24, 25, 32]
        self.assertEqual(legal(self.bits).dtype, np.bool_)
        np.testing.assert_array_equal(np.flatnonzero(legal(self.bits)), expected)
        values = np.zeros((16, 2), dtype=np.float32)
        values[14] = 100  # Legal check selection ignores unmodified cells.
        self.assertEqual(choose(self.bits, self.order, values, 0), 0)
        values[15, 1] = values[0, 0] = 1
        self.assertEqual(choose(self.bits, self.order, values, .5), 32)
        self.assertEqual(choose(self.bits, self.order[::-1], values, .5), 1)
        values[15, 0] = 1
        self.assertEqual(choose(self.bits, self.order, values, .5), 16)
        self.assertEqual(choose(self.bits, self.order, values, 1), 0)
        self.assertEqual(choose(self.bits*0, self.order, values, 0), 0)
        self.assertEqual(choose(self.bits, self.order, -values, .5), 0)

    def test_response_and_indirect_oracle(self):
        rng = np.random.default_rng(17)
        for _ in range(8):
            bits = rng.integers(2, size=16, dtype=np.int64)
            labels = rng.integers(2, size=16, dtype=np.int64)
            symbols = self.symbols.copy()
            original = [a.copy() for a in (bits, labels, symbols)]
            y = targets(bits, symbols, labels)
            self.assertEqual(y.dtype, np.float32)
            self.assertEqual(y.shape, (16, 2))
            for action in range(33):
                if action == 0:
                    result = apply(bits, symbols, 0, None)
                    np.testing.assert_array_equal(result, bits)
                    self.assertFalse(np.shares_memory(bits, result))
                    continue
                scope, idx = divmod(action-1, 16)
                expected = bits.copy()
                if bits[idx] and not labels[idx]:
                    for j in range(16):
                        if not scope or symbols[j] == symbols[idx]:
                            expected[j] = 0
                expected[idx] = labels[idx]
                result = apply(bits, symbols, action, int(labels[idx]))
                np.testing.assert_array_equal(result, expected)
                self.assertFalse(np.shares_memory(bits, result))
                other = np.arange(16) != idx
                gain = (expected[other] == labels[other]).sum()-(bits[other] == labels[other]).sum()
                self.assertEqual(y[idx, scope], gain)
            for a, b in zip(original, (bits, labels, symbols), strict=True):
                np.testing.assert_array_equal(a, b)

    def test_observation_alone_never_earns_gain(self):
        single = np.eye(16, dtype=np.int64)[0]
        labels = np.zeros_like(single)
        self.assertFalse(targets(single, self.symbols, labels).any())
        self.assertEqual(apply(single, self.symbols, 2, 1)[1], 1)
        y = targets(self.bits, self.symbols, 1-single)
        self.assertEqual(tuple(y[0]), (-5, -2))

    def test_malformed_inputs(self):
        values = np.zeros((16, 2))
        for cost in (-1, np.nan, np.inf, True):
            with self.assertRaises(ValueError):
                choose(self.bits, self.order, values, cost)
        for v in (values[1:], values.astype(int), np.full_like(values, np.nan)):
            with self.assertRaises(ValueError):
                choose(self.bits, self.order, v, 0)
        with self.assertRaises(ValueError):
            choose(self.bits, self.order*0, values, 0)
        for action, answer in ((-1, 0), (33, 0), (True, 0), (0, 1), (8, None), (32, 2)):
            with self.assertRaises(ValueError):
                apply(self.bits, self.symbols, action, answer)
        with self.assertRaises(ValueError):
            targets(self.bits, self.symbols, self.bits+1)
        with self.assertRaises(ValueError):
            legal(self.bits.astype(float))
