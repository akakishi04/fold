"""Invented graphs and coefficient tables only. No experiment population."""
from dataclasses import fields
from itertools import combinations
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import c367_scale_kernels as prior
from fold_lm.v05_benchmarks import c368_product_kernels as kernels


def _edges(n, family, contacts=None):
    inputs = [(0, 1), (1, 2)] + [((2 * i + 1) % 3, i) for i in range(3, n + 3)]
    hidden = [(i, i + 1) for i in range(3, n + 2)]
    if family == "split":
        hidden[2] = (3, 6)  # Removing spin 3 now leaves two components.
    if family in ("ring", "chord"):
        hidden.append((3, n + 2))
    if family != "ring":
        hidden.append((3, 5))
    contacts = contacts or (0, 3, 3, n + 2, 5, 2)
    outputs = [(v, n + 3 + i // 2) for i, v in enumerate(contacts)]
    return tuple(inputs + sorted(hidden) + outputs)


def _limits(n, edges):
    return np.array([.6] * (n + 3) + [.5] * len(edges))


def _partition_oracle(edges, row):
    """At n=8 sum all 2**14 states without field or graph simplification."""
    states = 2. * np.indices((2,) * 14, dtype=np.float64).reshape(14, -1) - 1.
    internal, output = states[3:], states[:3]
    spins = np.vstack((internal, output))
    energy = row[:11] @ internal
    hidden = {}
    for (u, v), coupling in zip(edges, row[11:], strict=True):
        term = coupling * spins[u] * spins[v]
        if 3 <= u < v < 11:
            hidden[u, v] = term
        else:
            energy += term

    def partition(extra):
        return np.exp(energy + extra).reshape(8, 8, 256).sum(axis=2)

    base = partition(0.)
    one = {key: partition(term) for key, term in hidden.items()}
    approximation = base.copy()
    for z in one.values():
        approximation *= z / base
    for i, j in combinations(hidden, 2):
        if set(i).intersection(j):
            approximation *= partition(hidden[i] + hidden[j]) * base / (one[i] * one[j])
    # Count every zero-field hidden configuration directly, including
    # intersections between loops, without identifying individual cycles.
    zero_field = np.exp(sum(hidden.values())).mean()
    independent = np.prod([np.exp(h).mean() for h in hidden.values()])
    return approximation * (zero_field / independent)


class ProductKernelTests(unittest.TestCase):
    def setUp(self):
        self.q = np.array([.27, -.38, -.75, .14, .21, .03, -.54, .64])

    def test_all_64_entries_against_independent_partition_sums(self):
        for family in ("ring", "tail", "split", "chord"):
            edges = _edges(8, family)
            plan = kernels.compile_plan("product", 8, edges)
            row = .49 * np.cos(np.arange(plan.width) * 2.13)
            table = _partition_oracle(edges, row)
            for column in range(8):
                q = np.full(8, -1.e6)
                q[column] = 0.
                np.testing.assert_allclose(plan.apply(row, q), np.log(table[:, column]),
                                           rtol=0, atol=5e-14)
            np.testing.assert_allclose(plan.apply(row, self.q), np.log(table @ np.exp(self.q)),
                                       rtol=0, atol=5e-14)

    def test_own_prior_four_steps_all_sizes_structures_and_contact_extremes(self):
        rng = np.random.default_rng(78329)
        for n in (8, 12, 16, 24):
            for family in ("ring", "tail", "chord"):
                for contacts in (None, (0, 1, 2, 0, 1, 2), (3, 5, 3, 4, 3, n + 2)):
                    edges = _edges(n, family, contacts)
                    fixed = prior.compile_plan("fixed", n, edges)
                    product = kernels.compile_plan("product", n, edges)
                    a, b = self.q.copy(), self.q.copy()
                    for step in range(4):
                        row = _limits(n, edges) * rng.uniform(-1., 1., size=product.width)
                        if step:
                            a = a.reshape(2, 2, 2).transpose(1, 2, 0).ravel()
                            b = b.reshape(2, 2, 2).transpose(1, 2, 0).ravel()
                        a = fixed.apply(row, a)
                        b = product.apply(row, b)
                        np.testing.assert_allclose(b, a, rtol=0, atol=2e-13)

    def test_extreme_coefficients_large_shifts_and_opposite_incoming_limits(self):
        largest = np.finfo(np.float64).max
        for n in (8, 12, 16, 24):
            edges = _edges(n, "chord", (3, 4, 3, 5, 3, 6))
            fixed = prior.compile_plan("fixed", n, edges)
            plan = kernels.compile_plan("product", n, edges)
            limits = _limits(n, edges)
            for row in (limits, -limits, limits * (-1.)**np.arange(plan.width)):
                q = 850. * self.q
                value = plan.apply(row, q)
                self.assertEqual(value.dtype, np.float64)
                np.testing.assert_allclose(value, fixed.apply(row, q), rtol=0, atol=5e-13)
                np.testing.assert_allclose(plan.apply(row, q - 1500.), value - 1500.,
                                           rtol=0, atol=5e-13)
                np.testing.assert_array_equal(plan.apply(row, [largest, -largest] * 4), largest)

    def test_signed_loops_at_zero_effective_field_match_exact_control(self):
        for n in (8, 24):
            for family in ("ring", "tail", "chord"):
                edges = _edges(n, family)
                row = np.zeros(n + 3 + len(edges))
                row[2 * n + 5:-6] = .5
                row[2 * n + 5] = -.5
                corrected = kernels.compile_plan("product", n, edges).apply(row, self.q)
                exact = prior.compile_plan("cutset", n, edges).apply(row, self.q)
                isolated = prior.compile_plan("isolated", n, edges).apply(row, self.q)
                np.testing.assert_allclose(corrected, exact, atol=5e-14, rtol=0)
                self.assertGreater(np.max(np.abs(corrected - isolated)), 1e-10)

    def test_single_adjacent_pair_is_exact_but_general_graph_is_approximate(self):
        edges = _edges(8, "chord")
        plan = kernels.compile_plan("product", 8, edges)
        exact = prior.compile_plan("enumerate", 8, edges)
        row = np.full(plan.width, .37)
        self.assertGreater(np.max(np.abs(plan.apply(row, self.q) - exact.apply(row, self.q))), 1e-4)
        row[21:-6] = 0.
        for pair, weight in (((3, 4), .45), ((3, 5), -.48)):
            row[11 + edges.index(pair)] = weight
        np.testing.assert_allclose(plan.apply(row, self.q), exact.apply(row, self.q),
                                   rtol=0, atol=5e-14)

    def test_controls_delegate_and_share_apply_instrumentation(self):
        edges = _edges(8, "tail")
        self.assertIs(kernels._Plan, prior._Plan)
        self.assertEqual(kernels.ARMS, (*prior.ARMS, "product"))
        with patch.object(prior, "compile_plan", wraps=prior.compile_plan) as delegate:
            plans = [kernels.compile_plan(arm, 8, edges) for arm in kernels.ARMS]
            self.assertEqual([call.args for call in delegate.call_args_list],
                             [(arm, 8, edges) for arm in prior.ARMS])
        for plan in plans:
            self.assertIs(type(plan).apply, kernels._Plan.apply)

    def test_independent_read_only_structural_payload_and_no_result_cache(self):
        edges = _edges(12, "chord")
        a, b = (kernels.compile_plan("product", 12, edges) for _ in range(2))

        def arrays(plan):
            for item in fields(plan):
                value = getattr(plan, item.name)
                if isinstance(value, tuple):
                    yield from value
                elif isinstance(value, np.ndarray):
                    yield value

        before = [v.copy() for v in arrays(a)]
        self.assertEqual(a.numeric_bytes, sum(v.nbytes for v in before))
        for x, y in zip(arrays(a), arrays(b), strict=True):
            self.assertFalse(x.flags.writeable)
            self.assertFalse(np.shares_memory(x, y))
            self.assertIn(x.dtype, (np.dtype(np.float64), np.dtype(np.intp)))
        row = .47 * np.sin(np.arange(a.width))
        row.flags.writeable = self.q.flags.writeable = False
        first = a.apply(row, self.q)
        expected = first.copy()
        first.fill(np.nan)
        self.assertFalse(np.allclose(a.apply(-row, self.q), expected))
        np.testing.assert_array_equal(a.apply(row, self.q), expected)
        np.testing.assert_allclose(a.apply(np.zeros(a.width), np.zeros(8)),
                                   15 * np.log(2.), atol=1e-14, rtol=0)
        for x, y in zip(arrays(a), before, strict=True):
            np.testing.assert_array_equal(x, y)

    def test_reject_bad_layout_unregistered_arms_sizes_and_invalid_inputs(self):
        edges = _edges(8, "tail")
        for arm, n in (("product", 8.), ("product", True), ("unknown", 8), ("enumerate", 12),
                       ("product", 5), ("cutset", 5)):
            with self.assertRaises(ValueError):
                kernels.compile_plan(arm, n, _edges(int(n), "tail"))
        for invalid in (edges[:-1], ((False, 1),) + edges[1:], edges[:-1] + (edges[-2],),
                        edges[:10] + edges[10:18][::-1] + edges[-6:]):
            with self.assertRaises(ValueError):
                kernels.compile_plan("product", 8, invalid)
        plan = kernels.compile_plan("product", np.int64(8), edges)
        row = _limits(8, edges)
        for bad in (row[1:], row[None], row.astype(complex), np.full(plan.width, np.nan),
                    np.r_[.60001, row[1:]], np.r_[row[:-1], -.50001]):
            with self.assertRaises(ValueError):
                plan.apply(bad, self.q)
        for bad in (self.q[:7], np.full(8, np.inf), ["0"] * 8):
            with self.assertRaises(ValueError):
                plan.apply(row, bad)
