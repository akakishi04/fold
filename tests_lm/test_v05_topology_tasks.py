"""Role, split and trajectory checks for the invented V5-B development grid."""
from collections import Counter
from dataclasses import replace
from itertools import permutations
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import c364_factor_graph as graph
from fold_lm.v05_benchmarks import topology_tasks as tasks
from fold_lm.v05_benchmarks.topology_exact import CompiledExact
from fold_lm.v05_benchmarks.topology_kernels import Approximation
from tools import topology_transfer_development as dev


class TransferSplitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layouts = tasks.layouts()

    def test_matched_quartets_are_degree_preserving_and_disjoint(self):
        self.assertEqual(len(self.layouts), 20)
        known = {tasks._key(edges, True) for edges in graph.MOTIFS.values()}
        reference = Counter(v for edge in self.layouts[0].edges for v in edge)
        for pair in range(5):
            group = [g for g in self.layouts if g.pair == pair]
            self.assertEqual([g.condition for g in group], list(tasks.CONDITIONS))
            original = group[0].edges
            for g in group:
                self.assertEqual(Counter(v for edge in g.edges for v in edge), reference)
                key = tasks.topology_key(g.edges, exchange_ports=True)
                self.assertNotIn(key, known)
                known.add(key)
                self.assertEqual(g.edges[:2], original[:2])
                self.assertEqual(g.edges[12:], original[12:])
                self.assertEqual(g.edges[2:7] != original[2:7], g.condition in ("both", "attachment"))
                self.assertEqual(g.edges[7:12] != original[7:12], g.condition in ("both", "core"))

    def test_port_order_is_part_of_the_task_but_not_the_exclusion_key(self):
        edges = self.layouts[0].edges
        swapped = edges[:12] + tuple((i, 8) for i, _ in edges[14:16]) + tuple(
            (i, 9) for i, _ in edges[12:14]) + edges[16:]
        self.assertNotEqual(tasks.topology_key(edges), tasks.topology_key(swapped))
        self.assertEqual(tasks.topology_key(edges, exchange_ports=True),
                         tasks.topology_key(swapped, exchange_ports=True))

    def test_all_hidden_renamings_preserve_weights_and_kernel(self):
        edges = self.layouts[-1].edges
        base = tasks.topology_key(edges)
        query = next(tasks.queries_for_pair(4))
        exact = CompiledExact(edges).log_kernel(query.local[0])
        for order in permutations(tasks.HIDDEN):
            moved, x = tasks.relabel(edges, query.local, order)
            self.assertEqual(tasks.topology_key(moved), base)
            np.testing.assert_allclose(CompiledExact(moved).log_kernel(x[0]), exact, rtol=0, atol=1e-12)
        with self.assertRaises(ValueError):
            tasks.relabel(edges, query.local, (3, 4, 5, 6, 6))

    def test_duplicate_inputs_and_broken_plans_are_rejected(self):
        layout = self.layouts[0]
        for bad in ((False, 1), (0., 1), (1, 0), (0, 9), (1,), layout.edges[1]):
            broken = (bad,) + layout.edges[1:]
            with self.assertRaises(ValueError):
                tasks.fitting_rows(replace(layout, edges=broken))
        with patch.object(tasks, "_WIRING", (("00122", "20120"),)):
            with self.assertRaisesRegex(ValueError, "duplicate attachment"):
                tasks.layouts()

    def test_teacher_and_paired_probe_rows_do_not_overlap(self):
        train, probe, keys = set(), set(), set()
        orders = Counter()
        for g in self.layouts:
            if g.condition != "coefficients":
                with self.assertRaises(ValueError):
                    tasks.fitting_rows(g)
                continue
            train.update(row.tobytes() for row in tasks.fitting_rows(g))
            for q in tasks.queries_for_pair(g.pair):
                keys.add(q.key)
                orders.update(q.orders)
                self.assertEqual(len(q.orders) + 1, len(q.local))
                self.assertFalse(q.local.flags.writeable)
                probe.update(row.tobytes() for row in q.local)
        self.assertEqual((len(train), len(probe), len(keys)), (320, 840, 360))
        self.assertFalse(train & probe)
        self.assertEqual(orders, Counter({p: 80 for p in permutations(range(3))}))

    def test_fitting_uses_only_the_five_training_graphs(self):
        training = self.layouts[::4]
        with patch.object(tasks, "queries_for_pair", side_effect=AssertionError):
            a, stats = dev.fit(self.layouts)
            b, _ = dev.fit(training)
        self.assertEqual(a, b)
        self.assertEqual(stats["teacher_rows"], 320)
        self.assertEqual(a["unit"], dev.Correction(0., 1., 1.))
        self.assertEqual(a["separate"].bias, 0.)
        self.assertEqual(a["affine"].pair, a["affine"].loop)
        with self.assertRaises(ValueError):
            dev.fit(training[:-1] + training[:1])
        with self.assertRaises(ValueError):
            dev._solve(np.ones((5, 2)), np.ones(5))

    def test_four_steps_keep_each_arms_own_state_and_exterior_is_terminal(self):
        panel = list(tasks.queries_for_pair(1))
        task = panel[-1]
        plan = Approximation(self.layouts[-1].edges)
        weights, _ = dev.fit(self.layouts)
        out, _, marginal = dev._run(plan, "separate", weights, task)
        q = task.incoming
        for i, row in enumerate(task.local):
            if i:
                q = q.reshape(2, 2, 2).transpose(task.orders[i - 1]).reshape(8)
            base, terms = plan.terms(row)
            w = weights["separate"]
            q = np.log(np.exp(base + terms @ np.array([w.pair, w.loop])) @ np.exp(q))
            np.testing.assert_allclose(out[i], q, atol=1e-12, rtol=0)
        other, _, changed = dev._run(plan, "separate", weights, replace(task, exterior=-task.exterior))
        np.testing.assert_array_equal(other, out)
        self.assertFalse(np.array_equal(marginal, changed))

    def test_timing_order_and_complete_short_grid(self):
        for index in range(6):
            orders = [dev._order(index, r) for r in range(6)]
            for order in [*orders, *zip(*orders)]:
                self.assertCountEqual(order, dev.ARMS)
            self.assertEqual(len({p for order in orders for p in zip(order, order[1:])}), 30)
        small = {i: list(tasks.queries_for_pair(i))[::24] for i in range(5)}
        with patch.object(tasks, "queries_for_pair", side_effect=small.__getitem__):
            result = dev.measure()
        self.assertEqual((result["tasks"], result["unique_numeric_inputs"]), (60, 15))
        for name in tasks.CONDITIONS:
            rows = result["summary"][name]
            self.assertEqual(set(rows["all"]), set(dev.ARMS))
            for arm in dev.ARMS:
                self.assertEqual(rows["all"][arm]["tasks"], 15)
                self.assertEqual(len(rows["4"][arm]["pass_us"]), 6)
