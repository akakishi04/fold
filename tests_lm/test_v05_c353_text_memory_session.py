"""Synthetic persistence contracts for the real typed memory/session runtime.

No accepted checkpoint is opened and no training or scientific cohort is run.
Toy neural predictors exercise actual frozen adapter/Writer/dispatch mechanics.
"""
from __future__ import annotations

import copy
from dataclasses import asdict, replace
import hashlib
import json
import unittest
from unittest.mock import patch

import torch
from torch import nn

from fold_lm.v05 import text_memory_session as persisted
from fold_lm.v05_benchmarks import model_c352_text_memory_connection as pilot
from tests_lm.test_v05_c352_text_memory_connection import ToyText, ToyWriter, toy_stacks


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class C353TextMemorySessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_threads = torch.get_num_threads()
        torch.set_num_threads(2)
        cls.d = pilot.dependencies()
        cls.fixture = (pilot.cases()[0], pilot.cases()[-1])

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.old_threads)

    def setUp(self):
        self.case = self.fixture[0]
        self.current = self.make()

    def make(self, case=None, *, text_force=None, writer_force=None):
        case = self.case if case is None else case
        text, stack = ToyText(force=text_force), toy_stacks()[0]
        stack["writer"] = ToyWriter(forced=writer_force)
        names = pilot.observation(case, "initial").names
        binding = persisted.binding_for(text, stack, deps=self.d)
        return persisted.TextMemorySession(text, stack, names, binding, deps=self.d)

    def act(self, session, index, case=None):
        case = self.case if case is None else case
        if index in (0, 2):
            phase = "initial" if index == 0 else "replacement"
            return session.observe(pilot.observation(case, phase), phase, evidence_time=index + 1)
        return (session.commit if index == 1 else session.retract if index == 3 else session.end_scope)()

    def advance(self, session=None, through=1):
        session = self.current if session is None else session
        for index in range(through + 1):
            self.act(session, index)
        return session

    def restore(self, session=None, raw=None):
        session = self.current if session is None else session
        raw = session.checkpoint() if raw is None else raw
        return persisted.TextMemorySession.restore(raw, sha(raw), session.text_model, session.stack,
                                                  session.names, session.binding, deps=self.d)

    def decode(self, payload):
        raw = persisted.blob(payload)
        return persisted.decode_checkpoint(raw, sha(raw), self.current.binding,
                                           expected_names=self.current.names, deps=self.d)

    def payload(self, through=1):
        self.advance(through=through)
        return json.loads(self.current.checkpoint())

    def compare(self, left, right):
        self.assertEqual(persisted.state_record(left.state), persisted.state_record(right.state))
        self.assertEqual(left.bank.to_memory_state(left.state), right.bank.to_memory_state(right.state))
        self.assertEqual([asdict(left.query(query)) for query in pilot.FACTORS],
                         [asdict(right.query(query)) for query in pilot.FACTORS])
        self.assertTrue(torch.equal(left.bank.read(left.state).value, right.bank.read(right.state).value))

    def test_01_unchanged_c352_lifecycle_parity_including_semantic_negatives(self):
        for case in self.fixture:
            for text_force, writer_force in ((None, None), (255, None), (50, None), (None, 5)):
                with self.subTest(case=case["case_id"], text=text_force, writer=writer_force):
                    current = self.make(case, text_force=text_force, writer_force=writer_force)
                    stack = toy_stacks()[0]
                    stack["writer"] = ToyWriter(forced=writer_force)
                    reference = pilot.World(stack, deps=self.d)
                    for index in range(5):
                        result = self.act(current, index, case)
                        if index in (0, 2):
                            phase = "initial" if index == 0 else "replacement"
                            reference.write(pilot.observation(case, phase), result["extraction"]["predictions"], phase)
                        else:
                            (reference.commit if index == 1 else reference.withdraw if index == 3
                             else reference.end_scope)()
                        self.assertEqual(persisted.state_record(current.state), persisted.state_record(reference.state))
                        self.assertEqual(current.operations, reference.operations)
                        self.assertEqual(current.session.generation, reference.session.generation)
                        for query in pilot.FACTORS:
                            expected = reference._call(reference.session.bind(query))
                            self.assertEqual(asdict(current.query(query)), asdict(expected))

    def test_02_all_five_cuts_continue_like_uninterrupted_state_and_operations(self):
        for case in self.fixture:
            for cut in range(5):
                with self.subTest(case=case["case_id"], cut=cut):
                    current = self.make(case)
                    for index in range(cut + 1):
                        self.act(current, index, case)
                    restored = self.restore(current)
                    self.compare(current, restored)
                    self.assertEqual(restored.observations, current.observations)
                    prefix_count = len(current.operations)
                    for index in range(cut + 1, 5):
                        self.act(current, index, case)
                        self.act(restored, index, case)
                        self.compare(current, restored)
                        self.assertEqual(current.operations[prefix_count:], restored.operations)

    def test_03_checkpoint_decode_restore_never_forward_or_replay_old_text(self):
        self.advance()
        before = (len(self.current.text_model.seen), self.current.stack["writer"].calls)
        with patch.object(nn.Module, "_call_impl", side_effect=AssertionError("neural forward")), \
             patch.object(pilot, "extract_values", side_effect=AssertionError("text inference")), \
             patch.object(pilot, "writer_prediction", side_effect=AssertionError("Writer inference")), \
             patch.object(persisted.memory, "apply_memory_op", side_effect=AssertionError("operation replay")):
            raw = self.current.checkpoint()
            decoded = persisted.decode_checkpoint(raw, sha(raw), self.current.binding, deps=self.d)
            restored = self.restore(raw=raw)
        self.assertEqual(persisted.state_record(decoded.state), persisted.state_record(restored.state))
        self.assertEqual(before, (len(self.current.text_model.seen), self.current.stack["writer"].calls))
        self.assertEqual(restored.work, {})

    def test_04_stale_and_foreign_requests_stop_before_any_downstream_work(self):
        self.advance(through=0)
        old = self.current.bind("alpha")
        self.current.commit()
        live = self.current.bind("alpha")
        restored = self.restore()
        with patch.object(nn.Module, "_call_impl", side_effect=AssertionError("downstream model")), \
             patch.object(persisted.bankmod.ChunkedMemoryBank, "read", side_effect=AssertionError("bank read")):
            stale = self.current.execute(old)
            foreign = restored.execute(live)
        self.assertEqual((stale.status, foreign.status), ("STALE_REQUEST", "WRONG_SESSION"))
        for result in (stale, foreign):
            self.assertEqual(result.trace, ("freshness",))
            self.assertEqual(result.bank_reads, 0)
            self.assertIsNone(result.result)

    def test_05_restoration_allocates_new_owner_and_independent_tensors(self):
        self.advance()
        restored = self.restore()
        self.assertIsNot(restored.session, self.current.session)
        self.assertIsNot(restored.session._owner, self.current.session._owner)
        self.assertEqual(restored.session.generation, 0)
        self.assertGreater(self.current.session.generation, 0)
        self.assertIsNot(restored.bank, self.current.bank)
        self.assertNotEqual(restored.state.h2.W.data_ptr(), self.current.state.h2.W.data_ptr())
        self.assertNotEqual(restored.bank.numeric._J.data_ptr(), self.current.bank.numeric._J.data_ptr())
        self.assertEqual(asdict(restored.query("beta")), asdict(self.current.query("beta")))
        restored.observations[0]["text"] = "changed local copy"
        self.assertNotEqual(restored.observations, self.current.observations)

    def test_06_changed_live_model_rejected_on_checkpoint_and_restore(self):
        self.advance()
        raw = self.current.checkpoint()
        self.current.text_model.identity.add_(1)
        with self.assertRaisesRegex(ValueError, "live model binding"):
            self.current.checkpoint()
        with patch.object(self.d.leases, "RequestSession") as owner:
            with self.assertRaisesRegex(ValueError, "live model binding"):
                self.restore(raw=raw)
            owner.assert_not_called()

    def test_07_changed_fixed_bank_binding_is_not_silently_reused(self):
        self.advance()
        payload = json.loads(self.current.checkpoint())
        self.current.bank.numeric._Q[0, 0] = 2.0
        with self.assertRaisesRegex(ValueError, "live bank binding"):
            self.current.checkpoint()
        wrong = copy.deepcopy(self.current.binding)
        wrong["bridge_sha256"] = "0" * 64
        payload["binding"] = wrong
        raw = persisted.blob(payload)
        with self.assertRaisesRegex(ValueError, "fixed bridge binding"):
            persisted.decode_checkpoint(raw, sha(raw), wrong, deps=self.d)

    def test_08_external_digest_is_required_before_parse_or_bank_reconstruction(self):
        raw = self.advance().checkpoint()
        with patch.object(self.d.base.c216, "build_bank", side_effect=AssertionError("too early")):
            for expected in (None, "", "0" * 64, sha(raw).upper()):
                with self.subTest(expected=expected), self.assertRaises(ValueError):
                    persisted.decode_checkpoint(raw, expected, self.current.binding, deps=self.d)
        older = raw
        self.current.observe(pilot.observation(self.case, "replacement"), "replacement")
        newer = self.current.checkpoint()
        with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
            persisted.decode_checkpoint(older, sha(newer), self.current.binding, deps=self.d)

    def test_09_expected_namespace_binding_and_shape_fail_before_new_owner(self):
        raw = self.advance().checkpoint()
        bad_binding = copy.deepcopy(self.current.binding)
        bad_binding["models"]["writer"] = "0" * 64
        with patch.object(self.d.leases, "RequestSession") as owner:
            for names, binding in ((tuple(reversed(self.current.names)), self.current.binding),
                                   (self.current.names, bad_binding)):
                with self.subTest(names=names, binding=binding), self.assertRaises(ValueError):
                    persisted.TextMemorySession.restore(raw, sha(raw), self.current.text_model,
                        self.current.stack, names, binding, deps=self.d)
            owner.assert_not_called()

    def test_10_h2_corruption_rejected_even_when_two_numeric_read_paths_agree(self):
        payload = self.payload()
        w = self.current.state.h2.W.clone()
        w[0, 0] += .25
        corrupt = replace(self.current.state, h2=replace(self.current.state.h2, W=w))
        reduced = self.current.bank.read(corrupt).value
        full = self.current.bank.full_reference(corrupt).value
        self.assertTrue(torch.allclose(reduced, full, atol=1e-10, rtol=0))
        self.assertFalse(torch.equal(reduced, self.current.bank.read(self.current.state).value))
        payload["state"]["h2"]["W"]["values"][0][0] += .25
        with self.assertRaisesRegex(ValueError, "aggregate contradicts"):
            self.decode(payload)

    def test_11_h2_rhs_must_match_current_factor_descriptors(self):
        payload = self.payload()
        payload["state"]["h2"]["b"]["values"][1] = .75
        with self.assertRaisesRegex(ValueError, "aggregate contradicts"):
            self.decode(payload)

    def test_12_tensor_dtype_rank_shape_and_scalar_types_are_strict(self):
        original = self.payload()
        mutants = (
            ("dtype", "float32"), ("shape", [2, True]), ("shape", [4]),
            ("values", [[.25, 0], [0., .25]]), ("values", [[.25, False], [0., .25]]),
            ("values", [[.25], [0., .25]]),
        )
        for key, value in mutants:
            payload = copy.deepcopy(original)
            payload["state"]["h2"]["W"][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.decode(payload)

    def test_13_unknown_relation_and_typed_role_scope_mismatch_are_rejected(self):
        original = self.payload(through=0)
        for key, value in (("relation_key", "unregistered"), ("relation_key", "beta-class-0"),
                           ("scope_id", "project"), ("factor_id", "gamma")):
            payload = copy.deepcopy(original)
            payload["state"]["hot_records"][0][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.decode(payload)

    def test_14_provenance_must_be_observed_current_and_tied_to_retained_source(self):
        original = self.payload(through=0)
        for key, value in (("source_id", "absent"), ("kind", "hypothesis"), ("revision", 3),
                           ("revision", True), ("evidence_time", 3), ("evidence_time", 0)):
            payload = copy.deepcopy(original)
            payload["state"]["hot_records"][0]["provenance"][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.decode(payload)
        payload = copy.deepcopy(original)
        payload["state"]["hot_records"][0]["assumed"] = 0
        with self.assertRaisesRegex(ValueError, "observed records"):
            self.decode(payload)

    def test_15_a_factor_cannot_be_live_in_both_h1_and_h2(self):
        payload = self.payload()
        payload["state"]["hot_records"] = [copy.deepcopy(payload["state"]["h2"]["factors"][0])]
        with self.assertRaisesRegex(ValueError, "duplicate live|simultaneously"):
            self.decode(payload)

    def test_16_clock_and_reflection_order_are_strict(self):
        original = self.payload()
        mutants = ((False, "evidence_revision", 3), (False, "memory_revision", True),
                   (False, "evidence_time", -1), (False, "memory_revision", 2**53),
                   (True, "reflected_evidence_revision", 3), (True, "reflected_evidence_time", 3),
                   (True, "storage_epoch", True))
        for h2, name, value in mutants:
            payload = copy.deepcopy(original)
            target = payload["state"]["h2"] if h2 else payload["state"]
            target[name] = value
            with self.subTest(h2=h2, name=name, value=value), self.assertRaises(ValueError):
                self.decode(payload)

    def test_17_tombstones_and_ended_scopes_cannot_conflict_with_live_factors(self):
        original = self.payload()
        for name, value in (("tombstones", [["project", "beta"]]),
                            ("tombstones", [["alien", "gamma"]]),
                            ("ended_scopes", ["project"]), ("ended_scopes", ["global"])):
            payload = copy.deepcopy(original)
            payload["state"][name] = value
            with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                self.decode(payload)

    def test_18_unknown_missing_duplicate_and_unsupported_schema_rejected(self):
        original = self.payload()
        for change in (lambda p: p.update(owner="portable-owner"), lambda p: p.pop("observations"),
                       lambda p: p.update(schema="fold-c353-text-memory-session-v2"),
                       lambda p: p["state"].update(answers=[0, 1])):
            payload = copy.deepcopy(original)
            change(payload)
            with self.assertRaises(ValueError):
                self.decode(payload)
        raw = persisted.blob(original).replace(b'"schema":', b'"schema":"duplicate","schema":', 1)
        with self.assertRaisesRegex(ValueError, "duplicate checkpoint key"):
            persisted.decode_checkpoint(raw, sha(raw), self.current.binding, deps=self.d)

    def test_19_noncanonical_json_nonfinite_and_non_utf8_bytes_rejected(self):
        payload = self.payload()
        noncanonical = json.dumps(payload).encode("utf-8")
        raw = persisted.blob(payload)
        nonfinite = raw.replace(b'"values":[[0.25,', b'"values":[[NaN,', 1)
        self.assertNotEqual(raw, nonfinite)
        for bad in (noncanonical, nonfinite, raw + b"\n", b"\xff"):
            with self.subTest(length=len(bad)), self.assertRaises((ValueError, UnicodeError)):
                persisted.decode_checkpoint(bad, sha(bad), self.current.binding, deps=self.d)

    def test_20_raw_text_and_index_hash_size_offset_and_types_must_reconcile(self):
        original = self.payload()
        source = original["observations"][0]["source_id"]
        for key, value in (("offset", 1), ("ordinal", False), ("bytes", 0), ("sha256", "0" * 64)):
            payload = copy.deepcopy(original)
            payload["source_index"][source][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.decode(payload)
        payload = copy.deepcopy(original)
        payload["observations"][0]["text"] += "x"
        with self.assertRaisesRegex(ValueError, "index mismatch"):
            self.decode(payload)

    def test_21_observation_namespace_source_uniqueness_and_order_checked(self):
        original = self.payload(through=2)
        for change in (
            lambda p: p["observations"][1].update(source_id=p["observations"][0]["source_id"]),
            lambda p: p["observations"][1].update(evidence_time=2),
            lambda p: p["observations"][0].update(names=["unknown", "roles"]),
            lambda p: p["observations"][0].update(phase="query"),
        ):
            payload = copy.deepcopy(original)
            change(payload)
            with self.assertRaises(ValueError):
                self.decode(payload)

    def test_22_checkpoint_and_raw_observation_size_bounds_are_enforced(self):
        original = self.payload()
        for value in ("", "x" * (persisted.MAX_TEXT_BYTES + 1), "\x00"):
            payload = copy.deepcopy(original)
            payload["observations"][0]["text"] = value
            with self.subTest(length=len(value)), self.assertRaises(ValueError):
                self.decode(payload)
        raw = b" " * (persisted.MAX_CHECKPOINT_BYTES + 1)
        with self.assertRaisesRegex(ValueError, "byte limit"):
            persisted.decode_checkpoint(raw, sha(raw), self.current.binding, deps=self.d)

    def test_23_duplicate_or_noncanonical_factor_order_rejected(self):
        original = self.payload()
        for records in (list(reversed(original["state"]["h2"]["factors"])),
                        [copy.deepcopy(original["state"]["h2"]["factors"][0])] * 2):
            payload = copy.deepcopy(original)
            payload["state"]["h2"]["factors"] = records
            with self.assertRaises(ValueError):
                self.decode(payload)

    def test_24_checkpoint_contains_only_observed_evidence_and_no_runtime_history(self):
        self.advance(through=0)
        self.current.query("alpha")
        raw = self.current.checkpoint()
        payload = json.loads(raw)
        self.assertEqual([x["source_id"] for x in payload["observations"]],
                         [pilot.observation(self.case, "initial").source_id])
        self.assertNotIn(pilot.observation(self.case, "replacement").source_id.encode(), raw)
        self.assertEqual(set(payload), {"schema", "binding", "names", "state", "observations", "source_index"})
        self.assertEqual(set(payload["observations"][0]), {"source_id", "text", "names", "phase", "evidence_time"})
        restored = self.restore(raw=raw)
        self.assertEqual(restored.operations, [])
        self.assertEqual(restored.work, {})
        self.assertEqual(restored.checkpoint(), raw)

    def test_25_utf8_raw_index_counts_bytes_and_preserves_full_text(self):
        case = self.fixture[-1]
        current = self.make(case)
        for index in range(3):
            self.act(current, index, case)
        restored = self.restore(current)
        initial = pilot.observation(case, "initial")
        replacement = pilot.observation(case, "replacement")
        self.assertGreater(len(initial.text.encode("utf-8")), len(initial.text))
        self.assertEqual(restored.source_index[replacement.source_id]["offset"], len(initial.text.encode("utf-8")))
        self.assertEqual([x["text"] for x in restored.observations], [initial.text, replacement.text])
        self.assertEqual(restored.source_index[initial.source_id]["sha256"], sha(initial.text.encode("utf-8")))

    def test_26_unexpected_second_writer_failure_cannot_publish_partial_observation(self):
        raw = self.current.checkpoint()
        generation = self.current.session.generation
        original = pilot.writer_prediction
        def decide(writer, byte, role):
            if role == 1:
                raise ValueError("unrecognized Writer defect")
            return original(writer, byte, role)
        with patch.object(pilot, "writer_prediction", side_effect=decide):
            with self.assertRaisesRegex(ValueError, "Writer defect"):
                self.act(self.current, 0)
        self.assertEqual(self.current.checkpoint(), raw)
        self.assertEqual(self.current.session.generation, generation)
        self.assertEqual(self.current.operations, [])
        self.assertEqual(self.current.work, {})

    def test_27_unexpected_control_or_numeric_error_is_not_a_semantic_negative(self):
        self.advance()
        raw = self.current.checkpoint()
        generation = self.current.session.generation
        operations = copy.deepcopy(self.current.operations)
        for action in (self.current.retract, self.current.end_scope):
            with patch.object(self.current.bank, "apply", side_effect=ValueError("non-finite H2 state")):
                with self.assertRaisesRegex(ValueError, "non-finite H2"):
                    action()
            self.assertEqual(self.current.checkpoint(), raw)
            self.assertEqual(self.current.operations, operations)
            self.assertEqual(self.current.session.generation, generation)

    def test_28_duplicate_invalid_namespace_and_nonmonotone_time_fail_before_text_forward(self):
        self.advance(through=0)
        initial = pilot.observation(self.case, "initial")
        replacement = pilot.observation(self.case, "replacement")
        alien = pilot.Observation("x=0;y=1", ("x", "y"), "alien")
        with patch.object(pilot, "extract_values", side_effect=AssertionError("must not infer")):
            for event, phase, stamp in ((initial, "initial", 7), (replacement, "replacement", 2),
                                        (replacement, "replacement", True), (alien, "replacement", 3)):
                with self.subTest(phase=phase, stamp=stamp), self.assertRaises(ValueError):
                    self.current.observe(event, phase, evidence_time=stamp)

    def test_29_unsupported_byte_is_retained_without_writer_or_truth_repair(self):
        current = self.make(text_force=255)
        lease = current.bind("alpha")
        result = self.act(current, 0)
        self.assertEqual([x["status"] for x in result["operations"]], ["UNSUPPORTED_VALUE_BYTE"] * 2)
        self.assertEqual(current.stack["writer"].calls, 0)
        self.assertEqual(current.state.memory_revision, 0)
        self.assertEqual(current.session.generation, 1)
        self.assertEqual(current.execute(lease).status, "STALE_REQUEST")
        restored = self.restore(current)
        self.assertEqual(len(restored.observations), 1)
        self.assertEqual(restored.state.memory_revision, 0)
        self.assertEqual(asdict(restored.query("alpha")), asdict(current.query("alpha")))

    def test_30_wrong_writer_factor_is_restored_with_its_actual_provenance(self):
        current = self.make(writer_force=5)
        result = self.act(current, 0)
        self.assertEqual([x["status"] for x in result["operations"]], ["APPLIED", "OPERATION_REJECTED"])
        record = current.state.hot_records[0]
        self.assertEqual((record.factor_id, record.relation_key, record.provenance.evidence_time),
                         ("beta", "beta-class-2", 1))
        restored = self.restore(current)
        self.compare(current, restored)
        self.assertEqual(restored.state.hot_records[0].provenance, record.provenance)


if __name__ == "__main__":
    unittest.main()
