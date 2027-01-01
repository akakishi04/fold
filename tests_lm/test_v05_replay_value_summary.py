"""Synthetic V5-B score and timing reductions."""
import copy
import json
import unittest

import numpy as np

from tools import replay_value_summary as report


def _cell(wire, depth=2, template="triple", n=8, count=100):
    scores, timings, setup = {}, [], []
    for arm, rate, cost in (("dual", 8, 100), ("simple", 7, 80), ("learned", 6, 70),
                            ("product", 0, 60), ("cutset", 0, 110)):
        loss = .01 * (wire + int(n == 12)) if arm == "learned" else .02
        if arm != "cutset":
            scores[arm] = dict(count=count, reroutes=rate, map_flip=1, bit_flip=0,
                               map_loss=2*loss, bit_loss=0., loss=loss)
        for repeat in range(2):
            timings.append(dict(i=0, arm=arm, ns=cost+repeat*2, cpu_ns=cost,
                                repeat=repeat, rerouted=rate > 0))
        setup.append(dict(arm=arm, ns=1234, numeric_bytes=70))
    return dict(seed=1, n=n, wiring_id=wire, depth=depth, template=template,
                stage="DEV", family="ring_chord", scores=scores, timings=timings, setup=setup)


def _cells():
    return [_cell(w, d, t, n) for n in (8, 12) for w in range(6)
            for d in (2, 4) for t in ("triple", "pair_cycle")]


class ReplaySummaryTests(unittest.TestCase):
    def test_rows_and_weighted_cells(self):
        cells = [_cell(1), _cell(3, count=300)]
        totals = report.summarize(cells)["learned"]
        self.assertEqual(totals, dict(count=400, reroutes=12, map_flip=2, bit_flip=0,
                                      map_loss=.05, bit_loss=0., loss=.025))
        self.assertEqual(report.timing(cells)["learned"],
                         dict(ns=284, cpu_ns=280, runs=4, reroutes=4, median_ns=71.,
                              setup_ns=2468, pass_ns=[140, 144]))

    def test_reproducible_cluster_bootstrap(self):
        cells = _cells()
        original = copy.deepcopy(cells)
        actual = report.paired(cells)
        self.assertEqual(cells, original)
        self.assertEqual(report.paired(cells[::-1]), actual)
        self.assertEqual(actual, json.loads(json.dumps(actual, allow_nan=False)))
        rng = np.random.Generator(np.random.PCG64(914900))
        # Each drawing keeps its four matched rows, giving each wire equal weight.
        draw = rng.integers(0, 6, (2, 5000, 6))
        expected = (draw.mean(axis=(0, 2)) + .5) * .01 - .02
        for arm, rate, wall, cpu in (("dual", 8, 101, 100), ("simple", 7, 81, 80)):
            np.testing.assert_allclose(actual[arm]["loss_difference"],
                                       [.01, *np.percentile(expected, [2.5, 97.5])], atol=1.e-15)
            for name, ratio in (("reroute_ratio", 6/rate), ("ns_ratio", 71/wall),
                                ("cpu_ns_ratio", 70/cpu)):
                np.testing.assert_allclose(actual[arm][name], [ratio]*3)

    def test_incomplete_or_mispaired_input_is_rejected(self):
        cells = _cells()
        for bad in ([], cells[1:], cells + [cells[0]], [dict(cells[0], stage="CHECK")]):
            with self.assertRaises(ValueError):
                report.paired(bad)
        cells[0]["timings"][0]["i"] = 2
        with self.assertRaises(ValueError):
            report.paired(cells)
