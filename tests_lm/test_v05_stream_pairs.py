import unittest
from types import SimpleNamespace

import numpy as np

from tools import stream_pairs as run


def case(proposals=2):
    view = SimpleNamespace(bits=(np.arange(16) < proposals).astype(np.int64),
                           order=np.arange(16), coords=np.stack(np.unravel_index(np.arange(16), (4, 4)), 1),
                           symbols=np.zeros(16, dtype=np.int64))
    labels = dict(drop1=view.bits.copy(), drop3=np.zeros_like(view.bits))
    return SimpleNamespace(v=view, labels=labels, truths={k: x.reshape(4, 4) for k, x in labels.items()})


class StreamPairTests(unittest.TestCase):
    def test_pairing_uses_only_public_candidates(self):
        cases = [SimpleNamespace(v=case(n).v) for n in [1, 0, 2, 3, 4, 2, 3, 4]]
        ids, summary = run.arrange(cases, streams=1)
        self.assertEqual(ids.tolist(), [[[0, 2], [3, 4], [5, 6]]])
        self.assertEqual([summary[k] for k in ("eligible", "excluded", "used", "tail")], [7, 1, 6, 1])
        with self.assertRaises(ValueError):
            run.arrange(cases, streams=2)

    def test_no_same_pair_response_or_local_spillover(self):
        pairs = [(case(), case())]*6
        kinds = (["drop3"]*6, ["drop1"]*6)
        def flags(name, tag):
            result = run.simulate(pairs, kinds, [99]*6, run.ARMS[name])
            return [x[0] for x in result[tag]["trace"]]
        self.assertEqual(flags("global0", "A"), [1]*3+[0]*3)
        self.assertEqual(flags("global0", "B"), [1]*3+[0]*3)
        self.assertEqual(flags("local0", "A"), [1]*3+[0]*3)
        self.assertEqual(flags("local0", "B"), [1]*6)

    def test_hidden_change_does_not_reach_unobserved_memory(self):
        cases = [case()]*18
        rows = run.evaluate(cases, run.arrange(cases, streams=1)[0])
        self.assertEqual(len(rows), 4)
        for row in rows:
            for name, output in row["results"].items():
                self.assertEqual(output["checked"], 0 if name in ("fixed", "static") else 9)
        stable, changed = [next(r["results"]["local0"] for r in rows if r["scenario"] == s)
                           for s in ("stable", "change_b")]
        for tag in ("A", "B"):
            self.assertEqual(stable[tag]["trace"], changed[tag]["trace"])
        self.assertTrue(changed["B"]["delays"][0]["missed"])
        self.assertEqual(stable["net"]-changed["net"], 12)

    def test_rates_and_probe_cost(self):
        pairs = [(case(n), case()) for n in (1, 2, 3)]
        kinds = (["drop1", "drop3", "drop3"], ["drop1"]*3)
        r = run.simulate(pairs, kinds, [24, 25, 99], run.ARMS["local25"])
        self.assertEqual((r["A"]["checked"], r["B"]["checked"]), (2, 1))
        a = r["A"]
        self.assertEqual((a["proposals"], a["true_proposals"], a["table_rate_sum"]), (6, 1, 1.))
        self.assertEqual(r["net"], 1-3+5-3*.25)
        self.assertEqual(r["B"]["direct"], 1)
