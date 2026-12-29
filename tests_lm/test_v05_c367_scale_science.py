"""C367 invented fixtures only. No native TEST construction or timing."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import c367_scale_contract as c
from fold_lm.v05_benchmarks import c367_scale_data as data
from fold_lm.v05_benchmarks import c367_scale_evidence as evidence
from fold_lm.v05_benchmarks import c367_scale_experiment as experiment
from fold_lm.v05_benchmarks import c367_scale_kernels as kernels


class ScaleScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.folder = cls.root / "science"
        cls.head = "a" * 40
        cls.cfg = c.fixture_configuration()
        cls.dataset = data.build_dataset(cls.cfg)
        cls.events = []
        cls.receipt = experiment.run_fixture(cls.root, cls.folder, cls.head,
                                            lambda name, obj: cls.events.append((name, obj)))
        cls.summary = cls.receipt["summary"]
        cls.evaluations = json.loads((cls.folder / "evaluations.json").read_bytes())
        cls.resources = json.loads((cls.folder / "resources.json").read_bytes())

    def analyze(self, evaluations, resources=None):
        return evidence.analyze(self.dataset, self.head, evaluations,
                                self.resources if resources is None else resources, replay=False)

    def test_contract_and_disjoint_population(self):
        self.assertEqual(c.expected_work(), dict(tasks=63504, local_calls=148176, final_queries=63504,
            enumerate=6480, cutset=14256, min_fill=14256, isolated=14256, fixed=14256))
        self.assertEqual(c.expected_work(phase="verifier"), dict(tasks=14256, local_calls=33264,
            final_queries=14256, enumerate=1296, cutset=3240, min_fill=3240, isolated=3240, fixed=3240))
        self.assertTrue(set(self.cfg["seeds"]).isdisjoint(c.SEEDS))
        self.assertNotEqual(self.cfg["domain"], c.native_configuration()["domain"])
        for change in (dict(fixture=False), dict(sizes=[5, 8]), dict(cases_per_template=True),
                       dict(seeds=[910367.0]), dict(seeds=(910367,))):
            with self.assertRaises(ValueError):
                c.validate_configuration(dict(self.cfg, **change))
        with patch.object(data.sys, "platform", "linux"), patch.object(
                data, "_wiring", side_effect=AssertionError("unexpected native generation")):
            with self.assertRaises(ValueError):
                data.build_dataset(c.native_configuration())
            with self.assertRaises(ValueError):
                experiment.run(self.root, self.root / "blocked", self.head)

    def test_common_wiring_and_draws_follow_edge_identity(self):
        self.assertEqual(data.build_dataset(self.cfg)["binding"], self.dataset["binding"])
        for n in self.cfg["sizes"]:
            ring, tail, union = [cell for cell in self.dataset["cells"] if cell["n"] == n]
            self.assertEqual(set(union["edges"]) - set(tail["edges"]), {(3, n + 2)})
            self.assertEqual(set(union["edges"]) - set(ring["edges"]), {(3, 5)})
            for cell in (ring, tail):
                projection = list(range(n + 3)) + [n + 3 + union["edges"].index(edge) for edge in cell["edges"]]
                for case, common in zip(cell["cases"], union["cases"], strict=True):
                    self.assertNotEqual(case["id"], common["id"])
                    self.assertEqual(case["pair_id"], common["pair_id"])
                    self.assertEqual(case["permutations"], common["permutations"])
                    self.assertNotIn("target", case)
                    for key in ("incoming", "outer"):
                        np.testing.assert_array_equal(case[key], common[key])
                        self.assertFalse(case[key].flags.writeable)
                    np.testing.assert_array_equal(case["features"], common["features"][:, projection])
                    self.assertFalse(case["features"].flags.writeable)

    def test_own_trajectory_and_exactly_one_final_query(self):
        cell = self.dataset["cells"][0]
        case = next(case for case in cell["cases"] if case["depth"] == 4)
        plan = kernels.compile_plan("fixed", case["n"], cell["edges"])
        with patch.object(experiment, "apply_step", wraps=experiment.apply_step) as steps, \
                patch.object(experiment, "finalize", wraps=experiment.finalize) as query:
            result = experiment.execute_case(case, "fixed", plan)
        self.assertEqual(steps.call_count, 4)
        self.assertEqual(query.call_count, 1)
        for i, call in enumerate(steps.call_args_list):
            self.assertIs(call.args[0], plan)
            np.testing.assert_array_equal(call.args[1], case["features"][i])
            prior = case["incoming"]
            if i:
                tensor = np.array(result["outputs"][i - 1]).reshape(2, 2, 2)
                prior = tensor.transpose(case["permutations"][i - 1]).ravel()
            np.testing.assert_array_equal(call.args[2], prior)
        np.testing.assert_array_equal(query.call_args.args[0], result["outputs"][-1])
        self.assertIs(query.call_args.args[1], case["outer"])

    def test_all_rotations_and_complete_diagnostic(self):
        self.assertEqual([name for name, _ in self.events], ["c367_dataset_ready"]
                         + ["c367_cell_complete"] * len(self.dataset["cells"])
                         + ["c367_scientific_summary", "c367_science_elapsed_seconds"])
        self.assertEqual(self.events[-2][1], self.summary)
        self.assertEqual(self.summary["status"], "DIAGNOSTIC_COMPLETE")
        self.assertNotIn("candidate", self.summary)
        self.assertFalse(self.summary["production_adoption"])
        self.assertFalse(self.summary["gate_f_passed"])
        self.assertEqual(self.summary["work"], c.expected_work(self.cfg))
        self.assertLessEqual(self.summary["max_exact_control_difference"], 1e-10)
        rows = self.evaluations["records"]
        for cell in self.dataset["cells"]:
            arms = set(kernels.ARMS) if cell["n"] <= 8 else set(kernels.ARMS[1:])
            for case in cell["cases"]:
                orders = [[row["arm"] for row in rows if row["repeat"] == i and row["case_id"] == case["id"]]
                          for i in range(len(arms))]
                self.assertTrue(all(set(column) == arms for column in zip(*orders, strict=True)))

    def test_actual_verifier_rebuilds_once_without_retiming(self):
        with patch.object(experiment, "measure", side_effect=AssertionError("no new timing")), \
                patch.object(experiment, "execute_case", wraps=experiment.execute_case) as tasks, \
                patch.object(experiment, "apply_step", wraps=experiment.apply_step) as steps, \
                patch.object(experiment, "finalize", wraps=experiment.finalize) as query:
            result = evidence.verify_fixture_outputs(self.root, self.folder, self.head)
        self.assertEqual(result, self.summary)
        work = result["verifier_work"]
        self.assertEqual((tasks.call_count, steps.call_count, query.call_count),
                         (work["tasks"], work["local_calls"], work["final_queries"]))
        for arm in c.ARMS:
            self.assertEqual(sum(call.args[1] == arm for call in tasks.call_args_list), work[arm])

    def test_quality_and_cost_use_all_cases_but_distinct_pass_policies(self):
        rows = self.evaluations["records"]
        self.assertEqual(len(self.summary["quality"]), 27)
        cell = self.dataset["cells"][0]
        ids = {case["id"] for case in cell["cases"]}
        arm = "fixed"
        primary = {(r["case_id"], r["arm"]): r for r in rows if r["repeat"] == 0}
        errors = []
        for key in ids:
            a, b = primary[key, arm], primary[key, "cutset"]
            errors.append(np.max(np.abs(np.array(a["outputs"]) - np.array(b["outputs"]))))
        metric = next(r for r in self.summary["quality"] if r["arm"] == arm)
        self.assertEqual(metric["trajectory_max"], max(errors))
        self.assertEqual(metric["trajectory_p95"], np.quantile(errors, .95))
        costs = next(r for r in self.summary["costs"] if r["arm"] == arm)
        samples = [r["wall_ns"] for r in rows if r["case_id"] in ids and r["arm"] == arm]
        mean = sum(samples) / len(samples)
        self.assertEqual(costs["mean_task_ns"], mean)
        self.assertEqual(costs["horizon_total_ns"], [costs["setup_ns"] + h * mean for h in (1, 64, 1024)])

    def test_missing_order_nonfinite_repeat_and_timing_defects(self):
        for defect in ("missing", "order", "nonfinite", "repeat", "timing", "total", "storage", "memory"):
            evaluations = copy.deepcopy(self.evaluations)
            rows = evaluations["records"]
            resources = copy.deepcopy(self.resources)
            if defect == "missing":
                rows.pop()
            elif defect == "order":
                rows[0], rows[1] = rows[1], rows[0]
            elif defect == "nonfinite":
                rows[0]["log_z"] = float("nan")
            elif defect == "repeat":
                rows[-1]["outputs"][0][0] += 0.1
            elif defect == "timing":
                rows[0]["wall_ns"] = False
            elif defect == "total":
                resources["seconds_through_measurement"] = resources["data_seconds"]
            elif defect == "storage":
                resources["setups"][0]["numeric_bytes"] = -1
            else:
                resources["process_peak_rss_bytes"] = 0
            with self.subTest(defect=defect), self.assertRaises(ValueError):
                self.analyze(evaluations, resources)

    def test_exact_control_tolerance_and_coordinated_tamper(self):
        for arm in ("min_fill", "enumerate", "isolated"):
            records = copy.deepcopy(self.evaluations)
            for row in records["records"]:
                if row["case_id"] == records["records"][0]["case_id"] and row["arm"] == arm:
                    row["outputs"][0][0] += 0.01
            if arm in c.EXACT:
                with self.assertRaisesRegex(ValueError, "exact control"):
                    self.analyze(records)
                continue
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                folder = shutil.copytree(self.folder, root / "science")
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

    def test_files_timing_summary_and_native_fixture_separation(self):
        with self.assertRaises(ValueError):
            evidence.verify_outputs(self.root, self.folder, self.head)
        with self.assertRaises(ValueError):
            evidence.verify_fixture_outputs(self.root, self.folder, "b" * 40)
        with self.assertRaises(ValueError):
            experiment.run_fixture(self.root, self.folder, self.head)
        for name, alter in (
                ("evaluations.json", lambda r: r["records"][0].update(wall_ns=1)),
                ("resources.json", lambda r: r["setups"][0].update(numeric_bytes=1)),
                ("summary.json", lambda r: r.update(status="PASS")),
                ("dataset.json", lambda r: r["cells"][0]["cases"][0].update(id="x")),
                ("receipt.json", lambda r: r.update(summary_sha256="0" * 64)),
                ("artifact-manifest.json", lambda r: r.update(files=[]))):
            with self.subTest(file=name), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                folder = shutil.copytree(self.folder, root / "science")
                path = folder / name
                value = json.loads(path.read_bytes())
                alter(value)
                path.write_bytes(c.canonical_bytes(value))
                with self.assertRaises(ValueError):
                    evidence.verify_fixture_outputs(root, folder, self.head)
