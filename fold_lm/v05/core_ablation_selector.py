"""C358 V5-F command selectors with and without the existing iterative core.

Both arms use C355's flat_aux supervision and byte-only decoding.  The smaller
arm copies the initial byte embedding, causal GRU, normalization and head; it
contains no dormant core.  This is a structural ablation, not a parameter- or
compute-matched architecture comparison.  Importing this module constructs no
model and starts no training, inference, resource measurement or external work.
"""
from __future__ import annotations

import copy
import math
import sys
import time

import torch
from torch import nn

from . import factored_command_selector as base

BOS, EOS, PAD = base.BOS, base.EOS, base.PAD
blob, require = base.blob, base.require
command_bytes, encode_commands, validate_tokens = base.command_bytes, base.encode_commands, base.validate_tokens
model_fingerprint, tensor_fingerprint = base.model_fingerprint, base.tensor_fingerprint
training_tensors = base.training_tensors
LABELS, MENTIONED_LABELS, INTENT_LABELS = base.LABELS, base.MENTIONED_LABELS, base.INTENT_LABELS
TOKEN_SLOTS, MAX_COMMAND_BYTES = base.TOKEN_SLOTS, base.MAX_COMMAND_BYTES
WIDTH, MODULES, INTERNAL_STEPS = base.WIDTH, base.MODULES, base.INTERNAL_STEPS
STEPS, LR = base.STEPS, base.LR
CLASS_WEIGHTS, OUTPUTS, HEAD_ROWS = base.CLASS_WEIGHTS, base.OUTPUTS, base.HEAD_ROWS
ARMS = ("full", "gru_only")
SEEDS = tuple(range(358001, 358006))
BASE_ARM = "flat_aux"
PARAMETERS = {"full": 9323, "gru_only": 5995}
CORE_PARAMETERS = 3328
CORE_CALLS_PER_FORWARD = {"full": 4, "gru_only": 0}
COMMON_MODULES = ("byte_embedding", "local_encoder", "readout_norm", "decoder")
MEMORY_SCOPE = ("process-lifetime cumulative high-water RSS; includes initialization, earlier arms, "
                "verification and other process work; not an isolated per-arm peak")


def _arm(arm):
    require(type(arm) is str and arm in ARMS, "registered C358 selector arm")
    return arm


def _seed(seed):
    require(type(seed) is int and seed in SEEDS, "registered C358 selector seed")
    return seed


def active_rows(arm):
    _arm(arm)
    return base.active_rows(BASE_ARM)


def inactive_rows(arm):
    _arm(arm)
    return base.inactive_rows(BASE_ARM)


def shape_registry(arm):
    """Return canonical parameter shapes using only Python data/arithmetic.

    Saved-only verification can validate an arm without constructing a neural
    model.  A fresh mapping is returned so callers cannot mutate this registry.
    """
    arm = _arm(arm)
    result = {
        "backbone.byte_embedding.weight": (259, 16),
        "backbone.local_encoder.weight_ih_l0": (48, 16),
        "backbone.local_encoder.weight_hh_l0": (48, 16),
        "backbone.local_encoder.bias_ih_l0": (48,),
        "backbone.local_encoder.bias_hh_l0": (48,),
        "backbone.readout_norm.weight": (16,),
        "backbone.readout_norm.bias": (16,),
        "backbone.decoder.weight": (11, 16),
        "backbone.decoder.bias": (11,),
    }
    if arm == "full":
        result["backbone.core.gate_logits"] = (16,)
        for module in ("shared", "module_set.0", "module_set.1"):
            prefix = "backbone.core." + module + "."
            result.update({prefix + "norm.weight": (16,), prefix + "norm.bias": (16,),
                           prefix + "up.weight": (32, 16), prefix + "up.bias": (32,),
                           prefix + "down.weight": (16, 32), prefix + "down.bias": (16,)})
    require(sum(math.prod(shape) for shape in result.values()) == PARAMETERS[arm], "shape registry allocation")
    return dict(sorted(result.items()))


