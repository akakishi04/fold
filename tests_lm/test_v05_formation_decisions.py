"""V5-B training and development query scoring on invented terminals."""
import unittest
from unittest.mock import Mock, patch

import numpy as np

from fold_lm.v05_benchmarks import c371_route_experiment as replay
from fold_lm.v05_benchmarks import c371_route_metrics as metrics
from fold_lm.v05_benchmarks.formation_decisions import dual_reference, evaluate


def _trace(table, query):
    result = replay.finalize(table, query)
    return np.array([*table, *result["marginal"], result["log_z"]])


def _scalar(truth, prediction, query):
    # C371 uses the sum of bit regrets. Here an action is compared to
    # the average decision on a uniformly chosen one of the three bits.
    a, b = _trace(truth, query), _trace(prediction, query)
    exact, candidate, _, _ = metrics._decisions(dict(depth=1, outer=query),
                                               dict(cutset=a, product=b, routed=b, dual=b))
    outcome = metrics._outcome(exact, candidate)
    joint = sum((p - q)**2 for p, q in zip(exact.probabilities, candidate.probabilities))
    bit = sum((p - q)**2 for p, q in zip(exact.marginal, candidate.marginal)) / 3
    return outcome.regret, outcome.bit_regret / 3, .5 * (joint + bit), outcome.flip, any(outcome.bits)


class FormationDecisionTests(unittest.TestCase):
    def test_scalar_reference(self):
        rng = np.random.default_rng(940)
        truth, candidates, bank = (rng.normal(size=shape) for shape in ((8,), (7, 8), (19, 8)))
        actual = evaluate(truth, candidates, bank)
        rows = np.array([[_scalar(truth, row, outer) for outer in bank] for row in candidates])
        for column, name in enumerate(("map_loss", "bit_loss", "brier")):
            self.assertEqual(actual[name].shape, (7,))
            np.testing.assert_allclose(actual[name], rows[:, :, column].mean(axis=1), atol=3.e-16, rtol=0)
        for column, name in enumerate(("map_flip", "bit_flip"), 3):
            self.assertTrue(np.issubdtype(actual[name].dtype, np.integer))
            np.testing.assert_array_equal(actual[name], rows[:, :, column].sum(axis=1))

    def test_single_bit_and_all_bit_errors_count_as_one(self):
        # Exterior cancels a large constant. The other masses underflow to zero.
        tables = np.full((3, 8), -2000.)
        tables[np.arange(3), [0, 1, 7]] = 0.
        result = evaluate(tables[0], tables, np.full((1, 8), 9000.))
        for key in ("map_flip", "bit_flip", "map_loss"):
            np.testing.assert_array_equal(result[key], [0, 1, 1])
        np.testing.assert_allclose(result["bit_loss"], [0, 1/3, 1])
        np.testing.assert_allclose(result["brier"], [0, 7/6, 1.5])

    def test_ties_have_zero_regret_and_map_uses_logits(self):
        # A uniform truth chooses MAP 0 and bit actions 111. Only log space
        # separates the second prediction's winner from the other scores.
        candidates = np.zeros((3, 8))
        candidates[0, 0] = 2.
        candidates[1, 7] = 1.e-20
        candidates[2, 7] = 2.
        result = evaluate(np.zeros(8), candidates, np.zeros((1, 8)))
        np.testing.assert_array_equal(result["map_flip"], [0, 1, 1])
        np.testing.assert_array_equal(result["bit_flip"], [1, 0, 0])
        for key in ("map_loss", "bit_loss"):
            np.testing.assert_array_equal(result[key], np.zeros(3))

    def test_workload_shape_offsets_and_read_only_inputs(self):
        rng = np.random.default_rng(813)
        truth = rng.integers(-9, 10, size=8).astype(float)
        predicted = np.tile(truth, (126, 1)) + np.arange(126)[:, None]
        bank = rng.integers(-5, 6, size=(128, 8)).astype(float)
        for values in (truth, predicted, bank):
            values.setflags(write=False)
        result = evaluate(truth, predicted, bank)
        for value in result.values():
            np.testing.assert_array_equal(value, np.zeros(126))

    def test_validate_every_input(self):
        valid = (np.zeros(8), np.zeros((1, 8)), np.zeros((1, 8)))
        for i, item in enumerate(valid):
            for invalid in (None, item.tolist(), item.astype("f4"), item[..., :7],
                            item[:0], item[None], item + np.inf, item + np.nan):
                with self.assertRaises(ValueError):
                    evaluate(*valid[:i], invalid, *valid[i+1:])
        with self.assertRaises(FloatingPointError):
            evaluate(np.full(8, 1.e308), valid[1], np.full((1, 8), 1.e308))


