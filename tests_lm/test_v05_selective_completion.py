"""Independent checks of permutation completion on invented symbol tables."""
import itertools
import unittest

import numpy as np

from fold_lm.v05_benchmarks.selective_completion import candidates, choice, violations


def _random_tables():
    rng = np.random.default_rng(311)
    return np.array([[rng.permutation(8) for _ in range(8)] for _ in range(13)]).transpose(0, 2, 1)


def _hide(table):
    observed = table.copy()
    for x in range(8):
        observed[x, [x, (x+3) % 8]] = -1
    return observed


class SelectiveCompletionTests(unittest.TestCase):
    def test_exactly_all_permutations_consistent_with_observations(self):
        truth = _random_tables()[0]
        observed = _hide(truth)
        observed.setflags(write=False)
        tables = candidates(observed.astype(np.int8))
        self.assertEqual(tables.shape, (256, 8, 8))
        self.assertEqual(tables.dtype, np.int64)
        np.testing.assert_array_equal(tables, candidates(observed))
        self.assertEqual(len(set(t.tobytes() for t in tables)), 256)
        self.assertEqual(int((tables == truth).all(axis=(1, 2)).sum()), 1)
        known = observed >= 0
        self.assertTrue((tables[:, known] == observed[known]).all())
        self.assertTrue((np.sort(tables, axis=1) == np.arange(8)[:, None]).all())
        for j in range(8):
            top, bottom = np.flatnonzero(~known[:, j])
            bit = (np.arange(256) >> (7-j)) & 1
            np.testing.assert_array_equal(tables[:, top, j] > tables[:, bottom, j], bit)

    def test_symbol_laws_and_scalar_reference(self):
        rng = np.random.default_rng(17)
        shifts = np.bitwise_xor.outer(np.arange(8), rng.permutation(8))
        relabel = rng.permutation(8)
        relabeled = relabel[shifts[np.argsort(relabel)]]
        constant_ops = np.tile(np.arange(8)[:, None], (1, 8))
        tables = np.concatenate(([relabeled, constant_ops], _random_tables()))
        latin, commute = violations(tables)
        self.assertEqual(latin[:2].tolist(), [0, 56])
        self.assertEqual(commute[:2].tolist(), [0, 0])
        for i, t in enumerate(tables):
            duplicates = sum(8-len(set(row)) for row in t)
            disagreements = sum(int(t[t[x, j], k] != t[t[x, k], j])
                                for x in range(8) for j, k in itertools.combinations(range(8), 2))
            self.assertEqual(duplicates, latin[i])
            self.assertEqual(disagreements, commute[i])

    def test_structural_priority_and_ties(self):
        tables = candidates(_hide(_random_tables()[4]))
        loss = np.zeros(len(tables), dtype=np.int64)
        scores = np.zeros((8, 8, 8))
        x, y = np.indices((8, 8))
        scores[x, y, tables[211]] = 7.
        self.assertEqual(choice(tables, loss, scores), 211)
        self.assertEqual(choice(tables, loss), 0)
        loss[:] = 1
        loss[[17, 61]] = 0
        expected = max((17, 61), key=lambda i: sum(scores[a, b, tables[i, a, b]]
                                                    for a in range(8) for b in range(8)))
        self.assertEqual(choice(tables, loss, scores), expected)
        self.assertEqual(choice(tables, loss, scores*0), 17)
        self.assertEqual(choice(tables, loss), 17)

    def test_input_contract(self):
        table = _random_tables()[2]
        observed = _hide(table)
        duplicate = observed.copy()
        duplicate[2, 0] = duplicate[1, 0]
        wrong_rows = observed.copy()
        wrong_rows[[0, 1], 0] = wrong_rows[[1, 0], 0]
        for bad in (observed.astype(float), observed[:-1], table, observed-1, wrong_rows, duplicate):
            with self.assertRaises(ValueError):
                candidates(bad)
        for bad in ([observed], table, np.zeros((0, 8, 8)), np.zeros((1, 8, 8), dtype=int)):
            with self.assertRaises(ValueError):
                violations(bad)
        for loss, scores in (([0., 1.], None), ([1], None), ([0, -1], None),
                             ([0, 1], np.full((8, 8, 8), np.nan)), ([0, 1], np.zeros((8, 8)))):
            with self.assertRaises(ValueError):
                choice([table, table], loss, scores)
