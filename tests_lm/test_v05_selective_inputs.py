"""Synthetic coordinates and a scalar two-register reference."""
from dataclasses import replace
from itertools import product
import unittest
from unittest.mock import patch

import torch

from fold_lm.v05_benchmarks import selective_inputs as s


def rows(data):
    return torch.cat((data.initial, data.ops, data.dest, data.values), dim=1)


def scalar(initial, ops, dest, values):
    state = initial[:]
    history = [state[:]]
    for op, slot, value in zip(ops, dest, values, strict=True):
        if op == 1:
            state[slot] = value
        if op == 2:
            state[slot] = (state[slot]-state[1-slot]) % 8
        history.append(state[:])
    return history


class SelectiveInputTests(unittest.TestCase):
    def test_sub_reads_both_old_slots_and_ignores_payload(self):
        initial = torch.tensor([[3, 7]])
        ops = torch.tensor([[2, 2, 1, 0]])
        dest = torch.tensor([[0, 1, 0, 0]])
        values = torch.tensor([[5, 0, 6, 4]])
        truth = s.oracle(initial, ops, dest, values)
        self.assertEqual(truth.tolist(), [[[3, 7], [4, 7], [4, 3], [6, 3], [6, 3]]])
        values[ops != 1] = 7
        self.assertTrue(torch.equal(truth, s.oracle(initial, ops, dest, values)))
        self.assertEqual(initial.tolist(), [[3, 7]])

    def test_shape_and_range_checks(self):
        args = (torch.tensor([[2, 0]]),) + (torch.zeros((1, 3), dtype=torch.long),)*3
        for i, limit in enumerate((8, 3, 2, 8)):
            a = args[i]
            for bad in (a.float(), a.bool(), a[:, :-1], a[0], a+limit, a-9, a[:0]):
                with self.assertRaises(ValueError):
                    s.oracle(*args[:i], bad, *args[i+1:])
        for invalid in (0, True, 41.5, "43"):
            with self.assertRaises(ValueError):
                s.training(invalid)
            with self.assertRaises(ValueError):
                next(s.generate(invalid))

    def test_training_globally_disjoint_and_reproducible(self):
        before = torch.get_rng_state()
        seen = set()
        with patch.object(s, "SEEDS", (41, 42, 43)):
            short_first = s.training(43)
            for seed in s.SEEDS:
                for i, data in enumerate(s.training(seed)):
                    self.assertEqual(data.size, (4096, 1024)[i])
                    self.assertEqual(data.targets.shape, (data.size, 5, 2))
                    codes = set(map(tuple, rows(data).tolist()))
                    self.assertEqual(len(codes), data.size)
                    self.assertFalse(seen.intersection(codes))
                    seen.update(codes)
                    for row in range(30):
                        args = (x[row].tolist() for x in (data.initial, data.ops, data.dest, data.values))
                        self.assertEqual(scalar(*args), data.targets[row].tolist())
                    if seed == 43:
                        self.assertEqual(s.binding(data), s.binding(short_first[i]))
        self.assertTrue(torch.equal(before, torch.get_rng_state()))

    def test_matched_starts_and_operation_counts(self):
        with patch.multiple(s, SEEDS=(45,), DEPTHS=(8, 16)):
            cells = list(s.generate(45))
        self.assertEqual(len(cells), 8)
        starts = torch.tensor(list(product(range(8), repeat=2)))
        for idx, (pattern, x) in enumerate(cells):
            depth = (8, 16)[idx // 4]
            self.assertEqual(pattern, s.PATTERNS[idx % 4])
            self.assertEqual(x.size, 512)
            self.assertTrue(torch.equal(x.initial, starts.repeat(8, 1)))
            for a in (x.ops, x.dest, x.values):
                self.assertEqual(a.shape, (512, depth))
                self.assertTrue(torch.equal(a, a[::64].repeat_interleave(64, dim=0)))
            self.assertEqual(len(rows(x)[::64].unique(dim=0)), 8)
            for commands in x.ops[::64]:
                expected = {"write": [depth//2, depth//2, 0], "chain": [0, 0, depth],
                            "mixed": [depth//4, depth//4, depth//2], "delay": [depth-1, 0, 1]}
                self.assertEqual(commands.bincount(minlength=3).tolist(), expected[pattern])
                if pattern == "delay":
                    self.assertEqual(commands[0].item(), 2)
            for i in range(0, x.size, 11):
                args = (a[i].tolist() for a in (x.initial, x.ops, x.dest, x.values))
                self.assertEqual(scalar(*args), x.targets[i].tolist())

    def test_binding_has_all_fields_and_shapes(self):
        x = s._cell(47, 8, "mixed")
        digest = s.binding(x)
        self.assertRegex(digest, r"^[0-9a-f]{64}$")
        for key in ("initial", "ops", "dest", "values", "targets"):
            a = getattr(x, key)
            for changed in (a+1, a.unsqueeze(0)):
                self.assertNotEqual(digest, s.binding(replace(x, **{key: changed})))
            with self.assertRaises(ValueError):
                s.binding(replace(x, **{key: a.float()}))
