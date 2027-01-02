"""Synthetic link tokens, mask checks and permutation behavior."""
from itertools import combinations
import unittest

import torch

from fold_lm.v05_benchmarks.formation_links import links


class FormationLinkTests(unittest.TestCase):
    def setUp(self):
        self.e = torch.tensor([[[i, i, i, 31-i, i % 2] for i in range(20)]])
        self.e[0, :4] = torch.tensor([[0, 1, 4, 7, 1], [0, 3, 7, 4, 0],
                                      [2, 1, 7, 4, 1], [2, 3, 4, 7, 1]])
        self.q = torch.tensor([[[5, 6, 4, 7], [2, 3, 4, 7], [2, 3, 10, 11]]])
        self.holes = torch.zeros((1, 32, 32), dtype=torch.bool)
        for records in (self.e, self.q):
            self.holes[0, records[0, :, 0], records[0, :, 1]] = True

    def test_manual_patterns(self):
        pairs, reads = links(self.e, self.q)
        self.assertEqual(pairs.shape, (1, 190))
        self.assertEqual(reads.shape, (1, 3, 20))
        self.assertEqual(pairs.dtype, torch.long)
        self.assertEqual(reads.dtype, torch.long)
        self.assertEqual(pairs[0, :4].tolist(), [4, 8, 38, 13])
        self.assertEqual(reads[0, 0, :4].tolist(), [25, 0, 0, 25])
        self.assertEqual(reads[0, 1, :4].tolist(), [25, 4, 3, 31])
        extended, richer = links(self.e, self.q, self.holes)
        self.assertEqual(extended[0, :4].tolist(), [52, 56, 86, 13])
        self.assertEqual(richer[0, 1, :4].tolist(), [57, 36, 35, 63])
        self.assertEqual(richer[0, 2, 0].item(), 33)
        # Just one of the two crosses is insufficient.
        self.holes[0, 5, 1] = True
        self.assertEqual(links(self.e, self.q, self.holes)[1][0, 0, 0].item(), 25)
        self.holes[0, 0, 6] = True
        self.assertEqual(links(self.e, self.q, self.holes)[1][0, 0, 0].item(), 57)

    def test_order_and_relabelling(self):
        pairs, reads = links(self.e, self.q, self.holes)
        e, q = self.e.clone(), self.q.clone()
        for records in (e, q):
            records[..., 0] = 31-records[..., 0]
            records[..., 1] = (records[..., 1]+5) % 32
            records[..., 2:4] = (records[..., 2:4]+11) % 32
        mask = self.holes.flip(1).roll(5, 2)
        p, r = links(torch.cat((self.e, e.flip(1))), torch.cat((self.q, q.flip(1))),
                     torch.cat((self.holes, mask)))
        index = list(combinations(range(20), 2))
        reversed_pairs = [index.index((19-j, 19-i)) for i, j in index]
        self.assertTrue(torch.equal(p[0], pairs[0]))
        self.assertTrue(torch.equal(p[1], pairs[0, reversed_pairs]))
        self.assertTrue(torch.equal(r[0], reads[0]))
        self.assertTrue(torch.equal(r[1], reads[0].flip((0, 1))))
        self.assertTrue(torch.equal(links(self.e, self.q[:, 2:], self.holes)[1], reads[:, 2:]))
        self.assertEqual(links(self.e, self.q[:, :1].expand(1, 44, 4))[1].shape, (1, 44, 20))

    def test_invalid_arguments(self):
        e, q, h = self.e, self.q, self.holes
        for args in ((e.int(), q), (e, q.float()), (e, q, h.long()), (e, q, h[:, :31]),
                     (e, q, ~h), (e[:, :-1], q), (e, q[:, :0]), (e, q.repeat(1, 15, 1)),
                     (e, q.expand(2, 3, 4)), (e[:0], q[:0]), (e, q-4), (e, q+32)):
            with self.assertRaises(ValueError):
                links(*args)
        for flag in (-1, 2):
            e[0, 0, 4] = flag
            with self.assertRaises(ValueError):
                links(e, q)
