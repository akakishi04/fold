"""Synthetic end-to-end controls for relation summaries."""
import unittest

import torch

from tools import formation_relation_development as run


class RelationTests(unittest.TestCase):
    def test_reuse_and_costs(self):
        sample = run.data.dataset((73,), False)
        holes = run.geometry(sample)
        self.assertTrue(torch.equal(holes, run.layout_from_records(sample.events, sample.queries)))
        for geometry in (None, holes):
            batch = run.recode(sample, geometry)
            for kind in ("fold", "dense", "shared", "local"):
                model, cost = run.build(kind)
                events, reads = batch.events[:2], batch.queries[:2]
                state = model.form(events)
                whole = model(events, reads)
                other = torch.cat([model.answer(state, q) for q in reads.split(8, dim=1)], 1)
                torch.testing.assert_close(whole, other)
                macs = []
                def count(module, args, out):
                    macs.append(out.numel()*module.in_features)
                handles = [m.register_forward_hook(count) for m in model.modules() if isinstance(m, torch.nn.Linear)]
                model(events, reads)
                for handle in handles:
                    handle.remove()
                self.assertEqual(sum(macs), 2*(cost["mac_form"]+cost["mac_answer"]))
                whole.sum().backward()
                self.assertEqual(model.reads.weight.grad[0].abs().sum().item(), 0)
                if model.pooled:
                    self.assertGreater(model.pairs.weight.grad.abs().sum().item(), 0)

    def test_permutation_and_stress(self):
        sample = run.data.dataset((73,), False)
        models = {a+"-0": run.build(a)[0] for a in run.ARMS}
        response = run.evaluate(models, sample, run.geometry(sample))
        self.assertEqual(len(response), 8)
        self.assertTrue(all(z["reverse_max"] < 1.e-4 for z in response.values()))
