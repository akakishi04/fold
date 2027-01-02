import unittest
from types import SimpleNamespace

import numpy as np

from tools import stream_agreement as study


def fake(agree):
    coords = np.array([(i, j) for i in range(8) for j in range(2)])
    bits = np.zeros(16, dtype=np.int64)
    bits[[0, 3]] = 1
    v = SimpleNamespace(coords=coords, bits=bits, order=np.arange(16), symbols=np.zeros_like(bits))
    y = np.zeros_like(bits)
    y[3] = int(not agree)
    return SimpleNamespace(v=v, truths={"drop2": y.reshape(8, 2)}, labels={"drop2": y})


class JointChecks(unittest.TestCase):
    def test_budget(self):
        for seed in range(10):
            x = study.schedule(seed, 60).reshape(-1, 10)
            self.assertTrue((x.sum(axis=1) == 10).all())
            self.assertTrue((x.cumsum(axis=1) <= np.arange(1, 11)).all())
            self.assertTrue(((x == 2).sum(axis=1) == 1).all())

    def test_unchecked_partner_invisible(self):
        a = study.simulate([fake(True)]*3, ["drop2"]*3, [1]*3, "latest")
        b = study.simulate([fake(False)]*3, ["drop2"]*3, [1]*3, "latest")
        self.assertEqual(a["trace"], b["trace"])
        self.assertEqual(a["wrong_copies"], 0)
        self.assertEqual(b["wrong_copies"], 3)

    def test_no_current_or_future_feedback(self):
        cases = [fake(x) for x in [False, True, True, True, True]]
        for name, expected in (("latest", [1, 0, 0, 1, 1]), ("both", [1, 0, 0, 0, 1])):
            r = study.simulate(cases, ["drop2"]*5, [2, 1, 2, 2, 1], name)
            self.assertEqual([x[0] for x in r["trace"]], expected)
            self.assertEqual(r["agree"], 2)
            self.assertEqual(r["actual"]-r["net"], 1)
            self.assertEqual(r["before"]-r["net"], -6)

    def test_full_matrix(self):
        _, data = study.sim.inputs.generate((63, 64, 65))
        case = next(c for c in data if c.v.bits.any())
        rows, meta = study.evaluate([case]*31, 1, 30)
        self.assertEqual(meta["tail"], 1)
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertEqual(row["results"]["paired"]["double"], 3)
            self.assertEqual(row["results"]["single"]["singles"], 30)
            self.assertEqual(row["results"]["static"]["checked"], 0)
