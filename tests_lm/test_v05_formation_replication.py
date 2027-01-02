import unittest

import torch

from tools import formation_replication as run


class ReplicationTests(unittest.TestCase):
    def test_identical_initial_cores_and_reads(self):
        for name in ("dense", "fold"):
            torch.manual_seed(61)
            normal, ca = run.build(name)
            torch.manual_seed(61)
            pooled, cb = run.build(name+"-pool")
            self.assertEqual(ca, cb)
            self.assertEqual(int(torch.count_nonzero(pooled.pairs.weight)), 0)
            for key, value in normal.state_dict().items():
                if key != "pairs.weight":
                    self.assertTrue(torch.equal(pooled.state_dict()[key], value))

    def test_replay_invariants(self):
        seeds = (61,)
        split = run.data.dataset(seeds, False)
        models = {name+"-0": run.build(name)[0].eval() for name in run.ARMS}
        run.assess(seeds, split, run.predict(models, split))
        for row in split.rows:
            scores = row["scores"]
            for rec in scores.values():
                self.assertEqual(rec["exact"]-scores["fixed"]["exact"], rec["gained_exact"]-rec["lost_exact"])
                self.assertLessEqual(rec["exact"], 2*rec["right"])
                self.assertEqual(rec["untouched"]-scores["fixed"]["untouched"],
                                 rec["untouched_recovered"]-rec["untouched_damaged"])
            self.assertEqual(scores["guard-fold-pool-0"]["untouched"], scores["guard-dense-pool-0"]["untouched"])
