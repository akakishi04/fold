"""Software integration checks with toy predictors and real C353 session state.

The host serializes review decisions. These checks neither fit a selector nor
open saved model weights. A host's approval can itself be semantically wrong.
"""
from __future__ import annotations

from contextlib import contextmanager
import copy
from dataclasses import FrozenInstanceError, replace
import hashlib
import pickle
import unittest
from unittest.mock import patch

import torch
from torch import nn

from fold_lm.v05 import factored_command_selector as selector
from fold_lm.v05 import text_memory_commands as commands
from fold_lm.v05 import text_memory_session as persisted
from fold_lm.v05.confirmed_memory_commands import CommandReview, ReviewTicket
from fold_lm.v05_benchmarks import model_c352_text_memory_connection as pilot
from tests_lm.test_v05_c352_text_memory_connection import ToyText, toy_stacks


class ScriptedSelector(nn.Module):
    """Supply deterministic logits through the actual eleven-output predictor."""

    def __init__(self, arm="factored", *, execute=True, callback=None):
        super().__init__()
        self.arm = arm
        self.callback = callback
        self.seen = []
        scores = torch.zeros(11, dtype=torch.float64)
        scores[1] = 8.0  # Flat decision = REPLACE.
        scores[6 if execute else 5] = 8.0
        scores[7] = 8.0  # Mentioned operation = ASSERT.
        self.register_buffer("scores", scores)

    def forward(self, tokens):
        self.seen.append(tokens.detach().clone())
        if self.callback is not None:
            self.callback()
        return self.scores[None, :].expand(len(tokens), -1)


class ConfirmedMemoryCommandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(2)
        cls.deps = pilot.dependencies()
        cls.case = pilot.cases()[0]

    def make(self):
        text, stack = ToyText(), toy_stacks()[0]
        names = pilot.observation(self.case, "initial").names
        binding = persisted.binding_for(text, stack, deps=self.deps)
        return persisted.TextMemorySession(text, stack, names, binding, deps=self.deps)

    def setUp(self):
        self.session = self.make()
        self.review = CommandReview(self.session)

    def message(self, stamp=1, *, text="Please record this.", phase="initial", case=None):
        observation = pilot.observation(self.case if case is None else case, phase)
        return commands.Message(text, replace(observation, source_id=f"review:{stamp}"), stamp)

    @contextmanager
    def unchanged(self, session=None):
        """Include session diagnostics outside checkpoints and live lease validity."""
        session = self.session if session is None else session
        leases = [session.bind(role) for role in pilot.FACTORS]
        raw = session.checkpoint()
        before = commands.snapshot(session)
        history = copy.deepcopy(session.operations)
        with pilot.counted_models({0: session.text_model}, (session.stack,)) as calls:
            yield
        self.assertEqual(set(calls), {"text", "writer", "coverage", "selector", "reader"})
        for family, counts in calls.items():
            self.assertEqual(counts, {"calls": 0, "rows": 0}, family)
        self.assertEqual(session.checkpoint(), raw)
        self.assertEqual(commands.snapshot(session), before)
        self.assertEqual(session.operations, history)
        # Freshness probes do their own query work only after the no-work audit.
        for lease in leases:
            self.assertEqual(session.execute(lease).status, "CURRENT")

    def test_deny_and_noop_are_inert_at_all_lifecycle_boundaries(self):
        for index, step in enumerate(("EMPTY", "ASSERT", "COMMIT", "REPLACE", "RETRACT", "END_SCOPE")):
            with self.subTest(step=step):
                if step == "COMMIT":
                    commands.commit_maintenance(self.session)
                elif step != "EMPTY":
                    phase = "replacement" if step == "REPLACE" else "initial"
                    result = commands.oracle_dispatch(self.session, self.message(3 * index, phase=phase), step)
                    self.assertEqual(result["outcome"], "APPLIED")
                with self.unchanged():
                    message = self.message(3 * index + 2, text="Do not write to memory.")
                    for operation in commands.LABELS:
                        if step == "END_SCOPE":
                            with self.assertRaises(ValueError):
                                self.review.propose(message, operation)
                            continue
                        ticket = self.review.propose(message, operation)
                        if operation == "NOOP":
                            self.assertIsNone(ticket)
                            continue
                        self.assertIsInstance(ticket, ReviewTicket)
                        self.assertEqual(ticket.operation, operation)
                        self.assertEqual(ticket.message, message)
                        self.assertEqual(ticket.generation, self.session.session.generation)
                        self.assertIsNone(self.review.deny(ticket))
                        with self.assertRaises(ValueError):
                            self.review.confirm(ticket, operation=operation)
                    model = ScriptedSelector()
                    if step == "END_SCOPE":
                        with self.assertRaises(ValueError):
                            self.review.suggest(message, model)
                        self.assertEqual(model.seen, [])
                    else:
                        ticket = self.review.suggest(message, model)
                        self.assertEqual(ticket.operation, "ASSERT")
                        self.review.deny(ticket)
                        self.assertIsNone(self.review.suggest(message, ScriptedSelector(execute=False)))

    def test_confirmed_operations_match_independent_typed_session(self):
        reference = self.make()
        for index, operation in enumerate(("ASSERT", "COMMIT", "REPLACE", "RETRACT", "END_SCOPE")):
            with self.subTest(operation=operation):
                if operation == "COMMIT":
                    self.assertEqual(commands.commit_maintenance(self.session),
                                     commands.commit_maintenance(reference))
                    continue
                phase = "replacement" if operation == "REPLACE" else "initial"
                message = self.message(1 + 3 * index, phase=phase)
                lease = self.session.bind("alpha")
                reference_lease = reference.bind("alpha")
                ticket = self.review.propose(message, operation)
                with pilot.counted_models({0: self.session.text_model}, (self.session.stack,)) as measured:
                    actual = self.review.confirm(ticket, operation=operation)
                expected = commands.oracle_dispatch(reference, message, operation)
                self.assertEqual(actual, dict(expected, origin="confirmed", selection=None))
                self.assertEqual(actual["outcome"], "APPLIED")
                self.assertEqual(measured, expected["measured_models"])
                self.assertEqual(self.session.checkpoint(), reference.checkpoint())
                self.assertEqual(self.session.operations, reference.operations)
                self.assertEqual(self.session.execute(lease).status, "STALE_REQUEST")
                self.assertEqual(reference.execute(reference_lease).status, "STALE_REQUEST")
                self.assertEqual(dict(self.session.work), dict(reference.work))

    def test_wrong_approval_is_not_corrected_by_command_text(self):
        message = self.message(text="Do not record this statement.")
        ticket = self.review.suggest(message, ScriptedSelector())
        result = self.review.confirm(ticket, operation="ASSERT")
        self.assertEqual((result["prediction"], result["outcome"]), ("ASSERT", "APPLIED"))
        self.assertEqual(len(self.session.state.hot_records), 2)
        self.assertEqual(result["measured_models"]["writer"]["calls"], 2)
        with self.unchanged():
            with self.assertRaises(ValueError):
                self.review.confirm(ticket, operation="ASSERT")

    def test_approved_semantic_rejection_preserves_reference_side_effects(self):
        message = self.message(text="Assert a new value.")
        ticket = self.review.propose(message, "REPLACE")
        result = self.review.confirm(ticket, operation="REPLACE")
        reference = commands.oracle_dispatch(self.make(), message, "REPLACE")
        self.assertEqual(result, dict(reference, origin="confirmed"))
        self.assertEqual(result["outcome"], "REJECTED")
        self.assertEqual(result["after"]["generation"], result["before"]["generation"] + 1)
        self.assertIn(message.observation.source_id, self.session.source_index)
        self.assertEqual(len(self.session.observations), 1)

    def test_suggest_runs_the_registered_decoder_on_the_command_only(self):
        message = self.message(text="「記録する」とはどんな意味ですか？")
        with self.unchanged():
            for arm, expected in (("flat", "REPLACE"), ("flat_aux", "REPLACE"), ("factored", "ASSERT")):
                model = ScriptedSelector(arm)
                with patch.object(selector, "predict", wraps=selector.predict) as actual:
                    ticket = self.review.suggest(message, model)
                actual.assert_called_once_with(model, message.command_text)
                self.assertTrue(model.training)
                self.assertEqual(len(model.seen), 1)
                self.assertTrue(torch.equal(model.seen[0], selector.encode_commands([message.command_text])))
                self.assertEqual(ticket.operation, expected)
                self.review.deny(ticket)

    def test_wrong_operation_and_invalid_labels_consume_the_pending_ticket(self):
        with self.unchanged():
            for invalid in ("RETRACT", "NOOP", "COMMIT", "assert", "", None, True, ["ASSERT"]):
                with self.subTest(operation=invalid):
                    ticket = self.review.propose(self.message(), "ASSERT")
                    with self.assertRaises(ValueError):
                        self.review.confirm(ticket, operation=invalid)
                    with self.assertRaises(ValueError):
                        self.review.confirm(ticket, operation="ASSERT")
            for invalid in ("COMMIT", "UNKNOWN", "", None, False, {"kind": "ASSERT"}):
                with self.assertRaises(ValueError):
                    self.review.propose(self.message(), invalid)

    def test_replacement_and_stale_submission_each_invalidate_a_pending_ticket(self):
        with self.unchanged():
            old = self.review.propose(self.message(), "ASSERT")
            current = self.review.propose(self.message(), "ASSERT")
            self.assertNotEqual(current, old)
            with self.assertRaises(ValueError):
                self.review.confirm(old, operation="ASSERT")
            with self.assertRaises(ValueError):
                self.review.deny(current)
            current = self.review.propose(self.message(), "ASSERT")
            with self.assertRaises(ValueError):
                self.review.deny(old)
            with self.assertRaises(ValueError):
                self.review.confirm(current, operation="ASSERT")

    def test_noop_and_failed_proposals_clear_prior_review(self):
        with self.unchanged():
            for decision in ("NOOP", "COMMIT", "MALFORMED", "NONFINITE"):
                prior = self.review.propose(self.message(), "ASSERT")
                if decision == "NOOP":
                    self.assertIsNone(self.review.propose(self.message(), "NOOP"))
                elif decision == "NONFINITE":
                    model = ScriptedSelector()
                    model.scores[2] = float("nan")
                    with self.assertRaises(ValueError):
                        self.review.suggest(self.message(), model)
                else:
                    with self.assertRaises(ValueError):
                        self.review.propose(None if decision == "MALFORMED" else self.message(), "COMMIT")
                with self.assertRaises(ValueError):
                    self.review.confirm(prior, operation="ASSERT")

    def test_controller_is_not_copyable_or_serializable(self):
        with self.unchanged():
            self.review.propose(self.message(), "ASSERT")
            for duplicate in (copy.copy, copy.deepcopy, pickle.dumps):
                with self.assertRaises(ValueError):
                    duplicate(self.review)

    def test_ticket_identity_survives_neither_copy_nor_reconstruction(self):
        with self.unchanged():
            for duplicate in (copy.copy, copy.deepcopy, replace, lambda x: pickle.loads(pickle.dumps(x))):
                current = self.review.propose(self.message(), "ASSERT")
                with self.assertRaises(FrozenInstanceError):
                    current.operation = "RETRACT"
                copied = duplicate(current)
                self.assertIsNot(current, copied)
                with self.assertRaises(ValueError):
                    self.review.confirm(copied, operation="ASSERT")
                with self.assertRaises(ValueError):
                    self.review.confirm(current, operation="ASSERT")

    def test_frozen_field_bypass_cannot_change_the_approved_offer(self):
        with self.unchanged():
            for field, value in (("operation", "RETRACT"), ("message", self.message(10)), ("generation", 3)):
                ticket = self.review.propose(self.message(), "ASSERT")
                object.__setattr__(ticket, field, value)
                with self.assertRaises(ValueError):
                    self.review.confirm(ticket, operation=ticket.operation)
            for field, value in (("command_text", "different"), ("evidence_time", 12), ("source_id", "changed")):
                message = self.message()
                ticket = self.review.propose(message, "ASSERT")
                target = message.observation if field == "source_id" else message
                object.__setattr__(target, field, value)
                with self.assertRaises(ValueError):
                    self.review.confirm(ticket, operation="ASSERT")

    def test_ticket_bound_to_controller_session_and_live_request_owner(self):
        message = self.message()
        ticket = self.review.propose(message, "ASSERT")
        raw = self.session.checkpoint()
        restored = persisted.TextMemorySession.restore(
            raw, hashlib.sha256(raw).hexdigest(), self.session.text_model, self.session.stack,
            self.session.names, self.session.binding, deps=self.deps)
        for other in (self.session, self.make(), restored):
            self.assertEqual(other.checkpoint(), raw)
            stranger = CommandReview(other)
            with self.unchanged(other):
                pending = stranger.propose(message, "ASSERT")
                with self.assertRaises(ValueError):
                    stranger.confirm(ticket, operation="ASSERT")
                with self.assertRaises(ValueError):
                    stranger.confirm(pending, operation="ASSERT")
        self.review.deny(ticket)

    def test_maintenance_invalidates_ticket_even_when_offer_still_fresh(self):
        commands.oracle_dispatch(self.session, self.message(), "ASSERT")
        message = self.message(10, phase="replacement")
        ticket = self.review.propose(message, "REPLACE")
        commands.commit_maintenance(self.session)
        self.assertGreater(message.evidence_time, self.session.state.evidence_time)
        with self.unchanged():
            with self.assertRaises(ValueError):
                self.review.confirm(ticket, operation="REPLACE")
            self.review.deny(self.review.propose(message, "REPLACE"))

    def test_replaced_request_owner_with_same_generation_invalidates_existing_review(self):
        ticket = self.review.propose(self.message(), "ASSERT")
        raw = self.session.checkpoint()
        # Simulate a host rebinding the same outer object to a fresh owner.
        self.session._attach(self.session.text_model, self.session.stack, self.session.names,
                             self.session.binding, self.deps, self.session.bank, self.session.state, [])
        self.assertEqual(self.session.checkpoint(), raw)
        self.assertEqual(self.session.session.generation, ticket.generation)
        with self.unchanged():
            with self.assertRaises(ValueError):
                self.review.confirm(ticket, operation="ASSERT")
            with self.assertRaises(ValueError):
                self.review.propose(self.message(), "RETRACT")
            fresh = CommandReview(self.session)
            fresh.deny(fresh.propose(self.message(), "ASSERT"))

    def test_session_generation_checked_again_after_inference(self):
        commands.oracle_dispatch(self.session, self.message(), "ASSERT")
        model = ScriptedSelector(callback=self.session.commit)
        generation = self.session.session.generation
        with self.assertRaises(ValueError):
            self.review.suggest(self.message(10), model)
        # The controller must not undo an external change or approve against it.
        self.assertEqual(self.session.session.generation, generation + 1)
        self.assertEqual(self.session.operations[-1]["phase"], "commit")
        self.review.deny(self.review.propose(self.message(10), "REPLACE"))

    def test_session_and_message_contracts_checked_before_inference(self):
        with self.assertRaises(ValueError):
            CommandReview(object())
        original = self.message()
        commands.oracle_dispatch(self.session, original, "ASSERT")
        model = ScriptedSelector()
        invalid = [None, "ASSERT", self.message(2), replace(original, evidence_time=10),
                   self.message(12, case=pilot.cases()[-1])]
        bad = self.message(9)
        object.__setattr__(bad, "command_text", " ")
        invalid.append(bad)
        with self.unchanged():
            for message in invalid:
                with self.assertRaises(ValueError):
                    self.review.suggest(message, model)
                with self.assertRaises(ValueError):
                    self.review.propose(message, "ASSERT")
            self.assertEqual(model.seen, [])

    def test_reentry_during_inference_fails_and_controller_recovers(self):
        message = self.message()
        prior = self.review.propose(message, "ASSERT")
        model = ScriptedSelector(callback=lambda: self.review.propose(message, "RETRACT"))
        with self.unchanged():
            with self.assertRaises(ValueError):
                self.review.suggest(message, model)
            self.assertTrue(model.training)
            with self.assertRaises(ValueError):
                self.review.confirm(prior, operation="ASSERT")
            self.review.deny(self.review.propose(message, "ASSERT"))

    def test_message_change_during_inference_cannot_issue_ticket(self):
        message = self.message()
        model = ScriptedSelector(callback=lambda: object.__setattr__(message, "command_text", "altered"))
        with self.unchanged():
            with self.assertRaises(ValueError):
                self.review.suggest(message, model)

    def test_downstream_exception_consumes_approval_and_releases_reentry_guard(self):
        ticket = self.review.propose(self.message(), "ASSERT")
        with self.unchanged():
            with patch.object(self.session, "observe", side_effect=ValueError("injected observer error")):
                with self.assertRaisesRegex(ValueError, "injected observer error"):
                    self.review.confirm(ticket, operation="ASSERT")
            with self.assertRaises(ValueError):
                self.review.confirm(ticket, operation="ASSERT")
            self.review.deny(self.review.propose(self.message(), "ASSERT"))


if __name__ == "__main__":
    unittest.main()