def parameter_usage(arm):
    arm = _arm(arm)
    inactive = inactive_rows(arm)
    inactive_head = len(inactive) * (WIDTH + 1)
    unused_route = 1104 if arm == "full" else 0
    return dict(allocated_parameters=PARAMETERS[arm],
                backbone_parameters=PARAMETERS[arm] - OUTPUTS * (WIDTH + 1),
                core_parameters=CORE_PARAMETERS if arm == "full" else 0,
                active_head_rows=list(active_rows(arm)), inactive_head_rows=list(inactive),
                active_head_parameters=len(active_rows(arm)) * (WIDTH + 1),
                inactive_head_parameters=inactive_head,
                backbone_plus_active_head_parameters=PARAMETERS[arm] - inactive_head,
                unselected_route_parameters=unused_route,
                selected_loss_path_parameters=PARAMETERS[arm] - inactive_head - unused_route,
                logical_parameter_bytes=8 * PARAMETERS[arm],
                core_calls_per_forward=CORE_CALLS_PER_FORWARD[arm],
                optimizer_parameter_scope="all allocated parameters; unselected route and intent rows receive zero gradients")


def configuration():
    config = base.configuration()
    config.update(schema="fold-c358-core-ablation-selector-v1", arms=list(ARMS), base_arm=BASE_ARM,
        parameters=dict(PARAMETERS), arm_parameter_usage={arm: parameter_usage(arm) for arm in ARMS},
        intervention="remove iterative core while copying all surviving initial parameters",
        decoder="first argmax on flat operation logits 0..4 in both arms",
        identical_seed_state_across_arms=False, identical_common_initial_state_across_arms=True,
        shared_parameter_storage_across_arms=False,
        internal_steps_by_arm={"full": INTERNAL_STEPS, "gru_only": 0},
        core_calls_per_forward=dict(CORE_CALLS_PER_FORWARD),
        comparison_scope="same TRAIN and optimizer recipe; neither parameter nor compute matched",
        resource_memory_scope=MEMORY_SCOPE,
        state_shapes={arm: {name: list(shape) for name, shape in shape_registry(arm).items()} for arm in ARMS})
    config["training"]["objectives"] = {
        arm: [dict(head=head, coefficient=coefficient) for head, coefficient in base.OBJECTIVES[BASE_ARM]]
        for arm in ARMS}
    return config


class _GRUOnlyBackbone(nn.Module):
    """Deep-copied common modules, no core and no call to the full forward."""

    def __init__(self, source):
        super().__init__()
        self.config = copy.deepcopy(source.config)
        for name in COMMON_MODULES:
            setattr(self, name, copy.deepcopy(getattr(source, name)))

    def forward(self, tokens):
        validate_tokens(tokens)
        valid = tokens != PAD
        encoded, _ = self.local_encoder(self.byte_embedding(tokens))
        encoded = encoded * valid.unsqueeze(-1).to(dtype=encoded.dtype)
        eos_index = valid.sum(dim=1) - 1
        pooled = encoded[torch.arange(len(tokens), device=tokens.device), eos_index]
        return self.decoder(self.readout_norm(pooled))


class CommandSelector(base.CommandSelector):
    """Current full selector or an independently owned initial-state ablation."""

    def __init__(self, seed, arm):
        seed, arm = _seed(seed), _arm(arm)
        # The accepted constructor restores RNG state and creates the common
        # parameters in their original order.  Any transient initial core in a
        # standalone gru_only construction is discarded, never stored/trained.
        super().__init__(seed, BASE_ARM)
        self.arm = arm
        if arm == "gru_only":
            self.backbone = _GRUOnlyBackbone(self.backbone)
        require({name: tuple(value.shape) for name, value in self.state_dict().items()} == shape_registry(arm),
                "canonical C358 model state shapes")
        require(sum(p.numel() for p in self.parameters()) == PARAMETERS[arm], "C358 parameter allocation")

    def forward(self, tokens):
        validate_tokens(tokens)
        if self.arm == "full":
            return super().forward(tokens)
        return base._logits(self.backbone(tokens), len(tokens))


def common_state(model):
    require(isinstance(model, nn.Module), "neural module for common state")
    return {name: value for name, value in model.state_dict().items() if not name.startswith("backbone.core.")}


def common_fingerprint(model):
    return tensor_fingerprint(common_state(model))


