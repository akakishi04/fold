"""C361 frozen precision/device adapter with explicit numerical policy.

V5-F support only: imports perform no model construction, artifact access,
CUDA initialization or runtime mutation. FinalOwner is a data carrier; the
experiment supervisor authenticates its parent bytes and protects inputs.
"""
from __future__ import annotations

import os
import platform
import sys

import torch
from torch import nn

from ..v05_benchmarks import c360_core_evidence as evidence
from ..v05_benchmarks.c360_final_parent import FinalOwner
from .c360_cpu_reference import _decode_owner
from .causal_byte_core_ablation import BATCH_SIZE, PAD, VOCAB, WINDOW, pack_windows
from .modules import HighPrecisionFixedRoutingCore, LearnedCoreConfig

_CONFIGURED = False
_CUDA_CONFIGURED = False
_IEEE_KEYS = ("global", "cuda_matmul", "cudnn", "cudnn_conv", "cudnn_rnn")


def _device(device):
    result = torch.device(device)
    evidence.require(result == torch.device("cpu") or result == torch.device("cuda:0"),
                     "explicit cpu or cuda:0 execution device")
    return result


def _cudnn_operator_precision(operator):
    """Reach Torch 2.10's real precision proxy despite lazy submodule imports.

    CudnnModule owns conv/rnn proxies as class attributes. Importing
    torch.backends.cudnn.rnn installs a same-named module on the instance,
    shadowing its rnn proxy; assigning that module's fp32_precision would
    only create a Python attribute. Resolve the original class-owned proxy
    for both reads and writes. Its accessors operate on Torch's backend
    state. A missing or changed proxy fails closed, never skips this policy.
    """
    evidence.require(operator in ("conv", "rnn"), "registered cuDNN operator")
    proxy = getattr(type(torch.backends.cudnn), operator)
    evidence.require(proxy.backend == "cuda" and proxy.op == operator,
                     "Torch cuDNN operator precision proxy required")
    return proxy


def _precision_flags():
    return dict(zip(_IEEE_KEYS, (
        torch.backends.fp32_precision,
        torch.backends.cuda.matmul.fp32_precision,
        torch.backends.cudnn.fp32_precision,
        _cudnn_operator_precision("conv").fp32_precision,
        _cudnn_operator_precision("rnn").fp32_precision,
    ), strict=True))


def _check_runtime(device):
    evidence.require(_CONFIGURED, "configure_runtime must precede adapter use")
    evidence.require(torch.get_num_threads() == 2 and torch.get_default_dtype() == torch.float32,
                     "two CPU threads and unchanged float32 default")
    evidence.require(torch.are_deterministic_algorithms_enabled()
                     and not torch.is_deterministic_algorithms_warn_only_enabled()
                     and torch.backends.cudnn.deterministic
                     and not torch.backends.cudnn.benchmark, "strict deterministic runtime")
    evidence.require(all(value == "ieee" for value in _precision_flags().values()),
                     "IEEE precision on every selected backend/operator")
    evidence.require(not torch.is_autocast_enabled("cpu") and not torch.is_autocast_enabled("cuda"),
                     "autocast is excluded")
    evidence.require(os.environ.get("TORCH_ALLOW_TF32_CUBLAS_OVERRIDE") != "1",
                     "TF32 environment override is excluded")
    if device.type == "cuda":
        evidence.require(_CUDA_CONFIGURED and torch.cuda.is_initialized(),
                         "CUDA must be explicitly configured before use")
        evidence.require(os.environ.get("CUBLAS_WORKSPACE_CONFIG") == ":4096:8",
                         "registered deterministic cuBLAS workspace")


