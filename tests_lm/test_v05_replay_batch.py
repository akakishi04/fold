"""Synthetic scalar/batched parity. No experiment partitions or native inputs."""
from itertools import permutations
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c368_product_kernels as kernels
from fold_lm.v05_benchmarks import c371_route_data as wiring
from fold_lm.v05_benchmarks import c371_route_experiment as scalar
from fold_lm.v05_benchmarks import replay_batch as batch


def _inputs(plan, depth):
    rng = np.random.default_rng(7021 + depth + plan.width)
    rows = rng.uniform(-.5, .5, (6, depth, plan.width))
    rows[:, :, :plan.n + 3] *= 1.2
    # Include endpoints of the allowed feature ranges.
    rows[0] = .5
    rows[0, :, :plan.n + 3] = -.6
    q = rng.uniform(-.8, .8, (6, 8))
    q[1] += 400.
    q[2] -= 900.
    q[3, 3] = -1200.
    perm = np.array(list(permutations(range(3))))
    orders = perm[(np.arange(6)[:, None] + np.arange(depth - 1)) % 6]
    return rows, q, orders


def _single(plan, rows, q, orders):
    case = dict(features=rows, incoming=q, permutations=orders.tolist(), outer=np.zeros(8))
    return scalar._trajectory(case, plan)["outputs"]


class ReplayBatchTests(unittest.TestCase):
    def test_all_stages_and_port_orders_match_scalar(self):
        for n in (8, 12, 16, 24):
            for family, edges in wiring._wiring("unit-replay-batch", 101, n).items():
                for arm in ("cutset", "product"):
                    plan = kernels.compile_plan(arm, n, edges)
                    for depth in (1, 2, 4):
                        with self.subTest(n=n, family=family, arm=arm, depth=depth):
                            inputs = _inputs(plan, depth)
                            for a in inputs:
                                a.setflags(write=False)
                            actual = batch.run(plan, *inputs)
                            self.assertEqual(actual.shape, (6, depth, 8))
                            self.assertEqual(actual.dtype, np.float64)
                            expected = [_single(plan, *args) for args in zip(*inputs, strict=True)]
                            np.testing.assert_allclose(actual, expected, atol=1.e-11, rtol=0.)

    def test_batch_position_and_chunking_do_not_mix_states(self):
        edges = wiring._wiring("unit-replay-batch-permutation", 214, 12)["ring_chord"]
        for arm in ("cutset", "product"):
            plan = kernels.compile_plan(arm, 12, edges)
            inputs = _inputs(plan, 4)
            expected = batch.run(plan, *inputs)
            for subset in ([2], [1, 4, 3, 0], [2, 5, 2]):
                np.testing.assert_allclose(batch.run(plan, *(x[subset] for x in inputs)),
                                           expected[subset], atol=1.e-11, rtol=0.)

    def test_validation(self):
        edges = wiring._wiring("unit-replay-batch-validation", 22, 8)["ring"]
        plan = kernels.compile_plan("product", 8, edges)
        rows, q, orders = _inputs(plan, 2)
        with self.assertRaises(ValueError):
            batch.run(kernels.compile_plan("min_fill", 8, edges), rows, q, orders)
        for args in ((rows[:0], q[:0], orders[:0]), (rows[:, :0], q, orders),
                     (rows[:, :, :-1], q, orders), (rows, q[:, :-1], orders),
                     (rows, q, orders[:, 0]), (rows, q, orders.astype(float)),
                     (rows, q, np.zeros_like(orders)), (rows, q, orders - 1),
                     (rows, q, orders + 1), (rows, q, orders.astype("u8") + 1),
                     (rows.astype(complex), q, orders), (rows, q.astype(complex), orders)):
            with self.assertRaises(ValueError):
                batch.run(plan, *args)
        for col, value in ((0, -.61), (plan.n + 3, .51), (1, np.nan), (-2, np.inf)):
            bad = rows.copy()
            bad[5, 1, col] = value
            with self.assertRaises(ValueError):
                batch.run(plan, bad, q, orders)
        q[0, 0] = -np.inf
        with self.assertRaises(ValueError):
            batch.run(plan, rows, q, orders)
