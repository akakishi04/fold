import unittest

import numpy as np
import torch

from tools import check_compact_development as run


class CombinedPolicy(unittest.TestCase):
    def test_average_of_all_checks_is_used_as_teacher(self):
        train = run.data.dataset((61,), True)[1]
        x, y = run.train_arrays(train)
        self.assertEqual(len(x), sum(bool(s.v.bits.any()) for s in train))
        for s, target in zip((s for s in train if s.v.bits.any()), y, strict=True):
            correct = int((s.labels == s.v.bits).sum())
            gains = []
            for idx in np.flatnonzero(s.v.bits):
                gains.append(run.study.metrics(s.v, s.v.bits, 1+int(idx), s.labels)[1]-correct)
            np.testing.assert_allclose(target, (np.mean(gains), int((s.labels == 0).sum())-correct))

    def test_timed_and_scored_paths(self):
        torch.manual_seed(51)
        tables, samples = run.data.dataset((62,), False)
        small = {"linear-1": run.learn.net.Model("linear").eval()}
        old = {"linear-1": [run.learn.net.Model("linear").eval() for _ in range(2)]}
        rows, timings = run.evaluate((62,), tables, samples, small, old)
        self.assertEqual(len(run.alloc.verify_times(timings)), len(run.data.ORDINARY))
        for row in rows:
            d = row["actions"]
            self.assertIn(d["compact-linear-1"], (0, d["target"], -d["target"]))
            self.assertIn(d["rule"], (0, d["target"], -d["target"]))
            self.assertLessEqual(d["passive-linear-1"], 0)
