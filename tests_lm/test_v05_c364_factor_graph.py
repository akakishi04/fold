"""Independent numeric checks for C364 using invented fixture inputs only."""
from __future__ import annotations

import itertools
import math
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c364_factor_graph as m


class C364FactorGraphTests(unittest.TestCase):
    def features(self, motif, count=3):
        return m.generate_features("invented-factor-core-fixture", 1729, count, motif)

    def test_motifs_are_connected_loopy_and_have_complete_equal_size_interfaces(self):
        for motif, edges in m.MOTIFS.items():
            with self.subTest(motif=motif):
                self.assertEqual(len(edges), m.EDGE_COUNT)
                self.assertEqual(len(set(frozenset(edge) for edge in edges)), len(edges))
                self.assertTrue(all(len(set(edge)) == 2 and set(edge) & set(m.INTERNAL)
                                    for edge in edges))
                seen = {0}
                while True:
                    expanded = seen | {v for edge in edges if set(edge) & seen for v in edge}
                    if expanded == seen:
                        break
                    seen = expanded
                self.assertEqual(seen, set(m.INTERNAL + m.BOUNDARY))
                self.assertGreater(len(edges), len(seen) - 1)
                factors = m.factors_from_features(motif, self.features(motif))
                self.assertEqual(len(factors), len(m.INTERNAL) + len(edges) + 1)
                self.assertEqual(factors[-1].scope, m.INCOMING_SCOPE)
                self.assertEqual(factors[-1].log_values.shape, (3, 2, 2, 2))
                summary = m.schedule_summary(motif)
                self.assertEqual(set(summary["elimination_order"]), set(m.INTERNAL))
                self.assertLess(summary["max_joint_entries"], 2 ** 11)

    def test_analytic_elimination_preserves_boundary_and_external_factor_normalizer(self):
        factors = (
            m.LogFactor((10, 4), np.log(np.array([[[1., 2.], [3., 1.]]]))),
            m.LogFactor((4, 21), np.log(np.array([[[2., 1.], [1., 4.]]]))),
        )
        actual = m.eliminate_log_factors((4,), (10, 21), factors)
        expected = np.array([[4., 9., 7., 7.]])
        np.testing.assert_allclose(np.exp(actual), expected, rtol=2e-15, atol=0)
        self.assertAlmostEqual(float(np.logaddexp.reduce(actual[0])), math.log(27.))
        exterior = np.array([[2., 1., 1., 3.]])
        whole = np.exp(actual) * exterior
        self.assertAlmostEqual(float(whole.sum()), 45.)
        self.assertAlmostEqual(float(whole[0, :2].sum() / whole.sum()), 17. / 45.)

    def test_exact_batch_elimination_matches_independent_exhaustive_oracle(self):
        for motif in m.MOTIFS:
            with self.subTest(motif=motif):
                features = self.features(motif)
                actual = m.exact_log_boundary(motif, features)
                expected = m.brute_log_boundary(motif, features)
                self.assertEqual(actual.shape, (3, 8))
                np.testing.assert_allclose(actual, expected, rtol=0, atol=2e-13)
                expanded = m.eliminate_log_factors(
                    m.INTERNAL, m.BOUNDARY, m.factors_from_features(motif, features))
                np.testing.assert_array_equal(actual, expanded)

    def test_uniform_input_keeps_exact_unnormalized_scale_and_all_assignments(self):
        for motif in m.MOTIFS:
            with self.subTest(motif=motif):
                output = m.exact_log_boundary(motif, np.zeros((2, m.FEATURE_DIM)))
                np.testing.assert_allclose(output, 8 * math.log(2.), rtol=0, atol=3e-15)
                log_q, scale = m.normalize_log_boundary(output)
                np.testing.assert_allclose(np.exp(log_q), 1. / 8, rtol=0, atol=5e-16)
                np.testing.assert_allclose(scale, 11 * math.log(2.), rtol=0, atol=5e-15)
                np.testing.assert_allclose(log_q + scale[:, None], output, rtol=0, atol=1e-15)

    def test_incoming_factor_keeps_absolute_scale_including_large_constant_shifts(self):
        for motif in m.MOTIFS:
            with self.subTest(motif=motif):
                features = self.features(motif)
                shifts = np.array([-1000., 0.25, 1000.])
                changed = features.copy()
                changed[:, m.INCOMING_SLICE] += shifts[:, None]
                original = m.exact_log_boundary(motif, features)
                shifted = m.exact_log_boundary(motif, changed)
                np.testing.assert_allclose(shifted, original + shifts[:, None], rtol=0, atol=5e-13)
                old_q, old_scale = m.normalize_log_boundary(original)
                new_q, new_scale = m.normalize_log_boundary(shifted)
                np.testing.assert_allclose(new_q, old_q, rtol=0, atol=5e-13)
                np.testing.assert_allclose(new_scale, old_scale + shifts, rtol=0, atol=5e-13)

    def test_chain_uses_previous_unnormalized_output_and_propagates_its_scale(self):
        motif = next(iter(m.MOTIFS))
        first = self.features(motif, 1)
        second = m.generate_features("invented-next-block", 1729, 1, motif)
        prior = m.exact_log_boundary(motif, first)
        second[:, m.INCOMING_SLICE] = prior
        chained = m.exact_log_boundary(motif, second)
        second[:, m.INCOMING_SLICE] += 3.75
        changed = m.exact_log_boundary(motif, second)
        np.testing.assert_allclose(changed, chained + 3.75, rtol=0, atol=1e-14)

    def test_variable_renaming_scope_axis_order_factor_order_and_port_order(self):
        rename = {old: 101 - 7 * old for old in m.INTERNAL + m.BOUNDARY}
        for motif in m.MOTIFS:
            with self.subTest(motif=motif):
                features = self.features(motif, 2)
                original = m.exact_log_boundary(motif, features)
                transformed = []
                for factor in m.factors_from_features(motif, features):
                    scope = tuple(rename[v] for v in reversed(factor.scope))
                    axes = (0,) + tuple(range(len(factor.scope), 0, -1))
                    transformed.append(m.LogFactor(scope, factor.log_values.transpose(axes)))
                for permutation in itertools.permutations(range(3)):
                    ports = tuple(rename[m.BOUNDARY[index]] for index in permutation)
                    actual = m.eliminate_log_factors(
                        tuple(rename[v] for v in reversed(m.INTERNAL)), ports,
                        tuple(reversed(transformed)))
                    expected = m.permute_boundary_table(original, permutation)
                    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-14)

    def test_split_rng_is_independent_reproducible_prefix_consistent_and_local(self):
        motif = next(iter(m.MOTIFS))
        before = np.random.get_state()
        left = self.features(motif, 5)
        right = self.features(motif, 5)
        prefix = self.features(motif, 2)
        other_split = m.generate_features("invented-independent-fixture", 1729, 5, motif)
        other_seed = m.generate_features("invented-factor-core-fixture", 1730, 5, motif)
        after = np.random.get_state()
        np.testing.assert_array_equal(left, right)
        np.testing.assert_array_equal(prefix, left[:2])
        self.assertFalse(np.array_equal(left, other_split))
        self.assertFalse(np.array_equal(left, other_seed))
        self.assertEqual(before[0], after[0])
        np.testing.assert_array_equal(before[1], after[1])
        self.assertEqual(before[2:], after[2:])
        self.assertEqual(left.dtype, np.float64)
        for segment, limit in ((m.UNARY_SLICE, .6), (m.COUPLING_SLICE, .5),
                               (m.INCOMING_SLICE, .8)):
            self.assertTrue((np.abs(left[:, segment]) <= limit).all())

    def test_missing_shape_nonfinite_and_nonreal_input_rejected(self):
        motif = next(iter(m.MOTIFS))
        valid = self.features(motif, 2)
        cases = (valid[:, :-1], valid[0], valid[:, :, None],
                 np.full_like(valid, np.nan), np.full_like(valid, np.inf),
                 np.full_like(valid, -np.inf), valid.astype(complex),
                 np.full(valid.shape, "0.5"), np.ones(valid.shape, dtype=bool))
        for values in cases:
            with self.subTest(shape=values.shape, dtype=values.dtype):
                with self.assertRaises(ValueError):
                    m.exact_log_boundary(motif, values)
                with self.assertRaises(ValueError):
                    m.brute_log_boundary(motif, values)
        for motif_bad in ("missing", 2, None):
            with self.assertRaises(ValueError):
                m.exact_log_boundary(motif_bad, valid)

    def test_incomplete_boundary_external_factor_and_invalid_generic_contract_rejected(self):
        good = m.LogFactor((0, 1), np.zeros((1, 2, 2)))
        cases = (
            ((0,), (), (good,)),
            ((0,), (1, 2), (good,)),
            ((0, 2), (1,), (good,)),
            ((0,), (0, 1), (good,)),
            ((0,), (1,), (good, m.LogFactor((1,), np.zeros((1, 2))))),
            ((0,), (1,), (m.LogFactor((0, 0, 1), np.zeros((1, 2, 2, 2))),)),
            ((0,), (1,), (m.LogFactor((0, 1), np.zeros((1, 4))),)),
            ((0,), (1,), (good, m.LogFactor((0,), np.zeros((2, 2))))),
            ((0,), (1,), (m.LogFactor((0, 1), np.full((1, 2, 2), np.nan)),)),
            ((0,), (1,), ()),
        )
        for internal, boundary, factors in cases:
            with self.subTest(internal=internal, boundary=boundary):
                with self.assertRaises(ValueError):
                    m.eliminate_log_factors(internal, boundary, factors)

    def test_empty_batch_and_scalar_boundary_are_supported(self):
        motif = next(iter(m.MOTIFS))
        empty = m.generate_features("invented-empty-fixture", 11, 0, motif)
        output = m.exact_log_boundary(motif, empty)
        self.assertEqual(output.shape, (0, 8))
        self.assertEqual(m.permute_boundary_table(output, (2, 1, 0)).shape, (0, 8))
        q, scale = m.normalize_log_boundary(output)
        self.assertEqual((q.shape, scale.shape), ((0, 8), (0,)))
        scalar = m.eliminate_log_factors((0,), (), (m.LogFactor((0,), np.zeros((1, 2))),))
        np.testing.assert_allclose(scalar, [[math.log(2.)]], rtol=0, atol=0)

    def test_invalid_generators_and_port_permutations_rejected(self):
        motif = next(iter(m.MOTIFS))
        for split, seed, count in (("", 1, 1), (" padded", 1, 1), (None, 1, 1),
                                   ("invented", True, 1), ("invented", 1.5, 1),
                                   ("invented", 1, -1), ("invented", 1, True)):
            with self.assertRaises(ValueError):
                m.generate_features(split, seed, count, motif)
        for permutation in ((0, 0, 2), (0, 1), (0, 1, 3), (True, 0, 2)):
            with self.assertRaises(ValueError):
                m.permute_boundary_table(np.zeros((1, 8)), permutation)


if __name__ == "__main__":
    unittest.main()