def configure_runtime(device):
    """Set and verify policy before the requested CUDA device is initialized.

    The supervisor sets CUBLAS_WORKSPACE_CONFIG before launching this process.
    A GPU request never falls back to CPU. This function uses only PyTorch
    2.10's new fp32_precision APIs; it does not touch legacy allow_tf32 flags.
    CPU calls do not probe CUDA availability or initialize CUDA. Their cuDNN
    version metadata is None (unqueried): Torch's version query can initialize
    CUDA while checking device compatibility, even without a GPU tensor.
    """
    global _CONFIGURED, _CUDA_CONFIGURED
    execution_device = _device(device)
    evidence.require(torch.get_default_dtype() == torch.float32, "unchanged float32 default")
    evidence.require(not torch.is_autocast_enabled("cpu") and not torch.is_autocast_enabled("cuda"),
                     "configure outside autocast")
    evidence.require(os.environ.get("TORCH_ALLOW_TF32_CUBLAS_OVERRIDE") != "1",
                     "TF32 environment override is excluded")
    if execution_device.type == "cuda":
        evidence.require(not torch.cuda.is_initialized(), "configure before CUDA initialization")
        evidence.require(os.environ.get("CUBLAS_WORKSPACE_CONFIG") == ":4096:8",
                         "supervisor must set deterministic cuBLAS workspace before startup")
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True, warn_only=False)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.backends.fp32_precision = "ieee"
    torch.backends.cuda.matmul.fp32_precision = "ieee"
    torch.backends.cudnn.fp32_precision = "ieee"
    _cudnn_operator_precision("conv").fp32_precision = "ieee"
    _cudnn_operator_precision("rnn").fp32_precision = "ieee"
    _CONFIGURED = True
    device_identity = None
    if execution_device.type == "cuda":
        evidence.require(torch.cuda.is_available(), "requested CUDA device is unavailable")
        torch.cuda.init()
        props = torch.cuda.get_device_properties(execution_device)
        device_identity = dict(index=0, name=props.name, total_memory=int(props.total_memory),
                               major=int(props.major), minor=int(props.minor),
                               multi_processor_count=int(props.multi_processor_count),
                               uuid=str(props.uuid) if hasattr(props, "uuid") else None)
        _CUDA_CONFIGURED = True
    _check_runtime(execution_device)
    return dict(schema="fold-c361-runtime-policy-v1", execution_device=str(execution_device),
                python=sys.version, platform=platform.platform(), torch_version=str(torch.__version__),
                cuda_runtime_version=torch.version.cuda,
                cudnn_version=(torch.backends.cudnn.version() if execution_device.type == "cuda" else None),
                intraop_threads=torch.get_num_threads(), interop_threads=torch.get_num_interop_threads(),
                default_dtype=str(torch.get_default_dtype()),
                deterministic_algorithms=torch.are_deterministic_algorithms_enabled(),
                deterministic_warn_only=torch.is_deterministic_algorithms_warn_only_enabled(),
                cudnn_benchmark=bool(torch.backends.cudnn.benchmark),
                cudnn_deterministic=bool(torch.backends.cudnn.deterministic),
                fp32_precision=_precision_flags(), autocast_cpu=torch.is_autocast_enabled("cpu"),
                autocast_cuda=torch.is_autocast_enabled("cuda"),
                cublas_workspace_config=os.environ.get("CUBLAS_WORKSPACE_CONFIG"),
                tf32_environment_override=os.environ.get("TORCH_ALLOW_TF32_CUBLAS_OVERRIDE"),
                device_identity=device_identity)


def _fingerprint_tensors(tensors, dtype):
    label = "float64" if dtype == torch.float64 else "float32"
    return evidence.digest({name: dict(shape=list(value.shape), dtype=label,
                                      values=value.detach().to(device="cpu").reshape(-1).tolist())
                            for name, value in sorted(tensors.items())})


