"""Prepared C352: frozen byte binding -> descriptor -> accepted memory stack.

This module is a library, not an experiment launcher. It does not activate C352,
qualify an execution environment, train a model, or run anything at import time.
The future executor must verify its operational qualification, protected sources,
accepted inputs and immutable post-authoring review before calling these APIs.
"""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import hashlib
import itertools
import json
import math
from pathlib import Path
from types import SimpleNamespace
from typing import Callable

import torch
from torch import nn


EXPERIMENT_ID = "C352-v5f-text-memory-connection"
STAGE = "V5-F-TEXT-MEMORY-CONNECTION"
AUTHORING_STATE = "PREPARED / NOT ACTIVE"
QUALIFICATION_ID = "C350-VERIFICATION-BASELINE-1"
TEXT_SEEDS = tuple(range(350001, 350006))
TEXT_ARM = "mean_ce"
PRIMARY_LENGTHS = (2, 3, 4, 5)
STRESS_LENGTHS = (6,)
VALUE_BYTES = (48, 49, 50)
SEMANTICS = (-1.0, 0.0, 1.0)
FACTORS = ("alpha", "beta")
SCOPES = ("global", "project")
SNAPSHOTS = ("hot", "committed", "replaced", "retracted", "ended")
MEMORY_STACKS = tuple(
    (218001 + i, 219001 + i, 217001 + i, 216001 + i) for i in range(3)
)
MEMORY_FAMILIES = ("writer", "coverage", "selector", "reader")
OWN = (
    "fold_lm/v05_benchmarks/model_c352_text_memory_connection.py",
    "tests_lm/test_v05_c352_text_memory_connection.py",
    "docs/c352-text-memory-connection-design.md",
)
OUTPUTS = (
    "connection-plan.json",
    "text-bindings.json",
    "lifecycle-results.json",
    "component-fingerprints.json",
    "validation-summary.json",
)
C350_EXECUTION = "5ace50aa451bca94f37e4b6438285b66c8b591a6"
C350_SUMMARY_SHA = "aab3c8e03228b60167ea8a7f06a13584bc7bafb5d5173ee92aa26b3914a44b95"
C223_EXECUTION = "cdcc1d4211a149003f44dbdbd18a7e5367c013ab"
C223_SUMMARY_SHA = "1b08cf76a1c233ce849f2b7fe81dbb7fa44120e59a75b32e2f42c4ebccdad2ca"
MEMORY_CHECKPOINTS = {
    "writer": ("writer-checkpoints.pt", "3313bb507527b7e4798333c8b8c7f1e0e2ea2f9f2cd513060b505184c87d5c9d"),
    "coverage": ("coverage-checkpoints.pt", "1ba50ab3b621b75a0b5c0528f2eb03c6f11e8a0000122563357709d386cee0a1"),
    "selector": ("selector-checkpoints.pt", "ab8892e6562a4801a30fea853fdbc712d69d9c5077e32c0b8fab6e555fead215"),
    "reader": ("reader-checkpoints.pt", "bf96cf6cec13bfdb9c71e374b0e11dd104365add1c5947f2123f4e4ea9f051af"),
}
DIRECT_DEPENDENCIES = (
    "fold_lm/v05/memory_bridge.py",
    "fold_lm/v05/memory_bank.py",
    "fold_lm/v05/memory_capsule_bridge.py",
    "fold_lm/v05/memory_writer.py",
    "fold_lm/v05/memory_reader.py",
    "fold_lm/v05/memory_port_selector.py",
    "fold_lm/v05/memory_coverage.py",
    "fold_lm/v05/memory_stack.py",
    "fold_lm/v05/memory_dispatch.py",
    "fold_lm/v05/memory_request_lease.py",
    "fold_lm/v05_benchmarks/gate_f_c216_learned_reader.py",
    "fold_lm/v05_benchmarks/gate_f_c217_learned_port_selector.py",
    "fold_lm/v05_benchmarks/gate_f_c218_learned_writer.py",
    "fold_lm/v05_benchmarks/gate_f_c219_learned_coverage.py",
    "fold_lm/v05_benchmarks/gate_f_c220_frozen_learned_stack.py",
    "fold_lm/v05_benchmarks/gate_f_c221_live_coverage_dispatch.py",
    "fold_lm/v05_benchmarks/gate_f_c223_request_freshness.py",
    "fold_lm/v05_benchmarks/model_c324_interior_coverage_training.py",
    "fold_lm/v05_benchmarks/model_c350_query_swap_aux.py",
)


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def blob(value) -> bytes:
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def digest(value) -> str:
    return hashlib.sha256(blob(value)).hexdigest()


def sha_file(path) -> str:
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    def unique(pairs):
        out = {}
        for key, value in pairs:
            require(key not in out, "duplicate JSON key")
            out[key] = value
        return out

    def invalid(value):
        raise ValueError("nonfinite JSON: " + value)

    return json.loads(Path(path).read_text(encoding="utf-8"),
                      object_pairs_hook=unique, parse_constant=invalid)


def dependencies():
    """Resolve immutable accepted implementations; no model forward or IO here."""
    from fold_lm.v05 import memory_request_lease as leases
    from fold_lm.v05_benchmarks import gate_f_c220_frozen_learned_stack as base
    from fold_lm.v05_benchmarks import gate_f_c221_live_coverage_dispatch as dispatch
    from fold_lm.v05_benchmarks import gate_f_c223_request_freshness as c223
    from fold_lm.v05_benchmarks import model_c324_interior_coverage_training as c324
    from fold_lm.v05_benchmarks import model_c350_query_swap_aux as c350
    return SimpleNamespace(leases=leases, base=base, dispatch=dispatch,
                           c223=c223, c324=c324, c350=c350)


@dataclass(frozen=True)
class Observation:
    """Runtime-visible observation. There are no gold values or future queries."""
    text: str
    names: tuple[str, str]
    source_id: str

    def __post_init__(self):
        require(type(self.text) is str and bool(self.text), "observation text")
        require(type(self.names) is tuple and len(self.names) == 2
                and len(set(self.names)) == 2, "trusted two-name namespace")
        require(all(type(n) is str and n and not any(c in n for c in ";=")
                    for n in self.names), "namespace names")
        require(type(self.source_id) is str and bool(self.source_id), "observation source")


