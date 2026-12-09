"""Bounded learned command selection around the unchanged C353 session API.

Only command bytes reach the selector. Names, source identity, offered time and
scope authorization are trusted runtime inputs. The actual predicted class drives
the existing session; this adapter has no expected class, score or repair path.
The separate oracle entry point is a comparator, never a fallback from dispatch.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math

from . import memory_command_selector as selector
from . import text_memory_session as persisted
from fold_lm.v05_benchmarks import model_c352_text_memory_connection as pilot


SCHEMA = "fold-c354-command-result-v1"
LABELS = ("ASSERT", "REPLACE", "RETRACT", "END_SCOPE", "NOOP")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def _plain(value):
    return json.loads(persisted.blob(value))


@dataclass(frozen=True)
class Message:
    """All classes carry the same payload ABI; no operation label is an input.

    The source is observation.source_id. Each offered message reserves two time
    ticks, so an actual ASSERT/REPLACE may apply both roles without borrowing the
    next message's time. The caller orders offered messages monotonically; NOOP
    deliberately does not advance the memory's evidence clock.
    """
    command_text: str
    observation: pilot.Observation
    evidence_time: int

    def __post_init__(self):
        require(type(self.command_text) is str and bool(self.command_text.strip())
                and "\x00" not in self.command_text, "nonempty command text")
        require(len(self.command_text.encode("utf-8")) <= selector.MAX_COMMAND_BYTES,
                "command byte limit")
        require(type(self.observation) is pilot.Observation, "command observation ABI")
        persisted._names(self.observation.names)
        persisted._text(self.observation.source_id, "command source")
        persisted._text(self.observation.text, "command observation", persisted.MAX_TEXT_BYTES)
        # Even NOOP/RETRACT/END_SCOPE carry a valid, unchanged value-extraction
        # payload. Its presence/absence cannot encode the command class.
        for prompt in pilot.observation_prompts(self.observation):
            pilot.encode_prompt(prompt)
        require(type(self.evidence_time) is int and 0 < self.evidence_time < 2**53 - 1,
                "offered evidence time with room for both roles")


def message_record(message):
    require(type(message) is Message, "typed command message required")
    return dict(command_text=message.command_text,
                observation=dict(text=message.observation.text,
                                 names=list(message.observation.names),
                                 source_id=message.observation.source_id),
                evidence_time=message.evidence_time)


def _validate(session, message):
    require(type(session) is persisted.TextMemorySession, "C353 reference session required")
    require(type(message) is Message, "typed command message required")
    # Recheck dataclass fields rather than treating a constructed Python object
    # as a capability. Malformed envelope failures precede any learned work.
    message.__post_init__()
    require(message.observation.names == session.names, "command namespace mismatch")
    require(message.observation.source_id not in session.source_index,
            "command source was already retained")
    require(message.evidence_time > session.state.evidence_time,
            "offered time must follow current evidence")


def snapshot(session):
    """Detached, complete current-state evidence, without query model forwards."""
    require(type(session) is persisted.TextMemorySession, "C353 reference session required")
    raw = session.checkpoint()
    payload = json.loads(raw)
    return dict(state=payload["state"], observations=payload["observations"],
                source_index=payload["source_index"], generation=session.session.generation,
                checkpoint_sha256=hashlib.sha256(raw).hexdigest(), checkpoint_bytes=len(raw),
                operation_count=len(session.operations), work=_plain(dict(session.work)))


def _selection(record, command_text):
    keys = {"logits", "prediction", "calls", "rows", "nonpadding_tokens"}
    require(type(record) is dict and set(record) == keys, "selector result fields")
    logits = record["logits"]
    require(type(logits) is list and len(logits) == len(LABELS)
            and all(type(x) is float and math.isfinite(x) for x in logits), "finite five-class logits")
    require(type(record["prediction"]) is str and record["prediction"] in LABELS,
            "selector operation class")
    require(record["prediction"] == LABELS[max(range(len(logits)), key=logits.__getitem__)],
            "selector prediction must be actual first argmax")
    require(type(record["calls"]) is int and record["calls"] == 1
            and type(record["rows"]) is int and record["rows"] == 1
            and type(record["nonpadding_tokens"]) is int
            and record["nonpadding_tokens"] == len(command_text.encode("utf-8")) + 2,
            "one actual command inference")
    return _plain(record)


def _delta(before, after):
    result = {}
    for key in sorted(before.keys() | after.keys()):
        first, last = before.get(key, 0), after.get(key, 0)
        require(type(first) is int and type(last) is int and 0 <= first <= last,
                "nondecreasing session work")
        if last != first:
            result[key] = last - first
    return result


def _finish(session, *, origin, message, prediction, selection, before,
            result, measured, rejection_reason=None):
    after = snapshot(session)
    operations = _plain(session.operations[before["operation_count"]:])
    if prediction == "NOOP":
        outcome = "NOOP"
        require(before == after and not operations, "NOOP changed current session")
        require(all(x == {"calls": 0, "rows": 0} for x in measured.values()),
                "NOOP performed downstream model work")
    elif prediction == "COMMIT":
        outcome = result["status"]
    elif rejection_reason is not None:
        outcome = "REJECTED"
        require(before == after and not operations, "rejected ended scope changed session")
        require(all(x == {"calls": 0, "rows": 0} for x in measured.values()),
                "ended scope reached downstream model work")
    else:
        require(bool(operations), "dispatched operation left no actual evidence")
        applied = sum(row["status"] == "APPLIED" for row in operations)
        outcome = "APPLIED" if applied == len(operations) else "PARTIAL" if applied else "REJECTED"
    return dict(schema=SCHEMA, origin=origin,
                message=None if message is None else message_record(message),
                prediction=prediction, selection=selection, outcome=outcome,
                rejection_reason=rejection_reason, before=before, after=after,
                operations=operations,
                extraction=_plain(result["extraction"]) if prediction in ("ASSERT", "REPLACE")
                           and result is not None else None,
                session_work=_delta(before["work"], after["work"]), measured_models=_plain(measured))


def _apply(session, message, operation, *, origin, selection):
    require(type(operation) is str and operation in LABELS, "registered command operation")
    before = snapshot(session)
    result, rejected = None, None
    with pilot.counted_models({0: session.text_model}, (session.stack,)) as measured:
        if operation == "NOOP":
            pass
        elif "project" in session.state.ended_scopes:
            # The supported write always addresses both alpha/global and
            # beta/project. An ended project makes that paired operation invalid.
            # This explicit policy rejection also covers RETRACT and END_SCOPE;
            # it never repairs a learned choice or reopens an ended scope.
            rejected = "OUT_OF_SCOPE"
        elif operation == "ASSERT":
            result = session.observe(message.observation, "initial", evidence_time=message.evidence_time)
        elif operation == "REPLACE":
            result = session.observe(message.observation, "replacement", evidence_time=message.evidence_time)
        elif operation == "RETRACT":
            result = session.retract(source_id=message.observation.source_id,
                                     evidence_time=message.evidence_time)
        else:
            result = session.end_scope()
    return _finish(session, origin=origin, message=message, prediction=operation, selection=selection,
                   before=before, result=result, measured=measured, rejection_reason=rejected)


def dispatch(session, message, model):
    """Candidate path: only raw command text enters the learned selector."""
    _validate(session, message)
    selection = _selection(selector.predict(model, message.command_text), message.command_text)
    return _apply(session, message, selection["prediction"], origin="learned", selection=selection)


def oracle_dispatch(session, message, operation):
    """Explicit comparator using the same actual-operation dispatcher, with no selector."""
    _validate(session, message)
    return _apply(session, message, operation, origin="oracle", selection=None)


def commit_maintenance(session):
    """Unlearned storage maintenance; never inferred from a command or gold class."""
    before = snapshot(session)
    with pilot.counted_models({0: session.text_model}, (session.stack,)) as measured:
        result = session.commit()
    return _finish(session, origin="maintenance", message=None, prediction="COMMIT", selection=None,
                   before=before, result=result, measured=measured)
