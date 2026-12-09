"""Saved-evidence corruption tests; synthetic predictors, no training/checkpoint IO."""
from __future__ import annotations

import copy
import hashlib
from unittest.mock import patch
import unittest

import torch
from torch import nn

from fold_lm.v05 import text_memory_commands as commands
from fold_lm.v05 import text_memory_session as sessions
from fold_lm.v05_benchmarks import c354_command_data as data
from fold_lm.v05_benchmarks import c354_command_evidence as evidence
from fold_lm.v05_benchmarks import model_c354_text_memory_commands as science
from tests_lm.test_v05_c352_text_memory_connection import ToyText, ToyWriter, toy_stacks


class ScriptedCommand(nn.Module):
    """Explicit test double; its authored lookup is not the learned candidate."""
    def __init__(self, forced=None):
        super().__init__()
        self.forced = forced
        self.labels = {row["text"]: row["label"] for row in data.dataset()}

    def forward(self, tokens):
        logits = torch.full((len(tokens), 5), -8.0, dtype=torch.float64)
        for i, row in enumerate(tokens):
            text = bytes(x for x in row.tolist() if x < 256).decode("utf-8")
            label = self.labels[text] if self.forced is None else self.forced
            logits[i, commands.LABELS.index(label)] = 8.0
        return logits


def expected_steps(case):
    result, stage = [], 0
    for row in science.schedule(case):
        result.append(dict(label=science.STAGES[stage],
                           message=commands.message_record(science.message_for(case, row)),
                           expected_operation=row["command"]["label"]))
        stage += 1
        if row["command_index"] == 1:
            result.append(dict(label=science.STAGES[stage], message=None, expected_operation="COMMIT"))
            stage += 1
    return result


