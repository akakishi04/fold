"""Check development partitions and repeated queries without any scoring."""
from collections import Counter
from itertools import product
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import formation_decision_data as data


class DecisionInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.built = {(s, stage): data.build(s, stage)
                     for s in data.SEEDS for stage in ("FIT", "SELECT", "DEV")}

    def test_closed_domain(self):
        self.assertEqual(data.SEEDS, (913101, 913102, 913103))
        self.assertEqual(data.DOMAIN, "formation-decision-development-v1")
        with patch.object(data.base, "_paired_cells") as draw:
            for stage in ("TRAIN", "TEST", "", "dev", None, []):
                with self.assertRaises(ValueError):
                    data.build(913101, stage)
            for seed in (912101, 913104, 913101., "913101", False):
                with self.assertRaises(ValueError):
                    data.build(seed, "FIT")
            draw.assert_not_called()
        with self.assertRaises(ValueError):
            data.bank(self.built[913101, "FIT"][0][0]["cases"][0])

    def test_inventory_and_disjoint_wirings(self):
        seen = {field: set() for field in ("streams", "wiring", "id", "pair", "fields", "incoming", "outer")}
        for (seed, stage), (cells, _) in self.built.items():
            families = ("ring", "triangle_tail") + (("ring_chord",) if stage == "DEV" else ())
            sizes = (8, 12, 16) if stage == "DEV" else (8, 12)
            depths, count, total = {"FIT": ((1,), 9, 288), "SELECT": ((2, 4), 4, 256),
                                    "DEV": ((1, 2, 4), 8, 1728)}[stage]
            self.assertEqual([(c["wiring_id"], c["n"], c["family"]) for c in cells],
                             list(product(range(4), sizes, families)))
            cases = [case for c in cells for case in c["cases"]]
            self.assertEqual(len(cases), total)
            self.assertEqual({case["split"] for case in cases}, {"TRAIN" if stage == "FIT" else stage})
            for cell in cells:
                self.assertEqual([(c["depth"], c["template"], c["index"]) for c in cell["cases"]],
                                 list(product(depths, ("pair_cycle", "triple"), range(count))))
                self.assertEqual({case["seed"] for case in cell["cases"]},
                                 {int(data.digest(dict(domain=data.DOMAIN, seed=seed, stage=stage,
                                                       wiring_id=cell["wiring_id"])), 16)})
            if stage == "SELECT":
                self.assertEqual(sum(c["depth"] for c in cases), 768)
            counts = Counter(c["pair_id"] for c in cases)
            self.assertEqual(set(counts.values()), {len(families)})
            actual = dict(streams={c["seed"] for c in cases}, wiring={c["edges"] for c in cells},
                          id={c["id"] for c in cases}, pair=set(counts),
                          fields={c["features"].tobytes() for c in cases},
                          incoming={c["incoming"].tobytes() for c in cases},
                          outer={c["outer"].tobytes() for c in cases})
            expected = dict(streams=4, wiring=len(cells), id=total, fields=total,
                            pair=total // len(families), incoming=len(counts), outer=len(counts))
            for key, values in actual.items():
                self.assertEqual(len(values), expected[key], key)
                self.assertTrue(seen[key].isdisjoint(values), key)
                seen[key].update(values)

    def test_queries_paired_and_independent_of_hidden_factors(self):
        for stage, size in (("SELECT", 2), ("DEV", 3)):
            cells, _ = self.built[913101, stage]
            for start in range(0, len(cells), size):
                block = cells[start:start + size]
                for first, *others in zip(*(cell["cases"] for cell in block), strict=True):
                    for other in others:
                        self.assertEqual(first["pair_id"], other["pair_id"])
                        self.assertNotEqual(first["id"], other["id"])
                        self.assertTrue(np.array_equal(first["incoming"], other["incoming"]))
                        self.assertEqual(first["permutations"], other["permutations"])
                        self.assertTrue(np.array_equal(data.bank(first), data.bank(other)))
                case = block[0]["cases"][0]
                context = {k: case[k] for k in ("template", "outer", "pair_id", "split")}
                np.testing.assert_array_equal(data.bank(context), data.bank(case))
                changed = data.bank(dict(context, pair_id="distinct"))
                self.assertFalse(np.array_equal(changed[1:], data.bank(case)[1:]))

    def test_query_templates_and_ranges(self):
        spin = np.array(list(product((-1., 1.), repeat=3)))
        basis = np.column_stack((np.ones(8), spin, spin * spin[:, [1, 2, 0]], np.prod(spin, axis=1)))
        for case in self.built[913101, "SELECT"][0][0]["cases"]:
            queries = data.bank(case)
            self.assertEqual(queries.shape, (128, 8))
            self.assertEqual(queries.dtype, np.float64)
            self.assertFalse(queries.flags.writeable)
            np.testing.assert_array_equal(queries[0], case["outer"])
            self.assertEqual(len(np.unique(queries, axis=0)), 128)
            weights = queries @ basis / 8
            np.testing.assert_allclose(weights[:, 0], 0, atol=1.e-14)
            self.assertLessEqual(np.abs(weights[:, 1:4]).max(), .8 + 1.e-14)
            self.assertLessEqual(np.abs(weights[:, 4:]).max(), .9 + 1.e-14)
            pair = case["template"] == "pair_cycle"
            np.testing.assert_allclose(weights[:, 7:] if pair else weights[:, 4:7], 0, atol=1.e-14)
            active = weights[:, 4:7] if pair else weights[:, 7:]
            self.assertTrue(np.all(np.ptp(active, axis=0) > 1.))

    def test_repeatable_binding_covers_the_extra_queries(self):
        for stage in ("FIT", "SELECT", "DEV"):
            cells, expected = self.built[913101, stage]
            _, repeated = data.build(913101, stage)
            self.assertEqual(repeated, expected)
            self.assertRegex(expected, r"^[0-9a-f]{64}$")
            original = data.bank

            def changed(case):
                bank = original(case).copy()
                bank[-1, -1] += 0.01
                return bank

            with patch.object(data, "bank", side_effect=changed) as spy:
                new = data._binding(913101, stage, cells)
                if stage == "FIT":
                    spy.assert_not_called()
                    self.assertEqual(new, expected)
                else:
                    self.assertNotEqual(new, expected)
