"""V5-B C371 online policy tests on invented inputs and instrumented plans."""
from __future__ import annotations

import math
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np

from fold_lm.v05_benchmarks import c371_route_contract as c
from fold_lm.v05_benchmarks import c371_route_data as data
from fold_lm.v05_benchmarks import c371_route_experiment as experiment


def _case(depth=1):
    # No other arm's trajectory, label or case metadata is available to the policy.
    incoming = np.arange(8, dtype=np.float64) / 10
    incoming.setflags(write=False)
    return dict(n=8, incoming=incoming, features=np.arange(depth)[:, None],
                permutations=[(2, 0, 1), (1, 0, 2), (1, 2, 0)][:depth-1], outer=np.zeros(8))


class RouteExperimentTests(unittest.TestCase):
    def test_stable_log_ranking_ties_rounding_and_exterior(self):
        for q, outer, best in (
                (np.zeros(8), np.array([0., 2., 1., 2., 0., 0., 0., 0.]), 1),
                (np.array([0.] * 7 + [1e-20]), np.zeros(8), 7),
                (np.full(8, 1e4), np.array([1., 2., 3., 4., 5., 6., 7., 8.]), 7),
                (np.arange(8.) - 1e4, np.array([0., 0., 0., 0., 0., 4., 0., 0.]), 5)):
            result = experiment.finalize(q, outer)
            self.assertIs(type(result["action"]), int)
            self.assertIs(type(result["gap"]), float)
            self.assertEqual(result["action"], best)
            logits = q + outer
            weights = np.exp(logits - logits.max())
            ordered = sorted(weights / math.fsum(weights))
            self.assertEqual(result["gap"], ordered[-1] - ordered[-2])
            self.assertEqual({k: result[k] for k in ("marginal", "log_z")},
                             experiment.reference.finalize(q, outer))

    def _check_policy(self, gap, marginal, routed, dual):
        for arm, expected in (("routed", routed), ("dual", dual)):
            case = _case()
            plans = SimpleNamespace(product=Mock(), cutset=Mock())
            plans.product.apply.return_value = np.zeros(8)
            plans.cutset.apply.return_value = np.ones(8)
            proposal = dict(action=3, gap=gap, marginal=marginal, log_z=0.)
            # An exact tie after recomputation must not trigger a second rerun.
            exact = dict(action=0, gap=0., marginal=[0.5] * 3, log_z=1.)
            with self.subTest(arm=arm, gap=gap, marginal=marginal), \
                    patch.object(experiment, "finalize", side_effect=[proposal, exact]), \
                    patch.object(experiment, "rerun_exact", wraps=experiment.rerun_exact) as control, \
                    patch.object(experiment, "rerun_dual", wraps=experiment.rerun_dual) as candidate:
                result = experiment.execute_case(case, arm, plans)
                self.assertIs(result["rerouted"], expected)
                self.assertEqual(result["proposal"], dict(outputs=[[0.] * 8], **proposal))
                self.assertEqual(result["action"], 0 if expected else 3)
                self.assertEqual(result["gap"], 0. if expected else gap)
                self.assertEqual(plans.product.apply.call_count, 1)
                self.assertEqual(plans.cutset.apply.call_count, int(expected))
                rerun, other = (control, candidate) if arm == "routed" else (candidate, control)
                other.assert_not_called()
                if expected:
                    rerun.assert_called_once_with(case, plans.cutset)
                else:
                    rerun.assert_not_called()

    def test_map_threshold_strict_to_adjacent_floats_for_both_arms(self):
        self.assertEqual(c.THRESHOLD, 0.01)
        for gap, expected in ((math.nextafter(0.01, 0.), True), (0.01, False),
                              (math.nextafter(0.01, 1.), False)):
            self._check_policy(gap, [0.2, 0.7, 0.8], expected, expected)

    def test_marginal_trigger_on_either_side_and_each_position(self):
        # +/- 0.005 from the bit boundary gives a two-way probability gap of 0.01.
        for bit in range(3):
            for boundary in (0.495, 0.505):
                for p, expected in ((boundary, False), (math.nextafter(boundary, 0.5), True),
                                    (math.nextafter(boundary, 1. if boundary > 0.5 else 0.), False),
                                    (0.5, True), (0.492, False), (0.508, False)):
                    marginal = [0.2, 0.7, 0.8]
                    marginal[bit] = p
                    self._check_policy(0.1, marginal, False, expected)

    def test_overlapping_triggers_charge_one_rerun_per_arm(self):
        self._check_policy(0., [0.5, 0.5, 0.5], True, True)
        self._check_policy(0.01, [0.498, 0.502, 0.5], False, True)

    def test_rerun_executes_all_steps_from_original_prior_in_order(self):
        for arm in ("routed", "dual"):
            with self.subTest(arm=arm):
                self._check_full_rerun(arm)

    def _check_full_rerun(self, arm):
        case = _case(4)
        plans = SimpleNamespace(product=object(), cutset=object())
        events, starts = [], []
        traces = {plans.product: [], plans.cutset: []}
        finalize = experiment.finalize

        def step(plan, row, q):
            trace = traces[plan]
            i = len(trace)
            events.append((plan, i))
            np.testing.assert_array_equal(row, case["features"][i])
            if i == 0:
                starts.append(q)
                self.assertFalse(np.shares_memory(q, case["incoming"]))
                np.testing.assert_array_equal(q, case["incoming"])
            else:
                previous = np.array(trace[-1]).reshape(2, 2, 2)
                np.testing.assert_array_equal(q, previous.transpose(case["permutations"][i-1]).ravel())
            out = q + (1. if plan is plans.product else -1.)
            if i == 3 and plan is plans.product:
                out.fill(0.)
            trace.append(out.tolist())
            return out

        def query(q, outer):
            self.assertIs(outer, case["outer"])
            events.append("query")
            return finalize(q, outer)

        with patch.object(experiment, "apply_step", step), patch.object(experiment, "finalize", query), \
                patch.object(experiment, "execute_case", wraps=experiment.execute_case) as execute:
            result = experiment.execute_case(case, arm, plans)
        self.assertEqual(execute.call_count, 1)
        self.assertEqual(events, [(plans.product, i) for i in range(4)] + ["query"]
                         + [(plans.cutset, i) for i in range(4)] + ["query"])
        self.assertFalse(np.shares_memory(*starts))
        self.assertIs(result["rerouted"], True)
        for plan, saved in ((plans.product, result["proposal"]), (plans.cutset, result)):
            self.assertEqual(saved["outputs"], traces[plan])
            expected = finalize(np.array(traces[plan][-1]), case["outer"])
            self.assertEqual({key: saved[key] for key in expected}, expected)

    def test_confident_route_always_computes_own_product_without_accessing_cutset(self):
        class ConfidentPlan:
            @property
            def cutset(self):
                raise AssertionError("accepted proposal accessed exact plan")

        case = _case()
        for arm in ("routed", "dual"):
            plans = ConfidentPlan()
            plans.product = Mock()
            plans.product.apply.side_effect = [np.eye(8)[i] * 4. for i in (4, 5, 6)]
            for i in (4, 5, 6):
                result = experiment.execute_case(case, arm, plans)
                self.assertIs(result["rerouted"], False)
                self.assertEqual(result["action"], i)
                self.assertEqual(result["proposal"], {key: result[key] for key in
                                 ("outputs", "log_z", "marginal", "action", "gap")})
            self.assertEqual(plans.product.apply.call_count, 3)

    def test_all_standalone_arms_copy_the_prior_and_query_even_on_ties(self):
        case = _case(2)
        with patch.object(experiment, "finalize", wraps=experiment.finalize) as query, \
                patch.object(experiment, "rerun_exact", side_effect=AssertionError("unexpected rerun")):
            starts = []
            for arm in ("enumerate", "cutset", "min_fill", "product"):
                plan = Mock()
                plan.apply.side_effect = [np.arange(8.), np.zeros(8)]
                result = experiment.execute_case(case, arm, plan)
                self.assertEqual(set(result), {"outputs", "log_z", "marginal", "action", "gap", "rerouted"})
                self.assertIs(result["rerouted"], False)
                self.assertEqual((result["action"], result["gap"]), (0, 0.))
                self.assertEqual(plan.apply.call_count, 2)
                initial = plan.apply.call_args_list[0].args[1]
                np.testing.assert_array_equal(initial, case["incoming"])
                self.assertFalse(any(np.shares_memory(initial, prev) for prev in [case["incoming"], *starts]))
                starts.append(initial)
                previous = np.arange(8.).reshape(2, 2, 2)
                np.testing.assert_array_equal(plan.apply.call_args.args[1], previous.transpose(2, 0, 1).ravel())
            self.assertEqual(query.call_count, 4)

    def test_timers_charge_both_setups_and_every_step_and_terminal_ranking(self):
        clock = 0
        compiled, executed, messages = [], [], []
        finalize = experiment.finalize

        def compile_kernel(arm, n, edges):
            nonlocal clock
            clock += 11
            serial = len(compiled)
            compiled.append(arm)

            def step(row, q):
                nonlocal clock
                clock += 7
                executed.append(serial)
                return np.zeros(8)

            return SimpleNamespace(apply=step, numeric_bytes=100 + serial)

        def query(q, outer):
            nonlocal clock
            result = finalize(q, outer)
            clock += 13
            return result

        case = dict(_case(2), id="invented")
        cell = dict(n=8, seed=777, family="ring", cases=[case], edges=())
        with patch.object(experiment.kernels, "compile_plan", compile_kernel), \
                patch.object(experiment.time, "perf_counter_ns", lambda: clock), \
                patch.object(experiment, "finalize", query):
            rows, setups = experiment.measure(dict(cells=[cell]), lambda *args: messages.append(args))
        order = list(data.arm_order(8, 0, 0, 0))
        self.assertCountEqual(order, c.ARMS)
        self.assertEqual([s["arm"] for s in setups], order)
        serials_by_arm, expected_kernels = {}, []
        for setup in setups:
            arm = setup["arm"]
            first = len(expected_kernels)
            expected_kernels.extend(["product", "cutset"] if arm in ("routed", "dual") else [arm])
            indices = range(first, len(expected_kernels))
            serials_by_arm[arm] = indices
            self.assertEqual(setup["setup_ns"], 11 * len(indices))
            self.assertEqual(setup["numeric_bytes"], sum(100 + idx for idx in indices))
        self.assertEqual(compiled, expected_kernels)
        self.assertEqual(messages, [("c371_cell_complete", dict(seed=777, n=8, family="ring",
                                                                cumulative_tasks=len(c.ARMS)**2))])
        expected = [(arm, repeat) for repeat in range(len(c.ARMS)) for arm in data.arm_order(8, 0, 0, repeat)]
        self.assertEqual([(r["arm"], r["repeat"]) for r in rows], expected)
        serials = []
        for row in rows:
            route = row["arm"] in ("routed", "dual")
            self.assertIs(row["rerouted"], route)
            self.assertEqual(row["wall_ns"], (2 * 7 + 13) * (2 if route else 1))
            serials.extend(idx for idx in serials_by_arm[row["arm"]] for _ in range(2))
        self.assertEqual(executed, serials)

    def test_per_case_schedule_covers_all_arms_and_positions(self):
        for n in c.SIZES:
            arms = c.active_arms(n)
            for cell, case in ((0, 0), (5, 8), (24, 77), (35, 215)):
                schedule = [data.arm_order(n, cell, case, repeat) for repeat in range(len(arms))]
                for row in schedule:
                    self.assertCountEqual(row, arms)
                for column in zip(*schedule, strict=True):
                    self.assertCountEqual(column, arms)

    def test_real_plans_select_complete_trajectories_on_invented_inputs(self):
        cell = data.build_dataset(c.fixture_configuration())["cells"][0]
        case = next(item for item in cell["cases"] if item["depth"] == 4)
        plans = {arm: experiment.compile_plan(arm, cell["n"], cell["edges"])
                 for arm in ("product", "cutset", "routed", "dual")}
        for kind in ("product", "cutset"):
            self.assertEqual(len({id(plans[kind]), id(getattr(plans["routed"], kind)),
                                  id(getattr(plans["dual"], kind))}), 3)
        probe = experiment.execute_case(case, "product", plans["product"])
        # Choose a terminal distribution with both triggers, neither, or just a marginal tie.
        for probabilities, routed, dual in (
                ([0.125] * 8, True, True),
                ([0.50, 0.20, 0.10, 0.08, 0.05, 0.04, 0.02, 0.01], False, False),
                ([0.32, 0.08, 0.06, 0.04, 0.21, 0.12, 0.10, 0.07], False, True)):
            outer = np.log(probabilities) - np.array(probe["outputs"][-1])
            current = dict(case, outer=outer)
            product = experiment.execute_case(current, "product", plans["product"])
            exact = experiment.execute_case(current, "cutset", plans["cutset"])
            self.assertNotEqual(product["outputs"], exact["outputs"])
            product.pop("rerouted")
            exact.pop("rerouted")
            for arm, expected in (("routed", routed), ("dual", dual)):
                result = experiment.execute_case(current, arm, plans[arm])
                self.assertEqual(result.pop("proposal"), product)
                self.assertIs(result.pop("rerouted"), expected)
                self.assertEqual(result, exact if expected else product)

    def test_unregistered_arms_and_bad_intermediate_values_fail_closed(self):
        with patch.object(experiment.kernels, "compile_plan", side_effect=AssertionError("inactive plan")):
            for n, arm in ((12, "enumerate"), (8, "fixed"), (8, "isolated"), (5, "routed")):
                with self.assertRaises(ValueError):
                    experiment.compile_plan(arm, n, ())
                with self.assertRaises(ValueError):
                    experiment.execute_case(dict(_case(), n=n), arm, None)
        for bad in (np.full(8, np.nan), np.full(8, np.inf), np.zeros(7), np.zeros(8, dtype=np.float32)):
            plans = SimpleNamespace(product=Mock(), cutset=Mock())
            plans.product.apply.return_value = bad
            for arm in ("routed", "dual"):
                with self.assertRaisesRegex(ValueError, "complete finite float64 boundary"):
                    experiment.execute_case(_case(2), arm, plans)
            plans.cutset.apply.assert_not_called()

    def test_registered_work_and_fixture_separation(self):
        cfg = c.fixture_configuration()
        self.assertEqual(cfg, dict(fixture=True, domain="c371-invented-fixture-v1",
                                   cases_per_template=1, seeds=[910371], sizes=[8, 12]))
        self.assertEqual(c.native_configuration(), dict(fixture=False, domain="c371-native-v1",
                         cases_per_template=24, seeds=[371001, 371002, 371003], sizes=[8, 12, 16, 24]))
        self.assertEqual(c.ARMS, ("enumerate", "cutset", "min_fill", "product", "routed", "dual"))
        self.assertEqual(c.EXACT, c.ARMS[:3])
        self.assertEqual(c.REFERENCE, "cutset")
        for n in c.SIZES:
            self.assertEqual(c.active_arms(n), c.ARMS if n == 8 else c.ARMS[1:])
        for config, phase, tasks, steps, enum, common in (
                (None, "producer", 215784, 503496, 11664, 40824),
                (None, "verifier", 40824, 95256, 1944, 7776),
                (cfg, "producer", 1647, 3843, 162, 297),
                (cfg, "verifier", 297, 693, 27, 54)):
            base = dict(tasks=tasks, local_calls=steps, final_queries=tasks, enumerate=enum,
                        cutset=common, min_fill=common, product=common, routed=common, dual=common,
                        reroute_1=0, reroute_2=0, reroute_4=0,
                        dual_reroute_1=0, dual_reroute_2=0, dual_reroute_4=0)
            self.assertEqual(c.expected_work(config, phase), base)
            self.assertEqual(c.expected_work(config, phase, (2, 3, 5), (3, 4, 7)),
                             dict(base, local_calls=steps + 28 + 39, final_queries=tasks + 10 + 14,
                                  reroute_1=2, reroute_2=3, reroute_4=5,
                                  dual_reroute_1=3, dual_reroute_2=4, dual_reroute_4=7))
            for invalid in ((0, 0), (True, 0, 0), (0, -1, 0), (0, 0, common // 3 + 1)):
                for field in ("reroutes", "dual_reroutes"):
                    with self.assertRaises(ValueError):
                        c.expected_work(config, phase, **{field: invalid})
        for change in (dict(fixture=False), dict(sizes=[8]), dict(cases_per_template=True),
                       dict(seeds=[910371.0]), dict(seeds=(910371,))):
            with self.assertRaises(ValueError):
                c.validate_configuration(dict(cfg, **change))
        with patch.object(data.sys, "platform", "linux"), patch.object(
                data, "_wiring", side_effect=AssertionError("unexpected native generation")):
            with self.assertRaises(ValueError):
                data.build_dataset(c.native_configuration())
            with self.assertRaises(ValueError):
                experiment.run(None, None, "a" * 40)

    def test_paired_wiring_and_instrumented_producer_work(self):
        cfg = c.fixture_configuration()
        dataset = data.build_dataset(cfg)
        self.assertEqual(dataset["binding"], data.build_dataset(cfg)["binding"])
        for n in cfg["sizes"]:
            ring, tail, union = [cell for cell in dataset["cells"] if cell["n"] == n]
            self.assertEqual(set(union["edges"]) - set(tail["edges"]), {(3, n + 2)})
            self.assertEqual(set(union["edges"]) - set(ring["edges"]), {(3, 5)})
            for cell in (ring, tail):
                columns = list(range(n + 3)) + [n + 3 + union["edges"].index(edge) for edge in cell["edges"]]
                for case, common in zip(cell["cases"], union["cases"], strict=True):
                    self.assertNotEqual(case["id"], common["id"])
                    self.assertEqual(case["pair_id"], common["pair_id"])
                    self.assertEqual(case["permutations"], common["permutations"])
                    self.assertNotIn("target", case)
                    for key in ("incoming", "outer"):
                        np.testing.assert_array_equal(case[key], common[key])
                        self.assertFalse(case[key].flags.writeable)
                    np.testing.assert_array_equal(case["features"], common["features"][:, columns])
                    self.assertFalse(case["features"].flags.writeable)
        with patch.object(experiment, "execute_case", wraps=experiment.execute_case) as tasks, \
                patch.object(experiment, "apply_step", wraps=experiment.apply_step) as steps, \
                patch.object(experiment, "finalize", wraps=experiment.finalize) as queries, \
                patch.object(experiment, "rerun_exact", wraps=experiment.rerun_exact) as reruns, \
                patch.object(experiment, "rerun_dual", wraps=experiment.rerun_dual) as dual_reruns:
            rows, _ = experiment.measure(dataset)
        depths = {case["id"]: case["depth"] for cell in dataset["cells"] for case in cell["cases"]}
        extras = {}
        for arm, spy in (("routed", reruns), ("dual", dual_reruns)):
            flagged = [r for r in rows if r["arm"] == arm and r["rerouted"]]
            self.assertEqual([call.args[0]["id"] for call in spy.call_args_list],
                             [r["case_id"] for r in flagged])
            extras[arm] = [sum(depths[r["case_id"]] == d for r in flagged) for d in c.DEPTHS]
        work = c.expected_work(cfg, reroutes=extras["routed"], dual_reroutes=extras["dual"])
        self.assertEqual((tasks.call_count, steps.call_count, queries.call_count),
                         (work["tasks"], work["local_calls"], work["final_queries"]))
        for arm in c.ARMS:
            self.assertEqual(sum(call.args[1] == arm for call in tasks.call_args_list), work[arm])
