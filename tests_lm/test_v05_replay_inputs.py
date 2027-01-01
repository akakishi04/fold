"""Fresh single-query V5-B inputs. No scoring, training or TEST generation."""
from hashlib import sha256
from itertools import permutations, product
import unittest

import numpy as np

from fold_lm.v05_benchmarks import replay_inputs as inp


class ReplayInputTests(unittest.TestCase):
    def test_closed_domain(self):
        self.assertEqual(inp.DOMAIN, "replay-value-development-v1")
        self.assertEqual(inp.SEEDS, (914101, 914102, 914103))
        for seed in (True, 913101, 914101., 914104, (914101,)):
            with self.assertRaises(ValueError):
                next(inp.generate(seed, "FIT"))
        for stage in (None, "TRAIN", "TEST", "SELECT", "dev", []):
            with self.assertRaises(ValueError):
                next(inp.generate(inp.SEEDS[0], stage))

    def test_geometry_inventory_and_separation(self):
        known = ("ring", "triangle_tail")
        configs = {"FIT": ((8, 12), 12, known, 128), "CAL": ((8, 12), 8, known, 96),
                   "DEV": ((8, 12), 24, ("ring_chord",), 768),
                   "CHECK": ((8, 12, 16), 4, known + ("ring_chord",), 64)}
        contacts, digests, streams = set(), set(), set()
        for (seed, (stage, (sizes, count, families, size))) in product(inp.SEEDS, configs.items()):
            cells = inp.generate(seed, stage)
            for n, wire in product(sizes, range(count)):
                wiring = None
                for depth, template in product((2, 4), ("pair_cycle", "triple")):
                    group = [next(cells) for _ in families]
                    first = group[0]
                    # Only graph families at identical coordinates share these inputs.
                    for field in ("incoming", "features", "outer"):
                        key = sha256(first[field]).hexdigest()
                        self.assertNotIn(key, streams)
                        streams.add(key)
                    for family, cell in zip(families, group, strict=True):
                        self.assertEqual((cell["seed"], cell["stage"], cell["n"], cell["wiring_id"],
                                          cell["depth"], cell["template"], cell["family"]),
                                         (seed, stage, n, wire, depth, template, family))
                        self.assertNotIn(cell["digest"], digests)
                        digests.add(cell["digest"])
                        self.assertEqual(cell["features"].shape, (size, depth, n+3+len(cell["edges"])))
                        self.assertEqual(cell["orders"].shape, (size, depth-1, 3))
                        for field in ("incoming", "outer"):
                            self.assertEqual(cell[field].shape, (size, 8))
                        current = (cell["edges"][:n+2], cell["edges"][-6:])
                        if wiring is None:
                            self.assertNotIn(current, contacts)
                            contacts.add(current)
                            wiring = current
                        self.assertEqual(current, wiring)
            self.assertIsNone(next(cells, None))
        self.assertEqual(len(contacts), 3 * (24 + 16 + 48 + 12))

    def test_paired_geometry_projected_by_edge(self):
        cells = inp.generate(914102, "CHECK")
        for _ in range(4):
            ring, tail, chord = next(cells), next(cells), next(cells)
            for cell in (ring, tail):
                for key in ("incoming", "orders", "outer"):
                    np.testing.assert_array_equal(cell[key], chord[key])
                k = cell["n"] + 3
                columns = list(range(k)) + [k+chord["edges"].index(e) for e in cell["edges"]]
                self.assertEqual(len(columns), chord["features"].shape[-1]-1)
                np.testing.assert_array_equal(cell["features"], chord["features"].take(columns, 2))
                self.assertEqual(inp.case(cell, 2)["pair_id"], inp.case(chord, 2)["pair_id"])
                self.assertNotEqual(inp.case(cell, 2)["id"], inp.case(chord, 2)["id"])

    def test_one_query_per_row(self):
        spin = np.array(list(product((-1., 1.), repeat=3)))
        basis = np.column_stack((np.ones(8), spin, spin*spin[:, (1, 2, 0)], spin.prod(axis=1)))
        cells = inp.generate(914103, "DEV")
        for _ in range(4):
            cell = next(cells)
            size = len(cell["outer"])
            for name in ("outer", "incoming", "features", "orders"):
                arr = cell[name]
                self.assertEqual(arr.dtype, np.int64 if name == "orders" else np.float64)
                self.assertFalse(arr.flags.writeable)
                with self.assertRaises(ValueError):
                    arr.setflags(write=True)
            self.assertLessEqual(np.abs(cell["incoming"]).max(), .8)
            fields = cell["features"]
            k = cell["n"] + 3
            self.assertLessEqual(np.abs(fields[:, :, :k]).max(), .6)
            self.assertLessEqual(np.abs(fields[:, :, k:]).max(), .5)
            self.assertEqual(set(map(tuple, cell["orders"].reshape(-1, 3))), set(permutations(range(3))))
            self.assertEqual(len(np.unique(cell["outer"], axis=0)), size)
            coefficients = cell["outer"] @ basis / 8
            np.testing.assert_allclose(coefficients[:, 0], 0., rtol=0., atol=1e-14)
            self.assertLessEqual(np.abs(coefficients[:, 1:4]).max(), .8 + 1.e-14)
            self.assertLessEqual(np.abs(coefficients[:, 4:]).max(), .9 + 1.e-14)
            pair = cell["template"] == "pair_cycle"
            inactive = coefficients[:, 7:] if pair else coefficients[:, 4:7]
            np.testing.assert_allclose(inactive, 0., rtol=0., atol=1.e-14)
            active = coefficients[:, 1:7] if pair else coefficients[:, (1, 2, 3, 7)]
            self.assertTrue((np.ptp(active, axis=0) > 1.).all())

    def test_scalar_view_and_digest(self):
        cell = next(inp.generate(914101, "CAL"))
        repeat = next(inp.generate(914101, "CAL"))
        self.assertEqual(cell["digest"], repeat["digest"])
        self.assertEqual(cell["digest"], inp._binding(cell))
        for key in ("incoming", "features", "orders", "outer"):
            changed = cell[key].copy()
            changed.flat[0] += 1
            self.assertNotEqual(cell["digest"], inp._binding(dict(cell, **{key: changed})))
        self.assertNotEqual(cell["digest"], inp._binding(dict(cell, edges=cell["edges"][::-1])))
        self.assertNotEqual(cell["digest"], inp._binding(dict(cell, wiring_id=2)))
        row = inp.case(cell, np.int64(3))
        for key in ("incoming", "features", "outer"):
            np.testing.assert_array_equal(row[key], cell[key][3])
            self.assertFalse(row[key].flags.writeable)
        self.assertEqual(row["permutations"], cell["orders"][3].tolist())
        self.assertEqual(row["split"], "CAL")
        self.assertNotEqual(row["id"], inp.case(cell, 4)["id"])
        for i in (-1, True, 1., len(cell["outer"])):
            with self.assertRaises(ValueError):
                inp.case(cell, i)
