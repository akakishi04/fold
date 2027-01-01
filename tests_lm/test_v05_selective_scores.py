"""Synthetic checks of exact starts, causal first failures and loss pooling."""
from copy import deepcopy
import json
import math
from types import SimpleNamespace
import unittest

import torch
from torch.nn.functional import one_hot

from tools.selective_scores import merge, score


def _example():
    starts = [[i, j] for i in range(8) for j in range(8)]
    states = [[[i, j], [i, j], [i, 6], [(i-6) % 8, 6], [(i-6) % 8, (12-i) % 8]]
              for i, j in starts]
    return SimpleNamespace(initial=torch.tensor(starts), ops=torch.tensor([[0, 1, 2, 2]]*64),
                           dest=torch.tensor([[1, 1, 0, 1]]*64), values=torch.tensor([[0, 6, 1, 3]]*64),
                           targets=torch.tensor(states))


def _predict(predicted):
    return 2.*one_hot(predicted, num_classes=8).float()


class SelectiveScoreTests(unittest.TestCase):
    def test_counterfactual_groups_and_nll(self):
        data = _example()
        logits = _predict(data.targets)
        row = score(data, logits)
        self.assertEqual([row[k] for k in ("count", "exact", "final", "correct", "total",
                                          "groups", "complete")], [64, 64, 64, 640, 640, 1, 1])
        self.assertAlmostEqual(row["nll_sum"], 640*math.log1p(7*math.exp(-2)), places=9)
        self.assertEqual(row["first"], dict.fromkeys(row["first"], 0))
        self.assertEqual(json.loads(json.dumps(row, allow_nan=False)), row)
        tied = score(data, torch.zeros_like(logits))
        self.assertAlmostEqual(tied["nll_sum"], 640*math.log(8), places=9)
        self.assertEqual(tied["correct"], int((data.targets == 0).sum()))

    def test_first_failure_ignores_later_events_but_slot_counts_do_not(self):
        data = _example()
        pred = data.targets.clone()
        for row, step, slot in ((0, 0, 0), (0, 4, 1), (1, 1, 1), (2, 2, 1), (3, 3, 0),
                                (4, 2, 0), (5, 4, 0), (5, 4, 1)):
            pred[row, step, slot] ^= 1
        result = score(data, _predict(pred))
        self.assertEqual(result["first"], dict(initial=1, hold=1, set=1, sub=1, untouched=1, both=1))
        self.assertEqual([result[k] for k in ("exact", "final", "correct", "complete",
                                             "writes", "untouched_errors", "sub_total", "sub_errors")],
                         [58, 62, 632, 0, 192, 2, 128, 3])
        pooled = merge(iter([result, score(data, _predict(data.targets))]))
        self.assertEqual((pooled["complete"], pooled["groups"], pooled["exact"]), (1, 2, 122))
        self.assertEqual(result["first"], pooled["first"])
        double = SimpleNamespace(**{k: torch.cat([v, v]) for k, v in vars(data).items()})
        joined = score(double, _predict(torch.cat([pred, data.targets])))
        self.assertAlmostEqual(pooled.pop("nll_sum"), joined.pop("nll_sum"), places=9)
        self.assertEqual(pooled, joined)

    def test_reject_misalignment_and_invalid_outputs(self):
        data = _example()
        logits = _predict(data.targets)
        for name in vars(data):
            with self.subTest(name=name):
                bad = deepcopy(data)
                getattr(bad, name)[0, 0] ^= 1
                with self.assertRaises(ValueError):
                    score(bad, logits)
                setattr(bad, name, getattr(data, name).float())
                with self.assertRaises(ValueError):
                    score(bad, logits)
        partial = SimpleNamespace(**{k: v[:-1] for k, v in vars(data).items()})
        with self.assertRaises(ValueError):
            score(partial, logits[:-1])
        for invalid in (logits.long(), logits[:, 1:], logits[..., :7], logits*float("nan")):
            with self.assertRaises(ValueError):
                score(data, invalid)
        # Reverse the positions of all starts while keeping the targets aligned.
        reordered = SimpleNamespace(**{k: v.flip(0) for k, v in vars(data).items()})
        with self.assertRaises(ValueError):
            score(reordered, logits.flip(0))

    def test_merge_rejects_nonsensical_records(self):
        data = _example()
        good = score(data, _predict(data.targets))
        with self.assertRaises(ValueError):
            merge([])
        for key, value in (("groups", False), ("complete", 0), ("first", {}), ("nll_sum", float("inf")),
                           ("total", 639), ("correct", 638), ("sub_errors", 5), ("exact", 65)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                merge([good, dict(good, **{key: value})])
