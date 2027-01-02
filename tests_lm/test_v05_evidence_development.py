"""Synthetic out-of-scope changes, both touched and untouched."""
import unittest

import numpy as np

from tests_lm.test_v05_exception_revision import fixture
from tools.evidence_development import compare


class EvidenceStudyTests(unittest.TestCase):
    def test_hidden_counterexample(self):
        observed, proposal, coords = fixture(16)
        outside = next(p for p in map(tuple, np.argwhere(observed < 0)) if p not in coords)
        for first in (coords[0], outside):
            commands = np.array([first]), np.zeros((1, 1), int), -np.ones((1, 1), int)
            rows = compare(observed, proposal, commands, np.array(coords), outside)
            for r in rows:
                self.assertEqual(r["control"]["local"]["exact"], 1)
                self.assertEqual(r["outside"]["local"]["exact"], int(first != outside))
                self.assertEqual(r["outside"]["cold"]["exact"], 1)
                self.assertEqual(r["outside"]["cold"]["asked"], [first])
                self.assertEqual(r["outside"]["supplied"]["asked"], [outside] if first == outside else [])
