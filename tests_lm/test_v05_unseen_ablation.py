"""Synthetic checks for feature removal and the small nonlinear control."""
import unittest

import torch

from tools.unseen_ablation import mask, build


class AblationTests(unittest.TestCase):
    def test_mask(self):
        x = torch.arange(48, dtype=torch.float32).reshape(3, 2, 8)
        saved = x.clone()
        query, context = mask(x, "query"), mask(x, "context")
        self.assertTrue(torch.equal(query+context, mask(x, "full")))
        self.assertEqual(torch.count_nonzero(context[:, 0]).item(), 0)
        self.assertEqual(torch.count_nonzero(query[:, 1]).item(), 0)
        self.assertTrue(torch.equal(saved, x))
        with self.assertRaises(ValueError):
            mask(x, "unknown")

    def test_tiny_gradients(self):
        model, metadata = build("tiny")
        x = torch.randn(12, 2, 8, requires_grad=True)
        output = model(mask(x, "query"))
        self.assertEqual(tuple(output.shape), (12, 2))
        self.assertEqual(metadata, {"params": 306, "active_macs": 288})
        output.sum().backward()
        self.assertEqual(torch.count_nonzero(x.grad[:, 1]).item(), 0)
        self.assertGreater(torch.count_nonzero(x.grad[:, 0]).item(), 0)