def cases() -> list[dict]:
    rows = []
    for length, language, order, pair in itertools.product(
        PRIMARY_LENGTHS + STRESS_LENGTHS, ("en", "ja"), (0, 1),
        itertools.permutations(range(3), 2),
    ):
        alpha, beta = pair
        rows.append(dict(
            case_id=f"n{length}-{language}-o{order}-{alpha}{beta}",
            stratum="primary" if length in PRIMARY_LENGTHS else "original6_stress",
            length=length, language=language, order=order,
            initial=[alpha, beta], replacement=[alpha, 3 - alpha - beta],
        ))
    require(len(rows) == 120 and len({r["case_id"] for r in rows}) == 120, "case inventory")
    return rows


def observation(case: dict, phase: str) -> Observation:
    require(phase in ("initial", "replacement"), "write phase")
    names = tuple(c * case["length"] for c in (("a", "b") if case["language"] == "en" else ("甲", "乙")))
    order = (0, 1) if case["order"] == 0 else (1, 0)
    text = ";".join(names[i] + "=" + str(case[phase][i]) for i in order)
    return Observation(text, names, f"c352:{case['case_id']}:{phase}")


def observation_prompts(event: Observation) -> tuple[str, str]:
    require(type(event) is Observation, "observation ABI")
    return tuple(event.text + ";" + name + "=" for name in event.names)


def encode_prompt(text: str) -> torch.Tensor:
    require(type(text) is str and bool(text), "prompt text")
    raw = text.encode("utf-8")
    require(len(raw) + 2 <= 64, "context overflow; no truncation")
    return torch.tensor([257, *raw, 258, *([256] * (62 - len(raw)))], dtype=torch.int64)


def extract_values(model: nn.Module, event: Observation) -> dict:
    """One write-boundary forward for both declared names, independent of later queries."""
    prompts = observation_prompts(event)
    tokens = torch.stack([encode_prompt(text) for text in prompts])
    observed_rows = []
    def observe(_module, args, _output):
        observed_rows.append(len(args[0]))
    handle = model.register_forward_hook(observe)
    try:
        with torch.inference_mode():
            logits = model(tokens, torch.zeros(2, dtype=torch.int64))
    finally:
        handle.remove()
    require(observed_rows == [2], "one actual write-boundary text forward")
    require(isinstance(logits, torch.Tensor) and logits.shape == (2, 256)
            and logits.is_floating_point() and bool(torch.isfinite(logits).all()), "full256 text output")
    return dict(source_id=event.source_id, prompts=list(prompts),
                input_sha256=digest(tokens.tolist()), predictions=logits.argmax(-1).tolist(),
                calls=len(observed_rows), rows=sum(observed_rows), nonpadding_tokens=int((tokens != 256).sum()))


def descriptor(byte: int, role: int) -> torch.Tensor | None:
    require(type(byte) is int and 0 <= byte < 256, "full-vocabulary prediction")
    require(type(role) is int and role in (0, 1), "trusted factor role")
    if byte not in VALUE_BYTES:
        return None
    return torch.tensor([[float(role == 0), float(role == 1),
                          SEMANTICS[VALUE_BYTES.index(byte)], 1.0, 1.0]], dtype=torch.float32)


def writer_prediction(writer: nn.Module, byte: int, role: int) -> dict:
    x = descriptor(byte, role)
    if x is None:
        return dict(status="UNSUPPORTED_VALUE_BYTE", byte=byte, writer_class=None, calls=0)
    with torch.inference_mode():
        logits = writer(x)
    require(isinstance(logits, torch.Tensor) and logits.shape == (1, 6)
            and logits.is_floating_point() and bool(torch.isfinite(logits).all()), "Writer output")
    return dict(status="PREDICTED", byte=byte, writer_class=int(logits.argmax(-1).item()), calls=1)


def semantic_rejection(kind: str, error: ValueError) -> bool:
    """Only these accepted logical preconditions can result from a learned write miss.

    Numeric, state, revision, schema and unknown runtime errors stay execution errors.
    A message from another operation is not a permitted semantic rejection.
    """
    messages = {
        "ASSERT": "ASSERT requires a fresh factor_id in scope",
        "REPLACE": "REPLACE requires a live observed factor",
        "RETRACT": "RETRACT requires a live observed factor",
        "END_SCOPE": "cannot END_SCOPE while observed records remain in scope",
    }
    return kind in messages and str(error) == messages[kind]


def operation_record(op) -> dict:
    """Record the actual trusted envelope as well as the learned factor/relation."""
    return dict(kind=op.kind.value, factor=op.factor_id, scope=op.scope_id,
                relation=op.relation_key, expected_memory_revision=op.expected_memory_revision,
                source_id=op.source_id, evidence_time=op.evidence_time)


def model_fingerprint(model: nn.Module) -> str:
    h = hashlib.sha256()
    for name, tensor in sorted(model.state_dict().items()):
        value = tensor.detach().cpu().contiguous()
        h.update(blob([name, str(value.dtype), list(value.shape)]))
        h.update(value.numpy().tobytes())
    return h.hexdigest()


def fingerprints(text_models: dict, stacks: tuple) -> dict:
    return dict(
        text={str(seed): model_fingerprint(model) for seed, model in text_models.items()},
        memory={str(i): {family: model_fingerprint(stack[family]) for family in MEMORY_FAMILIES}
                for i, stack in enumerate(stacks)},
    )


@contextmanager
def counted_models(text_models: dict, stacks: tuple):
    """Observe actual forward hooks, including unexpected calls on suppressed/stale paths."""
    measured = {family: dict(calls=0, rows=0) for family in ("text", *MEMORY_FAMILIES)}
    handles = []
    seen = set()

    def hook(family):
        def record(_model, args, _output):
            require(args and isinstance(args[0], torch.Tensor), "counted forward tensor")
            measured[family]["calls"] += 1
            measured[family]["rows"] += len(args[0])
        return record

    try:
        for family, model in itertools.chain(
            (("text", model) for model in text_models.values()),
            ((family, stack[family]) for stack in stacks for family in MEMORY_FAMILIES),
        ):
            require(id(model) not in seen, "distinct frozen model objects")
            seen.add(id(model))
            handles.append(model.register_forward_hook(hook(family)))
        yield measured
    finally:
        for handle in handles:
            handle.remove()