class C354CommandEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_threads = torch.get_num_threads()
        torch.set_num_threads(2)
        cls.case = science.cases()[0]
        cls.expected = expected_steps(cls.case)
        cls.good = science.trajectory(cls.case, ToyText(), toy_stacks()[0], ScriptedCommand())
        cls.oracle = science.trajectory(cls.case, ToyText(), toy_stacks()[0], ScriptedCommand(), oracle=True)
        cls.wrong = {label: science.trajectory(cls.case, ToyText(), toy_stacks()[0], ScriptedCommand(label))
                     for label in commands.LABELS}
        cls.unsupported = science.trajectory(cls.case, ToyText(force=255), toy_stacks()[0], ScriptedCommand())
        stack = toy_stacks()[0]
        stack["writer"] = ToyWriter(forced=5)
        cls.wrong_writer = science.trajectory(cls.case, ToyText(), stack, ScriptedCommand())

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.old_threads)

    def validate(self, result=None, *, oracle=False, expected=None, case=None):
        return evidence.validate_trajectory(self.case if case is None else case,
            self.good if result is None else result, self.expected if expected is None else expected, oracle=oracle)

    def mutated(self, edit, *, source=None, match=None):
        value = copy.deepcopy(self.good if source is None else source)
        edit(value)
        if match is None:
            with self.assertRaises((ValueError, TypeError, KeyError)):
                self.validate(value)
        else:
            with self.assertRaisesRegex(ValueError, match):
                self.validate(value)

    def test_01_good_candidate_and_oracle_counts_preserve_distinct_selector_work(self):
        candidate, oracle = self.validate(), self.validate(self.oracle, oracle=True)
        for result in (candidate, oracle):
            self.assertEqual((result["commands_total"], result["commands_correct"], result["noop_total"]), (8, 8, 4))
            self.assertEqual((result["actual_mutations"], result["write_slots"], result["write_slots_correct"]), (6, 4, 4))
            self.assertEqual((result["fresh_decisions"], result["fresh_decisions_correct"]), (18, 18))
            self.assertEqual((result["lease_probes"], result["stale_lease_probes"], result["current_lease_probes"]), (18, 10, 8))
            self.assertEqual(result["numeric_descriptor_checks"], 9)
            self.assertTrue(result["commands_exact"] and result["semantic_exact"] and result["lease_guards"])
            self.assertEqual(result["noop_actual_mutations"], 0)
            self.assertEqual(result["false_mutation_proposals"], 0)
            self.assertEqual(result["noop_downstream_forward_calls"], 0)
        self.assertEqual(candidate["command_selector_work"]["calls"], 8)
        self.assertEqual(oracle["command_selector_work"], dict(calls=0, rows=0, nonpadding_tokens=0))
        self.assertEqual(candidate["measured_models"], oracle["measured_models"])

    def test_02_full_family_hook_totals_include_live_probe_and_fresh_query_work(self):
        result = self.validate()
        self.assertEqual(result["measured_models"], dict(text=dict(calls=2, rows=4),
            writer=dict(calls=4, rows=4), coverage=dict(calls=26, rows=26),
            selector=dict(calls=18, rows=18), reader=dict(calls=18, rows=18)))
        self.assertEqual(result["session_work"], self.good["final_work"])
        self.assertEqual(result["operation_measured_models"]["coverage"], dict(calls=0, rows=0))

    def test_03_every_valid_wrong_command_class_is_scored_without_invalidating_evidence(self):
        for label, trajectory in self.wrong.items():
            with self.subTest(label=label):
                result = self.validate(trajectory)
                self.assertFalse(result["commands_exact"])
                self.assertLess(result["commands_correct"], result["commands_total"])
                self.assertFalse(result["semantic_exact"])
                self.assertTrue(result["lease_guards"])

    def test_04_wrong_early_scope_end_and_false_noop_mutations_are_visible(self):
        result = self.validate(self.wrong["END_SCOPE"])
        self.assertEqual(result["false_mutation_proposals"], 4)
        self.assertEqual(result["noop_actual_mutations"], 1)
        self.assertEqual(result["actual_mutations"], 1)
        self.assertEqual(result["measured_models"]["text"]["calls"], 0)
        self.assertEqual(result["stale_lease_probes"], 4)
        asserted = self.validate(self.wrong["ASSERT"])
        self.assertEqual(asserted["noop_actual_mutations"], 2)
        self.assertGreater(asserted["noop_downstream_forward_calls"], 0)

    def test_05_unsupported_extraction_and_wrong_writer_are_semantic_results(self):
        unsupported = self.validate(self.unsupported)
        self.assertTrue(unsupported["commands_exact"])
        self.assertFalse(unsupported["semantic_exact"])
        self.assertEqual(unsupported["measured_models"]["writer"]["calls"], 0)
        wrong = self.validate(self.wrong_writer)
        self.assertTrue(wrong["commands_exact"])
        self.assertFalse(wrong["semantic_exact"])
        self.assertLess(wrong["write_slots_correct"], wrong["write_slots"])

    def test_06_saved_validation_cannot_forward_restore_or_invoke_live_dispatch(self):
        def forbidden(*_args, **_kwargs):
            raise AssertionError("saved verifier entered a model/live session")
        with patch.object(nn.Module, "__call__", forbidden), \
             patch.object(sessions.TextMemorySession, "restore", forbidden), \
             patch.object(commands, "dispatch", forbidden), \
             patch.object(commands, "oracle_dispatch", forbidden), \
             patch.object(commands.selector, "predict", forbidden):
            self.assertTrue(self.validate()["semantic_exact"])
            self.assertFalse(self.validate(self.wrong["END_SCOPE"])["commands_exact"])

    def test_07_unicode_stress_case_uses_actual_byte_prompts_and_provenance(self):
        case = science.cases()[-1]
        trajectory = science.trajectory(case, ToyText(), toy_stacks()[0], ScriptedCommand())
        result = self.validate(trajectory, expected=expected_steps(case), case=case)
        self.assertTrue(result["semantic_exact"])
        self.assertGreater(result["session_work"]["text_nonpadding_tokens"], self.validate()["session_work"]["text_nonpadding_tokens"])

    def test_08_missing_extra_or_reordered_steps_are_rejected(self):
        self.mutated(lambda x: x["steps"].pop())
        self.mutated(lambda x: x["steps"].append(copy.deepcopy(x["steps"][0])))
        self.mutated(lambda x: x["steps"].reverse())

    def test_09_expected_schedule_cannot_move_replacement_payload_into_early_input(self):
        expected = copy.deepcopy(self.expected)
        expected[0]["message"]["observation"]["text"] = expected[4]["message"]["observation"]["text"]
        with self.assertRaisesRegex(ValueError, "prospective payload"):
            self.validate(expected=expected)
        expected = copy.deepcopy(self.expected)
        expected[0]["expected_operation"] = "ASSERT"
        with self.assertRaisesRegex(ValueError, "registered step order"):
            self.validate(expected=expected)

    def test_10_selection_logits_must_be_finite_and_class_is_full_argmax(self):
        self.mutated(lambda x: x["steps"][0]["command_result"]["selection"]["logits"].__setitem__(0, float("nan")))
        self.mutated(lambda x: x["steps"][0]["command_result"]["selection"].__setitem__("prediction", "ASSERT"), match="full argmax")
        self.mutated(lambda x: x["steps"][0]["command_result"]["selection"].__setitem__("logits", [0] * 5))

    def test_11_prediction_selection_and_origin_cannot_disagree(self):
        self.mutated(lambda x: x["steps"][0]["command_result"].__setitem__("prediction", "ASSERT"), match="adoption")
        self.mutated(lambda x: x["steps"][0]["command_result"].__setitem__("origin", "oracle"))
        with self.assertRaises(ValueError):
            self.validate(self.good, oracle=True)
        with self.assertRaises(ValueError):
            self.validate(self.oracle)

    def test_12_selector_calls_rows_and_utf8_tokens_are_exact(self):
        for key, value in (("calls", 0), ("rows", 2), ("nonpadding_tokens", 1), ("calls", True)):
            self.mutated(lambda x, k=key, v=value: x["steps"][0]["command_result"]["selection"].__setitem__(k, v))

    def test_13_extra_missing_record_fields_are_rejected(self):
        self.mutated(lambda x: x.__setitem__("gold", True))
        self.mutated(lambda x: x["steps"][0]["command_result"].pop("after"))
        self.mutated(lambda x: x["steps"][0]["command_result"]["selection"].__setitem__("target", "NOOP"))

    def test_14_snapshot_hash_and_count_are_checked_against_canonical_state(self):
        self.mutated(lambda x: x["steps"][1]["command_result"]["after"].__setitem__("checkpoint_sha256", "0" * 64))
        self.mutated(lambda x: x["steps"][1]["command_result"]["after"].__setitem__("checkpoint_bytes", 1))
        self.mutated(lambda x: x["steps"][1]["command_result"]["after"].__setitem__("operation_count", 1))

    def test_15_self_consistent_rehashed_wrong_state_is_not_accepted(self):
        def change(value):
            snap = value["steps"][2]["command_result"]["after"]
            snap["state"]["h2"]["W"]["values"][0][0] += .25
            raw = evidence.blob(dict(schema=sessions.SCHEMA, names=value["names"], binding=value["binding"],
                state=snap["state"], observations=snap["observations"], source_index=snap["source_index"]))
            snap.update(checkpoint_bytes=len(raw), checkpoint_sha256=hashlib.sha256(raw).hexdigest())
        self.mutated(change, match="actual replay")

    def test_16_observations_source_index_and_clocks_must_match_actual_offers(self):
        self.mutated(lambda x: x["steps"][1]["command_result"]["after"]["observations"][0].__setitem__("text", "wrong"))
        self.mutated(lambda x: next(iter(x["steps"][1]["command_result"]["after"]["source_index"].values())).__setitem__("bytes", 0))
        self.mutated(lambda x: x["steps"][1]["command_result"]["after"]["state"].__setitem__("evidence_time", True))

    def test_17_extraction_input_digest_prompts_and_byte_predictions_are_bound(self):
        self.mutated(lambda x: x["steps"][1]["command_result"]["extraction"].__setitem__("input_sha256", "0" * 64))
        self.mutated(lambda x: x["steps"][1]["command_result"]["extraction"]["prompts"].reverse())
        self.mutated(lambda x: x["steps"][1]["command_result"]["extraction"]["predictions"].__setitem__(0, 49))

    def test_18_actual_writer_class_and_trusted_envelope_cannot_be_repaired(self):
        self.mutated(lambda x: x["steps"][1]["command_result"]["operations"][0].__setitem__("writer_class", 5))
        self.mutated(lambda x: x["steps"][1]["command_result"]["operations"][0]["proposed"].__setitem__("evidence_time", 1))
        self.mutated(lambda x: x["steps"][1]["command_result"]["operations"][0]["proposed"].__setitem__("source_id", "gold-source"))

    def test_19_unsupported_byte_cannot_claim_a_writer_or_mutation(self):
        self.mutated(lambda x: x["steps"][1]["command_result"]["operations"][0].__setitem__("calls", 1), source=self.unsupported)
        self.mutated(lambda x: x["steps"][1]["command_result"]["operations"][0].__setitem__("writer_class", 0), source=self.unsupported)

    def test_20_semantic_rejection_reason_is_recomputed_from_actual_state(self):
        self.mutated(lambda x: x["steps"][1]["command_result"]["operations"][0].__setitem__("reason", "invented rejection"),
                     source=self.wrong["ASSERT"])
        self.mutated(lambda x: x["steps"][1]["command_result"].__setitem__("rejection_reason", None),
                     source=self.wrong["END_SCOPE"])

    def test_21_noop_and_ended_scope_cannot_hide_model_work_or_publication(self):
        self.mutated(lambda x: x["steps"][0]["command_result"]["measured_models"]["text"].update(calls=1, rows=2))
        self.mutated(lambda x: x["steps"][0]["command_result"]["after"].__setitem__("generation", 1))
        self.mutated(lambda x: x["steps"][1]["command_result"]["measured_models"]["writer"].update(calls=1, rows=1),
                     source=self.wrong["END_SCOPE"])

    def test_22_work_delta_and_operation_hooks_are_exact(self):
        self.mutated(lambda x: x["steps"][1]["command_result"]["session_work"].__setitem__("writer_calls", 1))
        self.mutated(lambda x: x["steps"][1]["command_result"]["measured_models"]["text"].update(calls=2, rows=4))
        self.mutated(lambda x: x["steps"][1]["command_result"]["measured_models"]["writer"].update(calls=True, rows=2))

    def test_23_prebound_stale_lease_must_stop_before_downstream_work(self):
        self.mutated(lambda x: x["steps"][1]["lease_probes"][0].__setitem__("status", "CURRENT"))
        self.mutated(lambda x: x["steps"][1]["lease_probes"][0]["trace"].append("coverage"))
        self.mutated(lambda x: x["steps"][1]["lease_probes"][0].__setitem__("bank_reads", 1))

    def test_24_unchanged_lease_must_match_the_fresh_query(self):
        self.mutated(lambda x: x["steps"][3]["lease_probes"][0]["result"].__setitem__("answer", 2))
        self.mutated(lambda x: x["steps"][0]["lease_probes"].reverse())

    def test_25_numeric_common_mode_corruption_is_rejected_from_factor_descriptors(self):
        def change(value):
            snap = value["steps"][2]["snapshot"]
            snap["numeric_value"][0] = .123
            snap["numeric_reference"][0] = .123
        self.mutated(change, match="numeric descriptor")
        self.mutated(lambda x: x["steps"][2]["snapshot"].__setitem__("numeric_error", .01))

    def test_26_query_trace_export_and_provenance_must_follow_replayed_state(self):
        self.mutated(lambda x: x["steps"][1]["snapshot"]["records"][0].__setitem__("source", "different-source"))
        self.mutated(lambda x: x["steps"][1]["snapshot"]["decisions"][0]["trace"].pop())
        self.mutated(lambda x: x["steps"][1]["snapshot"]["export_bindings"][0].__setitem__("relation_key", "alpha-class-2"))

    def test_27_valid_wrong_reader_answer_changes_accuracy_without_becoming_integrity_error(self):
        result = copy.deepcopy(self.good)
        result["steps"][1]["snapshot"]["decisions"][0]["result"]["answer"] = 2
        metrics = self.validate(result)
        self.assertTrue(metrics["commands_exact"])
        self.assertFalse(metrics["semantic_exact"])
        self.assertEqual(metrics["fresh_decisions_correct"], 17)

    def test_28_final_and_between_step_work_cannot_omit_live_query_calls(self):
        self.mutated(lambda x: x["final_work"].__setitem__("coverage_calls", 0))
        self.mutated(lambda x: x["steps"][0]["work_after_queries"].__setitem__("coverage_calls", 2))
        self.mutated(lambda x: x["steps"][1]["command_result"]["before"]["work"].__setitem__("bank_reads", 1))

    def test_29_binding_namespace_and_schema_are_validated_without_loading_models(self):
        self.mutated(lambda x: x["names"].reverse())
        self.mutated(lambda x: x["binding"].__setitem__("bridge_sha256", "0" * 64))
        self.mutated(lambda x: x["binding"]["models"].__setitem__("text", "bad"))
        self.mutated(lambda x: x["steps"][0]["command_result"].__setitem__("schema", "unknown"))

    def test_30_duplicate_missing_operations_and_implicit_maintenance_are_rejected(self):
        self.mutated(lambda x: x["steps"][1]["command_result"]["operations"].append(
            copy.deepcopy(x["steps"][1]["command_result"]["operations"][0])))
        self.mutated(lambda x: x["steps"][1]["command_result"]["operations"].pop())
        self.mutated(lambda x: x["steps"][2]["command_result"].__setitem__("origin", "learned"))


if __name__ == "__main__":
    unittest.main()
