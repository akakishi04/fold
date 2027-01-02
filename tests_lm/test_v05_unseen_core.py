"""Synthetic two-step relation features, independent of study inputs."""
import unittest

import torch
from torch import nn

from fold_lm.v05_benchmarks.unseen_core import CORES, WIDTH, Model, stats


class UnseenCoreTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(torch.random.fork_rng(devices=[]))
        torch.manual_seed(43)
        self.x = torch.randn(5, 2, 8)

    def test_binary_logits_and_gradient_flow(self):
        for core in CORES:
            with self.subTest(core=core):
                model = Model(core)
                features = self.x.clone().requires_grad_()
                scores = model(features)
                self.assertEqual(scores.shape, (5, 2))
                self.assertEqual(scores.dtype, torch.float32)
                self.assertEqual(model(features[:1]).shape, (1, 2))
                nn.functional.cross_entropy(scores, torch.arange(5) % 2).backward()
                for x in (features, *model.parameters()):
                    self.assertIsNotNone(x.grad)
                    self.assertTrue(torch.isfinite(x.grad).all())
                self.assertTrue((features.grad.abs().sum(dim=(0, 2)) > 0).all())

    def test_initialization_and_state_recurrence(self):
        common = None
        for core in ("fold", "dense", "shared"):
            torch.manual_seed(801)
            model = Model(core)
            interfaces = {k: v for k, v in model.state_dict().items() if not k.startswith("core.")}
            if common is None:
                common = interfaces
            self.assertEqual(set(common), set(interfaces))
            for name, p in interfaces.items():
                self.assertTrue(torch.equal(p, common[name]))
            state = torch.zeros(5, 1, WIDTH)
            for step in (0, 1):
                z = model.encoder(self.x[:, step]).unsqueeze(1)
                state = model.core(state, z, route_index=step)
            self.assertTrue(torch.equal(model(self.x), model.classifier(state[:, 0])))
        linear = Model("linear")
        self.assertTrue(torch.equal(linear(self.x), linear.classifier(self.x.reshape(5, 16))))

    def test_cost_matches_executed_projections(self):
        counts = {}
        for core in CORES:
            model = Model(core)
            costs = []

            def record(layer, args, output):
                costs.append(output.numel()*layer.in_features)

            for layer in model.modules():
                if isinstance(layer, nn.Linear):
                    layer.register_forward_hook(record)
            model(self.x)
            before = torch.get_rng_state()
            counts[core] = stats(model)
            self.assertTrue(torch.equal(before, torch.get_rng_state()))
            self.assertEqual(counts[core]["active_macs"]*len(self.x), sum(costs))
            self.assertEqual(counts[core]["params"], sum(x.numel() for x in model.parameters()))
        self.assertEqual(counts["fold"]["active_macs"], counts["dense"]["active_macs"])
        self.assertLess(abs(counts["fold"]["params"]-counts["shared"]["params"]), 24)
        self.assertEqual(counts["linear"], {"active_macs": 32, "params": 34})

    def test_rejects_malformed_batches_and_nonfinite_values(self):
        with self.assertRaises(ValueError):
            Model("unknown")
        with self.assertRaises(TypeError):
            stats(nn.Linear(16, 2))
        for core in ("fold", "linear"):
            model = Model(core)
            for x in (None, self.x.double(), self.x.long()):
                with self.assertRaises(TypeError):
                    model(x)
            for x in (self.x[:0], self.x[0], self.x[:, :1], self.x[:, :, :-1], self.x.to("meta"),
                      torch.full_like(self.x, float("inf")), torch.full_like(self.x, float("nan"))):
                with self.assertRaises(ValueError):
                    model(x)
            with torch.no_grad():
                next(model.classifier.parameters()).fill_(float("nan"))
            with self.assertRaises(ValueError):
                model(self.x)
