"""V5-B C371 saved evidence. Only invented inputs, including forced near ties."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import c371_route_contract as c
from fold_lm.v05_benchmarks import c371_route_data as data
from fold_lm.v05_benchmarks import c371_route_evidence as evidence
from fold_lm.v05_benchmarks import c371_route_experiment as experiment
from fold_lm.v05_benchmarks import c371_route_metrics as metrics


class RouteEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.folder = cls.root / "science"
        cls.head = "a" * 40
        cls.cfg = c.fixture_configuration()
        # On the ring, force both triggers for pair_cycle. For triple the
        # largest joint mass leads by 0.184, but one bit splits 0.502/0.498.
        # Avoid rounding-dependent ties in both examples at all three depths.
        overrides = {}
        for cell in data.build_dataset(cls.cfg)["cells"]:
            if cell["family"] == "ring":
                plan = experiment.compile_plan("product", cell["n"], cell["edges"])
                for case in cell["cases"]:
                    if case["template"] in ("pair_cycle", "triple"):
                        result = experiment.execute_case(case, "product", plan)
                        outer = -np.array(result["outputs"][-1])
                        if case["template"] == "pair_cycle":
                            outer[0] += 0.005
                        else:
                            outer += np.log([.352, .08, .04, .03, .168, .14, .11, .08])
                        outer.setflags(write=False)
                        overrides[case["pair_id"]] = outer
        original = data._paired_cases

        def synthetic(config, seed, n, wiring):
            if config != cls.cfg:
                raise AssertionError("invented cases only")
            families = original(config, seed, n, wiring)
            for cases in families.values():
                for case in cases:
                    if case["pair_id"] in overrides:
                        case["outer"] = overrides[case["pair_id"]]
            return families

        cls.enterClassContext(patch.object(data, "_paired_cases", synthetic))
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

    def analyze(self, evaluations, resources=None, *, replay=False):
        return evidence.analyze(self.dataset, self.head, evaluations,
                                self.resources if resources is None else resources, replay=replay)

    @staticmethod
    def route(records, trigger, *, repeat=0, depth=4, arm="routed"):
        return next(r for r in records["records"] if r["arm"] == arm and r["repeat"] == repeat
                    and r["rerouted"] is trigger and len(r["outputs"]) == depth)

    def bit_only(self, records, *, repeat=0, depth=4):
        key = next(case["id"] for case in self.dataset["cells"][0]["cases"]
                   if case["template"] == "triple" and case["depth"] == depth)
        return {r["arm"]: r for r in records["records"] if r["case_id"] == key and r["repeat"] == repeat}

    def test_inventory_counts_actual_extra_work_and_both_plan_payloads(self):
        rows = self.evaluations["records"]
        for phase, field in (("producer", "work"), ("verifier", "verifier_work")):
            used = [r for r in rows if phase == "producer" or r["repeat"] == 0]
            counts = {arm: [sum(r["rerouted"] for r in used if r["arm"] == arm and len(r["outputs"]) == d)
                            for d in c.DEPTHS] for arm in ("routed", "dual")}
            self.assertTrue(all(0 < r < u for r, u in zip(counts["routed"], counts["dual"], strict=True)))
            work = self.summary[field]
            self.assertEqual(work, c.expected_work(self.cfg, phase=phase, reroutes=counts["routed"],
                                                   dual_reroutes=counts["dual"]))
            self.assertEqual(work["tasks"], len(used))
            self.assertEqual(work["local_calls"], sum(len(r["outputs"])*(1 + r["rerouted"]) for r in used))
            self.assertEqual(work["final_queries"], len(used) + sum(r["rerouted"] for r in used))
            for arm, runs in counts.items():
                self.assertLess(sum(runs), work[arm])
        payload = {(s["n"], s["family"], s["arm"]): s["numeric_bytes"] for s in self.resources["setups"]}
        for n, family, arm in payload:
            if arm in ("routed", "dual"):
                self.assertEqual(payload[n, family, arm], payload[n, family, "cutset"] + payload[n, family, "product"])

    def test_saved_replay_validates_every_rank_and_exactly_one_fresh_pass(self):
        with patch.object(experiment, "measure", side_effect=AssertionError("no retiming")), \
                patch.object(experiment, "execute_case", wraps=experiment.execute_case) as tasks, \
                patch.object(experiment, "apply_step", wraps=experiment.apply_step) as steps, \
                patch.object(experiment, "finalize", wraps=experiment.finalize) as query, \
                patch.object(experiment, "rerun_exact", wraps=experiment.rerun_exact) as reruns, \
                patch.object(experiment, "rerun_dual", wraps=experiment.rerun_dual) as dual_runs, \
                patch.object(metrics, "rank", wraps=metrics.rank) as ranks, \
                patch.object(metrics, "action_signature", wraps=metrics.action_signature) as signatures, \
                patch.object(metrics, "score_cell", wraps=metrics.score_cell) as scores:
            result = evidence.verify_fixture_outputs(self.root, self.folder, self.head)
        self.assertEqual(result, self.summary)
        work = result["verifier_work"]
        self.assertEqual((tasks.call_count, steps.call_count, query.call_count),
                         (work["tasks"], work["local_calls"], work["final_queries"]))
        self.assertEqual(reruns.call_count, sum(work[f"reroute_{d}"] for d in c.DEPTHS))
        self.assertEqual(dual_runs.call_count, sum(work[f"dual_reroute_{d}"] for d in c.DEPTHS))
        self.assertEqual(ranks.call_count, sum(w["tasks"] + w["routed"] + w["dual"] for w in (result["work"], work)))
        for arm in c.ARMS:
            self.assertEqual(sum(call.args[1] == arm for call in tasks.call_args_list), work[arm])
        self.assertEqual(signatures.call_count, 2 * work["cutset"])
        self.assertEqual(scores.call_count, 2 * len(self.dataset["cells"]))
        for left, right in zip(scores.call_args_list[::2], scores.call_args_list[1::2], strict=True):
            saved, fresh = left.args[1], right.args[1]
            self.assertEqual(saved.keys(), fresh.keys())
            for key in saved:
                self.assertFalse(np.shares_memory(saved[key], fresh[key]))

    def test_every_saved_row_and_proposal_has_explicit_rank_and_decision(self):
        for arm in (*c.ARMS, "proposal", "dual_proposal"):
            for change in (dict(action=True), dict(action=8), dict(gap=float("nan")),
                           dict(gap=10.0), dict(gap=False), dict(unregistered=True)):
                records = copy.deepcopy(self.evaluations)
                if arm in ("proposal", "dual_proposal"):
                    owner = "dual" if arm == "dual_proposal" else "routed"
                    row = self.route(records, True, depth=1, arm=owner)["proposal"]
                else:
                    row = next(r for r in records["records"] if r["arm"] == arm)
                row.update(change)
                with self.subTest(arm=arm, change=change), self.assertRaises(ValueError):
                    self.analyze(records)
        for arm in c.ARMS:
            records = copy.deepcopy(self.evaluations)
            row = next(r for r in records["records"] if r["arm"] == arm)
            row["rerouted"] = int(row["rerouted"])
            with self.subTest(arm=arm), self.assertRaisesRegex(ValueError, "reroute decision"):
                self.analyze(records)

    def test_threshold_equality_and_gap_slack_cannot_change_the_route(self):
        records = copy.deepcopy(self.evaluations)
        row = self.route(records, True, depth=1)
        case = self.dataset["cells"][0]["cases"][0]
        for result in (row, row["proposal"]):
            result.update(action=1, gap=c.THRESHOLD)
        with patch.object(metrics, "rank", return_value=(1, c.THRESHOLD)):
            with self.assertRaisesRegex(ValueError, "reroute decision"):
                evidence._read_result(case, "routed", row, {}, timed=True)
            row["rerouted"] = False
            self.assertFalse(evidence._read_result(case, "routed", row, {}, timed=True))
            row["proposal"]["gap"] = float(np.nextafter(c.THRESHOLD, 0.0))
            with self.assertRaisesRegex(ValueError, "probability gap"):
                evidence._read_result(case, "routed", row, {}, timed=True)

    def test_forced_bit_only_replay_selects_cutset_and_leaves_control_unchanged(self):
        for depth in c.DEPTHS:
            group = self.summary["choices"][0]["by_depth"][str(depth)]
            self.assertGreaterEqual(group["bit_only"], 1)
            self.assertGreaterEqual(group["both_flags"], 1)
            self.assertEqual(group["dual_reroutes"], group["reroutes"] + group["bit_only"])
            for repeat in range(len(c.active_arms(8))):
                rows = self.bit_only(self.evaluations, repeat=repeat, depth=depth)
                self.assertIs(rows["dual"]["rerouted"], True)
                self.assertIs(rows["routed"]["rerouted"], False)
                proposal = rows["dual"]["proposal"]
                self.assertAlmostEqual(proposal["gap"], .184)
                self.assertEqual(sum(abs(2*p - 1) < .01 for p in proposal["marginal"]), 1)
                for actual, reference in ((proposal, rows["product"]), (rows["routed"], rows["product"]),
                                          (rows["dual"], rows["cutset"])):
                    self.assertEqual(actual["action"], reference["action"])
                    for field in ("gap", "outputs", "marginal", "log_z"):
                        np.testing.assert_allclose(actual[field], reference[field], rtol=0, atol=c.TOLERANCE)

    def test_dual_proposal_and_selected_path_tampering_on_last_rotation(self):
        for defect in ("missing", "flag", "substitute", "proposal", "retained", "repeated"):
            records = copy.deepcopy(self.evaluations)
            row = self.bit_only(records, repeat=5)["dual"]
            if defect == "missing":
                del row["proposal"]
            elif defect == "flag":
                row["rerouted"] = False
            elif defect == "substitute":
                row.update(row["proposal"])
            elif defect == "proposal":
                row["proposal"]["outputs"][1][5] += 1.e-6
            elif defect == "retained":
                row = self.route(records, False, arm="dual", repeat=5)
                row["log_z"] -= .75 * c.TOLERANCE
                row["proposal"]["log_z"] += .75 * c.TOLERANCE
            else:
                self.bit_only(records)["dual"]["proposal"]["log_z"] -= .75 * c.TOLERANCE
                row["proposal"]["log_z"] += .75 * c.TOLERANCE
            with self.subTest(defect=defect), self.assertRaises(ValueError):
                self.analyze(records)

    def test_bit_close_boundaries_and_hidden_flag_change_inside_tolerance(self):
        case = next(case for case in self.dataset["cells"][0]["cases"]
                    if case["template"] == "triple" and case["depth"] == 4)
        row = copy.deepcopy(self.bit_only(self.evaluations)["dual"])
        proposal = row["proposal"]
        for outside in (.495, .505):
            inside = float(np.nextafter(outside, .5))
            proposal["marginal"] = [outside, .2, .3]
            with self.assertRaisesRegex(ValueError, "reroute decision"):
                evidence._read_result(case, "dual", row, {}, timed=True)
            proposal["marginal"][0] = inside
            self.assertTrue(evidence._read_result(case, "dual", row, {}, timed=True))
            # Keep the OR true and all bit actions unchanged while crossing a
            # single close-flag boundary by one representable float.
            proposal["marginal"][1] = .501
            left = evidence._trace(case, proposal)
            proposal["marginal"][0] = outside
            right = evidence._trace(case, proposal)
            self.assertTrue(evidence._read_result(case, "dual", row, {}, timed=True))
            with self.assertRaisesRegex(ValueError, "close flags"):
                evidence._compare(left, right, "dual proposal")

    def test_dual_fresh_reconstruction_checks_proposal_and_selected_independently(self):
        original = experiment.execute_case
        for path in ("proposal", "selected"):
            records = copy.deepcopy(self.evaluations)
            row = self.bit_only(records)["dual"]
            saved = row["proposal"] if path == "proposal" else row
            saved["log_z"] -= .75 * c.TOLERANCE

            def shifted(case, arm, plan):
                result = original(case, arm, plan)
                if case["id"] == row["case_id"] and arm == "dual":
                    fresh = result["proposal"] if path == "proposal" else result
                    fresh["log_z"] += .75 * c.TOLERANCE
                return result

            with self.subTest(path=path), patch.object(experiment, "execute_case", shifted):
                with self.assertRaisesRegex(ValueError, "independent replay dual"):
                    self.analyze(records, replay=True)

    def test_rerouted_uses_its_own_proposal_and_cannot_substitute_either_path(self):
        for trigger in (True, False):
            for defect in ("missing", "wrong_flag", "wrong_result", "shape", "nonfinite", "invalid_marginal"):
                records = copy.deepcopy(self.evaluations)
                row = self.route(records, trigger, repeat=2)
                proposal = row["proposal"]
                if defect == "missing":
                    del row["proposal"]
                elif defect == "wrong_flag":
                    row["rerouted"] = not trigger
                elif defect == "wrong_result":
                    alt = "product" if trigger else "cutset"
                    other = next(r for r in records["records"] if r["case_id"] == row["case_id"]
                                 and r["repeat"] == row["repeat"] and r["arm"] == alt)
                    row.update({k: other[k] for k in proposal})
                elif defect == "shape":
                    proposal["outputs"].pop()
                elif defect == "nonfinite":
                    proposal["log_z"] = float("inf")
                else:
                    proposal["marginal"][1] = 1.1
                with self.subTest(trigger=trigger, defect=defect), self.assertRaises(ValueError):
                    self.analyze(records)

    def test_proposal_and_selected_outputs_checked_against_independent_arms_each_pass(self):
        # The comparison to each arm's own first pass still succeeds.
        for trigger, source, reference in [(True, "proposal", "product"), (True, "routed", "cutset"),
                                            (False, "routed", "product")]:
            for field in ("outputs", "log_z", "marginal"):
                records = copy.deepcopy(self.evaluations)
                row = self.route(records, trigger, repeat=3)
                other = next(r for r in records["records"] if r["case_id"] == row["case_id"]
                             and r["repeat"] == row["repeat"] and r["arm"] == reference)
                changed = row[source] if source == "proposal" else row
                for entry, delta in ((changed, 0.75e-10), (other, -0.75e-10)):
                    if field == "outputs":
                        entry[field][1][6] += delta
                    elif field == "marginal":
                        entry[field][2] += delta
                    else:
                        entry[field] += delta
                with self.subTest(trigger=trigger, source=source, field=field), \
                        self.assertRaisesRegex(ValueError, f"producer {source} vs {reference}"):
                    self.analyze(records)

    def test_changed_proposal_action_at_a_log_tie_fails_inside_tolerance(self):
        records = copy.deepcopy(self.evaluations)
        row = self.route(records, True, repeat=1)
        proposal = row["proposal"]
        product = next(r for r in records["records"] if r["arm"] == "product"
                       and r["repeat"] == row["repeat"] and r["case_id"] == row["case_id"])
        case = next(case for cell in self.dataset["cells"] for case in cell["cases"]
                    if case["id"] == row["case_id"])
        for entry in (product, proposal):
            entry["outputs"][-1] = (-case["outer"]).tolist()
            entry.update(action=0, gap=0.0)
        proposal["outputs"][-1][1] += c.TOLERANCE/2
        proposal["action"] = 1
        with self.assertRaisesRegex(ValueError, "proposal vs product changed MAP"):
            self.analyze(records)

    def test_repeated_proposal_is_checked_even_when_exact_result_is_emitted(self):
        records = copy.deepcopy(self.evaluations)
        for repeat, delta in ((0, -0.7e-10), (2, 0.7e-10)):
            self.route(records, True, repeat=repeat)["proposal"]["log_z"] += delta
        with self.assertRaisesRegex(ValueError, "timing repeat proposal"):
            self.analyze(records)

    def test_summary_maxima_cover_all_passes_while_quality_uses_first_only(self):
        for name in ("proposal", "routed"):
            records = copy.deepcopy(self.evaluations)
            row = self.route(records, True, repeat=4)
            result = row["proposal"] if name == "proposal" else row
            reference = "product" if name == "proposal" else "cutset"
            control = next(r for r in records["records"] if r["arm"] == reference
                           and r["repeat"] == row["repeat"] and r["case_id"] == row["case_id"])
            first = next(r for r in records["records"] if r["arm"] == "routed"
                         and r["repeat"] == 0 and r["case_id"] == row["case_id"])
            primary = first["proposal"] if name == "proposal" else first
            result["outputs"][2][5] += 0.75e-10
            value = result["outputs"][2][5]
            changed = self.analyze(records)
            self.assertEqual(changed["max_route_difference"], abs(value - control["outputs"][2][5]))
            self.assertEqual(changed["max_repeat_difference"], abs(value - primary["outputs"][2][5]))
            self.assertEqual(changed["quality"], self.summary["quality"])
            self.assertEqual(changed["choices"], self.summary["choices"])

    def test_fresh_replay_directly_compares_pairs_within_the_verifier(self):
        original = experiment.execute_case

        def shifted(case, arm, plan):
            result = original(case, arm, plan)
            if "proposal" in signs and arm == "routed":
                result["proposal"]["log_z"] += signs["proposal"] * 0.75e-10
            if arm in signs:
                result["log_z"] += signs[arm] * 0.75e-10
            return result

        for signs, label in (({"product": 1, "proposal": -1}, "proposal vs product"),
                             ({"routed": 1, "cutset": -1}, "routed vs cutset"),
                             ({"min_fill": 1, "cutset": -1}, "exact control")):
            with self.subTest(label=label), patch.object(experiment, "execute_case", shifted):
                with self.assertRaisesRegex(ValueError, "verifier " + label):
                    evidence.verify_fixture_outputs(self.root, self.folder, self.head)

    def test_fresh_replay_checks_saved_proposal_even_when_output_is_exact(self):
        original = experiment.execute_case
        records = copy.deepcopy(self.evaluations)
        saved = self.route(records, True, depth=1)
        saved["proposal"]["log_z"] -= 0.75e-10

        def shifted(case, arm, plan):
            result = original(case, arm, plan)
            if case["id"] == saved["case_id"] and arm == "routed":
                result["proposal"]["log_z"] += 0.75e-10
            return result

        with patch.object(experiment, "execute_case", shifted):
            with self.assertRaisesRegex(ValueError, "independent replay proposal"):
                self.analyze(records, replay=True)

    def test_primary_counts_must_match_route_rows_by_depth(self):
        original = metrics.score_cell

        def incorrect(cell, primary):
            summary = original(cell, primary)
            summary["by_depth"]["2"][field] += 1
            return summary

        for field in ("reroutes", "dual_reroutes", "bit_only", "both_flags"):
            with self.subTest(field=field), patch.object(metrics, "score_cell", incorrect):
                with self.assertRaisesRegex(ValueError, "by depth"):
                    self.analyze(self.evaluations)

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

    def test_replay_compares_fresh_group_counts_and_propagates_only_sum_slack(self):
        original = metrics.score_cell
        for field in ("regret_sum", "regret_max", "missed_regret_max", "paired", "bit_flips", "reroutes", "bit_fixed", "bit_introduced"):
            calls = 0

            def change_fresh(cell, primary):
                nonlocal calls
                calls += 1
                result = original(cell, primary)
                if calls == 2:
                    group = result["by_depth"]["2"]
                    if field == "paired":
                        group["paired"]["both"] += 1
                    elif field in ("reroutes", "bit_fixed", "bit_introduced"):
                        group[field] += 1
                    elif field == "bit_flips":
                        group["product"][field][0] += 1
                    else:
                        scale = group["cases"] if field == "regret_sum" else 1
                        group["product"][field] += (scale + 0.5) * c.TOLERANCE
                return result

            with self.subTest(field=field), patch.object(metrics, "score_cell", change_fresh):
                with self.assertRaisesRegex(ValueError, "choice replay"):
                    evidence.verify_fixture_outputs(self.root, self.folder, self.head)
        saved = dict(cases=3, routed=dict(regret_sum=0.0, regret_max=0.0))
        fresh = dict(cases=3, routed=dict(regret_sum=3*c.TOLERANCE, regret_max=c.TOLERANCE))
        evidence._match_choices(saved, fresh)

    def test_bit_regret_sum_slack_is_local_and_bit_counts_are_exact(self):
        for arm in ("product", "routed", "dual"):
            for field, scale in (("bit_regret_max", 6), ("bit_regret_sum", 18)):
                limit = scale * c.TOLERANCE
                saved = dict(cases=9, nonconcentrated={"cases": 3, arm: {field: 0.0}})
                fresh = copy.deepcopy(saved)
                fresh["nonconcentrated"][arm][field] = limit
                evidence._match_choices(saved, fresh)
                fresh["nonconcentrated"][arm][field] = float(np.nextafter(limit, np.inf))
                with self.subTest(arm=arm, field=field), self.assertRaisesRegex(ValueError, field):
                    evidence._match_choices(saved, fresh)
        for field in ("dual_bit_fixed", "dual_bit_introduced", "dual_reroutes", "bit_only", "both_flags"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                evidence._match_choices({field: 0}, {field: 1})

    def test_quality_and_cost_use_all_cases_but_distinct_pass_policies(self):
        rows = self.evaluations["records"]
        expected = sum(len(c.active_arms(cell["n"])) for cell in self.dataset["cells"])
        self.assertEqual(len(self.summary["quality"]), expected)
        self.assertEqual(len(self.summary["costs"]), expected)
        primary = {(r["case_id"], r["arm"]): r for r in rows if r["repeat"] == 0}
        by_cell = {(r["seed"], r["n"], r["family"], r["arm"]): (r, t)
                   for r, t in zip(self.summary["quality"], self.summary["costs"], strict=True)}
        for cell in self.dataset["cells"]:
            ids = {case["id"] for case in cell["cases"]}
            subset = {case["id"] for case in cell["cases"] if case["template"] != "concentrated"}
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
                selected = [sum(r["wall_ns"] for r in rows if r["case_id"] in subset and
                                r["arm"] == arm and r["repeat"] == i) for i in range(len(arms))]
                mean = sum(passes) / (len(ids) * len(arms))
                self.assertEqual(costs["total_task_ns_by_pass"], passes)
                self.assertEqual(costs["nonconcentrated_task_ns_by_pass"], selected)
                self.assertEqual(costs["mean_task_ns"], mean)
                self.assertEqual(costs["horizon_total_ns"],
                                 [costs["setup_ns"] + h * mean for h in (1, 64, 1024)])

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

    def test_exact_control_tolerance_and_resealed_coordinated_tamper(self):
        for arm in ("min_fill", "enumerate", "product"):
            records = copy.deepcopy(self.evaluations)
            key = self.route(records, True)["case_id"]
            for row in records["records"]:
                if row["case_id"] == key:
                    if row["arm"] == arm:
                        row["outputs"][0][0] += 0.01
                    if arm == "product" and row["arm"] in ("routed", "dual"):
                        row["proposal"]["outputs"][0][0] += 0.01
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
            summary["choices"][-1]["nonconcentrated"]["routed"]["missed_flips"] += 1
            self._reseal(root, folder, summary)
            with self.assertRaisesRegex(ValueError, "saved summary differs"):
                evidence.verify_fixture_outputs(root, folder, self.head)

    def test_resealed_nonconcentrated_timing_is_recomputed_from_saved_rows(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = shutil.copytree(self.folder, root / "science")
            summary = copy.deepcopy(self.summary)
            cost = next(t for t in summary["costs"] if t["arm"] == "dual")
            cost["nonconcentrated_task_ns_by_pass"][-1] += 1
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
