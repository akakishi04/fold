import unittest
from types import SimpleNamespace

import numpy as np

from tools import stream_replay as study


class PartnerReplayTests(unittest.TestCase):
    def test_change_just_opposite_even_if_paused(self):
        v = SimpleNamespace(bits=np.ones(16, dtype=np.int64),
                            symbols=np.tile([1, 2, 2, 1], 4),
                            coords=np.array([(i, j) for i in range(8) for j in range(2)]))
        for probe in range(16):
            for reply in [0, 1]:
                actual = np.full(16, 1-reply, dtype=np.int64)
                actual[probe] = reply
                saved = actual.copy()
                changed = study.transfer(v, actual, probe)
                self.assertTrue(np.array_equal(saved, actual))
                self.assertEqual(np.flatnonzero(changed != actual).tolist(), [probe ^ 3])
                self.assertEqual(changed[probe ^ 3], reply)
        v.symbols[0] = 3
        with self.assertRaises(ValueError):
            study.transfer(v, actual, 0)
        self.assertTrue(np.array_equal(study.transfer(v, actual, None), actual))

    def test_same_probe_and_known_differences(self):
        tables, data = study.sim.inputs.generate((63, 64, 65))
        i = next(i for i, c in enumerate(data) if c.v.bits.any())
        for kind, delta in (("symbol", 0), ("twin", 1)):
            res = study.evaluate_stream([tables[i]]*3, [data[i]]*3, [kind]*3, [0]*3, {})["results"]
            self.assertEqual(res["always_local"]["net"]-res["always"]["net"], 3*delta)
            self.assertEqual(res["always_local"]["before"]-res["static"]["net"], 3*delta-.75)
            self.assertEqual(res["always_local"]["sequences"], 96)
            self.assertEqual(res["always_local"]["checked"], 3)
            self.assertEqual(res["always_local"]["actual"]-res["always_local"]["net"], 3*(1-delta))

    def test_small_replay_determinism(self):
        tables, data = study.sim.inputs.generate((68, 69, 70))
        a = study.evaluate(tables, data, {}, length=6)
        self.assertEqual(a, study.evaluate(tables, data, {}, length=6))
        self.assertEqual(len(a), 6)
        for row in a:
            self.assertEqual(row["results"]["fixed"]["net"], 0)
            self.assertEqual(row["results"]["fixed"]["exact"], row["results"]["fixed"]["exact_actual"])
