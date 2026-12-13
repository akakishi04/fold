"""C364 data/provenance checks; only the fixed invented dataset is constructed."""
from __future__ import annotations

import collections
import importlib
import itertools
import math
import unittest
from unittest import mock

import numpy as np

from fold_lm.v05_benchmarks import c364_factor_graph as core
from fold_lm.v05_benchmarks import c364_local_operator_contract as contract
from fold_lm.v05_benchmarks import c364_operator_data as m


class C364OperatorDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = contract.fixture_configuration()
        cls.dataset = m.build_dataset(cls.config)

    def test_fixture_shapes_case_count_and_complete_preregistered_cohorts(self):
        data = self.dataset
        self.assertTrue(data["configuration"]["fixture"])
        self.assertEqual(data["selected_motif"], contract.selected_motif())
        for split in ("train", "dev"):
            count = self.config[f"{split}_count"]
            self.assertEqual(data[f"{split}_x"].shape, (count, core.FEATURE_DIM))
            self.assertEqual(data[f"{split}_y"].shape, (count, 8))
            self.assertEqual(data[f"{split}_outer"].shape, (count, 8))
            self.assertEqual(data[f"{split}_x"].dtype, np.float64)
            np.testing.assert_allclose(
                data[f"{split}_y"], core.exact_log_boundary(data["selected_motif"], data[f"{split}_x"]),
                rtol=0, atol=0)
        test_count = (len(contract.MOTIFS) * len(contract.DEPTHS) *
                      len(contract.TEST_TEMPLATES) * self.config["cases_per_template"])
        retention_count = len(contract.MOTIFS) * self.config["retention_count"]
        self.assertEqual(len(data["cases"]), test_count + retention_count)
        cohorts = collections.Counter((case["split"], case["motif"], case["depth"], case["template"])
                                      for case in data["cases"])
        expected = {("TEST", motif, depth, template): self.config["cases_per_template"]
                    for motif in contract.MOTIFS for depth in contract.DEPTHS
                    for template in contract.TEST_TEMPLATES}
        expected.update({("RETENTION", motif, 1, "unary"): self.config["retention_count"]
                         for motif in contract.MOTIFS})
        self.assertEqual(dict(cohorts), expected)

    def test_discovery_executes_every_registered_trace_and_only_train_dev_teachers(self):
        with mock.patch.object(core, "exact_log_boundary", wraps=core.exact_log_boundary) as exact:
            data = m.build_dataset(contract.fixture_configuration())
        calls = exact.call_args_list
        self.assertEqual(len(calls), len(contract.discovery_trace()) + 2)
        self.assertEqual([call.args[0] for call in calls[:-2]], contract.discovery_trace())
        self.assertTrue(all(call.args[1].shape == (1, core.FEATURE_DIM) for call in calls[:-2]))
        self.assertEqual(calls[-2].args[1].shape, (self.config["train_count"], core.FEATURE_DIM))
        self.assertEqual(calls[-1].args[1].shape, (self.config["dev_count"], core.FEATURE_DIM))
        self.assertEqual(data["record"]["selection"], contract.selection_record())
        self.assertEqual([row["motif"] for row in data["record"]["discovery"]], contract.discovery_trace())
        for motif in contract.MOTIFS:
            self.assertEqual(data["record"]["motif_registry"][motif]["schedule"]["factor_add_entries"],
                             contract.OPERATION_COUNTS[motif])

    def test_discovery_rejects_a_changed_schedule_cost(self):
        original = core.schedule_summary

        def incorrect(motif):
            result = original(motif)
            result["factor_add_entries"] += 1
            return result

        with mock.patch.object(core, "schedule_summary", side_effect=incorrect):
            with self.assertRaisesRegex(ValueError, "operation count"):
                m.build_dataset(contract.fixture_configuration())

    def test_provenance_binding_is_reproducible_and_contains_no_timing_or_numeric_payload(self):
        rebuilt = m.build_dataset(contract.fixture_configuration())
        self.assertEqual(self.dataset["record"], rebuilt["record"])
        self.assertEqual(self.dataset["binding"], contract.digest(self.dataset["record"]))
        self.assertEqual(self.dataset["binding"], rebuilt["binding"])
        self.assertEqual(self.dataset["record"]["specification_digest"],
                         contract.digest(contract.specification()))
        self.assertNotIn("preparation_seconds", self.dataset["record"])
        self.assertEqual(set(self.dataset["preparation_seconds"]),
                         {"discovery", "train_teacher_and_data", "dev_teacher_and_data",
                          "case_generation", "total"})
        self.assertTrue(all(math.isfinite(value) and value >= 0
                            for value in self.dataset["preparation_seconds"].values()))
        self.assertTrue(contract.canonical_bytes(self.dataset["record"]))
        for name, descriptor in self.dataset["record"]["arrays"].items():
            self.assertEqual(set(descriptor), {"shape", "dtype", "sha256"})
            self.assertEqual(descriptor, m.array_descriptor(self.dataset[name]))
        for case, record in zip(self.dataset["cases"], self.dataset["record"]["cases"]):
            self.assertEqual(record["features"], m.array_descriptor(case["features"]))
            self.assertEqual(record["outer"], m.array_descriptor(case["outer"]))

    def test_ids_and_numeric_streams_are_disjoint_across_splits_and_cases(self):
        cases = self.dataset["cases"]
        identities = [case["id"] for case in cases]
        identities.extend(row["id"] for row in self.dataset["record"]["discovery"])
        self.assertEqual(len(identities), len(set(identities)))
        self.assertTrue(all(len(identity) == 64 for identity in identities))
        feature_hashes = [m.array_descriptor(row)["sha256"]
                          for name in ("train_x", "dev_x") for row in self.dataset[name]]
        feature_hashes.extend(m.array_descriptor(row)["sha256"]
                              for case in cases for row in case["features"])
        self.assertEqual(len(feature_hashes), len(set(feature_hashes)))
        left = m.outer_log_factor("invented-domain-a", "TRAIN", "case-1", "unary")
        other_domain = m.outer_log_factor("invented-domain-b", "TRAIN", "case-1", "unary")
        other_split = m.outer_log_factor("invented-domain-a", "DEV", "case-1", "unary")
        self.assertFalse(np.array_equal(left, other_domain))
        self.assertFalse(np.array_equal(left, other_split))
        np.testing.assert_array_equal(left, m.outer_log_factor("invented-domain-a", "TRAIN", "case-1", "unary"))

    def test_outer_templates_have_exact_registered_interaction_scopes(self):
        bits = (np.arange(8)[:, None] >> np.array([2, 1, 0])) & 1
        spin = 2 * bits - 1
        subsets = [subset for width in range(4) for subset in itertools.combinations(range(3), width)]
        basis = np.stack([np.prod(spin[:, subset], axis=1) if subset else np.ones(8)
                          for subset in subsets])
        allowed = {"unary": {(0,), (1,), (2,)},
                   "pair_cycle": {(0,), (1,), (2,), (0, 1), (0, 2), (1, 2)},
                   "triple": {(0,), (1,), (2,), (0, 1, 2)}}
        for template, scopes in allowed.items():
            with self.subTest(template=template):
                outer = m.outer_log_factor("invented-topology", "AUTHOR", "case-a", template)
                coefficients = basis @ outer / 8
                for subset, coefficient in zip(subsets, coefficients):
                    if subset not in scopes:
                        self.assertAlmostEqual(float(coefficient), 0., places=14)
                    else:
                        self.assertGreater(abs(float(coefficient)), 1e-8)
        for name in ("train_outer", "dev_outer"):
            for outer in self.dataset[name]:
                coefficients = basis @ outer / 8
                for subset, coefficient in zip(subsets, coefficients):
                    if len(subset) != 1:
                        self.assertAlmostEqual(float(coefficient), 0., places=14)
                    else:
                        self.assertLessEqual(abs(float(coefficient)), .8)

    def test_concentrated_context_balances_all_boundary_assignments(self):
        favored = []
        for index in range(16):
            outer = m.outer_log_factor("invented-concentrated", "AUTHOR", f"case-{index}",
                                       "concentrated", index)
            favored.append(int(np.argmax(outer)))
            self.assertEqual(float(outer.max()), 6.)
            self.assertEqual(int(np.count_nonzero(outer == -6.)), 7)
            self.assertTrue((np.exp(outer) > 0).all())
        self.assertEqual(favored, list(range(8)) * 2)

    def test_permutations_are_complete_bijections_and_self_feed_inputs_are_available(self):
        self.assertEqual(set(m.PORT_PERMUTATIONS), set(itertools.permutations(range(3))))
        for case in self.dataset["cases"]:
            self.assertEqual(case["features"].shape, (case["depth"], core.FEATURE_DIM))
            self.assertEqual(len(case["permutations"]), case["depth"] - 1)
            for order in case["permutations"]:
                self.assertEqual(sorted(order), [0, 1, 2])
            self.assertEqual(case["outer"].shape, (8,))
            self.assertTrue(np.isfinite(case["features"]).all())

    def test_descriptors_are_portable_and_detect_numeric_or_shape_mutation(self):
        values = np.arange(24, dtype=np.float64).reshape(3, 8)
        descriptor = m.array_descriptor(values)
        self.assertEqual(descriptor["dtype"], "<f8")
        self.assertEqual(descriptor, m.array_descriptor(values.astype(">f8")))
        self.assertEqual(descriptor, m.array_descriptor(values[:, ::-1][:, ::-1]))
        changed = values.copy()
        changed[1, 2] += .125
        self.assertNotEqual(descriptor["sha256"], m.array_descriptor(changed)["sha256"])
        self.assertNotEqual(descriptor, m.array_descriptor(values.reshape(8, 3)))
        for invalid in (np.array([np.nan]), np.array([np.inf]), np.array([1j])):
            with self.assertRaises(ValueError):
                m.array_descriptor(invalid)

    def test_finalize_queries_every_retained_bit_and_preserves_log_normalizer(self):
        weights = np.arange(1., 9.)
        outer = np.array([2., 1., 3., 1., 2., 1., 1., 4.])
        result = m.finalize(np.log(weights), np.log(outer))
        combined = weights * outer
        bits = (np.arange(8)[:, None] >> np.array([2, 1, 0])) & 1
        self.assertAlmostEqual(result["log_z"], math.log(float(combined.sum())))
        np.testing.assert_allclose(result["marginal"], (combined @ bits) / combined.sum(),
                                   rtol=0, atol=1e-15)
        shifted = m.finalize(np.log(weights) + 900., np.log(outer))
        self.assertAlmostEqual(shifted["log_z"], result["log_z"] + 900.)
        np.testing.assert_allclose(shifted["marginal"], result["marginal"], rtol=0, atol=2e-14)
        huge = m.finalize(np.full(8, 1e100), np.zeros(8))
        self.assertEqual(huge["marginal"], [.5, .5, .5])
        for invalid in (np.zeros(7), np.zeros((1, 8)), np.full(8, np.nan)):
            with self.assertRaises(ValueError):
                m.finalize(invalid, np.zeros(8))

    def test_import_does_not_construct_data_and_native_entry_is_only_mocked(self):
        with mock.patch.object(core, "generate_features", side_effect=AssertionError("unexpected generation")):
            with mock.patch.object(core, "exact_log_boundary", side_effect=AssertionError("unexpected teacher")):
                importlib.reload(m)
        with mock.patch.object(m, "_discovery", side_effect=RuntimeError("native intercepted")) as discovery:
            with self.assertRaisesRegex(RuntimeError, "native intercepted"):
                m.build_dataset()
        self.assertEqual(discovery.call_args.args[0], contract.native_configuration())
        config = contract.fixture_configuration()
        with mock.patch.object(m, "_discovery", side_effect=RuntimeError("fixture intercepted")):
            with self.assertRaisesRegex(RuntimeError, "fixture intercepted"):
                m.build_dataset(config)
        self.assertEqual(config, contract.fixture_configuration())


if __name__ == "__main__":
    unittest.main()
