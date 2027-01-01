"""Synthetic V5-B evidence with both helpful and harmful final-step repairs."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from tools import split_replay_audit as audit
from tools import split_replay_timing as timing


def _arrays():
    # 0: fixed by patch, 1: patch introduces an error, 2: escalated, 3: no patch.
    a = {k: np.array([True, True, True, False]) for k in (*timing.ARMS[2:], "escalate")}
    a["escalate"] = np.array([False, False, True, False])
    a["map_loss"] = np.array([.125, 0., 0., .25])
    a["bit_loss"] = np.array([0., 0., .25, .125])
    a["patch_map_loss"] = np.array([0., .25, 0., 0.])
    a["patch_bit_loss"] = np.array([0., 0., .5, 0.])
    for key in list(a):
        if key.endswith("_loss"):
            a[key[:-4]+"flip"] = a[key] > 0.
    return a


def _score(fired, top, bits, top_mass, bit_mass):
    return dict(count=4, reroutes=fired, map_flip=top, bit_flip=bits,
                map_loss=top_mass/4, bit_loss=bit_mass/4, loss=(top_mass+bit_mass)/8)


def _cell():
    scores = {name: _score(3, 1, 1, .25, .125) for name in timing.ARMS}
    scores.update(product=_score(0, 2, 2, .375, .375), cutset=_score(0, 0, 0, 0., 0.),
                  suffix=_score(3, 2, 2, .5, .625), cascade=_score(3, 2, 1, .5, .125))
    work = {name: dict(full=3, steps=12) for name in timing.ARMS}
    work.update(product=dict(full=0, steps=0), cutset=dict(full=0, steps=0),
                suffix=dict(full=0, steps=3), cascade=dict(full=1, steps=7))
    return dict(stage="CHECK", depth=4, scores=scores, work=work)


class SplitAuditTests(unittest.TestCase):
    def test_reconstruct_all_arms_and_offsets(self):
        arrays = {k: np.tile(v, 2) for k, v in _arrays().items()}
        audit._check_cells([_cell(), _cell()], arrays)
        arrays["patch_bit_loss"][6] = .25
        with self.assertRaisesRegex(ValueError, "outcome mismatch for suffix"):
            audit._check_cells([_cell(), _cell()], arrays)

    def test_reject_bad_coverage_work_flags_and_losses(self):
        for mutate in (lambda c, a: c["work"]["cascade"].update(steps=4),
                       lambda c, a: c["scores"]["split"].update(loss=0.),
                       lambda c, a: a.update(dual=a["dual"].astype(int)),
                       lambda c, a: a["suffix"].fill(False),
                       lambda c, a: a["escalate"].fill(True),
                       lambda c, a: a["bit_loss"].fill(float("nan")),
                       lambda c, a: a.update(map_flip=a["map_flip"][:-1])):
            cell, arrays = _cell(), _arrays()
            mutate(cell, arrays)
            with self.assertRaises(ValueError):
                audit._check_cells([cell], arrays)

    def test_verify_scalar_schedule_and_trigger_work(self):
        a = {k: np.resize(v, timing.SAMPLE) for k, v in _arrays().items()}
        rows = []
        for p in (0, 1):
            for i in range(timing.SAMPLE):
                for arm in timing._order(i, p):
                    fired = arm not in ("product", "cutset") and i % 4 != 3
                    full = fired and arm != "suffix" and (arm != "cascade" or i % 4 == 2)
                    steps = 4*full + int(fired and arm in ("suffix", "cascade"))
                    rows.append(dict(i=i, arm=arm, repeat=p, rerouted=fired, full=full, steps=steps))
        cell = dict(depth=4, timings=rows)
        audit._timed(cell, a)
        row = next(r for r in rows if r["arm"] == "cascade" and r["i"] == 2)
        saved = row.copy()
        for key, value in (("i", 1), ("full", False), ("rerouted", False), ("steps", 4)):
            row[key] = value
            with self.assertRaises(ValueError):
                audit._timed(cell, a)
            row.update(saved)

    def test_verify_stored_bytes(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/"record"
            path.write_bytes(b"old")
            descriptor = dict(bytes=3, sha256=sha256(b"old").hexdigest())
            self.assertEqual(audit._read(path, descriptor), b"old")
            path.write_bytes(b"new")
            with self.assertRaises(ValueError):
                audit._read(path, descriptor)
