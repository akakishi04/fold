"""Synthetic checks for identical observations and a change of hypothesis."""
import unittest

import numpy as np

from tests_lm.test_v05_exception_revision import fixture
from tools.exception_development import compare


class ExceptionStudyTests(unittest.TestCase):
    def test_budget_and_rollback(self):
        observed, proposal, coords = fixture(16)
        cells = np.array(coords)
        dest = np.zeros((4, 3), dtype=np.int64)
        values = np.full_like(dest, -1)
        rows = compare(observed, proposal, cells, (cells, dest, values))
        point = rows[0]["steps"]["point"]
        block = rows[0]["steps"]["block"]
        self.assertEqual(point[0]["outcome"]["exact"], 4)
        self.assertEqual(block[0]["table"]["damaged"], 3)
        self.assertEqual(block[1]["table"]["damaged"], 0)
        self.assertEqual(block[1]["outcome"]["exact"], 4)
        self.assertEqual(block[0]["digest"], rows[7]["steps"]["block"][0]["digest"])
        self.assertEqual(rows[7]["steps"]["block"][0]["outcome"]["exact"], 4)
        self.assertEqual(rows[1]["steps"]["two"][1]["table"]["damaged"], 2)
        self.assertEqual(rows[1]["steps"]["two"][2]["table"]["damaged"], 0)
        for row in rows:
            for j, s in enumerate(row["steps"]["defer"]):
                self.assertEqual(s["table"]["missing"], 3-j)
                self.assertEqual(s["outcome"]["wrong"], 0)
