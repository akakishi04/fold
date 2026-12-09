"""C355 command-only selector arms with identical allocated initial state.

All arms allocate the same byte backbone and eleven output rows. They differ in
the trained head losses and in decoding. Labels, speech mode and mentioned
operation are supervision only; forward receives one command-token tensor.
"""
from __future__ import annotations

import math
import time

import torch
from torch import nn
from torch.nn import functional as F

from .language_task import LanguageTaskConfig, ShortByteLanguageModel
from .memory_command_selector import (
    BOS, EOS, PAD, blob, command_bytes, encode_commands, model_fingerprint,
    require, tensor_fingerprint, validate_tokens,
)

__all__ = ("BOS", "EOS", "PAD", "blob", "command_bytes", "encode_commands", "validate_tokens",
           "tensor_fingerprint", "model_fingerprint", "configuration", "LABELS", "MENTIONED_LABELS",
           "INTENT_LABELS", "ARMS", "SEEDS", "STEPS", "PARAMETERS", "CommandSelector", "decode",
           "predict", "training_tensors", "objective", "train_selector", "HEAD_ROWS", "active_rows",
           "inactive_rows", "parameter_usage")

LABELS = ("ASSERT", "REPLACE", "RETRACT", "END_SCOPE", "NOOP")
MENTIONED_LABELS = LABELS[:-1]
INTENT_LABELS = ("NO_EXECUTE", "EXECUTE")
ARMS = ("flat", "flat_aux", "factored")
SEEDS = tuple(range(355001, 355006))
TOKEN_SLOTS = 128
MAX_COMMAND_BYTES = TOKEN_SLOTS - 2
WIDTH, MODULES, INTERNAL_STEPS = 16, 2, 2
STEPS, LR = 400, 0.01
CLASS_WEIGHTS = (1.0, 1.0, 1.0, 1.0, 1.0 / 12.0)
PARAMETERS = 9323
OUTPUTS = 11
HEAD_ROWS = {"flat": tuple(range(5)), "intent": (5, 6), "mentioned": tuple(range(7, 11))}
OBJECTIVES = {
    "flat": (("flat", 0.5),),
    "flat_aux": (("flat", 0.5), ("mentioned", 0.5)),
    "factored": (("intent", 0.5), ("mentioned", 0.5)),
}


def _arm(arm):
    require(type(arm) is str and arm in ARMS, "registered command-selector arm")
    return arm


def active_rows(arm):
    return tuple(sorted(row for head, _ in OBJECTIVES[_arm(arm)] for row in HEAD_ROWS[head]))


def inactive_rows(arm):
    active = set(active_rows(arm))
    return tuple(row for row in range(OUTPUTS) if row not in active)


def parameter_usage(arm):
    inactive = inactive_rows(arm)
    return dict(allocated_parameters=PARAMETERS, backbone_parameters=PARAMETERS - OUTPUTS * (WIDTH + 1),
                active_head_rows=list(active_rows(arm)), inactive_head_rows=list(inactive),
                active_head_parameters=len(active_rows(arm)) * (WIDTH + 1),
                inactive_head_parameters=len(inactive) * (WIDTH + 1),
                backbone_plus_active_head_parameters=PARAMETERS - len(inactive) * (WIDTH + 1),
                optimizer_parameter_scope="all allocated parameters; inactive output rows receive zero gradients")


def configuration():
    return dict(schema="fold-c355-factored-command-selector-v1", labels=list(LABELS),
                mentioned_labels=list(MENTIONED_LABELS), intent_labels=list(INTENT_LABELS), arms=list(ARMS),
                token_slots=TOKEN_SLOTS, max_command_bytes=MAX_COMMAND_BYTES, width=WIDTH,
                modules=MODULES, internal_steps=INTERNAL_STEPS, parameters=PARAMETERS,
                dtype="float64", device="cpu", backbone="ShortByteLanguageModel", decoder_outputs=OUTPUTS,
                head_rows={name: list(rows) for name, rows in HEAD_ROWS.items()}, task_route=0,
                tokenizer="BOS+raw-UTF8+EOS+PAD; no truncation",
                arm_parameter_usage={arm: parameter_usage(arm) for arm in ARMS},
                identical_seed_state_across_arms=True, inference_input="command bytes only",
                training=dict(optimizer="Adam", lr=LR, betas=[0.9, 0.999], eps=1e-8,
                    weight_decay=0.0, steps=STEPS, batch="all supplied TRAIN rows", clipping=False,
                    class_weights=list(CLASS_WEIGHTS),
                    sample_weights="executed-label weight: 1 for non-NOOP; 1/12 for NOOP, shared by every head",
                    head_reduction="sum(sample_weight * per_row_CE) / sum(sample_weight)",
                    objectives={arm: [{"head": head, "coefficient": coefficient}
                                      for head, coefficient in OBJECTIVES[arm]] for arm in ARMS},
                    evaluation_during_fit=False))


