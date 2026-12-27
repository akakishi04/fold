"""V5-B topology controls checked by direct summation on invented inputs."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
from math import exp, fsum
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import c364_factor_graph as graph
from fold_lm.v05_benchmarks import positive_transfer_reference as reference
from fold_lm.v05_benchmarks.topology_exact import CompiledExact, MinFill
from fold_lm.v05_benchmarks.topology_tasks import layouts


# A hidden triangle with a two-edge tail, interleaved internal edges and
# reversed endpoint order within each boundary pair.
TRIANGLE = (
    (1, 7), (3, 5), (0, 1), (2, 4), (5, 6), (0, 6),
    (3, 4), (1, 2), (6, 7), (0, 3), (4, 5), (2, 7),
    (5, 8), (0, 8), (3, 9), (1, 9), (4, 10), (2, 10),
)


def _enumerate(edges, local, incoming):
    """Sum ordinary weights at all 2**11 assignments without either plan."""
    kernel = np.zeros((8, 8))
    output = np.zeros(8)
    shift = max(incoming)
    for state in range(1 << 11):
        x, b = state >> 8, state & 7
        spin = [1 if state & (1 << (10 - i)) else -1 for i in range(11)]
        energy = fsum(local[i] * spin[i] for i in range(8))
        energy += fsum(j * spin[u] * spin[v] for j, (u, v) in zip(local[8:], edges, strict=True))
        kernel[b, x] += exp(energy)
        output[b] += exp(energy + (incoming[x] - shift))
    return np.log(kernel), np.log(output) + shift


class TopologyExactTests(unittest.TestCase):
    def check_both(self, compiled, fill, row, incoming):
        expected = _enumerate(compiled.edges, row, incoming)
        actual = compiled.log_kernel(row), fill.apply(row, incoming)
        for got, want in zip(actual, expected, strict=True):
            self.assertEqual(got.dtype, np.float64)
            self.assertEqual(got.shape, want.shape)
            np.testing.assert_allclose(got, want, rtol=0, atol=1e-12)

    def test_every_generated_layout_against_direct_summation(self):
        rng = np.random.default_rng(2017)
        row, incoming = rng.uniform(-0.5, 0.5, 26), rng.normal(size=8)
        for layout in layouts():
            with self.subTest(layout=layout):
                self.check_both(CompiledExact(layout.edges), MinFill(layout.edges), row, incoming)

    def test_both_controls_match_all_assignments(self):
        rng = np.random.default_rng(3719)
        limits = np.array([0.6] * 8 + [0.5] * 18)
        cases = (
            (np.zeros(26), np.zeros(8)),
            (limits, np.linspace(0.7, -0.1, 8)),
            (-limits, np.arange(8) * -1000.0),
            (limits * rng.choice([-1, 1], 26), rng.normal(size=8) + 900.0),
            (rng.uniform(-limits, limits), rng.normal(size=8) - 900.0),
        )
        for edges in (TRIANGLE, graph.MOTIFS["ring_chords"]):
            compiled, fill = CompiledExact(edges), MinFill(edges)
            for i, (row, incoming) in enumerate(cases):
                with self.subTest(edges=edges, case=i):
                    self.check_both(compiled, fill, row, incoming)

    def test_reordering_edges_moves_the_corresponding_couplings(self):
        order = [*reversed(range(12)), 13, 12, 15, 14, 17, 16]
        edges = tuple(TRIANGLE[i] for i in order)
        row = np.linspace(-0.4, 0.45, 26)
        moved = np.concatenate((row[:8], row[8:][order]))
        q = np.linspace(0.25, -0.8, 8)
        np.testing.assert_allclose(CompiledExact(edges).log_kernel(moved),
                                   CompiledExact(TRIANGLE).log_kernel(row), rtol=0, atol=1e-12)
        np.testing.assert_allclose(MinFill(edges).apply(moved, q),
                                   MinFill(TRIANGLE).apply(row, q), rtol=0, atol=1e-12)

    def test_plans_are_private_and_read_only(self):
        source = [list(edge) for edge in TRIANGLE]
        compiled = CompiledExact(source)
        self.assertEqual(compiled.sign_bytes, 26 * 256 * 8)
        self.assertTrue(memoryview(compiled._signs).readonly)
        before = graph._compile_schedule.cache_info()
        fill = MinFill(source)
        source[0][0] = 0
        self.assertIsNot(fill._schedule, MinFill(TRIANGLE)._schedule)
        fill.apply(np.zeros(26), np.zeros(8))
        self.assertEqual(graph._compile_schedule.cache_info(), before)
        for plan in (compiled, fill):
            self.assertEqual(plan.edges, TRIANGLE)
            with self.assertRaises(FrozenInstanceError):
                plan.edges = ()

    def test_reused_strided_buffers_and_large_common_shift(self):
        compiled, fill = CompiledExact(TRIANGLE), MinFill(TRIANGLE)
        row = np.zeros(52)[::2]
        q = np.full(8, -900.0)[::-1]
        for sign in (1, -1):
            row[:] = sign * np.linspace(-0.3, 0.4, 26)
            q[0] += sign
            saved = row.copy(), q.copy()
            k = compiled.log_kernel(row)
            result = fill.apply(row, q)
            np.testing.assert_array_equal(row, saved[0])
            np.testing.assert_array_equal(q, saved[1])
            np.testing.assert_allclose(result, np.logaddexp.reduce(k + q, axis=1),
                                       rtol=0, atol=1e-12)
            k.fill(np.nan)
            result.fill(np.nan)
        np.testing.assert_array_equal(fill.apply(row, np.full(8, 1e20)), np.full(8, 1e20))

    def test_invalid_domains_rejected_by_both_plans(self):
        for constructor in (CompiledExact, MinFill):
            for bad in (TRIANGLE[:-1], graph.MOTIFS["ladder_diagonals"],
                        graph.MOTIFS["hub_branches"]):
                with self.assertRaises(ValueError):
                    constructor(bad)
        compiled, fill = CompiledExact(TRIANGLE), MinFill(TRIANGLE)
        for bad in (np.zeros((1, 26)), np.zeros(25), np.full(26, np.nan),
                    np.zeros(26, complex), np.ones(26, bool), np.full(26, np.inf),
                    [np.nextafter(-0.6, -1.0)] + [0.] * 25,
                    [0.] * 25 + [np.nextafter(0.5, 1.0)]):
            with self.assertRaises(ValueError):
                compiled.log_kernel(bad)
            with self.assertRaises(ValueError):
                fill.apply(bad, np.zeros(8))
        for bad in (np.zeros(7), np.zeros((2, 2, 2)), np.full(8, -np.inf),
                    np.full(8, np.nan), np.ones(8, complex)):
            with self.assertRaises(ValueError):
                fill.apply(np.zeros(26), bad)

    def test_engine_failures_propagate(self):
        compiled, fill = CompiledExact(TRIANGLE), MinFill(TRIANGLE)
        with patch.object(reference, "_exact_kernel", side_effect=FloatingPointError):
            with self.assertRaises(FloatingPointError):
                compiled.log_kernel(np.zeros(26))
        with patch.object(graph, "_execute", side_effect=FloatingPointError):
            with self.assertRaises(FloatingPointError):
                fill.apply(np.zeros(26), np.zeros(8))
