"""V5-B approximation checks using only invented coefficient rows."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
from itertools import combinations, product
import unittest

import numpy as np

from fold_lm.v05 import c366_positive_transfer as ring
from fold_lm.v05_benchmarks.c364_factor_graph import MOTIFS
from fold_lm.v05_benchmarks.topology_kernels import Approximation


_LINKS = ((0, 2), (1, 2), (0, 3), (1, 4), (2, 5), (0, 6), (2, 7))
_PORTS = ((6, 8), (0, 8), (3, 9), (7, 9), (1, 10), (2, 10))
# Both a two-edge tail and a single leaf. Cycle membership here is explicit.
_TRIANGLE = _LINKS + ((4, 5), (3, 6), (6, 7), (3, 4), (3, 5)) + _PORTS
_SQUARE = _LINKS + ((4, 6), (3, 6), (6, 7), (3, 5), (4, 5)) + _PORTS


def _enumerate(edges, row):
    """Sum all hidden assignments on empty, one-edge, two-edge and full graphs."""
    assignments = np.array(list(product((-1., 1.), repeat=11)))
    spins = assignments[:, (3, 4, 5, 6, 7, 8, 9, 10, 0, 1, 2)]
    fields = spins[:, :8] @ row[:8]
    hidden = {}
    for (u, v), coefficient in zip(edges, row[8:], strict=True):
        energy = coefficient * spins[:, u] * spins[:, v]
        if 3 <= u < v < 8:
            hidden[u, v] = energy
        else:
            fields += energy

    def partition(extra):
        return np.exp(fields + extra).reshape(8, 8, 32).sum(axis=2)

    empty = partition(0.)
    one = {e: partition(value) for e, value in hidden.items()}
    base = np.log(empty) + sum(np.log(z / empty) for z in one.values())
    pairs = sum(np.log(partition(hidden[i] + hidden[j]) * empty / (one[i] * one[j]))
                for i, j in combinations(hidden, 2) if set(i).intersection(j))
    return base, pairs, np.log(partition(sum(hidden.values())))


class TopologyKernelTests(unittest.TestCase):
    def setUp(self):
        self.row = np.random.default_rng(451).uniform(-.5, .5, 26)
        self.extreme = np.sign(self.row) * np.array([.6] * 8 + [.5] * 18)

    def test_ring_matches_both_c366_kernels(self):
        plan = Approximation(MOTIFS["ring_chords"])
        for row in (self.row, self.extreme, -self.extreme, np.zeros(26)):
            base, terms = plan.terms(row)
            self.assertEqual(base.shape, (8, 8))
            self.assertEqual(terms.shape, (8, 8, 2))
            np.testing.assert_array_equal(plan.isolated(row), base)
            for arm, actual in (("cluster1", base), ("cluster2", base + terms.sum(axis=2))):
                expected = ring.log_kernel(row[None], arm)[0]
                np.testing.assert_allclose(actual, expected, rtol=0, atol=2e-14)

    def test_branched_graphs_match_independent_subgraph_partitions(self):
        for edges in (_TRIANGLE, _SQUARE):
            plan = Approximation(edges)
            for row in (self.row, self.extreme):
                base, terms = plan.terms(row)
                expected, pairs, _ = _enumerate(edges, row)
                np.testing.assert_allclose(base, expected, rtol=0, atol=2e-14)
                np.testing.assert_allclose(terms[..., 0], pairs, rtol=0, atol=2e-14)

    def test_zero_fields_give_exact_signed_cycle_even_with_nonzero_branches(self):
        for edges in (_TRIANGLE, _SQUARE):
            plan = Approximation(edges)
            for sign in (-1, 1):
                row = np.zeros(26)
                row[15:20] = [.4 * sign, .3, -.37, .41, .5]
                base, terms = plan.terms(row)
                _, _, exact = _enumerate(edges, row)
                np.testing.assert_array_equal(terms[..., 0], 0.)
                self.assertTrue((sign * terms[..., 1] > 0.).all())
                np.testing.assert_allclose(base + terms[..., 1], exact, rtol=0, atol=2e-14)

    def test_triangle_loop_uses_only_cycle_edges_and_cycle_variances(self):
        plan = Approximation(_TRIANGLE)
        row = np.zeros(26)
        row[3:8] = [.34, -.42, .51, -.2, .16]
        row[15:20] = [.42, .3, -.48, .25, .5]
        expected = np.log1p(np.tanh(row[[15, 18, 19]]).prod()
                            * (1. - np.tanh(row[3:6])**2).prod())
        before = plan.terms(row)[1]
        row[6:8] = [.55, -.55]
        row[16:18] = [-.4, .29]
        after = plan.terms(row)[1]
        for terms in (before, after):
            np.testing.assert_allclose(terms[..., 1], expected, rtol=0, atol=1e-15)
        self.assertGreater(np.max(abs(before[..., 0] - after[..., 0])), 1e-4)

    def test_hidden_relabeling_and_edge_permutation_preserve_all_terms(self):
        labels = (0, 1, 2, 6, 5, 7, 4, 3, 8, 9, 10)
        order = (*range(11, -1, -1), 13, 12, 15, 14, 17, 16)
        row = np.empty(26)
        row[list(labels[:8])] = self.row[:8]
        row[8:] = self.row[8:][list(order)]
        for edges in (_TRIANGLE, _SQUARE):
            renamed = tuple(tuple(sorted(labels[v] for v in edges[i])) for i in order)
            actual = Approximation(renamed).terms(row)
            expected = Approximation(edges).terms(self.row)
            for x, y in zip(actual, expected, strict=True):
                np.testing.assert_allclose(x, y, rtol=0, atol=2e-14)

    def test_immutable_plan_and_fresh_numerical_results(self):
        edges = [list(pair) for pair in _TRIANGLE]
        plan = Approximation(edges)
        edges[0][0] = 7
        self.assertEqual(plan.edges, _TRIANGLE)
        self.assertEqual(plan.sign_bytes, 26 * 6 * 64 * 8)
        with self.assertRaises(FrozenInstanceError):
            plan.edges = _SQUARE
        row = self.row.copy()
        base, terms = plan.terms(row)
        np.testing.assert_array_equal(row, self.row)
        base[:] = terms[:] = np.nan
        for result in plan.terms(row):
            self.assertTrue(np.isfinite(result).all())

    def test_invalid_layouts_and_rows_fail_closed(self):
        with self.assertRaises(ValueError):
            Approximation(MOTIFS["ladder_diagonals"])
        plan = Approximation(_SQUARE)
        for method in (plan.isolated, plan.terms):
            for bad in (self.row[:-1], self.row[None], self.row.astype(complex),
                        self.row.astype(bool), np.zeros(34)):
                with self.assertRaises(ValueError):
                    method(bad)
            for i, value in ((0, -.601), (7, np.inf), (8, np.nan), (25, .501)):
                row = self.row.copy()
                row[i] = value
                with self.assertRaises(ValueError):
                    method(row)


if __name__ == "__main__":
    unittest.main()
