"""Synthetic seed 73 only. No development splits."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks import unseen_symbol_inputs as data


class UnseenSymbolInputTests(unittest.TestCase):
    def test_matched_counts_and_geometry(self):
        for r, f, obs, base, blocks in data.generate(73):
            cases = dict(data.worlds(73, r, f, base, blocks))
            self.assertEqual(tuple(cases), ("clean", "symbol", "independent", "mixed", "twin"))
            np.testing.assert_array_equal(cases["clean"], base)
            symbol = cases["symbol"]
            flags = symbol != base
            for label in np.unique(base[obs < 0]):
                hits = flags[(base == label) & (obs < 0)]
                self.assertTrue(hits.all() or not hits.any())
            self.assertLessEqual(len(np.unique(base[flags])), 8)
            for name, truth in cases.items():
                self.assertFalse(np.shares_memory(truth, base))
                np.testing.assert_array_equal(truth[obs >= 0], obs[obs >= 0])
                if name in ("independent", "mixed"):
                    self.assertEqual(int((truth != base).sum()), int(flags.sum()))
                if name == "mixed":
                    self.assertLessEqual(int((truth != symbol).sum()), 32)
                for block in blocks:
                    ix = tuple(block.T)
                    labels = set(base[ix])
                    for label in labels:
                        values = set(truth[ix][base[ix] == label])
                        self.assertEqual(len(values), 1)
                        self.assertTrue(values <= labels)

    def test_twin_uses_only_probed_blocks(self):
        r, f, _, base, blocks = next(data.generate(73))
        cases = dict(data.worlds(73, r, f, base, blocks))
        for ix in (tuple(data.plan(blocks).T), tuple(blocks[:12].reshape(-1, 2).T)):
            np.testing.assert_array_equal(cases["twin"][ix], cases["symbol"][ix])
        untouched = tuple(blocks[12:].reshape(-1, 2).T)
        np.testing.assert_array_equal(cases["twin"][untouched], base[untouched])

    def test_probe_independence_and_repeatability(self):
        r, f, _, base, blocks = next(data.generate(73))
        expected = dict(data.worlds(73, r, f, base, blocks))
        for layout in (blocks.copy(), blocks[::-1, ::-1], np.roll(blocks, 3, axis=0)):
            copied = dict(data.worlds(73, r, f, base, layout))
            for kind in data.KINDS[:-1]:
                np.testing.assert_array_equal(expected[kind], copied[kind])
            visible = tuple(layout[:12].reshape(-1, 2).T)
            hidden = tuple(layout[12:].reshape(-1, 2).T)
            np.testing.assert_array_equal(copied["twin"][visible], expected["symbol"][visible])
            np.testing.assert_array_equal(copied["twin"][hidden], base[hidden])

    def test_bad_rectangle(self):
        r, f, _, base, blocks = next(data.generate(73))
        blocks[0, 0] = blocks[1, 0]
        with self.assertRaises(ValueError):
            next(data.worlds(73, r, f, base, blocks))
