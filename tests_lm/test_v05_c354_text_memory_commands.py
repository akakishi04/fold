"""Command-dispatch contracts using toy predictors and the real accepted session.

No accepted weights, training or scientific cohort is opened by this module.
Mutant predictions exercise the exact operation they propose; oracle correction
would make several of these contracts fail.
"""
from __future__ import annotations

import copy
from dataclasses import fields, replace
import hashlib
import json
import unittest
from unittest.mock import patch

import torch
from torch import nn

from fold_lm.v05 import text_memory_commands as commands
from fold_lm.v05 import text_memory_session as persisted
from fold_lm.v05_benchmarks import model_c352_text_memory_connection as pilot
from tests_lm.test_v05_c352_text_memory_connection import ToyText, ToyWriter, toy_stacks


class ConstantCommand(nn.Module):
    def __init__(self, label):
        super().__init__()
        scores = torch.full((5,), -9.0, dtype=torch.float64)
        scores[commands.LABELS.index(label)] = 9.0
        self.register_buffer("scores", scores)
        self.seen = []

    def forward(self, tokens):
        self.seen.append(tokens.detach().clone())
        return self.scores.unsqueeze(0).expand(len(tokens), -1)


class C354TextMemoryCommandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_threads = torch.get_num_threads()
        torch.set_num_threads(2)
        cls.d = pilot.dependencies()
        cls.case = pilot.cases()[0]

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.old_threads)

    def setUp(self):
        self.session = self.make()

    def make(self, *, text_force=None, writer_force=None, case=None):
        case = self.case if case is None else case
        text, stack = ToyText(force=text_force), toy_stacks()[0]
        stack["writer"] = ToyWriter(forced=writer_force)
        names = pilot.observation(case, "initial").names
        binding = persisted.binding_for(text, stack, deps=self.d)
        return persisted.TextMemorySession(text, stack, names, binding, deps=self.d)

    def message(self, text="please update the record", *, stamp=1, phase="initial", case=None, source=None):
        case = self.case if case is None else case
        event = replace(pilot.observation(case, phase),
                        source_id=f"message:{stamp}" if source is None else source)
        return commands.Message(text, event, stamp)

    def act(self, kind, *, session=None, stamp=1, phase="initial", text="please update the record"):
        current = self.session if session is None else session
        return commands.dispatch(current, self.message(text, stamp=stamp, phase=phase), ConstantCommand(kind))

    def prime(self):
        self.act("ASSERT")
        commands.commit_maintenance(self.session)

    def test_01_message_has_no_expected_operation_or_lifecycle_field(self):
        self.assertEqual([f.name for f in fields(commands.Message)],
                         ["command_text", "observation", "evidence_time"])
        row = commands.message_record(self.message())
        self.assertEqual(set(row), {"command_text", "observation", "evidence_time"})
        self.assertEqual(set(row["observation"]), {"text", "names", "source_id"})
        self.assertEqual(row["observation"]["text"], pilot.observation(self.case, "initial").text)

    def test_02_actual_assert_prediction_drives_unchanged_writer_and_memory(self):
        result = self.act("ASSERT", text="do not replace this quoted command")
        self.assertEqual(result["prediction"], "ASSERT")
        self.assertEqual(result["outcome"], "APPLIED")
        self.assertEqual([row["proposed"]["kind"] for row in result["operations"]], ["ASSERT", "ASSERT"])
        self.assertEqual(result["after"]["state"]["memory_revision"], 2)
        self.assertEqual(result["after"]["generation"], 2)
        self.assertEqual(result["extraction"]["predictions"], [48, 49])
        self.assertEqual(result["measured_models"]["text"], {"calls": 1, "rows": 2})
        self.assertEqual(result["measured_models"]["writer"], {"calls": 2, "rows": 2})

    def test_03_actual_replace_changes_values_without_source_text_repair(self):
        self.prime()
        result = self.act("REPLACE", stamp=4, phase="replacement", text="record this statement")
        self.assertEqual(result["outcome"], "APPLIED")
        self.assertEqual([row["proposed"]["kind"] for row in result["operations"]], ["REPLACE", "REPLACE"])
        self.assertEqual(result["after"]["state"]["evidence_time"], 5)
        self.assertEqual(result["after"]["state"]["h2"]["factors"][1]["relation_key"], "beta-class-2")
        self.assertEqual(result["after"]["observations"][-1]["source_id"], "message:4")

    def test_04_retract_uses_trusted_source_and_time_with_no_value_or_writer_forward(self):
        self.prime()
        result = self.act("RETRACT", stamp=10)
        self.assertEqual(result["outcome"], "APPLIED")
        proposed = result["operations"][0]["proposed"]
        self.assertEqual((proposed["kind"], proposed["source_id"], proposed["evidence_time"]),
                         ("RETRACT", "message:10", 10))
        self.assertEqual(result["after"]["state"]["tombstones"], [["project", "beta"]])
        self.assertIsNone(result["extraction"])
        self.assertTrue(all(v == {"calls": 0, "rows": 0} for v in result["measured_models"].values()))

    def test_05_end_scope_rejects_live_observed_memory_then_accepts_after_retract(self):
        self.prime()
        rejected = self.act("END_SCOPE", stamp=4)
        self.assertEqual(rejected["outcome"], "REJECTED")
        self.assertEqual(rejected["operations"][0]["reason"], "cannot END_SCOPE while observed records remain in scope")
        self.assertEqual(rejected["before"]["state"], rejected["after"]["state"])
        self.assertEqual(rejected["after"]["generation"], rejected["before"]["generation"] + 1)
        self.act("RETRACT", stamp=7)
        ended = self.act("END_SCOPE", stamp=10)
        self.assertEqual(ended["outcome"], "APPLIED")
        self.assertEqual(ended["after"]["state"]["ended_scopes"], ["project"])
        self.assertEqual(ended["after"]["state"]["tombstones"], [])

    def test_06_noop_preserves_checkpoint_work_history_and_current_leases_at_every_state(self):
        actions = (None, "ASSERT", "COMMIT", "REPLACE", "RETRACT", "END_SCOPE")
        stamp = 1
        for operation in actions:
            if operation == "COMMIT":
                commands.commit_maintenance(self.session)
            elif operation is not None:
                self.act(operation, stamp=stamp, phase="replacement" if operation == "REPLACE" else "initial")
                stamp += 3
            lease = self.session.bind("alpha")
            raw = self.session.checkpoint()
            result = self.act("NOOP", stamp=stamp)
            stamp += 3
            self.assertEqual(result["outcome"], "NOOP")
            self.assertEqual(result["before"], result["after"])
            self.assertEqual(raw, self.session.checkpoint())
            self.assertEqual(result["operations"], [])
            self.assertEqual(result["session_work"], {})
            self.assertTrue(all(v == {"calls": 0, "rows": 0} for v in result["measured_models"].values()))
            self.assertEqual(self.session.execute(lease).status, "CURRENT")

    def test_07_selector_receives_only_command_bytes_and_value_encoder_keeps_original_prompt(self):
        policy = ConstantCommand("ASSERT")
        message = self.message("日本語の命令を記録してください")
        original = commands.selector.predict
        with patch.object(commands.selector, "predict", wraps=original) as predict:
            result = commands.dispatch(self.session, message, policy)
        predict.assert_called_once_with(policy, message.command_text)
        self.assertEqual(len(policy.seen), 1)
        self.assertEqual(policy.seen[0].shape, (1, 128))
        seen_text = bytes(v for v in policy.seen[0][0].tolist() if v < 256).decode("utf-8")
        self.assertEqual(seen_text, message.command_text)
        self.assertEqual(result["extraction"]["prompts"], list(pilot.observation_prompts(message.observation)))
        self.assertEqual(self.session.text_model.seen[0].shape, (2, 64))

    def test_08_oracle_uses_same_operation_dispatch_without_selector(self):
        with patch.object(commands.selector, "predict", side_effect=AssertionError("oracle called selector")):
            result = commands.oracle_dispatch(self.session, self.message(), "ASSERT")
        self.assertEqual(result["origin"], "oracle")
        self.assertIsNone(result["selection"])
        self.assertEqual(result["outcome"], "APPLIED")
        self.assertEqual(result["measured_models"]["text"]["rows"], 2)

    def test_09_correct_selector_chain_matches_independent_oracle_without_copying_states(self):
        oracle = self.make()
        sequence = ("NOOP", "ASSERT", "COMMIT", "NOOP", "REPLACE", "NOOP", "RETRACT", "END_SCOPE", "NOOP")
        index = 0
        for kind in sequence:
            if kind == "COMMIT":
                left = commands.commit_maintenance(self.session)
                right = commands.commit_maintenance(oracle)
            else:
                message = self.message(stamp=1 + 3 * index,
                                       phase="replacement" if index >= 3 else "initial")
                left = commands.dispatch(self.session, message, ConstantCommand(kind))
                right = commands.oracle_dispatch(oracle, message, kind)
                index += 1
            self.assertEqual(left["before"], right["before"])
            self.assertEqual(left["after"], right["after"])
            self.assertEqual(left["operations"], right["operations"])
            self.assertEqual(left["measured_models"], right["measured_models"])
            self.assertEqual(self.session.checkpoint(), oracle.checkpoint())
            self.assertIsNot(self.session.state, oracle.state)

    def test_10_wrong_mutating_class_is_not_replaced_by_the_expected_command(self):
        result = self.act("REPLACE", text="assert this new observation")
        self.assertEqual(result["prediction"], "REPLACE")
        self.assertEqual(result["outcome"], "REJECTED")
        self.assertEqual([row["proposed"]["kind"] for row in result["operations"]], ["REPLACE", "REPLACE"])
        self.assertEqual(result["after"]["state"]["memory_revision"], 0)
        self.assertEqual(len(result["after"]["observations"]), 1)
        self.assertEqual(result["after"]["generation"], 1)

    def test_11_wrong_noop_class_does_not_apply_a_command_that_mentions_assert(self):
        result = self.act("NOOP", text="assert this observation now")
        self.assertEqual(result["prediction"], "NOOP")
        self.assertEqual(result["before"], result["after"])
        self.assertEqual(self.session.text_model.seen, [])

    def test_12_wrong_end_scope_then_later_mutations_are_semantic_rejections(self):
        early = self.act("END_SCOPE", text="add this observation")
        self.assertEqual(early["outcome"], "APPLIED")
        for i, kind in enumerate(("ASSERT", "REPLACE", "RETRACT", "END_SCOPE"), 1):
            lease = self.session.bind("alpha")
            result = self.act(kind, stamp=1 + 3 * i)
            self.assertEqual(result["outcome"], "REJECTED")
            self.assertEqual(result["rejection_reason"], "OUT_OF_SCOPE")
            self.assertEqual(result["before"], result["after"])
            self.assertIsNone(result["extraction"])
            self.assertTrue(all(v == {"calls": 0, "rows": 0} for v in result["measured_models"].values()))
            self.assertEqual(self.session.execute(lease).status, "CURRENT")

    def test_13_missing_retract_and_duplicate_assert_are_scored_not_execution_errors(self):
        result = self.act("RETRACT")
        self.assertEqual(result["outcome"], "REJECTED")
        self.assertEqual(result["operations"][0]["reason"], "RETRACT requires a live observed factor")
        self.act("ASSERT", stamp=4)
        duplicate = self.act("ASSERT", stamp=7)
        self.assertEqual(duplicate["outcome"], "REJECTED")
        self.assertEqual(len(duplicate["operations"]), 2)
        self.assertTrue(all(r["reason"] == "ASSERT requires a fresh factor_id in scope"
                            for r in duplicate["operations"]))

    def test_14_unsupported_value_predictions_stay_rejected_without_writer_or_truth_repair(self):
        session = self.make(text_force=255)
        result = self.act("ASSERT", session=session)
        self.assertEqual(result["outcome"], "REJECTED")
        self.assertEqual(result["extraction"]["predictions"], [255, 255])
        self.assertTrue(all(row["status"] == "UNSUPPORTED_VALUE_BYTE" for row in result["operations"]))
        self.assertEqual(result["measured_models"]["writer"], {"calls": 0, "rows": 0})
        self.assertEqual(result["after"]["state"]["memory_revision"], 0)
        self.assertEqual(len(result["after"]["observations"]), 1)

    def test_15_wrong_writer_factor_is_applied_and_reported_without_gold_repair(self):
        session = self.make(writer_force=5)
        result = self.act("ASSERT", session=session)
        self.assertEqual(result["outcome"], "PARTIAL")
        self.assertEqual([x["writer_class"] for x in result["operations"]], [5, 5])
        self.assertEqual([x["status"] for x in result["operations"]], ["APPLIED", "OPERATION_REJECTED"])
        self.assertEqual(result["after"]["state"]["hot_records"][0]["factor_id"], "beta")

    def test_16_unexpected_numeric_or_bank_error_is_not_hidden_as_prediction_failure(self):
        self.prime()
        before = commands.snapshot(self.session)
        for kind in ("RETRACT", "END_SCOPE", "REPLACE"):
            with self.subTest(kind=kind):
                with patch.object(self.session.bank, "apply", side_effect=ValueError("non-finite numeric defect")):
                    with self.assertRaisesRegex(ValueError, "numeric defect"):
                        self.act(kind, stamp=7)
                self.assertEqual(commands.snapshot(self.session), before)

    def test_17_unexpected_second_writer_failure_publishes_no_partial_observation(self):
        before = commands.snapshot(self.session)
        original = pilot.writer_prediction
        def broken(writer, byte, role):
            if role == 1:
                raise RuntimeError("writer implementation failure")
            return original(writer, byte, role)
        with patch.object(pilot, "writer_prediction", side_effect=broken):
            with self.assertRaisesRegex(RuntimeError, "implementation failure"):
                self.act("ASSERT")
        self.assertEqual(commands.snapshot(self.session), before)

    def test_18_invalid_selector_shapes_and_nonfinite_outputs_fail_before_mutation(self):
        class Bad(nn.Module):
            def __init__(self, value):
                super().__init__()
                self.value = value
            def forward(self, _tokens):
                return self.value
        before = commands.snapshot(self.session)
        for logits in (torch.zeros((1, 4), dtype=torch.float64),
                       torch.full((1, 5), float("nan"), dtype=torch.float64),
                       torch.zeros((2, 5), dtype=torch.float64)):
            with self.assertRaises((ValueError, TypeError)):
                commands.dispatch(self.session, self.message(), Bad(logits))
            self.assertEqual(commands.snapshot(self.session), before)

    def test_19_prediction_must_equal_first_full_class_argmax(self):
        record = dict(logits=[0.0, 1.0, 0.0, 0.0, 0.0], prediction="ASSERT",
                      calls=1, rows=1, nonpadding_tokens=len(self.message().command_text.encode()) + 2)
        with patch.object(commands.selector, "predict", return_value=record):
            with self.assertRaisesRegex(ValueError, "actual first argmax"):
                commands.dispatch(self.session, self.message(), ConstantCommand("ASSERT"))
        record["logits"] = [0.0] * 5
        with patch.object(commands.selector, "predict", return_value=record):
            result = commands.dispatch(self.session, self.message(), ConstantCommand("ASSERT"))
        self.assertEqual(result["prediction"], "ASSERT")

    def test_20_selector_work_and_record_schema_cannot_be_fabricated_by_a_valid_class(self):
        base = dict(logits=[1.0, 0.0, 0.0, 0.0, 0.0], prediction="ASSERT",
                    calls=1, rows=1, nonpadding_tokens=len(self.message().command_text.encode()) + 2)
        mutations = ({"calls": 0}, {"calls": True}, {"rows": 2}, {"nonpadding_tokens": 0},
                     {"gold": "ASSERT"}, {"logits": [1, 0, 0, 0, 0]}, {"prediction": "COMMIT"})
        before = commands.snapshot(self.session)
        for change in mutations:
            with patch.object(commands.selector, "predict", return_value={**base, **change}):
                with self.assertRaises(ValueError):
                    commands.dispatch(self.session, self.message(), ConstantCommand("ASSERT"))
            self.assertEqual(commands.snapshot(self.session), before)

    def test_21_envelope_namespace_and_time_fail_before_selector_or_downstream_models(self):
        self.prime()
        wrong_case = pilot.cases()[-1]
        messages = (self.message(stamp=1), self.message(stamp=2),
                    self.message(stamp=10, case=wrong_case), self.message(stamp=10, source="message:1"))
        before = commands.snapshot(self.session)
        for message in messages:
            with patch.object(commands.selector, "predict", side_effect=AssertionError("should not infer")):
                with self.assertRaises(ValueError):
                    commands.dispatch(self.session, message, ConstantCommand("NOOP"))
            self.assertEqual(commands.snapshot(self.session), before)

    def test_22_message_rejects_bad_command_payload_and_time_even_for_noop(self):
        message = self.message()
        for text in ("", " ", "a\x00b", "a" * 127, "甲" * 43):
            with self.assertRaises(ValueError):
                replace(message, command_text=text)
        for stamp in (True, 0, -1, 2**53 - 1, 1.0):
            with self.assertRaises(ValueError):
                replace(message, evidence_time=stamp)
        for observation in (None, {"text": "aa=0;bb=1"},
                            replace(message.observation, text="x" * 64),
                            replace(message.observation, source_id="source\x00bad")):
            with self.assertRaises((ValueError, TypeError)):
                replace(message, observation=observation)

    def test_23_message_boundary_allows_full_utf8_bytes_and_maximum_two_tick_time(self):
        message = self.message("甲" * 42, stamp=2**53 - 2)
        result = commands.dispatch(self.session, message, ConstantCommand("ASSERT"))
        self.assertEqual(result["selection"]["nonpadding_tokens"], 128)
        self.assertEqual(result["after"]["state"]["evidence_time"], 2**53 - 1)

    def test_24_result_is_detached_and_snapshot_hash_matches_c353_checkpoint(self):
        result = self.act("ASSERT")
        raw = self.session.checkpoint()
        self.assertEqual(result["after"]["checkpoint_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["after"]["checkpoint_bytes"], len(raw))
        self.assertEqual(result["after"]["state"], json.loads(raw)["state"])
        result["after"]["observations"][0]["text"] = "mutated audit record"
        result["operations"][0]["writer_class"] = 99
        result["selection"]["logits"][0] = -999.0
        self.assertEqual(self.session.checkpoint(), raw)
        self.assertEqual(self.session.operations[0]["writer_class"], 0)

    def test_25_commit_is_explicit_maintenance_and_invalidates_prior_requests(self):
        self.act("ASSERT")
        lease = self.session.bind("alpha")
        with patch.object(commands.selector, "predict", side_effect=AssertionError("commit classified")):
            result = commands.commit_maintenance(self.session)
        self.assertEqual((result["origin"], result["prediction"], result["outcome"]),
                         ("maintenance", "COMMIT", "COMMITTED"))
        self.assertIsNone(result["message"])
        self.assertIsNone(result["selection"])
        self.assertTrue(all(v == {"calls": 0, "rows": 0} for v in result["measured_models"].values()))
        self.assertEqual(self.session.execute(lease).status, "STALE_REQUEST")

    def test_26_actual_mutations_and_semantic_rejections_report_their_real_lease_effect(self):
        for kind in ("ASSERT", "REPLACE", "RETRACT", "END_SCOPE"):
            with self.subTest(kind=kind):
                session = self.make()
                lease = session.bind("alpha")
                result = self.act(kind, session=session)
                self.assertGreater(result["after"]["generation"], result["before"]["generation"])
                rejected = session.execute(lease)
                self.assertEqual(rejected.status, "STALE_REQUEST")
                self.assertEqual(rejected.trace, ("freshness",))
                self.assertEqual(rejected.bank_reads, 0)

    def test_27_classification_error_does_not_change_oracle_or_share_runtime_state(self):
        oracle = self.make()
        right = commands.oracle_dispatch(oracle, self.message(), "ASSERT")
        left = self.act("NOOP")
        self.assertNotEqual(left["after"]["state"], right["after"]["state"])
        self.assertEqual(len(oracle.state.hot_records), 2)
        self.assertEqual(len(self.session.state.hot_records), 0)
        self.assertIsNot(self.session.bank, oracle.bank)

    def test_28_command_trace_counts_only_actual_work_and_never_query_models(self):
        before = copy.deepcopy(self.session.work)
        result = self.act("ASSERT")
        self.assertEqual(result["session_work"], dict(self.session.work - before))
        self.assertEqual(result["session_work"]["text_calls"], 1)
        self.assertEqual(result["session_work"]["writer_calls"], 2)
        self.assertEqual(result["session_work"]["state_publications"], 2)
        for family in ("coverage", "selector", "reader"):
            self.assertEqual(result["measured_models"][family], {"calls": 0, "rows": 0})
        self.assertEqual(set(result), {"schema", "origin", "message", "prediction", "selection", "outcome",
                                     "rejection_reason", "before", "after", "operations", "extraction",
                                     "session_work", "measured_models"})


if __name__ == "__main__":
    unittest.main()
