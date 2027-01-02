"""Small scalar replay independent of the batched history scorer."""
import unittest

import numpy as np

from fold_lm.v05_benchmarks.unseen_scope import Layout
from tools import unseen_rollout
from tools.check_histories import replay
from tools.revision_development import binding


def trace(table, commands):
    start, dest, values = commands
    history = []
    for pair, slots, args in zip(start, dest, values, strict=True):
        state = pair.tolist()
        path = [state.copy()]
        for d, value in zip(slots, args, strict=True):
            state[d] = table[state[d], state[1-d]] if value < 0 else value
            path.append(state.copy())
        history.append(path)
    return np.array(history, dtype=np.int64)


class HistoryTests(unittest.TestCase):
    def setUp(self):
        i, j = np.indices((32, 32))
        self.prior = (i-j) % 32
        observed = np.where((i-j) % 16 == 0, -1, self.prior)
        self.layout = Layout(observed, self.prior)
        # Repeated agreement on changing 0 and keeping 16 makes every other
        # pending cell predict 16. Empty blocks are interleaved.
        self.truth = np.where(observed < 0, 16, self.prior)
        self.facts = observed.copy()
        for k, block in enumerate(self.layout.coords):
            for r, c in block[:(3, 0, 1, 1)[k % 4]]:
                self.facts[r, c] = 16
        self.coords = np.array([(k+a, k+b) for k in (1, 5, 9, 13)
                                for a in (0, 16) for b in (0, 16)])
        self.flags = {"fixed": np.zeros(16, dtype=np.int64),
                      "all": np.ones(16, dtype=np.int64),
                      "mixed": np.arange(16, dtype=np.int64)//3 % 2}

    def test_all_states_and_comparison(self):
        before = [x.copy() for x in (self.facts, self.truth, self.layout.prior, *self.flags.values())]
        scores = replay(self.layout, self.facts, self.truth, 73, 0, self.flags)
        cmd = unseen_rollout.commands(73, 0, self.coords)
        truth = trace(self.truth, cmd)
        exact, histories = {}, {}
        for name, flags in self.flags.items():
            table = self.truth.copy()
            for (r, c), flag in zip(self.coords, flags, strict=True):
                table[r, c] = 16-self.prior[r, c] if flag else self.prior[r, c]
            histories[name] = trace(table, cmd)
            exact[name] = (histories[name] == truth).all(axis=(1, 2))
        for name, history in histories.items():
            self.assertEqual(scores[name], dict(
                sequences=32, exact=int(exact[name].sum()),
                final=int((history[:, -1] == truth[:, -1]).all(axis=1).sum()),
                lost_exact=int((exact["fixed"] & ~exact[name]).sum()),
                gained_exact=int((~exact["fixed"] & exact[name]).sum()),
                wrong=int((history != truth).sum()), digest=binding(history)))
        for a, b in zip(before, (self.facts, self.truth, self.layout.prior, *self.flags.values()), strict=True):
            np.testing.assert_array_equal(a, b)

    def test_answers_do_not_use_held_out_truth(self):
        twin = self.truth.copy()
        twin[tuple(self.coords.T)] = self.prior[tuple(self.coords.T)]
        outcomes = [replay(self.layout, self.facts, t, 73, 0, self.flags) for t in (self.truth, twin)]
        for name in self.flags:
            self.assertEqual(outcomes[0][name]["digest"], outcomes[1][name]["digest"])
        self.assertEqual(outcomes[1]["fixed"]["exact"], 32)
        self.assertLess(outcomes[0]["fixed"]["exact"], 32)

    def test_invalid_variants_and_observations(self):
        z = self.flags["fixed"]
        for bad in ({}, {"other": z}, {"fixed": z+1}, {"fixed": z, "other": z+2},
                    {"fixed": z.astype(float)}, {"fixed": z[:-1]}, {"fixed": z[None]}):
            with self.assertRaises(ValueError):
                replay(self.layout, self.facts, self.truth, 73, 0, bad)
        fewer = self.facts.copy()
        fewer[0, 0] = -1
        moved = fewer.copy()
        moved[1, 1] = 16
        for invalid in (fewer, moved):
            with self.assertRaises(ValueError):
                replay(self.layout, invalid, self.truth, 73, 0, self.flags)
        bad_truth = self.truth.copy()
        bad_truth[0, 0] = 0
        with self.assertRaises(ValueError):
            replay(self.layout, self.facts, bad_truth, 73, 0, self.flags)
