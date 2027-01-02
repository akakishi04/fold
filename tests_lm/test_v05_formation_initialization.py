import unittest

import torch

from tools import formation_initialization as run


class InitializationTests(unittest.TestCase):
    def test_only_embeddings_change_at_initialization(self):
        for arm in run.ARMS:
            target, _, suffix = arm.rpartition("-")
            if suffix not in run.SCALE:
                continue
            torch.manual_seed(52)
            reference, costs = run.rel.build(target)
            rng = torch.random.get_rng_state()
            torch.manual_seed(52)
            model, changed = run.build(arm)
            self.assertEqual(costs, changed)
            self.assertTrue(torch.equal(rng, torch.random.get_rng_state()))
            p, r = run.SCALE[suffix]
            for name, weight in reference.state_dict().items():
                scale = {"pairs.weight": p, "reads.weight": r}.get(name, 1.)
                self.assertTrue(torch.equal(weight * scale, model.state_dict()[name]), name)

    def test_both_paths_can_start_learning_at_zero(self):
        torch.manual_seed(31)
        model, _ = run.build("grid-fold-zero")
        pairs = torch.randint(1, 96, (2, 190))
        reads = torch.randint(1, 64, (2, 44, 20))
        z = model(pairs, reads)
        torch.testing.assert_close(z, z[:1, :1].expand_as(z))
        torch.nn.functional.cross_entropy(z.flatten(0, 1), torch.arange(88) % 2).backward()
        for embedding in (model.pairs, model.reads):
            self.assertGreater(float(embedding.weight.grad.abs().sum()), 0)
            self.assertFalse(embedding.weight.grad[0].any())