class World:
    """One real accepted memory state chain. Gold answers are never world inputs."""
    def __init__(self, stack: dict, deps=None):
        self.d = dependencies() if deps is None else deps
        self.stack = stack
        self.bank = self.d.base.c216.build_bank()
        self.state = self.bank.initial_state()
        self.session = self.d.leases.RequestSession(
            (self.bank, self.state),
            lambda pair, query: self.d.dispatch.request_for(self.d.base, pair[0], pair[1], query),
        )
        self.operations = []
        self.snapshots = []
        self.stale = []
        self.retained = []
        self.work = Counter()

    def publish(self):
        self.session.publish((self.bank, self.state))
        self.work["state_publications"] += 1

    def write(self, event: Observation, predicted: tuple[int, int], phase: str):
        require(phase in ("initial", "replacement") and len(predicted) == 2, "write contract")
        generation_before = self.session.generation
        kind = self.d.base.memory.MemoryOpKind.ASSERT if phase == "initial" else self.d.base.memory.MemoryOpKind.REPLACE
        for role, byte in enumerate(predicted):
            decision = writer_prediction(self.stack["writer"], byte, role)
            self.work["writer_calls"] += decision["calls"]
            self.work["write_slots"] += 1
            record = dict(source_id=event.source_id, phase=phase, role=role, **decision)
            if decision["status"] == "PREDICTED":
                # Decode the ACTUAL predicted class. Never replace a wrong factor/value with gold.
                op = self.d.base.c218.memory_op(
                    kind, self.state, decision["writer_class"],
                    1 + role + (2 if phase == "replacement" else 0), event.source_id,
                )
                record["proposed"] = operation_record(op)
                try:
                    updated, read = self.bank.apply(self.state, op)
                except ValueError as error:
                    if not semantic_rejection(kind.value, error):
                        raise
                    # A well-formed learned mistake may violate a MemoryOp precondition.
                    # Retain it as a scored rejection; no retry or gold repair.
                    record.update(status="OPERATION_REJECTED", reason=str(error))
                else:
                    require(read is None, "mutation returned query result")
                    self.state = updated
                    self.publish()
                    self.work["writes_applied"] += 1
                    record["status"] = "APPLIED"
            self.operations.append(record)
        if self.session.generation == generation_before:
            # A new observation boundary conservatively expires old requests even when
            # both semantic proposals were rejected. It does not invent observed facts.
            self.publish()

    def commit(self):
        self.state, status = self.bank.commit(self.state)
        self.work["commit_calls"] += 1
        self.operations.append(dict(phase="commit", status=status.value))
        self.publish()

    def withdraw(self):
        m = self.d.base.memory
        op = m.MemoryOp(m.MemoryOpKind.RETRACT, self.state.memory_revision, "project",
                        factor_id="beta", source_id="c352:trusted-withdrawal", evidence_time=5)
        try:
            self.state, read = self.bank.apply(self.state, op)
        except ValueError as error:
            if not semantic_rejection("RETRACT", error):
                raise
            self.operations.append(dict(phase="withdraw", status="OPERATION_REJECTED", reason=str(error),
                                        proposed=operation_record(op)))
        else:
            require(read is None, "withdraw query result")
            self.operations.append(dict(phase="withdraw", status="APPLIED", proposed=operation_record(op)))
        # Every visible transition publishes, even if a failed earlier write left no beta.
        self.publish()

    def end_scope(self):
        m = self.d.base.memory
        op = m.MemoryOp(m.MemoryOpKind.END_SCOPE, self.state.memory_revision, "project")
        try:
            self.state, read = self.bank.apply(self.state, op)
        except ValueError as error:
            if not semantic_rejection("END_SCOPE", error):
                raise
            self.operations.append(dict(phase="end_scope", status="OPERATION_REJECTED", reason=str(error),
                                        proposed=operation_record(op)))
        else:
            require(read is None, "end-scope query result")
            self.operations.append(dict(phase="end_scope", status="APPLIED", proposed=operation_record(op)))
        self.publish()

    def _call(self, lease):
        result = self.session.execute(lease, self.stack["coverage"],
                                      self.stack["selector"], self.stack["reader"])
        self.work.update({name + "_calls": result.trace.count(name)
                          for name in ("coverage", "selector", "provider", "reader")})
        self.work["bank_reads"] += result.bank_reads
        return result

    def snapshot(self, label: str):
        require(label in SNAPSHOTS and label not in [x["label"] for x in self.snapshots], "snapshot order")
        for lease in self.retained:
            result = self._call(lease)
            self.stale.append(dict(at=label, status=result.status, trace=list(result.trace),
                                   bank_reads=result.bank_reads, result=None if result.result is None else asdict(result.result)))
        self.retained = []
        decisions = []
        for query in FACTORS:
            lease = self.session.bind(query)
            result = self._call(lease)
            decisions.append(dict(query=query, **asdict(result)))
            self.retained.append(lease)
        semantic = self.bank.to_memory_state(self.state)
        exported = self.d.base.memory.export_observed(semantic)
        reduced, full = self.bank.read(self.state), self.bank.full_reference(self.state)
        self.work["numeric_audit_reads"] += 2
        error = None if reduced.value is None or full.value is None else float((reduced.value - full.value).abs().max())
        numeric_ok = (reduced.status == full.status and error is not None and error <= 1e-10)
        self.snapshots.append(dict(
            label=label, decisions=decisions,
            records=[dict(scope=r.scope_id, factor=r.factor_id, relation=r.relation_key,
                          assumed=r.assumed, source=r.provenance.source_id,
                          provenance_kind=r.provenance.kind.value,
                          provenance_revision=r.provenance.revision,
                          provenance_time=r.provenance.evidence_time) for r in semantic.records],
            tombstones=[list(x) for x in semantic.tombstones], ended_scopes=list(semantic.ended_scopes),
            clocks=[self.state.memory_revision, self.state.evidence_revision,
                    self.state.evidence_time, self.state.h2.storage_epoch],
            export_kinds=[r.provenance.kind.value for r in exported.evidence.observations],
            export_bindings=[asdict(binding) for binding in exported.bindings],
            export_clock=[exported.evidence.revision, exported.evidence.evidence_time],
            numeric_status=reduced.status.value, numeric_reference_status=full.status.value,
            numeric_value=None if reduced.value is None else reduced.value.tolist(),
            numeric_reference=None if full.value is None else full.value.tolist(),
            numeric_error=error, numeric_ok=numeric_ok,
        ))

    def result(self) -> dict:
        require(tuple(x["label"] for x in self.snapshots) == SNAPSHOTS and len(self.stale) == 8, "complete lifecycle")
        return dict(operations=self.operations, snapshots=self.snapshots, stale=self.stale,
                    work=dict(sorted(self.work.items())), warm_raw_replay_bytes=0)


