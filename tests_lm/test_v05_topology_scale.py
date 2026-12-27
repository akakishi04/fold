"""Tests for the exploratory split between common and relative log weights."""
import unittest
from unittest.mock import patch

import numpy as np

from tools import topology_scale_diagnostic as scale


class CommonShiftTests(unittest.TestCase):
    def test_preserves_fixed_contrasts_and_fitted_mean_at_every_cell(self):
        base = np.arange(64.).reshape(8, 8)
        terms = np.stack((base / 6., np.sin(base)), axis=2)
        separate = scale.dev.Correction(0., 0.9, 1.6)
        fixed = base + terms.sum(axis=2)
        common = scale.CommonShift(separate).apply(base, terms)
        self.assertAlmostEqual(common.mean(), separate.apply(base, terms).mean())
        np.testing.assert_allclose(common - fixed, (common - fixed).mean(), atol=1e-13, rtol=0)
        self.assertGreater(np.ptp(separate.apply(base, terms) - fixed), 0.1)

    def test_diagnostic_pairs_same_input_and_keeps_all_counts(self):
        tasks = scale.dev.data
        short = {i: list(tasks.queries_for_pair(i))[::24] for i in range(5)}
        with patch.object(tasks, "queries_for_pair", side_effect=short.__getitem__):
            report = scale.diagnose()
        self.assertTrue(report["post_hoc"])
        self.assertLessEqual(report["max_marginal_change"], 1e-12)
        for group in tasks.CONDITIONS:
            metrics = report["absolute_log_z"][group]
            self.assertEqual(metrics["tasks"], 15)
            self.assertEqual(sum(metrics[k] for k in ("improved", "worse", "tied")), 15)
