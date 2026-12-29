"""Independent algebra, fitting boundaries, paired accounting and trajectory checks."""
from collections import Counter
from itertools import permutations
import unittest
from unittest.mock import patch

import numpy as np

from tools import split_scale_development as study
from tools import topology_scale_diagnostic as old


class SplitScaleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graphs = study.data.layouts()
        with patch.object(study.data, "queries_for_pair", side_effect=AssertionError):
            cls.weights, cls.stats = study.fit(cls.graphs)

    def test_independent_recovery_in_presence_of_the_other_component(self):
        random = np.random.default_rng(415)
        x = random.normal(size=(22, 8, 8, 2))
        scale, contrast = [0.5, -0.8], [-0.2, 1.6]
        mean = x.mean(axis=(1, 2), keepdims=True)
        d = mean @ scale + (x - mean) @ contrast
        for name, expected in (("scale", scale), ("contrast", contrast)):
            np.testing.assert_allclose(study.estimate(x, d, name), expected, atol=1e-13, rtol=0)
        np.testing.assert_allclose(study.estimate(x, x @ scale, "pooled"), scale,
                                   atol=1e-13, rtol=0)

    def test_rejects_non_identifiable_and_nonfinite_inputs(self):
        x = np.ones((3, 8, 8, 2))
        d = np.zeros((3, 8, 8))
        for name in ("scale", "contrast", "pooled", "unknown"):
            with self.assertRaises(ValueError):
                study.estimate(x, d, name)
        x[0, 0, 0, 1] = np.nan
        with self.assertRaises(ValueError):
            study.estimate(x, d, "scale")
        with self.assertRaises(ValueError):
            study.Split(contrast=(np.inf, 1.))
        with self.assertRaises(ValueError):
            study.fit((*self.graphs[1:], self.graphs[4]))

    def test_previous_post_hoc_operation_is_reproduced_after_refitting(self):
        self.assertEqual(self.stats["teacher_rows"], 320)
        self.assertEqual(self.stats["teacher_bytes"], 320 * 64 * 8)
        for graph in self.graphs:
            row = next(study.data.queries_for_pair(graph.pair)).local[0]
            base, terms = study.dev.Approximation(graph.edges).terms(row)
            outputs = {k: w.apply(base, terms) for k, w in self.weights.items() if k != "zero"}
            projected = old.CommonShift(self.weights["pooled"]).apply(base, terms)
            np.testing.assert_allclose(outputs["projected"], projected, atol=1e-13, rtol=0)
            fixed = base + terms.sum(axis=-1)
            np.testing.assert_allclose(outputs["half"], fixed + .5 * terms[:, :, 1].mean(),
                                       atol=1e-13, rtol=0)
            self.assertAlmostEqual(outputs["contrast"].mean(), fixed.mean(), places=13)
            np.testing.assert_allclose(outputs["joint"], outputs["scale"] + outputs["contrast"]
                                       - fixed, atol=1e-13, rtol=0)

    def test_zero_field_control_uses_only_the_three_cycle_couplings(self):
        for graph in self.graphs[:4]:
            row = next(study.data.queries_for_pair(graph.pair)).local[0]
            plan = study.plan("zero", graph.edges)
            base, terms, actual = plan.terms(row)
            analytic = np.log1p(np.prod(np.tanh(row[15:18])))
            self.assertAlmostEqual(analytic, actual, places=14)
            expected = base + terms.sum(axis=-1) - terms[..., 1].mean() + analytic
            np.testing.assert_allclose(self.weights["zero"].apply(base, terms, actual),
                                       expected, rtol=0., atol=1e-14)
            blank = np.zeros(26)
            blank[15:20] = row[15:20]
            np.testing.assert_allclose(self.weights["zero"].apply(*plan.terms(blank)),
                                       study.dev.CompiledExact(graph.edges).log_kernel(blank),
                                       atol=1e-13, rtol=0)

    def test_reconstruct_log_z_from_summed_shifts_without_changing_incoming_state(self):
        for graph in self.graphs:
            task = list(study.data.queries_for_pair(graph.pair))[-1]
            plan = study.plan("unit", graph.edges)
            unit = study.dev._run(plan, "unit", self.weights, task)
            for arm in ("scale", "projected", "half", "zero"):
                shifted = study.dev._run(study.plan(arm, graph.edges), arm, self.weights, task)
                offsets = []
                for row in task.local:
                    base, x = plan.terms(row)
                    if arm == "zero":
                        offsets.append(np.log1p(np.tanh(row[15:18]).prod()) - x[..., 1].mean())
                    else:
                        offsets.append(x.reshape(-1, 2).mean(axis=0) @ self.weights[arm].scale)
                np.testing.assert_allclose(shifted[0], unit[0] + np.cumsum(offsets)[:, None],
                                           rtol=0, atol=1e-12)
                self.assertAlmostEqual(shifted[1], unit[1] + sum(offsets), places=12)
                np.testing.assert_allclose(shifted[2], unit[2], atol=1e-12, rtol=0)

    def test_adjacent_pairs_and_positions_balanced_per_task(self):
        for task in (0, 1, 71):
            orders = [study.order(task, i) for i in range(len(study.ARMS))]
            for position in zip(*orders, strict=True):
                self.assertCountEqual(position, study.ARMS)
            pairs = Counter(p for order in orders for p in zip(order, order[1:]))
            self.assertEqual(pairs, {p: 1 for p in permutations(study.ARMS, 2)})

    def test_paired_error_counts_ignore_roundoff_and_keep_both_directions(self):
        errors = np.array([[0., 0., 1.], [1., 0., 2.], [2., 0., 3.]])
        control = np.array([[1., 1e-14, 0.]] * 3)
        result = study.paired(errors, control)
        self.assertEqual(result["trajectory"], dict(improved=1, worse=1, tied=1))
        self.assertEqual(result["log_z"]["tied"], 3)
        self.assertEqual(result["marginal"]["worse"], 3)

    def test_controls_detect_corrupt_results(self):
        results = {k: (np.zeros((1, 8)), 0., np.zeros(3)) for k in study.ARMS}
        for arm in ("min_fill", "projected", "joint"):
            results[arm][2][0] = 1e-5
            with self.assertRaises(ValueError):
                study.check_controls(results)
            results[arm][2][0] = 0.

    def test_summary_counts_one_result_per_case_and_keeps_timings_separate(self):
        panels = {i: list(study.data.queries_for_pair(i))[::24] for i in range(5)}
        with patch.object(study.data, "queries_for_pair", side_effect=panels.__getitem__):
            result = study.measure()
        self.assertEqual((result["unique_numeric_inputs"], result["tasks"]), (15, 60))
        for name, arm in result["summary"]["all"]["all"].items():
            self.assertEqual(arm["tasks"], 60)
            self.assertEqual(len(arm["pass_us"]), len(study.ARMS))
            self.assertEqual(len(result["setup_ns_by_layout"][name]), 20)
            for comparison in arm["vs"].values():
                for counts in comparison.values():
                    self.assertEqual(sum(counts.values()), 60)
        self.assertEqual(result["summary"]["both"]["4"]["scale"]["tasks"], 5)
        self.assertEqual(result["summary"]["all"]["all"]["joint"]["vs"]["unit"]
                         ["log_z"].keys(), {"improved", "worse", "tied"})
