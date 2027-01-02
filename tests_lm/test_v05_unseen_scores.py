"""Synthetic checks for separating new answers from direct observation."""
import unittest

import numpy as np

from tools.unseen_scores import regions, score


class UnseenScoreTests(unittest.TestCase):
    def setUp(self):
        self.truth = np.zeros((4, 4), dtype=np.int64)
        self.blocks = np.array([[[0, 3], [2, 1], [2, 3], [0, 1]],
                                [[1, 0], [3, 2], [3, 0], [1, 2]]])
        self.facts = self.truth.copy()
        self.facts[tuple(self.blocks.reshape(-1, 2).T)] = -1

    def test_all_answer_transitions(self):
        # Three initial states crossed with the same three final states.
        facts = self.truth.copy()
        facts[:3, :3] = -1
        before = np.ones_like(facts)
        before[:3, :3] = np.array([0, 1, -1])[:, None]
        after = self.truth.copy()
        after[:3, :3] = np.array([0, 2, -1])
        result = score(self.truth, before, after, facts, facts < 0)
        self.assertEqual(result, dict(total=9, right=3, wrong=3, missing=3, prior_right=3,
                                      prior_wrong=3, prior_missing=3, recovered=1, damaged=1,
                                      withdrawn=1, new_right=1, changed=7, net=0))
        self.assertTrue(all(type(count) is int for count in result.values()))
        lost = score(self.truth, before, after, facts, (facts < 0) & (before == 0))
        self.assertEqual(lost["net"], -2)

    def test_regions_account_for_every_remaining_cell(self):
        facts = self.facts.copy()
        for step, cell in enumerate(self.blocks.reshape(-1, 2)):
            facts[tuple(cell)] = 0
            masks = regions(self.blocks, facts)
            self.assertEqual(set(masks), {"all", "touched", "untouched"})
            self.assertEqual(masks["untouched"].sum(), 4 if step < 4 else 0)
            self.assertFalse((masks["touched"] & masks["untouched"]).any())
            np.testing.assert_array_equal(masks["all"], facts == -1)
            np.testing.assert_array_equal(masks["all"], masks["touched"] | masks["untouched"])
            counts = {k: score(self.truth, self.facts, self.truth, facts, m) for k, m in masks.items()}
            for key, count in counts["all"].items():
                self.assertEqual(count, counts["touched"][key]+counts["untouched"][key])
            self.assertEqual(counts["all"]["new_right"], 7-step)
        self.assertFalse(any(counts["all"].values()))

    def test_rejects_observation_leakage_and_fact_changes(self):
        mask = self.facts < 0
        bad = self.truth.copy()
        bad[0, 0] = 1
        for truth, prediction, selected in ((bad, self.truth, mask), (self.truth, bad, mask),
                                             (self.truth, self.truth, ~mask)):
            with self.assertRaises(ValueError):
                score(truth, self.truth, prediction, self.facts, selected)

    def test_rejects_bad_types_shapes_and_ranges(self):
        args = [self.truth, self.truth, self.truth, self.facts, self.facts < 0]
        for k, a in enumerate(args):
            invalid = [a[:1], a[:2, :2], a.astype(float), a.astype(np.uint8)]
            if k < 4:
                invalid.extend(np.full_like(a, v) for v in (-2, 4))
            for item in invalid:
                with self.assertRaises(ValueError):
                    score(*args[:k], item, *args[k+1:])
        with self.assertRaises(ValueError):
            score(self.facts, *args[1:])

    def test_rejects_malformed_or_incomplete_blocks(self):
        for cell in ((0, 3), (1, 3), (-1, 1), (4, 1)):
            blocks = self.blocks.copy()
            blocks[0, 3] = cell
            with self.assertRaises(ValueError):
                regions(blocks, self.facts)
        for blocks in (self.blocks[:1], self.blocks.astype(float), self.blocks[[1, 1]]):
            with self.assertRaises(ValueError):
                regions(blocks, self.truth)
        facts = self.facts.copy()
        facts[0, 0] = -1
        with self.assertRaises(ValueError):
            regions(self.blocks, facts)
