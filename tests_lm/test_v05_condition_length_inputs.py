"""Invented V5-B length coordinates only, with no model or study data."""
from dataclasses import replace
import unittest
from unittest.mock import patch

import torch

from fold_lm.v05.condition_task import HOLD, UPDATE, ConditionExamples
from fold_lm.v05_benchmarks import condition_length_inputs as data


class ConditionLengthInputTests(unittest.TestCase):
    def test_patterns_and_authoritative_history(self):
        for depth in (6, 18):
            for pattern in data.PATTERNS:
                cell = data._cell(41, depth, pattern)
                self.assertIsInstance(cell, ConditionExamples)
                self.assertEqual(cell.size, 256)
                for name, shape in (("initial_values", (256,)), ("operations", (256, depth)),
                                    ("candidates", (256, depth)), ("targets", (256, depth+1))):
                    tensor = getattr(cell, name)
                    self.assertEqual(tensor.shape, shape)
                    self.assertEqual(tensor.dtype, torch.int64)
                    self.assertEqual(tensor.device.type, "cpu")
                self.assertEqual(cell.initial_values.bincount().tolist(), [32]*8)
                for initial, ops, candidates, targets in zip(
                        cell.initial_values.tolist(), cell.operations.tolist(),
                        cell.candidates.tolist(), cell.targets.tolist(), strict=True):
                    self.assertLessEqual(set(ops), {HOLD, UPDATE})
                    updates = [j for j, op in enumerate(ops) if op == UPDATE]
                    if pattern == "mixed":
                        self.assertEqual(len(updates), depth//2)
                    else:
                        self.assertEqual(updates, {"hold": [], "early": [0], "late": [depth-1]}[pattern])
                    truth = [initial]
                    for op, candidate in zip(ops, candidates, strict=True):
                        self.assertIn(candidate, range(8))
                        self.assertNotEqual(candidate, truth[-1])
                        truth.append(candidate if op == UPDATE else truth[-1])
                    self.assertEqual(targets, truth)
                if pattern == "mixed":
                    self.assertGreater(len(cell.operations.unique(dim=0)), 1)

    def test_streams_are_coordinate_local(self):
        def cells(seed):
            return {(x.operations.shape[1], pattern): x for pattern, x in data.generate(seed)}

        with patch.multiple(data, SEEDS=(43, 44), DEPTHS=(6, 10), COUNT=32):
            before = torch.get_rng_state()
            first = cells(43)
            second = cells(44)
            self.assertEqual(list(first), [(d, p) for d in (6, 10) for p in ("hold", "early", "late", "mixed")])
            with patch.multiple(data, DEPTHS=(10, 6), PATTERNS=data.PATTERNS[::-1]):
                reordered = cells(43)
            self.assertTrue(torch.equal(before, torch.get_rng_state()))
            for key, cell in first.items():
                self.assertEqual(data.binding(cell), data.binding(reordered[key]))
                self.assertFalse(torch.equal(cell.candidates, second[key].candidates))
            self.assertEqual(len({tuple(x.initial_values.tolist()) for x in first.values()}), len(first))
            for invalid in (True, 43., 45):
                with self.assertRaises(ValueError):
                    next(data.generate(invalid))

    def test_binding_covers_names_shapes_and_all_values(self):
        x = data._cell(47, 4, "mixed")
        original = data.binding(x)
        self.assertRegex(original, r"^[0-9a-f]{64}$")
        for key in ("initial_values", "operations", "candidates", "targets"):
            tensor = getattr(x, key)
            changed = tensor.clone()
            changed[0] += 1
            self.assertNotEqual(original, data.binding(replace(x, **{key: changed})))
            self.assertNotEqual(original, data.binding(replace(x, **{key: tensor.unsqueeze(0)})))
        swapped = replace(x, operations=x.candidates, candidates=x.operations)
        self.assertNotEqual(original, data.binding(swapped))
        same = x.operations.T.contiguous().T
        self.assertEqual(original, data.binding(replace(x, operations=same)))
        with self.assertRaises(ValueError):
            data.binding(replace(x, operations=x.operations.float()))

    def test_duplicate_count_uses_complete_inputs(self):
        # Row 0 is drawn three times. Other rows change one input component each.
        initial = torch.tensor([0, 0, 0, 1, 0, 0])
        operations = torch.tensor([[0], [0], [0], [0], [1], [0]])
        candidates = torch.tensor([[2], [2], [2], [2], [2], [3]])
        targets = torch.stack((initial, torch.tensor([0, 0, 0, 1, 2, 0])), dim=1)
        x = ConditionExamples(initial, operations, candidates, targets)
        self.assertEqual(data.duplicate_count(x), 2)
        self.assertEqual(x.size, 6)
