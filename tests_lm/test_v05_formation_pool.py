"""Synthetic examples only. No study inputs or exact-teacher queries."""
from itertools import combinations, permutations
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import c367_scale_kernels as kernels
from fold_lm.v05_benchmarks import formation_fit as fitter
from fold_lm.v05_benchmarks import formation_pool as selection
from fold_lm.v05_benchmarks import formation_terms as op


def _arrays():
    rng = np.random.default_rng(136)
    design = rng.normal(size=(5, 8, 8, 9))
    target = design @ rng.uniform(-1., 1., size=9)
    mass = rng.uniform(size=target.shape)
    return design, target, mass / mass.sum(axis=(1, 2), keepdims=True)


def _example():
    inputs = [(0, 1), (1, 2)] + [(i % 3, i) for i in range(3, 11)]
    bonds = [(i, i+1) for i in range(3, 10)] + [(3, 5), (3, 10)]
    edges = tuple(inputs + sorted(bonds) + [(3, 11), (6, 11), (5, 12), (4, 12), (7, 13), (8, 13)])
    orders = list(permutations(range(3)))
    depth = len(orders) + 1
    rng = np.random.default_rng(412)
    features = rng.uniform(-.5, .5, size=(depth, 11 + len(edges)))
    incoming = rng.uniform(-.8, .8, size=8)
    features.setflags(write=False)
    incoming.setflags(write=False)
    return edges, dict(split="SELECT", depth=depth, features=features,
                       incoming=incoming, permutations=orders)


class FormationPoolTests(unittest.TestCase):
    def test_pool_matches_fitter_and_all_masks(self):
        data = _arrays()
        pool = selection.pool(*data)
        fitted = fitter.fit(*data)
        self.assertEqual([fitter.restore(m)[0] for m in pool], list(combinations(range(9), 5)))
        self.assertEqual(min(pool, key=lambda m: m["objective"]), fitted["formed"])
        self.assertEqual(next(m for m in pool if tuple(m["terms"]) == fitter.FIXED), fitted["fixed"])
        design, target, contexts = data
        for record in pool:
            terms, weights = fitter.restore(record)
            residual = design[..., terms] @ weights - target
            objective = fitter._loss(residual, contexts) + 1.e-9 * np.dot(weights, weights)
            self.assertAlmostEqual(record["objective"], objective, places=13)

    def test_identical_rejection_rules(self):
        x = np.zeros((1, 8, 8, 9))
        y = np.full((1, 8, 8), 11.)
        p = np.full_like(y, 1/64)
        x[..., 8] = 1.
        pool = selection.pool(x, y, p)
        fitted = fitter.fit(x, y, p)
        self.assertEqual(len(pool), fitted["tried"] - fitted["rejected"])
        self.assertTrue(all(8 not in record["terms"] for record in pool))
        self.assertEqual(pool[0], fitted["formed"])
        x[..., 8] = 0.
        x[..., 0] = 1.
        with self.assertRaisesRegex(ValueError, "fixed mask"):
            selection.pool(x, y, p)

    def test_full_trajectories_match_independent_sparse_plans(self):
        edges, case = _example()
        models = selection.pool(*_arrays())
        design = op.compile_formation(8, edges, (), ())
        with patch.object(kernels, "compile_plan", side_effect=AssertionError), \
                patch.object(kernels._Plan, "apply", side_effect=AssertionError):
            actual = selection.predict(case, design, models)
        self.assertEqual(actual.shape, (126, case["depth"], 8))
        self.assertEqual(actual.dtype, np.float64)
        for i, model in enumerate(models):
            plan = op.compile_formation(8, edges, *fitter.restore(model))
            q = case["incoming"].copy()
            for step, row in enumerate(case["features"]):
                if step:
                    order = case["permutations"][step - 1]
                    q = q.reshape((2, 2, 2)).transpose(order).ravel()
                q = plan.apply(row, q)
                np.testing.assert_allclose(actual[i, step], q, atol=1.e-11, rtol=0.)
        swapped = selection.predict(case, design, [models[-1], models[0]])
        np.testing.assert_allclose(swapped, actual[[-1, 0]], atol=1.e-11, rtol=0.)

    def test_selection_boundaries(self):
        edges, case = _example()
        models = selection.pool(*_arrays())[:1]
        design = op.compile_formation(8, edges, (), ())
        for update in (dict(split="DEV"), dict(depth=99), dict(permutations=[]),
                       dict(incoming=np.full(8, np.nan))):
            with self.assertRaises(ValueError):
                selection.predict(dict(case, **update), design, models)
        with self.assertRaises(ValueError):
            selection.predict(case, design, [])
        with self.assertRaises(ValueError):
            selection.predict(case, design, [dict(models[0], weights=[9.] * 5)])
        with self.assertRaises(ValueError):
            selection.predict(case, op.compile_formation(8, edges, (1,), (1.,)), models)