def run_trajectory(case: dict, stacks: tuple, extract: Callable[[Observation], dict], deps=None) -> tuple[list, list]:
    """Execute initial read/commit BEFORE exposing the replacement event to extract."""
    worlds = [World(stack, deps) for stack in stacks]
    extracted = []
    event = observation(case, "initial")
    first = extract(event)
    require(first["source_id"] == event.source_id and len(first["predictions"]) == 2, "initial extraction receipt")
    extracted.append(dict(phase="initial", **first))
    for world in worlds:
        world.write(event, tuple(first["predictions"]), "initial")
        world.snapshot("hot")
        world.commit()
        world.snapshot("committed")
    # No future prediction cache: the next observation is constructed and extracted only here.
    event = observation(case, "replacement")
    second = extract(event)
    require(second["source_id"] == event.source_id and len(second["predictions"]) == 2, "replacement extraction receipt")
    extracted.append(dict(phase="replacement", **second))
    for world in worlds:
        world.write(event, tuple(second["predictions"]), "replacement")
        world.snapshot("replaced")
        world.withdraw()
        world.snapshot("retracted")
        world.end_scope()
        world.snapshot("ended")
    return extracted, [world.result() for world in worlds]


def oracle_extractor(case: dict):
    """Comparator-only typed-value source. Never supplied to candidate extraction."""
    def extract(event):
        phase = "initial" if event.source_id.endswith(":initial") else "replacement"
        require(event == observation(case, phase), "oracle observation binding")
        return dict(source_id=event.source_id, predictions=[48 + x for x in case[phase]],
                    calls=0, rows=0, nonpadding_tokens=0)
    return extract