def new_pair(seed):
    """Create both owners and explicitly copy common initialization before fit."""
    seed = _seed(seed)
    full = CommandSelector(seed, "full")
    baseline = CommandSelector(seed, "gru_only")
    initial = common_state(full)
    # load_state_dict copies into the baseline's independent parameter storage.
    baseline.load_state_dict(initial, strict=True)
    actual = baseline.state_dict()
    require(set(initial) == set(actual)
            and all(torch.equal(initial[name], actual[name]) for name in initial), "paired common initialization")
    left = {parameter.data_ptr() for parameter in full.parameters()}
    right = {parameter.data_ptr() for parameter in baseline.parameters()}
    require(not left & right, "paired models must not alias parameter storage")
    return {"full": full, "gru_only": baseline}


def decode(logits, arm):
    _arm(arm)
    return base.decode(logits, BASE_ARM)


def objective(logits, tensors, arm):
    _arm(arm)
    return base.objective(logits, tensors, BASE_ARM)


def _core(model, arm):
    value = getattr(getattr(model, "backbone", None), "core", None)
    if arm == "full":
        require(isinstance(value, nn.Module), "full arm requires its counted core module")
    else:
        require(value is None and not any(name.startswith("backbone.core.") for name in model.state_dict()),
                "gru_only arm must contain no core")
    return value


