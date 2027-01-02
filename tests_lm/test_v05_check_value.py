import unittest

import numpy as np

from fold_lm.v05_benchmarks import unseen_symbol
from tools import check_value_development as run


class CheckValue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train = run.data.dataset((61,), True)[1]
        cls.dev = run.data.dataset((71,), False)[1]

    def test_visible_only(self):
        for repeat, family, observed, base, blocks in run.data.data.data.generate(61):
            prior, _ = run.data.logic.infer(observed)
            layout = run.data.Layout(observed, prior)
            for kind, truth in run.data.worlds(61, repeat, family, base, blocks, True):
                facts = run.data.data.disclose(observed, truth, run.data.data.data.plan(blocks), 20)
                v = run.policy.view(layout, facts, np.arange(16))
                reference = unseen_symbol.propose(layout, facts)[0]
                for arm, flags in (("linked", v.bits), ("guarded", v.guarded)):
                    np.testing.assert_array_equal(reference[arm][tuple(v.coords.T)] != v.symbols, flags)
            break

    def test_no_stress_training_or_duplicate_tables(self):
        with self.assertRaises(ValueError):
            run.data.training_arrays(self.dev)
        with self.assertRaises(ValueError):
            run.data.dataset((71, 71), False)

    def test_passive_teacher_and_conditional(self):
        for s in self.train[:40]:
            target = run.data.teacher(s.v, s.labels)
            for i in np.flatnonzero(s.v.bits):
                for scope in range(2):
                    for mode in range(2):
                        a = int(1+i+16*scope)*(-1 if mode else 1)
                        rec = run.metrics(s.v, s.v.bits, a, s.labels)
                        self.assertEqual(target[mode, i, scope], rec[2]-rec[3])
                        self.assertEqual(rec[4], int(mode == 0 and s.labels[i] == 0))

    def test_decision_equivalence_and_counterfactuals(self):
        raw, target = run.data.training_arrays(self.train)
        estimates, _ = run.learn.predict({}, raw, target, self.dev)
        rows = run.evaluate(self.dev, estimates)
        self.assertEqual(len(rows), len(self.dev))
        for i, s in enumerate(self.dev):
            for base in ("linked", "guarded"):
                a, b = run.policy.select(s.v, estimates["table"][i], run.COST, base)
                scores = rows[i][base]["scores"]
                self.assertEqual(a-b, scores["joint-table"][0])
                self.assertEqual(scores["place-table"][0] > 0, scores["check-table"][0] > 0)
                self.assertEqual(scores["blind-table"][0], -scores["check-table"][0])
                if not rows[i][base]["eligible"]:
                    self.assertEqual(a+b, 0)

    def test_passive_never_receives_an_answer(self):
        s = next(s for s in self.train if s.v.bits.any())
        j = int(np.flatnonzero(s.v.bits)[0])
        with self.assertRaises(ValueError):
            run.deploy(s.v, s.v.bits, -j-1, 0)
        with self.assertRaises(ValueError):
            run.deploy(s.v, s.v.bits, 0, 1)
