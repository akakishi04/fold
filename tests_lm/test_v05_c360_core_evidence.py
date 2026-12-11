"""Independent arithmetic and corruption checks on synthetic C360 evidence.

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

from fold_lm.v05_benchmarks import c360_core_evidence as ev


def toy_windows():
    return [{"id": "a:0", "doc_id": "a", "offset": 0,
             "inputs": [257, 65], "targets": [65, 66]},
            {"id": "a:2", "doc_id": "a", "offset": 2,
             "inputs": [66], "targets": [258]},
            {"id": "b:0", "doc_id": "b", "offset": 0,
             "inputs": [257, 67], "targets": [67, 258]}]


def gate_fixture(control=1.8, core=1.7, initial=2.1):
    def metric(nll):
        return {"byte": {"nll": nll, "nll_sum": nll * 10, "targets": 10}}
    rows = [{"seed": seed, "arm": arm, "initial": {"TRAIN_PROBE": metric(initial)},
             "final": {"TRAIN_PROBE": metric(core if arm == "core64" else control),
                       "TEST": metric(core if arm == "core64" else control)}}
            for seed in ev.SEEDS for arm in ev.ARMS]
    return rows, {"TEST": metric(2.0)}


def set_test(row, value, count=10):
    row["final"]["TEST"]["byte"].update(nll=value, nll_sum=value * count, targets=count)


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
        expected = [int(hashlib.sha256(f"c360-window-v1|360001|1|{slot}".encode()).hexdigest()[:16], 16) % 17
                    for slot in range(8)]
        self.assertEqual(ev.sample_indices(360001, 1, 17), expected)
        self.assertNotEqual(ev.sample_indices(360001, 2, 17), expected)
        self.assertNotEqual(ev.sample_indices(360002, 1, 17), expected)
        self.assertEqual(ev.sample_indices(1, 99, 1), [0] * 8)

    def test_invalid_schedule_arguments_rejected(self):
        for args in ((True, 1, 3), (1, 0, 3), (1, 1, 0), (1, 1, 3, 0)):
            with self.assertRaises(ValueError):
                ev.sample_indices(*args)

    def test_all_four_conditions_pass(self):
        rows, uni = gate_fixture()
        result = ev.decide(rows, uni)
        self.assertTrue(result["passed"])
        self.assertEqual(len(result["conditions"]), 4)
        self.assertTrue(all(result["conditions"].values()))
        self.assertEqual(set(result["pooled_test_byte_nll_by_arm"]), set(ev.ARMS))

    def test_five_percent_unigram_boundary_inclusive_each_arm(self):
        rows, uni = gate_fixture(control=1.9)
        self.assertTrue(ev.decide(rows, uni)["passed"])
        for row in rows:
            if row["arm"] == "gru88":
                set_test(row, 1.9000001)
        result = ev.decide(rows, uni)
        self.assertFalse(result["conditions"]["all_arms_and_owners_beat_unigram"])
        self.assertFalse(result["passed"])

    def test_one_percent_core_boundary_inclusive(self):
        rows, uni = gate_fixture(control=1.8, core=1.8 * .99)
        self.assertTrue(ev.decide(rows, uni)["passed"])
        for row in rows:
            if row["arm"] == "core64":
                set_test(row, 1.8 * .99 + 1e-7)
        self.assertFalse(ev.decide(rows, uni)["conditions"][
            "pooled_core_improves_both_controls_at_least_one_percent"])

    def test_larger_control_can_block_despite_small_control_gain(self):
        rows, uni = gate_fixture(control=1.8, core=1.7)
        for row in rows:
            if row["arm"] == "gru88":
                set_test(row, 1.69)
        result = ev.decide(rows, uni)
        self.assertFalse(result["conditions"]["pooled_core_improves_both_controls_at_least_one_percent"])
        self.assertFalse(result["passed"])

    def test_one_failed_training_owner_fails_joint_gate(self):
        for index in range(9):
            rows, uni = gate_fixture()
            rows[index]["initial"]["TRAIN_PROBE"]["byte"]["nll"] = (
                rows[index]["final"]["TRAIN_PROBE"]["byte"]["nll"] + .049)
            self.assertFalse(ev.decide(rows, uni)["passed"])

    def test_one_owner_not_beating_unigram_fails_despite_pooled_gain(self):
        rows, uni = gate_fixture(control=1.5, core=1.4)
        set_test(rows[0], 2.)
        result = ev.decide(rows, uni)
        self.assertLess(result["pooled_test_byte_nll_by_arm"]["gru64"], 1.9)
        self.assertFalse(result["conditions"]["all_arms_and_owners_beat_unigram"])
        self.assertFalse(result["passed"])

    def test_one_seed_core_regression_fails_despite_pooled_gain(self):
        rows, uni = gate_fixture(control=1.8, core=1.5)
        set_test(rows[1], 1.81)
        result = ev.decide(rows, uni)
        self.assertTrue(result["conditions"]["pooled_core_improves_both_controls_at_least_one_percent"])
        self.assertFalse(result["conditions"]["every_seed_core_no_worse_than_both_controls"])
        self.assertFalse(result["passed"])

    def test_seed_core_equality_allowed_but_pooled_improvement_still_required(self):
        rows, uni = gate_fixture(control=1.8, core=1.5)
        set_test(rows[1], 1.8)
        self.assertTrue(ev.decide(rows, uni)["passed"])
        rows, uni = gate_fixture(control=1.8, core=1.8)
        result = ev.decide(rows, uni)
        self.assertTrue(result["conditions"]["every_seed_core_no_worse_than_both_controls"])
        self.assertFalse(result["passed"])

    def test_pooled_loss_weights_byte_counts_in_each_arm(self):
        rows, uni = gate_fixture()
        set_test(rows[0], 1.0, count=1)
        set_test(rows[3], 2.0, count=9)
        set_test(rows[6], 3.0, count=90)
        result = ev.decide(rows, uni)
        self.assertEqual(result["pooled_test_byte_nll_by_arm"]["gru64"], 2.89)

    def test_missing_reordered_duplicate_or_foreign_owner_rejected(self):
        rows, uni = gate_fixture()
        wrong_arm = copy.deepcopy(rows); wrong_arm[1]["arm"] = "unknown"
        wrong_seed = copy.deepcopy(rows); wrong_seed[1]["seed"] = 360002
        for changed in (rows[:8], list(reversed(rows)), [rows[0]] + rows[:-1], wrong_arm, wrong_seed):
            with self.assertRaisesRegex(ValueError, "owner set"):
                ev.decide(changed, uni)

    def test_invalid_unigram_values_rejected(self):
        for baseline in (0., -1., float("nan"), float("inf"), True):
            rows, uni = gate_fixture(); uni["TEST"]["byte"]["nll"] = baseline
            with self.assertRaisesRegex(ValueError, "positive unigram"):
                ev.decide(rows, uni)

    def test_finite_flat_tensor_shape_contract(self):
        good = {"shape": [2], "dtype": "float64", "values": [1., 2.]}
        np.testing.assert_array_equal(ev.tensor_values(good, (2,)), [1., 2.])
        for key, value in (("shape", [1, 2]), ("dtype", "float32"), ("values", [1.]),
                           ("values", [True, 2.]), ("values", [float("nan"), 2.])):
            bad = {**good, key: value}
            with self.assertRaises(ValueError):
                ev.tensor_values(bad, (2,))

    def test_parameter_contract_counts_all_three_stored_capacities(self):
        for arm, count, tensors in (("gru64", 58499, 9), ("core64", 91971, 22), ("gru88", 93011, 9)):
            shapes = ev.parameter_shapes(arm)
            self.assertEqual(len(shapes), tensors)
            self.assertEqual(sum(math.prod(s) for s in shapes.values()), count)
            with self.assertRaisesRegex(ValueError, "parameter names"):
                ev.check_state({}, arm)
        self.assertGreater(sum(math.prod(s) for s in ev.parameter_shapes("gru88").values()),
                           sum(math.prod(s) for s in ev.parameter_shapes("core64").values()))

    def test_unknown_arm_or_extra_core_tensor_rejected(self):
        for arm in ("baseline", "", None, True):
            with self.assertRaisesRegex(ValueError, "registered model arm"):
                ev.parameter_shapes(arm)
        shapes = ev.parameter_shapes("core64")
        self.assertEqual(len([x for x in shapes if x.startswith("core.")]), 13)
        self.assertIn("core.module_set.0.up.weight", shapes)
        self.assertNotIn("core.module_set.1.up.weight", shapes)

    def test_fixed_spec_is_deep_copy_and_matches_frozen_manifest(self):
        from fold_lm.v05_benchmarks.c360_wikitext_data import EXPECTED_MANIFEST_SHA256
        first = ev.specification(); first["model"]["parameters"]["core64"] = 1
        second = ev.specification()
        self.assertEqual(second["model"]["parameters"]["core64"], 91971)
        self.assertEqual(second["data_manifest_sha256"], EXPECTED_MANIFEST_SHA256)
        self.assertEqual(second["seeds"], list(ev.SEEDS))
        self.assertEqual(second["arms"], list(ev.ARMS))
        self.assertFalse(second["claims"]["shared_basis_comparison"])
        self.assertFalse(second["claims"]["resource_superiority"])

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
