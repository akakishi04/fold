"""Invented V5-B transfers and decisions, independent of development populations."""
from itertools import product
import unittest

import numpy as np

from fold_lm.v05_benchmarks import backward_decision as b
from fold_lm.v05_benchmarks import c371_route_experiment as replay


def _edges():
    # A direct link and a hidden neighbour for each output. Setting only
    # the direct couplings nonzero transmits the three incoming bits in order.
    hidden = [(i, i+1) for i in range(3, 10)] + [(3, 5), (3, 10)]
    return (((0, 1), (1, 2)) + tuple((i % 3, i+3) for i in range(8))
            + tuple(sorted(hidden)) + tuple((u, 11+i) for i in range(3) for u in (i, i+3)))


def _case(depth, plan):
    return dict(n=8, depth=depth, incoming=np.zeros(8), outer=np.zeros(8),
                features=np.zeros((depth, plan.width)), permutations=[[1, 2, 0]]*(depth-1))


class BackwardDecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = replay.compile_plan("cutset", 8, _edges())

    def test_transfer_matches_explicit_positive_mass(self):
        rng = np.random.default_rng(4517)
        row = rng.uniform(-.48, .48, self.plan.width)
        # Enumerate inputs + hidden + outputs, summing the 2**8 hidden assignments.
        spins = np.array(list(product((-1., 1.), repeat=14)))
        energy = spins[:, :11] @ row[:11]
        for coefficient, (i, j) in zip(row[11:], _edges(), strict=True):
            energy += coefficient * spins[:, i] * spins[:, j]
        expected = np.exp(energy).reshape(8, 256, 8).sum(axis=1).T
        actual = b.transfer(self.plan, row)
        self.assertEqual(actual.shape, (8, 8))
        self.assertTrue((actual > 0.).all())
        np.testing.assert_allclose(actual, expected, rtol=1.e-12, atol=0.)
        q = rng.uniform(-.8, .8, 8)
        np.testing.assert_allclose(np.log(actual @ np.exp(q)), self.plan.apply(row, q),
                                   rtol=0., atol=1.e-12)

    def test_an_agreeing_map_is_insufficient_for_the_bits(self):
        # MAP 000, marginal choices 100. Positive column scaling is arbitrary.
        col = np.array([9., 2., 2., 1., 1., 8., 7., 6.])
        mass = col[:, None] * np.arange(1., 9.)
        self.assertEqual(b.certify(mass), (0, (1, 0, 0)))
        self.assertEqual(b.decision(replay.finalize(np.log(col), np.zeros(8))), (0, (1, 0, 0)))
        for other in (
                [15., 1., 1., 1., 1., 1., 1., 1.],  # same MAP, different first bit
                [1., 1., 1., 1., 15., 1., 1., 1.],  # same bits, different MAP
                [9., 2., 2., 1., 9., 8., 7., 6.],  # MAP tie
                [9., 2., 2., 1., 5., 4., 3., 2.]):  # first bit tie
            mixed = mass.copy()
            mixed[:, 7] = other
            self.assertIsNone(b.certify(mixed))

    def test_cyclic_port_order_changes_the_winner(self):
        for depth in (1, 2, 4, 8):
            for order in ((1, 2, 0), (2, 0, 1)):
                case = _case(depth, self.plan)
                case["features"][:, -6::2] = .5
                case["features"][0, :3] = [.5, -.5, -.5]
                case["permutations"] = [list(order)]*(depth-1)
                expected = (1, 0, 0)
                for _ in range(depth-1):
                    expected = tuple(expected[j] for j in order)
                ref = b.decision(replay._trajectory(case, self.plan))
                self.assertEqual(ref, (4*expected[0]+2*expected[1]+expected[2], expected))
                for run in (b.forward, b.backward):
                    actual = run(case, self.plan)
                    self.assertEqual(actual["decision"], ref)
                    self.assertGreaterEqual(actual["steps"], 1)

    def test_two_step_certificate_uses_correct_permutation_direction(self):
        # The final row alone transmits the input ports, so it cannot certify.
        # The penultimate row ignores its inputs and favours boundary 100.
        for order, winner in (((1, 2, 0), 1), ((2, 0, 1), 2)):
            case = _case(4, self.plan)
            case["features"][-2, 3:6] = [.5, -.5, -.5]
            case["features"][-2, -5::2] = .5
            case["features"][-1, -6::2] = .5
            case["permutations"][-1] = list(order)
            ref = b.decision(replay._trajectory(case, self.plan))
            self.assertEqual(ref[0], winner)
            actual = b.backward(case, self.plan)
            self.assertEqual(actual["decision"], ref)
            self.assertEqual(actual["steps"], 2)
            self.assertFalse(actual["fallback"])

    def test_last_step_suffices_for_every_input(self):
        case = _case(8, self.plan)
        case["outer"][5] = 4.
        case["incoming"][:] = np.linspace(-.8, .8, 8)
        early = b.backward(case, self.plan)
        direct = b.forward(case, self.plan)
        self.assertEqual(early["decision"], (5, (1, 0, 1)))
        self.assertEqual(early["decision"], direct["decision"])
        self.assertEqual(early["steps"], 1)
        self.assertFalse(early["fallback"])
        self.assertEqual(direct["steps"], 8)

    def test_fixed_two_step_control_can_miss_an_earlier_signal(self):
        case = _case(4, self.plan)
        case["features"][:, -6::2] = .5
        case["features"][0, :3] = [.5, -.5, -.5]
        case["outer"][5] = .001
        expected = b.decision(replay._trajectory(case, self.plan))
        self.assertEqual(expected, (4, (1, 0, 0)))
        self.assertEqual(b.backward(case, self.plan)["decision"], expected)
        short = b.tail2(case, self.plan)
        self.assertEqual(short["steps"], 2)
        self.assertEqual(short["decision"], (5, (1, 0, 1)))
        self.assertFalse(short["fallback"])

    def test_near_tie_does_not_certify_and_fallback_work_is_charged(self):
        case = _case(4, self.plan)
        case["outer"][3] = 1.e-11
        near = np.ones((8, 8))
        near[3, :] += 1.e-11
        self.assertIsNone(b.certify(near))
        expected = b.decision(replay._trajectory(case, self.plan))
        self.assertEqual(expected[0], 3)
        for run, cost in ((b.forward, 8), (b.backward, 8), (b.tail2, 6)):
            actual = run(case, self.plan)
            self.assertTrue(actual["fallback"])
            self.assertEqual(actual["decision"], expected)
            self.assertEqual(actual["steps"], cost)

    def test_exact_tie_uses_the_original_scalar_convention(self):
        case = _case(4, self.plan)
        ref = b.decision(replay._trajectory(case, self.plan))
        self.assertEqual(ref, (0, (1, 1, 1)))
        self.assertIsNone(b.certify(np.ones((8, 8))))
        result = b.backward(case, self.plan)
        self.assertTrue(result["fallback"])
        self.assertGreaterEqual(result["steps"], case["depth"])
        self.assertEqual(result["decision"], ref)
