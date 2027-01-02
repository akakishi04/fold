import unittest
from types import SimpleNamespace

import numpy as np

from fold_lm.v05_benchmarks.stream_gate import Gate, plan
from tools import stream_switch as run


class TransferTests(unittest.TestCase):
    def test_majority_needs_real_observations(self):
        monitor = Gate()
        for value in (False, False):
            monitor.observe(value)
            self.assertTrue(monitor.enabled)
        monitor.observe(True)
        self.assertFalse(monitor.enabled)
        monitor.observe(True)
        self.assertTrue(monitor.enabled)
        with self.assertRaises(ValueError):
            monitor.observe(1)

    def test_immutable_plan_and_reply(self):
        bits = np.array([1, 1]+[0]*14)
        v = SimpleNamespace(order=np.arange(16), bits=bits)
        p = plan(v, True, True)
        bits.fill(0)
        self.assertEqual(p.complete(False).sum(), 1)
        self.assertEqual(p.complete(True).sum(), 2)
        with self.assertRaises(ValueError):
            p.complete()
        with self.assertRaises(ValueError):
            plan(v, False, False).complete(True)

    def test_blind_until_checked_and_no_future_leak(self):
        _, cases = run.inputs.generate((63, 64, 65))
        active = next(c for c in cases if c.v.bits.any())
        batch = [active]*12
        random = [99]*3+[0]*9
        spec = run.ARMS["quarter"]
        a = run.simulate(batch, ["symbol"]*12, random, spec)
        b = run.simulate(batch, ["twin"]*12, random, spec)
        self.assertEqual(a["trace"][:3], b["trace"][:3])
        self.assertEqual([x[0] for x in b["trace"]], [1]*6+[0]*6)
        self.assertEqual(b["checked_off"], 6)
        self.assertEqual(b["direct"], 0)
        out = run.evaluate(batch, length=12)
        self.assertEqual(len(out), 4)