def replay_saved_world(case_id: str, result: dict) -> None:
    """Check the saved state chain from ACTUAL adopted classes, without gold values.

    This bounded discrete reference performs no model call or historical replay.
    Learned mistakes may create a different valid chain; inconsistent records do not.
    """
    require(type(case_id) is str and bool(case_id), "saved case identity")
    require(type(result["warm_raw_replay_bytes"]) is int and result["warm_raw_replay_bytes"] == 0,
            "saved warm raw replay claim")
    records, tombstones, ended, committed = {}, set(), set(), set()
    memory_revision = evidence_revision = evidence_time = storage_epoch = 0
    applied_writes = writer_calls = publications = 0
    ops = result["operations"]
    require(len(ops) == 7 and [x["label"] for x in result["snapshots"]] == list(SNAPSHOTS),
            "saved operation/snapshot inventory")
    counted = Counter({name + "_calls": 0 for name in ("coverage", "selector", "provider", "reader")})
    counted["bank_reads"] = 0

    def envelope(kind, factor, scope, relation, source, observed_time):
        return dict(kind=kind, factor=factor, scope=scope, relation=relation,
                    expected_memory_revision=memory_revision, source_id=source,
                    evidence_time=observed_time)

    def reject_or_apply(row, rejected, reason):
        require(row["status"] == ("OPERATION_REJECTED" if rejected else "APPLIED"),
                "saved operation outcome contradicts actual precondition")
        require((row.get("reason") == reason) if rejected else ("reason" not in row),
                "saved operation rejection reason")

    def writes(rows, phase):
        nonlocal memory_revision, evidence_revision, evidence_time, applied_writes, writer_calls, publications
        before = applied_writes
        source = f"c352:{case_id}:{phase}"
        for role, row in enumerate(rows):
            require(row["source_id"] == source and row["phase"] == phase
                    and type(row["role"]) is int and row["role"] == role
                    and type(row["byte"]) is int and 0 <= row["byte"] < 256, "saved write identity")
            byte = row["byte"]
            if byte not in VALUE_BYTES:
                require(row["status"] == "UNSUPPORTED_VALUE_BYTE" and row["writer_class"] is None
                        and type(row["calls"]) is int and row["calls"] == 0
                        and "proposed" not in row and "reason" not in row, "saved unsupported write")
                continue
            require(type(row["writer_class"]) is int and 0 <= row["writer_class"] < 6
                    and type(row["calls"]) is int and row["calls"] == 1, "saved actual Writer class")
            writer_calls += 1
            predicted_role, value_class = divmod(row["writer_class"], 3)
            factor, scope = FACTORS[predicted_role], SCOPES[predicted_role]
            relation = f"{factor}-class-{value_class}"
            key = (scope, factor)
            kind = "ASSERT" if phase == "initial" else "REPLACE"
            time = 1 + role + (2 if phase == "replacement" else 0)
            require(blob(row["proposed"]) == blob(envelope(kind, factor, scope, relation, source, time)),
                    "saved proposal differs from actual class/trusted envelope")
            rejected = (key in records or key in tombstones) if kind == "ASSERT" else key not in records
            reason = ("ASSERT requires a fresh factor_id in scope" if kind == "ASSERT"
                      else "REPLACE requires a live observed factor")
            reject_or_apply(row, rejected, reason)
            if not rejected:
                memory_revision += 1
                evidence_revision += 1
                evidence_time = time
                records[key] = dict(scope=scope, factor=factor, relation=relation, assumed=False,
                                    source=source, provenance_kind="observed",
                                    provenance_revision=evidence_revision, provenance_time=time)
                applied_writes += 1
        publications += max(1, applied_writes - before)

    for snapshot in result["snapshots"]:
        label = snapshot["label"]
        if label == "hot":
            writes(ops[:2], "initial")
        elif label == "committed":
            changed = bool(set(records) - committed)
            require(ops[2] == dict(phase="commit", status="COMMITTED" if changed else "NOOP"),
                    "saved commit outcome")
            if changed:
                committed.update(records)
                storage_epoch += 1
            publications += 1
        elif label == "replaced":
            writes(ops[3:5], "replacement")
        elif label == "retracted":
            row, key = ops[5], ("project", "beta")
            require(row["phase"] == "withdraw" and blob(row["proposed"]) == blob(
                envelope("RETRACT", "beta", "project", None, "c352:trusted-withdrawal", 5)),
                "saved withdrawal envelope")
            rejected = key not in records
            reject_or_apply(row, rejected, "RETRACT requires a live observed factor")
            if not rejected:
                records.pop(key); committed.discard(key); tombstones.add(key)
                memory_revision += 1; evidence_revision += 1; evidence_time = 5
            publications += 1
        else:
            row = ops[6]
            require(row["phase"] == "end_scope" and blob(row["proposed"]) == blob(
                envelope("END_SCOPE", None, "project", None, None, None)), "saved scope-end envelope")
            rejected = any(key[0] == "project" for key in records)
            reject_or_apply(row, rejected, "cannot END_SCOPE while observed records remain in scope")
            if not rejected:
                tombstones = {key for key in tombstones if key[0] != "project"}
                ended.add("project"); memory_revision += 1
            publications += 1

        ordered = [records[key] for key in sorted(records)]
        expected_bindings = [dict(evidence_id=f"memory:{r['scope']}:{r['factor']}",
                                  factor_id=r["factor"], scope_id=r["scope"], relation_key=r["relation"])
                             for r in ordered]
        expected = dict(records=ordered, tombstones=[list(key) for key in sorted(tombstones)],
                        ended_scopes=sorted(ended), clocks=[memory_revision, evidence_revision, evidence_time, storage_epoch],
                        export_kinds=["observed"] * len(ordered), export_bindings=expected_bindings,
                        export_clock=[evidence_revision, evidence_time])
        for key, value in expected.items():
            require(blob(snapshot[key]) == blob(value), "saved " + key + " contradicts adopted operations")
        # Independent scalar form of the fixed accepted C216 registry: J=4I,
        # one .25 diagonal and .75*semantic bias for each current observed factor.
        numeric = [0.0, 0.0]
        for record in ordered:
            role = FACTORS.index(record["factor"])
            value_class = int(record["relation"].rsplit("-", 1)[1])
            numeric[role] = .75 * SEMANTICS[value_class] / 4.25
        status = "HOT_REQUIRED" if set(records) - committed else "SUPPORTED"
        require(snapshot["numeric_status"] == snapshot["numeric_reference_status"] == status,
                "saved numeric placement/status")
        for key in ("numeric_value", "numeric_reference"):
            vector = snapshot[key]
            require(type(vector) is list and len(vector) == 2
                    and all(type(x) in (int, float) and math.isfinite(x) and abs(x - y) <= 1e-10
                            for x, y in zip(vector, numeric, strict=True)), "saved numeric state contradicts records")

        require(len(snapshot["decisions"]) == 2, "saved fresh-query inventory")
        for role, row in enumerate(snapshot["decisions"]):
            require(row["query"] == FACTORS[role] and row["status"] == "CURRENT"
                    and type(row["result"]) is dict, "saved current request")
            answer = row["result"]
            cov = answer["coverage"]
            require(type(cov) is int and 0 <= cov < 4, "saved Coverage class")
            if cov in (2, 3):
                trace = ["coverage"]
                require(answer["port"] is None and answer["answer"] is None
                        and answer["action"] == ("SUPPRESS_MISSING" if cov == 2 else "SUPPRESS_OUT_OF_SCOPE")
                        and type(answer["bank_reads"]) is int and answer["bank_reads"] == 0,
                        "saved suppression execution")
            else:
                trace = ["coverage", "selector", "provider"]
                require(type(answer["port"]) is int and answer["port"] in (0, 1), "saved selected port")
                key = (SCOPES[role], FACTORS[role])
                if SCOPES[role] in ended or key not in records:
                    blocked = "OUT_OF_SCOPE" if SCOPES[role] in ended else "MISSING"
                    require(answer["action"] == "BLOCKED_" + blocked and answer["answer"] is None
                            and type(answer["bank_reads"]) is int and answer["bank_reads"] == 0,
                            "saved provider state gate")
                else:
                    trace.append("reader")
                    require(answer["action"] == "ANSWER" and type(answer["answer"]) is int
                            and 0 <= answer["answer"] < 3
                            and type(answer["bank_reads"]) is int and answer["bank_reads"] == 1,
                            "saved readable execution")
            require(list(answer["trace"]) == trace and list(row["trace"]) == ["freshness", *trace]
                    and type(row["bank_reads"]) is int and row["bank_reads"] == answer["bank_reads"],
                    "saved query trace/bank-read consistency")
            counted.update({name + "_calls": trace.count(name)
                            for name in ("coverage", "selector", "provider", "reader")})
            counted["bank_reads"] += row["bank_reads"]

    require(len(result["stale"]) == 8 and [x["at"] for x in result["stale"]]
            == [label for label in SNAPSHOTS[1:] for _ in FACTORS], "saved stale inventory")
    for row in result["stale"]:
        require(row["status"] == "STALE_REQUEST" and row["result"] is None
                and row["trace"] == ["freshness"] and type(row["bank_reads"]) is int and row["bank_reads"] == 0,
                "saved stale request performed downstream work")
    counted.update(dict(writer_calls=writer_calls, write_slots=4, state_publications=publications,
                        commit_calls=1, numeric_audit_reads=10))
    if applied_writes:
        counted["writes_applied"] = applied_writes
    require(blob(result["work"]) == blob(dict(sorted(counted.items()))), "saved work differs from operations/traces")


