"""Fresh synthetic examples for the V5-B development operator."""
from itertools import combinations, product
from math import prod, tanh
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import c367_scale_kernels as prior
from fold_lm.v05_benchmarks import c368_product_kernels as frozen
from fold_lm.v05_benchmarks import formation_terms as formation


def _edges(n, shape):
    inputs = [(0, 1), (1, 2)] + [((i * i + i // 2) % 3, i) for i in range(3, n + 3)]
    bonds = [(i, i + 1) for i in range(3, n + 2)]
    if shape in ("ring", "chord"):
        bonds.append((3, n + 2))
    if shape in ("tail", "chord"):
        bonds.append((3, 5))
    sources = (4, n + 2, 0, 5, 3, 4)
    return tuple(inputs + sorted(bonds) + [(u, n + 3 + i // 2) for i, u in enumerate(sources)])


def _row(n, edges):
    return .496 * np.sin(2.7431 * np.arange(n + 3 + len(edges)) + .71)


def _brute_design(n, edges, row):
    """Enumerate edge subsets and scalar boundary assignments independently."""
    hidden = range(3, n + 3)
    links = dict(zip(edges, row[n + 3:], strict=True))
    bonds = [pair for pair in edges if all(v in hidden for v in pair)]
    occurrences = []
    for triple in combinations(bonds, 3):
        ends = sum(triple, ())
        degree = {v: ends.count(v) for v in set(ends)}
        signature = tuple(sorted(degree.values()))
        if signature == (1, 1, 2, 2):
            offset, degree_of_squared = 0, 2
        elif signature == (1, 1, 1, 3):
            offset, degree_of_squared = 3, 3
        elif signature == (2, 2, 2):
            offset, degree_of_squared = 5, 2
        else:
            continue
        odd = [v for v, d in degree.items() if d % 2]
        squared = [v for v, d in degree.items() if d == degree_of_squared]
        occurrences.append((offset, prod(tanh(links[e]) for e in triple), odd, squared))

    result = np.zeros((8, 8, 9))
    ports = list(product((-1., 1.), repeat=3))
    for out, y in enumerate(ports):
        for source, x in enumerate(ports):
            spins = dict(enumerate(x))
            spins.update(enumerate(y, n + 3))
            mean = {}
            for v in hidden:
                field = row[v] + sum(spin * links.get(tuple(sorted((v, u))), 0.)
                                     for u, spin in spins.items())
                mean[v] = tanh(field)
            for offset, strength, odd, squared in occurrences:
                common = strength * prod(mean[v] for v in odd)
                for k in range(len(squared) + 1):
                    for selected in combinations(squared, k):
                        result[out, source, offset + k] += common * prod(mean[v]**2 for v in selected)
    return result


class FormationTermsTests(unittest.TestCase):
    def test_all_columns_against_scalar_subset_enumeration(self):
        self.assertEqual(formation.TERM_NAMES, (
            "path_e0", "path_e1", "path_e2", "star_e0", "star_e1",
            "triangle_e0", "triangle_e1", "triangle_e2", "triangle_e3"))
        for shape in ("ring", "tail", "chord"):
            edges = _edges(8, shape)
            row = _row(8, edges)
            plan = formation.compile_formation(8, edges, (2, 4, 8), (-.4, .6, .7))
            base, design = plan.design(row)
            self.assertEqual(design.shape, (8, 8, 9))
            self.assertEqual(base.shape, (8, 8))
            expected = _brute_design(8, edges, row)
            np.testing.assert_allclose(design, expected, atol=1e-15, rtol=0.)
            if shape == "ring":
                np.testing.assert_array_equal(design[:, :, 3:], 0.)
            else:
                self.assertTrue(np.all(np.max(np.abs(expected), axis=(0, 1)) > 1.e-9))
            product_plan = frozen.compile_plan("product", 8, edges)
            for col in range(8):
                q = np.full(8, -1.e5)
                q[col] = 0.
                np.testing.assert_allclose(base[:, col], product_plan.apply(row, q),
                                           atol=2e-14, rtol=0.)

    def test_empty_support_is_the_original_product_all_sizes_and_new_incoming(self):
        for n, shape in product((8, 12, 16, 24), ("ring", "tail", "chord")):
            edges = _edges(n, shape)
            prior_plan = frozen.compile_plan("product", n, edges)
            plan = formation.compile_formation(n, edges, (), ())
            self.assertIs(type(plan).apply, prior._Plan.apply)
            q = np.linspace(-.93, .57, 8)
            row = _row(n, edges)
            for factor in (1., -.67, .21, -.93):
                actual = plan.apply(factor * row, q)
                np.testing.assert_array_equal(actual, prior_plan.apply(factor * row, q))
                q = actual[::-1]
            np.testing.assert_array_equal(plan.log_kernel(row), plan.design(row)[0])

    def test_active_terms_alone_reproduce_dense_linear_combination_and_shift(self):
        edges = _edges(12, "chord")
        row, incoming = _row(12, edges), np.linspace(-1.25, .51, 8)
        row.flags.writeable = incoming.flags.writeable = False
        base, design = formation.compile_formation(12, edges, (), ()).design(row)
        for terms in ((), *((i,) for i in range(9)), (1, 3, 6), tuple(range(9))):
            weights = tuple((i + 1) * (-.9)**i for i in terms)
            plan = formation.compile_formation(12, edges, terms, weights)
            expected = base + design[:, :, terms] @ np.array(weights)
            np.testing.assert_allclose(plan.log_kernel(row), expected, rtol=0, atol=2e-14)
            np.testing.assert_array_equal(plan.design(row)[1], design)
            predicted = np.logaddexp.reduce(expected + incoming, axis=1)
            original, evaluated = formation._columns, []

            def trace(*args):
                for index, value in original(*args):
                    evaluated.append(index)
                    yield index, value

            with patch.object(formation, "_columns", trace), \
                    patch.object(type(plan), "design", side_effect=AssertionError):
                np.testing.assert_allclose(plan.apply(row, incoming), predicted,
                                           atol=3e-14, rtol=0)
            self.assertEqual(tuple(evaluated), terms)
            np.testing.assert_allclose(plan.apply(row, incoming + 1400.), predicted + 1400.,
                                       atol=5.e-13, rtol=0)

    def test_extreme_allowed_weights_and_fields_and_missing_shapes(self):
        for shape, sign in product(("ring", "tail", "chord"), (-1., 1.)):
            edges = _edges(24, shape)
            row = np.array([.6] * 27 + [.5] * len(edges))
            terms = tuple(range(9))
            weights = (sign * 8.,) * 9
            plan = formation.compile_formation(24, edges, terms, weights)
            base, design = plan.design(row)
            expected = base + design @ weights
            np.testing.assert_allclose(plan.log_kernel(row), expected, rtol=0., atol=1e-13)
            q = np.linspace(-1800., 0., 8)
            np.testing.assert_allclose(plan.apply(row, q), np.logaddexp.reduce(expected + q, axis=1),
                                       rtol=0, atol=1.e-13)
            if shape == "ring":
                absent = formation.compile_formation(24, edges, (3, 5), (.67, .92))
                np.testing.assert_array_equal(absent.log_kernel(row), base)

    def test_payload_and_results_are_independent_of_prior_calls(self):
        edges = _edges(8, "chord")
        plan = formation.compile_formation(np.int64(8), edges, (np.int64(5),), (np.float64(.6),))
        arrays = [a for group in plan.embeddings for a in group]
        self.assertEqual(plan.numeric_bytes, plan.base.numeric_bytes + sum(a.nbytes for a in arrays))
        self.assertTrue(all(not a.flags.writeable for a in arrays))
        row = _row(8, edges)
        kernel = plan.log_kernel(row)
        preserved = kernel.copy()
        kernel.fill(np.nan)
        plan.design(row)[1].fill(np.nan)
        self.assertFalse(np.array_equal(plan.log_kernel(-row), preserved))
        np.testing.assert_array_equal(plan.log_kernel(row), preserved)

    def test_reject_unsupported_inputs_across_all_apis(self):
        edges = _edges(8, "tail")
        for terms, weights in (
                ((1, 1), (.4, .5)), ((2, 1), (.1, .2)), ((9,), (.1,)), ((-1,), (.1,)),
                ((False,), (.1,)), ((2.,), (.1,)), ((0,), ()), ((2,), (True,)),
                ((3,), ("1",)), ((4,), (np.inf,)), ((2,), (np.nan,)), ((1,), (-8.001,)),
                ((1,), (8.1,)), ([0], (.8,)), ((0,), [.8])):
            with self.assertRaises(ValueError):
                formation.compile_formation(8, edges, terms, weights)
        for n, pairs in ((7, edges), (8, edges[1:]), (8, edges[:-1] + edges[-2:-1])):
            with self.assertRaises(ValueError):
                formation.compile_formation(n, pairs, (), ())
        plan = formation.compile_formation(8, edges, (0,), (.8,))
        row, q = _row(8, edges), np.zeros(8)
        for bad in (row[1:], row[None], row.astype(complex), np.full(plan.width, np.nan),
                    np.r_[.60001, row[1:]], np.r_[row[:-1], -.50001]):
            for operation in (plan.design, plan.log_kernel, lambda r: plan.apply(r, q)):
                with self.assertRaises(ValueError):
                    operation(bad)
        with self.assertRaises(ValueError):
            plan.apply(row, np.full(8, np.inf))
