from itertools import combinations
import unittest

import numpy as np
import torch

from tools import check_allocation as run


class AllocationTests(unittest.TestCase):
    def test_permutation_expectation(self):
        rows = []
        for check, passive, take in ((5, 3, True), (4, 4, False), (3, 8, False), (9, 2, True)):
            z = [int(take), 0, 1, check, passive, check if take else passive]
            rows.append(dict(kind="symbol", eligible=2, scores={"x": z}))
        outcomes = [sum(rows[i]["scores"]["x"][3]-rows[i]["scores"]["x"][4] for i in pair)
                    for pair in combinations(range(4), 2)]
        result = run.matched(rows, "x", True)[0]
        self.assertEqual(result["expected"], np.mean(outcomes))
        self.assertEqual(result["observed"], 9)

    def test_standalone_and_batch_equivalence(self):
        torch.manual_seed(43)
        models = {k: [run.learn.net.Model(k).eval() for _ in range(2)] for k in ("fold", "linear")}
        tables, samples = run.data.dataset((73,), False)
        rows = run.analyze(samples, models)
        times = run.timing((73,), tables, samples, rows, models)
        self.assertEqual(len(run.verify_times(times)), len(run.data.ORDINARY))
        for row in rows:
            for a, free, force, ch, skip, right, direct, uniform, all_right, same_right, _ in row["scores"].values():
                self.assertEqual(a, force if a > 0 else free)
                self.assertEqual(right, ch if a > 0 else skip)
                self.assertTrue(0 <= uniform <= 16)
                if a <= 0:
                    self.assertEqual((direct, uniform, all_right, same_right), (0, right, right, right))
