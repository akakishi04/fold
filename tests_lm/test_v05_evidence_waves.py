"""Known packets including shared addresses and a newly discovered dependency."""
import unittest

import numpy as np

from tools.evidence_waves import group


class WaveTests(unittest.TestCase):
    def test_packet_membership_and_wait(self):
        table = np.zeros((8, 8), dtype=int)
        table[1, 0] = 3
        table[2, 0] = 3
        table[3, 0] = 7
        obs = table.copy()
        obs[1:5, 0] = -1
        commands = np.array([[1, 0], [2, 0], [1, 0]]), np.zeros((3, 2), int), -np.ones((3, 2), int)
        facts, history, packets = group(obs, commands, lambda cells: [table[p] for p in cells])
        self.assertEqual(packets, [[(1, 0), (2, 0)], [(3, 0)]])
        self.assertEqual(facts[4, 0], -1)
        self.assertEqual(obs[1, 0], -1)
        self.assertTrue((history[:, -1, 0] == 7).all())
        self.assertEqual(group(facts, commands, lambda _: self.fail())[2], [])
        for bad in ([1], [-1, 3], [False, True], [4.5, 0], [1, 8]):
            with self.assertRaises(ValueError):
                group(obs, commands, lambda _: bad)
