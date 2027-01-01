"""Invented categorical fixtures for identity-based table completion."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks.selective_identity import infer


def _cycle(n):
    # Independently shuffle state names and operation labels. Pair antipodes
    # on each axis and match the pairs without using output symbols.
    rng = np.random.default_rng(492+n)
    p, q = rng.permutation(n), rng.permutation(n)
    half = n//2
    partners = rng.permutation(half)
    hidden = (q[None, :] % half == partners[p[:, None] % half])
    full = np.argsort(p)[(p[:, None]+q[None, :]) % n]
    return full, np.where(hidden, -1, full)


def _swap_block(table, observed, first=0):
    x, y = np.flatnonzero(observed[first] < 0)
    i, j = np.flatnonzero(observed[:, x] < 0)
    twin = table.copy()
    twin[[i, j], x] = table[[j, i], x]
    twin[[i, j], y] = table[[j, i], y]
    return twin


class SelectiveIdentityTests(unittest.TestCase):
    def _assert_completion(self, observed, answer):
        self.assertIsInstance(answer, np.ndarray)
        self.assertEqual(answer.shape, observed.shape)
        self.assertEqual(answer.dtype, np.int64)
        visible = observed >= 0
        np.testing.assert_array_equal(answer[visible], observed[visible])
        for axis in (answer, answer.T):
            self.assertTrue((np.sort(axis, axis=1) == np.arange(len(axis))).all())

    def test_search_is_symmetric_in_the_choice_of_active_axis(self):
        for n in (8, 16):
            full, observed = _cycle(n)
            observed.setflags(write=False)
            for table, visible in ((full, observed), (full.T, observed.T)):
                with self.subTest(n=n, transpose=table is not full):
                    proposal, info = infer(visible)
                    self.assertTrue(info["verified"])
                    self.assertTrue(info["rules"])
                    self._assert_completion(visible, proposal)
                    np.testing.assert_array_equal(proposal, table)

    def test_fixed_column_identity_requires_matching_data(self):
        full, observed = _cycle(8)
        proposal, _ = infer(observed, mode="column")
        np.testing.assert_array_equal(proposal, full)
        # The transposed table has visible violations of column commutation.
        a = observed.T
        self.assertTrue(any(a[i, j] >= 0 and a[i, k] >= 0 and a[a[i, j], k] >= 0
                            and a[a[i, k], j] >= 0 and a[a[i, j], k] != a[a[i, k], j]
                            for i, j, k in np.ndindex((8, 8, 8))))
        rejected, _ = infer(a, mode="column")
        self.assertIsNone(rejected)

    def test_equal_visible_data_cannot_distinguish_the_latent_twin(self):
        full, observed = _cycle(16)
        twin = _swap_block(full, observed)
        self._assert_completion(observed, twin)
        self.assertEqual(int((full != twin).sum()), 4)
        alternate = np.where(observed < 0, -1, twin)
        np.testing.assert_array_equal(observed, alternate)
        first, _ = infer(observed, mode="search")
        second, _ = infer(alternate, mode="search")
        np.testing.assert_array_equal(first, full)
        np.testing.assert_array_equal(first, second)
        self.assertEqual(int((second != twin).sum()), 4)

    def test_latin_uses_first_orientation_of_each_block(self):
        _, observed = _cycle(8)
        proposal, _ = infer(observed, mode="latin")
        self._assert_completion(observed, proposal)
        for row in range(8):
            a, b = np.flatnonzero(observed[row] == -1)
            if row == np.flatnonzero(observed[:, a] == -1)[0]:
                self.assertLess(proposal[row, a], proposal[row, b])

    def test_latin_compatibility_alone_does_not_authorize_search(self):
        _, observed = _cycle(8)
        shuffled = observed[::-1]
        latin, _ = infer(shuffled, mode="latin")
        self._assert_completion(shuffled, latin)
        answer, info = infer(shuffled)
        self.assertIsNone(answer)
        self.assertFalse(info["verified"])
        self.assertEqual(info["rules"], [])
        self.assertEqual(info["ambiguous"], 4)

    def test_malformed_observations_cannot_be_filled(self):
        full, observed = _cycle(8)
        duplicate = observed.copy()
        j, k = np.flatnonzero(observed[0] >= 0)[:2]
        duplicate[0, j] = observed[0, k]
        bad_holes = observed.copy()
        bad_holes[0, j] = -1
        # Two holes per row and column, but the holes form one long cycle.
        unmatched = full.copy()
        for x in range(8):
            unmatched[x, [x, (x+1) % 8]] = -1
        for bad in (observed[:-1], observed.astype(float), np.where(observed == -1, -2, observed),
                    duplicate, bad_holes, unmatched):
            with self.subTest(shape=bad.shape, dtype=bad.dtype), self.assertRaises(ValueError):
                infer(bad)
        with self.assertRaises(ValueError):
            infer(observed, mode="unsupported")
