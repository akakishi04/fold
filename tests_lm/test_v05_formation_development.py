"""Small invented examples for the developer runner. No DEV scores or TEST."""
import unittest
from unittest.mock import patch

import numpy as np

from tools import formation_development as runner


def _cell(split="TRAIN", depth=1):
    return runner.data._paired_cells(81, split, 8, ("triangle_tail",),
                                     (depth,), ("pair_cycle",), 1)[0]


class DevelopmentTests(unittest.TestCase):
    def test_teacher_on_unseen_incoming(self):
        cell = _cell()
        (columns, targets, contexts), _, worst = runner._teach([cell])
        self.assertLess(worst, 1.e-10)
        case = cell["cases"][0]
        row = case["features"][0]
        enum = runner.kernels.compile_plan("enumerate", 8, cell["edges"])
        base, design = runner.op.compile_formation(8, cell["edges"], (), ()).design(row)
        np.testing.assert_array_equal(columns[0], design)
        np.testing.assert_allclose(contexts.sum(), 1.)
        for q in (np.arange(8, dtype=float), -np.arange(8, dtype=float)):
            actual = np.logaddexp.reduce(base + targets[0] + q[None, :], axis=1)
            np.testing.assert_allclose(actual, enum.apply(row, q), rtol=0., atol=1.e-10)

    def test_no_teaching_on_evaluation_cases(self):
        for cell in (_cell("DEV"), _cell(depth=2), dict(_cell(), family="ring_chord")):
            with self.assertRaises(ValueError):
                runner._teach([cell])

    def test_timing_order(self):
        for repeat in (0, 1):
            runs = [runner._order(i, repeat) for i in range(8)]
            for column in zip(*runs):
                self.assertCountEqual(column, runner.ARMS)
            self.assertCountEqual([(a, b) for row in runs for a, b in zip(row, row[1:])],
                                  [(a, b) for a in runner.ARMS for b in runner.ARMS if a != b])

    def test_learned_uses_only_its_own_state(self):
        cell = _cell("DEV", 4)
        case = cell["cases"][0]
        model = ((0, 1, 3, 6, 7), (.7, -.8, -1., .2, .15))
        plan = runner._compile("formed", cell, {"formed": model})
        with patch.object(runner.kernels, "compile_plan", side_effect=AssertionError), \
                patch.object(runner.replay, "execute_case", side_effect=AssertionError):
            trace = runner._execute("formed", plan, case)
        self.assertFalse(trace["rerouted"])
        q = case["incoming"].copy()
        for i, row in enumerate(case["features"]):
            if i:
                q = runner.replay.graph.permute_boundary_table(q[None], case["permutations"][i-1])[0]
            q = np.logaddexp.reduce(plan.log_kernel(row) + q[None, :], axis=1)
            np.testing.assert_allclose(trace["outputs"][i], q, rtol=0., atol=1.e-10)

    def test_inventory_and_budgets(self):
        models = {key: ((0, 1, 3, 6, 7), (.7, -.8, -1., .2, .15)) for key in runner.LEARNED}
        rows, plans, worst, count = runner.evaluate([_cell("DEV", 2)], models)
        self.assertEqual((len(rows), len(plans), count), (1, 8, 1))
        self.assertLess(worst, 1.e-10)
        self.assertEqual(rows[0]["group"], "same_known")
        self.assertEqual(runner._bucket(dict(n=12, family="ring_chord")), "same_combined")
        self.assertEqual(runner._bucket(dict(n=16, family="ring_chord")), "larger_combined")
        metrics = runner.summarize(rows)["arms"]
        for arm in runner.ARMS:
            self.assertEqual(len(rows[0]["scores"][arm]["ns"]), 2)
            self.assertEqual(metrics[arm]["local_calls"], 4 * (1 + metrics[arm]["rerun"]))
            if arm not in ("routed", "dual"):
                self.assertEqual(metrics[arm]["rerun"], 0)
        self.assertEqual(metrics["fixed"]["trajectory"], metrics["formed"]["trajectory"])
        self.assertEqual(metrics["cutset"]["trajectory"]["maximum"], 0.)
