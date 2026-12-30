"""C369 invented fixtures only. No native TEST construction or timing."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import c369_choice_contract as c
from fold_lm.v05_benchmarks import c369_choice_data as data
from fold_lm.v05_benchmarks import c369_choice_evidence as evidence
from fold_lm.v05_benchmarks import c369_choice_experiment as experiment
from fold_lm.v05_benchmarks import c369_choice_metrics as metrics
from fold_lm.v05_benchmarks import c368_product_kernels as kernels


class ChoiceScienceTests(unittest.TestCase):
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
        cls.scoring = []
        score_cell = metrics.score_cell

        def score_after_timing(cell, primary):
            cls.scoring.append((len(cls.events), cell["family"], set(primary)))
            return score_cell(cell, primary)

        with patch.object(metrics, "score_cell", score_after_timing):
            cls.receipt = experiment.run_fixture(cls.root, cls.folder, cls.head,
                                                lambda name, obj: cls.events.append((name, obj)))
        cls.summary = cls.receipt["summary"]
        cls.evaluations = json.loads((cls.folder / "evaluations.json").read_bytes())
        cls.resources = json.loads((cls.folder / "resources.json").read_bytes())

    def analyze(self, evaluations, resources=None):
        return evidence.analyze(self.dataset, self.head, evaluations,
                                self.resources if resources is None else resources, replay=False)

    def test_contract_and_disjoint_population(self):
        self.assertEqual(c.expected_work(), dict(tasks=215784, local_calls=503496, final_queries=215784,
            enumerate=11664, cutset=40824, min_fill=40824, isolated=40824, fixed=40824, product=40824))
        self.assertEqual(c.expected_work(phase="verifier"), dict(tasks=40824, local_calls=95256,
            final_queries=40824, enumerate=1944, cutset=7776, min_fill=7776, isolated=7776, fixed=7776, product=7776))
        self.assertEqual(c.expected_work(self.cfg), dict(tasks=1647, local_calls=3843, final_queries=1647,
            enumerate=162, cutset=297, min_fill=297, isolated=297, fixed=297, product=297))
        self.assertEqual(c.expected_work(self.cfg, "verifier"), dict(tasks=297, local_calls=693, final_queries=297,
            enumerate=27, cutset=54, min_fill=54, isolated=54, fixed=54, product=54))
        self.assertEqual(c.SIZES, (8, 12, 16, 24))
        self.assertEqual(c.SEEDS, (369001, 369002, 369003))
        self.assertEqual(c.native_configuration()["domain"], "c369-native-v1")
        self.assertEqual(c.native_configuration()["cases_per_template"], 24)
        self.assertEqual(self.cfg, dict(fixture=True, seeds=[910369], sizes=[8, 12],
                                      domain="c369-invented-fixture-v1", cases_per_template=1))
        self.assertEqual(c.EXACT, ("enumerate", "cutset", "min_fill"))
        self.assertEqual(c.REFERENCE, "cutset")
        self.assertEqual(c.specification()["product_fixed_absolute_tolerance"], 1e-10)
        for n in c.SIZES:
            self.assertEqual("enumerate" in c.active_arms(n), n == 8)
        with self.assertRaises(ValueError):
            c.active_arms(5)
        self.assertTrue(set(self.cfg["seeds"]).isdisjoint(c.SEEDS))
        self.assertNotEqual(self.cfg["domain"], c.native_configuration()["domain"])
        for change in (dict(fixture=False), dict(sizes=[5, 8]), dict(cases_per_template=True),
                       dict(seeds=[910369.0]), dict(seeds=(910369,))):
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
        plan = kernels.compile_plan("product", case["n"], cell["edges"])
        with patch.object(experiment, "apply_step", wraps=experiment.apply_step) as steps, \
                patch.object(experiment, "finalize", wraps=experiment.finalize) as query:
            result = experiment.execute_case(case, "product", plan)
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
        self.assertEqual([name for name, _ in self.events], ["c369_dataset_ready"]
                         + ["c369_cell_complete"] * len(self.dataset["cells"])
                         + ["c369_scientific_summary", "c369_science_elapsed_seconds"])
        self.assertEqual(self.events[-2][1], self.summary)
        self.assertEqual(self.summary["status"], "DIAGNOSTIC_COMPLETE")
        self.assertNotIn("candidate", self.summary)
        self.assertFalse(self.summary["production_adoption"])
        self.assertFalse(self.summary["gate_f_passed"])
        self.assertFalse(self.summary["new_training"])
        self.assertEqual(self.summary["learned_parameters"], 0)
        self.assertEqual(self.summary["work"], c.expected_work(self.cfg))
        self.assertLessEqual(self.summary["max_exact_control_difference"], 1e-10)
        rows = self.evaluations["records"]
        for cell in self.dataset["cells"]:
            arms = set(kernels.ARMS) if cell["n"] == 8 else set(kernels.ARMS[1:])
            for case in cell["cases"]:
                orders = [[row["arm"] for row in rows if row["repeat"] == i and row["case_id"] == case["id"]]
                          for i in range(len(arms))]
                self.assertTrue(all(set(column) == arms for column in zip(*orders, strict=True)))

    def test_actual_verifier_rebuilds_once_without_retiming(self):
        with patch.object(experiment, "measure", side_effect=AssertionError("no new timing")), \
                patch.object(experiment, "execute_case", wraps=experiment.execute_case) as tasks, \
                patch.object(experiment, "apply_step", wraps=experiment.apply_step) as steps, \
                patch.object(experiment, "finalize", wraps=experiment.finalize) as query, \
                patch.object(metrics, "action_signature", wraps=metrics.action_signature) as signatures, \
                patch.object(metrics, "score_cell", wraps=metrics.score_cell) as scores:
            result = evidence.verify_fixture_outputs(self.root, self.folder, self.head)
        self.assertEqual(result, self.summary)
        work = result["verifier_work"]
        self.assertEqual((tasks.call_count, steps.call_count, query.call_count),
                         (work["tasks"], work["local_calls"], work["final_queries"]))
        for arm in c.ARMS:
            self.assertEqual(sum(call.args[1] == arm for call in tasks.call_args_list), work[arm])
        self.assertEqual(signatures.call_count, 2 * work["cutset"])
        self.assertEqual(scores.call_count, 2 * len(self.dataset["cells"]))
        for left, right in zip(scores.call_args_list[::2], scores.call_args_list[1::2], strict=True):
            saved, fresh = left.args[1], right.args[1]
            self.assertEqual(saved.keys(), fresh.keys())
            for key in saved:
                self.assertFalse(np.shares_memory(saved[key], fresh[key]))

    def test_choices_scored_once_after_all_rotations_with_every_case(self):
        cells = self.dataset["cells"]
        for cell, recorded, result in zip(cells, self.scoring, self.summary["choices"], strict=True):
            self.assertEqual(recorded, (len(cells) + 1, cell["family"],
                {(case["id"], arm) for case in cell["cases"] for arm in c.active_arms(cell["n"])}))
            for name in ("seed", "n", "family"):
                self.assertEqual(result[name], cell[name])
            self.assertEqual(result["all"]["cases"], 9)
            self.assertEqual(result["nonconcentrated"]["cases"], 6)
            self.assertEqual(set(result["by_template"]), set(c.TEST_TEMPLATES))
            self.assertEqual(set(result["by_depth"]), set(map(str, c.DEPTHS)))
            self.assertEqual(set(result["by_exact_gap"]), {"lt_0.01", "0.01_to_0.05", "ge_0.05"})
            for partition in ("by_depth", "by_template", "by_exact_gap"):
                self.assertEqual(sum(g["cases"] for g in result[partition].values()), 9)
                for group in result[partition].values():
                    self.assertEqual(sum(group["paired"].values()), group["cases"])

    def test_replay_rejects_discrete_change_within_numeric_tolerance(self):
        case = self.dataset["cells"][0]["cases"][0]
        original = experiment.execute_case
        for field in ("bit", "map"):
            records = copy.deepcopy(self.evaluations)

            def conditional_shift(row, delta):
                if field == "bit":
                    row["marginal"][0] = 0.5 - delta
                else:
                    row["outputs"][-1] = (-case["outer"]).tolist()
                    row["outputs"][-1][1] += delta

            def near_tie(current, arm, plan):
                result = original(current, arm, plan)
                if current["id"] == case["id"] and arm == "isolated":
                    conditional_shift(result, 0.5 * c.TOLERANCE)
                return result

            for row in records["records"]:
                if row["case_id"] == case["id"] and row["arm"] == "isolated":
                    conditional_shift(row, 0.0)
            with self.subTest(field=field), patch.object(experiment, "execute_case", near_tie):
                with self.assertRaisesRegex(ValueError, "choice replay changed"):
                    evidence.analyze(self.dataset, self.head, records, self.resources, replay=True)

    def test_replay_compares_fresh_group_counts_and_propagates_only_sum_slack(self):
        original = metrics.score_cell
        for field in ("regret_sum", "regret_max", "missed_regret_max", "paired", "bit_flips"):
            calls = 0

            def change_fresh(cell, primary):
                nonlocal calls
                calls += 1
                result = original(cell, primary)
                if calls == 2:
                    group = result["by_depth"]["2"]
                    if field == "paired":
                        group["paired"]["both"] += 1
                    elif field == "bit_flips":
                        group["product"][field][0] += 1
                    else:
                        scale = group["cases"] if field == "regret_sum" else 1
                        group["product"][field] += (scale + 0.5) * c.TOLERANCE
                return result

            with self.subTest(field=field), patch.object(metrics, "score_cell", change_fresh):
                with self.assertRaisesRegex(ValueError, "choice replay"):
                    evidence.verify_fixture_outputs(self.root, self.folder, self.head)
        saved = dict(cases=3, isolated=dict(regret_sum=0.0, regret_max=0.0))
        fresh = dict(cases=3, isolated=dict(regret_sum=3*c.TOLERANCE, regret_max=c.TOLERANCE))
        evidence._match_choices(saved, fresh)

    def test_quality_and_cost_use_all_cases_but_distinct_pass_policies(self):
        rows = self.evaluations["records"]
        self.assertEqual(len(self.summary["quality"]), 33)
        self.assertEqual(len(self.summary["costs"]), 33)
        primary = {(r["case_id"], r["arm"]): r for r in rows if r["repeat"] == 0}
        by_cell = {(r["seed"], r["n"], r["family"], r["arm"]): (r, t)
                   for r, t in zip(self.summary["quality"], self.summary["costs"], strict=True)}
        for cell in self.dataset["cells"]:
            ids = {case["id"] for case in cell["cases"]}
            arms = c.active_arms(cell["n"])
            for arm in arms:
                metric, costs = by_cell[cell["seed"], cell["n"], cell["family"], arm]
                self.assertEqual(metric["cases"], len(ids))
                for field in ("seed", "n", "family", "arm"):
                    self.assertEqual(costs[field], metric[field])
                for field, label in (("outputs", "trajectory"), ("log_z", "logz"), ("marginal", "marginal")):
                    errors = [np.max(np.abs(np.array(primary[key, arm][field]) -
                                            np.array(primary[key, "cutset"][field]))) for key in ids]
                    self.assertEqual(metric[label + "_max"], max(errors))
                    self.assertEqual(metric[label + "_p95"], np.quantile(errors, .95))
                passes = [sum(r["wall_ns"] for r in rows if r["case_id"] in ids and
                              r["arm"] == arm and r["repeat"] == i) for i in range(len(arms))]
                mean = sum(passes) / (len(ids) * len(arms))
                self.assertEqual(costs["total_task_ns_by_pass"], passes)
                self.assertEqual(costs["mean_task_ns"], mean)
                self.assertEqual(costs["horizon_total_ns"],
                                 [costs["setup_ns"] + h * mean for h in (1, 64, 1024)])

    def test_product_fixed_summary_uses_all_passes_and_entire_trajectory(self):
        def maximum(rows):
            paired = {(r["case_id"], r["repeat"], r["arm"]): r for r in rows}
            return max(np.max(np.abs(np.array(r[field]) - np.array(paired[key, repeat, "fixed"][field])))
                       for (key, repeat, arm), r in paired.items() if arm == "product"
                       for field in ("outputs", "log_z", "marginal"))

        expected = maximum(self.evaluations["records"])
        self.assertEqual(self.summary["max_product_fixed_difference"], expected)
        self.assertLessEqual(expected, 1e-10)
        records = copy.deepcopy(self.evaluations)
        row = next(r for r in reversed(records["records"]) if r["arm"] == "product")
        self.assertEqual(row["repeat"], 4)
        row["outputs"][1][7] += 0.75e-10
        changed = self.analyze(records)
        self.assertGreater(changed["max_product_fixed_difference"], expected)
        self.assertEqual(changed["max_product_fixed_difference"], maximum(records["records"]))
        self.assertEqual(changed["quality"], self.summary["quality"])

    def test_product_fixed_rejects_each_output_class_in_a_late_pass(self):
        # Each arm still agrees with its own primary, but the matched pair
        # exceeds the tolerance. The comparison must include every pass.
        for field in ("first", "intermediate", "last", "log_z", "marginal"):
            records = copy.deepcopy(self.evaluations)
            rows = records["records"]
            pair = [r for r in rows if r["case_id"] == rows[-1]["case_id"]
                    and r["repeat"] == rows[-1]["repeat"] and r["arm"] in ("fixed", "product")]
            self.assertEqual(len(pair), 2)
            for row in pair:
                delta = 0.75e-10 if row["arm"] == "product" else -0.75e-10
                if field == "marginal":
                    row["marginal"][2] += delta
                elif field == "log_z":
                    row["log_z"] += delta
                else:
                    row["outputs"][{"first": 0, "intermediate": 2, "last": 3}[field]][7] += delta
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "producer product vs fixed"):
                self.analyze(records)

    def test_fresh_replay_directly_checks_product_and_exact_pairs(self):
        original = experiment.execute_case

        def shifted(case, arm, plan):
            result = original(case, arm, plan)
            if arm in signs:
                result["log_z"] += signs[arm] * 0.75e-10
            return result

        for signs, label in (({"product": 1, "fixed": -1}, "product vs fixed"),
                             ({"min_fill": 1, "cutset": -1}, "exact control")):
            with self.subTest(label=label), patch.object(experiment, "execute_case", shifted):
                with self.assertRaisesRegex(ValueError, "verifier " + label):
                    evidence.verify_fixture_outputs(self.root, self.folder, self.head)

    def test_absolute_bound_is_inclusive_without_relative_slack(self):
        zero = np.array([0.0])
        self.assertEqual(evidence._match(np.array([1e-10]), zero, "equality"), 1e-10)
        with self.assertRaises(ValueError):
            evidence._match(np.array([np.nextafter(1e-10, np.inf)]), zero, "excess")
        with self.assertRaises(ValueError):
            evidence._match(np.array([1e5]), np.array([1e5 + 2e-10]), "relative")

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
        for arm in ("min_fill", "enumerate", "isolated", "product"):
            records = copy.deepcopy(self.evaluations)
            changed = {arm, "fixed"} if arm == "product" else {arm}
            for row in records["records"]:
                if row["case_id"] == records["records"][0]["case_id"] and row["arm"] in changed:
                    row["outputs"][0][0] += 0.01
            if arm in c.EXACT:
                with self.assertRaisesRegex(ValueError, "exact control"):
                    self.analyze(records)
                continue
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                folder = shutil.copytree(self.folder, root / "science")
                summary = self.analyze(records)
                (folder / "evaluations.json").write_bytes(c.canonical_bytes(records))
                self._reseal(root, folder, summary)
                with self.assertRaisesRegex(ValueError, "independent replay"):
                    evidence.verify_fixture_outputs(root, folder, self.head)

    def _reseal(self, root, folder, summary):
        (folder / "summary.json").write_bytes(c.canonical_bytes(summary))
        files = [evidence._descriptor(root, folder / name) for name in c.science_file_names()[:-1]]
        (folder / "artifact-manifest.json").write_bytes(c.canonical_bytes(evidence._manifest(summary, files)))
        files.append(evidence._descriptor(root, folder / "artifact-manifest.json"))
        receipt = evidence._receipt(summary, files, self.receipt["science_seconds"])
        (folder / "receipt.json").write_bytes(c.canonical_bytes(receipt))

    def test_rehashed_choice_summary_cannot_replace_saved_primary_decisions(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = shutil.copytree(self.folder, root / "science")
            summary = copy.deepcopy(self.summary)
            summary["choices"][-1]["nonconcentrated"]["product"]["missed_flips"] += 1
            self._reseal(root, folder, summary)
            with self.assertRaisesRegex(ValueError, "saved summary differs"):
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
