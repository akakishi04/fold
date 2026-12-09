"""C355 saved-evidence corruption and prospective decision tests; zero fitting."""
from __future__ import annotations

import copy
from pathlib import Path
import tempfile
import unittest

from fold_lm.v05_benchmarks import c355_command_evidence as evidence
from fold_lm.v05_benchmarks import model_c355_factored_commands as science
from tests_lm.test_v05_c355_factored_commands_science import FIXTURE_HEAD, FIXTURE_PINS, fixture_run


class C355CommandEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="c355-zero-fit-evidence-")
        cls.folder = Path(cls.temp.name)
        with fixture_run(cls.folder) as result:
            cls.summary, _events = result
        cls.values = [evidence.read_json(cls.folder, name)[0] for name in science.OUTPUTS[:-1]]

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def rebuild(self, values=None, *, head=FIXTURE_HEAD, pins=FIXTURE_PINS, allow=True):
        current = self.values if values is None else values
        artifacts = [evidence.artifact_descriptor(name, evidence.blob(value))
                     for name, value in zip(science.OUTPUTS[:-1], current, strict=True)]
        return evidence.summarize(*current, artifacts, expected_commit_sha=head, source_pins=pins,
                                  allow_test_fixture=allow)

    def rejected(self, mutate, match=None):
        values = copy.deepcopy(self.values)
        mutate(values)
        if match is None:
            with self.assertRaises((ValueError, TypeError, KeyError)):
                self.rebuild(values)
        else:
            with self.assertRaisesRegex(ValueError, match):
                self.rebuild(values)

    def paired(self):
        return copy.deepcopy(self.summary["metrics"]["per_seed"])

    def test_01_saved_summary_is_reconstructed_from_raw_logits_states_and_work(self):
        self.assertEqual(self.rebuild(), self.summary)
        self.assertEqual(self.summary["models"]["replay_max_abs_error"], 0.0)
        self.assertEqual(self.summary["work"]["saved_verifier_neural_forwards"], 0)

    def test_02_well_formed_wrong_prediction_is_valid_negative_evidence_not_integrity_failure(self):
        values = copy.deepcopy(self.values)
        record = values[4]["records"][0]
        for mode in ("direct", "replay"):
            row = record[mode]["records"][0]
            row["logits"] = [0.0] * 11
            row["logits"][4] = 1.0
            row["prediction"] = "NOOP"
        result = self.rebuild(values)
        self.assertLess(result["metrics"]["per_seed"][0]["arms"]["flat"]["TRAIN"]["correct"], 64)

    def test_03_saved_prediction_must_be_redecoded_from_logits(self):
        self.rejected(lambda v: v[4]["records"][0]["direct"]["records"][0].__setitem__("prediction", "NOOP"),
                      "actual decoded logits")

    def test_04_missing_duplicate_and_reordered_evaluation_rows_are_rejected(self):
        for edit in (lambda rows: rows.pop(), lambda rows: rows.append(copy.deepcopy(rows[0])), lambda rows: rows.reverse()):
            with self.subTest(edit=edit):
                self.rejected(lambda v: edit(v[4]["records"][0]["direct"]["records"]))

    def test_05_missing_duplicate_and_reordered_seed_arm_owners_are_rejected(self):
        for position in (2, 3, 4):
            with self.subTest(position=position):
                self.rejected(lambda v, index=position: v[index]["records"].pop())
                self.rejected(lambda v, index=position: v[index]["records"].reverse())

    def test_06_source_head_and_blob_pin_binding_are_not_just_self_reported(self):
        with self.assertRaisesRegex(ValueError, "execution/source"):
            self.rebuild(head="c" * 40)
        pins = dict(FIXTURE_PINS)
        pins[next(iter(pins))] = "d" * 40
        with self.assertRaisesRegex(ValueError, "execution/source"):
            self.rebuild(pins=pins)
        self.rejected(lambda v: v[0]["source_pins"].clear(), "execution/source")

    def test_07_prospective_manifest_cannot_relax_budget_or_gate(self):
        self.rejected(lambda v: v[0]["manifest"]["primary_gate"].__setitem__(
            "factored_fresh_noop_false_proposals_zero", False), "prospective manifest")
        self.rejected(lambda v: v[0]["manifest"]["selector_configuration"]["training"].__setitem__("steps", 800),
                      "prospective manifest")

    def test_08_dataset_membership_labels_modes_and_splits_are_recomputed(self):
        for field, value in (("label", "NOOP"), ("mentioned_operation", "END_SCOPE"),
                             ("mode", "QUESTION"), ("split", "CONFIRMATION"), ("text", "changed")):
            with self.subTest(field=field):
                self.rejected(lambda v, name=field, changed=value: v[1]["rows"][0].__setitem__(name, changed),
                              "frozen dataset")

    def test_09_training_tensor_digest_includes_mentioned_labels_and_no_confirmation(self):
        self.rejected(lambda v: v[2]["records"][0].__setitem__("training_tensors_sha256", "0" * 64),
                      "TRAIN supervision")
        self.rejected(lambda v: v[2]["records"][0].__setitem__("train_rows", 128), "training owner/budget")

    def test_10_loss_trace_and_optimizer_work_cannot_claim_unperformed_fit(self):
        self.rejected(lambda v: v[2]["records"][0]["losses"].append(1.0), "loss trace")
        self.rejected(lambda v: v[2]["records"][0]["measured_work"].__setitem__("optimizer_steps", 1), "training/optimizer")
        self.rejected(lambda v: v[2]["records"][0].__setitem__("optimizer_creations", 1), "training/optimizer")
        self.rejected(lambda v: v[2]["records"][0].__setitem__("evaluation_calls_during_fit", 1), "training/optimizer")

    def test_11_integer_counters_and_fixture_provenance_reject_boolean_coercion(self):
        self.rejected(lambda v: v[2]["records"][0]["measured_work"].__setitem__("forward_calls", False), "integer")
        self.rejected(lambda v: v[2]["model_constructions"].__setitem__("training", True), "integer")
        self.rejected(lambda v: v[3].__setitem__("test_fixture", 1), "fixture provenance")

    def test_12_fixture_cannot_be_relabelled_as_native_without_the_full_fit_evidence(self):
        def mutate(values):
            for index in (0, 2, 3, 4):
                values[index]["test_fixture"] = False
        self.rejected(mutate, "training owner/budget")
        with self.assertRaisesRegex(ValueError, "rejects zero-fit"):
            self.rebuild(allow=False)

    def test_13_complete_initial_state_pairing_includes_heads_not_only_backbone(self):
        def mutate(values):
            model = values[3]["records"][0]
            for stage in ("initial", "final"):
                model[stage]["backbone.decoder.bias"]["values"][0] += 0.25
                model[stage + "_sha256"] = evidence.state_fingerprint(model[stage])
                values[2]["records"][0][stage + "_sha256"] = model[stage + "_sha256"]
            for name in ("final_sha256", "direct_before_sha256", "direct_after_sha256", "replay_before_sha256", "replay_after_sha256"):
                values[4]["records"][0][name] = model["final_sha256"]
        self.rejected(mutate, "identical complete initial state")

    def test_14_rehashed_changed_inactive_output_rows_are_still_rejected(self):
        def mutate(values):
            model = values[3]["records"][0]
            model["final"]["backbone.decoder.bias"]["values"][5] += 0.125
            model["final_sha256"] = evidence.state_fingerprint(model["final"])
            model["inactive_final_sha256"] = evidence.digest(evidence.inactive_state(model["final"], "flat"))
        self.rejected(mutate, "inactive output rows")

    def test_15_tensor_dtype_shape_nonfloat_and_missing_state_are_rejected(self):
        self.rejected(lambda v: v[3]["records"][0]["final"]["backbone.decoder.bias"].__setitem__("dtype", "torch.float32"),
                      "tensor dtype/shape")
        self.rejected(lambda v: v[3]["records"][0]["final"]["backbone.decoder.bias"].__setitem__("shape", [5]),
                      "tensor dtype/shape")
        self.rejected(lambda v: v[3]["records"][0]["final"]["backbone.decoder.bias"]["values"].__setitem__(0, 0),
                      "tensor scalar")
        self.rejected(lambda v: v[3]["records"][0]["final"].pop("backbone.decoder.bias"), "complete tensor state")

    def test_16_direct_replay_work_must_cover_all_three_registered_splits(self):
        for mode in ("direct", "replay"):
            for key in ("forward_calls", "rows", "nonpadding_tokens"):
                with self.subTest(mode=mode, key=key):
                    self.rejected(lambda v, m=mode, k=key: v[4]["records"][0][m]["work"].__setitem__(k, 0),
                                  "evaluation work")

    def test_17_replay_logit_tolerance_is_recomputed_and_not_self_attested(self):
        self.rejected(lambda v: v[4]["records"][0]["replay"]["records"][0]["logits"].__setitem__(0, 5.01),
                      "replay tolerance")
        self.rejected(lambda v: v[4]["records"][0].__setitem__("replay_max_abs_error", 0.1), "replay tolerance")

    def test_18_tiny_logit_drift_that_changes_argmax_is_rejected(self):
        def mutate(values):
            row = values[4]["records"][0]
            row["direct"]["records"][0].update(logits=[0.0] * 11, prediction="ASSERT")
            logits = [0.0] * 11
            logits[1] = 1e-13
            row["replay"]["records"][0].update(logits=logits, prediction="REPLACE")
            row["replay_max_abs_error"] = 1e-13
        self.rejected(mutate, "decoded decisions changed")

    def test_19_decoding_is_first_argmax_and_factored_intent_is_not_gold_repaired(self):
        self.assertEqual(evidence.decode([0.0] * 11, "flat"), "ASSERT")
        self.assertEqual(evidence.decode([0.0] * 11, "factored"), "NOOP")
        logits = [0.0] * 11
        logits[6] = 1.0
        logits[10] = 2.0
        self.assertEqual(evidence.decode(logits, "factored"), "END_SCOPE")
        for malformed in ([0] * 11, [0.0] * 10, [float("nan")] * 11, [float("inf")] * 11):
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                evidence.decode(malformed, "flat")

    def test_20_seed_nonregression_cannot_be_replaced_by_pooled_improvement(self):
        rows = self.paired()
        rows[0]["arms"]["flat_aux"]["CONFIRMATION"]["macro_numerator"] = 470
        rows[1]["arms"]["factored"]["CONFIRMATION"]["macro_numerator"] = 479
        result = evidence.comparative_decision(rows)
        self.assertTrue(result["gates"]["fresh_pooled_macro_strict_improvement"])
        self.assertFalse(result["gates"]["fresh_macro_nonregression_per_seed"])
        self.assertFalse(result["comparative_gate_pass"])

    def test_21_false_noop_nonincrease_does_not_replace_zero_false_noop_gate(self):
        rows = self.paired()
        rows[0]["arms"]["flat_aux"]["CONFIRMATION"].update(macro_numerator=478, false_noop_proposals=2)
        rows[0]["arms"]["factored"]["CONFIRMATION"].update(macro_numerator=479, false_noop_proposals=1)
        result = evidence.comparative_decision(rows)
        self.assertTrue(result["gates"]["fresh_pooled_macro_strict_improvement"])
        self.assertFalse(result["gates"]["factored_fresh_noop_false_proposals_zero"])
        self.assertFalse(result["comparative_gate_pass"])

    def test_22_perfect_comparator_ceiling_is_valid_no_superiority_not_an_invalid_run(self):
        result = evidence.comparative_decision(self.paired())
        self.assertTrue(result["absolute_readiness"])
        self.assertTrue(result["paired_comparison"]["flat_aux_confirmation_ceiling"])
        self.assertFalse(result["gates"]["fresh_pooled_macro_strict_improvement"])

    def test_23_strict_gain_with_seed_nonregression_and_zero_noop_proposals_passes_comparison(self):
        rows = self.paired()
        rows[0]["arms"]["flat_aux"]["CONFIRMATION"]["macro_numerator"] = 479
        result = evidence.comparative_decision(rows)
        self.assertTrue(result["comparative_gate_pass"])
        self.assertEqual(result["paired_comparison"]["pooled_difference"], 1)
        self.assertEqual(result["paired_comparison"]["strictly_better_seeds"], 1)

    def test_24_absolute_readiness_requires_exposed_regression_as_well_as_fresh_confirmation(self):
        rows = self.paired()
        rows[0]["arms"]["flat_aux"]["CONFIRMATION"]["macro_numerator"] = 479
        rows[2]["arms"]["factored"]["REGRESSION"]["all_correct"] = False
        result = evidence.comparative_decision(rows)
        self.assertTrue(result["comparative_gate_pass"])
        self.assertFalse(result["absolute_readiness"])

    def test_25_full_confusion_group_and_integer_macro_totals_reconcile(self):
        for seed in self.summary["metrics"]["per_seed"]:
            for arm, splits in seed["arms"].items():
                for split, metrics in splits.items():
                    with self.subTest(seed=seed["seed"], arm=arm, split=split):
                        matrix = metrics["confusion"]
                        self.assertEqual(sum(sum(row.values()) for row in matrix.values()), metrics["rows"])
                        self.assertEqual(sum(matrix[label][label] for label in evidence.LABELS), metrics["correct"])
                        self.assertEqual(sum(group["rows"] for group in metrics["groups"]["mode"].values()), metrics["rows"])
                        self.assertEqual(sum(group["correct"] for group in metrics["language_mode"].values()), metrics["correct"])
                        self.assertEqual(metrics["macro_numerator"], 12 * sum(matrix[label][label] for label in evidence.MENTIONED_LABELS)
                                         + matrix["NOOP"]["NOOP"])

    def test_26_artifact_descriptors_bind_every_canonical_byte(self):
        artifacts = [evidence.artifact_descriptor(name, evidence.blob(value))
                     for name, value in zip(science.OUTPUTS[:-1], self.values, strict=True)]
        artifacts[0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "output hashes"):
            evidence.summarize(*self.values, artifacts, expected_commit_sha=FIXTURE_HEAD,
                               source_pins=FIXTURE_PINS, allow_test_fixture=True)

    def test_27_unknown_fields_negative_durations_and_wrong_immutability_hashes_are_rejected(self):
        self.rejected(lambda v: v[2]["records"][0].__setitem__("hidden_holdout_tuning", False), "receipt fields")
        self.rejected(lambda v: v[4]["records"][0]["direct"].__setitem__("wall_seconds", -1.0), "duration")
        self.rejected(lambda v: v[4]["records"][0].__setitem__("direct_after_sha256", "0" * 64), "immutability")

    def test_28_noncanonical_json_and_duplicate_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / science.OUTPUTS[0]
            path.write_bytes(b'{"a":1,"a":1}\n')
            with self.assertRaisesRegex(ValueError, "duplicate JSON"):
                evidence.read_json(folder, science.OUTPUTS[0])
            path.write_bytes(b'{ "a": 1 }\n')
            with self.assertRaisesRegex(ValueError, "canonical UTF-8"):
                evidence.read_json(folder, science.OUTPUTS[0])

    def test_29_summary_self_attestation_cannot_override_reconstructed_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in science.OUTPUTS:
                (Path(folder) / name).write_bytes((self.folder / name).read_bytes())
            summary = copy.deepcopy(self.summary)
            summary["comparative_gate_pass"] = True
            (Path(folder) / science.OUTPUTS[-1]).write_bytes(evidence.blob(summary))
            with self.assertRaisesRegex(ValueError, "summary reconstruction"):
                evidence.verify_output(folder, expected_commit_sha=FIXTURE_HEAD, source_pins=FIXTURE_PINS,
                                       allow_test_fixture=True)


if __name__ == "__main__":
    unittest.main()
