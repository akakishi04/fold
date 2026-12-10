"""C357 tests paired frame coverage with one fixed C355 flat_aux selector.

The arm distinguishes the supplied training texts. Every neural input, loss
and decoding rule uses the same accepted implementation in all three arms.
"""
from __future__ import annotations

import math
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
STEPS, LR, PARAMETERS = base.STEPS, base.LR, base.PARAMETERS
CLASS_WEIGHTS, OUTPUTS, HEAD_ROWS = base.CLASS_WEIGHTS, base.OUTPUTS, base.HEAD_ROWS
ARMS = ("repeat_a", "repeat_b", "union")
SEEDS = tuple(range(357001, 357006))
BASE_ARM = "flat_aux"


def _arm(arm):
    require(type(arm) is str and arm in ARMS, "registered C357 coverage arm")
    return arm


def active_rows(arm):
    _arm(arm)
    return base.active_rows(BASE_ARM)


def inactive_rows(arm):
    _arm(arm)
    return base.inactive_rows(BASE_ARM)


def parameter_usage(arm):
    _arm(arm)
    return base.parameter_usage(BASE_ARM)


def configuration():
    config = base.configuration()
    config.update(schema="fold-c357-coverage-selector-v1", arms=list(ARMS), base_arm=BASE_ARM,
        arm_parameter_usage={arm: parameter_usage(arm) for arm in ARMS},
        intervention="complementary training pairs versus repeated halves",
        decoder="first argmax on flat operation logits 0..4 for all three arms")
    config["training"]["objectives"] = {
        arm: [dict(head=head, coefficient=coefficient) for head, coefficient in base.OBJECTIVES[BASE_ARM]]
        for arm in ARMS}
    return config


class CommandSelector(base.CommandSelector):
    """C355 flat_aux backbone and initialization, tagged by training cohort."""

    def __init__(self, seed, arm):
        require(type(seed) is int and seed in SEEDS, "registered C357 selector seed")
        arm = _arm(arm)
        super().__init__(seed, BASE_ARM)
        self.arm = arm


def decode(logits, arm):
    _arm(arm)
    return base.decode(logits, BASE_ARM)


def objective(logits, tensors, arm):
    _arm(arm)
    return base.objective(logits, tensors, BASE_ARM)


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
            logits = base._logits(model(tokens), 1)[0].tolist()
        require(work == dict(calls=1, rows=1), "one actual command inference")
        return dict(arm=arm, logits=logits, prediction=decode(logits, arm), **work,
                    nonpadding_tokens=int((tokens != PAD).sum()))
    finally:
        handle.remove()
        model.train(training)


def train_selector(train_texts, train_labels, train_mentioned, seed, arm, *,
                   steps=STEPS, model_factory=None, emit=None):
    """Train supplied TRAIN supervision only; native evaluation is outside this helper."""
    require(type(seed) is int and seed in SEEDS, "registered selector seed")
    arm = _arm(arm)
    require(type(steps) is int and 0 < steps <= STEPS, "bounded positive training steps")
    tensors = training_tensors(train_texts, train_labels, train_mentioned)
    tokens = tensors["tokens"]
    model = CommandSelector(seed, arm) if model_factory is None else model_factory(seed, arm)
    require(isinstance(model, nn.Module) and getattr(model, "arm", None) == arm
            and getattr(model, "seed", None) == seed, "training model type, arm and seed")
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
            if emit is not None and (step + 1) % 100 == 0:
                emit(f"[C357 selector] seed={seed} arm={arm} step={step + 1}/{steps} train_loss={losses[-1]:.9f}")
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
