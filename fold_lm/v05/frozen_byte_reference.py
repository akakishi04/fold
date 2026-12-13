"""Opt-in scoring with one retained, authenticated C362 FINAL byte model.

This facade is reference software, not a new scientific result or native Q1
qualification. It reads no corpus and performs no work at import. Callers
explicitly supply text and choose a seed/arm; every window resets hidden state.
The private model retains the accepted implementation's trainable parameter
flags for validation, but this API only evaluates under inference mode. It is
not a security sandbox around Python access to private attributes.

The inherited constructor preserves CPU Torch RNG state. Its torch.manual_seed
call can affect accelerator seeds; all-device RNG preservation is not promised.
This facade does not call accelerator RNG APIs or initialize CUDA.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import math
import threading
import time

from ..v05_benchmarks import c362_shared_basis_contract as contract

MAX_DOCUMENTS = 64
MAX_DOCUMENT_BYTES = 8192
MAX_TOTAL_BYTES = 65536
MAX_DOCUMENT_ID_BYTES = 128
DIRECT_DEPENDENCY_PATHS = (
    "fold_lm/v05/causal_byte_shared_basis.py",
    "fold_lm/v05_benchmarks/c362_final_reference.py",
    "fold_lm/v05_benchmarks/c362_shared_basis_contract.py",
    "fold_lm/v05_benchmarks/c362_shared_basis_evidence.py",
    "fold_lm/v05_benchmarks/c360_wikitext_data.py",
)
require = contract.require


def _runtime():
    import torch
    require(torch.get_default_dtype() == torch.float32 and torch.get_num_threads() == 2
            and torch.are_deterministic_algorithms_enabled(),
            "explicit float32 default, two CPU threads and deterministic algorithms required")
    return torch


def _documents_snapshot(documents):
    """Validate every bound before constructing windows or forwarding a model."""
    require(type(documents) is list, "explicit document list required")
    require(0 < len(documents) <= MAX_DOCUMENTS, "one to 64 documents required")
    rows = tuple(documents)
    require(0 < len(rows) <= MAX_DOCUMENTS, "one to 64 documents required")
    require(all(type(row) is dict for row in rows), "document dictionaries required")
    rows = [dict(row) for row in rows]
    prepared, metadata, seen, total = [], [], set(), 0
    for row in rows:
        require(set(row) == {"id", "text"}, "exact document id/text fields")
        identity, text = row["id"], row["text"]
        require(type(identity) is str and 0 < len(identity) <= MAX_DOCUMENT_ID_BYTES
                and not any(c in identity for c in ("\0", "\r", "\n")),
                "nonempty bounded document ID without NUL or line breaks")
        require(len(identity.encode("utf-8", errors="strict")) <= MAX_DOCUMENT_ID_BYTES
                and identity not in seen, "unique document IDs within 128 UTF-8 bytes")
        require(type(text) is str and 0 < len(text) <= MAX_DOCUMENT_BYTES,
                "nonempty bounded document text")
        raw = text.encode("utf-8", errors="strict")
        require(len(raw) <= MAX_DOCUMENT_BYTES, "document exceeds 8192 UTF-8 bytes; no truncation")
        total += len(raw)
        require(total <= MAX_TOTAL_BYTES, "documents exceed 65536 UTF-8 bytes; no truncation")
        seen.add(identity)
        prepared.append(dict(id=identity, text=text))
        metadata.append(dict(id=identity, utf8_bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
    return prepared, metadata, total


class FrozenByteReference:
    """Retain one accepted FINAL owner and score bounded caller-supplied text.

    Constructing this class directly accepts only native pinned owners. Use
    ``from_fixture`` explicitly for invented software tests. Global numerical
    settings are checked, never changed. Calls on one reference cannot overlap.
    A started neural evaluation that fails before completing its result prevents
    reuse, even if no completed-forward counter advanced. An invalid document
    request performs no forward and leaves reuse available.
    """

    def __init__(self, owner):
        self._initialize(owner, fixture=False)

    @classmethod
    def from_repository(cls, root, *, seed, arm):
        """Explicitly load existing accepted models/receipt and select one owner."""
        from ..v05_benchmarks import c362_final_reference as final
        started = time.perf_counter()
        owner = final.load_final_bundle(root).select(seed, arm)
        source_seconds = time.perf_counter() - started
        reference = cls(owner)
        resources = json.loads(reference._load_resources_json)
        resources["source_load_seconds"] = source_seconds
        resources["load_wall_seconds"] = time.perf_counter() - started
        resources["scope"] = "explicit repository authentication/selection plus one owner construction and restore"
        reference._load_resources_json = contract.canonical_bytes(resources)
        return reference

    @classmethod
    def from_fixture(cls, owner):
        """Explicit invented owner; this path cannot authorize native evidence."""
        reference = cls.__new__(cls)
        reference._initialize(owner, fixture=True)
        return reference

    def _initialize(self, owner, *, fixture):
        from ..v05_benchmarks import c362_final_reference as final
        started = time.perf_counter()
        final.validate_owner(owner, allow_fixture=fixture)
        require(owner.test_fixture is fixture, "explicit native/fixture reference constructor")
        authentication_seconds = time.perf_counter() - started
        torch = _runtime()
        from . import causal_byte_shared_basis as model_api

        self._owner = owner
        self._configuration_json = owner.configuration_json
        self._parent_state_sha256 = owner.state_sha256
        self._parent_binding = owner.parent_binding
        self._fixture = fixture
        self._score_lock = threading.Lock()
        configuration = json.loads(owner.configuration_json)
        rng_before = torch.get_rng_state().clone()
        start = time.perf_counter()
        self._model = model_api.CausalByteSharedBasis(owner.seed, owner.arm,
            model_api.SharedBasisConfig(**configuration))
        construction_seconds = time.perf_counter() - start
        require(self._model.forward_calls == self._model.core_calls == 0,
                "one constructor without neural work")
        start = time.perf_counter()
        model_api.restore_state(self._model, json.loads(owner.state_json))
        self._model.eval()
        require(contract.digest(model_api.state_record(self._model)) == owner.state_sha256,
                "lossless accepted FINAL state restore")
        restore_seconds = time.perf_counter() - start
        require(torch.equal(torch.get_rng_state(), rng_before), "constructor preserves CPU Torch RNG")
        self._model_identity = id(self._model)
        self._forward_total = self._core_total = 0
        self._evaluation_incomplete = False
        self._validate_retained()
        resources = dict(model_constructions=1, parent_model_restores=1,
            authentication_seconds=authentication_seconds, construction_seconds=construction_seconds,
            restore_seconds=restore_seconds, source_load_seconds=None,
            load_wall_seconds=time.perf_counter() - started,
            parameters=contract.parameter_count(owner.arm, configuration),
            logical_parameter_bytes=contract.parameter_count(owner.arm, configuration) * 8,
            scope="supplied typed owner authentication plus one construction and restore; upstream file IO excluded",
            rng_scope="CPU Torch RNG preserved; inherited constructor may affect accelerator seeds")
        self._load_resources_json = contract.canonical_bytes(resources)

    def _validate_retained(self):
        from ..v05_benchmarks import c362_final_reference as final
        from . import causal_byte_shared_basis as model_api
        torch = _runtime()
        final.validate_owner(self._owner, allow_fixture=self._fixture)
        require(self._owner.test_fixture is self._fixture
                and self._owner.configuration_json == self._configuration_json
                and self._owner.state_sha256 == self._parent_state_sha256
                and self._owner.parent_binding == self._parent_binding,
                "unchanged reference owner binding")
        model = self._model
        require(id(model) == self._model_identity and type(model) is model_api.CausalByteSharedBasis,
                "same retained accepted model object")
        require((model.seed, model.arm) == (self._owner.seed, self._owner.arm)
                and contract.canonical_bytes(asdict(model.config)) == self._configuration_json,
                "retained model identity and configuration")
        require(all(module.training is False for module in model.modules())
                and (model.arm == "dense" or model.core.execution_mode == "materialized"),
                "retained owner must remain in materialized evaluation mode")
        require(all(p.device.type == "cpu" and p.dtype == torch.float64 and p.grad is None
                    for p in model.parameters()), "CPU-double parameters without accumulated gradients")
        require(contract.digest(model_api.state_record(model)) == self._parent_state_sha256,
                "retained FINAL state changed")
        require(type(model.forward_calls) is int and type(model.core_calls) is int,
                "integer retained owner counters")

    def score_documents(self, documents):
        """Score exact supplied UTF-8 bytes plus one excerpt-end EOS per document.

        Return copied JSON-compatible provenance, metrics and measured costs.
        No raw logits, hidden continuation, model selection or acceptance gate
        is returned. The output buffer account is not total process memory.
        """
        require(self._score_lock.acquire(blocking=False), "reference scoring call already in progress")
        try:
            return self._score_documents(documents)
        finally:
            self._score_lock.release()

    def _score_documents(self, documents):
        require(self._evaluation_incomplete is False,
                "incomplete previous neural evaluation; construct a new reference")
        import numpy as np
        from . import causal_byte_shared_basis as model_api
        from ..v05_benchmarks import c360_wikitext_data as data
        from ..v05_benchmarks import c362_shared_basis_evidence as evidence

        started = time.perf_counter()
        torch = _runtime()
        rng_before = torch.get_rng_state().clone()
        verification_started = time.perf_counter()
        self._validate_retained()
        verification_seconds = time.perf_counter() - verification_started
        model = self._model
        before = (model.forward_calls, model.core_calls)
        require(before == (self._forward_total, self._core_total),
                "unaccounted or incomplete previous neural work; construct a new reference")
        try:
            prepared, metadata, byte_count = _documents_snapshot(documents)
            configuration = json.loads(self._configuration_json)
            windows = data.make_windows(prepared, seq_len=configuration["window"])
            labels, document_ids = evidence._ordered_targets(windows, configuration["window"])
            targets = byte_count + len(prepared)
            require(len(labels) == targets and sum(v < 256 for v in labels) == byte_count
                    and labels.count(contract.EOS) == len(prepared), "complete byte and excerpt-end EOS population")
            batches = math.ceil(len(windows) / configuration["batch_size"])
            raw = np.empty((targets, contract.VOCAB), dtype="<f8")
            rows, window_cursor = 0, 0
            self._evaluation_incomplete = True
            evaluation_started = time.perf_counter()
            with torch.inference_mode():
                for logits, batch_labels, identities in model_api.evaluate_windows(model, windows):
                    count = len(batch_labels)
                    require(logits.dtype == torch.float64 and logits.device.type == "cpu"
                            and tuple(logits.shape) == (count, contract.VOCAB)
                            and rows + count <= targets, "complete bounded CPU-double target logits")
                    require(batch_labels.tolist() == labels[rows:rows + count]
                            and identities == [w["id"] for w in windows[window_cursor:window_cursor + len(identities)]],
                            "exact global document/window/target order")
                    value = logits.numpy()
                    require(np.isfinite(value).all(), "finite output logits")
                    raw[rows:rows + count] = value
                    rows += count
                    window_cursor += len(identities)
            evaluation_seconds = time.perf_counter() - evaluation_started
            require(rows == targets and window_cursor == len(windows), "every supplied target evaluated once")
            forwards, core_calls = model.forward_calls - before[0], model.core_calls - before[1]
            require(forwards == batches and core_calls == len(contract.ROUTES) * batches,
                    "observed evaluation batch and route counts")
            metric_started = time.perf_counter()
            metrics = evidence._metrics(raw, labels, document_ids)
            metric_seconds = time.perf_counter() - metric_started
            raw_bytes = int(raw.nbytes)
            require(raw_bytes == targets * contract.VOCAB * 8, "bounded full-class float64 output buffer")
            del raw
        finally:
            verification_started = time.perf_counter()
            self._validate_retained()
            require(torch.equal(torch.get_rng_state(), rng_before), "scoring preserves CPU Torch RNG")
            verification_seconds += time.perf_counter() - verification_started

        self._forward_total, self._core_total = model.forward_calls, model.core_calls
        result = dict(schema="fold-frozen-byte-reference-score-v1", software_score_only=True,
            test_fixture=self._fixture, seed=self._owner.seed, arm=self._owner.arm,
            configuration=configuration, parent_binding=self._parent_binding,
            parent_state_sha256=self._parent_state_sha256,
            provenance=json.loads(self._owner.parent_record_json),
            input=dict(documents=metadata, documents_sha256=contract.digest(prepared),
                labels_sha256=contract.digest(labels), windows_sha256=contract.digest(windows),
                counts=dict(articles=len(prepared), bytes=byte_count, eos=len(prepared),
                            targets=targets, windows=len(windows), batches=batches)),
            metrics=metrics,
            work=dict(model_constructions_this_call=0, parent_restores_this_call=0,
                optimizer_constructions=0, backward_calls=0, optimizer_updates=0,
                training_forwards=0, evaluation_forwards=forwards, neural_forwards=forwards,
                core_calls=core_calls, memory_sessions_executed=0),
            owner_load_resources=json.loads(self._load_resources_json),
            resources=dict(evaluation_seconds=evaluation_seconds, metric_seconds=metric_seconds,
                state_verification_seconds=verification_seconds, logit_buffer_bytes=raw_bytes,
                logit_buffer_scope="full-class float64 output array only; excludes model, input, metric temporaries and process RSS"),
            semantics=dict(device="cpu", precision="float64", arithmetic="materialized",
                hidden_state="reset for every window; no cross-window or cross-call continuation",
                eos="end of supplied excerpt, not a natural document-end claim",
                runtime_qualification="not assessed by this API",
                status="opt-in software scoring; no scientific gate or standard adoption"))
        result["resources"]["score_wall_seconds"] = time.perf_counter() - started
        self._evaluation_incomplete = False
        return result
