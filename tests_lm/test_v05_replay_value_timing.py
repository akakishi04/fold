"""Timing contract tests using invented inputs, fixed selectors and fake clocks."""
from collections import Counter
import json
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import replay_inputs as inputs
from tools import replay_value_timing as timing


def _cell():
    # Deliberately outside the development seeds and wiring domain.
    wiring = inputs._wiring("invented-timing-test", 81, 8)
    key = dict(seed=81, stage="DEV", wiring_id=0, depth=2, template="pair_cycle", n=8)
    return next(inputs._paired(key, wiring, ("ring_chord",), 16))


class _Selector:
    def __init__(self):
        self.calls = Counter()

    def learned(self, case, proposal):
        self.calls["learned"] += 1
        return np.bool_(case["index"] % 3 == 0)

    def simple(self, case, proposal):
        self.calls["simple"] += 1
        return case["index"] % 2 == 1


def _flags(cell):
    n = len(cell["incoming"])
    plan = timing.replay.compile_plan("dual", cell["n"], cell["edges"])
    dual = [timing.replay.execute_case(inputs.case(cell, i), "dual", plan)["rerouted"]
            for i in range(n)]
    return dict(dual=np.asarray(dual), learned=np.arange(n) % 3 == 0,
                simple=np.arange(n) % 2 == 1)


class ReplayTimingTests(unittest.TestCase):
    def test_counterbalanced_order(self):
        for repeat in range(2):
            orders = [timing._order(i, repeat) for i in range(15)]
            for column in zip(*orders, strict=True):
                self.assertEqual(Counter(column), Counter({a: 3 for a in timing.ARMS}))
            for i, row in enumerate(orders):
                self.assertEqual(row, timing._order(i, 1-repeat)[::-1])

        pairs = [(a, b) for r in (0, 1) for i in range(15)
                 for row in (timing._order(i, r),) for a, b in zip(row, row[1:])]
        self.assertEqual(Counter(pairs), Counter({(a, b): 6 for a in timing.ARMS for b in timing.ARMS if a != b}))

    def test_actual_restarts_and_recording(self):
        cell, model = _cell(), _Selector()
        flags = _flags(cell)
        with patch.object(timing, "perf_counter_ns", side_effect=range(0, 1000, 2)), \
                patch.object(timing, "thread_time_ns", side_effect=range(0, 1000, 3)), \
                patch.object(timing.replay, "compile_plan", wraps=timing.replay.compile_plan) as compile_plan, \
                patch.object(timing.replay, "rerun_dual", wraps=timing.replay.rerun_dual) as restart:
            rows, setup = timing.measure(cell, model, flags)
        self.assertEqual(Counter(c.args[0] for c in compile_plan.call_args_list),
                         Counter(dual=3, product=1, cutset=1))
        self.assertEqual(model.calls, Counter(simple=30, learned=30))
        self.assertEqual(restart.call_count, 2 * sum(v[:15].sum() for v in flags.values()))
        self.assertEqual(len(rows), 150)
        self.assertCountEqual([s["arm"] for s in setup], timing.ARMS)
        for s in setup:
            self.assertEqual(set(s), {"arm", "ns", "numeric_bytes"})
            self.assertEqual(s["ns"], 2)
            self.assertGreater(s["numeric_bytes"], 0)
        for j, row in enumerate(rows):
            repeat, i, arm = j // 75, j // 5 % 15, j % 5
            name = timing._order(i, repeat)[arm]
            self.assertEqual(row, dict(i=i, arm=name, repeat=repeat, ns=2, cpu_ns=3,
                                       rerouted=bool(flags[name][i]) if name in flags else False))
        json.dumps([rows, setup], allow_nan=False)

    def test_batch_flags_cannot_steer_scalar_routing(self):
        cell, model = _cell(), _Selector()
        flags = _flags(cell)
        flags["simple"][0] = not flags["simple"][0]
        with self.assertRaisesRegex(ValueError, "simple scalar trigger"):
            timing.measure(cell, model, flags)
        self.assertEqual(model.calls, Counter(simple=30, learned=30))

    def test_corrupt_replay_and_invalid_stage(self):
        cell, model = _cell(), _Selector()
        flags = _flags(cell)
        with self.assertRaises(ValueError):
            timing.measure(dict(cell, stage="FIT"), model, flags)
        with patch.object(timing.replay, "rerun_dual", return_value={"action": -1}):
            with self.assertRaisesRegex(ValueError, "selected result"):
                timing.measure(cell, model, flags)
