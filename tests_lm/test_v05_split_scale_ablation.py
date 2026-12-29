"""Checks for the exposed-grid fixed-loop and frozen-contrast diagnostic."""
import unittest
from unittest.mock import patch

import numpy as np

from tools import split_scale_ablation as diagnostic
from tools import split_scale_development as study


class AblationTests(unittest.TestCase):
    def test_centered_changes_and_flat_loop_formula(self):
        rng = np.random.default_rng(276)
        x = rng.normal(size=(8, 8))
        terms = rng.normal(size=(8, 8, 2))
        pair, loop = terms.transpose(2, 0, 1)
        c = study.Split(contrast=(.375, -.625))
        z = -.125
        fixed = x + pair + z
        a = .375 * (pair - pair.mean())
        b = .375 * (loop - loop.mean())
        expected = dict(zero=fixed + loop - loop.mean(), flat=fixed,
                        pair_only=fixed + a, cycle_only=fixed + b, hybrid=fixed + a + b)
        for name, method in diagnostic.variants(c).items():
            actual = method.apply(x, terms, z)
            np.testing.assert_allclose(actual, expected[name], atol=2e-15, rtol=0)
            self.assertAlmostEqual(actual.mean(), fixed.mean())
        hybrid = diagnostic.variants(c)["hybrid"].apply(x, terms, z)
        np.testing.assert_allclose(hybrid, c.apply(x, terms) + z - loop.mean(),
                                   atol=2e-15, rtol=0)

    def test_fit_once_on_new_grid_then_transport_without_refitting(self):
        src, old = study.data, study.topology
        panels = [{i: list(module.queries_for_pair(i))[::8][:3] for i in range(5)}
                  for module in (src, old)]
        with (patch.object(src, "queries_for_pair", side_effect=panels[0].__getitem__),
              patch.object(old, "queries_for_pair", side_effect=panels[1].__getitem__),
              patch.object(old, "fitting_rows", side_effect=AssertionError),
              patch.object(study, "fit", wraps=study.fit) as fit):
            result = diagnostic.diagnose()
        fit.assert_called_once()
        self.assertEqual(result["fit_domain"], src.DOMAIN)
        self.assertTrue(result["post_hoc"])
        for key, domain in (("split", src.DOMAIN), ("previous", old.DOMAIN)):
            report = result[key]
            self.assertEqual(report["domain"], domain)
            self.assertEqual(report["overall"]["flat"]["tasks"], 60)
            self.assertEqual(len(report["by_exterior"]), 3)
            self.assertEqual(len(report["by_condition"]), 4)
            self.assertEqual(report["by_condition"]["both"]["hybrid"]["tasks"], 15)
            self.assertEqual(report["by_exterior"]["triple"]["zero"]["tasks"], 20)
            self.assertEqual(report["overall"]["zero"]["vs"]["unit"]["marginal"]["tied"], 60)
