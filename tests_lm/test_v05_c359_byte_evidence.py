"""Independent arithmetic and corruption checks on synthetic C359 evidence.

No registered corpus is fitted or scored. Small arbitrary byte examples are
used to test complete logit reconstruction, weighting, schedules and gates.
"""
from __future__ import annotations

import copy
import hashlib
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c359_byte_evidence as ev


def toy_windows():
    return [{"id": "a:0", "doc_id": "a", "offset": 0,
             "inputs": [257, 65], "targets": [65, 66]},
            {"id": "a:2", "doc_id": "a", "offset": 2,
             "inputs": [66], "targets": [258]},
            {"id": "b:0", "doc_id": "b", "offset": 0,
             "inputs": [257, 67], "targets": [67, 258]}]


def gate_fixture(final=1.9, initial=2.1):
    def metric(nll):
        return {"byte": {"nll": nll, "nll_sum": nll * 10, "targets": 10}}
    rows = [{"seed": s, "initial": {"TRAIN_PROBE": metric(initial)},
             "final": {"TRAIN_PROBE": metric(final), "TEST": metric(final)}} for s in ev.SEEDS]
    return rows, {"TEST": metric(2.0)}


class SavedByteEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "toy.f64"

    def write_logits(self, array):
        self.path.write_bytes(np.asarray(array, dtype="<f8").tobytes(order="C"))

    def test_complete_logits_reconstruct_uniform_byte_and_eos(self):
        self.write_logits(np.zeros((5, 259)))
        metric = ev.reconstruct_logits(self.path, toy_windows())
        self.assertEqual(metric["byte"]["targets"], 3)
        self.assertEqual(metric["eos"]["targets"], 2)
        self.assertAlmostEqual(metric["byte"]["nll"], math.log(259), places=14)
        self.assertAlmostEqual(metric["byte"]["bits_per_byte"], math.log2(259), places=14)
        self.assertEqual([d["doc_id"] for d in metric["documents"]], ["a", "b"])

    def test_target_column_and_stable_logsumexp(self):
        labels, _ = ev.ordered_targets(toy_windows())
        logits = np.zeros((5, 259))
        logits[np.arange(5), labels] = math.log(258)
        self.write_logits(logits)
        a = ev.reconstruct_logits(self.path, toy_windows())
        self.write_logits(logits + 700.0)
        b = ev.reconstruct_logits(self.path, toy_windows())
        self.assertAlmostEqual(a["byte"]["nll"], math.log(2), places=13)
        self.assertAlmostEqual(b["byte"]["nll"], a["byte"]["nll"], places=12)

    def test_byte_weighted_metric_is_not_document_mean(self):
        labels, docs = ev.ordered_targets(toy_windows())
        m = ev.metrics_from_losses([1., 1., 9., 4., 8.], labels, docs)
        self.assertEqual(m["byte"]["nll"], 2.)
        self.assertEqual(m["eos"]["nll"], 8.5)
        self.assertNotEqual(m["byte"]["nll"], (1. + 4.) / 2.)

    def test_raw_truncation_or_trailing_values_rejected(self):
        for count in (5 * 259 - 1, 5 * 259 + 1):
            with self.subTest(count=count):
                self.write_logits(np.zeros(count))
                with self.assertRaisesRegex(ValueError, "exact byte length"):
                    ev.reconstruct_logits(self.path, toy_windows())

    def test_nonfinite_logit_rejected(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            matrix = np.zeros((5, 259)); matrix[0, 0] = value
            self.write_logits(matrix)
            with self.assertRaisesRegex(ValueError, "nonfinite"):
                ev.reconstruct_logits(self.path, toy_windows())

    def test_duplicate_window_rejected(self):
        rows = toy_windows(); rows.append(copy.deepcopy(rows[0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            ev.ordered_targets(rows)

    def test_pad_bos_and_boolean_targets_rejected(self):
        for value in (256, 257, True, -100):
            rows = toy_windows(); rows[0]["targets"][0] = value
            with self.assertRaisesRegex(ValueError, "targets only"):
                ev.ordered_targets(rows)

    def test_missing_or_duplicate_eos_rejected(self):
        labels, docs = ev.ordered_targets(toy_windows())
        for changed in ([65, 66, 67, 67, 258], [65, 258, 258, 67, 258]):
            with self.assertRaisesRegex(ValueError, "one EOS"):
                ev.metrics_from_losses(np.ones(5), np.asarray(changed), docs)

    def test_unigram_uses_training_only_and_full_259_support(self):
        probabilities = np.exp(ev.unigram_log_probabilities([{"text": "AA"}, {"text": "B"}]))
        self.assertAlmostEqual(float(probabilities.sum()), 1.)
        self.assertAlmostEqual(probabilities[65], 3 / 264)
        self.assertAlmostEqual(probabilities[66], 2 / 264)
        self.assertAlmostEqual(probabilities[258], 3 / 264)
        self.assertAlmostEqual(probabilities[256], 1 / 264)
        self.assertAlmostEqual(probabilities[257], 1 / 264)

    def test_counter_schedule_is_independently_reproducible(self):
        expected = [int(hashlib.sha256(f"c359-window-v1|359001|1|{slot}".encode()).hexdigest()[:16], 16) % 17
                    for slot in range(8)]
        self.assertEqual(ev.sample_indices(359001, 1, 17), expected)
        self.assertNotEqual(ev.sample_indices(359001, 2, 17), expected)
        self.assertNotEqual(ev.sample_indices(359002, 1, 17), expected)
        self.assertEqual(ev.sample_indices(1, 99, 1), [0] * 8)

    def test_invalid_schedule_arguments_rejected(self):
        for args in ((True, 1, 3), (1, 0, 3), (1, 1, 0), (1, 1, 3, 0)):
            with self.assertRaises(ValueError):
                ev.sample_indices(*args)

    def test_five_percent_boundary_is_inclusive(self):
        rows, uni = gate_fixture()
        self.assertTrue(ev.decide(rows, uni)["passed"])
        for row in rows:
            row["final"]["TEST"]["byte"]["nll_sum"] = 19.000001
            row["final"]["TEST"]["byte"]["nll"] = 1.9000001
        self.assertFalse(ev.decide(rows, uni)["conditions"]["pooled_test_gain_over_unigram_at_least_five_percent"])

    def test_one_failed_training_seed_fails_joint_gate(self):
        rows, uni = gate_fixture()
        rows[1]["initial"]["TRAIN_PROBE"]["byte"]["nll"] = 1.94
        self.assertFalse(ev.decide(rows, uni)["passed"])

    def test_one_seed_not_beating_unigram_fails_even_with_pooled_gain(self):
        rows, uni = gate_fixture(final=1.5)
        rows[0]["final"]["TEST"]["byte"].update(nll=2., nll_sum=20.)
        gate = ev.decide(rows, uni)
        self.assertTrue(gate["conditions"]["pooled_test_gain_over_unigram_at_least_five_percent"])
        self.assertFalse(gate["conditions"]["every_seed_test_below_unigram"])
        self.assertFalse(gate["passed"])

    def test_missing_reordered_or_duplicate_seed_rejected(self):
        rows, uni = gate_fixture()
        for changed in (rows[:2], list(reversed(rows)), [rows[0], rows[0], rows[2]]):
            with self.assertRaisesRegex(ValueError, "seed set"):
                ev.decide(changed, uni)

    def test_finite_flat_tensor_shape_contract(self):
        good = {"shape": [2], "dtype": "float64", "values": [1., 2.]}
        np.testing.assert_array_equal(ev.tensor_values(good, (2,)), [1., 2.])
        for key, value in (("shape", [1, 2]), ("dtype", "float32"), ("values", [1.]),
                           ("values", [True, 2.]), ("values", [float("nan"), 2.])):
            bad = {**good, key: value}
            with self.assertRaises(ValueError):
                ev.tensor_values(bad, (2,))

    def test_parameter_contract_counts_stored_capacity(self):
        shapes = ev.parameter_shapes()
        self.assertEqual(len(shapes), 9)
        self.assertEqual(sum(math.prod(s) for s in shapes.values()), 58499)
        with self.assertRaisesRegex(ValueError, "parameter names"):
            ev.check_state({})

    def test_duplicate_json_keys_and_nonfinite_rejected(self):
        path = Path(self.temp.name) / "x.json"
        for text in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}'):
            path.write_text(text)
            with self.assertRaises(ValueError):
                ev.read_json(path)

    def test_canonical_digest_is_order_independent_and_utf8(self):
        a, b = {"日本語": 1, "a": 2}, {"a": 2, "日本語": 1}
        self.assertEqual(ev.digest(a), ev.digest(b))
        self.assertIn("日本語".encode(), ev.canonical_bytes(a))
        self.assertTrue(ev.canonical_bytes(a).endswith(b"\n"))


if __name__ == "__main__":
    unittest.main()