class DualReferenceTests(unittest.TestCase):
    def _compare(self, case, plan, truth, bank):
        results = [replay.execute_case(dict(case, outer=query), "dual", plan) for query in bank]
        rows = np.array([_scalar(truth, np.array(r["outputs"][-1]), q)
                         for r, q in zip(results, bank, strict=True)])
        with patch.object(replay, "rerun_dual", wraps=replay.rerun_dual) as rerun:
            scores = dual_reference(case, plan, truth, bank)
        flags = [r["rerouted"] for r in results]
        self.assertEqual(rerun.call_count, int(any(flags)))
        self.assertEqual(scores["reroutes"], sum(flags))
        for i, name in enumerate(("map_loss", "bit_loss", "brier")):
            self.assertAlmostEqual(scores[name], rows[:, i].mean(), delta=3.e-16)
        for i, name in enumerate(("map_flip", "bit_flip"), 3):
            self.assertEqual(scores[name], rows[:, i].sum())
        return flags

    def test_dual_mixed_all_none(self):
        rng = np.random.default_rng(784)
        edges = replay.data._wiring("decision-unit", 21, 8)["ring_chord"]
        plan = replay.compile_plan("dual", 8, edges)
        case = dict(n=8, incoming=rng.uniform(-.5, .5, size=8), outer=np.zeros(8),
                    features=rng.uniform(-.45, .45, size=(2, plan.product.width)),
                    permutations=[[1, 2, 0]])
        truth = np.asarray(replay._trajectory(case, plan.cutset)["outputs"][-1])
        proposal = np.asarray(replay._trajectory(case, plan.product)["outputs"][-1])
        # MAP only, one bit only, neither, neither.
        bank = np.log([[4, 4, 1, 2, 1, 1, 1, 1], [7, 1, 1, 1, 4, 2, 2, 2],
                       [7, 1, 1, 1, 1, 1, 1, 1], [1, 1, 1, 1, 1, 1, 1, 8]]) - proposal
        self.assertEqual(self._compare(case, plan, truth, bank[:3]), [True, True, False])
        self.assertEqual(self._compare(case, plan, truth, bank[:2]), [True, True])
        self.assertEqual(self._compare(case, plan, truth, bank[2:]), [False, False])
        with self.assertRaises(ValueError):
            dual_reference(case, plan, truth + .001, bank)

    def test_dual_nonzero_regrets_and_boundary(self):
        plan = Mock()
        truth = np.zeros(8)
        truth[7] = 5.
        plan.cutset.apply.return_value = truth
        plan.product.apply.return_value = np.zeros(8)
        case = dict(n=8, incoming=np.zeros(8), outer=np.zeros(8), features=np.zeros((1, 1)))
        bank = np.log([[7, 1, 1, 1, 1, 1, 1, 1], [1, 1, 1, 1, 1, 1, 1, 1],
                       [69, 10, 10, 10, 41, 20, 20, 20], [40, 39, 8, 9, 1, 1, 1, 1]])
        self._compare(case, plan, truth, bank)
        scores = dual_reference(case, plan, truth, bank)
        self.assertGreater(scores["map_loss"], 0)
        self.assertGreater(scores["bit_loss"], 0)
        with self.assertRaises(ValueError):
            dual_reference(case, plan, truth, bank[:0])
