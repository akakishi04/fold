import unittest

import torch

from fold_lm.v05_benchmarks.stream_model import CORES, Predictor


class StreamModel(unittest.TestCase):
    def test_online_prefix_and_nonmutation(self):
        answers = torch.tensor([[0, 1, 1, 0], [1, 0, 0, 1]])
        for kind in CORES:
            torch.manual_seed(57)
            model = Predictor(kind)
            state = model.initial(2)
            torch.testing.assert_close(state, torch.zeros(2, 1, 12, dtype=torch.float32))
            logits = model(answers)
            self.assertEqual(logits.shape, (2, 4))
            for j in range(4):
                old = state.clone()
                next_state = model.update(state, answers[:, j])
                torch.testing.assert_close(old, state)
                state = next_state
                torch.testing.assert_close(model.predict(state), logits[:, j])
            flipped = answers.clone()
            flipped[:, 2:] = 1-flipped[:, 2:]
            torch.testing.assert_close(model(flipped)[:, :2], logits[:, :2])
            torch.testing.assert_close(model(answers[:1, :1]), logits[:1, :1])

    def test_gradients_and_paired_interfaces(self):
        interfaces = []
        for kind in CORES:
            torch.manual_seed(42)
            model = Predictor(kind)
            interfaces.append([p.detach().clone() for name, p in model.named_parameters()
                               if not name.startswith("core.")])
            model(torch.tensor([[1, 0, 1], [0, 0, 0]]))[:, -1].sum().backward()
            for p in model.parameters():
                self.assertIsNotNone(p.grad)
                self.assertTrue(torch.isfinite(p.grad).all())
            self.assertTrue((model.embedding.weight.grad.abs().sum(1) > 0).all())
            self.assertGreater(sum(p.grad.abs().sum().item() for p in model.core.parameters()), 0)
        for pair in interfaces[1:]:
            for a, b in zip(interfaces[0], pair, strict=True):
                self.assertTrue(torch.equal(a, b))

    def test_active_linear_costs(self):
        for kind in CORES:
            model = Predictor(kind)
            costs = model.costs()
            self.assertEqual(costs["params"], sum(p.numel() for p in model.parameters()))
            calls = []

            def count(layer, args, output):
                calls.append(layer.in_features*output.numel())

            hooks = [m.register_forward_hook(count) for m in model.modules() if isinstance(m, torch.nn.Linear)]
            try:
                state = model.update(model.initial(3), torch.tensor([1, 0, 1]))
                self.assertEqual(sum(calls), 3*costs["mac_update"])
                calls.clear()
                model.predict(state)
                self.assertEqual(sum(calls), 3*costs["mac_predict"])
            finally:
                for h in hooks:
                    h.remove()

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            Predictor("unknown")
        model = Predictor("fold")
        for n in (False, 0, -1):
            with self.assertRaises(ValueError):
                model.initial(n)
        for x in (torch.tensor([0]), torch.tensor([[2]]), torch.tensor([[-1]]),
                  torch.empty((1, 0), dtype=torch.long), torch.tensor([[0.]])):
            with self.assertRaises((ValueError, TypeError)):
                model(x)
        for x in (torch.tensor([0, 1]), torch.tensor([[0]]), torch.tensor([2]), torch.tensor([True])):
            with self.assertRaises((ValueError, TypeError)):
                model.update(model.initial(1), x)
        for x in (torch.zeros(1, 2, 12), torch.zeros(1, 12), model.initial(1).double(),
                  torch.zeros(0, 1, 12), model.initial(1)+float("inf")):
            with self.assertRaises((ValueError, TypeError)):
                model.predict(x)
        with torch.no_grad():
            model.classifier[-1].bias.fill_(float("nan"))
        with self.assertRaises(ValueError):
            model.predict(model.initial(1))
