"""End-to-end checks on manufactured data, separate from development seeds."""
import unittest

import numpy as np

from tests_lm.test_v05_revision_table import _fixture
from tools.revision_development import measure


class RevisionStudyTests(unittest.TestCase):
    def setUp(self):
        i, j = np.indices((8, 8))
        self.start = np.column_stack((i.ravel(), j.ravel()))
        self.d = np.tile(np.arange(16) % 2, (64, 1))
        self.cmd = np.full_like(self.d, -1)
        self.cmd[::2, 5] = 0
        self.arguments = self.start, self.d, self.cmd

    def test_single_block(self):
        visible, proposal, truth = _fixture()
        truth[np.arange(1, 8, 4)] = proposal[np.arange(1, 8, 4)]
        result = measure(self.arguments, visible, proposal, truth, (0, 1), 1)
        arms = {k: v["summary"] for k, v in result["arm"].items()}
        self.assertEqual(arms["frozen"]["table"]["wrong"], 4)
        self.assertEqual(arms["point"]["table"]["wrong"], 3)
        self.assertEqual(arms["reset"]["table"]["missing"], 12)
        self.assertEqual(arms["full"]["reads"], result["table_reads"])
        self.assertLess(arms["local"]["reads"], arms["full"]["reads"])
        self.assertEqual(arms["local"]["scanned"], self.d.size)
        self.assertEqual(arms["local"]["index_bytes"], self.d.size*2)
        for name in ("local", "full"):
            outcome = arms[name]["outcome"]
            self.assertEqual(outcome["exact"], 64)
            self.assertEqual(outcome["damaged"]+outcome["withdrawn"], 0)

    def test_confirming_reveal(self):
        visible, proposal, _ = _fixture()
        result = measure(self.arguments, visible, proposal, proposal, (0, 1), 2)
        for item in result["arm"].values():
            self.assertEqual(item["summary"]["reads"], 0)
            self.assertEqual(item["summary"]["outcome"]["exact"], 64)
