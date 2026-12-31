"""V5-B C370 online policy tests on invented inputs and instrumented plans."""
from __future__ import annotations

import math
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np

from fold_lm.v05_benchmarks import c370_route_contract as c
from fold_lm.v05_benchmarks import c370_route_data as data
from fold_lm.v05_benchmarks import c370_route_experiment as experiment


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

    def test_threshold_strict_to_adjacent_floats(self):
        self.assertEqual(c.THRESHOLD, 0.01)
        for gap, expected in ((math.nextafter(0.01, 0.), True), (0.01, False),
                              (math.nextafter(0.01, 1.), False)):
            case = _case()
            plans = SimpleNamespace(product=Mock(), cutset=Mock())
            plans.product.apply.return_value = np.zeros(8)
            plans.cutset.apply.return_value = np.ones(8)
            proposal = dict(action=3, gap=gap, marginal=[0.5] * 3, log_z=0.)
            # An exact tie after recomputation must not trigger a second rerun.
            exact = dict(action=0, gap=0., marginal=[0.5] * 3, log_z=1.)
            with self.subTest(gap=gap), patch.object(experiment, "finalize", side_effect=[proposal, exact]), \
                    patch.object(experiment, "rerun_exact", wraps=experiment.rerun_exact) as rerun:
                result = experiment.execute_case(case, "routed", plans)
                self.assertIs(result["rerouted"], expected)
                self.assertEqual(result["proposal"], dict(outputs=[[0.] * 8], **proposal))
                self.assertEqual(result["action"], 0 if expected else 3)
                self.assertEqual(result["gap"], 0. if expected else gap)
                self.assertEqual(plans.product.apply.call_count, 1)
                self.assertEqual(plans.cutset.apply.call_count, int(expected))
                if expected:
                    rerun.assert_called_once_with(case, plans.cutset)
                else:
                    rerun.assert_not_called()

    def test_rerun_executes_all_steps_from_original_prior_in_order(self):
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
            result = experiment.execute_case(case, "routed", plans)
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
            product = Mock()

            @property
            def cutset(self):
                raise AssertionError("accepted proposal accessed exact plan")

        case, plans = _case(), ConfidentPlan()
        plans.product.apply.side_effect = [np.eye(8)[i] * 4. for i in (4, 5, 6)]
        with patch.object(experiment, "rerun_exact", side_effect=AssertionError("unexpected rerun")):
            for i in (4, 5, 6):
                result = experiment.execute_case(case, "routed", plans)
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
        self.assertEqual(compiled, ["enumerate", "cutset", "min_fill", "product", "product", "cutset"])
        self.assertEqual([s["arm"] for s in setups], list(c.ARMS))
        self.assertEqual([s["setup_ns"] for s in setups], [11, 11, 11, 11, 22])
        self.assertEqual([s["numeric_bytes"] for s in setups], [100, 101, 102, 103, 209])
        self.assertEqual(messages, [("c370_cell_complete", dict(seed=777, n=8, family="ring",
                                                                cumulative_tasks=25))])
        expected = [(arm, repeat) for repeat in range(5) for arm in c.ARMS[repeat:] + c.ARMS[:repeat]]
        self.assertEqual([(r["arm"], r["repeat"]) for r in rows], expected)
        serials = []
        for row in rows:
            route = row["arm"] == "routed"
            self.assertIs(row["rerouted"], route)
            self.assertEqual(row["wall_ns"], (2 * 7 + 13) * (2 if route else 1))
            serials.extend([4, 4, 5, 5] if route else [c.ARMS.index(row["arm"])] * 2)
        self.assertEqual(executed, serials)

    def test_real_plans_select_complete_trajectories_on_invented_inputs(self):
        cell = data.build_dataset(c.fixture_configuration())["cells"][0]
        case = next(item for item in cell["cases"] if item["depth"] == 4)
        plans = {arm: experiment.compile_plan(arm, cell["n"], cell["edges"])
                 for arm in ("product", "cutset", "routed")}
        self.assertIsNot(plans["routed"].product, plans["product"])
        self.assertIsNot(plans["routed"].cutset, plans["cutset"])
        probe = experiment.execute_case(case, "product", plans["product"])
        for boost in (0., 3.):
            outer = -np.array(probe["outputs"][-1])
            outer[3] += boost
            current = dict(case, outer=outer)
            product = experiment.execute_case(current, "product", plans["product"])
            exact = experiment.execute_case(current, "cutset", plans["cutset"])
            self.assertNotEqual(product["outputs"], exact["outputs"])
            result = experiment.execute_case(current, "routed", plans["routed"])
            product.pop("rerouted")
            exact.pop("rerouted")
            self.assertEqual(result.pop("proposal"), product)
            self.assertIs(result.pop("rerouted"), boost == 0.)
            self.assertEqual(result, exact if boost == 0. else product)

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
            with self.assertRaisesRegex(ValueError, "complete finite float64 boundary"):
                experiment.execute_case(_case(2), "routed", plans)
            plans.cutset.apply.assert_not_called()

    def test_registered_work_and_fixture_separation(self):
        cfg = c.fixture_configuration()
        self.assertEqual(cfg, dict(fixture=True, domain="c370-invented-fixture-v1",
                                   cases_per_template=1, seeds=[910370], sizes=[8, 12]))
        self.assertEqual(c.native_configuration(), dict(fixture=False, domain="c370-native-v1",
                         cases_per_template=24, seeds=[370001, 370002, 370003], sizes=[8, 12, 16, 24]))
        self.assertEqual(c.ARMS, ("enumerate", "cutset", "min_fill", "product", "routed"))
        self.assertEqual(c.EXACT, c.ARMS[:3])
        self.assertEqual(c.REFERENCE, "cutset")
        for n in c.SIZES:
            self.assertEqual(c.active_arms(n), c.ARMS if n == 8 else c.ARMS[1:])
        for config, phase, tasks, steps, enum, common in (
                (None, "producer", 141912, 331128, 9720, 33048),
                (None, "verifier", 33048, 77112, 1944, 7776),
                (cfg, "producer", 1107, 2583, 135, 243),
                (cfg, "verifier", 243, 567, 27, 54)):
            base = dict(tasks=tasks, local_calls=steps, final_queries=tasks, enumerate=enum,
                        cutset=common, min_fill=common, product=common, routed=common,
                        reroute_1=0, reroute_2=0, reroute_4=0)
            self.assertEqual(c.expected_work(config, phase), base)
            self.assertEqual(c.expected_work(config, phase, (2, 3, 5)),
                             dict(base, local_calls=steps + 28, final_queries=tasks + 10,
                                  reroute_1=2, reroute_2=3, reroute_4=5))
            for invalid in ((0, 0), (True, 0, 0), (0, -1, 0), (0, 0, common // 3 + 1)):
                with self.assertRaises(ValueError):
                    c.expected_work(config, phase, invalid)
        for change in (dict(fixture=False), dict(sizes=[8]), dict(cases_per_template=True),
                       dict(seeds=[910370.0]), dict(seeds=(910370,))):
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
                patch.object(experiment, "rerun_exact", wraps=experiment.rerun_exact) as reruns:
            rows, _ = experiment.measure(dataset)
        depths = {case["id"]: case["depth"] for cell in dataset["cells"] for case in cell["cases"]}
        extras = [sum(r["rerouted"] for r in rows if depths[r["case_id"]] == d) for d in c.DEPTHS]
        work = c.expected_work(cfg, reroutes=extras)
        self.assertEqual(reruns.call_count, sum(extras))
        self.assertEqual((tasks.call_count, steps.call_count, queries.call_count),
                         (work["tasks"], work["local_calls"], work["final_queries"]))
        for arm in c.ARMS:
            self.assertEqual(sum(call.args[1] == arm for call in tasks.call_args_list), work[arm])
