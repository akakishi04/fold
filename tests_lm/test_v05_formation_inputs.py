"""Synthetic seed 73, with no training or development splits."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks import formation_inputs as records, unseen_inputs as source
from fold_lm.v05_benchmarks.unseen_features import features
from fold_lm.v05_benchmarks.unseen_scope import Layout


class FormationInputsTests(unittest.TestCase):
    def setUp(self):
        self.r, self.family, obs, self.base, self.blocks = next(source.generate(73))
        self.layout = Layout(obs, self.base)
        self.facts = obs.copy()
        ix = tuple(source.plan(self.blocks).T)
        self.facts[ix] = self.base[ix]
        self.facts[tuple(source.plan(self.blocks)[::3].T)] = self.layout.decode(
            obs, np.ones_like(self.layout.base))[tuple(source.plan(self.blocks)[::3].T)]

    def test_pack_order_and_status(self):
        events, queries, coords = records.pack(self.layout, self.facts)
        self.assertEqual(events.shape, (20, 5))
        self.assertEqual(queries.shape, (44, 4))
        self.assertEqual(coords.shape, (44, 2))
        for x in (events, queries, coords):
            self.assertEqual(x.dtype, np.int64)
        np.testing.assert_array_equal(coords, features(self.layout, self.facts)[0])
        np.testing.assert_array_equal(queries[:, :2], coords)
        known = self.layout.encode(self.facts) >= 0
        np.testing.assert_array_equal(events[:, :2], self.layout.coords[known])
        np.testing.assert_array_equal(events[:, 4].sum(), 7)
        for x in (events, queries):
            ix = tuple(x[:, :2].T)
            np.testing.assert_array_equal(x[:, 2], self.base[ix])
            self.assertTrue((self.layout.initial[ix] == -1).all())
            self.assertTrue((x[:, 2] != x[:, 3]).all())
        np.testing.assert_array_equal(np.where(events[:, 4], events[:, 3], events[:, 2]),
                                      self.facts[tuple(events[:, :2].T)])

    def test_relabel_is_bijective_and_stable(self):
        events, queries, _ = records.pack(self.layout, self.facts)
        e, q = records.relabel(events, queries, 73)
        np.testing.assert_array_equal(e[:, 4], events[:, 4])
        self.assertFalse(np.shares_memory(e, events))
        self.assertFalse(np.shares_memory(q, queries))
        before = np.vstack((events[:, :4], queries))
        after = np.vstack((e[:, :4], q))
        maps = []
        for col in (0, 1, slice(2, 4)):
            left, right = before[:, col].ravel(), after[:, col].ravel()
            np.testing.assert_array_equal(left[:, None] == left, right[:, None] == right)
            maps.append(dict(zip(left, right)))
        self.assertNotEqual(maps[0], maps[1])
        e2, q2 = records.relabel(events[::-1], queries[::-1], 73)
        np.testing.assert_array_equal(e, e2[::-1])
        np.testing.assert_array_equal(q, q2[::-1])

    def test_novel_shared_axes_and_probe_independence(self):
        cases = dict(records.novel(73, self.r, self.family, self.base, self.blocks))
        self.assertEqual(tuple(cases), ("union", "xor"))
        # Derive membership from the specified without-replacement draws.
        rows = source.rng(73, self.r, self.family, "formation-v1/rows").choice(32, 4, replace=False)
        cols = source.rng(73, self.r, self.family, "formation-v1/columns").choice(32, 4, replace=False)
        reordered = dict(records.novel(73, self.r, self.family, self.base, self.blocks[::-1, ::-1]))
        for key, truth in cases.items():
            np.testing.assert_array_equal(truth, reordered[key])
            self.assertTrue((self.layout.initial[truth != self.base] < 0).all())
            for block in self.blocks:
                for i, j in block:
                    include = ((i in rows) or (j in cols)) if key == "union" else ((i in rows) != (j in cols))
                    self.assertEqual(truth[i, j] != self.base[i, j], include)
                    self.assertIn(truth[i, j], self.base[tuple(block.T)])

    def test_invalid_budget_and_records(self):
        with self.assertRaises(ValueError):
            records.pack(self.layout, self.layout.initial)
        e, q, _ = records.pack(self.layout, self.facts)
        for seed in (-1, 1.3, True):
            with self.assertRaises(ValueError):
                records.relabel(e, q, seed)
        e[0, 4] = 2
        with self.assertRaises(ValueError):
            records.relabel(e, q, 73)
