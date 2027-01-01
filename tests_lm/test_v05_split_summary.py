"""Synthetic verification of V5-B split replay reports."""
import copy
import json
import unittest

import numpy as np

from tools import split_replay_summary as report


def _cell(seed=1, n=8, wire=0, depth=2, template="triple", count=100):
    scores, timings, setup = {}, [], []
    for arm in ("dual", "simple", "learned", "flat", "split", "suffix"):
        # One extra top-state flip for each wire index on the trial arm.
        trial = arm == "split"
        diff = wire + seed + int(n == 12) if trial else 0
        scores[arm] = dict(count=count, reroutes=6 if trial else 8, map_flip=1+diff,
                           bit_flip=2-int(trial), map_loss=.002*(diff+1),
                           bit_loss=.004-.002*trial, loss=.001*(diff+3-trial))
        cost = 50 if trial else 100
        for p in (0, 1):
            timings.append(dict(arm=arm, i=0, repeat=p, ns=cost+p*2, cpu_ns=cost, rerouted=True))
        setup.append(dict(arm=arm, ns=321, numeric_bytes=200))
    return dict(stage="DEV", family="ring_chord", seed=seed, n=n, wiring_id=wire, depth=depth,
                template=template, scores=scores, timings=timings, setup=setup)


def _cells():
    return [_cell(seed, n, wire, depth, template)
            for seed in (1, 2) for n in (8, 12) for wire in range(3)
            for depth in (2, 4) for template in ("pair_cycle", "triple")]


class SplitSummaryTests(unittest.TestCase):
    def test_counts_weights_and_setup(self):
        cells = [_cell(), _cell(wire=2, count=300)]
        pooled = report.summarize(cells)["split"]
        self.assertEqual((pooled["count"], pooled["reroutes"], pooled["map_flip"], pooled["bit_flip"]),
                         (400, 12, 6, 2))
        self.assertAlmostEqual(pooled["map_loss"], .007)
        self.assertAlmostEqual(pooled["bit_loss"], .002)
        self.assertAlmostEqual(pooled["loss"], .0045)
        self.assertEqual(report.timing(cells)["split"],
                         dict(ns=204, cpu_ns=200, setup_ns=642, runs=4, reroutes=4,
                              median_ns=51., pass_ns=[100, 104]))

    def test_paired_stratified_wiring_intervals(self):
        cells = _cells()
        original = copy.deepcopy(cells)
        got = report.paired(cells, "split")
        self.assertEqual(cells, original)
        self.assertEqual(report.paired(cells[::-1], "split"), got)
        self.assertEqual(got, json.loads(json.dumps(got, allow_nan=False)))
        rng = np.random.Generator(np.random.PCG64(914900))
        # Reconstruct wire means independently. The two fixed seed offsets
        # average to 1.5 and the fixed size offsets average to 0.5.
        draw = rng.integers(0, 3, (4, 5000, 3))
        diffs = np.r_[3., np.percentile(2.+draw.mean(axis=(0, 2)), [2.5, 97.5])]
        np.testing.assert_allclose(got["map_flip_difference"], diffs*.01)
        np.testing.assert_allclose(got["map_loss_difference"], diffs*.002)
        np.testing.assert_allclose(got["loss_difference"], (diffs-1)*.001)
        for name, expected in (("bit_flip_difference", -.01), ("bit_loss_difference", -.002),
                               ("reroute_ratio", .75), ("ns_ratio", 51/101), ("cpu_ns_ratio", .5)):
            np.testing.assert_allclose(got[name], [expected]*3)
        inverse = report.paired(cells, "dual", base="split")
        np.testing.assert_allclose(inverse["loss_difference"], -(diffs[[0, 2, 1]]-1)*.001)
        np.testing.assert_allclose(inverse["reroute_ratio"], [4/3]*3)

    def test_quality_or_wiring_mismatch(self):
        cells = _cells()
        for bad in ([], cells[:-1], cells[:-12], cells + [cells[0]], [dict(cells[0], stage="CHECK")]):
            with self.assertRaises(ValueError):
                report.paired(bad, "split")
        for arm in ("dual", "absent"):
            with self.assertRaises(ValueError):
                report.paired(cells, arm)
        cells[0]["scores"]["split"]["count"] += 1
        with self.assertRaises(ValueError):
            report.paired(cells, "split")
        cells[0]["scores"].pop("simple")
        with self.assertRaises(ValueError):
            report.paired(cells, "split")

    def test_timing_mismatch(self):
        for mutate in (lambda c: c["setup"].pop(),
                       lambda c: c["setup"].append(c["setup"][0]),
                       lambda c: c["timings"].pop(),
                       lambda c: c["timings"].append(c["timings"][0]),
                       lambda c: c["timings"][0].update(ns=0),
                       lambda c: c["timings"][0].update(i=2),
                       lambda c: c["timings"][0].update(rerouted=False),
                       lambda c: c["timings"][0].update(arm="other")):
            cells = _cells()
            mutate(cells[0])
            with self.assertRaises(ValueError):
                report.paired(cells, "split")

    def test_optional_step_and_full_restart_counts(self):
        cells = _cells()
        for cell in cells:
            for row in cell["timings"]:
                full = row["arm"] != "suffix"
                row.update(full=full, steps=cell["depth"] if full else 1)
        totals = report.timing(cells)
        self.assertEqual(totals["suffix"]["steps"], 2*len(cells))
        self.assertEqual(totals["suffix"]["full"], 0)
        self.assertEqual(totals["split"]["steps"], 6*len(cells))
        self.assertEqual(totals["split"]["full"], 2*len(cells))
        cells[0]["timings"][0].pop("steps")
        with self.assertRaises(ValueError):
            report.timing(cells)

    def test_no_undefined_ratios(self):
        cells = _cells()
        for cell in cells:
            cell["scores"]["dual"]["reroutes"] = 0
        with self.assertRaises(ValueError):
            report.paired(cells, "split")