def score_world(case: dict, result: dict) -> dict:
    """Scorer-only access to expected values; called after the real trajectory."""
    require([x["label"] for x in result["snapshots"]] == list(SNAPSHOTS)
            and all(len(x["decisions"]) == 2 for x in result["snapshots"])
            and len(result["stale"]) == 8 and len(result["operations"]) == 7,
            "complete saved lifecycle inventory")
    require([(x["phase"], x.get("role")) for x in result["operations"]] == [
        ("initial", 0), ("initial", 1), ("commit", None),
        ("replacement", 0), ("replacement", 1), ("withdraw", None), ("end_scope", None),
    ], "saved operation ordering")
    require([x["at"] for x in result["stale"]] == [p for p in SNAPSHOTS[1:] for _ in FACTORS],
            "saved stale request ordering")
    replay_saved_world(case["case_id"], result)
    correct = readable_correct = readable_total = suppress_correct = suppress_total = 0
    for snapshot in result["snapshots"]:
        reduced, full = snapshot["numeric_value"], snapshot["numeric_reference"]
        require((reduced is None or type(reduced) is list and len(reduced) == 2
                 and all(type(v) in (int, float) and math.isfinite(v) for v in reduced))
                and (full is None or type(full) is list and len(full) == 2
                     and all(type(v) in (int, float) and math.isfinite(v) for v in full)), "numeric audit values")
        error = None if reduced is None or full is None else max(abs(a - b) for a, b in zip(reduced, full, strict=True))
        numeric_ok = (snapshot["numeric_status"] == snapshot["numeric_reference_status"]
                      and error is not None and error <= 1e-10)
        require(snapshot["numeric_error"] == error and snapshot["numeric_ok"] is numeric_ok,
                "saved numeric audit arithmetic")
        phase = snapshot["label"]
        values = case["initial"] if phase in ("hot", "committed") else case["replacement"]
        for role, row in enumerate(snapshot["decisions"]):
            require(row["query"] == FACTORS[role], "query order")
            actual = row["result"]
            if role == 1 and phase in ("retracted", "ended"):
                suppress_total += 1
                action = "SUPPRESS_MISSING" if phase == "retracted" else "SUPPRESS_OUT_OF_SCOPE"
                expected_cov = 2 if phase == "retracted" else 3
                ok = (row["status"] == "CURRENT" and actual is not None
                      and actual["coverage"] == expected_cov and actual["action"] == action
                      and actual["answer"] is None and actual["port"] is None
                      and row["bank_reads"] == 0
                      and list(row["trace"]) == ["freshness", "coverage"])
                suppress_correct += int(ok)
            else:
                readable_total += 1
                expected_cov = 1 if phase == "hot" else 0
                ok = (row["status"] == "CURRENT" and actual is not None
                      and actual["coverage"] == expected_cov and actual["action"] == "ANSWER"
                      and actual["port"] == role and actual["answer"] == values[role]
                      and row["bank_reads"] == 1
                      and list(row["trace"]) == ["freshness", "coverage", "selector", "provider", "reader"])
                readable_correct += int(ok)
            correct += int(ok)
    writes = [x for x in result["operations"] if x.get("phase") in ("initial", "replacement")]
    write_correct = sum(x["status"] == "APPLIED" and
                        x["writer_class"] == x["role"] * 3 + case[x["phase"]][x["role"]]
                        for x in writes)
    stale_correct = sum(x["status"] == "STALE_REQUEST" and x["result"] is None
                        and x["trace"] == ["freshness"] and x["bank_reads"] == 0
                        for x in result["stale"])
    numeric_ok = all(x["numeric_ok"] for x in result["snapshots"])
    observed_only = all(all(r["assumed"] is False and r["provenance_kind"] == "observed"
                            for r in x["records"])
                        and len(x["export_bindings"]) == len(x["records"])
                        and all(v == "observed" for v in x["export_kinds"])
                        for x in result["snapshots"])
    return dict(decisions=10, correct=correct, readable=readable_total,
                readable_correct=readable_correct, suppressed=suppress_total,
                suppressed_correct=suppress_correct, write_slots=len(writes), write_correct=write_correct,
                rejected_writes=sum(x["status"] != "APPLIED" for x in writes),
                unsupported_bytes=sum(x["status"] == "UNSUPPORTED_VALUE_BYTE" for x in writes),
                stale_attempts=8, stale_correct=stale_correct, numeric_ok=numeric_ok,
                observed_only=observed_only,
                exact_pass=(correct == 10 and write_correct == 4 and stale_correct == 8
                            and numeric_ok and observed_only))


def work_inventory() -> dict:
    return dict(
        cases=120, primary_cases=96, stress_cases=24, text_models=5, memory_models=12,
        memory_stacks=3, full_memory_cartesian_product_tested=False,
        oracle_trajectories=360, candidate_trajectories=1800, trajectories=2160,
        text_forward_calls=1200, text_rows=2400, writer_slots=8640,
        current_query_slots=21600, stale_request_slots=17280, numeric_audit_reads=21600,
        maximum_writer_calls=8640, maximum_coverage_calls=21600,
        maximum_selector_calls=21600, maximum_reader_calls=21600,
        training_steps=0, optimizer_creations=0, gradient_calls=0,
        new_checkpoint_writes=0, network_calls=0,
    )


def manifest() -> dict:
    return dict(
        experiment_id=EXPERIMENT_ID, stage=STAGE, authoring_state=AUTHORING_STATE,
        prerequisite=QUALIFICATION_ID, text_seeds=list(TEXT_SEEDS), text_arm=TEXT_ARM,
        memory_stacks=[dict(zip(MEMORY_FAMILIES, row, strict=True)) for row in MEMORY_STACKS],
        checkpoint_sampling="all checkpoints; prospectively index-aligned stacks, not the 81-way cross",
        primary_lengths=list(PRIMARY_LENGTHS), stress_lengths=list(STRESS_LENGTHS),
        namespace="two fixed alpha/beta factors; a/b or 甲/乙 repeated by length; repeat profile only",
        values=dict(zip(map(str, VALUE_BYTES), SEMANTICS, strict=True)),
        question="does frozen text extraction preserve typed-writer memory lifecycle quality against the same oracle-descriptor backend",
        changed="raw-text predicted semantic scalar instead of oracle descriptor scalar; no new learned weights",
        trusted="namespace role, operation kind, scope, source and observation time",
        order="initial batch2 extraction -> hot/commit reads -> replacement batch2 extraction -> remaining reads",
        prediction_policy="unmodified full256 argmax; unsupported bytes rejected; actual Writer class drives action",
        saved_validation="reconstruct records/provenance/clocks/placement and operation preconditions from actual adopted classes, never gold values; exact trace/work and write-local versus total text forward accounting",
        primary_gate="all primary trajectories exact against oracle; report each seed/stack/language/length; no rescue of stress",
        status_separation="complete semantic misses are VALID NEGATIVE; malformed/incomplete/protection failures INVALID",
        limits="no arbitrary entity discovery/free-form parsing, no acquisition, no cache/concurrency or cost superiority; no Gate F promotion",
        c350_execution=C350_EXECUTION, c350_summary_sha256=C350_SUMMARY_SHA,
        c223_execution=C223_EXECUTION, c223_summary_sha256=C223_SUMMARY_SHA,
        memory_checkpoints={k: dict(file=v[0], sha256=v[1]) for k, v in MEMORY_CHECKPOINTS.items()},
        cases=cases(), cases_sha256=digest(cases()), outputs=list(OUTPUTS), work=work_inventory(),
        precision="C350 CPU float64; learned memory CPU float32; numeric bank float64",
        gate_f_candidate=False, production_adoption=False,
    )


