"""Synthetic tests of counterfactuals, including restorations with no effect."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks import check_worlds, unseen_inputs as data, unseen_symbol_inputs as symbol


def fixture(flipped):
    # All hidden cells have one of two original symbols. Arrange that both
    # are selected (to expose every restoration) or neither is selected.
    labels = data.rng(73, 0, "ring", "symbol-v1/labels").choice(32, 8, replace=False)
    pair = labels[:2] if flipped else np.setdiff1d(np.arange(32), labels)[:2]
    code = np.empty(32, dtype=np.int64)
    code[[0, 16]] = pair
    code[np.setdiff1d(np.arange(32), [0, 16])] = np.setdiff1d(np.arange(32), pair)
    i, j = np.indices((32, 32))
    base = code[(i-j) % 32]
    blocks = np.array([[(r, c) for r in (k, k+16) for c in (k, k+16)] for k in range(16)])
    return base, blocks


class CheckWorldTests(unittest.TestCase):
    def test_nested_reversions_and_thinning(self):
        base, blocks = fixture(True)
        shared = dict(symbol.worlds(73, 0, "ring", base, blocks))["symbol"]
        cases = dict(check_worlds.stress(73, 0, "ring", base, blocks))
        self.assertEqual(tuple(cases), ("drop1", "drop2", "drop3", "thin"))
        previous = set()
        for name, size in zip(cases, (4, 8, 12, 8), strict=True):
            truth = cases[name]
            actual = set(zip(*np.where(truth != shared)))
            self.assertEqual(len(actual), size)
            self.assertTrue(all(truth[p] == base[p] for p in actual))
            if name != "thin":
                self.assertTrue(previous < actual)
                self.assertTrue(all(sum(tuple(p) in actual for p in b) in (0, 4) for b in blocks))
                previous = actual
            else:
                draw = data.rng(73, 0, "ring", "check-v1/cells").permutation(16)
                self.assertEqual(actual, set(map(tuple, blocks[12:].reshape(16, 2)[draw[:8]])))

    def test_same_facts_and_owned_outputs(self):
        for repeat, family, observed, base, blocks in data.generate(73):
            args = (73, repeat, family, base, blocks)
            shared = dict(symbol.worlds(*args))["symbol"]
            cases = dict(check_worlds.stress(*args))
            known = observed >= 0
            known[tuple(blocks[:12].reshape(-1, 2).T)] = True
            for name, truth in check_worlds.stress(*args):
                self.assertFalse(np.shares_memory(base, truth))
                np.testing.assert_array_equal(cases[name], truth)
                np.testing.assert_array_equal(truth[known], shared[known])
                self.assertTrue(((truth == base) | (truth == shared)).all())
            cases["drop1"].fill(-1)
            self.assertTrue(all((x >= 0).all() for k, x in cases.items() if k != "drop1"))

    def test_no_conditioning_on_actual_change(self):
        base, blocks = fixture(False)
        for _, truth in check_worlds.stress(73, 0, "ring", base, blocks):
            np.testing.assert_array_equal(truth, base)