def _logits(value, rows):
    require(type(rows) is int and rows > 0 and isinstance(value, torch.Tensor)
            and value.dtype == torch.float64 and value.device.type == "cpu"
            and tuple(value.shape) == (rows, OUTPUTS) and bool(torch.isfinite(value).all()),
            "finite CPU float64 eleven-output logits required")
    return value


class CommandSelector(nn.Module):
    """Arm metadata changes loss/decoding, never initialization or model input."""

    def __init__(self, seed, arm):
        super().__init__()
        require(type(seed) is int and 0 <= seed < 2**63, "selector seed integer")
        self.seed = seed
        self.arm = _arm(arm)
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(seed)
            self.backbone = ShortByteLanguageModel(LanguageTaskConfig(
                max_tokens=TOKEN_SLOTS, width=WIDTH, modules=MODULES,
                internal_steps=INTERNAL_STEPS)).to(device="cpu", dtype=torch.float64)
            self.backbone.decoder = nn.Linear(WIDTH, OUTPUTS, device="cpu", dtype=torch.float64)
        require(sum(p.numel() for p in self.parameters()) == PARAMETERS, "allocated selector parameter inventory")

    def forward(self, tokens):
        validate_tokens(tokens)
        tasks = torch.zeros(len(tokens), dtype=torch.int64, device="cpu")
        return _logits(self.backbone(tokens, tasks), len(tokens))


def decode(logits, arm):
    _arm(arm)
    require(type(logits) is list and len(logits) == OUTPUTS
            and all(type(value) is float and math.isfinite(value) for value in logits),
            "eleven finite canonical float logits required")
    if arm != "factored":
        return LABELS[max(HEAD_ROWS["flat"], key=logits.__getitem__)]
    intent = max(HEAD_ROWS["intent"], key=logits.__getitem__) - HEAD_ROWS["intent"][0]
    if intent == 0:
        return "NOOP"
    mentioned = max(HEAD_ROWS["mentioned"], key=logits.__getitem__) - HEAD_ROWS["mentioned"][0]
    return MENTIONED_LABELS[mentioned]


def predict(model, command_text):
    require(isinstance(model, nn.Module), "selector must be a neural module")
    arm = _arm(getattr(model, "arm", None))
    tokens = encode_commands([command_text])
    work = dict(calls=0, rows=0)

    def counted(_model, args, _result):
        require(len(args) == 1 and args[0] is tokens, "command-only inference input")
        work["calls"] += 1
        work["rows"] += len(tokens)

    handle = model.register_forward_hook(counted)
    training = model.training
    try:
        model.eval()
        with torch.inference_mode():
            logits = _logits(model(tokens), 1)[0].tolist()
        require(work == dict(calls=1, rows=1), "one actual command inference")
        return dict(arm=arm, logits=logits, prediction=decode(logits, arm), **work,
                    nonpadding_tokens=int((tokens != PAD).sum()))
    finally:
        handle.remove()
        model.train(training)


def training_tensors(train_texts, train_labels, train_mentioned):
    tokens = encode_commands(train_texts)
    require(type(train_labels) in (list, tuple) and len(train_labels) == len(tokens)
            and all(type(label) is str and label in LABELS for label in train_labels), "executed training labels")
    require(type(train_mentioned) in (list, tuple) and len(train_mentioned) == len(tokens)
            and all(type(label) is str and label in MENTIONED_LABELS for label in train_mentioned),
            "mentioned-operation training labels")
    require(all(label == "NOOP" or label == mentioned
                for label, mentioned in zip(train_labels, train_mentioned, strict=True)),
            "executed label must agree with mentioned operation")
    targets = torch.tensor([LABELS.index(label) for label in train_labels], dtype=torch.int64, device="cpu")
    intent = torch.tensor([int(label != "NOOP") for label in train_labels], dtype=torch.int64, device="cpu")
    mentioned = torch.tensor([MENTIONED_LABELS.index(label) for label in train_mentioned],
                             dtype=torch.int64, device="cpu")
    weights = torch.tensor([CLASS_WEIGHTS[LABELS.index(label)] for label in train_labels],
                           dtype=torch.float64, device="cpu")
    return dict(tokens=tokens, targets=targets, intent_targets=intent, mentioned_targets=mentioned, weights=weights)