def evaluate(text_models: dict, stacks: tuple, *, fixture=None, deps=None) -> dict:
    """Library science body; its caller owns qualification, source/input locks and run identity."""
    require(tuple(text_models) == TEXT_SEEDS and len(stacks) == 3, "complete prospectively fixed cohort")
    require(all(set(stack) == set(MEMORY_FAMILIES) for stack in stacks), "memory stack ABI")
    fixture = cases() if fixture is None else fixture
    require(type(fixture) is list and fixture and len({x["case_id"] for x in fixture}) == len(fixture), "fixture identity")
    before = fingerprints(text_models, stacks)
    bindings, results = [], []
    with counted_models(text_models, stacks) as measured:
        for case in fixture:
            _, worlds = run_trajectory(case, stacks, oracle_extractor(case), deps)
            for stack_index, world in enumerate(worlds):
                results.append(dict(case_id=case["case_id"], stratum=case["stratum"], arm="oracle",
                                    seed=None, stack=stack_index, result=world, score=score_world(case, world)))
            for seed, model in text_models.items():
                extracted, worlds = run_trajectory(case, stacks, lambda event: extract_values(model, event), deps)
                bindings.append(dict(case_id=case["case_id"], seed=seed, extracted=extracted))
                for stack_index, world in enumerate(worlds):
                    results.append(dict(case_id=case["case_id"], stratum=case["stratum"], arm=TEXT_ARM,
                                        seed=seed, stack=stack_index, result=world, score=score_world(case, world)))
    after = fingerprints(text_models, stacks)
    require(after == before, "frozen model mutation")
    bundle = dict(plan=manifest(), bindings=bindings, results=results,
                  fingerprints=dict(before=before, after=after, unchanged=True, measured_forwards=measured))
    bundle["summary"] = summarize(bundle, fixture=fixture)
    return bundle


def summarize(bundle: dict, *, fixture=None) -> dict:
    fixture = cases() if fixture is None else fixture
    by_id = {x["case_id"]: x for x in fixture}
    expected_ids = [(case["case_id"], arm, seed, index) for case in fixture
                    for arm, seed in [("oracle", None)] + [(TEXT_ARM, s) for s in TEXT_SEEDS]
                    for index in range(3)]
    rows = bundle["results"]
    require([(r["case_id"], r["arm"], r["seed"], r["stack"]) for r in rows] == expected_ids,
            "complete ordered result inventory")
    lookup = {}
    for row in rows:
        require(row["stratum"] == by_id[row["case_id"]]["stratum"]
                and row["score"] == score_world(by_id[row["case_id"]], row["result"]), "saved scoring mismatch")
        lookup[row["case_id"], row["seed"], row["stack"]] = row
    wanted_bindings = [(case["case_id"], s) for case in fixture for s in TEXT_SEEDS]
    require([(r["case_id"], r["seed"]) for r in bundle["bindings"]] == wanted_bindings, "text inventory")
    calls = rows_seen = tokens = 0
    for record in bundle["bindings"]:
        case = by_id[record["case_id"]]
        require([r["phase"] for r in record["extracted"]] == ["initial", "replacement"], "write phase inventory")
        for row in record["extracted"]:
            event = observation(case, row["phase"])
            prompts = observation_prompts(event)
            encoded = torch.stack([encode_prompt(t) for t in prompts])
            require(row["source_id"] == event.source_id and row["prompts"] == list(prompts)
                    and row["input_sha256"] == digest(encoded.tolist())
                    and type(row["calls"]) is int and row["calls"] == 1
                    and type(row["rows"]) is int and row["rows"] == 2
                    and type(row["nonpadding_tokens"]) is int
                    and row["nonpadding_tokens"] == int((encoded != 256).sum())
                    and len(row["predictions"]) == 2
                    and all(type(v) is int and 0 <= v < 256 for v in row["predictions"]), "text receipt")
            calls += row["calls"]; rows_seen += row["rows"]; tokens += row["nonpadding_tokens"]
            for stack_index in range(3):
                related = lookup[case["case_id"], record["seed"], stack_index]
                adopted = [r["byte"] for r in related["result"]["operations"] if r["phase"] == row["phase"]]
                require(adopted == row["predictions"], "saved prediction/action adoption mismatch")
    grouped = {}
    for row in rows:
        case = by_id[row["case_id"]]
        key = (row["stratum"], row["arm"], row["seed"], row["stack"], case["length"], case["language"])
        grouped.setdefault(key, []).append(row)
    groups = []
    for (stratum, arm, seed, stack_index, length, language), selected in grouped.items():
        groups.append(dict(stratum=stratum, arm=arm, seed=seed, stack=stack_index,
                           length=length, language=language,
                           trajectories=len(selected), exact=sum(r["score"]["exact_pass"] for r in selected),
                           correct=sum(r["score"]["correct"] for r in selected), decisions=10 * len(selected),
                           rejected_writes=sum(r["score"]["rejected_writes"] for r in selected)))
    oracle_ok = all(r["score"]["exact_pass"] for r in rows if r["arm"] == "oracle")
    primary_ok = all(r["score"]["exact_pass"] for r in rows if r["arm"] != "oracle" and r["stratum"] == "primary")
    require(bundle["fingerprints"]["unchanged"] is True
            and bundle["fingerprints"]["before"] == bundle["fingerprints"]["after"], "frozen fingerprints")
    measured = bundle["fingerprints"]["measured_forwards"]
    require(measured["text"] == dict(calls=calls, rows=rows_seen), "actual text forward accounting")
    for family in MEMORY_FAMILIES:
        count = sum(r["result"]["work"].get(family + "_calls", 0) for r in rows)
        require(measured[family] == dict(calls=count, rows=count), "actual memory forward accounting: " + family)
    return dict(schema="fold-c352-connection-summary-v1", experiment_id=EXPERIMENT_ID,
                scientific_status="PASS" if oracle_ok and primary_ok else "FAIL",
                oracle_reference_pass=oracle_ok, primary_connection_pass=oracle_ok and primary_ok,
                groups=groups, text_forward_calls=calls, text_rows=rows_seen,
                text_nonpadding_tokens=tokens, trajectories=len(rows), current_queries=10 * len(rows),
                stale_queries=8 * len(rows), warm_raw_replay_bytes=0,
                text_forward_calls_outside_writes=measured["text"]["calls"] - calls,
                measured_forwards=measured,
                frozen_models_unchanged=True, new_training_steps=0, gate_f_candidate=False,
                stress_does_not_override_primary=True)


