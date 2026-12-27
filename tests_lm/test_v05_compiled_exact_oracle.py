"""V5-B compiled transfer checks against full enumeration on invented inputs."""
from __future__ import annotations

import itertools
import unittest

import numpy as np

from fold_lm.v05_benchmarks.c364_factor_graph import MOTIFS
from fold_lm.v05_benchmarks.positive_transfer_reference import PositiveTransferReference


def _enumerate(spins, motif, local):
    """Sum ordinary weights over hidden spins for each fixed pair of ports."""
    energy = (spins[:, :8] * local[:8]).sum(axis=1)
    for coupling, (i, j) in zip(local[8:], MOTIFS[motif], strict=True):
        energy += coupling * spins[:, i] * spins[:, j]
    # Variable order is incoming (0..2), hidden (3..7), boundary (8..10).
    # The bounded fixtures keep |energy| <= 13.8, so direct exp is safe.
    weights = np.exp(energy).reshape(8, 32, 8)
    return np.log(weights.sum(axis=1)).T


class CompiledExactOracleTests(unittest.TestCase):
    def setUp(self):
        self.plan = PositiveTransferReference(exact="compiled", ring="exact")
        self.spins = np.array(list(itertools.product((-1., 1.), repeat=11)))

    def check_kernel(self, motif, local):
        expected = _enumerate(self.spins, motif, local)
        actual = self.plan.log_kernel(motif, local)
        self.assertEqual(actual.shape, (8, 8))
        self.assertEqual(actual.dtype, np.float64)
        np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-12)

    def test_all_entries_for_zero_asymmetric_and_saturated_inputs(self):
        rng = np.random.default_rng(0xA571)
        limits = np.array([0.6] * 8 + [0.5] * 18)
        asymmetric = limits * rng.uniform(-1., 1., 26)
        cases = {
            "zero": np.zeros(26),
            "asymmetric": asymmetric,
            "mixed": limits * np.sign(asymmetric),
            "positive": limits,
            "negative": -limits,
        }
        for name, local in cases.items():
            for motif in MOTIFS:
                with self.subTest(case=name, motif=motif):
                    self.check_kernel(motif, local)

    def test_each_ordered_field_and_coupling_on_reused_input_buffer(self):
        original = np.linspace(-0.2, 0.2, 26)
        local = original.copy()
        for motif in MOTIFS:
            for index in range(26):
                with self.subTest(motif=motif, index=index):
                    local[:] = original
                    local[index] += 0.25
                    self.check_kernel(motif, local)
