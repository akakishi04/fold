"""Synthetic checks for reusing an approximate prefix in V5-B."""
from itertools import permutations
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c371_route_data as wiring
from fold_lm.v05_benchmarks import c371_route_experiment as replay
from fold_lm.v05_benchmarks import replay_batch, replay_suffix


def _fixture(depth):
    rng = np.random.default_rng(817 + depth)
    edges = wiring._wiring("unit-only-suffix", 918, 8)["ring_chord"]
    product = replay.compile_plan("product", 8, edges)
    cutset = replay.compile_plan("cutset", 8, edges)
    features = rng.uniform(-.5, .5, (6, depth, product.width))
    orders = np.array(list(permutations(range(3))))
    indices = (np.arange(6)[:, None] + np.arange(depth-1)) % 6
    cell = dict(features=features, incoming=rng.uniform(-.8, .8, (6, 8)),
                orders=orders[indices], outer=rng.normal(size=(6, 8)))
    return cell, product, cutset


def _case(cell, i):
    return dict(features=cell["features"][i], incoming=cell["incoming"][i],
                permutations=cell["orders"][i].tolist(), outer=cell["outer"][i])


class SuffixTests(unittest.TestCase):
    def test_permutations_and_last_row_match_independent_contraction(self):
        for depth in (2, 4):
            cell, product, cutset = _fixture(depth)
            cached = replay_batch.run(product, cell["features"], cell["incoming"], cell["orders"])
            cached.setflags(write=False)
            actual = replay_suffix.batch(cell, cached, cutset)
            self.assertEqual(actual.shape, (6, 8))
            self.assertEqual(actual.dtype, np.float64)
            for i, row in enumerate(actual):
                case = _case(cell, i)
                proposal = replay._trajectory(case, product)
                saved = np.array(proposal["outputs"])
                incoming = saved[-2].reshape(2, 2, 2).transpose(case["permutations"][-1]).ravel()
                expected = cutset.apply(case["features"][-1], incoming)
                result = replay_suffix.scalar(case, proposal, cutset)
                self.assertEqual(result, dict(outputs=[*saved[:-1].tolist(), expected.tolist()],
                                              **replay.finalize(expected, case["outer"])))
                np.testing.assert_array_equal(saved, proposal["outputs"])
                np.testing.assert_allclose(row, expected, atol=1.e-10, rtol=0.)

    def test_partial_repair_is_distinct_from_both_original_trajectories(self):
        cell, product, cutset = _fixture(4)
        case = _case(cell, 1)
        proposal = replay._trajectory(case, product)
        full = replay._trajectory(case, cutset)
        actual = replay_suffix.scalar(case, proposal, cutset)
        self.assertEqual(proposal["outputs"][:-1], actual["outputs"][:-1])
        for control in (proposal, full):
            self.assertGreater(np.max(np.abs(np.subtract(control["marginal"], actual["marginal"]))),
                               1.e-10)
        case["incoming"] = np.full(8, np.nan)
        case["features"][:-1] = np.nan
        self.assertEqual(actual, replay_suffix.scalar(case, proposal, cutset))

    def test_rejects_one_step_bad_order_wrong_plan_and_incomplete_cache(self):
        for depth in (1, 2):
            cell, product, cutset = _fixture(depth)
            cached = replay_batch.run(product, cell["features"], cell["incoming"], cell["orders"])
            case = _case(cell, 0)
            proposal = replay._trajectory(case, product)
            if depth == 2:
                with self.assertRaises(ValueError):
                    replay_suffix.batch(cell, cached, product)
                with self.assertRaises(ValueError):
                    replay_suffix.scalar(case, proposal, product)
                with self.assertRaises(ValueError):
                    replay_suffix.batch(cell, cached[:, :1], cutset)
                with self.assertRaises(ValueError):
                    replay_suffix.scalar(case, dict(outputs=proposal["outputs"][:1]), cutset)
                cell["orders"][0, -1] = 0
                case = _case(cell, 0)
            with self.assertRaises(ValueError):
                replay_suffix.batch(cell, cached, cutset)
            with self.assertRaises(ValueError):
                replay_suffix.scalar(case, proposal, cutset)