class FrozenC361Adapter(nn.Module):
    """Frozen C360 computation on CPU double/single or CUDA single precision.

    The accepted canonical double records are decoded on CPU. Every float32
    tensor is cast exactly once on CPU, copied into independent module storage,
    and only then copied to CUDA when requested. The cast-state fingerprint is
    device independent. Validation and original core finite checks are included
    in forward cost; this API does not claim to time a bare GPU kernel.
    """

    def __init__(self, owner: FinalOwner, *, dtype: torch.dtype, device):
        super().__init__()
        execution_device = _device(device)
        evidence.require(dtype in (torch.float64, torch.float32)
                         and (execution_device.type == "cpu" or dtype == torch.float32),
                         "registered CPU-f64, CPU-f32 or CUDA-f32 path")
        _check_runtime(execution_device)
        tensors64 = _decode_owner(owner)
        self._source_owner = owner
        self._execution_dtype = dtype
        self._execution_device = execution_device
        self.forward_calls, self.core_calls = 0, 0
        # copy=True prevents aliasing even when dtype remains float64.
        cast_tensors = {name: value.to(dtype=dtype, device="cpu", copy=True)
                        for name, value in tensors64.items()}
        evidence.require(all(bool(torch.isfinite(value).all()) for value in cast_tensors.values()),
                         "cast produces only finite parameters")
        self._cast_state_sha256 = _fingerprint_tensors(cast_tensors, dtype)
        d = self.width
        with torch.random.fork_rng(devices=[]):
            torch.random.default_generator.manual_seed(0)
            self.embedding = nn.Embedding(VOCAB, d, padding_idx=PAD, dtype=dtype, device="cpu")
            self.gru = nn.GRU(d, d, num_layers=1, batch_first=True, dropout=0.0,
                              bidirectional=False, dtype=dtype, device="cpu")
            self.norm = nn.LayerNorm(d, dtype=dtype, device="cpu")
            self.decoder = nn.Linear(d, VOCAB, dtype=dtype, device="cpu")
            if self.arm == "core64":
                with torch.device("cpu"):
                    self.core = HighPrecisionFixedRoutingCore(LearnedCoreConfig(
                        width=d, slots=1, modules=1, hidden_mult=2)).to(dtype=dtype)
        self.load_state_dict(cast_tensors, strict=True)
        self.requires_grad_(False)
        self.eval()
        if execution_device.type == "cuda":
            # All tensors already have the execution dtype; this is a device
            # transfer only, never a CUDA-side precision conversion.
            self.to(device=execution_device)
        validate_adapter(self)
        evidence.require(state_fingerprint(self) == self.cast_state_sha256,
                         "lossless storage restoration/device transfer")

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
    def dtype(self):
        return self._execution_dtype

    @property
    def device(self):
        return self._execution_device

    @property
    def source_state_sha256(self):
        return self._source_owner.state_sha256

    @property
    def cast_state_sha256(self):
        return self._cast_state_sha256

    def train(self, mode=True):
        evidence.require(type(mode) is bool and not mode, "frozen inference owner only")
        return super().train(False)

    @torch.inference_mode()
    def forward(self, tokens, hidden=None):
        validate_adapter(self)
        evidence.require(isinstance(tokens, torch.Tensor) and tokens.dtype == torch.int64
                         and tokens.device == self.device and tokens.ndim == 2
                         and 0 < tokens.shape[0] <= BATCH_SIZE and 0 < tokens.shape[1] <= WINDOW,
                         "bounded int64 tokens already on execution device")
        evidence.require(bool(((tokens >= 0) & (tokens < VOCAB)).all()), "token ID range")
        valid = tokens != PAD
        lengths = valid.sum(dim=1)
        evidence.require(bool((lengths > 0).all()), "each row needs an observed token")
        expected = torch.arange(tokens.shape[1], device=self.device).unsqueeze(0) < lengths.unsqueeze(1)
        evidence.require(torch.equal(valid, expected), "only right padding is allowed")
        if hidden is not None:
            evidence.require(isinstance(hidden, torch.Tensor)
                             and tuple(hidden.shape) == (1, len(tokens), self.width)
                             and hidden.dtype == self.dtype and hidden.device == self.device
                             and bool(torch.isfinite(hidden).all()), "finite matching continuation hidden")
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
        evidence.require(logits.dtype == self.dtype and logits.device == self.device
                         and bool(torch.isfinite(logits).all()), "finite native-precision logits")
        next_hidden = encoded[torch.arange(len(tokens), device=self.device), lengths - 1].unsqueeze(0).clone()
        evidence.require(bool(torch.isfinite(next_hidden).all()), "finite last-observed hidden")
        self.forward_calls += 1
        return logits, next_hidden


