"""C358 saved-evidence corruption and prospective gates on software-only toys."""
from __future__ import annotations

from contextlib import ExitStack
import copy
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import torch
from torch import nn

from fold_lm.v05 import core_ablation_selector as selector
from fold_lm.v05_benchmarks import c358_command_data as data
from fold_lm.v05_benchmarks import c358_command_evidence as evidence
from tests_lm.test_v05_c358_command_core_ablation_science import FIXTURE_HEAD, FIXTURE_PINS, fixture_run


class C358CommandEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = ExitStack()
        cls.addClassCleanup(cls.stack.close)
        cls.folder = Path(cls.stack.enter_context(tempfile.TemporaryDirectory(prefix="c358-evidence-toy-")))
        cls.summary, cls.events = cls.stack.enter_context(fixture_run(cls.folder))
        cls.values = [evidence.read_json(cls.folder, name)[0] for name in evidence.OUTPUTS[:-1]]

    def rebuild(self, values=None, *, head=FIXTURE_HEAD, pins=FIXTURE_PINS, allow=True):
        current = self.values if values is None else values
        artifacts = [evidence.artifact_descriptor(name, evidence.blob(value))
                     for name, value in zip(evidence.OUTPUTS[:-1], current, strict=True)]
        return evidence.summarize(*current, artifacts, expected_commit_sha=head, source_pins=pins,
                                  allow_test_fixture=allow)

    def rejected(self, mutate, match=None):
        values = copy.deepcopy(self.values)
        mutate(values)
        with self.assertRaisesRegex(ValueError, match or "."):
            self.rebuild(values)

    def paired(self):
        result = copy.deepcopy(self.summary["metrics"]["per_seed"])
        for entry in result:
            entry["train_loss_improved"] = {arm: True for arm in evidence.ARMS}
        return result

    def passing(self):
        result = self.paired()
        for entry in result:
            entry["arms"]["gru_only"]["FRESH_FRAME"]["macro_numerator"] -= 20
        return result

    def test_01_canonical_summary_rebuild_has_no_model_tensor_or_neural_forward(self):
        def forbidden(*args, **kwargs):
            raise AssertionError("saved verifier constructed neural work")
        with patch.object(selector, "CommandSelector", forbidden), patch.object(torch, "tensor", forbidden), \
             patch.object(nn.Module, "__call__", forbidden):
            actual = self.rebuild()
        self.assertEqual(actual, self.summary)
        self.assertEqual(actual["work"]["saved_verifier_neural_forwards"], 0)
        self.assertFalse(actual["scientific_execution_valid"])
        self.assertEqual(actual["status"], "TEST_FIXTURE")

    def test_02_saved_wrong_predictions_are_valid_measurements_not_integrity_errors(self):
        values = copy.deepcopy(self.values)
        owner = values[4]["records"][0]
        original = values[1]["rows"][0]["label"]
        wrong = next(label for label in evidence.LABELS if label != original)
        for mode in ("direct", "replay"):
            row = owner[mode]["records"][0]
            row["logits"] = [0.0] * 11
            row["logits"][evidence.LABELS.index(wrong)] = 1.0
            row["prediction"] = wrong
        result = self.rebuild(values)
        train = result["metrics"]["per_seed"][0]["arms"]["full"]["TRAIN"]
        self.assertEqual(train["correct"], 255)
        self.assertEqual(len(train["errors"]), 1)

    def test_03_saved_prediction_must_decode_from_raw_logits(self):
        self.rejected(lambda v: v[4]["records"][0]["direct"]["records"][0].__setitem__(
            "prediction", "not-a-label"), "decode from saved")

    def test_04_missing_duplicate_reordered_or_misindexed_evaluation_rows_fail(self):
        for edit in (lambda rows: rows.pop(), lambda rows: rows.append(copy.deepcopy(rows[0])),
                     lambda rows: rows.reverse(), lambda rows: rows[0].__setitem__("index", True)):
            with self.subTest(edit=edit):
                self.rejected(lambda v: edit(v[4]["records"][0]["direct"]["records"]))

    def test_05_missing_duplicate_reordered_or_wrong_arm_owners_fail(self):
        for position in (2, 3, 4):
            with self.subTest(position=position):
                self.rejected(lambda v, i=position: v[i]["records"].pop())
                self.rejected(lambda v, i=position: v[i]["records"].reverse())
                self.rejected(lambda v, i=position: v[i]["records"][0].__setitem__("arm", "repeat_a"))

    def test_06_expected_head_and_source_pins_bind_saved_evidence(self):
        with self.assertRaisesRegex(ValueError, "execution/source"):
            self.rebuild(head="c" * 40)
        pins = dict(FIXTURE_PINS)
        pins[next(iter(pins))] = "d" * 40
        with self.assertRaisesRegex(ValueError, "execution/source"):
            self.rebuild(pins=pins)
        self.rejected(lambda v: v[0]["source_pins"].clear(), "execution/source")
        for name in ("../escape.py", "/absolute.py", "back\\slash.py", "C:/drive.py"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                evidence.validate_identity(FIXTURE_HEAD, dict(FIXTURE_PINS, **{name: "b" * 40}))

    def test_07_manifest_budget_gate_and_secondary_scope_are_frozen(self):
        self.rejected(lambda v: v[0]["manifest"]["primary_gate"].__setitem__(
            "fresh_macro_gain_at_least_two_points", False), "prospective manifest")
        self.rejected(lambda v: v[0]["manifest"]["selector_configuration"]["training"].__setitem__(
            "steps", 800), "prospective manifest")
        self.rejected(lambda v: v[0]["manifest"].__setitem__("cold_semantics_taught", True),
                      "prospective manifest")

    def test_08_dataset_labels_text_membership_exposure_and_groups_are_rebuilt(self):
        for name, changed in (("label", "UNKNOWN"), ("text", "changed"), ("split", "DEV"),
                              ("mode", "UNKNOWN"), ("contrast_group_id", "another")):
            with self.subTest(name=name):
                self.rejected(lambda v, k=name, x=changed: v[1]["rows"][0].__setitem__(k, x),
                              "sealed corpus")
        self.rejected(lambda v: v[1]["rows"].reverse(), "sealed corpus")

    def test_09_train_tensor_digest_binds_all_supervision_and_fixed_rows(self):
        self.rejected(lambda v: v[2]["records"][0].__setitem__("training_tensors_sha256", "0" * 64),
                      "TRAIN-only")
        self.rejected(lambda v: v[2]["records"][0].__setitem__("train_rows", 128), "fit owner")
        changed = copy.deepcopy(data.rows("TRAIN"))
        first = evidence.training_tensors_fingerprint(changed)
        changed[0]["mentioned_operation"] = next(x for x in evidence.LABELS[:-1]
                                                   if x != changed[0]["mentioned_operation"])
        self.assertNotEqual(evidence.training_tensors_fingerprint(changed), first)

    def test_10_receipt_cannot_claim_unperformed_training_or_hidden_evaluation(self):
        for field, value in (("steps", 1), ("optimizer_creations", 1), ("evaluation_calls_during_fit", 1),
                             ("optimizer_state_logical_bytes", 8), ("optimizer_state_tensor_count", 1)):
            with self.subTest(field=field):
                self.rejected(lambda v, k=field, x=value: v[2]["records"][0].__setitem__(k, x))
        self.rejected(lambda v: v[2]["records"][0]["losses"].append(1.0), "loss trace")
        self.rejected(lambda v: v[2]["records"][0]["measured_work"].__setitem__("optimizer_steps", 1),
                      "actual training work")

    def test_11_boolean_counter_coercion_and_stage_count_changes_fail(self):
        self.rejected(lambda v: v[2]["records"][0]["measured_work"].__setitem__("forward_calls", False))
        self.rejected(lambda v: v[2]["model_constructions"].__setitem__("training", True))
        self.rejected(lambda v: v[3].__setitem__("test_fixture", 1))
        self.rejected(lambda v: v[4]["records"][0]["direct"]["work"].__setitem__("core_calls", True))

    def test_12_native_rejects_fixture_and_fixture_cannot_be_relabelled_native(self):
        with self.assertRaisesRegex(ValueError, "rejects zero-fit"):
            self.rebuild(allow=False)
        def change(values):
            for index in (0, 2, 3, 4):
                values[index]["test_fixture"] = False
        self.rejected(change, "fit owner")

    def test_13_common_initial_equality_includes_head_and_survives_rehash_attack(self):
        def change(values):
            index = 1
            model, fit, evaluation = (v["records"][index] for v in values[3:4] + values[2:3] + values[4:5])
            for stage in ("initial", "final"):
                model[stage]["backbone.decoder.bias"]["values"][0] += 0.25
                model[stage + "_sha256"] = evidence.state_fingerprint(model[stage], "gru_only")
                fit[stage + "_sha256"] = model[stage + "_sha256"]
                fit[stage + "_common_sha256"] = evidence.common_fingerprint(model[stage])
            for key in ("final_sha256", "direct_before_sha256", "direct_after_sha256",
                        "replay_before_sha256", "replay_after_sha256"):
                evaluation[key] = model["final_sha256"]
        self.rejected(change, "identical surviving initial")

    def test_14_rehashed_inactive_head_or_unused_route_changes_fail(self):
        for name, scalar in (("backbone.decoder.bias", 5), ("backbone.core.module_set.1.norm.bias", 0)):
            def change(values):
                model = values[3]["records"][0]
                model["final"][name]["values"][scalar] += 0.125
                model["final_sha256"] = evidence.state_fingerprint(model["final"], "full")
                model["inactive_final_sha256"] = evidence.digest(evidence.inactive_state(model["final"], "full"))
            with self.subTest(name=name):
                self.rejected(change, "unused output rows and route")

    def test_15_each_arm_enforces_its_own_state_shape_and_parameter_schema(self):
        for index in (0, 1):
            with self.subTest(index=index):
                self.rejected(lambda v, i=index: v[3]["records"][i]["final"]["backbone.decoder.bias"].__setitem__(
                    "dtype", "torch.float32"))
                self.rejected(lambda v, i=index: v[3]["records"][i]["final"]["backbone.decoder.bias"].__setitem__(
                    "shape", [5]))
                self.rejected(lambda v, i=index: v[3]["records"][i]["final"]["backbone.decoder.bias"]["values"].__setitem__(
                    0, 0))
        self.rejected(lambda v: v[3]["records"][1]["final"].__setitem__(
            "backbone.core.gate_logits", copy.deepcopy(v[3]["records"][0]["final"]["backbone.core.gate_logits"])))

    def test_16_logical_parameter_and_optimizer_storage_cannot_be_undercounted(self):
        self.rejected(lambda v: v[2]["records"][0].__setitem__("model_parameter_tensor_bytes", 9323),
                      "logical parameter bytes")
        self.rejected(lambda v: v[3]["records"][0]["parameter_usage"].__setitem__("allocated_parameters", 5995),
                      "per-arm allocation")
        self.assertEqual(self.summary["models"]["final_parameter_logical_bytes"], 612720)
        self.assertEqual(self.summary["models"]["all_retained_parameter_logical_bytes"], 1225440)

    def test_17_model_state_must_remain_unchanged_during_direct_and_reload_evaluation(self):
        for key in ("direct_before_sha256", "direct_after_sha256", "replay_before_sha256", "replay_after_sha256"):
            with self.subTest(key=key):
                self.rejected(lambda v, k=key: v[4]["records"][0].__setitem__(k, "0" * 64), "state preservation")

    def test_18_replay_raw_logit_drift_is_checked_even_without_decision_flip(self):
        def change(values):
            owner = values[4]["records"][0]
            row = owner["replay"]["records"][0]
            row["logits"][10] += 1e-5
            owner["replay_max_abs_error"] = abs(row["logits"][10] - owner["direct"]["records"][0]["logits"][10])
        self.rejected(change, "strict final JSON reload")

    def test_19_replay_must_keep_same_decoded_decisions(self):
        def change(values):
            owner = values[4]["records"][0]
            for mode in ("direct", "replay"):
                owner[mode]["records"][0]["logits"] = [0.0] * 11
            owner["direct"]["records"][0]["logits"][0] = 1e-13
            owner["direct"]["records"][0]["prediction"] = evidence.LABELS[0]
            owner["replay"]["records"][0]["logits"][1] = 1e-13
            owner["replay"]["records"][0]["prediction"] = evidence.LABELS[1]
            owner["replay_max_abs_error"] = 1e-13
        self.rejected(change, "replay decisions unchanged")

    def test_20_evaluation_batch_work_and_core_counts_are_arm_specific(self):
        for index in (0, 1):
            with self.subTest(index=index):
                self.rejected(lambda v, i=index: v[4]["records"][i]["direct"]["work"].__setitem__("core_calls", 1),
                              "actual evaluation work")
                self.rejected(lambda v, i=index: v[4]["records"][i]["direct"]["batch_rows"].__setitem__(0, 128),
                              "batch layout")

    def test_21_nonfinite_logits_and_durations_fail(self):
        for bad in (float("nan"), float("inf")):
            with self.subTest(bad=bad):
                self.rejected(lambda v: v[4]["records"][0]["direct"]["records"][0]["logits"].__setitem__(0, bad))
                self.rejected(lambda v: v[2]["records"][0].__setitem__("wall_seconds", bad))
        self.rejected(lambda v: v[4]["records"][0]["direct"].__setitem__("wall_seconds", -1.0))

    def test_22_memory_is_honest_process_high_water_or_explicitly_unavailable(self):
        unavailable = dict(available=False, bytes=None, source=None, scope=selector.MEMORY_SCOPE,
                           per_arm_peak=False, reason="unsupported test platform")
        evidence.validate_memory(unavailable)
        for field, value in (("per_arm_peak", True), ("bytes", 0), ("reason", None)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                evidence.validate_memory(dict(unavailable, **{field: value}))
        available = dict(unavailable, available=True, bytes=1024, source="toy process counter", reason=None)
        evidence.validate_memory(available)
        with self.assertRaises(ValueError):
            evidence.validate_memory(dict(available, bytes=True))
        self.assertFalse(self.summary["resources"]["isolated_per_arm_peak_ram_measured"])

    def test_23_canonical_artifact_bytes_must_match_descriptors(self):
        artifacts = [evidence.artifact_descriptor(n, evidence.blob(v))
                     for n, v in zip(evidence.OUTPUTS[:-1], self.values, strict=True)]
        artifacts[3]["serialized_bytes"] += 1
        with self.assertRaisesRegex(ValueError, "canonical raw artifact"):
            evidence.summarize(*self.values, artifacts, expected_commit_sha=FIXTURE_HEAD,
                               source_pins=FIXTURE_PINS, allow_test_fixture=True)

    def test_24_saved_summary_tampering_is_detected_from_raw_evidence(self):
        with tempfile.TemporaryDirectory(prefix="c358-corrupt-summary-") as folder:
            path = Path(folder)
            for name in evidence.OUTPUTS:
                (path / name).write_bytes((self.folder / name).read_bytes())
            changed = copy.deepcopy(self.summary)
            changed["comparative_gate_pass"] = True
            (path / evidence.OUTPUTS[-1]).write_bytes(evidence.blob(changed))
            with self.assertRaisesRegex(ValueError, "saved summary differs"):
                evidence.verify_output(path, expected_commit_sha=FIXTURE_HEAD, source_pins=FIXTURE_PINS,
                                       allow_test_fixture=True)

    def test_25_exact_macro_weights_do_not_hide_noop_only_behavior(self):
        rows = [dict(r, prediction="NOOP", logits=[0.0] * 4 + [1.0] + [0.0] * 6)
                for r in data.rows("FRESH_FRAME")]
        measured = evidence.metrics(rows, "full")
        self.assertEqual(measured["macro_numerator"], 192)
        self.assertEqual(measured["macro_denominator"], 960)
        self.assertEqual(measured["correct_do"], 0)
        self.assertEqual(measured["contrast_pairs_correct"], 0)

    def test_26_contrast_pair_requires_both_correct_not_merely_different(self):
        rows = [dict(r, prediction=r["label"], logits=[0.0] * 11) for r in data.rows("FRESH_FRAME")]
        result = evidence.metrics(rows, "full")
        self.assertEqual(result["contrast_pairs_correct"], 192)
        self.assertEqual(result["contrast_groups_all_correct"], 64)
        do = next(r for r in rows if r["mode"] == "DO")
        do["prediction"] = next(label for label in evidence.LABELS[:-1] if label != do["label"])
        result = evidence.metrics(rows, "full")
        self.assertEqual(result["contrast_pairs_correct"], 189)
        self.assertEqual(result["contrast_groups_all_correct"], 63)

    def test_27_pooled_quartets_keep_seed_identity_and_reject_incomplete_groups(self):
        rows = [dict(r, prediction=r["label"], logits=[0.0] * 11, seed=seed)
                for seed in evidence.SEEDS for r in data.rows("FRESH_FRAME")]
        result = evidence.metrics(rows, "full")
        self.assertEqual(result["contrast_groups"], 320)
        self.assertEqual(result["contrast_pairs"], 960)
        rows[-1]["contrast_group_id"] = "incomplete-group"
        with self.assertRaisesRegex(ValueError, "complete scored contrast"):
            evidence.metrics(rows, "full")

    def test_28_primary_margin_exact_boundary_is_96_numerator_units(self):
        rows = self.paired()
        rows[0]["arms"]["gru_only"]["FRESH_FRAME"]["macro_numerator"] -= 96
        result = evidence.comparative_decision(rows)
        self.assertTrue(result["comparative_gate_pass"])
        self.assertEqual(result["paired_comparison"]["pooled"]["difference"], 96)
        rows[0]["arms"]["gru_only"]["FRESH_FRAME"]["macro_numerator"] += 1
        self.assertFalse(evidence.comparative_decision(rows)["gates"]["fresh_macro_gain_at_least_two_points"])

    def test_29_fit_qualification_uses_exact_95_percent_and_loss_improvement(self):
        rows = self.passing()
        rows[0]["arms"]["full"]["TRAIN"]["macro_numerator"] = 912
        self.assertTrue(evidence.comparative_decision(rows)["comparative_gate_pass"])
        rows[0]["arms"]["full"]["TRAIN"]["macro_numerator"] = 911
        result = evidence.comparative_decision(rows)
        self.assertFalse(result["comparative_gate_pass"])
        self.assertEqual(result["paired_comparison"]["interpretation"], "fixed_recipe_trainability_confounded")
        rows = self.passing()
        rows[3]["train_loss_improved"]["gru_only"] = False
        self.assertFalse(evidence.comparative_decision(rows)["gates"]["both_arms_fit_train_every_seed"])

    def test_30_each_arm_and_each_seed_must_qualify_train(self):
        for index in range(len(evidence.SEEDS)):
            for arm in evidence.ARMS:
                with self.subTest(index=index, arm=arm):
                    rows = self.passing()
                    rows[index]["train_loss_improved"][arm] = False
                    self.assertFalse(evidence.comparative_decision(rows)["comparative_gate_pass"])

    def test_31_noop_do_and_contrast_nonregression_are_independent_gate_requirements(self):
        for field, change, gate in (("false_noop_proposals", 1, "fresh_false_noop_nonincrease"),
                                    ("correct_do", -1, "fresh_correct_do_nonregression"),
                                    ("contrast_pairs_correct", -1, "fresh_contrast_pair_nonregression")):
            rows = self.passing()
            rows[0]["arms"]["full"]["FRESH_FRAME"][field] += change
            result = evidence.comparative_decision(rows)
            self.assertFalse(result["gates"][gate])
            self.assertFalse(result["comparative_gate_pass"])

    def test_32_four_nondecreasing_seeds_pass_three_do_not_even_with_pooled_gain(self):
        rows = self.passing()
        for index in (0,):
            rows[index]["arms"]["full"]["FRESH_FRAME"]["macro_numerator"] -= 21
        rows[4]["arms"]["gru_only"]["FRESH_FRAME"]["macro_numerator"] -= 50
        self.assertTrue(evidence.comparative_decision(rows)["comparative_gate_pass"])
        rows[1]["arms"]["full"]["FRESH_FRAME"]["macro_numerator"] -= 21
        result = evidence.comparative_decision(rows)
        self.assertTrue(result["gates"]["fresh_macro_gain_at_least_two_points"])
        self.assertFalse(result["gates"]["fresh_macro_nonregression_four_seeds"])

    def test_33_perfect_comparator_ceiling_is_no_superiority_not_an_invalid_run(self):
        result = evidence.comparative_decision(self.paired())
        self.assertFalse(result["comparative_gate_pass"])
        self.assertTrue(result["absolute_readiness"])
        self.assertTrue(result["paired_comparison"]["transfer_comparison_qualified"])
        self.assertFalse(result["gates"]["fresh_macro_gain_at_least_two_points"])

    def test_34_cold_phrase_and_exposed_regression_do_not_enter_primary_gates(self):
        rows = self.passing()
        before = evidence.comparative_decision(rows)
        for entry in rows:
            for split in ("FRESH_PHRASE", "FRESH_BOTH", "DEV", "REGRESSION"):
                entry["arms"]["full"][split].update(macro_numerator=0, all_correct=False,
                                                    correct_do=0, false_noop_proposals=999)
        after = evidence.comparative_decision(rows)
        self.assertEqual(before["gates"], after["gates"])
        self.assertFalse(after["absolute_readiness"])

    def test_35_absolute_readiness_requires_all_four_full_evaluation_strata(self):
        for split in ("REGRESSION", "FRESH_FRAME", "FRESH_PHRASE", "FRESH_BOTH"):
            rows = self.passing()
            rows[4]["arms"]["full"][split]["all_correct"] = False
            with self.subTest(split=split):
                self.assertFalse(evidence.comparative_decision(rows)["absolute_readiness"])

    def test_36_no_population_parameter_matching_or_write_authority_claim_is_created(self):
        for key in ("gate_f_passed", "automatic_operation_adoption", "memory_integration",
                    "parameter_matched", "compute_matched", "pure_core_causal_proof",
                    "superiority_population_significance", "cold_phrase_semantics_taught",
                    "c357_verdict_changed", "parent_weight_loading"):
            with self.subTest(key=key):
                self.assertFalse(self.summary["claims"][key])
        self.assertTrue(math.isfinite(self.summary["models"]["replay_max_abs_error"]))

    def test_37_maximum_error_inventory_leaves_public_summary_and_log_headroom(self):
        values = copy.deepcopy(self.values)
        rows = evidence.evaluation_rows()
        for owner in values[4]["records"]:
            for mode in ("direct", "replay"):
                for row, saved in zip(rows, owner[mode]["records"], strict=True):
                    wrong = max((label for label in evidence.LABELS if label != row["label"]), key=len)
                    saved["logits"] = [0.0] * 11
                    saved["logits"][evidence.LABELS.index(wrong)] = 1.0
                    saved["prediction"] = wrong
        summary = self.rebuild(values)
        errors = sum(len(split["errors"]) for entry in summary["metrics"]["per_seed"]
                     for arm in entry["arms"].values() for split in arm.values())
        self.assertEqual(errors, evidence.EVAL_ROWS * evidence.OWNERS)
        # Reserve 512 KiB for native source pins, test proofs and outer summary;
        # another 2 MiB covers the console's operational progress/receipt text.
        native_upper = len(evidence.blob(summary)) + 512 * 1024
        self.assertLess(native_upper, 6 * 1024 * 1024)
        self.assertLess(native_upper + 2 * 1024 * 1024, 10 * 1024 * 1024)


if __name__ == "__main__":
    unittest.main()
