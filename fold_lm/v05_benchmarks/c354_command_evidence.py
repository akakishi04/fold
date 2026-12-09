"""Saved C354 command evidence replay; no neural models or live sessions.

Replay uses actual recorded argmax classes and MemoryOps, never the scorer's
expected operation or values. Gold appears only in the final descriptive counts.
The accepted numerical bank and C353 data-only query audit check the resulting
state independently of the acting command/session implementation.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import math

from fold_lm.v05 import text_memory_commands as commands
from fold_lm.v05 import text_memory_session as sessions
from fold_lm.v05_benchmarks import c354_command_data as data
from fold_lm.v05_benchmarks import model_c352_text_memory_connection as parent
from fold_lm.v05_benchmarks import model_c353_session_resume as persistence


LABELS = ("ASSERT", "REPLACE", "RETRACT", "END_SCOPE", "NOOP")
STAGES = ("noop_empty", "asserted", "committed", "noop_committed", "replaced", "noop_replaced",
          "retracted", "ended", "noop_ended")
OPERATIONS = ("NOOP", "ASSERT", "COMMIT", "NOOP", "REPLACE", "NOOP", "RETRACT", "END_SCOPE", "NOOP")
FAMILIES = ("text", "writer", "coverage", "selector", "reader")
QUERY_FAMILIES = ("coverage", "selector", "provider", "reader")
require, blob, digest = parent.require, parent.blob, parent.digest


def _same(left, right):
    return blob(left) == blob(right)


def _keys(value, keys, label):
    require(type(value) is dict and set(value) == set(keys), label + " fields")


def _int(value, label, minimum=0):
    require(type(value) is int and value >= minimum, label + " integer")
    return value


def _counter(value, label):
    require(type(value) is dict and all(type(k) is str and type(v) is int and v >= 0
                                      for k, v in value.items()), label + " counters")


def _zero_models():
    return {family: {"calls": 0, "rows": 0} for family in FAMILIES}


def _add_models(total, current):
    for family in FAMILIES:
        for key in ("calls", "rows"):
            total[family][key] += current[family][key]


def _check_models(value, expected):
    _keys(value, FAMILIES, "measured model families")
    for item in value.values():
        _keys(item, ("calls", "rows"), "measured family")
        _int(item["calls"], "model calls")
        _int(item["rows"], "model rows")
    require(_same(value, expected), "actual operation hooks disagree with adopted work")


def _snapshot(value, state, observations, names, binding, generation, operation_count, work):
    _keys(value, ("state", "observations", "source_index", "generation", "checkpoint_sha256",
                  "checkpoint_bytes", "operation_count", "work"), "session snapshot")
    _counter(value["work"], "session work")
    current = sessions.state_record(state)
    index = sessions.observation_index(observations)
    raw = blob(dict(schema=sessions.SCHEMA, names=names, binding=binding, state=current,
                    observations=observations, source_index=index))
    expected = dict(state=current, observations=observations, source_index=index,
                    generation=generation, checkpoint_sha256=hashlib.sha256(raw).hexdigest(),
                    checkpoint_bytes=len(raw), operation_count=operation_count, work=dict(work))
    require(_same(value, expected), "session snapshot contradicts actual replay/checkpoint/work")


def _selection(value, text):
    _keys(value, ("logits", "prediction", "calls", "rows", "nonpadding_tokens"), "command selection")
    logits = value["logits"]
    require(type(logits) is list and len(logits) == 5
            and all(type(x) is float and math.isfinite(x) for x in logits), "five finite command logits")
    prediction = LABELS[max(range(5), key=logits.__getitem__)]
    require(type(value["prediction"]) is str and value["prediction"] == prediction,
            "saved class differs from actual full argmax")
    require(type(value["calls"]) is int and value["calls"] == 1
            and type(value["rows"]) is int and value["rows"] == 1
            and type(value["nonpadding_tokens"]) is int
            and value["nonpadding_tokens"] == len(text.encode("utf-8")) + 2,
            "saved command inference work")
    return prediction


def _expected_steps(case, expected_steps):
    require(type(case) is dict and _same(case, {x["case_id"]: x for x in parent.cases()}.get(case.get("case_id"))),
            "registered case required")
    require(type(expected_steps) is list and len(expected_steps) == len(STAGES), "complete expected steps")
    heldout = {r["text"]: r for r in data.dataset() if r["split"] == "HOLDOUT"}
    command_index = 0
    for entry, label, operation in zip(expected_steps, STAGES, OPERATIONS, strict=True):
        _keys(entry, ("label", "message", "expected_operation"), "expected step")
        require(entry["label"] == label and entry["expected_operation"] == operation, "registered step order")
        if operation == "COMMIT":
            require(entry["message"] is None, "maintenance has no command message")
            continue
        message = entry["message"]
        _keys(message, ("command_text", "observation", "evidence_time"), "registered message")
        _keys(message["observation"], ("text", "names", "source_id"), "registered observation")
        text = message["command_text"]
        require(type(text) is str and text in heldout, "heldout command text")
        require(heldout[text]["label"] == operation and heldout[text]["language"] == case["language"].upper(),
                "command class/language attribution")
        phase = "initial" if command_index < 3 else "replacement"
        event = parent.observation(case, phase)
        expected = dict(text=event.text, names=list(event.names),
                        source_id=f"c354:{case['case_id']}:event-{command_index:02d}")
        require(_same(message["observation"], expected), "prospective payload/source identity")
        require(type(message["evidence_time"]) is int and message["evidence_time"] == 1 + 3 * command_index,
                "prospective offered time")
        command_index += 1


def _extraction(value, message):
    _keys(value, ("source_id", "prompts", "input_sha256", "predictions", "calls", "rows", "nonpadding_tokens"),
          "text extraction")
    offered = message["observation"]
    event = parent.Observation(offered["text"], tuple(offered["names"]), offered["source_id"])
    prompts = list(parent.observation_prompts(event))
    encoded = [parent.encode_prompt(text).tolist() for text in prompts]
    require(value["source_id"] == event.source_id and _same(value["prompts"], prompts)
            and value["input_sha256"] == digest(encoded), "unchanged text extraction inputs")
    require(type(value["calls"]) is int and value["calls"] == 1
            and type(value["rows"]) is int and value["rows"] == 2, "one two-row text extraction")
    tokens = sum(x != 256 for row in encoded for x in row)
    require(type(value["nonpadding_tokens"]) is int and value["nonpadding_tokens"] == tokens,
            "text nonpadding accounting")
    require(type(value["predictions"]) is list and len(value["predictions"]) == 2
            and all(type(x) is int and 0 <= x < 256 for x in value["predictions"]), "full256 predictions")
    return tokens


def _apply_record(bank, state, op, row, expected, deps):
    expected["proposed"] = parent.operation_record(op)
    try:
        updated, read = bank.apply(state, op)
    except ValueError as error:
        require(parent.semantic_rejection(op.kind.value, error), "unregistered saved semantic rejection")
        expected.update(status="OPERATION_REJECTED", reason=str(error))
        applied = 0
    else:
        require(read is None, "mutation returned query")
        state, applied = updated, 1
        expected["status"] = "APPLIED"
    require(_same(row, expected), "recorded operation/provenance/rejection differs from actual replay")
    return state, applied


def _replay_operation(case, command_index, command, state, bank, observations, deps):
    kind, message = command["prediction"], command["message"]
    rows = command["operations"]
    require(type(rows) is list, "actual operation rows")
    delta, measured = Counter(), _zero_models()
    applied = writes_correct = 0
    rejected, extraction = None, command["extraction"]
    if kind == "COMMIT":
        require(len(rows) == 1 and extraction is None, "one explicit maintenance row")
        state, status = bank.commit(state)
        require(_same(rows[0], dict(phase="commit", status=status.value)), "actual commit result")
        delta.update(commit_calls=1, state_publications=1)
        outcome, generation_delta = status.value, 1
    elif kind == "NOOP":
        require(not rows and extraction is None, "NOOP performed an operation/extraction")
        outcome, generation_delta = "NOOP", 0
    elif "project" in state.ended_scopes:
        require(not rows and extraction is None, "ended-scope guard reached operation/extraction")
        outcome, generation_delta, rejected = "REJECTED", 0, "OUT_OF_SCOPE"
    elif kind in ("ASSERT", "REPLACE"):
        require(len(rows) == 2, "two actual write slots")
        tokens = _extraction(extraction, message)
        phase = "initial" if kind == "ASSERT" else "replacement"
        offered = message["observation"]
        payload_values = case["initial"] if command_index < 3 else case["replacement"]
        writer_calls = 0
        for role, (row, byte) in enumerate(zip(rows, extraction["predictions"], strict=True)):
            require(type(row) is dict, "write row")
            expected = dict(source_id=offered["source_id"], phase=phase, role=role, byte=byte)
            if byte not in parent.VALUE_BYTES:
                expected.update(status="UNSUPPORTED_VALUE_BYTE", writer_class=None, calls=0)
                require(_same(row, expected), "unsupported value was repaired or sent to Writer")
                continue
            writer_class = row.get("writer_class")
            require(type(writer_class) is int and 0 <= writer_class < 6, "actual Writer class")
            expected.update(writer_class=writer_class, calls=1)
            op = deps.base.c218.memory_op(deps.base.memory.MemoryOpKind(kind), state, writer_class,
                                         message["evidence_time"] + role, offered["source_id"])
            state, did_apply = _apply_record(bank, state, op, row, expected, deps)
            applied += did_apply
            writer_calls += 1
            writes_correct += int(did_apply and writer_class == role * 3 + payload_values[role])
        observations = [*observations, dict(source_id=offered["source_id"], text=offered["text"],
            names=offered["names"], phase=phase, evidence_time=message["evidence_time"])]
        generation_delta = max(1, applied)
        delta.update(writer_calls=writer_calls, write_slots=2, text_calls=1, text_rows=2,
                     text_nonpadding_tokens=tokens, state_publications=generation_delta)
        if applied:
            delta["writes_applied"] = applied
        measured["text"] = dict(calls=1, rows=2)
        measured["writer"] = dict(calls=writer_calls, rows=writer_calls)
        outcome = "APPLIED" if applied == 2 else "PARTIAL" if applied else "REJECTED"
    else:
        require(kind in ("RETRACT", "END_SCOPE") and len(rows) == 1 and extraction is None,
                "one actual control operation")
        if kind == "RETRACT":
            op = deps.base.memory.MemoryOp(deps.base.memory.MemoryOpKind.RETRACT, state.memory_revision,
                "project", factor_id="beta", source_id=message["observation"]["source_id"],
                evidence_time=message["evidence_time"])
            phase = "withdraw"
        else:
            op = deps.base.memory.MemoryOp(deps.base.memory.MemoryOpKind.END_SCOPE,
                                           state.memory_revision, "project")
            phase = "end_scope"
        state, applied = _apply_record(bank, state, op, rows[0], dict(phase=phase), deps)
        outcome = "APPLIED" if applied else "REJECTED"
        generation_delta = 1
        delta["state_publications"] = 1
    require(command["outcome"] == outcome and command["rejection_reason"] == rejected,
            "command outcome/guard contradicts actual operation")
    _counter(command["session_work"], "operation work")
    require(_same(command["session_work"], {k: v for k, v in delta.items() if v}), "operation work delta")
    _check_models(command["measured_models"], measured)
    return state, observations, generation_delta, delta, measured, applied, writes_correct


def _query_work(work, model_work, rows):
    for row in rows:
        for family in QUERY_FAMILIES:
            count = row["trace"].count(family)
            work[family + "_calls"] += count
            if family in model_work:
                model_work[family]["calls"] += count
                model_work[family]["rows"] += count
        work["bank_reads"] += row["bank_reads"]


def _semantic_correct(case, label, decisions):
    correct = 0
    for role, row in enumerate(decisions):
        answer = row["result"]
        if label == "noop_empty" or (role == 1 and label in ("retracted", "ended", "noop_ended")):
            out_of_scope = role == 1 and label in ("ended", "noop_ended")
            wanted_cov = 3 if out_of_scope else 2
            wanted_action = "SUPPRESS_OUT_OF_SCOPE" if out_of_scope else "SUPPRESS_MISSING"
            ok = (answer["coverage"] == wanted_cov and answer["action"] == wanted_action
                  and answer["port"] is None and answer["answer"] is None)
        else:
            values = case["initial"] if label in ("asserted", "committed", "noop_committed") else case["replacement"]
            ok = (answer["coverage"] == (1 if label == "asserted" else 0)
                  and answer["action"] == "ANSWER" and answer["port"] == role
                  and answer["answer"] == values[role])
        correct += int(ok)
    return correct


def validate_trajectory(case, result, expected_steps, *, oracle=False):
    """Validate saved integrity and return accuracy/work; learned mistakes stay valid."""
    require(type(oracle) is bool, "oracle flag")
    _expected_steps(case, expected_steps)
    _keys(result, ("binding", "names", "steps", "final_work"), "command trajectory")
    names = list(parent.observation(case, "initial").names)
    require(_same(result["names"], names), "trajectory namespace")
    binding = sessions._binding(result["binding"])
    deps = parent.dependencies()
    bank = deps.base.c216.build_bank()
    require(binding["bridge_sha256"] == sessions.digest(sessions.bridge_record(bank)), "fixed bridge binding")
    require(type(result["steps"]) is list and len(result["steps"]) == len(expected_steps), "complete trajectory steps")
    state, observations, work = bank.initial_state(), [], Counter()
    generation = operation_count = command_index = 0
    counts = Counter(dict(commands_total=0, commands_correct=0, noop_total=0, false_mutation_proposals=0,
        noop_actual_mutations=0, noop_downstream_forward_calls=0, actual_mutations=0, write_slots=0,
        write_slots_correct=0, fresh_decisions=0, fresh_decisions_correct=0, lease_probes=0,
        stale_lease_probes=0, current_lease_probes=0, numeric_descriptor_checks=0))
    selector_work = dict(calls=0, rows=0, nonpadding_tokens=0)
    operation_models, total_models = _zero_models(), _zero_models()
    for step, expected in zip(result["steps"], expected_steps, strict=True):
        _keys(step, ("label", "command_result", "lease_probes", "snapshot", "work_after_queries"), "trajectory step")
        require(step["label"] == expected["label"], "actual stage label")
        command = step["command_result"]
        _keys(command, ("schema", "origin", "message", "prediction", "selection", "outcome", "rejection_reason",
                       "before", "after", "operations", "extraction", "session_work", "measured_models"), "command result")
        require(command["schema"] == commands.SCHEMA and _same(command["message"], expected["message"]),
                "actual command message/schema")
        maintenance = expected["expected_operation"] == "COMMIT"
        if maintenance:
            require(command["origin"] == "maintenance" and command["prediction"] == "COMMIT"
                    and command["selection"] is None, "explicit maintenance identity")
        elif oracle:
            require(command["origin"] == "oracle" and command["selection"] is None
                    and command["prediction"] == expected["expected_operation"], "oracle class without selector")
        else:
            require(command["origin"] == "learned", "candidate selector identity")
            predicted = _selection(command["selection"], command["message"]["command_text"])
            require(command["prediction"] == predicted, "predicted command adoption")
            for key in selector_work:
                selector_work[key] += command["selection"][key]
        _snapshot(command["before"], state, observations, names, binding, generation, operation_count, work)
        old_generation = generation
        state, observations, added_generation, delta, measured, applied, writes_correct = _replay_operation(
            case, command_index, command, state, bank, observations, deps)
        work.update(delta)
        generation += added_generation
        operation_count += len(command["operations"])
        _snapshot(command["after"], state, observations, names, binding, generation, operation_count, work)
        _add_models(operation_models, measured)
        _add_models(total_models, measured)
        counts["actual_mutations"] += applied
        counts["write_slots"] += delta.get("write_slots", 0)
        counts["write_slots_correct"] += writes_correct
        if not maintenance:
            counts["commands_total"] += 1
            counts["commands_correct"] += int(command["prediction"] == expected["expected_operation"])
            if expected["expected_operation"] == "NOOP":
                counts["noop_total"] += 1
                counts["false_mutation_proposals"] += int(command["prediction"] != "NOOP")
                counts["noop_actual_mutations"] += applied
                counts["noop_downstream_forward_calls"] += sum(x["calls"] for x in measured.values())
            command_index += 1
        snapshot = step["snapshot"]
        require(type(snapshot) is dict and snapshot.get("label") == expected["label"], "query snapshot stage")
        persistence._snapshot_from_actual_state(snapshot, bank, state)
        counts["numeric_descriptor_checks"] += 1
        probes = step["lease_probes"]
        require(type(probes) is list and len(probes) == 2, "two prebound lease probes")
        for role, probe in enumerate(probes):
            _keys(probe, ("query", "status", "result", "trace", "bank_reads"), "prebound probe")
            if generation != old_generation:
                wanted = dict(query=parent.FACTORS[role], status="STALE_REQUEST", result=None,
                              trace=["freshness"], bank_reads=0)
                counts["stale_lease_probes"] += 1
            else:
                wanted = snapshot["decisions"][role]
                counts["current_lease_probes"] += 1
            require(_same(probe, wanted), "prebound lease freshness/result/work")
        _query_work(work, total_models, probes)
        _query_work(work, total_models, snapshot["decisions"])
        _counter(step["work_after_queries"], "post-query work")
        require(_same(step["work_after_queries"], dict(work)), "query/probe work continuity")
        counts["lease_probes"] += 2
        counts["fresh_decisions"] += 2
        counts["fresh_decisions_correct"] += _semantic_correct(case, step["label"], snapshot["decisions"])
    _counter(result["final_work"], "final session work")
    require(_same(result["final_work"], dict(work)), "final work differs from complete trajectory")
    return dict(**counts, commands_exact=counts["commands_correct"] == counts["commands_total"],
                semantic_exact=counts["fresh_decisions_correct"] == counts["fresh_decisions"],
                lease_guards=True, command_selector_work=selector_work,
                operation_measured_models=operation_models, measured_models=total_models,
                session_work=dict(sorted(work.items())))
