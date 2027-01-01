"""V5-B formation pilot data checks, restricted to development splits."""
from __future__ import annotations

from collections import Counter
from itertools import combinations, product
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import c367_scale_kernels as kernels
from fold_lm.v05_benchmarks import formation_data as data


class FormationDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.built = {(seed, split): data.build(seed, split)
                     for seed in data.SEEDS for split in ("TRAIN", "DEV")}

    def test_closed_development_domain_before_any_draw(self):
        self.assertEqual(data.DOMAIN, "after-c371-formation-development-v1")
        self.assertEqual(data.SEEDS, (912101, 912102, 912103))
        with patch.object(data, "_wiring") as wiring:
            for bad in ("TEST", "DEV ", "train", "", None, []):
                with self.assertRaises(ValueError):
                    data.build(912101, bad)
            for bad in (912101., 371001, 912104, True, "912101"):
                with self.assertRaises(ValueError):
                    data.build(bad, "TRAIN")
            wiring.assert_not_called()

    def test_exact_cells_counts_layout_and_queries(self):
        for (seed, split), (cells, _) in self.built.items():
            train = split == "TRAIN"
            sizes = (8, 12) if train else (8, 12, 16)
            families = ("ring", "triangle_tail") if train else ("ring", "triangle_tail", "ring_chord")
            depths = (1,) if train else (1, 2, 4)
            templates = ("pair_cycle", "triple") if train else ("pair_cycle", "triple", "concentrated")
            count = 48 if train else 16
            self.assertEqual([(c["n"], c["family"]) for c in cells], list(product(sizes, families)))
            for cell in cells:
                n = cell["n"]
                edges, core = kernels._layout(n, cell["edges"])
                self.assertEqual(edges, cell["edges"])
                self.assertEqual(sorted(map(len, core.cycles)),
                    {"ring": [n], "triangle_tail": [3], "ring_chord": [3, n - 1, n]}[cell["family"]])
                cases = cell["cases"]
                self.assertEqual([(c["depth"], c["template"], c["index"]) for c in cases],
                                 list(product(depths, templates, range(count))))
                for case in cases:
                    self.assertEqual((case["seed"], case["split"], case["n"], case["family"]),
                                     (seed, split, n, cell["family"]))
                    self.assertEqual(case["features"].shape, (case["depth"], n + 3 + len(edges)))
                    self.assertEqual(case["incoming"].shape, (8,))
                    self.assertEqual(case["outer"].shape, (8,))
                    for field in ("incoming", "features", "outer"):
                        self.assertEqual(case[field].dtype, np.float64)
                        self.assertFalse(case[field].flags.writeable)
                        self.assertTrue(np.isfinite(case[field]).all())
                    self.assertLessEqual(np.max(np.abs(case["incoming"])), 0.8)
                    self.assertLessEqual(np.max(np.abs(case["features"][:, :n+3])), 0.6)
                    self.assertLessEqual(np.max(np.abs(case["features"][:, n+3:])), 0.5)
                    self.assertEqual(len(case["permutations"]), case["depth"] - 1)
                    for order in case["permutations"]:
                        self.assertEqual(sorted(order), [0, 1, 2])
                    if case["template"] == "concentrated":
                        target = np.full(8, -6.)
                        target[case["index"] % 8] = 6.
                        np.testing.assert_array_equal(case["outer"], target)

    def test_independent_streams_across_seeds_and_splits(self):
        seen = {name: set() for name in ("edges", "ids", "pairs", "incoming", "features", "exteriors")}
        for (_, split), (cells, _) in self.built.items():
            cases = [case for cell in cells for case in cell["cases"]]
            multiplicity = 2 if split == "TRAIN" else 3
            pairs = Counter(case["pair_id"] for case in cases)
            self.assertEqual(set(pairs.values()), {multiplicity})
            # Check actual draws in addition to names. Concentrated exteriors
            # are prescribed constants, and paired families share the prior.
            current = dict(edges={cell["edges"] for cell in cells},
                           ids={c["id"] for c in cases}, pairs=set(pairs),
                           incoming={c["incoming"].tobytes() for c in cases},
                           features={c["features"].tobytes() for c in cases},
                           exteriors={c["outer"].tobytes() for c in cases if c["template"] != "concentrated"})
            self.assertEqual(len(current["ids"]), len(cases))
            self.assertEqual(len(current["features"]), len(cases))
            self.assertEqual(len(current["incoming"]), len(pairs))
            self.assertEqual(len(current["exteriors"]), 192 if split == "TRAIN" else 288)
            for name, values in current.items():
                self.assertTrue(seen[name].isdisjoint(values), name)
                seen[name].update(values)

    def test_family_pairing_preserves_each_common_edge_and_port_order(self):
        for cells, _ in self.built.values():
            for n in {c["n"] for c in cells}:
                group = [c for c in cells if c["n"] == n]
                for first, other in combinations(group, 2):
                    shared = [edge for edge in first["edges"] if edge in other["edges"]]
                    self.assertEqual(len(shared), 2 * n + (8 if other["family"] == "ring_chord" else 7))

                    def columns(cell):
                        return list(range(n + 3)) + [n + 3 + cell["edges"].index(e) for e in shared]

                    left, right = columns(first), columns(other)
                    for a, b in zip(first["cases"], other["cases"], strict=True):
                        self.assertEqual(a["pair_id"], b["pair_id"])
                        self.assertNotEqual(a["id"], b["id"])
                        self.assertEqual(a["permutations"], b["permutations"])
                        for key in ("incoming", "outer"):
                            self.assertTrue(np.array_equal(a[key], b[key]))
                        self.assertTrue(np.array_equal(a["features"][:, left], b["features"][:, right]))

    def test_repeatable_binding_and_fresh_arrays(self):
        for (seed, split), (cells, expected) in self.built.items():
            fresh, actual = data.build(seed, split)
            self.assertRegex(actual, r"^[0-9a-f]{64}$")
            self.assertEqual(actual, expected)
            self.assertEqual(data._binding(fresh), expected)
            for field in ("features", "incoming", "outer"):
                a, b = (rows[0]["cases"][0][field] for rows in (fresh, cells))
                self.assertFalse(np.shares_memory(a, b))
                np.testing.assert_array_equal(a, b)

    def test_binding_covers_topology_permutations_and_all_arrays(self):
        cells, _ = self.built[912101, "DEV"]
        cell = cells[0]
        case = cell["cases"][-1]

        def binding(**overrides):
            return data._binding([dict(cell, cases=[dict(case, **overrides)])])

        original = binding()
        for key in ("incoming", "features", "outer"):
            changed = case[key].copy()
            changed.flat[0] += 0.01
            self.assertNotEqual(original, binding(**{key: changed}))
        perm = [p.copy() for p in case["permutations"]]
        perm[0].reverse()
        self.assertNotEqual(original, binding(permutations=perm))
        self.assertNotEqual(original, data._binding([dict(cell, cases=[case], edges=cell["edges"][::-1])]))