def validate_adapter(model):
    """Validate fixed layout, frozen storage, topology and selected runtime."""
    evidence.require(type(model) is FrozenC361Adapter, "C361 frozen adapter type")
    evidence.require(type(model.seed) is int and model.seed in evidence.SEEDS
                     and type(model.arm) is str and model.arm in evidence.ARMS, "registered owner identity")
    evidence.require(model.dtype in (torch.float64, torch.float32)
                     and _device(model.device) == model.device
                     and (model.device.type == "cpu" or model.dtype == torch.float32), "registered path")
    _check_runtime(model.device)
    params = dict(model.named_parameters())
    expected = {name: list(shape) for name, shape in evidence.parameter_shapes(model.arm).items()}
    evidence.require({name: list(value.shape) for name, value in params.items()} == expected,
                     "exact native parameter layout")
    evidence.require(all(not p.requires_grad and p.grad is None and p.dtype == model.dtype
                         and p.device == model.device and bool(torch.isfinite(p).all())
                         for p in params.values()), "finite frozen parameters at execution precision/device")
    evidence.require(len({p.data_ptr() for p in params.values()}) == len(params),
                     "independent parameter storage")
    evidence.require(not list(model.buffers()) and all(not part.training for part in model.modules()),
                     "evaluation mode without hidden buffers")
    d = model.width
    evidence.require(type(model.embedding) is nn.Embedding and model.embedding.padding_idx == PAD
                     and bool((model.embedding.weight[PAD] == 0).all()), "fixed PAD embedding")
    evidence.require(type(model.gru) is nn.GRU and model.gru.input_size == d and model.gru.hidden_size == d
                     and model.gru.num_layers == 1 and model.gru.batch_first and model.gru.bias
                     and model.gru.dropout == 0 and not model.gru.bidirectional, "fixed causal GRU")
    evidence.require(type(model.norm) is nn.LayerNorm and model.norm.normalized_shape == (d,)
                     and model.norm.eps == 1e-5 and type(model.decoder) is nn.Linear,
                     "fixed normalization and decoder")
    evidence.require(type(model.forward_calls) is int and model.forward_calls >= 0
                     and type(model.core_calls) is int and model.core_calls >= 0, "valid work counters")
    if model.arm == "core64":
        evidence.require(type(model.core) is HighPrecisionFixedRoutingCore
                         and model.core.config == LearnedCoreConfig(width=d, slots=1, modules=1, hidden_mult=2)
                         and len(model.core.module_set) == 1, "fixed local two-step core")
        for block in (model.core.shared, model.core.module_set[0]):
            evidence.require(type(block.norm) is nn.LayerNorm and block.norm.normalized_shape == (d,)
                             and block.norm.eps == 1e-5 and type(block.up) is nn.Linear
                             and type(block.down) is nn.Linear and type(block.activation) is nn.GELU
                             and block.activation.approximate == "none", "fixed residual MLP operations")
        evidence.require(model.core_calls == 2 * model.forward_calls, "two core calls per completed forward")
    else:
        evidence.require(not hasattr(model, "core") and model.core_calls == 0, "control without core")


def state_fingerprint(model):
    """Hash full current state; includes CUDA-to-CPU reads when requested."""
    validate_adapter(model)
    return _fingerprint_tensors(model.state_dict(), model.dtype)


def prepare_batches(windows, device):
    """Pack native batch8/window128 on CPU, then explicitly copy to the device.

    Each row is an independent window. Targets retain IGNORE padding; the
    scientific worker masks it after forward and never carries window hidden.
    Transfer and packing work belongs to caller end-to-end accounting.
    """
    execution_device = _device(device)
    _check_runtime(execution_device)
    evidence.require(type(windows) is list and windows
                     and all(type(row) is dict and type(row.get("id")) is str for row in windows),
                     "nonempty identified windows")
    evidence.require(len({row["id"] for row in windows}) == len(windows), "unique window identities")
    result = []
    for offset in range(0, len(windows), BATCH_SIZE):
        batch = windows[offset:offset + BATCH_SIZE]
        # The accepted packer uses default-device factories. Scope them to
        # CPU explicitly rather than inheriting a process default device.
        with torch.device("cpu"):
            tokens, targets = pack_windows(batch)
        result.append((tokens.to(device=execution_device, non_blocking=False, copy=True),
                       targets.to(device=execution_device, non_blocking=False, copy=True),
                       [row["id"] for row in batch]))
    return result
