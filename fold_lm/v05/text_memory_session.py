"""Strict persisted reference for the bounded C352 typed text-memory interface.

This is a CPU reference, not a crash-durable database, portable request protocol,
general language parser or concurrent runtime. Raw observations remain retained.
Restoration reads their bytes for checkpoint integrity; it does not tokenize,
infer their values, replay MemoryOps or restore a live request/answer cache.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import math
import re

import torch
from torch import nn

from . import memory_bank as bankmod
from . import memory_bridge as memory
from .state import Provenance, ProvenanceKind
from fold_lm.v05_benchmarks import model_c352_text_memory_connection as pilot

SCHEMA = "fold-c353-text-memory-session-v1"
MAX_CHECKPOINT_BYTES = 1024 * 1024
MAX_OBSERVATIONS = 64
MAX_TEXT_BYTES = 4096
MAX_ID_BYTES = 512
MODEL_FAMILIES = ("text", "writer", "coverage", "selector", "reader")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
KEYS = frozenset({("global", "alpha"), ("project", "beta")})
ADAPTER_CONTRACT = dict(
    name="c353-typed-c352-reference-v1", fixed_roles=["alpha", "beta"],
    scopes=["global", "project"], token_slots=64, unrestricted_argmax_classes=256,
    value_bytes=[48, 49, 50], semantic_scalars=[-1, 0, 1],
    text_dtype="float64", memory_dtype="float32", bank_dtype="float64",
    retained_raw_observations=True, hypothesis_support=False,
    request_ownership="fresh-in-process-owner-on-restore", operation_history=False,
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def blob(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(blob(value)).hexdigest()


ADAPTER_SHA256 = digest(ADAPTER_CONTRACT)


def _keys(value, keys, label):
    require(type(value) is dict and set(value) == set(keys), label + " fields")


def _integer(value, label):
    require(type(value) is int and 0 <= value <= 2**53 - 1, label + " integer")
    return value


def _text(value, label, limit=MAX_ID_BYTES):
    require(type(value) is str and bool(value.strip()) and "\x00" not in value, label + " text")
    require(len(value.encode("utf-8")) <= limit, label + " byte limit")
    return value


def _names(value):
    require(type(value) in (tuple, list) and len(value) == 2, "two names required")
    result = tuple(_text(x, "name", 64) for x in value)
    require(len(set(result)) == 2 and all(not any(c in x for c in ";=") for x in result),
            "known-name namespace")
    return result


def _binding(value):
    _keys(value, ("adapter_sha256", "bridge_sha256", "models"), "binding")
    _keys(value["models"], MODEL_FAMILIES, "model binding")
    require(value["adapter_sha256"] == ADAPTER_SHA256, "adapter binding")
    for x in (value["bridge_sha256"], *value["models"].values()):
        require(type(x) is str and HEX64.fullmatch(x) is not None, "binding SHA256")
    return json.loads(blob(value))


def _tensor_record(tensor):
    require(isinstance(tensor, torch.Tensor) and tensor.dtype == torch.float64
            and tensor.device.type == "cpu" and bool(torch.isfinite(tensor).all()),
            "finite CPU float64 checkpoint tensor")
    return dict(dtype="float64", shape=list(tensor.shape), values=tensor.detach().tolist())


def _tensor(value, shape, label):
    _keys(value, ("dtype", "shape", "values"), label)
    require(value["dtype"] == "float64" and type(value["shape"]) is list
            and all(type(x) is int for x in value["shape"]) and value["shape"] == list(shape),
            label + " tensor representation")
    def check(values, dims):
        require(type(values) is list and len(values) == dims[0], label + " tensor shape")
        if len(dims) > 1:
            for row in values:
                check(row, dims[1:])
        else:
            require(all(type(x) is float and math.isfinite(x) for x in values), label + " float64 values")
    check(value["values"], shape)
    return torch.tensor(value["values"], dtype=torch.float64, device="cpu")


def bridge_record(bank):
    require(type(bank) is bankmod.ChunkedMemoryBank, "fixed bank type")
    bridge = bank.numeric
    return dict(
        schema="c353-fixed-bank-binding-v1", variable_dim=bridge.variable_dim,
        update_rank=bridge.update_rank, readout_dim=bridge.readout_dim,
        base={name: _tensor_record(getattr(bridge, "_" + name)) for name in ("J", "eta", "Q", "U")},
        registry=[dict(relation_key=key, W=_tensor_record(bridge._registry[key].W),
                       b=_tensor_record(bridge._registry[key].b)) for key in sorted(bridge._registry)],
        capsule={name: _tensor_record(getattr(bridge._capsule, name)) for name in ("y0", "g", "V", "K")},
    )


def binding_for(text_model, stack, *, deps=None):
    require(isinstance(text_model, nn.Module), "text model type")
    _keys(stack, MODEL_FAMILIES[1:], "stack")
    require(all(isinstance(x, nn.Module) for x in stack.values()), "stack model types")
    d = pilot.dependencies() if deps is None else deps
    bank = d.base.c216.build_bank()
    models = {"text": pilot.model_fingerprint(text_model)}
    models.update({name: pilot.model_fingerprint(stack[name]) for name in MODEL_FAMILIES[1:]})
    return dict(adapter_sha256=ADAPTER_SHA256, bridge_sha256=digest(bridge_record(bank)), models=models)


def _record(value):
    return dict(factor_id=value.factor_id, scope_id=value.scope_id, relation_key=value.relation_key,
                assumed=value.assumed, provenance=dict(source_id=value.provenance.source_id,
                kind=value.provenance.kind.value, revision=value.provenance.revision,
                evidence_time=value.provenance.evidence_time))


def state_record(state):
    require(type(state) is bankmod.ChunkedMemoryState, "chunked state type")
    h = state.h2
    return dict(memory_revision=state.memory_revision, evidence_revision=state.evidence_revision,
                evidence_time=state.evidence_time,
                h2=dict(storage_epoch=h.storage_epoch, reflected_evidence_revision=h.reflected_evidence_revision,
                        reflected_evidence_time=h.reflected_evidence_time, W=_tensor_record(h.W),
                        b=_tensor_record(h.b), factors=[_record(x) for x in h.factors]),
                hot_records=[_record(x) for x in state.hot_records],
                tombstones=[list(x) for x in state.tombstones], ended_scopes=list(state.ended_scopes))


def _records(values, bank, label):
    require(type(values) is list and len(values) <= len(KEYS), label + " record list")
    result = []
    for value in values:
        _keys(value, ("factor_id", "scope_id", "relation_key", "assumed", "provenance"), label)
        for name in ("factor_id", "scope_id", "relation_key"):
            _text(value[name], name)
        require((value["scope_id"], value["factor_id"]) in KEYS, "typed factor/scope binding")
        require(value["relation_key"] in bank.numeric._registry
                and value["relation_key"].startswith(value["factor_id"] + "-class-"), "typed relation binding")
        require(value["assumed"] is False, "typed session supports observed records only")
        p = value["provenance"]
        _keys(p, ("source_id", "kind", "revision", "evidence_time"), "provenance")
        require(p["kind"] == "observed", "observed provenance required")
        provenance = Provenance(_text(p["source_id"], "source"), ProvenanceKind.OBSERVED,
                                _integer(p["revision"], "provenance revision"),
                                _integer(p["evidence_time"], "provenance time"))
        result.append(memory.MemoryRecord(value["factor_id"], value["scope_id"],
                                          value["relation_key"], provenance, False))
    require([(x.scope_id, x.factor_id) for x in result]
            == sorted((x.scope_id, x.factor_id) for x in result), label + " canonical record order")
    return tuple(result)


def _state(value, bank):
    _keys(value, ("memory_revision", "evidence_revision", "evidence_time", "h2", "hot_records",
                  "tombstones", "ended_scopes"), "state")
    h = value["h2"]
    _keys(h, ("storage_epoch", "reflected_evidence_revision", "reflected_evidence_time", "W", "b", "factors"), "H2")
    clocks = [_integer(value[k], k) for k in ("memory_revision", "evidence_revision", "evidence_time")]
    hclocks = [_integer(h[k], k) for k in ("storage_epoch", "reflected_evidence_revision", "reflected_evidence_time")]
    require(hclocks[1] <= clocks[1] and hclocks[2] <= clocks[2], "future H2 reflection")
    factors, hot = _records(h["factors"], bank, "H2"), _records(value["hot_records"], bank, "H1")
    tomb = value["tombstones"]
    require(type(tomb) is list and len(tomb) <= len(KEYS), "tombstone list")
    require(all(type(x) is list and len(x) == 2 and all(type(y) is str for y in x)
                and tuple(x) in KEYS for x in tomb), "typed tombstones")
    require(tomb == sorted(tomb), "canonical tombstone order")
    ended = value["ended_scopes"]
    require(type(ended) is list and all(type(x) is str and x == "project" for x in ended)
            and len(ended) <= 1, "typed ended scopes")
    w, b = _tensor(h["W"], (bank.rank, bank.rank), "H2 W"), _tensor(h["b"], (bank.rank,), "H2 b")
    # Both bank.read and bank.full_reference consume the stored aggregate. Derive
    # the expected aggregate from actual retained factors instead of trusting it.
    status, derived_w, derived_b, _ = bank._aggregate_records(factors)
    require(status is bankmod.BankReadStatus.SUPPORTED and torch.equal(w, derived_w)
            and torch.equal(b, derived_b), "H2 aggregate contradicts retained factors")
    state = bankmod.ChunkedMemoryState(*clocks,
        bankmod.H2CapsuleState(*hclocks, w, b, factors), hot,
        tuple(tuple(x) for x in tomb), tuple(ended))
    require(state_record(state) == value, "state representation roundtrip")
    return state


def observation_index(observations):
    result, offset = {}, 0
    for ordinal, item in enumerate(observations):
        raw = item["text"].encode("utf-8")
        require(item["source_id"] not in result, "duplicate observation source")
        result[item["source_id"]] = dict(ordinal=ordinal, offset=offset, bytes=len(raw),
                                         sha256=hashlib.sha256(raw).hexdigest())
        offset += len(raw)
    return result


def _observations(values, names):
    require(type(values) is list and len(values) <= MAX_OBSERVATIONS, "observation count limit")
    last = -1
    for value in values:
        _keys(value, ("source_id", "text", "names", "phase", "evidence_time"), "observation")
        _text(value["source_id"], "observation source")
        _text(value["text"], "raw observation", MAX_TEXT_BYTES)
        require(type(value["names"]) is list and _names(value["names"]) == names, "observation namespace")
        require(value["phase"] in ("initial", "replacement"), "observation phase")
        stamp = _integer(value["evidence_time"], "observation time")
        require(stamp > last and stamp < 2**53 - 1, "observation time order")
        last = stamp + 1
    observation_index(values)
    return values


@dataclass(frozen=True)
class DecodedCheckpoint:
    bank: bankmod.ChunkedMemoryBank
    state: bankmod.ChunkedMemoryState
    names: tuple[str, str]
    binding: dict
    observations: list
    source_index: dict
    payload: dict


def decode_checkpoint(raw, expected_sha256, expected_binding, *, expected_names=None, deps=None):
    """Validate trusted byte/binding expectations and reconstruct data, without models.

    Raw text bytes are decoded/hashed for integrity only. No tokenizer, extractor,
    Writer, MemoryOp replay, RequestSession, callable or owner is restored here.
    """
    require(type(raw) is bytes and 0 < len(raw) <= MAX_CHECKPOINT_BYTES, "checkpoint byte limit")
    require(type(expected_sha256) is str and HEX64.fullmatch(expected_sha256) is not None,
            "external expected checkpoint SHA256 required")
    require(hashlib.sha256(raw).hexdigest() == expected_sha256, "checkpoint SHA256 mismatch")
    wanted = _binding(expected_binding)
    def unique(pairs):
        result = {}
        for key, item in pairs:
            require(key not in result, "duplicate checkpoint key")
            result[key] = item
        return result
    def invalid(value):
        raise ValueError("nonfinite checkpoint JSON: " + value)
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid)
    _keys(value, ("schema", "names", "binding", "state", "observations", "source_index"), "checkpoint")
    require(value["schema"] == SCHEMA and blob(value) == raw, "canonical checkpoint schema/bytes")
    require(type(value["names"]) is list, "checkpoint names list")
    names = _names(value["names"])
    if expected_names is not None:
        require(names == _names(expected_names), "expected namespace mismatch")
    binding = _binding(value["binding"])
    require(binding == wanted, "checkpoint binding mismatch")
    d = pilot.dependencies() if deps is None else deps
    bank = d.base.c216.build_bank()
    require(digest(bridge_record(bank)) == binding["bridge_sha256"], "fixed bridge binding mismatch")
    state = _state(value["state"], bank)
    observations = _observations(value["observations"], names)
    index = observation_index(observations)
    require(type(value["source_index"]) is dict and value["source_index"] == index,
            "raw observation index mismatch")
    # Compare canonical bytes too: Python equality alone treats True as integer 1.
    require(blob(value["source_index"]) == blob(index), "typed raw observation index")
    by_source = {x["source_id"]: x for x in observations}
    for record in state.h2.factors + state.hot_records:
        event = by_source.get(record.provenance.source_id)
        require(event is not None and record.provenance.evidence_time in
                (event["evidence_time"], event["evidence_time"] + 1), "record source/time is not retained")
    return DecodedCheckpoint(bank, state, names, binding, observations, index, value)


class TextMemorySession:
    """Typed two-entity reference with real frozen text/Writer decisions.

    `operations` and `work` describe work in this process only and are not part of
    the checkpoint. Checkpoints retain complete raw observations and current typed
    memory, not an inferred-value cache, future inputs or historical operation log.
    """
    def __init__(self, text_model, stack, names, binding, *, deps=None):
        d = pilot.dependencies() if deps is None else deps
        wanted = _binding(binding)
        require(binding_for(text_model, stack, deps=d) == wanted, "live model binding mismatch")
        bank = d.base.c216.build_bank()
        self._attach(text_model, stack, _names(names), wanted, d, bank, bank.initial_state(), [])

    def _attach(self, text_model, stack, names, binding, deps, bank, state, observations):
        self.text_model, self.stack, self.names, self.binding, self.d = text_model, dict(stack), names, binding, deps
        self.bank, self.state = bank, state
        self.observations = json.loads(blob(observations))
        self.source_index = observation_index(self.observations)
        self.operations, self.work = [], Counter()
        self.session = self.d.leases.RequestSession((self.bank, self.state),
            lambda pair, query: self.d.dispatch.request_for(self.d.base, pair[0], pair[1], query))

    def _publish(self, state):
        self.state = state
        self.session.publish((self.bank, self.state))
        self.work["state_publications"] += 1

    def observe(self, event, phase, *, evidence_time=None):
        require(type(event) is pilot.Observation and event.names == self.names, "observation ABI/namespace")
        require(phase in ("initial", "replacement"), "write phase")
        stamp = (1 if phase == "initial" else 3) if evidence_time is None else evidence_time
        _integer(stamp, "write time")
        require(stamp < 2**53 - 1 and stamp > self.state.evidence_time, "new observation time")
        require(event.source_id not in self.source_index, "duplicate observation source")
        retained = dict(source_id=event.source_id, text=event.text, names=list(event.names),
                        phase=phase, evidence_time=stamp)
        prospective = [*self.observations, retained]
        _observations(prospective, self.names)
        extraction = pilot.extract_values(self.text_model, event)
        kind = memory.MemoryOpKind.ASSERT if phase == "initial" else memory.MemoryOpKind.REPLACE
        state, publications, rows, counters = self.state, [], [], Counter()
        for role, byte in enumerate(extraction["predictions"]):
            decision = pilot.writer_prediction(self.stack["writer"], byte, role)
            counters["writer_calls"] += decision["calls"]
            counters["write_slots"] += 1
            row = dict(source_id=event.source_id, phase=phase, role=role, **decision)
            if decision["status"] == "PREDICTED":
                op = self.d.base.c218.memory_op(kind, state, decision["writer_class"], stamp + role, event.source_id)
                row["proposed"] = pilot.operation_record(op)
                try:
                    updated, read = self.bank.apply(state, op)
                except ValueError as error:
                    if not pilot.semantic_rejection(kind.value, error):
                        raise
                    row.update(status="OPERATION_REJECTED", reason=str(error))
                else:
                    require(read is None, "mutation returned query")
                    state = updated
                    publications.append(state)
                    counters["writes_applied"] += 1
                    row["status"] = "APPLIED"
            rows.append(row)
        # Unexpected/schema/numeric failures above cannot publish a partial pair.
        self.observations = prospective
        self.source_index = observation_index(prospective)
        self.operations.extend(rows)
        self.work.update(counters)
        self.work.update(text_calls=extraction["calls"], text_rows=extraction["rows"],
                         text_nonpadding_tokens=extraction["nonpadding_tokens"])
        for updated in publications or [state]:
            self._publish(updated)
        return dict(extraction=extraction, operations=rows)

    def commit(self):
        updated, status = self.bank.commit(self.state)
        row = dict(phase="commit", status=status.value)
        self.operations.append(row)
        self.work["commit_calls"] += 1
        self._publish(updated)
        return row

    def retract(self, *, source_id="c352:trusted-withdrawal", evidence_time=5):
        _text(source_id, "withdrawal source")
        _integer(evidence_time, "withdrawal time")
        require(evidence_time > self.state.evidence_time, "new withdrawal time")
        op = memory.MemoryOp(memory.MemoryOpKind.RETRACT, self.state.memory_revision, "project",
                             factor_id="beta", source_id=source_id, evidence_time=evidence_time)
        return self._control(op, "withdraw")

    def end_scope(self):
        return self._control(memory.MemoryOp(memory.MemoryOpKind.END_SCOPE,
                                            self.state.memory_revision, "project"), "end_scope")

    def _control(self, op, phase):
        try:
            updated, read = self.bank.apply(self.state, op)
        except ValueError as error:
            if not pilot.semantic_rejection(op.kind.value, error):
                raise
            updated = self.state
            row = dict(phase=phase, status="OPERATION_REJECTED", reason=str(error), proposed=pilot.operation_record(op))
        else:
            require(read is None, "control returned query")
            row = dict(phase=phase, status="APPLIED", proposed=pilot.operation_record(op))
        self.operations.append(row)
        self._publish(updated)
        return row

    def bind(self, query):
        require(query in pilot.FACTORS and type(query) is str, "typed query role")
        return self.session.bind(query)

    def execute(self, lease):
        result = self.session.execute(lease, self.stack["coverage"], self.stack["selector"], self.stack["reader"])
        self.work.update({name + "_calls": result.trace.count(name)
                          for name in ("coverage", "selector", "provider", "reader")})
        self.work["bank_reads"] += result.bank_reads
        return result

    def query(self, query):
        return self.execute(self.bind(query))

    def checkpoint(self):
        require(binding_for(self.text_model, self.stack, deps=self.d) == self.binding, "changed live model binding")
        require(digest(bridge_record(self.bank)) == self.binding["bridge_sha256"], "changed live bank binding")
        raw = blob(dict(schema=SCHEMA, names=list(self.names), binding=self.binding,
                        state=state_record(self.state), observations=self.observations,
                        source_index=self.source_index))
        decode_checkpoint(raw, hashlib.sha256(raw).hexdigest(), self.binding,
                          expected_names=self.names, deps=self.d)
        return raw

    @classmethod
    def restore(cls, raw, expected_sha256, text_model, stack, names, expected_binding, *, deps=None):
        d = pilot.dependencies() if deps is None else deps
        decoded = decode_checkpoint(raw, expected_sha256, expected_binding, expected_names=names, deps=d)
        require(binding_for(text_model, stack, deps=d) == decoded.binding, "restored live model binding mismatch")
        result = cls.__new__(cls)
        result._attach(text_model, stack, decoded.names, decoded.binding, d,
                       decoded.bank, decoded.state, decoded.observations)
        return result
