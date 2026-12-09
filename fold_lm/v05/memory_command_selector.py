"""Bounded UTF-8 command-kind selector for the C354 V5-F integration pilot.

Only command bytes enter this model. Session state, observation payloads, labels,
source/time metadata and row identities are not model inputs. Its five outputs
are proposals; the existing memory runtime still enforces operation preconditions.
"""
from __future__ import annotations

import hashlib
import json
import math
import time

import torch
from torch import nn
from torch.nn import functional as F

from .language_task import BOS, EOS, PAD, LanguageTaskConfig, ShortByteLanguageModel

LABELS = ("ASSERT", "REPLACE", "RETRACT", "END_SCOPE", "NOOP")
SEEDS = tuple(range(354001, 354006))
TOKEN_SLOTS = 128
MAX_COMMAND_BYTES = TOKEN_SLOTS - 2
WIDTH, MODULES, INTERNAL_STEPS = 16, 2, 2
STEPS, LR = 400, 0.01
CLASS_WEIGHTS = (1.0, 1.0, 1.0, 1.0, 1.0 / 12.0)
PARAMETERS = 9221


def require(ok, message):
    if not ok:
        raise ValueError(message)


def blob(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def command_bytes(text):
    require(type(text) is str and bool(text.strip()) and "\x00" not in text,
            "nonempty command text without NUL required")
    raw = text.encode("utf-8")
    require(len(raw) <= MAX_COMMAND_BYTES, "command exceeds fixed UTF-8 byte limit")
    return raw


def encode_commands(texts):
    require(type(texts) in (tuple, list) and bool(texts), "nonempty command sequence required")
    rows = []
    for text in texts:
        raw = command_bytes(text)
        rows.append([BOS, *raw, EOS, *([PAD] * (MAX_COMMAND_BYTES - len(raw)))])
    return torch.tensor(rows, dtype=torch.int64, device="cpu")


def validate_tokens(tokens):
    require(isinstance(tokens, torch.Tensor) and tokens.dtype == torch.int64
            and tokens.device.type == "cpu" and tokens.ndim == 2
            and tokens.shape[0] > 0 and tokens.shape[1] == TOKEN_SLOTS,
            "command tokens must be nonempty CPU int64 [batch,128]")
    require(bool(((tokens >= 0) & (tokens <= EOS)).all()), "command token vocabulary")
    valid = tokens != PAD
    counts = valid.sum(1)
    indices = torch.arange(TOKEN_SLOTS, device="cpu").unsqueeze(0)
    require(bool((tokens[:, 0] == BOS).all()) and bool((counts >= 3).all())
            and bool(((tokens == EOS).sum(1) == 1).all()), "command BOS/EOS frame")
    require(bool((tokens[torch.arange(len(tokens)), counts - 1] == EOS).all())
            and bool((valid == (indices < counts.unsqueeze(1))).all()), "canonical command padding")
    body = (indices > 0) & (indices < (counts - 1).unsqueeze(1))
    require(bool((tokens[body] < 256).all()), "command body contains a special token")


def _logits(value, rows):
    require(isinstance(value, torch.Tensor) and value.shape == (rows, len(LABELS))
            and value.dtype == torch.float64 and value.device.type == "cpu"
            and bool(torch.isfinite(value).all()), "finite CPU float64 five-class output required")
    return value


def tensor_fingerprint(tensors):
    require(type(tensors) is dict and bool(tensors), "nonempty named tensor mapping")
    result = hashlib.sha256()
    for name, tensor in sorted(tensors.items()):
        require(type(name) is str and isinstance(tensor, torch.Tensor), "named tensor entry")
        value = tensor.detach().cpu().contiguous()
        result.update(blob([name, str(value.dtype), list(value.shape)]))
        result.update(value.numpy().tobytes())
    return result.hexdigest()


def model_fingerprint(model):
    return tensor_fingerprint(dict(model.state_dict()))


def configuration():
    return dict(schema="fold-c354-command-selector-v1", labels=list(LABELS), token_slots=TOKEN_SLOTS,
                max_command_bytes=MAX_COMMAND_BYTES, width=WIDTH, modules=MODULES,
                internal_steps=INTERNAL_STEPS, parameters=PARAMETERS, dtype="float64", device="cpu",
                backbone="ShortByteLanguageModel", decoder_classes=len(LABELS), task_route=0,
                tokenizer="BOS+raw-UTF8+EOS+PAD; no truncation", class_weights=list(CLASS_WEIGHTS),
                training=dict(optimizer="Adam", lr=LR, betas=[0.9, 0.999], eps=1e-8,
                              weight_decay=0.0, steps=STEPS, batch="all supplied TRAIN rows",
                              evaluation_during_fit=False, clipping=False))


class CommandSelector(nn.Module):
    """Fresh existing FOLD byte backbone with an instance-local five-class head."""

    def __init__(self, seed):
        super().__init__()
        require(type(seed) is int and 0 <= seed < 2**63, "selector seed integer")
        # fork_rng restores the caller's CPU random state. No parent model,
        # class-level decoder or global Torch dtype/thread setting is modified.
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(seed)
            self.backbone = ShortByteLanguageModel(LanguageTaskConfig(
                max_tokens=TOKEN_SLOTS, width=WIDTH, modules=MODULES,
                internal_steps=INTERNAL_STEPS)).to(device="cpu", dtype=torch.float64)
            self.backbone.decoder = nn.Linear(WIDTH, len(LABELS), device="cpu", dtype=torch.float64)
        require(sum(p.numel() for p in self.parameters()) == PARAMETERS, "selector parameter inventory")

    def forward(self, tokens):
        validate_tokens(tokens)
        # The task route is constant. It conveys neither a command class nor a
        # speech mode; every request uses exactly the same byte-model route.
        tasks = torch.zeros(len(tokens), dtype=torch.int64, device="cpu")
        return _logits(self.backbone(tokens, tasks), len(tokens))


def predict(model, command_text):
    require(isinstance(model, nn.Module), "selector must be a neural module")
    tokens = encode_commands([command_text])
    work = dict(calls=0, rows=0)

    def counted(_model, args, _result):
        require(len(args) == 1 and args[0] is tokens, "command-only selector input")
        work["calls"] += 1
        work["rows"] += len(args[0])

    handle = model.register_forward_hook(counted)
    training = model.training
    try:
        model.eval()
        with torch.inference_mode():
            logits = _logits(model(tokens), 1)
        require(work == dict(calls=1, rows=1), "one actual command prediction")
        return dict(logits=logits[0].tolist(), prediction=LABELS[int(logits[0].argmax())],
                    **work, nonpadding_tokens=int((tokens != PAD).sum()))
    finally:
        handle.remove()
        model.train(training)


def train_selector(train_texts, train_labels, seed, *, steps=STEPS, model_factory=None, emit=None):
    """Fit only supplied training texts/labels; no evaluation data or callback enters.

    model_factory is a dependency-injection seam for synthetic loop contracts.
    The registered scientific worker uses the default real CommandSelector.
    """
    require(type(seed) is int and seed in SEEDS, "registered selector seed")
    require(type(steps) is int and 0 < steps <= STEPS, "bounded positive training steps")
    tokens = encode_commands(train_texts)
    require(type(train_labels) in (list, tuple) and len(train_labels) == len(tokens)
            and all(type(label) is str and label in LABELS for label in train_labels), "training labels")
    target = torch.tensor([LABELS.index(label) for label in train_labels], dtype=torch.int64, device="cpu")
    weights = torch.tensor(CLASS_WEIGHTS, dtype=torch.float64, device="cpu")
    model = CommandSelector(seed) if model_factory is None else model_factory(seed)
    require(isinstance(model, nn.Module), "training model type")
    params = list(model.parameters())
    require(bool(params) and all(p.dtype == torch.float64 and p.device.type == "cpu"
                                and p.requires_grad for p in params), "trainable CPU float64 parameters")
    initial = model_fingerprint(model)
    optimizer = torch.optim.Adam(params, lr=LR, betas=(0.9, 0.999), eps=1e-8, weight_decay=0.0)
    actual = dict(forward_calls=0, rows=0, backward_calls=0, optimizer_steps=0, nonpadding_tokens=0)
    per_batch_tokens = int((tokens != PAD).sum())

    def counted(_model, args, _result):
        require(len(args) == 1 and args[0] is tokens, "fit receives only fixed training tokens")
        actual["forward_calls"] += 1
        actual["rows"] += len(tokens)
        actual["nonpadding_tokens"] += per_batch_tokens

    def stepped(_optimizer, _args, _kwargs):
        actual["optimizer_steps"] += 1

    forward_handle = model.register_forward_hook(counted)
    step_handle = optimizer.register_step_post_hook(stepped)
    losses = []
    started = time.perf_counter()
    try:
        model.train()
        for step in range(steps):
            optimizer.zero_grad(set_to_none=True)
            output = _logits(model(tokens), len(tokens))
            loss = F.cross_entropy(output, target, weight=weights)
            require(bool(torch.isfinite(loss)), "finite command training loss")
            loss.backward()
            actual["backward_calls"] += 1
            require(all(p.grad is None or bool(torch.isfinite(p.grad).all()) for p in params),
                    "finite command training gradients")
            optimizer.step()
            require(all(bool(torch.isfinite(p).all()) for p in params), "finite trained selector parameters")
            losses.append(float(loss.detach()))
            if emit is not None and (step + 1) % 100 == 0:
                emit(f"[C354 selector] seed={seed} step={step + 1}/{steps} train_loss={losses[-1]:.9f}")
    finally:
        forward_handle.remove()
        step_handle.remove()
    model.eval()
    final = model_fingerprint(model)
    require(actual == dict(forward_calls=steps, rows=steps * len(tokens), backward_calls=steps,
                          optimizer_steps=steps, nonpadding_tokens=steps * per_batch_tokens),
            "complete measured selector fit work")
    elapsed = time.perf_counter() - started
    require(math.isfinite(elapsed) and elapsed >= 0, "training duration")
    return model, dict(seed=seed, steps=steps, train_rows=len(tokens),
                      training_tensors_sha256=tensor_fingerprint(dict(tokens=tokens, targets=target, weights=weights)),
                      initial_sha256=initial, final_sha256=final, weights_changed=initial != final,
                      parameter_count=sum(p.numel() for p in params), losses=losses, measured_work=actual,
                      optimizer_creations=1, evaluation_calls_during_fit=0, wall_seconds=elapsed)
