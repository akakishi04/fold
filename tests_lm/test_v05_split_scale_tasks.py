"""Split and pairing checks for the invented V5-B scale/contrast inputs."""
from collections import Counter
from dataclasses import replace
from itertools import permutations
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import c364_factor_graph as graph
from fold_lm.v05_benchmarks import split_scale_tasks as tasks
from fold_lm.v05_benchmarks import topology_tasks as previous


class SplitScaleTasksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layouts = tasks.layouts()
        cls.previous = previous.layouts()

    def test_new_graphs_and_attachments_are_disjoint_under_port_exchange(self):
        prior = list(graph.MOTIFS.values()) + [g.edges for g in self.previous]
        # The older motifs need not have a connected unicyclic hidden core.
        known = {previous._key(e, True) for e in prior}
        attachments = {previous._key(e, True, omit_core=True) for e in prior}
        new = Counter()
        self.assertEqual(len(self.layouts), 20)
        for layout in self.layouts:
            key = previous.topology_key(layout.edges, exchange_ports=True)
            self.assertNotIn(key, known)
            known.add(key)
            new[previous._key(layout.edges, True, omit_core=True)] += 1
        self.assertTrue(attachments.isdisjoint(new))
        self.assertEqual(list(new.values()), [2] * 10)

    def test_quartets_change_only_the_intended_slots(self):
        wirings = (("00212", "12020"), ("01220", "22001"), ("02021", "12200"),
                   ("12002", "00221"), ("22100", "01022"))
        for pair, (left, right) in enumerate(wirings):
            group = [g for g in self.layouts if g.pair == pair]
            self.assertEqual(tuple(g.condition for g in group), previous.CONDITIONS)
            for layout in group:
                edges = layout.edges
                self.assertEqual(edges[:2], ((0, 1), (1, 2)))
                self.assertEqual(tuple(h for _, h in edges[2:7]), previous.HIDDEN)
                wiring = right if layout.condition in ("attachment", "both") else left
                self.assertEqual("".join(str(i) for i, _ in edges[2:7]), wiring)
                self.assertEqual(edges[7:11], ((3, 4), (4, 5), (3, 5), (3, 6)))
                parent = 4 if layout.condition in ("core", "both") else 3
                self.assertEqual(edges[11], (parent, 7))
                self.assertEqual(edges[12:], ((3, 8), (4, 8), (0, 9), (5, 9), (1, 10), (6, 10)))

    def test_generator_rejects_a_renamed_attachment_or_old_graph(self):
        # Swapping 3 and 4 preserves the contacts when core edges are removed.
        with patch.object(tasks, "_WIRING", (("12020", "21020"),)):
            with self.assertRaisesRegex(ValueError, "reused attachment"):
                tasks.layouts()
        with patch.object(previous, "layouts", return_value=(self.layouts[0],)):
            with self.assertRaisesRegex(ValueError, "reused graph"):
                tasks.layouts()

    def test_fitting_checks_actual_edges_and_pair_even_with_a_training_label(self):
        for layout in (*self.layouts, *self.previous):
            if layout in self.layouts and layout.condition == "coefficients":
                rows = tasks.fitting_rows(layout)
                self.assertEqual(rows.shape, (64, 26))
                np.testing.assert_array_equal(rows, tasks.fitting_rows(layout))
                continue
            for candidate in (layout, replace(layout, condition="coefficients")):
                with self.assertRaises(ValueError):
                    tasks.fitting_rows(candidate)
        with self.assertRaises(ValueError):
            tasks.fitting_rows(replace(self.layouts[0], pair=1))
        for pair in (False, 0., -1, 5):
            with self.assertRaises(ValueError):
                tasks.fitting_rows(replace(self.layouts[0], pair=pair))
            with self.assertRaises(ValueError):
                next(tasks.queries_for_pair(pair))

    def test_numeric_rows_and_random_exteriors_are_fresh(self):
        self.assertEqual(tasks.DOMAIN, "invented-v5b-split-scale-v1")
        rows, tables = set(), set()
        for module, layouts in ((previous, self.previous), (tasks, self.layouts)):
            for layout in layouts:
                if layout.condition != "coefficients":
                    continue
                rows.update(row.tobytes() for row in module.fitting_rows(layout))
                for query in module.queries_for_pair(layout.pair):
                    rows.update(row.tobytes() for row in query.local)
                    tables.add(query.incoming.tobytes())
                    if "/concentrated/" not in query.key:
                        tables.add(query.exterior.tobytes())
        self.assertEqual(len(rows), 2 * (320 + 840))
        self.assertEqual(len(tables), 2 * (360 + 240))

    def test_query_schedule_and_replay(self):
        for pair in range(5):
            panel = tuple(tasks.queries_for_pair(pair))
            self.assertEqual(len(panel), 72)
            for q, old, replay in zip(panel, previous.queries_for_pair(pair),
                                      tasks.queries_for_pair(pair), strict=True):
                self.assertEqual((q.key, q.orders), (old.key, old.orders))
                self.assertEqual(q.local.shape, old.local.shape)
                for value, repeated in ((q.local, replay.local), (q.incoming, replay.incoming),
                                        (q.exterior, replay.exterior)):
                    self.assertFalse(value.flags.writeable)
                    np.testing.assert_array_equal(value, repeated)
                if "/concentrated/" in q.key:
                    np.testing.assert_array_equal(q.exterior, old.exterior)
            for depth in (2, 4):
                for step in range(depth - 1):
                    orders = Counter(q.orders[step] for q in panel if len(q.local) == depth)
                    self.assertEqual(orders, {p: 4 for p in permutations(range(3))})
