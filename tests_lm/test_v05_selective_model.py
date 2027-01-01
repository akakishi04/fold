"""Synthetic V5-B checks for explicitly addressed state transitions."""
import unittest

import torch

from fold_lm.v05_benchmarks.selective_model import Model


CORES = ("fold", "dense", "shared")
MODES = ("selective", "clear", "wipe", "recode")
HOLD, SET, SUB = range(3)


class SelectiveModelTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(torch.set_rng_state, torch.get_rng_state())
        torch.manual_seed(57)
        self.initial = torch.tensor([[2, 6], [5, 3], [1, 1], [0, 7]])
        self.ops = torch.tensor([[HOLD, SET, SUB, SET], [SET, HOLD, SUB, SUB],
                                 [SUB, SET, SET, HOLD], [SUB, HOLD, SUB, SET]])
        self.dest = torch.tensor([[0, 1, 0, 1], [1, 0, 1, 1], [0, 0, 1, 1], [1, 0, 0, 0]])
        self.values = torch.tensor([[2, 3, 0, 4], [0, 1, 4, 7], [6, 3, 5, 2], [3, 1, 6, 3]])
        self.fields = (self.ops, self.dest, self.values)

    @torch.no_grad()
    def test_causal_prefix_slot_symmetry_and_distractors(self):
        for core in CORES:
            model = Model(core).eval()
            for mode in MODES:
                with self.subTest(core=core, mode=mode):
                    out = model(self.initial, *self.fields, mode=mode)
                    self.assertEqual(out.shape, (4, 5, 2, 8))
                    self.assertTrue(torch.isfinite(out).all())
                    prefix = model(self.initial, *(a[:, :2] for a in self.fields), mode=mode)
                    torch.testing.assert_close(out[:, :3], prefix, rtol=0, atol=0)
                    swapped = model(self.initial.flip(1), self.ops, 1-self.dest, self.values, mode=mode)
                    torch.testing.assert_close(swapped, out.flip(2))
                    values = torch.where(self.ops == SET, self.values, (self.values+1) % 8)
                    dest = torch.where(self.ops == HOLD, 1-self.dest, self.dest)
                    perturbed = model(self.initial, self.ops, dest, values, mode=mode)
                    torch.testing.assert_close(out, perturbed, rtol=0, atol=0)

    @torch.no_grad()
    def test_only_requested_slot_changes(self):
        for core in CORES:
            model = Model(core).eval()
            for mode in ("selective", "clear"):
                with self.subTest(core=core, mode=mode):
                    out = model(self.initial, *self.fields, mode=mode)
                    held = (self.ops == HOLD)[..., None] | (self.dest[..., None] != torch.arange(2))
                    torch.testing.assert_close(out[:, :-1][held], out[:, 1:][held], rtol=0, atol=0)
                    # Change both starting values. A fresh SET must erase the
                    # old destination and ignore the other slot.
                    changed = model((self.initial+1) % 8, *self.fields, mode=mode)
                    is_set = (self.ops == SET)[..., None] & ~held
                    torch.testing.assert_close(out[:, 1:][is_set], changed[:, 1:][is_set], rtol=0, atol=0)

    @torch.no_grad()
    def test_clear_removes_one_operand_and_wipe_removes_both(self):
        op = torch.full((4, 1), SUB)
        dest = self.dest[:, :1]
        values = self.values[:, :1]
        row = torch.arange(4)
        for core in CORES:
            model = Model(core).eval()
            for mode in MODES:
                with self.subTest(core=core, mode=mode):
                    out = model(self.initial, op, dest, values, mode=mode)
                    for is_target in (False, True):
                        x = self.initial.clone()
                        which = dest[:, 0] if is_target else 1-dest[:, 0]
                        x[row, which] = (x[row, which]+1) % 8
                        perturbed = model(x, op, dest, values, mode=mode)
                        changed = perturbed[row, 1, dest[:, 0]] - out[row, 1, dest[:, 0]]
                        if mode == "wipe":
                            torch.testing.assert_close(out[:, 1], perturbed[:, 1], rtol=0, atol=0)
                        elif mode == "clear" and is_target:
                            self.assertEqual(torch.count_nonzero(changed).item(), 0)
                        else:
                            self.assertGreater(changed.abs().max().item(), 0.)

    @torch.no_grad()
    def test_recode_uses_prediction_after_scoring_the_current_step(self):
        ops = torch.tensor([[SET, SUB], [SET, SUB], [SUB, SUB], [SUB, SUB]])
        dest = torch.tensor([[0, 0], [1, 0], [1, 1], [0, 1]])
        values = self.values[:, :2]
        row = torch.arange(4)
        for core in CORES:
            with self.subTest(core=core):
                model = Model(core).eval()
                raw = model(self.initial, ops, dest, values)
                out = model(self.initial, ops, dest, values, mode="recode")
                torch.testing.assert_close(out[:, :2], raw[:, :2], rtol=0, atol=0)
                # Restart after replacing only the written symbol with the
                # prediction. Exercise its use in both roles on the next SUB.
                restored = self.initial.clone()
                restored[row, dest[:, 0]] = raw[row, 1, dest[:, 0]].argmax(dim=1)
                check = model(restored, ops[:, 1:], dest[:, 1:], values[:, 1:])
                torch.testing.assert_close(out[row, 2, dest[:, 1]], check[row, 1, dest[:, 1]])
                self.assertFalse(torch.equal(out[row, 2, dest[:, 1]], raw[row, 2, dest[:, 1]]))

    def test_selective_sub_gradients_and_set_independence(self):
        x = torch.tensor([[0, 1]])
        dest = torch.tensor([[0]])
        value = torch.tensor([[2]])
        for core in CORES:
            model = Model(core)
            for operation, expected in ((HOLD, (True, False)), (SET, (False, False)), (SUB, (True, True))):
                with self.subTest(core=core, operation=operation):
                    model.zero_grad(set_to_none=True)
                    out = model(x, torch.tensor([[operation]]), dest, value)
                    out[0, 1, 0, 0].backward()
                    for param in model.parameters():
                        if param.grad is not None:
                            self.assertTrue(torch.isfinite(param.grad).all())
                    grad = model.state_embedding.weight.grad
                    self.assertEqual(tuple(bool(g.abs().sum()) for g in grad[:2]), expected)

    @torch.no_grad()
    def test_input_bounds(self):
        with self.assertRaises((TypeError, ValueError)):
            Model("unknown")
        model = Model("fold").eval()
        with self.assertRaises((TypeError, ValueError)):
            model(self.initial, *self.fields, mode="unknown")
        for n in (0, 64, 65):
            args = [torch.zeros((4, n), dtype=torch.long) for _ in range(3)]
            if n == 64:
                out = model(self.initial, *args)
                torch.testing.assert_close(out, out[:, :1].expand_as(out))
            else:
                with self.assertRaises((TypeError, ValueError)):
                    model(self.initial, *args)
        for i, limit in enumerate((8, 3, 2, 8)):
            args = [self.initial, *self.fields]
            for bad in (args[i].float(), args[i][:, :-1], args[i]-8, args[i]+limit):
                with self.assertRaises((TypeError, ValueError)):
                    model(*args[:i], bad, *args[i+1:])
