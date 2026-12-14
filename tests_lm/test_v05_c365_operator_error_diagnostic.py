"""C365 arithmetic, writer semantics and complete invented saved evidence.

The C364 helper fabricates numeric trajectories tagged as fixtures.  It never
trains a model, and these cases cannot be accepted by the native C365 reader.
"""
from __future__ import annotations

import copy
import hashlib
import itertools
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import numpy as np

from fold_lm.v05_benchmarks import c364_factor_graph as graph
from fold_lm.v05_benchmarks import c364_local_operator_contract as parent_contract
from fold_lm.v05_benchmarks import c364_local_operator_evidence as parent_evidence
from fold_lm.v05_benchmarks import c364_operator_data as parent_data
from fold_lm.v05_benchmarks import c365_operator_error_diagnostic as diagnostic
from tests_lm.test_v05_c364_local_operator_evidence import fixture_payloads, save_fixture


HEAD = "c" * 40


class C365OperatorErrorDiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset = parent_data.build_dataset(parent_contract.fixture_configuration())
        cls.payloads = fixture_payloads(cls.dataset)

    def save_parent(self, root, relative="runs/invented-c364-parent", payloads=None):
        folder = root / relative
        save_fixture(root, folder, self.payloads if payloads is None else payloads, self.dataset)
        return folder

    def load(self, root, folder):
        return diagnostic.load_parent(root, fixture=True, parent_folder=folder)

    def test_complete_walsh_basis_preserves_c364_boundary_port_order(self):
        spins = np.asarray(list(itertools.product((-1.0, 1.0), repeat=3)))
        coefficients = np.array([.3, .4, -.5, .6, .7, -.8, .9, -1.0])
        table = np.full(8, coefficients[0])
        for value, ports in zip(coefficients[1:], diagnostic.COEFFICIENT_PORTS[1:]):
            table += value * np.prod(spins[:, ports], axis=1)
        np.testing.assert_allclose(diagnostic.walsh_coefficients(table), coefficients, rtol=0, atol=1e-15)
        np.testing.assert_allclose(diagnostic.walsh_table(coefficients), table, rtol=0, atol=1e-15)
        for port in range(3):
            coefficient = np.zeros(8)
            coefficient[port + 1] = .4
            query = parent_data.finalize(diagnostic.walsh_table(coefficient), np.zeros(8))
            expected = [.5] * 3
            expected[port] = 1 / (1 + np.exp(-.8))
            np.testing.assert_allclose(query["marginal"], expected, rtol=0, atol=1e-15)

    def test_parseval_local_inherited_and_signed_interference_are_retained(self):
        exact = diagnostic.walsh_table(np.arange(8, dtype=float) / 20)
        inherited = diagnostic.walsh_table(np.array([.1, -.2, .3, -.4, .5, -.6, .7, -.8]))
        conditional = exact + inherited
        component = diagnostic.error_components(exact, conditional, exact)
        np.testing.assert_allclose(component["coefficients"]["local"],
                                   -np.asarray(component["coefficients"]["inherited"]), atol=1e-15)
        np.testing.assert_allclose(component["energies"]["total"], np.zeros(4), atol=1e-15)
        self.assertTrue(all(value < 0 for value in component["energies"]["cross"]))
        np.testing.assert_allclose(np.asarray(component["energies"]["local"])
                                   + component["energies"]["inherited"] + component["energies"]["cross"],
                                   component["energies"]["total"], rtol=0, atol=1e-15)

    def test_all_sixteen_masks_repair_exactly_the_registered_orders(self):
        predicted = np.linspace(-.7, .7, 8)
        coefficients = np.arange(1, 9, dtype=float) / 20
        before = predicted.copy()
        for mask in range(16):
            table = diagnostic.repaired_final_table(predicted, coefficients, mask)
            removed = diagnostic.walsh_coefficients(predicted - table)
            expected = [value if mask & (1 << len(ports)) else 0.0
                        for value, ports in zip(coefficients, diagnostic.COEFFICIENT_PORTS)]
            np.testing.assert_allclose(removed, expected, rtol=0, atol=1e-15)
        np.testing.assert_array_equal(predicted, before)
        reference = parent_data.finalize(predicted, np.arange(8, dtype=float) / 10)
        scalar = parent_data.finalize(diagnostic.repaired_final_table(predicted, coefficients, 1),
                                     np.arange(8, dtype=float) / 10)
        np.testing.assert_allclose(reference["marginal"], scalar["marginal"], rtol=0, atol=1e-15)
        self.assertAlmostEqual(reference["log_z"] - scalar["log_z"], coefficients[0], places=14)

    def test_full_local_repair_can_worsen_query_error_by_removing_cancellation(self):
        exact = np.zeros(8)
        conditional = diagnostic.walsh_table([0, .4, 0, 0, 0, 0, 0, 0])
        component = diagnostic.error_components(exact, conditional, exact)
        none = diagnostic.repaired_final_table(exact, component["coefficients"]["local"], 0)
        all_local = diagnostic.repaired_final_table(exact, component["coefficients"]["local"], 15)
        np.testing.assert_allclose(all_local, conditional, rtol=0, atol=1e-15)
        q_exact = parent_data.finalize(exact, np.zeros(8))["marginal"]
        q_none = parent_data.finalize(none, np.zeros(8))["marginal"]
        q_all = parent_data.finalize(all_local, np.zeros(8))["marginal"]
        np.testing.assert_array_equal(q_none, q_exact)
        self.assertGreater(float(np.max(np.abs(np.asarray(q_all) - q_exact))), .1)
        # A nontrivial strict subset can pass while the empty and full masks fail.
        conditional = diagnostic.walsh_table([0, .5, 0, 0, 0, 0, 0, 0])
        predicted = diagnostic.walsh_table([0, 0, 0, 0, 1, 0, 0, 0])
        component = diagnostic.error_components(predicted, conditional, exact)
        reference = parent_data.finalize(exact, np.zeros(8))
        success = []
        for mask in diagnostic.MASKS:
            query = parent_data.finalize(diagnostic.repaired_final_table(
                predicted, component["coefficients"]["local"], mask), np.zeros(8))
            probability = float(np.max(np.abs(np.asarray(query["marginal"]) - reference["marginal"])))
            logz = abs(query["log_z"] - reference["log_z"])
            if diagnostic._task_metrics([probability], [logz])["task_thresholds_satisfied"]:
                success.append(mask)
        self.assertNotIn(0, success)
        self.assertIn(4, success)
        self.assertNotIn(15, success)
        self.assertEqual(diagnostic.minimal_successful_masks(success), [4])

    def test_minimal_masks_use_subset_order_and_do_not_assume_monotonic_success(self):
        self.assertEqual(diagnostic.minimal_successful_masks([15, 12, 3, 4, 7, 8]), [3, 4, 8])
        self.assertEqual(diagnostic.minimal_successful_masks([3, 12]), [3, 12])
        self.assertEqual(diagnostic.minimal_successful_masks([15, 0]), [0])
        self.assertEqual(diagnostic.minimal_successful_masks([]), [])
        for values in ([1, 1], [True], [-1], [16]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                diagnostic.minimal_successful_masks(values)

    def test_nonfinite_wrong_shape_and_invalid_masks_are_rejected(self):
        for table in ([0.0] * 7, [0.0] * 7 + [float("nan")], [float("inf")] * 8,
                      [True] * 8, ["0"] * 8):
            with self.subTest(table=table), self.assertRaises(ValueError):
                diagnostic.walsh_coefficients(table)
        for mask in (True, 1.0, -1, 16):
            with self.subTest(mask=mask), self.assertRaises(ValueError):
                diagnostic.repaired_final_table(np.zeros(8), np.zeros(8), mask)

    def test_native_work_is_derived_from_the_frozen_parent_cohort(self):
        work = diagnostic.expected_work()
        self.assertEqual(work["selected_trajectories"], 3840)
        self.assertEqual(work["conditional_oracle_calls"], 8448)
        self.assertEqual(work["repair_queries"], 61440)
        self.assertEqual(work["exact_reference_queries"], 3840)
        self.assertEqual(sum(value for key, value in work.items() if key not in (
            "selected_trajectories", "conditional_oracle_calls", "repair_queries", "exact_reference_queries")), 0)
        spec = diagnostic.specification()
        self.assertEqual(spec["repair_masks"], list(range(16)))
        self.assertEqual(spec["work"], work)
        self.assertEqual(sum(row[1] for row in diagnostic.PARENT_FILES), 22945606)
        parent_gates = parent_contract.specification()["gates"]
        self.assertEqual(spec["task_thresholds"], {key: parent_gates[key] for key in spec["task_thresholds"]})

    def test_native_parent_rejects_invented_raw_bytes_before_semantic_verification(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.save_parent(root, diagnostic.PARENT_FOLDER)
            with mock.patch.object(parent_evidence, "verify_outputs") as verifier:
                with self.assertRaisesRegex(ValueError, "published C364 eight-file"):
                    diagnostic.load_parent(root)
                verifier.assert_not_called()

    def test_fixture_parent_verifier_needs_no_neural_library_and_preserves_raw_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            parent = self.save_parent(root)
            before = {p.name: p.read_bytes() for p in parent.iterdir()}
            with mock.patch.dict("sys.modules", {"torch": None, "fold_lm.v05.local_operator_consolidation": None}):
                bundle = self.load(root, parent)
                analyzed = diagnostic.analyze_parent(bundle, HEAD)
            self.assertEqual(before, {p.name: p.read_bytes() for p in parent.iterdir()})
            self.assertEqual(analyzed["summary"]["status"], "COMPLETE")
            self.assertTrue(analyzed["summary"]["test_fixture"])
            self.assertFalse(analyzed["summary"]["production_adoption"])

    def test_saved_prior_oracle_counts_and_final_only_repairs_match_writer_semantics(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bundle = self.load(root, self.save_parent(root))
            saved = diagnostic.canonical_bytes(bundle["evaluations"])
            with mock.patch.object(graph, "exact_log_boundary", wraps=graph.exact_log_boundary) as oracle, \
                 mock.patch.object(parent_data, "finalize", wraps=parent_data.finalize) as finalize:
                analyzed = diagnostic.analyze_parent(bundle, HEAD)
            work = diagnostic.expected_work(parent_contract.fixture_configuration())
            self.assertEqual(oracle.call_count, work["conditional_oracle_calls"])
            self.assertEqual(finalize.call_count, work["repair_queries"] + work["exact_reference_queries"])
            self.assertEqual(work, analyzed["summary"]["work"])
            self.assertEqual(saved, diagnostic.canonical_bytes(bundle["evaluations"]))
            self.assertEqual(len(analyzed["records"]["records"]), 20)
            self.assertEqual(len(analyzed["summary"]["task_metrics"]), 20 * 16)
            row = next(r for r in analyzed["records"]["records"] if r["depth"] == 4)
            for step in range(4):
                self.assertAlmostEqual(row["steps"][step]["local_coefficients"][0], .01, places=12)
                self.assertAlmostEqual(row["steps"][step]["inherited_coefficients"][0], step * .01, places=12)
            all_local = row["repairs"][15]
            self.assertAlmostEqual(all_local["log_z"] - row["exact_reference"]["log_z"], .03, places=12)
            np.testing.assert_allclose(all_local["log_table"], row["steps"][-1]["conditional_log_table"], atol=1e-12)

    def test_full_local_endpoint_can_leave_all_strata_without_a_successful_mask(self):
        changed = copy.deepcopy(self.payloads)
        by_id = {case["id"]: case for case in self.dataset["cases"]}
        for row in changed["evaluations"]["records"]:
            if row["neural_calls"]:
                case = by_id[row["case_id"]]
                row["outputs"] = [(np.asarray(table) + .24 * (step + 1)).tolist()
                                  for step, table in enumerate(row["outputs"])]
                row.update(parent_data.finalize(row["outputs"][-1], case["outer"]))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bundle = self.load(root, self.save_parent(root, payloads=changed))
            summary = diagnostic.analyze_parent(bundle, HEAD)["summary"]
        depth_four = [r for r in summary["minimal_masks"] if r["depth"] == 4]
        self.assertTrue(depth_four)
        self.assertTrue(all(not r["successful_masks"] for r in depth_four))
        self.assertTrue(all(not r["minimal_all_strata_masks"] for r in summary["arm_masks"]))
        self.assertTrue(all(not r["indispensable_defined"] and r["indispensable_orders"] == []
                            for r in summary["arm_masks"]))
        self.assertEqual(summary["status"], "COMPLETE")

    def test_fixture_roundtrip_is_independent_saved_reconstruction_without_models(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            parent = self.save_parent(root)
            folder = root / "runs" / "invented-c365-diagnosis"
            with mock.patch.dict("sys.modules", {"torch": None, "fold_lm.v05.local_operator_consolidation": None}):
                receipt = diagnostic.run_fixture(root, folder, HEAD, parent)
                checked = diagnostic.verify_fixture_outputs(root, folder, HEAD)
            self.assertEqual(checked, receipt["summary"])
            self.assertEqual(receipt["summary_sha256"], diagnostic.digest(checked))
            self.assertEqual({p.name for p in folder.iterdir()}, set(diagnostic.science_file_names()) | {"receipt.json"})
            with self.assertRaisesRegex(ValueError, "fixture evidence"):
                diagnostic.verify_outputs(root, folder, HEAD)
            with self.assertRaisesRegex(ValueError, "exclusive fresh"):
                diagnostic.run_fixture(root, folder, HEAD, parent)

    def test_saved_diagnostic_tamper_is_rejected_even_after_rehashing_its_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            parent = self.save_parent(root)
            folder = root / "runs" / "invented-c365-diagnosis"
            diagnostic.run_fixture(root, folder, HEAD, parent)
            records_path = folder / "diagnosis-records.json"
            value = parent_evidence._read_json(records_path)
            value["records"][0]["repairs"][0]["probability_error"] += .001
            records_path.write_bytes(diagnostic.canonical_bytes(value))
            manifest_path = folder / "artifact-manifest.json"
            manifest = parent_evidence._read_json(manifest_path)
            manifest["files"] = [diagnostic._descriptor(root, folder / name)
                                 for name in diagnostic.science_file_names()[:2]]
            manifest_path.write_bytes(diagnostic.canonical_bytes(manifest))
            receipt_path = folder / "receipt.json"
            receipt = parent_evidence._read_json(receipt_path)
            receipt["files"] = [diagnostic._descriptor(root, folder / name) for name in diagnostic.science_file_names()]
            receipt_path.write_bytes(diagnostic.canonical_bytes(receipt))
            with self.assertRaisesRegex(ValueError, "independently recomputed"):
                diagnostic.verify_fixture_outputs(root, folder, HEAD)

    def test_parent_hash_mismatch_and_extra_child_artifact_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            parent = self.save_parent(root)
            models = parent / "models.json"
            original = models.read_bytes()
            models.write_bytes(original + b" ")
            with self.assertRaises(ValueError):
                self.load(root, parent)
            models.write_bytes(original)
            folder = root / "runs" / "invented-c365-diagnosis"
            diagnostic.run_fixture(root, folder, HEAD, parent)
            (folder / "extra.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "exact saved artifact closure"):
                diagnostic.verify_fixture_outputs(root, folder, HEAD)

    def test_evaluation_bundle_mutation_is_not_silently_analyzed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bundle = self.load(root, self.save_parent(root))
            bundle["evaluations"]["records"][0]["outputs"][0][0] += .01
            with self.assertRaisesRegex(ValueError, "evaluations unchanged"):
                diagnostic.analyze_parent(bundle, HEAD)

    def test_parent_input_hash_callback_and_public_identities_are_explicit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = self.save_parent(root)
            calls = []
            def hash_file(path):
                calls.append(Path(path).name)
                return hashlib.sha256(Path(path).read_bytes()).hexdigest()
            bundle = diagnostic.load_parent(root, hash_file, fixture=True, parent_folder=folder)
            self.assertEqual(len(calls), 2 * len(diagnostic.PARENT_FILES))
            self.assertEqual(bundle["parent_publication"], "INVENTED_FIXTURE")
            self.assertTrue(bundle["test_fixture"])
            self.assertEqual(len(bundle["parent_inputs"]), 8)


if __name__ == "__main__":
    unittest.main()
