"""Post hoc training resampling must respect the input pairing."""
import unittest

import numpy as np

from tools import formation_attribution as attr


def _small():
    cells = attr.fd.data._paired_cells(81, "TRAIN", 8, ("ring", "triangle_tail"),
                                       (1,), ("pair_cycle", "triple"), 4)
    arrays, _, _ = attr.fd._teach(cells)
    return cells, arrays


class AttributionTests(unittest.TestCase):
    def test_moments_recover_direct_fit(self):
        cells, arrays = _small()
        paired = attr._paired_moments(cells, arrays)
        self.assertEqual(paired.shape, (2, 4, 10, 10))
        mean = paired.mean(axis=(0, 1))
        gram, rhs = attr.fd.fitter._normal_equations(*arrays)
        np.testing.assert_allclose(mean[:-1, -1], rhs, rtol=1.e-11, atol=1.e-16)
        np.testing.assert_allclose(mean[:-1, :-1] + attr.fd.fitter._RIDGE * np.eye(9),
                                   gram, rtol=1.e-11, atol=1.e-16)
        trained = attr.fd.fitter.fit(*arrays)["formed"]
        selected = tuple(trained["terms"])
        self.assertEqual(attr._best(mean), selected)
        result = attr._stability(paired, 77, selected, replicates=10)
        self.assertEqual(result, attr._stability(paired, 77, selected, replicates=10))
        self.assertEqual(sum(row["count"] for row in result["counts"]), 10)
        self.assertEqual(sum(result["inclusions"]), 50)
        with self.assertRaises(ValueError):
            attr._stability(paired, 77, (), replicates=1)

    def test_each_moment_has_both_families_of_a_pair(self):
        cells, arrays = _small()
        paired = attr._paired_moments(cells, arrays)
        ids = [case["pair_id"] for case in cells[0]["cases"]]
        for offset, group in enumerate(paired):
            for value, key in zip(group, sorted(ids[4*offset:4*(offset+1)]), strict=True):
                i = ids.index(key)
                selected = [array[[i, i+len(ids)]] for array in arrays]
                _, rhs = attr.fd.fitter._normal_equations(*selected)
                np.testing.assert_allclose(value[:-1, -1], rhs, atol=1.e-16, rtol=1.e-11)

    def test_no_silent_mispairing(self):
        cells, arrays = _small()
        for update in ({"pair_id": "missing"}, {"family": "ring"}, {"split": "DEV"}):
            case = cells[1]["cases"][0]
            cells[1]["cases"][0] = dict(case, **update)
            with self.assertRaises(ValueError):
                attr._paired_moments(cells, arrays)
            cells[1]["cases"][0] = case
