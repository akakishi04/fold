"""V5-B value fitting on invented arrays, without experiment populations."""
import json
import math
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c371_route_experiment as replay
from fold_lm.v05_benchmarks import replay_targets as targets
from fold_lm.v05_benchmarks import replay_value as value


def _arrays():
    rng = np.random.default_rng(6420)
    x = rng.normal(size=(53, 4, 6))
    x[:, :, 0] = 1.
    amplitude = rng.uniform(.08, 1., size=(len(x), 4))
    residual = amplitude * rng.normal(size=amplitude.shape) * np.exp(.35*x[:, :, 3] - 4.)
    residual[0] = 0.
    return x, amplitude, residual


def _models():
    return value.fit(*_arrays())


class ReplayValueTests(unittest.TestCase):
    def test_scale_and_empirical_excess(self):
        x, amp, err = _arrays()
        for model, cols in zip(value.fit(x, amp, err), (slice(0, 1), slice(1, 4)), strict=True):
            rows = x[:, cols].reshape(-1, 6)
            amplitude = amp[:, cols].ravel()
            residual = err[:, cols].ravel()
            # Independent augmented least squares, with an unpenalized intercept.
            penalty = np.eye(6)[1:] * math.sqrt(.001 * len(rows))
            target = np.log(np.abs(residual) / amplitude + 1.e-6)
            weights = np.linalg.lstsq(np.vstack((rows, penalty)), np.r_[target, np.zeros(5)],
                                      rcond=None)[0]
            np.testing.assert_allclose(model.weights, weights, atol=1.e-12, rtol=0.)
            logs = rows @ weights
            self.assertAlmostEqual(model.lo, logs.min())
            self.assertAlmostEqual(model.hi, logs.max())
            z = residual / (amplitude * np.exp(logs))
            self.assertAlmostEqual(model.limit, z.max())
            # Reconstruct every knot by direct positive-part averaging over
            # signed errors. A negative residual cannot generate regret.
            knots = np.linspace(0., model.limit, 513)
            expected = np.maximum(0., z[:, None] - knots).mean(axis=0)
            np.testing.assert_allclose(model.curve, expected, atol=1.e-12, rtol=0.)
            self.assertEqual(model.curve[-1], 0.)

    def test_clipped_scale_and_support(self):
        tail = value.Tail((0., 1., 0., 0., 0., 0.), -1., 1., 2.,
                          tuple(np.linspace(2., 0., 513)))
        x = np.array([[1., a, 0., 0., 0., 0.] for a in (-20., -.5, 4., 2., 5.)])
        amp = np.array([.6, .7, 1., .6, .4])
        gaps = np.array([.011, .021, .025, 2. * math.e * .6, 4.])
        expected = np.maximum(2.*amp*np.exp(np.array([-1., -.5, 1., 1., 1.])) - gaps, 0.)
        np.testing.assert_allclose(tail.batch(x, amp, gaps), expected, atol=1.e-13, rtol=0.)
        scalar = [tail.scalar(row[1], .17, amplitude, gap)
                  for row, amplitude, gap in zip(x, amp, gaps, strict=True)]
        np.testing.assert_allclose(scalar, expected, atol=1.e-13, rtol=0.)
        raw_x, raw_a, raw_err = _arrays()
        zeros = value.fit(raw_x, raw_a, -np.abs(raw_err))
        np.testing.assert_array_equal(value.risk(zeros, raw_x, raw_a, np.zeros_like(raw_a)), 0.)

    def test_features_and_policy_use_proposal_only(self):
        rng = np.random.default_rng(8763)
        tails = _models()
        policy = value.Policy(*tails, threshold=1.e-5, simple_threshold=.005)
        for n, depth in ((8, 2), (12, 4), (16, 1)):
            # No exact state, target, identity or label enters either interface.
            rows = rng.uniform(-.5, .5, (24, depth, 3*n+12))
            outer = rng.uniform(-.9, .9, (24, 8))
            q = rng.normal(size=(24, 8))
            q[:4] = -outer[:4]
            q[-1, 0] = 100.
            cell = dict(n=n, depth=depth, features=rows)
            pred = targets.observe(q, outer)
            features = {k: pred[k] for k in ("prob", "margins", "gap")}
            x, amp, margins = value.features(cell, features)
            expected = value.risk(tails, x, amp, margins)
            top_two = np.sort(pred["prob"], axis=1)[:, -2:].sum(axis=1)
            np.testing.assert_allclose(amp[:, 0], top_two)
            self.assertTrue(np.all(amp[-1, 1:] == 1.e-6))
            self.assertTrue(np.any(expected > policy.threshold))
            self.assertTrue(np.any(expected < policy.threshold))
            for i, row in enumerate(rows):
                case = dict(n=n, depth=depth, features=row, outer=outer[i])
                proposal = dict(outputs=[q[i].tolist()], **replay.finalize(q[i], outer[i]))
                actual = policy.value(case, proposal)
                self.assertAlmostEqual(actual, expected[i], places=12)
                self.assertEqual(policy.learned(case, proposal), expected[i] > policy.threshold)
                self.assertEqual(policy.simple(case, proposal), margins[i].min() < policy.simple_threshold)
                # Independently reconstruct the scale covariates from the last step.
                bonds = row[-1, 2*n+5:-6]
                links = row[-1, n+5:2*n+5]
                contacts = row[-1, -6:].reshape(3, 2)
                for col, group in enumerate((contacts.ravel(), *contacts)):
                    factors = [1., math.log((bonds*bonds).mean()+.001),
                               math.log((links*links).mean()+.001),
                               math.log((group*group).mean()+.001), math.log(n), math.log(depth)]
                    np.testing.assert_allclose(x[i, col], factors, rtol=0., atol=1.e-13)

    def test_calibration_keeps_ties_together(self):
        tails = _models()
        # Exactly eight below .01. Budget six, with three tied across the cutoff.
        minima = np.array([.001, .002, .003, .004, .005, .005, .006, .007, .010, .020])
        scores = np.array([.9, .8, .7, .6, .5, .4, .4, .4, .2, .1])
        policy, report = value.calibrate(tails, scores, minima)
        self.assertEqual(report, dict(count=10, dual=8, budget=6, learned=5, simple=4))
        self.assertEqual(policy.threshold, .4)
        self.assertEqual(policy.simple_threshold, .005)
        self.assertFalse(policy.simple({}, dict(gap=.005, marginal=[0., .1, .9])))
        for count in range(11):
            unique = np.arange(10) / 10.
            distinct = np.arange(10)/1000.
            distinct[count:] += .1
            policy, report = value.calibrate(tails, unique, distinct)
            target = count*3//4
            self.assertEqual(report["budget"], target)
            self.assertEqual(report["learned"], target)
            self.assertEqual(report["simple"], target)
        policy, report = value.calibrate(tails, np.zeros(10), minima)
        self.assertEqual((report["learned"], report["simple"]), (0, 0))

    def test_json_roundtrip_and_rejections(self):
        model = value.Policy(*_models(), threshold=1.e-4, simple_threshold=.007)
        encoded = json.dumps(model.record(), allow_nan=False)
        self.assertEqual(value.Policy.restore(json.loads(encoded)), model)
        for field, bad in (("threshold", float("nan")), ("simple_threshold", -.1),
                           ("threshold", 1.01)):
            with self.assertRaises(ValueError):
                value.Policy.restore(dict(json.loads(encoded), **{field: bad}))
        for field, bad in (("weights", [1.]*5), ("weights", [float("inf")]*6),
                           ("curve", [0., 0.]), ("curve", [1.]*513),
                           ("curve", [0., 1.] + [0.]*511), ("limit", 0.), ("lo", 1.e4)):
            raw = json.loads(encoded)
            raw["bits"][field] = bad
            with self.assertRaises(ValueError):
                value.Policy.restore(raw)

    def test_invalid_fit_and_calibration(self):
        x, a, err = _arrays()
        for args in ((x[:0], a[:0], err[:0]), (x[:, :, :-1], a, err),
                     (x, a, err[:-1]), (x, np.zeros_like(a), err),
                     (x, a, np.full_like(err, np.nan))):
            with self.assertRaises(ValueError):
                value.fit(*args)
        for scores, margins in (([], []), ([.1], [.2, .3]), ([-.1], [.2]), ([.1], [np.nan])):
            with self.assertRaises(ValueError):
                value.calibrate(_models(), np.array(scores), np.array(margins))
