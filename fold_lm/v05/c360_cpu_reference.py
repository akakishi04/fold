"""Prepared frozen CPU-float64 adapter for the C360 FINAL state layout.

This V5-F support component does not register or run a scientific experiment.
The caller must obtain owners from the authenticated parent loader and bind
their provenance, source, runtime, inputs and total work before native use.
Constructible FinalOwner records alone are not proof of C360 provenance.
Import performs no artifact reads, construction, fitting or evaluation.
"""
from __future__ import annotations

import torch
from torch import nn

from ..v05_benchmarks import c360_core_evidence as evidence
from ..v05_benchmarks.c360_final_parent import FinalOwner, PARENT_MODELS_BYTES
from .causal_byte_core_ablation import BATCH_SIZE, IGNORE, PAD, VOCAB, WINDOW, pack_windows
from .modules import HighPrecisionFixedRoutingCore, LearnedCoreConfig


def _decode_owner(owner):
    evidence.require(type(owner) is FinalOwner, "explicit FINAL owner record")
    evidence.require(type(owner.seed) is int and owner.seed in evidence.SEEDS
                     and type(owner.arm) is str and owner.arm in evidence.ARMS,
                     "registered C360 seed and arm")
    evidence.require(type(owner.state_json) is bytes
                     and 0 < len(owner.state_json) <= PARENT_MODELS_BYTES
                     and type(owner.state_sha256) is str, "bounded immutable state bytes")
    record = owner.state_record()
    evidence.require(evidence.canonical_bytes(record) == owner.state_json,
                     "canonical state bytes without duplicate keys")
    arrays = evidence.check_state(record, owner.arm)
    evidence.require(bool((arrays["embedding.weight"][PAD] == 0).all()),
                     "zero PAD embedding")
    return {name: torch.tensor(value, dtype=torch.float64, device="cpu")
            for name, value in arrays.items()}


class FrozenC360CPUReference(nn.Module):
    """Independent frozen storage with the original C360 forward operation order.

    All forwards run in inference mode and perform CPU-float64 validation.
    These checks are part of this adapter's work, not a kernel-only timer.
    Counters describe this instance's successful forwards/core calls only;
    they are not a native workload lease or a cross-process accounting system.
    """

    def __init__(self, owner: FinalOwner):
        super().__init__()
        tensors = _decode_owner(owner)
        evidence.require(torch.get_default_dtype() == torch.float32,
                         "preserve the original float32 default")
        self._source_owner = owner
        self.forward_calls = 0
        self.core_calls = 0
        d = self.width
        # Constructors allocate independent storage. Restore every parameter
        # before inference; temporary samples neither consume caller CPU RNG
        # nor seed/initialize CUDA. Keep the accepted core constructor intact.
        with torch.random.fork_rng(devices=[]):
            torch.random.default_generator.manual_seed(0)
            self.embedding = nn.Embedding(VOCAB, d, padding_idx=PAD,
                                          dtype=torch.float64, device="cpu")
            self.gru = nn.GRU(d, d, num_layers=1, batch_first=True, dropout=0.0,
                              bidirectional=False, dtype=torch.float64, device="cpu")
            self.norm = nn.LayerNorm(d, dtype=torch.float64, device="cpu")
            self.decoder = nn.Linear(d, VOCAB, dtype=torch.float64, device="cpu")
            if self.arm == "core64":
                with torch.device("cpu"):
                    self.core = HighPrecisionFixedRoutingCore(LearnedCoreConfig(
                        width=d, slots=1, modules=1, hidden_mult=2)).to(dtype=torch.float64)
        self.load_state_dict(tensors, strict=True)
        self.requires_grad_(False)
        self.eval()
        assert_parent_state(self)

    @property
    def seed(self):
        return self._source_owner.seed

    @property
    def arm(self):
        return self._source_owner.arm

    @property
    def width(self):
        return 88 if self.arm == "gru88" else 64

    @property
    def source_state_sha256(self):
        return self._source_owner.state_sha256

    def train(self, mode=True):
        evidence.require(type(mode) is bool and not mode, "frozen inference owner only")
        return super().train(False)

    @torch.inference_mode()
    def forward(self, tokens, hidden=None):
        validate_reference(self)
        evidence.require(isinstance(tokens, torch.Tensor) and tokens.dtype == torch.int64
                         and tokens.device.type == "cpu" and tokens.ndim == 2
                         and tokens.shape[0] > 0 and 0 < tokens.shape[1] <= WINDOW,
                         "nonempty bounded CPU-int64 token matrix")
        evidence.require(bool(((tokens >= 0) & (tokens < VOCAB)).all()), "token ID range")
        valid = tokens != PAD
        lengths = valid.sum(dim=1)
        evidence.require(bool((lengths > 0).all()), "each row needs an observed token")
        expected = torch.arange(tokens.shape[1], device="cpu").unsqueeze(0) < lengths.unsqueeze(1)
        evidence.require(torch.equal(valid, expected), "only right padding is allowed")
        if hidden is not None:
            evidence.require(isinstance(hidden, torch.Tensor)
                             and tuple(hidden.shape) == (1, len(tokens), self.width)
                             and hidden.dtype == torch.float64 and hidden.device.type == "cpu"
                             and bool(torch.isfinite(hidden).all()), "finite continuation hidden state")
        encoded, _ = self.gru(self.embedding(tokens), hidden)
        decoded = encoded
        if self.arm == "core64":
            context = encoded.reshape(-1, 1, self.width)
            working = torch.zeros_like(context)
            for _ in range(2):
                working = self.core(working, context, route_index=0)
                self.core_calls += 1
            decoded = working.reshape_as(encoded)
        logits = self.decoder(self.norm(decoded))
        evidence.require(bool(torch.isfinite(logits).all()), "finite causal byte logits")
        next_hidden = encoded[torch.arange(len(tokens), device="cpu"), lengths - 1].unsqueeze(0).clone()
        evidence.require(bool(torch.isfinite(next_hidden).all()), "finite last-observed hidden state")
        self.forward_calls += 1
        return logits, next_hidden


