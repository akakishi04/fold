"""V5-B single-query scoring on invented terminal states only."""
import json
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c371_route_experiment as replay
from fold_lm.v05_benchmarks import c371_route_metrics as metrics
from fold_lm.v05_benchmarks import formation_decisions as previous
from fold_lm.v05_benchmarks import replay_targets as target


def _flat(table, outer):
    query = replay.finalize(table, outer)
    return np.array([*table, *query["marginal"], query["log_z"]])


class ReplayTargetTests(unittest.TestCase):
    def test_scalar_reference_and_single_query_agree(self):
        rng = np.random.default_rng(39)
        truth, proposed, outer = rng.normal(size=(3, 121, 8))
        for table in (proposed, truth, outer):
            table.setflags(write=False)
        pred = target.observe(proposed, outer)
        exact = target.observe(truth, outer)
        scores = target.compare(pred, exact)
        self.assertEqual(pred["action"].dtype, np.int64)
        for i, (t, p, q) in enumerate(zip(truth, proposed, outer, strict=True)):
            a, b = _flat(t, q), _flat(p, q)
            ref, action, _, _ = metrics._decisions(dict(depth=1, outer=q),
                                                  dict(cutset=a, product=b, routed=b, dual=b))
            outcome = metrics._outcome(ref, action)
            self.assertEqual(pred["action"][i], action.index)
            self.assertEqual(pred["gap"][i], replay.finalize(p, q)["gap"])
            np.testing.assert_array_equal(pred["prob"][i], action.probabilities)
            np.testing.assert_allclose(pred["marginal"][i], action.marginal, rtol=0, atol=3.e-16)
            self.assertEqual(scores["map_flip"][i], outcome.flip)
            self.assertEqual(scores["bit_flip"][i], any(outcome.bits))
            self.assertEqual(scores["map_loss"][i], outcome.regret)
            self.assertAlmostEqual(scores["bit_loss"][i], outcome.bit_regret / 3, delta=5.e-16)
            one = previous.evaluate(t, p[None], q[None])
            for key in ("map_flip", "bit_flip", "map_loss", "bit_loss"):
                self.assertAlmostEqual(scores[key][i].item(), one[key][0].item(), delta=5.e-16)

    def test_supplier_residual_for_both_correct_and_wrong_choices(self):
        rng = np.random.default_rng(642)
        a, b, q = rng.normal(size=(3, 64, 8))
        pred = target.observe(a, q)
        exact = target.observe(b, q)
        scores = target.compare(pred, exact)
        margins = np.column_stack((pred["gap"], pred["margins"]))
        self.assertEqual(scores["residual"].shape, (64, 4))
        recovery = np.maximum(scores["residual"] - margins, 0.)
        np.testing.assert_allclose(recovery[:, 0], scores["map_loss"], rtol=0, atol=2.e-16)
        np.testing.assert_allclose(recovery[:, 1:].mean(axis=1), scores["bit_loss"], rtol=0, atol=2.e-16)
        np.testing.assert_array_equal(target.compare(pred, pred)["residual"], np.zeros((64, 4)))
        for i in range(64):
            winner = pred["action"][i]
            p = exact["prob"][i]
            remaining = max(p[j] for j in range(8) if j != winner)
            expected = pred["gap"][i] - (p[winner] - remaining)
            self.assertEqual(scores["residual"][i, 0], expected)

    def test_zero_regret_at_ties_and_log_rank(self):
        truth = np.zeros((3, 8))
        proposal = truth.copy()
        proposal[0, 0] = 1.
        proposal[1, 7] = 1.e-20
        pred = target.observe(proposal, truth)
        np.testing.assert_array_equal(pred["action"], [0, 7, 0])
        scores = target.compare(pred, target.observe(truth, truth))
        np.testing.assert_array_equal(scores["map_flip"], [False, True, False])
        np.testing.assert_array_equal(scores["bit_flip"], [True, False, False])
        np.testing.assert_array_equal(scores["map_loss"], [0., 0., 0.])
        np.testing.assert_array_equal(scores["bit_loss"], [0., 0., 0.])

    def test_summary_masking_and_denominator(self):
        truth = np.full((3, 8), -2000.)
        truth[:, 0] = 0.
        p = np.full_like(truth, -2000.)
        p[np.arange(3), [1, 7, 0]] = 0.
        outer = np.full_like(truth, 8000.)
        scores = target.compare(target.observe(p, outer), target.observe(truth, outer))
        before = target.summarize(scores, np.zeros(3, dtype=bool))
        self.assertEqual(before["bit_flip"], 2)
        self.assertEqual(before["map_flip"], 2)
        self.assertAlmostEqual(before["bit_loss"], 4/9)
        mixed = target.summarize(scores, np.array([False, True, False]))
        self.assertEqual(mixed, dict(count=3, reroutes=1, map_flip=1, bit_flip=1,
                                     map_loss=1/3, bit_loss=1/9, loss=2/9))
        self.assertEqual(mixed, json.loads(json.dumps(mixed, allow_nan=False)))
        all_replayed = target.summarize(scores, np.ones(3, dtype=bool))
        self.assertEqual(all_replayed, dict(count=3, reroutes=3, map_flip=0, bit_flip=0,
                                            map_loss=0., bit_loss=0., loss=0.))

    def test_invalid_input_is_not_silently_broadcast_or_masked(self):
        table = np.zeros((2, 8))
        obs = target.observe(table, table)
        for bad in (None, table[:1], table[:, :7], table[0], table.astype("f4"), table + np.inf,
                    table + np.nan, table[None]):
            with self.assertRaises(ValueError):
                target.observe(bad, table)
            with self.assertRaises(ValueError):
                target.observe(table, bad)
        with self.assertRaises(ValueError):
            target.observe(table[:0], table[:0])
        with self.assertRaises(FloatingPointError):
            target.observe(table + 1.e308, table + 1.e308)
        with self.assertRaises(ValueError):
            target.compare(obs, target.observe(table[:1], table[:1]))
        with self.assertRaises(ValueError):
            target.compare(dict(obs, action=np.array([-1, 0])), obs)
        scores = target.compare(obs, obs)
        for mask in (None, np.array([False]), np.ones(2), np.ones((2, 1), bool)):
            with self.assertRaises(ValueError):
                target.summarize(scores, mask)
        with self.assertRaises(ValueError):
            target.summarize(dict(scores, map_loss=np.array([np.nan, 0.])), np.ones(2, bool))
