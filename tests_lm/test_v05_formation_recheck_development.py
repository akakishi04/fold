import unittest

from tools import formation_recheck_development as run


class CommonSet(unittest.TestCase):
    def test_probes_are_not_scored(self):
        _, rows = run.study((61,))
        run.normalized(rows)
        for r in rows:
            self.assertEqual(r["total"], 16-len(set(r["selected"])))
            for a, s in r["scores"].items():
                self.assertEqual(s["right"]-r["scores"]["fixed"]["right"], s["recovered"]-s["damaged"])
                if not r["eligible"]:
                    self.assertEqual(s["right"], r["scores"]["fixed"]["right"])
            if r["kind"] == "twin":
                self.assertEqual(r["scores"]["target-all"]["right"], r["total"])
            if r["kind"] == "symbol":
                self.assertEqual(r["scores"]["target-all"]["right"], r["scores"]["keep"]["right"])
