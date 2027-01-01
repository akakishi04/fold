"""Independent positive-chain checks on synthetic matrices only."""
from decimal import Decimal, localcontext
import math
import unittest

import numpy as np

from fold_lm.v05_benchmarks.response_kernel import propagate


def _decimal(transfer, incoming, orders, outer):
    """Run two ordinary chains at high precision without any response formulas."""
    with localcontext() as ctx:
        ctx.prec = 120
        weights = [Decimal.from_float(float(v)).exp() for v in outer]
        states = []
        for sign in (1, -1):
            state = [Decimal.from_float(sign*float(v)).exp() for v in incoming]
            for j, matrix in enumerate(transfer):
                if j:
                    # Explicitly reassign each old integer code to its new slot.
                    moved = [None]*8
                    for code, value in enumerate(state):
                        bits = f"{code:03b}"
                        new = int("".join(bits[p] for p in orders[j-1]), 2)
                        moved[new] = value
                    state = moved
                state = [sum(Decimal.from_float(float(m))*v for m, v in zip(row, state, strict=True))
                         for row in matrix]
            joint = [x*y for x, y in zip(state, weights, strict=True)]
            total = sum(joint)
            p = [x/total for x in joint]
            marginal = [sum(p[i] for i in range(8) if i & mask) for mask in (4, 2, 1)]
            states.append(p + marginal)
        return np.array([float(x-y) for x, y in zip(*states, strict=True)])


def _synthetic(depth, count=3):
    rng = np.random.default_rng(330+depth)
    matrix = rng.uniform(.15, 1.85, (count, depth, 8, 8)) + 3.*np.eye(8)
    q = rng.uniform(-.65, .65, (count, 8))
    outer = rng.uniform(-.71, .71, (count, 8))
    ports = np.array([[1, 2, 0], [2, 0, 1], [0, 2, 1]])
    order = ports[(np.arange(count)[:, None]+np.arange(depth-1)) % 3]
    return matrix, q, order, outer


class ResponseKernelTests(unittest.TestCase):
    def test_asymmetric_chain_against_two_decimal_runs(self):
        for depth in (1, 3, 8, 64):
            args = _synthetic(depth)
            for a in args:
                a.setflags(write=False)
            result = propagate(*args)
            self.assertEqual(result.shape, (3, 11))
            self.assertEqual(result.dtype, np.float64)
            for idx, values in enumerate(zip(*args, strict=True)):
                expected = _decimal(*values)
                scale = np.max(np.abs(expected))
                self.assertGreater(scale, 0.)
                if depth == 64:
                    self.assertLess(scale, 1.e-20)
                np.testing.assert_allclose(result[idx]/scale, expected/scale, rtol=0., atol=2.e-11)

    def test_analytic_64_step_attenuation_and_sign(self):
        # T[y,x]=1+c*s_y*s_x carries only the first spin, multiplying its
        # expectation by c. Normalizing the terminal mass gives an exact delta.
        s = np.array([-1.]*4 + [1.]*4)
        channel = np.outer(s, s)
        factors = np.full((2, 64), .25)
        factors[1, -1] = -.25
        matrix = 1.+factors[:, :, None, None]*channel
        q = np.stack((.5*s, .5*s))
        order = np.tile(np.arange(3), (2, 63, 1))
        result = propagate(matrix, q, order, np.zeros_like(q))
        signal = math.tanh(.5)*(.25**64)
        row = np.r_[s/4., 1., 0., 0.]
        np.testing.assert_allclose(result/signal, np.stack((row, -row)), rtol=0., atol=1.e-12)

    def test_reset_and_input_independent_mass(self):
        matrix, q, orders, ext = _synthetic(4)
        matrix[0, 1] = 1.
        q[1] = .375
        q[2] = 0.
        np.testing.assert_allclose(propagate(matrix, q, orders, ext), 0., atol=1.e-16)

    def test_invariances_and_port_direction(self):
        t, q, orders, ext = _synthetic(3)
        expected = propagate(t, q, orders, ext)
        np.testing.assert_allclose(propagate(t, -q, orders, ext), -expected, rtol=1.e-12, atol=1.e-15)
        scaled = t*np.array([.25, 16., 8.])[None, :, None, None]
        np.testing.assert_allclose(propagate(scaled, q+.04, orders, ext-.08),
                                   expected, rtol=1.e-12, atol=1.e-15)
        reversed_order = np.argsort(orders, axis=2)
        self.assertFalse(np.allclose(propagate(t, q, reversed_order, ext), expected))
        bits = ((np.arange(8)[:, None] >> [2, 1, 0]) & 1)
        np.testing.assert_allclose(expected[:, :8] @ bits, expected[:, 8:], atol=1.e-15)
        np.testing.assert_allclose(expected[:, :8].sum(axis=1), 0., atol=1.e-15)

    def test_small_perturbation_and_common_offsets(self):
        t, q, order, e = _synthetic(2)
        np.testing.assert_allclose(propagate(t, q+1000., order, e-1000.),
                                   propagate(t, q, order, e), rtol=0., atol=2.e-13)
        tiny = 1.e-26*q
        expected = _decimal(t[0], tiny[0], order[0], e[0])
        np.testing.assert_allclose(propagate(t, tiny, order, e)[0], expected, rtol=1.e-12, atol=0.)

    def test_invalid_inputs(self):
        args = _synthetic(2)
        for col, value in ((0, 0.), (0, -.1), (0, np.nan), (0, np.inf), (1, np.nan), (3, -np.inf),
                           (2, -1), (2, 3)):
            bad = [a.copy() for a in args]
            bad[col].flat[0] = value
            with self.assertRaises(ValueError):
                propagate(*bad)
        t, q, order, ext = args
        for bad in ((t.astype(complex), q, order, ext), (t, q.astype(str), order, ext),
                    (t, q, order, ext.astype(bool)), (t, q, order.astype(bool), ext),
                    (t, q, np.zeros_like(order), ext), (t, q, order.astype(float), ext),
                    (t, q, order[:, :0], ext), (t, q, order[:, :, :2], ext), (t, q[:, :-1], order, ext),
                    (t, q, order, ext[0]), (t[0], q, order, ext), (t[:, :, :, 1:], q, order, ext),
                    _synthetic(0), _synthetic(65), _synthetic(1, 0)):
            with self.assertRaises(ValueError):
                propagate(*bad)
