import unittest

import numpy as np
import torch

from tools import formation_swap as run


class InterventionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.split = run.data.dataset((73,), False)

    def test_donor_is_a_different_table_and_a_permutation(self):
        same, other = run.donors(self.split)
        indices = torch.arange(len(same))
        for ix in (same, other):
            self.assertTrue(torch.equal(ix.sort().values, indices))
        for i, row in enumerate(self.split.rows):
            if row["kind"] not in run.NORMAL:
                self.assertEqual(int(same[i]), i)
                self.assertEqual(int(other[i]), i)
                continue
            a, b = self.split.rows[same[i]], self.split.rows[other[i]]
            self.assertNotEqual(a["table"], row["table"])
            self.assertEqual(b["table"], a["table"])
            self.assertEqual(a["kind"], row["kind"])
            self.assertNotEqual(b["kind"], row["kind"])

    @torch.inference_mode()
    def test_preserve_reads_and_replace_only_the_summary(self):
        batch = run.rel.recode(self.split, run.rel.geometry(self.split))
        model = run.rel.build("grid-fold")[0].eval()
        predictions = run.predict({"grid-1": (model, "grid")}, self.split)
        expected = run.bank.validate(model(batch.events, batch.queries))
        self.assertTrue(np.array_equal(predictions["grid-1"], expected))
        pooled = model.form(batch.events)
        for group, index in zip(("same", "other"), run.donors(self.split), strict=True):
            values = model.answer(pooled[index], batch.queries)
            self.assertTrue(np.array_equal(predictions[group+"-grid-1"], run.bank.validate(values)))

    def test_invalid_timing_record(self):
        entry = dict(pack=1, form=0, answer=1)
        timing = dict(timings=[dict(arms={"pair-2": [entry, entry]})])
        with self.assertRaises(ValueError):
            run.normalized(timing)
