"""V5-B exact pair-coefficient tests on invented bounded rows."""
from itertools import product
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c367_scale_kernels as kernels
from fold_lm.v05_benchmarks import carry_exact
from fold_lm.v05_benchmarks.c371_route_data import _wiring


def _edges(n, family):
    base = _wiring("carry-exact-synthetic", 451, n)[family]
    return base[:-6] + tuple((u, n+3+j) for j in range(3)
                             for u in sorted((j, (j+1) % 3)))


def _rows(n, edges):
    rows = np.random.default_rng(370).uniform(-.5, .5, (7, n+3+len(edges)))
    rows[:, 3:n+3] = 0.
    return rows


_INPUTS = np.array(list(product((-1., 1.), repeat=3)))
_PAIRS = _INPUTS * _INPUTS[:, (1, 2, 0)]


class ExactHiddenTests(unittest.TestCase):
    def test_independent_enumeration_and_uneven_contacts(self):
        n = 8
        hidden = np.array(list(product((-1., 1.), repeat=n)))
        for family in ("ring", "triangle_tail", "ring_chord"):
            edges = _edges(n, family)
            rows = _rows(n, edges)
            plan = carry_exact.compile_plan(n, edges)
            self.assertGreater(plan.numeric_bytes, 0)
            rows.setflags(write=False)
            result = plan.apply(rows)
            self.assertEqual((result.shape, result.dtype), ((7, 3), np.float64))
            for row, prediction in zip(rows, result, strict=True):
                energies = np.zeros((8, len(hidden)))
                for (u, v), weight in zip(edges[2:-6], row[n+5:-6], strict=True):
                    left = _INPUTS[:, u, None] if u < 3 else hidden[:, u-3]
                    energies += weight * left * hidden[:, v-3]
                log_z = np.log(np.exp(energies).sum(axis=1))
                np.testing.assert_allclose(_PAIRS @ prediction, log_z-log_z.mean(),
                                           atol=1.e-13, rtol=0.)
            np.testing.assert_allclose(plan.apply(rows[::2]), result[::2], atol=1.e-14)

    def test_full_c367_with_direct_terms_restored(self):
        for n in (8, 12, 16):
            edges = _edges(n, "ring_chord")
            plan = carry_exact.compile_plan(n, edges)
            standard = kernels.compile_plan("cutset", n, edges)
            rows = _rows(n, edges)
            q = np.arange(8)*.15-.6
            for row in rows:
                interactions = plan.apply(row[None])[0]
                log_input = q + _INPUTS @ row[:3] + _PAIRS[:, :2] @ row[n+3:n+5]
                mass = np.exp(log_input + _PAIRS @ interactions)
                direct = np.zeros((8, 8))
                for (u, v), weight in zip(edges[-6:], row[-6:], strict=True):
                    direct += weight * _INPUTS[:, v-n-3, None] * _INPUTS[:, u]
                new = np.log(np.exp(direct) @ mass)
                ref = standard.apply(row, q)
                np.testing.assert_allclose(new-new[0], ref-ref[0], atol=1.e-13, rtol=0.)

    def test_invalid_domain_and_irrelevant_fields(self):
        edges = _edges(8, "ring")
        plan = carry_exact.compile_plan(8, edges)
        row = _rows(8, edges)[:1]
        reduced = row.copy()
        reduced[:, :13] = 0.
        reduced[:, -6:] = 0.
        np.testing.assert_array_equal(plan.apply(row), plan.apply(reduced))
        for i, value in ((0, .61), (4, 1.e-15), (11, .51), (-1, np.nan), (13, np.inf)):
            bad = row.copy()
            bad[0, i] = value
            with self.assertRaises(ValueError):
                plan.apply(bad)
        for bad in (row[0], row[:, :-1], row[:0], row.astype(complex)):
            with self.assertRaises(ValueError):
                plan.apply(bad)
        with self.assertRaises(ValueError):
            carry_exact.compile_plan(8, edges[:-1]+((4, 13),))
        with self.assertRaises(ValueError):
            carry_exact.compile_plan(5, edges)
