"""V5-B strict replay on invented two-register programs and arbitrary tables."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks.evidence_replay import EvidenceReplay
from tools.revision_scores import oracle


class EvidenceReplayTests(unittest.TestCase):
    def test_shared_requests_repeated_reads_and_set(self):
        facts = np.full((8, 8), -1, dtype=np.int16)
        commands = (
            [[3, 1], [1, 3], [7, 0], [1, 3]],
            [[0, 0, 1, 1, 0], [1, 0, 0, 1, 0], [0, 1, 0, 1, 0], [0, 0, 0, 0, 0]],
            [[-1, -1, 4, -1, 5], [-1, 4, -1, 7, 3], [2, -1, 2, 3, 0], [6, 6, 6, 6, 6]],
        )
        node = EvidenceReplay(facts, commands)
        self.assertEqual(node.requests(), {(3, 1): 2, (0, 2): 1})
        self.assertEqual(node.suggest(), (3, 1))
        # Later SETs could restore both registers but cannot bypass the first miss.
        np.testing.assert_array_equal(node.history[:2, 1:], -1)
        np.testing.assert_array_equal(node.history[2, 1], [2, 0])
        np.testing.assert_array_equal(node.history[2, 2:], -1)
        np.testing.assert_array_equal(node.history[3, 1:], [[6, 3]]*5)

        node.accept(3, 1, 3)
        # Row zero reads (3, 1) twice. One measurement resolves both reads.
        self.assertEqual(node.requests(), {(4, 3): 2, (0, 2): 1})
        self.assertEqual(node.suggest(), (4, 3))
        np.testing.assert_array_equal(node.history[0, 1:4], [[3, 1], [3, 1], [3, 4]])
        np.testing.assert_array_equal(node.history[0, 4:], -1)
        np.testing.assert_array_equal(node.history[1, 3:], -1)
        node.accept(4, 3, 7)
        self.assertEqual(node.requests(), {(0, 2): 1})
        node.accept(0, 2, 6)
        self.assertIsNone(node.suggest())
        self.assertEqual(node.requests(), {})
        self.assertEqual(np.count_nonzero(node.facts >= 0), 3)
        np.testing.assert_array_equal(node.history, oracle(node.facts, *commands))

    def test_tie_and_rejected_evidence_are_atomic(self):
        facts = np.full((8, 8), -1)
        commands = ([[6, 3], [7, 3]], [[0, 1], [1, 0]], [[-1, 0], [-1, 0]])
        node = EvidenceReplay(facts, commands)

        def rejected(*args):
            before = node.history.copy(), node.facts.copy(), node.requests(), node.suggest()
            with self.assertRaises(ValueError):
                node.accept(*args)
            np.testing.assert_array_equal(node.history, before[0])
            np.testing.assert_array_equal(node.facts, before[1])
            self.assertEqual(node.requests(), before[2])
            self.assertEqual(node.suggest(), before[3])

        self.assertEqual(node.requests(), {(6, 3): 1, (3, 7): 1})
        self.assertEqual(node.suggest(), (3, 7))
        for args in ((6, 3, 1), (0, 0, 1), (-5, 7, 2), (3, 8, 1), (3., 7, 1),
                     (3, 7, -1), (3, 7, 8), (3, 7, True), (3, 7, np.bool_(False))):
            rejected(*args)
        node.accept(np.int32(3), np.int16(7), np.int64(0))
        self.assertEqual(node.suggest(), (6, 3))
        rejected(3, 7, 0)
        rejected(3, 7, 1)
        node.accept(6, 3, 4)
        self.assertIsNone(node.suggest())
        rejected(6, 3, 4)
        rejected(0, 0, 1)

    def test_oracle_prefix_at_each_acquisition(self):
        rng = np.random.default_rng(963)
        for n, steps in ((8, 64), (16, 5), (32, 1)):
            truth = rng.integers(n, size=(n, n))
            observed = np.where(rng.random(truth.shape) < .5, truth, -1)
            initial = rng.integers(n, size=(11, 2))
            dest = rng.integers(2, size=(len(initial), steps))
            value = np.where(rng.random(dest.shape) < .25, rng.integers(n, size=dest.shape), -1)
            commands = (initial, dest, value)
            target = oracle(truth, *commands)
            node = EvidenceReplay(observed, commands)
            for _ in range(np.count_nonzero(observed == -1)+1):
                # Independently truncate full oracle traces at the first unsupported read.
                expected = target.copy()
                requests = {}
                for row, ops in enumerate(value):
                    for step in np.flatnonzero(ops == -1):
                        d = dest[row, step]
                        cell = tuple(target[row, step, [d, 1-d]])
                        if observed[cell] == -1:
                            expected[row, step+1:] = -1
                            requests[cell] = requests.get(cell, 0)+1
                            break
                np.testing.assert_array_equal(node.history, expected)
                np.testing.assert_array_equal(node.facts, observed)
                self.assertEqual(node.requests(), requests)
                if not requests:
                    break
                cell = min(requests, key=lambda k: (-requests[k], k))
                self.assertEqual(node.suggest(), cell)
                node.accept(*cell, truth[cell])
                observed[cell] = truth[cell]
            self.assertIsNone(node.suggest())
            np.testing.assert_array_equal(node.history, target)

    def test_owned_inputs_and_read_only_views(self):
        facts = np.zeros((8, 8), dtype=np.int8)
        facts[0, 1] = -1
        commands = tuple(map(np.array, ([[0, 1]], [[0, 1]], [[-1, 7]])))
        node = EvidenceReplay(facts, commands)
        self.assertIsInstance(node.state_bytes(), int)
        self.assertGreaterEqual(node.state_bytes(), node.facts.nbytes+node.history.nbytes)
        for view in (node.facts, node.history):
            with self.assertRaises(ValueError):
                view.setflags(write=True)
        facts.fill(6)
        for command in commands:
            command.fill(0)
        node.requests().clear()
        self.assertEqual(node.requests(), {(0, 1): 1})
        node.accept(0, 1, 5)
        self.assertEqual(node.facts[1, 1], 0)
        np.testing.assert_array_equal(node.history[0], [[0, 1], [5, 1], [5, 7]])

    def test_malformed_tables_and_programs(self):
        table = np.zeros((8, 8), dtype=np.int64)
        args = ([[0, 1]], [[1]], [[-1]])
        for bad in (table[:4, :4], table[:, :7], table[:, :, None], table-2, table+8,
                    table.astype(float), table.astype(bool), table.astype(np.uint8)):
            with self.assertRaises(ValueError):
                EvidenceReplay(bad, args)
        for bad in (args[:2], (*args, 0), ([[0]], [[1]], [[-1]]), ([[0, 8]], [[1]], [[-1]]),
                    ([[0, -1]], [[1]], [[-1]]), ([[0, 1]], [[2]], [[-1]]),
                    ([[0, 1]], [[0]], [[8]]), ([[0, 1]], [[0]], [[-2]]),
                    ([[0, 1]], [[0]], [[1.]]), ([[0, 1]], [[0]], [[1, 1]]),
                    ([[0, 1]], [[]], [[]]), ([[0, 1]], [[0]*65], [[-1]*65]),
                    ([[0, 1]]*8193, [[0]]*8193, [[-1]]*8193)):
            with self.assertRaises(ValueError):
                EvidenceReplay(table, bad)
