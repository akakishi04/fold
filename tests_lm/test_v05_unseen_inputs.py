"""Synthetic seed 73 only. No development splits."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks import unseen_inputs as data


class UnseenInputTests(unittest.TestCase):
    def test_grid_and_reveal_budget(self):
        seen = []
        for repeat, family, observed, base, blocks in data.generate(73):
            seen.append((repeat, family))
            self.assertEqual(base.shape, (32, 32))
            self.assertEqual(blocks.shape, (16, 4, 2))
            hidden = np.zeros_like(base, dtype=bool)
            hidden[tuple(blocks.reshape(-1, 2).T)] = True
            np.testing.assert_array_equal(observed, np.where(hidden, -1, base))
            plan = data.plan(blocks)
            self.assertEqual(plan.shape, (20, 2))
            self.assertEqual(plan.dtype, np.int64)
            self.assertEqual(len(np.unique(plan, axis=0)), 20)
            np.testing.assert_array_equal(plan[:12], blocks[:12, 0])
            np.testing.assert_array_equal(plan[12:].reshape(4, 2, 2), blocks[:4, 1:3])
            self.assertFalse(np.shares_memory(plan, blocks))
        self.assertEqual(seen, [(r, f) for r in range(4) for f in data.FAMILIES])

    def test_sparsity_and_geometry(self):
        repeat, family, observed, base, blocks = next(data.generate(73))
        worlds = dict(data.worlds(73, repeat, family, base, blocks))
        self.assertEqual(tuple(worlds), ("clean", "grouped", "scattered", "mixed", "row", "column", "diagonal"))
        for kind, truth in worlds.items():
            changed = truth != base
            self.assertEqual(int(changed.sum()), 0 if kind == "clean" else 16)
            self.assertFalse(changed[observed >= 0].any())
            self.assertFalse(np.shares_memory(truth, base))
            sizes = []
            for coords in blocks:
                r, c = coords.T
                hit = coords[changed[r, c]]
                sizes.append(len(hit))
                labels = set(base[r, c])
                for x, y in hit:
                    self.assertEqual({base[x, y], truth[x, y]}, labels)
                if len(hit) and kind in ("row", "column", "diagonal"):
                    self.assertEqual(len(hit), 2)
                    self.assertEqual(hit[0, 0] == hit[1, 0], kind == "row")
                    self.assertEqual(hit[0, 1] == hit[1, 1], kind == "column")
            if kind == "grouped":
                self.assertEqual(sizes.count(4), 4)
            if kind == "mixed":
                self.assertGreaterEqual(sizes.count(4), 2)

    def test_reproducibility_and_order_independence(self):
        r, f, _, base, blocks = next(data.generate(73))
        np.testing.assert_array_equal(blocks, next(data.generate(73))[-1])
        reference = dict(data.worlds(73, r, f, base, blocks))
        for shuffled in (blocks, blocks[::-1, ::-1], blocks[:, [1, 3, 0, 2]]):
            for kind, truth in data.worlds(73, r, f, base, shuffled):
                np.testing.assert_array_equal(truth, reference[kind])

    def test_invalid_layouts(self):
        r, f, _, base, blocks = next(data.generate(73))
        blocks[0, 0] = blocks[1, 0]
        with self.assertRaises(ValueError):
            data.plan(blocks)
        with self.assertRaises(ValueError):
            list(data.worlds(73, r, f, base, blocks))
        for seed in (True, 0, -1, 1.0):
            with self.assertRaises(ValueError):
                next(data.generate(seed))
