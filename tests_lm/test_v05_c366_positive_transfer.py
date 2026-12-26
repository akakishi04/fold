"""Invented numerical fixtures for the two V5-B C366 structured operators."""
from __future__ import annotations

import itertools
import unittest
from unittest import mock

import numpy as np

from fold_lm.v05 import c366_positive_transfer as transfer
from fold_lm.v05_benchmarks import c364_factor_graph as graph


def _enumerate(local):
    """Enumerate every (boundary, incoming, hidden) assignment independently.

    Compute exact log K and both cluster expressions as ratios of partition
    sums on subgraphs. This avoids the production sign map and A/B algebra.
    """
    assignments = np.array(list(itertools.product((-1., 1.), repeat=11)))
    # Enumerate b, x, r in that order, with the graph's original variable IDs.
    spins = assignments[:, (3, 4, 5, 6, 7, 8, 9, 10, 0, 1, 2)]
    fields = (spins[:, :8] * local[:8]).sum(axis=1)
    cycle = {}
    for value, (i, j) in zip(local[8:], graph.MOTIFS["ring_chords"], strict=True):
        term = value * spins[:, i] * spins[:, j]
        if i >= 3 and j < 8:
            cycle[(i, j)] = term
        else:
            fields += term
    edges = [cycle[key] for key in ((3, 4), (4, 5), (5, 6), (6, 7), (3, 7))]

    def partition(energy):
        return np.exp(energy.reshape(8, 8, 32)).sum(axis=2)

    z0 = partition(fields)
    one = [partition(fields + e) for e in edges]
    two = [partition(fields + edges[i] + edges[(i+1) % 5]) for i in range(5)]
    k1 = z0 * np.prod([value / z0 for value in one], axis=0)
    pair_ratio = np.prod([two[i] * z0 / (one[i] * one[(i+1) % 5])
                          for i in range(5)], axis=0)
    means = np.stack([partition_with_spin / z0 for partition_with_spin in
                      [(np.exp(fields) * spins[:, i]).reshape(8, 8, 32).sum(axis=2)
                       for i in range(3, 8)]])
    # At the all-minus assignment each edge contributes its own coupling.
    loop = np.prod([np.tanh(e[0]) for e in edges]) * np.prod(1 - means**2, axis=0)
    return dict(exact=np.log(partition(fields + sum(edges))), cluster1=np.log(k1),
                cluster2=np.log(k1 * pair_ratio * (1 + loop)))