def process_peak_rss():
    """Read a process-lifetime high-water mark, never an isolated arm peak.

    Linux ru_maxrss is KiB; Darwin ru_maxrss and Windows PeakWorkingSetSize are
    bytes.  Unsupported systems or unavailable counters are explicit missing
    measurements, not fabricated zero-byte observations.  No dependencies are
    added and no process-wide counter is reset.
    """
    result = dict(available=False, bytes=None, source=None, scope=MEMORY_SCOPE, per_arm_peak=False, reason=None)
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class Counters(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                    (name, ctypes.c_size_t) for name in (
                        "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                        "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]

            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.GetCurrentProcess.argtypes = ()
            kernel.GetCurrentProcess.restype = wintypes.HANDLE
            measure = ctypes.WinDLL("psapi", use_last_error=True).GetProcessMemoryInfo
            measure.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
            measure.restype = wintypes.BOOL
            counters = Counters()
            counters.cb = ctypes.sizeof(counters)
            if not measure(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
                raise OSError(ctypes.get_last_error(), "GetProcessMemoryInfo failed")
            value, source = int(counters.PeakWorkingSetSize), "Windows GetProcessMemoryInfo.PeakWorkingSetSize"
        elif sys.platform.startswith("linux") or sys.platform == "darwin":
            import resource
            peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            value = int(peak) * (1 if sys.platform == "darwin" else 1024)
            source = "getrusage(RUSAGE_SELF).ru_maxrss (" + ("bytes" if sys.platform == "darwin" else "KiB") + ")"
        else:
            result["reason"] = "unsupported platform for a documented RSS unit: " + sys.platform
            return result
        require(value > 0, "positive process high-water RSS")
        result.update(available=True, bytes=value, source=source)
    except (ImportError, AttributeError, OSError, ValueError, OverflowError) as exc:
        result["reason"] = type(exc).__name__ + ": " + str(exc)
    return result


def train_selector(train_texts, train_labels, train_mentioned, seed, arm, *,
                   steps=STEPS, model_factory=None, emit=None):
    """Fit only supplied TRAIN supervision and measure actual optimizer/core work.

    A native paired run supplies its already-created owner through model_factory.
    The helper never sees evaluation rows, chooses a checkpoint, clips gradients,
    replaces a seed, or changes Torch RNG/thread/default-dtype settings.
    """
    seed, arm = _seed(seed), _arm(arm)
    require(type(steps) is int and 0 < steps <= STEPS, "bounded positive training steps")
    require(model_factory is None or callable(model_factory), "callable model factory")
    require(emit is None or callable(emit), "callable progress sink")
    tensors = training_tensors(train_texts, train_labels, train_mentioned)
    tokens = tensors["tokens"]
    memory_before = process_peak_rss()
    model = CommandSelector(seed, arm) if model_factory is None else model_factory(seed, arm)
    require(isinstance(model, nn.Module) and getattr(model, "arm", None) == arm
            and getattr(model, "seed", None) == seed, "training model type, arm and seed")
    parameters = list(model.parameters())
    require(parameters and all(p.dtype == torch.float64 and p.device.type == "cpu" and p.requires_grad
                               and bool(torch.isfinite(p).all()) for p in parameters),
            "finite trainable CPU float64 parameters")
    core = _core(model, arm)
    initial, initial_common = model_fingerprint(model), common_fingerprint(model)
    optimizer = torch.optim.Adam(parameters, lr=LR, betas=(0.9, 0.999), eps=1e-8, weight_decay=0.0)
    measured = dict(forward_calls=0, rows=0, backward_calls=0, optimizer_steps=0, nonpadding_tokens=0, core_calls=0)
    per_batch_tokens = int((tokens != PAD).sum())

    def counted(current, args, _result):
        require(len(args) == 1 and args[0] is tokens, "fit receives only the fixed command-token tensor")
        require(current.training and torch.is_grad_enabled(), "fit forward must use training mode and gradients")
        measured["forward_calls"] += 1
        measured["rows"] += len(tokens)
        measured["nonpadding_tokens"] += per_batch_tokens

    def core_counted(_core, _args, _result):
        measured["core_calls"] += 1

    def stepped(_optimizer, _args, _kwargs):
        measured["optimizer_steps"] += 1

    forward_handle = model.register_forward_hook(counted)
    core_handle = core.register_forward_hook(core_counted) if core is not None else None
    step_handle = optimizer.register_step_post_hook(stepped)
    losses = []
    started = time.perf_counter()
    try:
        model.train()
        for step in range(steps):
            optimizer.zero_grad(set_to_none=True)
            logits = base._logits(model(tokens), len(tokens))
            loss = objective(logits, tensors, arm)
            require(bool(torch.isfinite(loss)), "finite command training loss")
            loss.backward()
            measured["backward_calls"] += 1
            require(all(p.grad is None or bool(torch.isfinite(p.grad).all()) for p in parameters),
                    "finite command training gradients")
            optimizer.step()
            require(all(bool(torch.isfinite(p).all()) for p in parameters), "finite trained selector parameters")
            losses.append(float(loss.detach()))
            if emit is not None and ((step + 1) % 100 == 0 or step + 1 == steps):
                emit(f"[C358 selector] seed={seed} arm={arm} step={step + 1}/{steps} train_loss={losses[-1]:.9f}")
    finally:
        forward_handle.remove()
        if core_handle is not None:
            core_handle.remove()
        step_handle.remove()
    model.eval()
    final, final_common = model_fingerprint(model), common_fingerprint(model)
    require(measured == dict(forward_calls=steps, rows=steps * len(tokens), backward_calls=steps,
                            optimizer_steps=steps, nonpadding_tokens=steps * per_batch_tokens,
                            core_calls=steps * CORE_CALLS_PER_FORWARD[arm]), "complete actual selector training work")
    elapsed = time.perf_counter() - started
    require(math.isfinite(elapsed) and elapsed >= 0, "training duration")
    optimizer_tensors = [value for state in optimizer.state.values() for value in state.values()
                         if isinstance(value, torch.Tensor)]
    return model, dict(seed=seed, arm=arm, steps=steps, train_rows=len(tokens),
        training_tensors_sha256=tensor_fingerprint(tensors), initial_sha256=initial, final_sha256=final,
        initial_common_sha256=initial_common, final_common_sha256=final_common,
        weights_changed=initial != final, parameter_count=sum(p.numel() for p in parameters), losses=losses,
        model_parameter_tensor_bytes=sum(p.numel() * p.element_size() for p in parameters),
        optimizer_state_logical_bytes=sum(value.numel() * value.element_size() for value in optimizer_tensors),
        optimizer_state_tensor_count=len(optimizer_tensors), measured_work=measured,
        optimizer_creations=1, evaluation_calls_during_fit=0, wall_seconds=elapsed,
        wall_seconds_scope="training loop, integrity checks and final fingerprints; excludes model construction",
        process_memory_before=memory_before, process_memory_after=process_peak_rss())