def _validate_training_tensors(tensors):
    require(type(tensors) is dict and set(tensors) == {
        "tokens", "targets", "intent_targets", "mentioned_targets", "weights"}, "complete training tensor mapping")
    tokens = tensors["tokens"]
    validate_tokens(tokens)
    rows = len(tokens)
    for name, classes in (("targets", 5), ("intent_targets", 2), ("mentioned_targets", 4)):
        target = tensors[name]
        require(isinstance(target, torch.Tensor) and target.dtype == torch.int64
                and target.device.type == "cpu" and tuple(target.shape) == (rows,)
                and bool(((target >= 0) & (target < classes)).all()), "canonical training target tensor: " + name)
    targets, intent, mentioned = (tensors[name] for name in ("targets", "intent_targets", "mentioned_targets"))
    active = targets != LABELS.index("NOOP")
    require(bool((intent == active.to(torch.int64)).all())
            and bool((targets[active] == mentioned[active]).all()), "consistent training target tensors")
    weights = tensors["weights"]
    require(isinstance(weights, torch.Tensor) and weights.dtype == torch.float64
            and weights.device.type == "cpu" and tuple(weights.shape) == (rows,)
            and bool(torch.isfinite(weights).all()), "canonical training sample weights")
    expected = torch.where(active, torch.ones(rows, dtype=torch.float64),
                           torch.full((rows,), 1.0 / 12.0, dtype=torch.float64))
    require(torch.equal(weights, expected), "weights must derive from the original executed label")
    return rows


def objective(logits, tensors, arm):
    arm = _arm(arm)
    rows = _validate_training_tensors(tensors)
    _logits(logits, rows)
    targets = dict(flat=tensors["targets"], intent=tensors["intent_targets"], mentioned=tensors["mentioned_targets"])
    terms = []
    for head, coefficient in OBJECTIVES[arm]:
        values = logits[:, HEAD_ROWS[head]]
        per_row = F.cross_entropy(values, targets[head], reduction="none")
        terms.append(coefficient * (per_row * tensors["weights"]).sum() / tensors["weights"].sum())
    return sum(terms)


def train_selector(train_texts, train_labels, train_mentioned, seed, arm, *,
                   steps=STEPS, model_factory=None, emit=None):
    """Train supplied TRAIN supervision only; native evaluation is outside this helper."""
    require(type(seed) is int and seed in SEEDS, "registered selector seed")
    arm = _arm(arm)
    require(type(steps) is int and 0 < steps <= STEPS, "bounded positive training steps")
    tensors = training_tensors(train_texts, train_labels, train_mentioned)
    tokens = tensors["tokens"]
    model = CommandSelector(seed, arm) if model_factory is None else model_factory(seed, arm)
    require(isinstance(model, nn.Module) and getattr(model, "arm", None) == arm, "training model type and arm")
    parameters = list(model.parameters())
    require(parameters and all(p.dtype == torch.float64 and p.device.type == "cpu" and p.requires_grad
                               for p in parameters), "trainable CPU float64 parameters")
    initial = model_fingerprint(model)
    optimizer = torch.optim.Adam(parameters, lr=LR, betas=(0.9, 0.999), eps=1e-8, weight_decay=0.0)
    measured = dict(forward_calls=0, rows=0, backward_calls=0, optimizer_steps=0, nonpadding_tokens=0)
    per_batch_tokens = int((tokens != PAD).sum())

    def counted(_model, args, _result):
        require(len(args) == 1 and args[0] is tokens, "fit receives only the fixed command-token tensor")
        measured["forward_calls"] += 1
        measured["rows"] += len(tokens)
        measured["nonpadding_tokens"] += per_batch_tokens

    def stepped(_optimizer, _args, _kwargs):
        measured["optimizer_steps"] += 1

    forward_handle = model.register_forward_hook(counted)
    step_handle = optimizer.register_step_post_hook(stepped)
    losses = []
    started = time.perf_counter()
    try:
        model.train()
        for step in range(steps):
            optimizer.zero_grad(set_to_none=True)
            logits = _logits(model(tokens), len(tokens))
            loss = objective(logits, tensors, arm)
            require(bool(torch.isfinite(loss)), "finite command training loss")
            loss.backward()
            measured["backward_calls"] += 1
            require(all(p.grad is None or bool(torch.isfinite(p.grad).all()) for p in parameters),
                    "finite command training gradients")
            optimizer.step()
            require(all(bool(torch.isfinite(p).all()) for p in parameters), "finite trained selector parameters")
            losses.append(float(loss.detach()))
            if emit is not None and (step + 1) % 100 == 0:
                emit(f"[C355 selector] seed={seed} arm={arm} step={step + 1}/{steps} train_loss={losses[-1]:.9f}")
    finally:
        forward_handle.remove()
        step_handle.remove()
    model.eval()
    final = model_fingerprint(model)
    require(measured == dict(forward_calls=steps, rows=steps * len(tokens), backward_calls=steps,
                            optimizer_steps=steps, nonpadding_tokens=steps * per_batch_tokens),
            "complete actual selector training work")
    elapsed = time.perf_counter() - started
    require(math.isfinite(elapsed) and elapsed >= 0, "training duration")
    return model, dict(seed=seed, arm=arm, steps=steps, train_rows=len(tokens),
        training_tensors_sha256=tensor_fingerprint(tensors), initial_sha256=initial, final_sha256=final,
        weights_changed=initial != final, parameter_count=sum(p.numel() for p in parameters), losses=losses,
        measured_work=measured, optimizer_creations=1, evaluation_calls_during_fit=0, wall_seconds=elapsed)