class PositiveTransferTests(unittest.TestCase):
    def setUp(self):
        self.tables = transfer.compile_tables()
        self.rows = graph.generate_features("invented-c366-transfer", 718, 5, "ring_chords")

    def test_both_kernels_match_independent_subgraph_partition_sums(self):
        row = self.rows[0]
        ref = _enumerate(row[:26])
        exact = np.logaddexp.reduce(ref["exact"] + row[26:], axis=1)
        np.testing.assert_allclose(exact, graph.exact_log_boundary("ring_chords", self.rows[:1])[0],
                                   atol=2e-14, rtol=0)
        for arm in transfer.ARMS:
            result = transfer.log_kernel(self.rows[:1, :26], arm, self.tables)
            np.testing.assert_allclose(result[0], ref[arm], rtol=0, atol=2e-14)

    def test_disjoint_hidden_edges_are_exact_including_all_external_terms(self):
        for keep in ((11, 13), (12, 14), (19, 12), (11,), ()):
            values = self.rows.copy()
            values[:, [i for i in (11, 12, 13, 14, 19) if i not in keep]] = 0
            exact = graph.brute_log_boundary("ring_chords", values)
            for arm in transfer.ARMS:
                np.testing.assert_allclose(transfer.predict(values, arm, self.tables), exact,
                                           rtol=0, atol=3e-14)

    def test_adjacent_edges_including_wrap_are_exact_for_second_arm(self):
        edges = (11, 12, 13, 14, 19)
        for i in range(5):
            x = self.rows.copy()
            x[:, [e for e in edges if e not in (edges[i], edges[(i + 1) % 5])]] = 0
            truth = graph.brute_log_boundary("ring_chords", x)
            out = transfer.predict(x, "cluster2", self.tables)
            np.testing.assert_allclose(out, truth, rtol=0, atol=3e-14)
            self.assertGreater(np.max(abs(transfer.predict(x, "cluster1", self.tables) - truth)),
                               1e-7)

    def test_zero_field_five_cycle_has_exact_signed_loop_correction(self):
        x = np.zeros_like(self.rows[:2])
        x[:, (11, 12, 13, 14, 19)] = [0.45, 0.41, -0.32, -0.48, 0.5]
        x[1, 19] *= -1
        exact = graph.brute_log_boundary("ring_chords", x)
        np.testing.assert_allclose(transfer.predict(x, "cluster2", self.tables), exact,
                                   atol=3e-14, rtol=0)
        gap = exact - transfer.predict(x, "cluster1", self.tables)
        self.assertTrue(np.all(gap[0] > 0) and np.all(gap[1] < 0))

    def test_response_jacobian_matches_positive_row_stochastic_map(self):
        row = self.rows[:1]
        for arm in transfer.ARMS:
            kernel = transfer.log_kernel(row[:, :26], arm, self.tables)[0]
            masses = np.exp(kernel + row[0, 26:])
            expected = masses / masses.sum(axis=1, keepdims=True)
            columns = []
            for i in range(8):
                plus, minus = row.copy(), row.copy()
                plus[:, 26 + i] += 1e-5
                minus[:, 26 + i] -= 1e-5
                columns.append((transfer.predict(plus, arm, self.tables)[0]
                                - transfer.predict(minus, arm, self.tables)[0]) / 2e-5)
            jac = np.column_stack(columns)
            np.testing.assert_allclose(jac, expected, rtol=0, atol=3e-10)
            np.testing.assert_allclose(jac.sum(axis=1), 1., rtol=0, atol=1e-9)
            self.assertTrue((jac > 0).all())

    def test_monotonicity_and_sup_norm_stability(self):
        lower = self.rows.copy()
        upper = self.rows.copy()
        upper[:, 26:] += np.abs(lower[:, 26:])
        changed = lower.copy()
        changed[:, 26:] = changed[:, 26:][:, ::-1]
        for arm in transfer.ARMS:
            baseline = transfer.predict(lower, arm, self.tables)
            self.assertTrue((transfer.predict(upper, arm, self.tables) >= baseline).all())
            delta = np.max(abs(changed - lower), axis=1)
            actual = np.max(abs(transfer.predict(changed, arm, self.tables) - baseline), axis=1)
            self.assertTrue(np.all(actual <= delta + 1e-14))

    def test_incoming_scale_shifts_and_concentrated_limits(self):
        changed = self.rows.copy()
        shifts = np.array([1e4, -1e4, 3.5, -8.1, 0.0])
        changed[:, 26:] += shifts[:, None]
        concentrated = self.rows.copy()
        concentrated[:, 26:] = -1e4
        concentrated[:, 31] = 0.0
        for arm in transfer.ARMS:
            base = transfer.predict(self.rows, arm, self.tables)
            np.testing.assert_allclose(transfer.predict(changed, arm, self.tables),
                                       base + shifts[:, None], rtol=0, atol=1e-11)
            k = transfer.log_kernel(self.rows[:, :26], arm, self.tables)
            np.testing.assert_allclose(transfer.predict(concentrated, arm, self.tables),
                                       k[:, :, 5], rtol=0, atol=1e-14)

    def test_kernel_error_bounds_response_for_distinct_incoming_tables(self):
        local = self.rows[0, :26].copy()
        exact = _enumerate(local)["exact"]
        rows = self.rows.copy()
        rows[:, :26] = local
        rows[:, 26:] *= 8.
        expected = np.logaddexp.reduce(exact[None, :, :] + rows[:, None, 26:], axis=2)
        for arm in transfer.ARMS:
            kernel = transfer.log_kernel(local[None, :], arm, self.tables)
            err = np.max(np.abs(kernel[0] - exact))
            response = transfer.predict(rows, arm, self.tables)
            self.assertLessEqual(np.max(np.abs(expected - response)), err + 1e-14)

    def test_one_fresh_numeric_kernel_per_call_excludes_incoming(self):
        first = self.rows[:1].copy()
        second = first.copy()
        second[:, 26:] *= -5
        before = second.copy()
        with mock.patch.object(transfer, "log_kernel", wraps=transfer.log_kernel) as calls:
            a = transfer.predict(first, "cluster2", self.tables)
            b = transfer.predict(second, "cluster2", self.tables)
        self.assertEqual(calls.call_count, 2)
        for call in calls.call_args_list:
            np.testing.assert_array_equal(call.args[0], first[:, :26])
            self.assertIs(call.args[2], self.tables)
        np.testing.assert_array_equal(second, before)
        self.assertFalse(np.array_equal(a, b))

    def test_immutable_private_setup_and_reported_numeric_storage(self):
        other = transfer.compile_tables()
        self.assertFalse(np.shares_memory(other, self.tables))
        with self.assertRaises(ValueError):
            self.tables.flags.writeable = True
        with self.assertRaises(ValueError):
            transfer.predict(self.rows, "cluster1", self.tables.copy())
        record = transfer.storage_record()
        self.assertEqual(record["assignment_map_bytes_per_plan"], self.tables.nbytes)
        self.assertEqual(record["assignment_map_shape"], list(self.tables.shape))
        k = transfer.log_kernel(self.rows[:1, :26], "cluster1", self.tables)
        self.assertEqual(k.nbytes, record["log_kernel_bytes_per_row"])
        self.assertEqual(transfer.specification()["storage"], record)

    def test_registered_extrema_and_batch_boundaries(self):
        x = np.sign(self.rows)
        x[:, :8] *= 0.6
        x[:, 8:26] *= 0.5
        for arm in transfer.ARMS:
            output = transfer.predict(x, arm, self.tables)
            self.assertEqual(output.dtype, np.float64)
            self.assertTrue(np.isfinite(output).all())
            single = np.concatenate([transfer.predict(row[None, :], arm) for row in x])
            np.testing.assert_allclose(output, single, rtol=0, atol=1e-14)
            self.assertEqual(transfer.predict(x[:0], arm, self.tables).shape, (0, 8))

    def test_invalid_inputs_fail_without_fallback(self):
        x = self.rows[:1]
        for item in (x[0], x[:, :33], x[:, :, None], x.astype(complex), x.astype(bool)):
            with self.assertRaises(ValueError):
                transfer.predict(item, "cluster1", self.tables)
        for i, value in ((26, np.inf), (33, np.nan), (6, .61), (22, -.51), (15, np.nan)):
            bad = x.copy()
            bad[0, i] = value
            with self.assertRaises(ValueError):
                transfer.predict(bad, "cluster2", self.tables)
        with self.assertRaises(ValueError):
            transfer.log_kernel(x, "cluster1", self.tables)
        for bad in ("exact", "other", None):
            with self.assertRaises(ValueError):
                transfer.predict(x, bad, self.tables)
