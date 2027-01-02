"""Independent branch and stale-address tests on synthetic inputs."""
import unittest
import numpy as np

from fold_lm.v05_benchmarks.revision_replay import Replay
from tools.revision_scores import oracle


class ReplayTests(unittest.TestCase):
    def test_changed_path_and_later_new_read(self):
        t = np.add.outer(np.arange(8), np.arange(8)) % 8
        args = ([[1, 3]], [[0, 1, 0, 1, 1]], [[-1, -1, 2, 3, -1]])
        replay = Replay(t, *args, local=True)
        t[1, 3] = 5
        self.assertEqual(replay.replace(t), (2, 5))
        np.testing.assert_array_equal(replay.history, oracle(t, *args))
        t[3, 5] = 1
        self.assertEqual(replay.replace(t), (1, 5))
        np.testing.assert_array_equal(replay.history, oracle(t, *args))
        self.assertEqual(replay.replace(t), (0, 0))

    def test_partial_full_agreement_under_revision(self):
        rng = np.random.default_rng(731)
        for n in (8, 16, 32):
            for depth in (1, 16, 64):
                t = rng.integers(n, size=(n, n))
                ops = rng.integers(2, size=(119, depth))
                commands = np.where(rng.random(ops.shape) < .2, rng.integers(n, size=ops.shape), -1)
                args = (rng.integers(n, size=(len(ops), 2)), ops, commands)
                full = Replay(t, *args)
                local = Replay(t, *args, local=True)
                self.assertEqual(sum(a.nbytes for a in local.arrays())-sum(
                    a.nbytes for a in full.arrays()), 2*ops.size)
                for count in (1, 4, 10, 50, 1, 5):
                    mask = rng.integers(0, n, size=(2, count))
                    t[tuple(mask)] = rng.integers(-1, n, size=count)
                    reads = full.replace(t)[0]
                    cost, _ = local.replace(t)
                    self.assertLessEqual(cost, reads)
                    np.testing.assert_array_equal(local.history, full.history)
                    np.testing.assert_array_equal(oracle(t, *args), full.history)
                    np.testing.assert_array_equal(local.arrays()[-1], Replay(t, *args, local=True).arrays()[-1])

    def test_no_alias_and_invalid_replacement(self):
        t = np.zeros((8, 8), dtype=np.int64)
        args = ([[1, 2]], [[0, 0]], [[-1, -1]])
        node = Replay(t, *args, local=True)
        saved = node.history.copy()
        with self.assertRaises(ValueError):
            node.history[0, 0, 1] = 7
        t[:] = 8
        with self.assertRaises(ValueError):
            node.replace(t)
        with self.assertRaises(ValueError):
            node.replace(t[:1])
        np.testing.assert_array_equal(node.history, saved)
        with self.assertRaises(ValueError):
            Replay(t, *args)
