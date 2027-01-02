"""V5-B direct evidence retention on synthetic command batches."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks.evidence_replay import EvidenceReplay
from fold_lm.v05_benchmarks.scoped_evidence import ScopedEvidence
from tools.revision_scores import oracle


LOOKUP = ([[2, 3]], [[0]], [[-1]])
CHAIN = ([[2, 3]], [[0, 1]], [[-1, -1]])


class ScopedEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.visible = np.full((8, 8), -1, dtype=np.int16)
        self.visible[4, 6] = 0

    def test_partial_evidence_survives_switch_and_batch_restart(self):
        node = ScopedEvidence(self.visible, "scope")
        node.start("A", CHAIN)
        node.accept("A", 2, 3, 4)
        self.assertEqual(node.suggest(), (3, 4))
        node.start("B", CHAIN)
        self.assertEqual(node.suggest(), (2, 3))
        node.accept("B", 2, 3, 5)
        self.assertEqual(node.suggest(), (3, 5))
        node.start("A", CHAIN)
        self.assertEqual(node.suggest(), (3, 4))
        self.assertEqual(node.facts[2, 3], 4)
        node.accept("A", 3, 4, 6)
        np.testing.assert_array_equal(node.history, oracle(node.facts, *CHAIN))
        longer = ([[2, 3]], [[0, 1, 0]], [[-1, -1, -1]])
        node.start("A", longer)
        self.assertIsNone(node.suggest())
        np.testing.assert_array_equal(node.history, [[[2, 3], [4, 3], [4, 6], [0, 6]]])
        node.start("B", CHAIN)
        self.assertEqual(node.suggest(), (3, 5))
        self.assertEqual(node.facts[3, 4], -1)
        self.assertEqual(node.facts[2, 3], 5)

    def test_late_same_address_response_rejected(self):
        node = ScopedEvidence(self.visible, "scope")
        node.start("old", LOOKUP)
        cell = node.suggest()
        node.start("new", LOOKUP)
        self.assertEqual(node.suggest(), cell)
        for key, i, j, v in (("old", *cell, 1), ("", *cell, 2), ("new", 3, 2, 3),
                             ("new", *cell, -1), ("new", *cell, 8), ("new", *cell, True)):
            with self.assertRaises(ValueError):
                node.accept(key, i, j, v)
            self.assertEqual(node.suggest(), cell)
            np.testing.assert_array_equal(node.facts, self.visible)
            np.testing.assert_array_equal(node.history[0, 1], [-1, -1])
        node.accept("new", *cell, 7)
        with self.assertRaises(ValueError):
            node.accept("new", *cell, 7)
        node.start("old", LOOKUP)
        self.assertEqual(node.suggest(), cell)

    def test_least_recently_started_distinct_revision_evicted(self):
        node = ScopedEvidence(self.visible, "s", capacity=2)
        for revision, value in (("A", 1), ("B", 2)):
            node.start(revision, LOOKUP)
            node.accept(revision, 2, 3, value)
        # This successful start refreshes A even though it needs no new evidence.
        node.start("A", LOOKUP)
        self.assertIsNone(node.suggest())
        node.start("C", LOOKUP)
        node.accept("C", 2, 3, 3)
        node.start("A", LOOKUP)
        self.assertEqual(node.facts[2, 3], 1)
        node.start("B", LOOKUP)
        self.assertEqual(node.suggest(), (2, 3))
        np.testing.assert_array_equal(node.facts, self.visible)

    def test_capacity_one_and_scope_isolation(self):
        one = ScopedEvidence(self.visible, "one", 1)
        other = ScopedEvidence(self.visible, "other", 1)
        one.start("A", LOOKUP)
        one.accept("A", 2, 3, 6)
        one.start("A", CHAIN)
        self.assertEqual(one.suggest(), (3, 6))
        other.start("A", LOOKUP)
        self.assertEqual(other.suggest(), (2, 3))
        one.start("B", LOOKUP)
        one.start("A", LOOKUP)
        self.assertEqual(one.suggest(), (2, 3))

    def test_read_only_views_and_payload(self):
        for n in (8, 16, 32):
            visible = np.full((n, n), -1, dtype=np.int8)
            reference = EvidenceReplay(visible, LOOKUP)
            scope, a, b = "界"*21+"a", "版", "改訂"
            node = ScopedEvidence(visible, scope)
            visible.fill(0)
            base = 8*n*n+64+1
            self.assertEqual(node.state_bytes(), base)
            node.start(a, LOOKUP)
            first = base+3+reference.state_bytes()
            self.assertEqual(node.state_bytes(), first)
            self.assertEqual(node.suggest(), (2, 3))
            for view in (node.facts, node.history):
                with self.assertRaises(ValueError):
                    view.setflags(write=True)
            node.accept(a, 2, 3, 1)
            node.start(b, LOOKUP)
            self.assertEqual(node.state_bytes(), first+6+8*n*n)
            node.start("c", LOOKUP)
            self.assertEqual(node.state_bytes(), base+1+reference.state_bytes()+6+8*n*n)

    def test_bad_inputs_and_failed_start_preserve_state(self):
        invalid = (None, 3, b"key", "", "x"*65, "版"*22, "\ud800")
        for key in invalid:
            with self.assertRaises(ValueError):
                ScopedEvidence(self.visible, key)
        for capacity in (True, np.bool_(True), 0, -1, 3, 2.0, "1"):
            with self.assertRaises(ValueError):
                ScopedEvidence(self.visible, "s", capacity)
        for table in (self.visible[:4], self.visible[:, :, None], self.visible-1,
                      self.visible+8, self.visible.astype(float), self.visible.astype(np.uint8)):
            with self.assertRaises(ValueError):
                ScopedEvidence(table, "s")
        node = ScopedEvidence(self.visible, "s")
        for operation in (node.suggest, lambda: node.history, lambda: node.facts,
                          lambda: node.accept("A", 2, 3, 0)):
            with self.assertRaises(ValueError):
                operation()
        node.start("A", LOOKUP)
        node.accept("A", 2, 3, 1)
        node.start("B", CHAIN)
        node.accept("B", 2, 3, 2)
        before = node.history.copy(), node.facts.copy(), node.state_bytes()
        for key in invalid:
            with self.assertRaises(ValueError):
                node.start(key, LOOKUP)
        for key in ("A", "B", "C"):
            with self.assertRaises(ValueError):
                node.start(key, ([[0, 1]], [[2]], [[-1]]))
        np.testing.assert_array_equal(node.history, before[0])
        np.testing.assert_array_equal(node.facts, before[1])
        self.assertEqual(node.state_bytes(), before[2])
        node.accept("B", 3, 2, 4)
        node.start("A", LOOKUP)
        self.assertEqual(node.facts[2, 3], 1)
