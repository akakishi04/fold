"""V5-B split policy on invented logits, couplings and calibration scores."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import c371_route_experiment as replay
from fold_lm.v05_benchmarks import replay_inputs, replay_targets, replay_value
from fold_lm.v05_benchmarks import split_inputs, split_replay as split


def _cal():
    weights = (-2.5, .3, -.2, .6, .1, -.05)
    tail = replay_value.Tail(weights, -6., -2., 2., tuple(np.linspace(.4, 0., 513)))
    gap = np.array([.001, .002, .02, .02, .02, .02, .02, .02, .010])
    raw = np.array([.04, .04, .003, .004, .005, .006, .007, .008, .010])
    std = np.array([.04, .04, .8, .7, .6, .5, .4, .3, .9])
    return (tail, tail), np.linspace(.9, .1, 9), np.column_stack((gap, raw, std))


class SplitReplayTests(unittest.TestCase):
    def test_shared_budget_after_joint_reservation(self):
        policy, counts = split.calibrate(*_cal())
        self.assertEqual(counts, dict(count=9, dual=8, joint=2, budget=6,
                                      learned=6, simple=6, split=6, flat=6))
        # Rows already covered by the joint guard do not consume any bit slots.
        self.assertAlmostEqual(policy.flat_cutoff, .0065)
        self.assertAlmostEqual(policy.rule.cutoff, .65)
        tails, values, coords = _cal()
        coords[2:6, 0] = coords[2:6, 1]
        exhausted, count = split.calibrate(tails, values, coords)
        self.assertEqual((count["budget"], count["joint"]), (6, 6))
        self.assertEqual((exhausted.flat_cutoff, exhausted.rule.cutoff), (0., 0.))

    def test_overflow_and_unsplittable_groups(self):
        tails, values, coords = _cal()
        excess = coords.copy()
        excess[2:7, 0] = excess[2:7, 1]
        with self.assertRaisesRegex(ValueError, "budget"):
            split.calibrate(tails, values, excess)
        for col, i in ((2, 4), (1, 6)):
            tied = coords.copy()
            tied[i, col] = tied[i-1, col]
            with self.assertRaisesRegex(ValueError, "ties"):
                split.calibrate(tails, values, tied)
        with self.assertRaisesRegex(ValueError, "ties"):
            split.calibrate(tails, np.zeros_like(values), coords)
        for invalid in (coords[:-1], -coords, np.full_like(coords, np.nan)):
            with self.assertRaises(ValueError):
                split.calibrate(tails, values, invalid)

    def test_strict_boundaries_and_fast_rejection(self):
        # The next representable value prevents midpoint rounding to the left.
        upper = np.nextafter(.2, 1.)
        self.assertEqual(split._cutoff(np.array([upper, .2]), 1), upper)
        rule = split.BitRule((0.,)*6, 0., 0., .25/(1.-.25**2))
        # No case features should be read on either short path.
        far = dict(gap=.01, marginal=[0., .75, 1.])
        self.assertFalse(rule.choose({}, far))
        self.assertTrue(rule.choose({}, dict(far, gap=np.nextafter(.01, 0.))))
        case = dict(n=8, depth=2, features=np.zeros((2, 36)))
        for j in range(3):
            bits = [.75]*3
            bits[j] = .625
            self.assertFalse(rule.choose(case, dict(far, marginal=bits)))
            bits[j] = np.nextafter(.625, 0.)
            self.assertTrue(rule.choose(case, dict(far, marginal=bits)))

    def test_scalar_batch_agreement_and_standardization(self):
        rng = np.random.default_rng(61321)
        tails, _, _ = _cal()
        policy = split.Policy(replay_value.Policy(*tails, .0005, .006), .005,
                              split.BitRule(tails[1].weights, -6., -2., .7))
        for n, depth in ((8, 2), (12, 4), (16, 2)):
            rows = rng.uniform(-.5, .5, (144, depth, 3*n+12))
            q = rng.normal(size=(len(rows), 8))
            outer = rng.uniform(-.9, .9, size=q.shape)
            q[0] = -outer[0]
            q[1, 0] = 100.
            pred = replay_targets.observe(q, outer)
            x, amp, margins = replay_value.features(dict(n=n, depth=depth, features=rows), pred)
            coords = split.coordinates(tails, x, amp, margins)
            port_scales = np.exp(np.clip(np.einsum("nkj,j->nk", x[:, 1:], tails[1].weights),
                                         -6., -2.)) * amp[:, 1:]
            np.testing.assert_allclose(coords[:, 2], (margins[:, 1:]/port_scales).min(axis=1))
            flags = policy.batch(x, amp, margins)
            self.assertEqual(set(flags), {"simple", "learned", "dual", "flat", "split"})
            self.assertTrue(all(mask[0] and not mask[1] for mask in flags.values()))
            for i, row in enumerate(rows):
                case = dict(n=n, depth=depth, features=row, outer=outer[i])
                proposal = dict(outputs=[q[i].tolist()], **replay.finalize(q[i], outer[i]))
                self.assertEqual(flags["dual"][i], replay_value._minimum(proposal) < .01)
                for arm in ("simple", "learned", "flat", "split"):
                    self.assertEqual(flags[arm][i], getattr(policy, arm)(case, proposal))

    def test_restored_policy_rejects_inconsistent_scaling(self):
        policy, _ = split.calibrate(*_cal())
        encoded = json.dumps(policy.record(), allow_nan=False)
        self.assertEqual(policy, split.Policy.restore(json.loads(encoded)))
        for field, bad in (("weights", [0.]*6), ("lo", -8.), ("hi", -1.),
                           ("cutoff", -.01), ("cutoff", float("nan"))):
            raw = json.loads(encoded)
            raw["rule"][field] = bad
            with self.assertRaises(ValueError):
                split.Policy.restore(raw)
        with self.assertRaises(ValueError):
            split.Policy.restore(dict(json.loads(encoded), flat_cutoff=1.01))

    def test_fresh_seed_and_wiring_identity(self):
        self.assertTrue(set(split_inputs.SEEDS).isdisjoint(replay_inputs.SEEDS))
        self.assertEqual(len(set(split_inputs.SEEDS)), 3)
        self.assertNotEqual(split_inputs.DOMAIN, replay_inputs.DOMAIN)
        with patch.object(split_inputs, "_wiring") as wiring, patch.object(
                replay_inputs, "_paired", side_effect=lambda key, *_: (key,)):
            for seed in split_inputs.SEEDS:
                key = next(split_inputs.generate(seed, "CAL"))
                wiring.assert_called_with(f"{split_inputs.DOMAIN}/CAL/0", seed, 8)
                self.assertEqual((key["seed"], key["stage"]), (seed, "CAL"))
            for seed, stage in ((replay_inputs.SEEDS[0], "CAL"), (True, "CAL"),
                                (split_inputs.SEEDS[0], "TEST")):
                with self.assertRaises(ValueError):
                    next(split_inputs.generate(seed, stage))
