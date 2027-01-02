"""Synthetic optima for same-row alternatives without exposing any answers."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks.formation_plan import plans
from fold_lm.v05_benchmarks.unseen_scope import Layout


def fixture():
    # The last six rectangles share symbols 0 and 16. Only two of those
    # rectangles are probed, and both originally support symbol 0.
    i, j = np.indices((32, 32))
    names = np.arange(16)
    names[:10] = np.roll(names[:10], -1)
    columns = np.r_[names, names+16]
    prior = (i-columns[j]) % 32
    observed = np.where((i-j) % 16 == 0, -1, prior)
    layout = Layout(observed, prior)
    probes = np.concatenate((layout.coords[:12, 0], layout.coords[:4, 1:3].reshape(-1, 2)))
    return layout, probes


class FormationPlanTests(unittest.TestCase):
    def test_tradeoff_and_integrity(self):
        layout, probes = fixture()
        out = plans(layout, probes)
        self.assertEqual(tuple(out), ("original", "coverage", "repeat"))
        np.testing.assert_array_equal(out["original"], probes)
        np.testing.assert_array_equal(out["repeat"], probes)
        expected = probes.copy()
        expected[10] = layout.coords[10, 1]
        np.testing.assert_array_equal(out["coverage"], expected)
        for plan in out.values():
            self.assertFalse(np.shares_memory(plan, probes))
            self.assertEqual(len(np.unique(plan, axis=0)), 20)
            np.testing.assert_array_equal(plan[:, 0], probes[:, 0])
            self.assertTrue((layout.initial[tuple(plan.T)] == -1).all())
            np.testing.assert_array_equal(plan[:4], probes[:4])
            np.testing.assert_array_equal(plan[12:], probes[12:])

    def test_optimal_by_distinct_block_sets(self):
        layout, _ = fixture()
        # Vary probe order, the duplicated direction of three probes,
        # and which rectangles are discovered.
        rng = np.random.default_rng(73)
        for _ in range(3):
            cells = layout.coords[rng.permutation(16)].copy()
            for x in cells:
                rng.shuffle(x)
            baseline = np.concatenate((cells[:12, 0], cells[:4, 1:3].reshape(-1, 2)))
            rng.shuffle(baseline)
            owners = {tuple(p): k for k, block in enumerate(cells) for p in block}
            singles = [j for j, p in enumerate(baseline) if 4 <= owners[tuple(p)] < 12]
            targets = [layout.prior[tuple(p)] for p in cells[12:].reshape(-1, 2)]
            candidates = []
            for mask in range(256):
                probe = baseline.copy()
                for bit, j in enumerate(singles):
                    if mask & (1 << bit):
                        x, y = probe[j]
                        probe[j, 1] = (y+16) % 32
                pairs = {(layout.prior[tuple(p)], owners[tuple(p)]) for p in probe}
                counts = [sum(label == target for label, _ in pairs) for target in targets]
                a = sum(c >= 1 for c in counts)
                b = sum(c >= 2 for c in counts)
                candidates.append((a, b, -mask.bit_count(), -mask, probe))
            out = plans(layout, baseline)
            for key, i, j in (("coverage", 0, 1), ("repeat", 1, 0)):
                best = max(candidates, key=lambda row: (row[i], row[j], row[2], row[3]))
                np.testing.assert_array_equal(out[key], best[4])

    def test_relabel(self):
        layout, baseline = fixture()
        rng = np.random.default_rng(73)
        rows, cols, symbols = (rng.permutation(32) for _ in range(3))
        prior = np.empty_like(layout.prior)
        prior[np.ix_(rows, cols)] = symbols[layout.prior]
        obs = prior.copy()
        obs[rows[layout.index[0]], cols[layout.index[1]]] = -1

        def renamed(probes):
            return np.column_stack((rows[probes[:, 0]], cols[probes[:, 1]]))

        out = plans(Layout(obs, prior), renamed(baseline))
        for name, plan in plans(layout, baseline).items():
            np.testing.assert_array_equal(out[name], renamed(plan))

    def test_invalid(self):
        layout, probes = fixture()
        for p in (probes[:19], probes.astype(float)):
            with self.assertRaises(ValueError):
                plans(layout, p)
        for position in (probes[1], (0, 1), (-1, 0), (32, 1), layout.coords[12, 0]):
            invalid = probes.copy()
            invalid[0] = position
            with self.assertRaises(ValueError):
                plans(layout, invalid)
