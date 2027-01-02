"""A single repeated address whose answer changes at both version switches."""
import unittest

import numpy as np

from tools.scoped_evidence_development import ARMS, ORDER, SIZE, batches


class ScopedStudyTests(unittest.TestCase):
    def test_revision_boundaries(self):
        a = np.zeros((8, 8), dtype=np.int64)
        observed = a.copy()
        observed[2, 3] = -1
        b = a.copy()
        b[2, 3] = 5
        count = SIZE*len(ORDER)
        commands = np.tile([2, 3], (count, 1)), np.zeros((count, 1), int), -np.ones((count, 1), int)
        for arm in ARMS:
            result = batches(observed, commands, np.arange(count), a, b, arm)
            self.assertEqual(sum(len(r["asked"]) for r in result),
                             dict(fresh=12, blind=1, flush=3, keyed=2)[arm])
            self.assertEqual(sum(r["exact"] for r in result), count-(4*SIZE if arm == "blind" else 0))
