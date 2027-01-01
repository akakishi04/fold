"""V5-B local path and reduced transfer checks on invented graphs."""
import math
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c371_route_experiment as replay
from fold_lm.v05_benchmarks import carry_exact, carry_operator as op


def _edges(ports, chord=False):
    n = len(ports)
    hidden = [(i, i+1) for i in range(3, n+2)] + [(3, n+2)]
    if chord:
        hidden.append((3, 5))
    return (((0, 1), (1, 2)) + tuple((u, i+3) for i, u in enumerate(ports))
            + tuple(sorted(hidden)) + tuple((u, n+3+i) for i in range(3)
                                            for u in sorted((i, (i+1) % 3))))


def _case(plan, depth):
    return dict(incoming=np.zeros(8), outer=np.zeros(8),
                features=np.zeros((depth, plan.width)), permutations=[[1, 2, 0]]*(depth-1))


class CarryOperatorTests(unittest.TestCase):
    def test_chain_lengths_and_attenuation(self):
        # Along this isolated chain, each distinct-port path ends at its last
        # vertex. Its raw weight is the product of the two port links and
        # all intervening bonds. Only the interior links attenuate it.
        for length in (1, 2, 3, 4, 5, 6):
            for left, right, pair in ((0, 1, 0), (2, 1, 1), (0, 2, 2)):
                ports = [left]*8
                ports[length] = right
                edges = _edges(ports)
                plan = op.compile_plan(8, edges)
                rows = np.zeros((1, plan.width))
                links = [.14, -.18, .21, -.23, -.24, .28, .32][:length+1]
                bonds = [-.39, .36, .32, -.28, .26, .21][:length]
                rows[0, 13:13+len(links)] = np.arctanh(links)
                for i, t in enumerate(bonds):
                    rows[0, 11+edges.index((3+i, 4+i))] = math.atanh(t)
                expected = np.zeros((3, 9))
                for i in range(max(0, length-5), length):
                    span = length-i
                    raw = links[i]*links[-1]*math.prod(bonds[i:])
                    expected[pair, span-1] = raw
                    if span > 1:
                        expected[pair, 5+span-2] = raw*math.prod(1.-x*x for x in links[i+1:-1])
                np.testing.assert_allclose(plan.features(rows)[0], expected, rtol=2.e-14, atol=0.)

    def test_two_opposite_routes_and_orientation(self):
        # Opposite vertices on the ring have two routes, each counted once.
        edges = _edges([2, 0, 0, 0, 0, 0, 0, 0])
        plan = op.compile_plan(8, edges)
        x = np.zeros((2, plan.width))
        x[:, [13, 17]] = np.arctanh([.2, -.3])
        x[:, 21:-6] = math.atanh(.4)
        x[1, 11+edges.index((3, 10))] *= -1.
        expected = np.zeros((2, 3, 9))
        expected[0, 2, [3, 7]] = 2*.2*(-.3)*.4**4
        np.testing.assert_allclose(plan.features(x), expected, atol=1.e-17, rtol=0.)
        np.testing.assert_allclose(plan.features(x) @ op.FIXED, expected[:, :, 3], atol=1.e-17)

    def test_teacher_single_path_and_reduced_control(self):
        edges = _edges([1, 0, 1, 0, 2, 1, 2, 0], chord=True)
        plan = op.compile_plan(8, edges)
        cutset = replay.compile_plan("cutset", 8, edges)
        exact = carry_exact.compile_plan(8, edges)
        rows = np.zeros((1, plan.width))
        rows[0, [13, 14, 11+edges.index((3, 4))]] = np.arctanh([.14, .23, -.27])
        # These direct terms must not enter the hidden supervision.
        rows[0, :3] = [.4, .3, -.15]
        rows[0, 11:13] = [.31, -.33]
        rows[0, -6:] = .5
        expected = np.array([[math.atanh(.14*.23*(-.27)), 0., 0.]])
        np.testing.assert_allclose(op.teacher(cutset, rows), expected, atol=1.e-14)
        np.testing.assert_allclose(exact.apply(rows), expected, atol=1.e-14)

    def test_shared_fit_and_fixed_feature_order(self):
        rng = np.random.default_rng(521)
        features = rng.normal(size=(90, 3, 9))*np.geomspace(1., 1.e-3, 9)
        weights = np.array([.8, -.2, .25, .4, .5, 1., .6, .7, .9])
        y = features @ weights
        flat = features.reshape(-1, 9)
        scale = np.sqrt(np.mean(flat**2, axis=0))+1.e-12
        # Match ridge in the original coordinates via an augmented design.
        design = np.vstack((flat, math.sqrt(len(flat)*1.e-5)*np.diag(scale)))
        expected = np.linalg.lstsq(design, np.r_[y.ravel(), np.zeros(9)], rcond=None)[0]
        fitted = op.fit(features, y)
        np.testing.assert_allclose(fitted, expected, atol=2.e-12, rtol=0.)
        np.testing.assert_allclose(features @ fitted, y, atol=4.e-5, rtol=0.)
        self.assertEqual(op.FIXED, (1., 0., 0., 0., 0., 1., 1., 1., 1.))
        with self.assertRaises(ValueError):
            op.fit(features, y[:-1])
        features[0, 2, 0] = np.nan
        with self.assertRaises(ValueError):
            op.fit(features, y)

    def test_reduced_decisions_and_nontrivial_permutations(self):
        rng = np.random.default_rng(972)
        for n in (8, 12, 16):
            edges = _edges([i % 3 for i in range(n)], chord=True)
            plan = op.compile_plan(n, edges)
            exact = carry_exact.compile_plan(n, edges)
            full = replay.compile_plan("cutset", n, edges)
            for depth in (1, 2, 4, 8, 16):
                case = _case(plan, depth)
                x = case["features"]
                x[:, :3] = rng.uniform(-.45, .45, (depth, 3))
                x[:, n+3:] = rng.uniform(-.48, .48, (depth, plan.width-n-3))
                case["incoming"] = rng.uniform(-.75, .75, 8)
                case["outer"] = rng.uniform(-.84, .84, 8)
                np.testing.assert_allclose(op.teacher(full, x), exact.apply(x), atol=1.e-13, rtol=0.)
                truth = replay._trajectory(case, full)
                expected = [truth["action"], *(int(p >= .5) for p in truth["marginal"])]
                self.assertEqual(plan.decide(case, exact=exact), expected)
                self.assertEqual(plan.decide(case), plan.decide(case, weights=np.zeros(9)))

    def test_domain_and_shape_guards(self):
        edges = _edges([2, 1, 0, 0, 1, 2, 1, 2])
        plan = op.compile_plan(8, edges)
        exact = carry_exact.compile_plan(8, edges)
        for index, value in ((3, 1.e-12), (0, .61), (11, -.51), (14, np.inf), (-2, np.nan)):
            case = _case(plan, 2)
            case["features"][0, index] = value
            with self.assertRaises(ValueError):
                plan.decide(case, weights=op.FIXED)
        for change in (dict(incoming=[.81]*8), dict(outer=[1.01]*8), dict(permutations=[[0, 1, 1]]),
                       dict(permutations=[[1, 2, 3]]), dict(permutations=[])):
            with self.assertRaises(ValueError):
                plan.decide(dict(_case(plan, 2), **change))
        for kwargs in (dict(weights=[0.]*8), dict(weights=[np.nan]*9), dict(weights=op.FIXED, exact=exact)):
            with self.assertRaises(ValueError):
                plan.decide(_case(plan, 2), **kwargs)
        with self.assertRaises(ValueError):
            op.compile_plan(8, edges[:-1]+((3, 13),))
        with self.assertRaises(ValueError):
            plan.decide(_case(plan, 17))
