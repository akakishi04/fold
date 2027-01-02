import unittest

import numpy as np

from tools import check_replication as run


class ReplicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tables, samples = run.data.dataset((61,), False)
        train = run.data.dataset((62,), True)[1]
        x, y = run.data.training_arrays(train)
        estimates, _ = run.learn.predict({}, x, y, samples)
        cls.samples = samples
        cls.rows = run.evaluate((61,), tables, samples, estimates)

    def test_all_variants_obey_accounting(self):
        for s, row in zip(self.samples, self.rows, strict=True):
            def score(key):
                return row["scores"][str(row["actions"][key])]
            self.assertEqual(score("fixed")[1], int((s.labels == 0).sum()))
            self.assertEqual(score("guard")[1], int((s.v.guarded == s.labels).sum()))
            for a, right, gained, lost, direct, exact, actual, up, down in row["scores"].values():
                self.assertEqual(right-score("keep")[1], gained-lost)
                self.assertEqual(actual-score("fixed")[6], up-down)
                if a <= 0:
                    self.assertEqual(exact, actual)
                    self.assertEqual(direct, 0)

    def test_matched_controls_and_pricing(self):
        for r in self.rows:
            actions = r["actions"]
            joint = actions["joint-table"]
            self.assertEqual(actions["blind-table"], -abs(joint))
            self.assertEqual(actions["wait-table"], min(0, joint))
            if joint > 0:
                self.assertEqual((joint-1)//16, (actions["place-table"]-1)//16)
            else:
                self.assertEqual(joint, actions["place-table"])
            takes = [actions[k+"-table"] > 0 for k in ("cost0", "joint", "cost0.5", "cost1")]
            self.assertEqual(takes, sorted(takes, reverse=True))

    def test_always_keep_when_zero_values(self):
        v = self.samples[0].v
        actions = run.select(v, {"zero": np.zeros((2, 16, 2))})
        self.assertTrue(all(a == 0 for k, a in actions.items() if k.endswith("-zero")))
