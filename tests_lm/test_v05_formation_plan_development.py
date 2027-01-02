import unittest

from tools import formation_plan_development as run


class PlanScoring(unittest.TestCase):
    def test_paired_targets_and_accounting(self):
        arms = {"grid-0": (run.rel.build("grid-fold")[0].eval(), "grid"),
                "hand-0": (run.rel.build("hand")[0].eval(), "hand")}
        tables, rows, times = run.study((61,), arms, set())
        self.assertEqual(len(times), len(tables))
        for i in range(len(times)):
            original, coverage, repeat = [r for r in rows if r["table"] == i and r["kind"] == "symbol"]
            self.assertGreaterEqual(coverage["covered"], original["covered"])
            self.assertGreaterEqual(repeat["repeated"], original["repeated"])
            self.assertEqual(original["coords"], repeat["coords"])
            self.assertEqual(original["labels"], coverage["labels"])
        for r in rows:
            for s in r["scores"].values():
                self.assertEqual(s["total"], 16)
                self.assertEqual(s["right"], 16-(r["labels"] ^ s["choices"]).bit_count())
                self.assertEqual(s["right"]-r["scores"]["fixed"]["right"], s["recovered"]-s["damaged"])

    def test_seen_layout_is_rejected(self):
        for repeat, family, initial, _, _ in run.data.data.generate(61):
            if family == run.data.prior.HOLDOUT:
                with self.assertRaisesRegex(ValueError, "reused layout"):
                    run.study((61,), {}, {run.binding(initial)})
                break
        else:
            self.fail("missing held-out family")
