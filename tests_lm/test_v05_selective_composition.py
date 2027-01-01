import unittest

import numpy as np

from tools import selective_composition as study


class CompositionChecks(unittest.TestCase):
    def test_actions_and_counterfactual(self):
        for n in (8, 16, 32):
            t, u, v = study.polygon(11, 1, n)
            self.assertFalse(np.array_equal(t, t.T))
            x, y, z = np.ogrid[:n, :n, :n]
            np.testing.assert_array_equal(t[t[x, y], z], t[x, t[y, z]])
            self.assertEqual(int((t != u).sum()), 4)
            np.testing.assert_array_equal(t[v], u[v])
            for a in (t, u):
                for axis in (0, 1):
                    self.assertTrue((np.sort(a, axis=axis) ==
                                     np.expand_dims(np.arange(n), 1-axis)).all())
            ra, rb = study.assess(t, v), study.assess(u, v)
            for name in ("two", "search"):
                a, b = ra["result"][name], rb["result"][name]
                self.assertEqual(a["prediction"], b["prediction"])
                if a["prediction"] is not None:
                    self.assertNotEqual((a["status"], b["status"]), ("correct", "correct"))
                    self.assertEqual(b["detected"][-1], int(b["status"] == "wrong"))
                    self.assertEqual(b["detected"][0], 0)
                    self.assertEqual(b["detected"], sorted(b["detected"]))

    def test_both_known_orientations(self):
        tables, valid = study.inputs._cell(42, 0, 16)
        for table, mask in ((tables["ring"], valid), (tables["transpose"], valid.T)):
            np.testing.assert_array_equal(study.two(np.where(mask, table, -1)), table)
