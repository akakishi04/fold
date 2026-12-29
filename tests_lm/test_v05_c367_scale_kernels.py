"""Invented Ising fixtures only. No C367 population or saved answers."""
from itertools import combinations, product
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c367_scale_kernels as kernels
from fold_lm.v05_benchmarks.topology_exact import CompiledExact, MinFill
from fold_lm.v05_benchmarks.topology_kernels import Approximation


def _edges(n, family="ring", *, split=False):
    inputs = ((0, 1), (1, 2)) + tuple((v % 3, v) for v in range(3, n + 3))
    path = [(v, v + 1) for v in range(3, n + 2)]
    if split:
        # Tail starts at 3, so the cut leaves two components.
        path[2] = (3, 6)
    if family != "tail":
        path.append((3, n + 2))
    if family != "ring":
        path.append((3, 5))
    sources = (1, 0, 3, 6, n + 2, 2)
    return inputs + tuple(sorted(path)) + tuple((v, n + 3 + i//2) for i, v in enumerate(sources))


def _row(n, edges):
    size = n + 3 + len(edges)
    row = np.cos(np.arange(size) * 1.17) * .47
    return row, np.sign(row) * np.array([.6] * (n + 3) + [.5] * len(edges))


def _oracle(edges, row, incoming):
    """Direct 11-spin energy sums, including explicit subgraph partitions."""
    states = np.array(list(product((-1., 1.), repeat=11)))[:, (3, 4, 5, 6, 7, 8, 9, 10, 0, 1, 2)]
    energy = states[:, :8] @ row[:8]
    hidden = {}
    for (u, v), j in zip(edges, row[8:], strict=True):
        term = j * states[:, u] * states[:, v]
        if 3 <= u < v < 8:
            hidden[u, v] = term
        else:
            energy += term

    def log_z(extra):
        return np.log(np.exp(energy + extra).reshape(8, 8, 32).sum(axis=2))

    def apply(table):
        return np.log(np.exp(table) @ np.exp(incoming))

    empty = log_z(0.)
    one = {edge: log_z(term) for edge, term in hidden.items()}
    isolated = empty + sum(z - empty for z in one.values())
    adjacent = sum(log_z(hidden[i] + hidden[j]) + empty - one[i] - one[j]
                   for i, j in combinations(hidden, 2) if set(i).intersection(j))
    # Zero-field partition relative to the independent isolated bonds.
    total = sum(hidden.values())
    loop = np.log(np.exp(total).mean()) - sum(np.log(np.exp(h).mean()) for h in hidden.values())
    return apply(log_z(total)), apply(isolated), apply(isolated + adjacent + loop)


class ScaleKernelTests(unittest.TestCase):
    def setUp(self):
        self.q = np.array([.1, -.6, .7, -.2, .3, -.45, .05, .52])

    def test_small_exact_and_local_vs_independent_partitions(self):
        for edges in (_edges(5), _edges(5, "tail"), _edges(5, "tail", split=True), _edges(5, "chord")):
            for row in _row(5, edges):
                exact, isolated, fixed = _oracle(edges, row, self.q)
                for arm in kernels.ARMS:
                    target = {"fixed": fixed, "isolated": isolated}.get(arm, exact)
                    actual = kernels.compile_plan(arm, 5, edges).apply(row, self.q)
                    np.testing.assert_allclose(actual, target, atol=3e-14, rtol=0)

    def test_small_existing_topology_conventions_and_scalar_loop(self):
        edges = _edges(5, "tail")
        row, _ = _row(5, edges)
        reference = CompiledExact(edges).log_kernel(row)
        expected = np.logaddexp.reduce(reference + self.q, axis=1)
        np.testing.assert_allclose(MinFill(edges).apply(row, self.q), expected, atol=2e-14, rtol=0)
        for arm in kernels.ARMS[:3]:
            actual = kernels.compile_plan(arm, 5, edges).apply(row, self.q)
            np.testing.assert_allclose(actual, expected, atol=2e-14, rtol=0)
        base, terms = Approximation(edges).terms(row)
        loop = np.log1p(np.prod(np.tanh(row[[15, 16, 17]])))
        self.assertGreater(np.ptp(terms[..., 1]), 1e-5)
        for arm, table in (("isolated", base), ("fixed", base + terms[..., 0] + loop)):
            result = kernels.compile_plan(arm, 5, edges).apply(row, self.q)
            np.testing.assert_allclose(result, np.logaddexp.reduce(table + self.q, axis=1),
                                       rtol=0, atol=2e-14)

    def test_large_graphs_extreme_coefficients_and_incoming(self):
        limit = np.finfo(np.float64).max
        for n in (8, 12, 16, 24):
            for family in ("ring", "tail", "chord"):
                edges = _edges(n, family)
                arms = kernels.ARMS if n == 8 else kernels.ARMS[1:]
                plans = [kernels.compile_plan(arm, n, edges) for arm in arms]
                _, extreme = _row(n, edges)
                for row in (extreme, -extreme, np.abs(extreme)):
                    q = self.q * 700.
                    reference = plans[0].apply(row, q)
                    for arm, plan in zip(arms, plans, strict=True):
                        actual = plan.apply(row, q)
                        if arm in kernels.ARMS[:3]:
                            np.testing.assert_allclose(actual, reference, rtol=0, atol=2e-13)
                        self.assertTrue(np.isfinite(actual).all())
                        self.assertEqual(actual.dtype, np.float64)
                        np.testing.assert_array_equal(plan.apply(row, np.array([limit, -limit]*4)), limit)

    def test_fixed_exact_with_zero_effective_fields_even_for_signed_chord(self):
        for n in (5, 24):
            for family in ("ring", "tail", "chord"):
                edges = _edges(n, family)
                row = np.zeros(n + 3 + len(edges))
                row[2*n+5:-6] = .5
                row[2*n+5] = -.45
                fixed = kernels.compile_plan("fixed", n, edges)
                exact = kernels.compile_plan("min_fill", n, edges)
                np.testing.assert_allclose(fixed.apply(row, self.q), exact.apply(row, self.q),
                                           rtol=0, atol=4e-14)

    def test_hidden_renaming_preserves_output_and_coefficient_alignment(self):
        n = 8
        edges = _edges(n, "chord")
        row, _ = _row(n, edges)
        labels = (0, 1, 2, 3, 9, 4, 10, 6, 8, 5, 7, 11, 12, 13)
        mapped = [tuple(sorted((labels[i], labels[j]))) for i, j in edges]
        order = [0, 1] + sorted(range(2, 10), key=lambda i: mapped[i][1])
        order += sorted(range(10, len(edges) - 6), key=mapped.__getitem__)
        order += list(range(len(edges) - 6, len(edges)))
        renamed = tuple(mapped[i] for i in order)
        new = np.empty_like(row)
        new[list(labels[:11])] = row[:11]
        new[11:] = row[11:][order]
        for arm in kernels.ARMS:
            expected = kernels.compile_plan(arm, n, edges).apply(row, self.q)
            actual = kernels.compile_plan(arm, n, renamed).apply(new, self.q)
            np.testing.assert_allclose(actual, expected, atol=3e-14, rtol=0)

    def test_independent_plans_no_numeric_cache_scale_and_payload(self):
        edges = _edges(5)
        row, _ = _row(5, edges)
        q = self.q.copy()
        row.flags.writeable = q.flags.writeable = False
        for arm in kernels.ARMS:
            plan = kernels.compile_plan(arm, 5, edges)
            another = kernels.compile_plan(arm, 5, edges)
            self.assertIsNot(plan, another)
            if arm == "min_fill":
                self.assertIsNot(plan.schedule, another.schedule)
                self.assertEqual(plan.numeric_bytes, 0)
            elif arm == "enumerate":
                self.assertEqual(plan.numeric_bytes, 26 * 256 * 8)
            else:
                self.assertEqual(plan.numeric_bytes, plan.signs.nbytes + plan.links.nbytes)
            first = plan.apply(row, q)
            expected = first.copy()
            first.fill(np.nan)
            np.testing.assert_array_equal(plan.apply(row, q), expected)
            self.assertFalse(np.allclose(plan.apply(-row, q), expected))
            np.testing.assert_allclose(plan.apply(row, q - 1234.), expected - 1234., rtol=0, atol=3e-13)
            empty = plan.apply(np.zeros_like(row), np.zeros(8))
            np.testing.assert_allclose(empty, 8 * np.log(2.), rtol=0, atol=2e-14)

    def test_invalid_plans_and_rows_rejected(self):
        edges = _edges(5)
        for arm, n in (("bad", 5), ("enumerate", 12), ("cutset", 6), ("fixed", 5.)):
            with self.assertRaises(ValueError):
                kernels.compile_plan(arm, n, edges)
        bad_core = ((3, 4), (4, 5), (4, 6), (5, 6), (6, 7))
        bad = (None, edges[:-1], ((False, 1),) + edges[1:], edges[:2] + ((0, 4),) + edges[3:],
               edges[:7] + bad_core + edges[-6:], edges[:7] + edges[7:12][::-1] + edges[-6:],
               edges[:-1] + (edges[-2],), edges[:-1] + ((1, 11),))
        row, _ = _row(5, edges)
        for arm in kernels.ARMS:
            for layout in bad:
                with self.assertRaises(ValueError):
                    kernels.compile_plan(arm, 5, layout)
            plan = kernels.compile_plan(arm, 5, edges)
            for value in (row[:-1], row.astype(complex), row[None], np.full(26, np.nan),
                          np.r_[.61, row[1:]], np.r_[row[:-1], -.51]):
                with self.assertRaises(ValueError):
                    plan.apply(value, self.q)
            for q in (self.q[:-1], np.full(8, np.inf), np.array(["0"] * 8)):
                with self.assertRaises(ValueError):
                    plan.apply(row, q)
