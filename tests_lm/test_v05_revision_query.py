"""Queries on synthetic tables. No study inputs."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks.revision_query import RevisionQuery
from tests_lm.test_v05_exception_revision import fixture
from tools.revision_scores import oracle


class RevisionQueryTests(unittest.TestCase):
    def setUp(self):
        self.visible, self.base, self.cells = fixture()
        a, b, c, d = self.cells
        self.first = *a, self.base[b]
        self.truth = self.base.copy()
        self.truth[a] = self.base[b]
        self.truth[d] = self.base[c]

    def make(self, commands):
        return RevisionQuery(self.visible, self.base, commands, self.first)

    def test_first_missing_preserved_even_after_overwrite(self):
        a, b, c, d = self.cells
        start = np.array([b, d[::-1], d, a])
        dest = np.array([[0, 0], [1, 1], [0, 0], [0, 0]])
        commands = start, dest, np.tile([-1, 0], (4, 1))
        q = self.make(commands)
        self.assertTrue((q.history[:, -1] >= 0).all())
        self.assertEqual(q.requests(), {b: 1, d: 2})
        self.assertEqual(q.suggest(), d)
        for key in [d, b]:
            self.assertEqual(q.accept(*key, self.truth[key]), 4)
        self.assertIsNone(q.suggest())
        self.assertEqual(q.facts[c], -1)
        np.testing.assert_array_equal(q.history, oracle(self.truth, *commands))

    def test_no_need_and_stale_reply(self):
        a, b, c, d = self.cells
        q = self.make((np.array([a]), np.array([[0]]), np.array([[-1]])))
        self.assertIsNone(q.suggest())
        q = self.make((np.array([d, c]), np.zeros((2, 1), int), -np.ones((2, 1), int)))
        self.assertEqual(q.suggest(), min(c, d))
        facts = q.facts.copy()
        for args in [(*b, 1), (*min(c, d), -1)]:
            with self.assertRaises(ValueError):
                q.accept(*args)
            np.testing.assert_array_equal(q.facts, facts)
        q.accept(*min(c, d), self.truth[min(c, d)])
        with self.assertRaises(ValueError):
            q.accept(*min(c, d), 0)
        self.assertEqual(q.suggest(), max(c, d))
        with self.assertRaises(ValueError):
            RevisionQuery(self.visible, self.base, (np.array([a]), np.array([[0]]), np.array([[-1]])),
                          (*a, self.base[a]))