def validate_reference(model):
    """Validate frozen CPU storage and fixed topology without hashing every call."""
    evidence.require(type(model) is FrozenC360CPUReference, "frozen CPU reference type")
    evidence.require(type(model.seed) is int and model.seed in evidence.SEEDS
                     and model.arm in evidence.ARMS, "reference identity")
    params = dict(model.named_parameters())
    evidence.require({name: tuple(value.shape) for name, value in params.items()}
                     == evidence.parameter_shapes(model.arm), "exact native parameter layout")
    evidence.require(all(not p.requires_grad and p.grad is None
                         and p.dtype == torch.float64 and p.device.type == "cpu"
                         and bool(torch.isfinite(p).all()) for p in params.values()),
                     "finite frozen CPU-double parameters without gradients")
    evidence.require(len({p.data_ptr() for p in params.values()}) == len(params),
                     "independent parameter storage")
    evidence.require(not list(model.buffers()) and all(not m.training for m in model.modules()),
                     "evaluation mode without hidden buffers")
    d = model.width
    evidence.require(type(model.embedding) is nn.Embedding and model.embedding.padding_idx == PAD
                     and bool((model.embedding.weight[PAD] == 0).all()), "fixed PAD embedding")
    evidence.require(type(model.gru) is nn.GRU and model.gru.input_size == d
                     and model.gru.hidden_size == d and model.gru.num_layers == 1
                     and model.gru.batch_first and model.gru.bias
                     and model.gru.dropout == 0 and not model.gru.bidirectional,
                     "fixed unidirectional one-layer GRU")
    evidence.require(type(model.norm) is nn.LayerNorm and model.norm.normalized_shape == (d,)
                     and model.norm.eps == 1e-5 and type(model.decoder) is nn.Linear,
                     "fixed normalization and decoder")
    evidence.require(type(model.forward_calls) is int and model.forward_calls >= 0
                     and type(model.core_calls) is int and model.core_calls >= 0,
                     "nonnegative instance work counters")
    if model.arm == "core64":
        evidence.require(type(model.core) is HighPrecisionFixedRoutingCore
                         and model.core.config == LearnedCoreConfig(width=d, slots=1, modules=1, hidden_mult=2)
                         and len(model.core.module_set) == 1, "fixed position-local route-zero core")
        for block in (model.core.shared, model.core.module_set[0]):
            evidence.require(type(block.norm) is nn.LayerNorm and block.norm.normalized_shape == (d,)
                             and block.norm.eps == 1e-5 and type(block.up) is nn.Linear
                             and type(block.down) is nn.Linear and type(block.activation) is nn.GELU
                             and block.activation.approximate == "none", "fixed residual MLP operations")
        evidence.require(model.core_calls == 2 * model.forward_calls, "two successful core calls per forward")
    else:
        evidence.require(not hasattr(model, "core") and model.core_calls == 0, "control without core")


def frozen_state_record(model):
    """Export fresh canonical-compatible records, never mutable tensor aliases."""
    validate_reference(model)
    return {name: dict(shape=list(value.shape), dtype="float64",
                       values=value.detach().reshape(-1).tolist())
            for name, value in sorted(model.state_dict().items())}


def assert_parent_state(model):
    """Full state fingerprint check; perform outside a kernel-only timing span."""
    evidence.require(evidence.digest(frozen_state_record(model)) == model.source_state_sha256,
                     "frozen state differs from supplied parent")


def evaluate_windows(model, windows, *, batch_size=BATCH_SIZE):
    """Yield ordered valid-target logits with a fresh hidden state for each batch.

    Each row is one independently reset C360 window. Continuation hidden is
    supported by forward for software checks, never carried by this evaluator.
    Exhaust or close this generator to execute its final fingerprint check.
    """
    evidence.require(type(windows) is list and windows
                     and type(batch_size) is int and 0 < batch_size <= BATCH_SIZE,
                     "nonempty windows and bounded positive batch")
    assert_parent_state(model)
    try:
        for offset in range(0, len(windows), batch_size):
            batch = windows[offset:offset + batch_size]
            tokens, targets = pack_windows(batch)
            logits, _ = model(tokens, hidden=None)
            valid = targets != IGNORE
            yield logits[valid].contiguous(), targets[valid].contiguous(), [r["id"] for r in batch]
    finally:
        assert_parent_state(model)
