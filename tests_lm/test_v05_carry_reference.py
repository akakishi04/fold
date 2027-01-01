"""Synthetic, independent C371 checks of the opt-in exact decision interface."""
from dataclasses import FrozenInstanceError
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c371_route_experiment as full
from fold_lm.v05_benchmarks import carry_reference as ref


def _edges(n):
    path = tuple(sorted([(i, i+1) for i in range(3, n+2)] + [(3, n+2), (3, 5)]))
    return (((0, 1), (1, 2)) + tuple((i % 3, i+3) for i in range(n)) + path
            + tuple((k, n+3+j) for j in range(3) for k in sorted((j, (j+1) % 3))))


def _case(n=8, depth=4):
    edges = _edges(n)
    rng = np.random.default_rng(650+n+depth)
    features = rng.uniform(-.49, .49, size=(depth, n+3+len(edges)))
    features[:, 3:n+3] = 0.
    return dict(n=n, depth=depth, edges=edges, features=features,
                incoming=rng.uniform(-.75, .75, size=8), outer=rng.uniform(-.95, .95, size=8),
                permutations=[[1, 2, 0] if j % 2 else [2, 0, 1] for j in range(depth-1)])


class CarryReferenceTests(unittest.TestCase):
    def test_full_decisions_and_reuse(self):
        for n in (8, 12, 16):
            plan = ref.compile_plan(n, _edges(n))
            self.assertGreater(plan.numeric_bytes, 0)
            with self.assertRaises(FrozenInstanceError):
                plan._hidden = None
            reference = full.compile_plan("cutset", n, _edges(n))
            for depth in (1, 2, 4, 8, 16):
                case = _case(n, depth)
                for reset in (False, True):
                    if reset and depth > 1:
                        case["features"][depth//2-1, -6:] = 0.
                    truth = full._trajectory(case, reference)
                    expected = [truth["action"], *(int(p >= .5) for p in truth["marginal"])]
                    self.assertEqual(plan.decide(case), expected)

    def test_case_binding_and_indices(self):
        case = _case()
        edges = case["edges"]
        plan = ref.compile_plan(8, edges)
        with self.assertRaises(ValueError):
            plan.decide({k: v for k, v in case.items() if k != "edges"})
        for change in (dict(edges=edges[:2]+((1, 3),)+edges[3:]),
                       dict(edges=((False, 1),)+edges[1:]), dict(n=8.), dict(n=16),
                       dict(depth=3), dict(depth=2), dict(depth=4.), dict(permutations=None),
                       dict(permutations=[[True, 0, 2]]*3), dict(permutations=[[0, 0, 2]]*3),
                       dict(permutations=[[0, 2, 1]]*2), dict(permutations=[[0, 2, 3]]*3)):
            with self.assertRaises(ValueError):
                plan.decide(dict(case, **change))

    def test_restricted_domain(self):
        case = _case()
        edges = case["edges"]
        with self.assertRaises(ValueError):
            ref.compile_plan(8, edges[:-1]+((3, 13),))
        plan = ref.compile_plan(8, edges)
        for key, index, value in (("features", (0, 3), 1.e-16), ("features", (2, -6), .51),
                                  ("incoming", 0, np.nan), ("outer", 3, 1.01)):
            array = case[key].copy()
            array[index] = value
            with self.assertRaises(ValueError):
                plan.decide(dict(case, **{key: array}))