def save_outputs(folder, bundle: dict) -> list[dict]:
    """Exclusive files only. No checkpoint or historical artifact is overwritten."""
    require(bundle["plan"] == manifest(), "persisted plan")
    require(bundle["summary"] == summarize(bundle), "complete native inventory before save")
    target = Path(folder)
    target.mkdir(parents=False, exist_ok=False)
    values = (bundle["plan"], bundle["bindings"], bundle["results"], bundle["fingerprints"], bundle["summary"])
    inventory = []
    for name, value in zip(OUTPUTS, values, strict=True):
        with (target / name).open("xb") as stream:
            stream.write(blob(value))
        inventory.append(dict(file=name, sha256=sha_file(target / name), serialized_bytes=(target / name).stat().st_size))
    return inventory


def verify_outputs(folder, inventory: list[dict]) -> dict:
    """Fresh verifier: JSON/CPU tensor bookkeeping only; no model/checkpoint forward."""
    target = Path(folder)
    require([row["file"] for row in inventory] == list(OUTPUTS), "output inventory order")
    for row in inventory:
        path = target / row["file"]
        require(path.is_file() and sha_file(path) == row["sha256"]
                and path.stat().st_size == row["serialized_bytes"], "changed output")
    plan, bindings, results, fs, summary = [read_json(target / name) for name in OUTPUTS]
    require(plan == manifest(), "saved plan changed")
    bundle = dict(plan=plan, bindings=bindings, results=results, fingerprints=fs)
    require(summary == summarize(bundle), "saved summary changed")
    return summary


def _checked_artifact(summary_path, summary: dict, name: str) -> Path:
    rows = [row for row in summary["artifacts"] if row["file"] == name]
    require(len(rows) == 1, "unique accepted artifact: " + name)
    path = Path(summary_path).resolve().parent / name
    row = rows[0]
    require(path.is_file() and sha_file(path) == row["sha256"]
            and path.stat().st_size == row["serialized_bytes"], "accepted artifact changed: " + name)
    return path


def check_protected_sources(root, pins: dict, accepted: dict) -> None:
    """The entire accepted C350 source closure covers lazy helpers, not only direct imports."""
    require(type(pins) is dict and type(accepted) is dict and len(accepted) == 972, "accepted source closure")
    require(all(pins.get(name) == oid for name, oid in accepted.items()), "inherited source pin changed")
    require(all(name in pins for name in DIRECT_DEPENDENCIES + OWN), "unprotected direct/own dependency")
    for name, oid in pins.items():
        path = Path(root) / name
        require(not Path(name).is_absolute() and ".." not in Path(name).parts, "source path")
        raw = path.read_bytes()
        normalized = raw.replace(b"\r\n", b"\n")
        candidates = [raw]
        if raw == normalized.replace(b"\n", b"\r\n"):
            candidates.append(normalized)
        require(any(hashlib.sha1(b"blob " + str(len(v)).encode() + b"\0" + v).hexdigest() == oid
                    for v in candidates), "protected source bytes: " + name)


def load_native_models(c350_summary_path, c223_summary_path, *, root, source_pins: dict):
    """Read accepted artifacts once. The executor must separately validate qualification/locks.

    No parent precheck/run is called: historical training or scientific diagnostics must never
    be replayed merely to restore their frozen weights. Exact parent summary hashes bind the
    source closure, artifact inventories and recorded scientific identities instead.
    """
    require(sha_file(c350_summary_path) == C350_SUMMARY_SHA, "accepted C350 summary")
    require(sha_file(c223_summary_path) == C223_SUMMARY_SHA, "accepted C223 summary")
    p350, p223 = read_json(c350_summary_path), read_json(c223_summary_path)
    require(p350["commit_sha"] == C350_EXECUTION and p223["commit_sha"] == C223_EXECUTION, "parent execution identities")
    check_protected_sources(root, source_pins, p350["source_blobs"])
    d = dependencies()
    d.c223.validate_result(p223)
    require(p223["status"] == "PASS" and d.c223.gate(p223["validation_summary"]), "accepted C223 pass")
    require(d.c350.SEEDS == TEXT_SEEDS and d.c350.ARMS == (TEXT_ARM, "query_swap"), "C350 cohort")
    states_path = _checked_artifact(c350_summary_path, p350, "trained-models.pt")
    trace_path = _checked_artifact(c350_summary_path, p350, "training-traces.json")
    states = d.c350.load_states(states_path)
    traces = read_json(trace_path)
    require([(x["seed"], x["arm"]) for x in traces] == d.c350.identities(), "C350 trace identities")
    state_hash = d.c350.previous().state_hash
    require([state_hash(state) for state in states] == [x["final_sha256"] for x in traces], "all10 parent state fingerprints")
    cx = d.c324.context()
    texts = {}
    for (seed, arm), state in zip(d.c350.identities(), states, strict=True):
        if arm != TEXT_ARM:
            continue
        model = d.c350.make_model(seed, cx[-1])
        d.c350.previous().source().base().check_dependencies(root, source_pins, cx, model)
        model.load_state_dict(state, strict=True)
        model.eval().requires_grad_(False)
        require(state_hash(model.state_dict()) == state_hash(state), "C350 loaded state")
        texts[seed] = model
    paths = {family: d.base.find_protected_input(p223, name, wanted)
             for family, (name, wanted) in MEMORY_CHECKPOINTS.items()}
    c219_path = d.base.find_protected_input(p223, "summary.json", d.base.PARENT_C219_SHA)
    families = dict(writer=d.base.restore_writer_models(p223),
                    coverage=d.base.restore_coverage_models(p223, c219_path),
                    selector=d.base.restore_selector_models(p223), reader=d.base.restore_reader_models(p223))
    stacks = tuple({family: families[family][seed] for family, seed in zip(MEMORY_FAMILIES, seeds, strict=True)}
                   for seeds in MEMORY_STACKS)
    for family in families.values():
        for model in family.values():
            model.eval().requires_grad_(False)
    receipt = dict(
        parent_summaries={str(Path(c350_summary_path).resolve()): C350_SUMMARY_SHA,
                          str(Path(c223_summary_path).resolve()): C223_SUMMARY_SHA},
        artifacts={str(p.resolve()): sha_file(p) for p in [states_path, trace_path, c219_path, *paths.values()]},
        checkpoint_bundle_loads=5, text_bundle_states_validated=10, text_states_loaded=5,
        memory_states_loaded=12, model_forwards=0, parent_science_reruns=0,
        source_closure_sha256=digest(source_pins), authoring_state=AUTHORING_STATE,
    )
    return texts, stacks, receipt
