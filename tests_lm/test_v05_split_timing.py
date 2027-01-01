"""Synthetic scalar timing checks for independent full, partial and cascaded repair."""
from collections import Counter
import json
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import replay_inputs as inputs
from tools import split_replay_timing as timing


class _Policy:
    def simple(self, case, proposal):
        return case["index"] % 2 == 0

    def learned(self, case, proposal):
        return np.bool_(case["index"] % 3 == 0)

    def flat(self, case, proposal):
        return case["index"] % 4 == 0

    def split(self, case, proposal):
        return case["index"] % 5 == 0


def _fixture():
    wiring = inputs._wiring("split-timing-fixture-only", 76, 8)
    key = dict(seed=76, stage="DEV", wiring_id=2, depth=4, template="pair_cycle", n=8)
    cell = next(inputs._paired(key, wiring, ("ring",), 19))
    outer = np.full((19, 8), -10.)
    outer[:, 0] = 0.
    outer[::3, 1] = 0.  # exact tie, triggers a repair and a restart
    outer[1::3, 1] = -.012  # gap close to .006, triggers only a repair
    cell.update(features=np.zeros_like(cell["features"]), outer=outer)
    i = np.arange(19)
    dual = i % 3 != 2
    flags = dict(dual=dual, suffix=dual, cascade=dual, escalate=i % 3 == 0,
                 simple=i % 2 == 0, learned=i % 3 == 0, flat=i % 4 == 0, split=i % 5 == 0)
    return cell, flags


class SplitTimingTests(unittest.TestCase):
    def test_counterbalanced(self):
        pairs = Counter()
        for repeat in (0, 1):
            orders = [timing._order(i, repeat) for i in range(18)]
            for col in zip(*orders, strict=True):
                self.assertEqual(Counter(col), Counter({a: 2 for a in timing.ARMS}))
            for i, order in enumerate(orders):
                self.assertEqual(order, timing._order(i, 1-repeat)[::-1])
                pairs.update(zip(order, order[1:]))
        self.assertEqual(pairs, Counter({(a, b): 4 for a in timing.ARMS for b in timing.ARMS if a != b}))

    def test_repair_and_restart_work_is_charged(self):
        cell, flags = _fixture()
        with patch.object(timing, "perf_counter_ns", side_effect=range(0, 3000, 2)), \
                patch.object(timing, "thread_time_ns", side_effect=range(0, 3000, 3)), \
                patch.object(timing.replay, "compile_plan", wraps=timing.replay.compile_plan) as compile_plan, \
                patch.object(timing.replay_suffix, "scalar", wraps=timing.replay_suffix.scalar) as repair, \
                patch.object(timing.replay, "rerun_dual", wraps=timing.replay.rerun_dual) as restart:
            rows, setup = timing.measure(cell, _Policy(), flags)
        self.assertEqual(Counter(c.args[0] for c in compile_plan.call_args_list),
                         Counter(dual=7, product=1, cutset=1))
        self.assertCountEqual([s["arm"] for s in setup], timing.ARMS)
        self.assertTrue(all(s["ns"] == 2 and s["numeric_bytes"] > 0 for s in setup))
        self.assertEqual(len(rows), 324)
        self.assertEqual(repair.call_count, 48)
        self.assertEqual(restart.call_count, sum(r["full"] for r in rows))
        for j, row in enumerate(rows):
            repeat, i, pos = j // 162, j // 9 % 18, j % 9
            arm = timing._order(i, repeat)[pos]
            fired = bool(arm in flags and flags[arm][i])
            partial = fired and arm in ("suffix", "cascade")
            full = fired and (not partial or (arm == "cascade" and i % 3 == 0))
            self.assertEqual(row, dict(arm=arm, i=i, repeat=repeat, ns=2, cpu_ns=3, rerouted=fired,
                                       full=full, steps=int(partial) + 4*int(full)))
        json.dumps([rows, setup], allow_nan=False)

    def test_flags_are_checked_after_timing(self):
        cell, flags = _fixture()
        with self.assertRaises(ValueError):
            timing.measure(dict(cell, stage="FIT"), _Policy(), flags)
        for name in ("split", "escalate"):
            wrong = flags[name].copy()
            wrong[0] = False
            with self.assertRaisesRegex(ValueError, "batch decision"):
                timing.measure(cell, _Policy(), dict(flags, **{name: wrong}))

    def test_corrupt_restart_fails(self):
        cell, flags = _fixture()
        with patch.object(timing.replay, "rerun_dual", return_value=dict(action=-1)):
            with self.assertRaisesRegex(ValueError, "selected result"):
                timing.measure(cell, _Policy(), flags)
