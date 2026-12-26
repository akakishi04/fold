"""C366 invented fixtures only. No native case construction in these tests."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05 import c366_positive_transfer as transfer
from fold_lm.v05_benchmarks import c364_factor_graph as graph
from fold_lm.v05_benchmarks import c364_local_operator_contract as legacy
from fold_lm.v05_benchmarks import c366_structured_operator_contract as c
from fold_lm.v05_benchmarks import c366_structured_operator_data as data
from fold_lm.v05_benchmarks import c366_structured_operator_evidence as evidence
from fold_lm.v05_benchmarks import c366_structured_operator_experiment as experiment


class StructuredOperatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.folder = cls.root / "science"
        cls.head = "d" * 40
        cls.cfg = c.fixture_configuration()
        cls.dataset = data.build_dataset(cls.cfg)
        cls.seed = cls.cfg["seeds"][0]
        cls.cases = cls.dataset["cases"][cls.seed]
        cls.events = []
        cls.receipt = experiment.run_fixture(cls.root, cls.folder, cls.head,
                                             lambda name, obj: cls.events.append((name, obj)))
        cls.evaluations = json.loads((cls.folder / "evaluations.json").read_bytes())
        cls.resources = json.loads((cls.folder / "resources.json").read_bytes())

    def analyze(self, evaluations, resources=None):
        return evidence.analyze(self.dataset, self.head, evaluations,
                                self.resources if resources is None else resources, replay=False)

    def test_contract_keeps_original_thresholds_and_fixes_prospective_counts(self):
        original = legacy.specification()["gates"]
        self.assertEqual(c.gates(), {k: original[k] for k in c.gates()})
        self.assertEqual(c.expected_work(), dict(tasks=51840, local_calls=114048,
            exact_calls=88704, kernel_builds=25344, cluster1_builds=12672, cluster2_builds=12672,
            conditional_oracle_calls=8448, final_queries=51840))
        self.assertEqual(c.expected_work(phase="verifier"), dict(tasks=17280, local_calls=38016,
            exact_calls=29568, kernel_builds=8448, cluster1_builds=4224, cluster2_builds=4224,
            conditional_oracle_calls=8448, final_queries=17280))
        self.assertTrue(set(c.native_configuration()["seeds"]).isdisjoint(legacy.SEEDS))
        self.assertNotEqual(c.native_configuration()["domain"], legacy.native_configuration()["domain"])
        for change in (dict(fixture=False), dict(cases_per_template=True), dict(seeds=[910366.0])):
            with self.assertRaises(ValueError):
                c.validate_configuration(dict(self.cfg, **change))

    def test_dataset_is_seed_bound_and_contains_no_teachers_or_training(self):
        self.assertEqual(self.dataset["binding"], data.build_dataset(self.cfg)["binding"])
        self.assertEqual(len(self.cases), 30)
        self.assertEqual(len({row["id"] for row in self.cases}), 30)
        self.assertEqual({r["split"] for r in self.cases}, {"RETENTION", "TEST"})
        for case in self.cases:
            self.assertFalse(case["features"].flags.writeable)
            self.assertFalse(case["outer"].flags.writeable)
            self.assertNotIn("target", case)
            self.assertEqual(len(case["permutations"]), case["depth"] - 1)
            self.assertTrue(all(sorted(order) == [0, 1, 2] for order in case["permutations"]))
        first = self.cases[0]
        other = data._case(self.cfg, self.seed + 1, first["split"], first["motif"],
                           first["depth"], first["template"], first["index"])
        self.assertNotEqual(other["id"], first["id"])
        self.assertFalse(np.array_equal(other["features"], first["features"]))

    def test_cold_exact_plans_match_frozen_reference_and_do_not_share_storage(self):
        owners = {arm: experiment.compile_plan(arm) for arm in c.ARMS}
        self.assertFalse(np.shares_memory(owners["cluster1"][1], owners["cluster2"][1]))
        for motif in c.MOTIFS:
            case = next(r for r in self.cases if r["motif"] == motif and r["depth"] == 1)
            expected = graph.exact_log_boundary(motif, case["features"])
            np.testing.assert_allclose(expected, graph.brute_log_boundary(motif, case["features"]),
                                       rtol=0, atol=2e-13)
            for arm in c.ARMS:
                if arm != "exact" and motif == c.SELECTED:
                    self.assertNotIn(motif, owners[arm][0])
                    continue
                result = experiment.execute_case(case, arm, owners[arm])
                self.assertEqual(result["kernel_builds"], 0)
                np.testing.assert_array_equal(result["outputs"], expected)
                if arm != "exact":
                    self.assertIsNot(owners[arm][0][motif], owners["exact"][0][motif])

    def test_each_step_gets_own_prior_and_builds_an_incoming_independent_kernel(self):
        case = next(r for r in self.cases if r["motif"] == c.SELECTED and r["depth"] == 4)
        plan = experiment.compile_plan("cluster1")
        seen = []
        original = transfer.predict

        def capture(features, arm, tables):
            seen.append(features.copy())
            return original(features, arm, tables)

        with patch.object(transfer, "predict", capture), patch.object(
                graph, "_execute", side_effect=AssertionError("unexpected fallback")):
            result = experiment.execute_case(case, "cluster1", plan)
        self.assertEqual(len(seen), case["depth"])
        np.testing.assert_array_equal(seen[0], case["features"][:1])
        for step in range(1, 4):
            previous = np.asarray(result["outputs"][step - 1:step])
            expected = graph.permute_boundary_table(previous, case["permutations"][step - 1])
            np.testing.assert_array_equal(seen[step][:, 26:], expected)
            np.testing.assert_array_equal(seen[step][:, :26], case["features"][step:step + 1, :26])

    def test_producer_emits_complete_passes_with_each_arm_in_each_position(self):
        self.assertEqual([name for name, _ in self.events],
                         ["c366_dataset_ready"] + ["c366_pass_complete"] * 3
                         + ["c366_scientific_summary", "c366_science_elapsed_seconds"])
        rows = self.evaluations["records"]
        self.assertEqual(len(rows), c.expected_work(self.cfg)["tasks"])
        for case in self.cases:
            orders = [[row["arm"] for row in rows if row["repeat"] == i and row["case_id"] == case["id"]]
                      for i in range(c.PASSES)]
            self.assertTrue(all(set(column) == set(c.ARMS) for column in zip(*orders)))
        self.assertTrue(all(row["wall_ns"] > 0 for row in rows))

    def test_replay_counts_recompute_original_tasks_without_new_timings(self):
        with patch.object(experiment, "measure", side_effect=AssertionError("re-timing forbidden")), \
                patch.object(experiment, "execute_case", wraps=experiment.execute_case) as execute, \
                patch.object(graph, "exact_log_boundary", wraps=graph.exact_log_boundary) as oracle, \
                patch.object(transfer, "log_kernel", wraps=transfer.log_kernel) as kernel:
            summary = evidence.verify_fixture_outputs(self.root, self.folder, self.head)
        self.assertEqual(summary, self.receipt["summary"])
        self.assertEqual(execute.call_count, summary["verifier_work"]["tasks"])
        self.assertEqual(oracle.call_count, summary["verifier_work"]["conditional_oracle_calls"])
        self.assertEqual(kernel.call_count, summary["verifier_work"]["kernel_builds"])
        self.assertEqual(summary["resources"], self.resources)
        self.assertEqual(len(summary["quality"]), 20)
        self.assertEqual(summary["exact_dispatch_control_trajectories"], 40)
        self.assertTrue(all(row["kernel_builds"] == row["depth"] for row in summary["quality"]))

    def test_quality_oracle_sees_actual_prior_and_uses_per_case_maxima(self):
        primary, _, counters, _, _ = evidence._check_tasks(
            self.dataset, self.evaluations["records"], {}, False)
        case = next(r for r in self.cases if r["motif"] == c.SELECTED and r["depth"] == 4)
        selected = primary[case["id"], "cluster1"]
        selected[-4:-1] = primary[case["id"], "exact"][-4:-1] + [0, 0.035, 0]
        captured = []
        oracle = graph.exact_log_boundary

        def track(motif, features):
            if np.array_equal(features[0, :26], case["features"][1, :26]):
                captured.append(features[0, 26:].copy())
            return oracle(motif, features)

        with patch.object(graph, "exact_log_boundary", track):
            metrics, _ = evidence._quality(self.dataset, primary, counters)
        expected = graph.permute_boundary_table(selected[:8].reshape(1, 8), case["permutations"][0])[0]
        np.testing.assert_array_equal(captured[0], expected)
        row = next(r for r in metrics if r["arm"] == "cluster1" and r["depth"] == case["depth"]
                   and r["template"] == case["template"])
        self.assertAlmostEqual(row["probability_error_mean"], 0.035)
        self.assertFalse(row["quality_gate"])

    def test_cost_gate_pools_all_passes_and_charges_each_arm_setup(self):
        times = {(self.seed, arm, i): [100 if arm == "exact" else (20, 100, 180)[i]] * 27
                 for arm in c.ARMS for i in range(3)}
        setup = {(self.seed, arm): 500 for arm in c.ARMS}
        result = evidence.costs(self.cfg, times, setup)[0]
        self.assertEqual(result["inference_ratios_by_pass"], [0.2, 1.0, 1.8])
        self.assertEqual(result["amortized_ratio"], 1.0)
        self.assertFalse(result["cost_gate"])
        for i in range(3):
            times[self.seed, "cluster1", i] = [90] * 27
        self.assertTrue(evidence.costs(self.cfg, times, setup)[0]["cost_gate"])
        setup[self.seed, "cluster1"] = 6_000_000
        self.assertFalse(evidence.costs(self.cfg, times, setup)[0]["cost_gate"])
        times[self.seed, "exact", 1].pop()
        with self.assertRaises(ValueError):
            evidence.costs(self.cfg, times, setup)

    def test_joint_decision_uses_priority_and_all_quality_and_cost_rows(self):
        quality = [dict(arm=arm, quality_gate=True) for arm in c.CANDIDATES for _ in range(2)]
        timing = [dict(arm=arm, cost_gate=True) for arm in c.CANDIDATES for _ in range(2)]
        self.assertEqual(evidence.decision(quality, timing)[0], "cluster1")
        quality[1]["quality_gate"] = False
        self.assertEqual(evidence.decision(quality, timing)[0], "cluster2")
        timing[-1]["cost_gate"] = False
        self.assertEqual(evidence.decision(quality, timing)[0], "exact")

    def test_valid_negative_is_preserved_when_both_candidates_miss_cost(self):
        evaluations = copy.deepcopy(self.evaluations)
        for row in evaluations["records"]:
            row["wall_ns"] = 20 if row["arm"] == "exact" else 50
        resources = copy.deepcopy(self.resources)
        for setup in resources["setups"]:
            setup["setup_ns"] = 500
        summary = self.analyze(evaluations, resources)
        self.assertEqual((summary["status"], summary["candidate"]), ("FAIL", "exact"))
        self.assertTrue(summary["scientific_execution_valid"])
        self.assertFalse(summary["production_adoption"])

    def test_missing_reordered_fallback_and_inconsistent_repeats_rejected(self):
        for defect in ("missing", "order", "fallback", "replay", "invalid", "timing"):
            evaluations = copy.deepcopy(self.evaluations)
            rows = evaluations["records"]
            if defect == "missing":
                rows.pop()
            elif defect == "order":
                rows[0], rows[1] = rows[1], rows[0]
            elif defect == "fallback":
                rows[1].update(exact_calls=1, kernel_builds=0)
            elif defect == "replay":
                rows[-1]["outputs"][0][0] += 0.1
            elif defect == "timing":
                rows[0]["wall_ns"] = 0
            else:
                rows[0]["log_z"] = float("nan")
            with self.subTest(defect=defect), self.assertRaises(ValueError):
                self.analyze(evaluations)

    def test_coordinated_wrong_trajectory_with_new_hashes_fails_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = shutil.copytree(self.folder, root / "science")
            records = copy.deepcopy(self.evaluations)
            for row in records["records"]:
                if row["case_id"] == self.cases[0]["id"] and row["arm"] == "cluster1":
                    row["outputs"][0][0] += 0.01
            summary = self.analyze(records)
            for name, value in (("evaluations.json", records), ("summary.json", summary)):
                (folder / name).write_bytes(c.canonical_bytes(value))
            files = [evidence._descriptor(root, folder / name) for name in c.science_file_names()[:-1]]
            (folder / "artifact-manifest.json").write_bytes(c.canonical_bytes(evidence._manifest(summary, files)))
            files.append(evidence._descriptor(root, folder / "artifact-manifest.json"))
            receipt = evidence._receipt(summary, files, self.receipt["science_seconds"])
            (folder / "receipt.json").write_bytes(c.canonical_bytes(receipt))
            with self.assertRaisesRegex(ValueError, "independent replay"):
                evidence.verify_fixture_outputs(root, folder, self.head)

    def test_stale_dataset_extra_files_wrong_head_and_fixture_native_mix_rejected(self):
        with self.assertRaises(ValueError):
            evidence.verify_outputs(self.root, self.folder, self.head)
        with self.assertRaises(ValueError):
            evidence.verify_fixture_outputs(self.root, self.folder, "e" * 40)
        with self.assertRaises(ValueError):
            experiment.run_fixture(self.root, self.folder, self.head)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = shutil.copytree(self.folder, root / "science")
            extra = folder / "extra.json"
            extra.write_bytes(b"{}")
            with self.assertRaises(ValueError):
                evidence.verify_fixture_outputs(root, folder, self.head)
            extra.unlink()
            path = folder / "dataset.json"
            saved = json.loads(path.read_bytes())
            saved["cases"][0]["features"]["sha256"] = "0" * 64
            path.write_bytes(c.canonical_bytes(saved))
            with self.assertRaises(ValueError):
                evidence.verify_fixture_outputs(root, folder, self.head)
