"""V5-B reference tests on invented cases only."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05 import c366_positive_transfer as transfer
from fold_lm.v05_benchmarks import c364_factor_graph as graph
from fold_lm.v05_benchmarks import c366_structured_operator_contract as contract
from fold_lm.v05_benchmarks import c366_structured_operator_data as data
from fold_lm.v05_benchmarks import c366_structured_operator_experiment as original
from fold_lm.v05_benchmarks.positive_transfer_reference import PositiveTransferReference
from tools import positive_transfer_development as dev


class PositiveTransferReferenceTests(unittest.TestCase):
    def setUp(self):
        self.plan = PositiveTransferReference(exact="compiled", ring="cluster1")
        self.rows = graph.generate_features("invented-transfer-check", 139, 4, "ring_chords")
        self.local = self.rows[:, :26].copy()
        self.q = self.rows[0, 26:].copy()
        self.orders = [(2, 0, 1), (1, 2, 0), (2, 1, 0)]
        self.outer = np.arange(8, dtype=float) * 0.1

    def test_all_invented_c366_cases_match_each_original_trajectory(self):
        config = contract.fixture_configuration()
        tasks = data.build_dataset(config)["cases"][config["seeds"][0]]
        for ring in ("exact", "cluster1"):
            frozen = original.compile_plan(ring)
            for exact in ("min_fill", "compiled"):
                plan = PositiveTransferReference(ring=ring, exact=exact)
                for case in tasks:
                    with self.subTest(policy=ring, exact=exact, case=case["id"]):
                        ref = original.execute_case(case, ring, frozen)
                        x = case["features"]
                        result = plan.run(case["motif"], x[:, :26], x[0, 26:],
                                          case["permutations"], case["outer"])
                        for name in ("outputs", "marginal", "log_z"):
                            np.testing.assert_allclose(getattr(result, name), ref[name],
                                                       atol=1e-12, rtol=0)
                        self.assertEqual(result.exact_calls, ref["exact_calls"])
                        expected = case["depth"] if result.route != "min_fill" else 0
                        self.assertEqual(result.kernel_builds, expected)

    def test_approximation_requires_explicit_policy_and_motif(self):
        for motif in graph.MOTIFS:
            self.assertEqual(PositiveTransferReference().route(motif), "min_fill")
        self.assertEqual(self.plan.route("ring_chords"), "cluster1")
        with patch.object(transfer, "log_kernel", side_effect=ValueError("deliberate")):
            for motif in ("hub_branches", "ladder_diagonals"):
                result = self.plan.run(motif, self.local, self.q, self.orders, self.outer)
                self.assertEqual((result.route, result.exact_calls), ("compiled", 4))
            with self.assertRaisesRegex(ValueError, "deliberate"):
                self.plan.run("ring_chords", self.local, self.q, self.orders, self.outer)

    def test_sign_storage_reused_without_numeric_cache(self):
        self.assertEqual(self.plan.sign_bytes, 79872 + 2 * 26 * 256 * 8)
        self.assertEqual(PositiveTransferReference().sign_bytes, 0)
        original_rows = self.local.copy()
        with patch.object(transfer, "compile_tables", side_effect=AssertionError):
            with patch.object(transfer, "log_kernel", wraps=transfer.log_kernel) as build:
                a = self.plan.run("ring_chords", self.local, self.q, self.orders, self.outer)
                np.testing.assert_array_equal(self.local, original_rows)
                self.local[3, 0] = 0.6
                b = self.plan.run("ring_chords", self.local, self.q, self.orders, self.outer)
                self.assertEqual(build.call_count, 8)
        self.assertEqual(a.outputs[:3], b.outputs[:3])
        self.assertNotEqual(a.outputs[3], b.outputs[3])
        with self.assertRaises(FrozenInstanceError):
            self.plan.ring = "exact"
        with self.assertRaises(TypeError):
            self.plan._plans["ring_chords"] = None
        for table in self.plan._plans.values():
            with self.assertRaises(ValueError):
                table.setflags(write=True)

    def test_exterior_changes_only_the_final_query(self):
        for name in graph.MOTIFS:
            result = self.plan.run(name, self.local, self.q, self.orders, self.outer)
            other = self.plan.run(name, self.local, self.q, self.orders, -self.outer)
            self.assertEqual(result.outputs, other.outputs)
            self.assertNotEqual(result.marginal, other.marginal)

    def test_large_opposite_common_scales_preserve_query(self):
        for exact, ring in dev.ARMS:
            plan = PositiveTransferReference(exact=exact, ring=ring)
            args = ("ring_chords", self.local)
            zero = plan.run(*args, np.zeros(8), self.orders, np.zeros(8))
            large = plan.run(*args, np.full(8, 1e20), self.orders, np.full(8, -1e20))
            self.assertEqual(large.marginal, zero.marginal)
            self.assertEqual(large.log_z, zero.log_z)
            self.assertNotEqual(zero.marginal, (0.5, 0.5, 0.5))

    def test_incoming_scale_and_nonuniform_extreme_weights(self):
        q = np.arange(8) * 1000.0
        for exact, ring in dev.ARMS:
            plan = PositiveTransferReference(exact=exact, ring=ring)
            args = ("ring_chords", self.local)
            base = plan.run(*args, q, self.orders, self.outer)
            shifted = plan.run(*args, q + 123., self.orders, self.outer)
            self.assertEqual(base.marginal, shifted.marginal)
            self.assertAlmostEqual(shifted.log_z - base.log_z, 123., places=10)
            np.testing.assert_allclose(np.subtract(shifted.outputs, base.outputs),
                                       123., atol=1e-11, rtol=0)

    def test_unknown_routes_and_non_kernel_requests_are_rejected(self):
        for options in (dict(exact="auto"), dict(ring="cluster2"), dict(ring=True)):
            with self.assertRaises(ValueError):
                PositiveTransferReference(**options)
        with self.assertRaises(ValueError):
            self.plan.route("unknown")
        with self.assertRaises(ValueError):
            PositiveTransferReference().log_kernel("ring_chords", self.local[0])

    def test_invalid_inputs_cannot_enter_the_exact_or_approximate_path(self):
        for exact, ring in dev.ARMS:
            plan = PositiveTransferReference(exact=exact, ring=ring)
            args = ["ring_chords", self.local, self.q, self.orders, self.outer]
            for position, bad in ((1, self.local[:3]), (1, self.rows), (1, self.local + 2.0),
                                  (1, np.full((4, 26), np.nan)), (1, self.local.astype(complex)),
                                  (2, self.q[:7]), (2, np.full(8, np.inf)), (3, self.orders[:2]),
                                  (3, self.orders[:2] + [(True, 0, 2)]),
                                  (3, self.orders[:2] + [(2, 0, 0)]), (4, np.full(8, np.nan))):
                case = args.copy()
                case[position] = bad
                with self.assertRaises(ValueError):
                    plan.run(*case)

    def test_development_grid_has_balanced_order_and_separate_inputs(self):
        self.assertEqual(len(list(dev.cases())), 3 * 3 * 3 * 16)
        for index in range(4):
            orders = [dev.order(index, r) for r in range(4)]
            for order in [*orders, *zip(*orders)]:
                self.assertEqual(sorted(order), list(range(4)))
            pairs = {(a, b) for order in orders for a, b in zip(order, order[1:])}
            self.assertEqual(len(pairs), 12)
