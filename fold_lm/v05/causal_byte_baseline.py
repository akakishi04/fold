"""C359 causal byte baseline, fixed CPU-double training and JSON continuation.

No model, optimizer, file, dataset, or experiment is created on import.  This
is a GRU baseline; it contains no FOLD core or memory-operation authority.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
import time

import torch
from torch import nn
from torch.nn import functional as F

VOCAB, PAD, BOS, EOS, IGNORE = 259, 256, 257, 258, -100
WIDTH, WINDOW, BATCH_SIZE, STEPS, MID_STEP = 64, 128, 8, 512, 256
SEEDS = (359001, 359002, 359003)
LR, REPLAY_TOLERANCE = 0.003, 1e-12
SCHEDULE_VERSION = "c359-window-v1"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def blob(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(blob(value)).hexdigest()


@dataclass(frozen=True)
class CausalByteConfig:
    width: int = WIDTH
    window: int = WINDOW
    batch_size: int = BATCH_SIZE
    steps: int = STEPS
    mid_step: int = MID_STEP
    learning_rate: float = LR
    fixture: bool = False

    def __post_init__(self):
        require(type(self.fixture) is bool, "explicit fixture flag")
        for name in ("width", "window", "batch_size", "steps", "mid_step"):
            require(type(getattr(self, name)) is int and getattr(self, name) > 0,
                    "positive integer " + name)
        require(0 < self.mid_step < self.steps, "checkpoint inside fixed update budget")
        require(type(self.learning_rate) in (int, float)
                and math.isfinite(self.learning_rate) and self.learning_rate > 0,
                "finite positive learning rate")
        if self.fixture:
            require(self.width <= WIDTH and self.window <= WINDOW
                    and self.batch_size <= BATCH_SIZE and self.steps <= STEPS,
                    "bounded software fixture")
        else:
            require((self.width, self.window, self.batch_size, self.steps,
                     self.mid_step, self.learning_rate) ==
                    (WIDTH, WINDOW, BATCH_SIZE, STEPS, MID_STEP, LR),
                    "native C359 configuration is fixed")


def shape_registry(config=None):
    c = config or CausalByteConfig()
    d = c.width
    return dict(sorted({
        "embedding.weight": [VOCAB, d],
        "gru.weight_ih_l0": [3 * d, d],
        "gru.weight_hh_l0": [3 * d, d],
        "gru.bias_ih_l0": [3 * d],
        "gru.bias_hh_l0": [3 * d],
        "norm.weight": [d], "norm.bias": [d],
        "decoder.weight": [VOCAB, d], "decoder.bias": [VOCAB],
    }.items()))


def sample_indices(seed, step, window_count, batch_size=BATCH_SIZE):
    require(type(seed) is int and seed >= 0 and type(step) is int and step > 0,
            "nonnegative seed and one-based update")
    require(type(window_count) is int and window_count > 0
            and type(batch_size) is int and batch_size > 0, "positive sampler dimensions")
    return [int.from_bytes(hashlib.sha256(
        f"{SCHEDULE_VERSION}|{seed}|{step}|{slot}".encode("ascii")).digest()[:8],
        "big") % window_count for slot in range(batch_size)]


class CausalByteBaseline(nn.Module):
    """One causal GRU and an every-position decoder; no cross-window state in fit."""

    def __init__(self, seed, config=None):
        super().__init__()
        self.config = c = config or CausalByteConfig()
        require(isinstance(c, CausalByteConfig), "CausalByteConfig required")
        require(type(seed) is int and seed >= 0 and (c.fixture or seed in SEEDS),
                "registered seed or explicitly tagged fixture")
        self.seed = seed
        self.forward_calls = 0
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(seed)
            self.embedding = nn.Embedding(VOCAB, c.width, padding_idx=PAD,
                                          dtype=torch.float64, device="cpu")
            self.gru = nn.GRU(c.width, c.width, num_layers=1, batch_first=True,
                              dropout=0.0, bidirectional=False, dtype=torch.float64,
                              device="cpu")
            self.norm = nn.LayerNorm(c.width, dtype=torch.float64, device="cpu")
            self.decoder = nn.Linear(c.width, VOCAB, dtype=torch.float64, device="cpu")
        validate_model(self)

    def forward(self, tokens, hidden=None):
        require(isinstance(tokens, torch.Tensor) and tokens.dtype == torch.int64
                and tokens.device.type == "cpu" and tokens.ndim == 2
                and tokens.shape[0] > 0 and 0 < tokens.shape[1] <= self.config.window,
                "nonempty bounded CPU-int64 token matrix")
        require(bool(((tokens >= 0) & (tokens < VOCAB)).all()), "token ID range")
        valid = tokens != PAD
        lengths = valid.sum(dim=1)
        require(bool((lengths > 0).all()), "each row needs an observed token")
        expected = torch.arange(tokens.shape[1]).unsqueeze(0) < lengths.unsqueeze(1)
        require(torch.equal(valid, expected), "only right padding is allowed")
        if hidden is not None:
            require(isinstance(hidden, torch.Tensor)
                    and tuple(hidden.shape) == (1, len(tokens), self.config.width)
                    and hidden.dtype == torch.float64 and hidden.device.type == "cpu"
                    and bool(torch.isfinite(hidden).all()), "finite continuation hidden state")
        encoded, _ = self.gru(self.embedding(tokens), hidden)
        logits = self.decoder(self.norm(encoded))
        require(bool(torch.isfinite(logits).all()), "finite causal byte logits")
        # h_n includes padded suffix updates.  The authoritative state stops at
        # the last observed token, so streaming never commits PAD transitions.
        next_hidden = encoded[torch.arange(len(tokens)), lengths - 1].unsqueeze(0).clone()
        self.forward_calls += 1
        return logits, next_hidden


def validate_model(model):
    require(isinstance(model, CausalByteBaseline), "registered baseline type")
    state = model.state_dict()
    require({n: list(v.shape) for n, v in state.items()} == shape_registry(model.config),
            "exact baseline parameter shapes")
    require(len(list(model.parameters())) == 9
            and all(p.requires_grad and p.dtype == torch.float64
                    and p.device.type == "cpu" and bool(torch.isfinite(p).all())
                    for p in model.parameters()), "finite trainable CPU-double parameters")
    require(not list(model.buffers()), "no hidden baseline buffers")
    require(bool((model.embedding.weight[PAD] == 0).all()), "fixed zero PAD embedding")


def tensor_record(value, dtype="float64"):
    require(isinstance(value, torch.Tensor) and value.device.type == "cpu",
            "CPU tensor record")
    if dtype == "float64":
        require(value.dtype == torch.float64 and bool(torch.isfinite(value).all()),
                "finite double tensor record")
    else:
        require(dtype == "uint8" and value.dtype == torch.uint8, "uint8 RNG record")
    return dict(shape=list(value.shape), dtype=dtype,
                values=value.detach().reshape(-1).tolist())


def decode_tensor(record, shape, dtype="float64"):
    require(type(record) is dict and set(record) == {"shape", "dtype", "values"}
            and record["shape"] == list(shape) and record["dtype"] == dtype
            and type(record["values"]) is list
            and len(record["values"]) == math.prod(shape), "canonical tensor record")
    values = record["values"]
    if dtype == "float64":
        require(all(type(v) in (int, float) and math.isfinite(v) for v in values),
                "finite numeric tensor values")
        torch_dtype = torch.float64
    else:
        require(dtype == "uint8" and all(type(v) is int and 0 <= v <= 255 for v in values),
                "uint8 tensor values")
        torch_dtype = torch.uint8
    return torch.tensor(values, dtype=torch_dtype, device="cpu").reshape(shape)


def state_record(model):
    validate_model(model)
    return {name: tensor_record(value) for name, value in sorted(model.state_dict().items())}


def restore_state(model, record):
    registry = shape_registry(model.config)
    require(type(record) is dict and set(record) == set(registry), "exact saved model names")
    tensors = {name: decode_tensor(record[name], shape) for name, shape in registry.items()}
    model.load_state_dict(tensors, strict=True)
    validate_model(model)
    require(digest(state_record(model)) == digest(record), "lossless JSON state reload")


def pack_windows(rows, config=None):
    c = config or CausalByteConfig()
    require(type(rows) is list and len(rows) > 0, "nonempty window batch")
    x = torch.full((len(rows), c.window), PAD, dtype=torch.int64)
    y = torch.full_like(x, IGNORE)
    for i, row in enumerate(rows):
        require(type(row) is dict and type(row.get("id")) is str, "identified window row")
        inputs, targets = row.get("inputs"), row.get("targets")
        require(type(inputs) is list and type(targets) is list
                and 0 < len(inputs) == len(targets) <= c.window, "bounded aligned targets")
        require(all(type(v) is int and 0 <= v < VOCAB and v not in (PAD, EOS)
                    for v in inputs), "byte or BOS inputs without padding metadata")
        require(all(type(v) is int and (0 <= v < 256 or v == EOS) for v in targets),
                "byte/EOS targets; never PAD or BOS")
        require(EOS not in targets[:-1] and BOS not in inputs[1:]
                and inputs[1:] == targets[:-1], "contiguous causal window")
        x[i, :len(inputs)] = torch.tensor(inputs, dtype=torch.int64)
        y[i, :len(targets)] = torch.tensor(targets, dtype=torch.int64)
    return x, y


def optimizer_settings(config):
    return dict(lr=float(config.learning_rate), betas=[0.9, 0.999], eps=1e-8,
                weight_decay=0.0, foreach=False, amsgrad=False)


class TrainingSession:
    """A single new owner, one optimizer, and a reproducible counter-hash schedule."""

    def __init__(self, seed, windows, *, config=None, identities=None, model=None):
        self.config = config or CausalByteConfig()
        self.seed = seed
        require(type(windows) is list and windows and len({r["id"] for r in windows}) == len(windows),
                "unique TRAIN windows")
        self.windows = windows
        self.window_binding = digest(windows)
        self.identities = dict(identities or {})
        self.model = model if model is not None else CausalByteBaseline(seed, self.config)
        require(self.model.seed == seed and self.model.config == self.config, "fit owner identity")
        validate_model(self.model)
        self.optimizer = torch.optim.Adam(self.model.parameters(), lr=self.config.learning_rate,
            betas=(0.9, 0.999), eps=1e-8, weight_decay=0.0, amsgrad=False,
            foreach=False, maximize=False, capturable=False, differentiable=False)
        self.completed_step = 0
        self.history = dict(losses=[], batch_window_ids=[], target_counts=[], byte_counts=[])
        self.measured_work = dict(forwards=0, backwards=0, optimizer_steps=0,
                                  rows=0, targets=0, bytes=0)
        self.wall_seconds = 0.0
        self._closed = False
        self._check_optimizer()

    def _check_optimizer(self):
        require(type(self.optimizer) is torch.optim.Adam and len(self.optimizer.param_groups) == 1,
                "one registered Adam optimizer")
        group = self.optimizer.param_groups[0]
        for key, value in optimizer_settings(self.config).items():
            actual = list(group[key]) if key == "betas" else group[key]
            require(actual == value and (key != "foreach" or actual is False),
                    "effective Adam setting " + key)
        require(not any(group.get(k, False) for k in ("maximize", "capturable", "differentiable")),
                "ordinary CPU Adam policy")
        require([id(p) for p in group["params"]] == [id(p) for p in self.model.parameters()],
                "optimizer owns exactly all model parameters")

    def next_indices(self):
        return sample_indices(self.seed, self.completed_step + 1, len(self.windows),
                              self.config.batch_size)

    def update(self):
        require(not self._closed, "training session is closed")
        require(self.completed_step < self.config.steps, "fixed update budget exhausted")
        require(self.measured_work["optimizer_steps"] == self.completed_step,
                "measured optimizer prefix before update")
        self._check_optimizer()
        indices = self.next_indices()
        batch = [self.windows[i] for i in indices]
        tokens, targets = pack_windows(batch, self.config)
        count = int((targets != IGNORE).sum())
        byte_count = int(((targets >= 0) & (targets < 256)).sum())
        require(count > 0, "positive supervised target count")
        started = time.perf_counter()
        self.model.train()
        self.optimizer.zero_grad(set_to_none=True)
        logits, _ = self.model(tokens)
        self.measured_work["forwards"] += 1
        loss = F.cross_entropy(logits.flatten(0, 1), targets.flatten(),
                               ignore_index=IGNORE, reduction="sum") / count
        require(bool(torch.isfinite(loss)), "finite training loss")
        loss.backward()
        self.measured_work["backwards"] += 1
        require(all(p.grad is not None and bool(torch.isfinite(p.grad).all())
                    for p in self.model.parameters()), "finite gradients on every allocated tensor")
        norm = torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0,
                                             error_if_nonfinite=True, foreach=False)
        require(bool(torch.isfinite(norm)), "finite clipping norm")
        self.optimizer.step()
        # PyTorch may wrap an externally guarded Adam.step in its profiler
        # wrapper even when the wrapped original already invokes post hooks.
        # Count the optimizer's actual per-parameter update counters, not hook
        # notifications, which can fire twice for one update in that situation.
        next_step = self.completed_step + 1
        for parameter in self.model.parameters():
            counter = self.optimizer.state[parameter].get("step")
            require(isinstance(counter, torch.Tensor) and counter.device.type == "cpu"
                    and counter.dtype == torch.float32 and counter.numel() == 1
                    and bool(torch.isfinite(counter)) and float(counter) == next_step,
                    "exact actual Adam update on every owned parameter")
        self.measured_work["optimizer_steps"] = next_step
        self.optimizer.zero_grad(set_to_none=True)
        validate_model(self.model)
        self.completed_step += 1
        self.measured_work["rows"] += len(batch)
        self.measured_work["targets"] += count
        self.measured_work["bytes"] += byte_count
        self.history["losses"].append(float(loss.detach()))
        self.history["batch_window_ids"].append([row["id"] for row in batch])
        self.history["target_counts"].append(count)
        self.history["byte_counts"].append(byte_count)
        self.wall_seconds += time.perf_counter() - started
        return self.history["losses"][-1]

    def optimizer_record(self):
        self._check_optimizer()
        states = {}
        for name, parameter in self.model.named_parameters():
            current = self.optimizer.state.get(parameter, {})
            if not self.completed_step:
                require(not current, "empty initial optimizer state")
                continue
            require(set(current) == {"step", "exp_avg", "exp_avg_sq"}, "canonical Adam state")
            step = current["step"]
            require(isinstance(step, torch.Tensor) and step.device.type == "cpu" and step.dtype == torch.float32
                    and step.numel() == 1 and bool(torch.isfinite(step))
                    and float(step) == self.completed_step, "actual Adam update count")
            states[name] = dict(step=self.completed_step,
                exp_avg=tensor_record(current["exp_avg"]),
                exp_avg_sq=tensor_record(current["exp_avg_sq"]))
        return dict(algorithm="Adam", hyperparameters=optimizer_settings(self.config), states=states)

    def checkpoint(self):
        require(0 < self.completed_step < self.config.steps, "mid-fit checkpoint only")
        state = state_record(self.model)
        return dict(schema="fold-c359-checkpoint-v1", test_fixture=self.config.fixture,
            seed=self.seed, completed_step=self.completed_step, configuration=asdict(self.config),
            identities=self.identities, schedule_version=SCHEDULE_VERSION,
            training_windows_sha256=self.window_binding, model=state, model_sha256=digest(state),
            optimizer=self.optimizer_record(), torch_rng=tensor_record(torch.get_rng_state(), "uint8"),
            history=json.loads(blob(self.history)), measured_work=dict(self.measured_work),
            next_batch_window_ids=[self.windows[i]["id"] for i in self.next_indices()])

    def restore_checkpoint(self, checkpoint):
        required = {"schema", "test_fixture", "seed", "completed_step", "configuration", "identities",
            "schedule_version", "training_windows_sha256", "model", "model_sha256", "optimizer",
            "torch_rng", "history", "measured_work", "next_batch_window_ids"}
        require(type(checkpoint) is dict and set(checkpoint) == required
                and checkpoint["schema"] == "fold-c359-checkpoint-v1", "checkpoint schema")
        require(checkpoint["test_fixture"] is self.config.fixture and checkpoint["seed"] == self.seed
                and checkpoint["configuration"] == asdict(self.config)
                and checkpoint["identities"] == self.identities
                and checkpoint["schedule_version"] == SCHEDULE_VERSION
                and checkpoint["training_windows_sha256"] == self.window_binding,
                "checkpoint experiment, source, data, configuration and schedule binding")
        step = checkpoint["completed_step"]
        require(type(step) is int and 0 < step < self.config.steps, "checkpoint step boundary")
        require(digest(checkpoint["model"]) == checkpoint["model_sha256"], "checkpoint model hash")
        registry = shape_registry(self.config)
        opt = checkpoint["optimizer"]
        require(type(opt) is dict and set(opt) == {"algorithm", "hyperparameters", "states"}
                and opt["algorithm"] == "Adam"
                and opt["hyperparameters"] == optimizer_settings(self.config)
                and set(opt["states"]) == set(registry), "checkpoint Adam contract")
        optimizer_state = {}
        for index, (name, parameter) in enumerate(self.model.named_parameters()):
            record = opt["states"][name]
            require(set(record) == {"step", "exp_avg", "exp_avg_sq"}
                    and type(record["step"]) is int and record["step"] == step,
                    "checkpoint per-tensor step")
            avg = decode_tensor(record["exp_avg"], list(parameter.shape))
            square = decode_tensor(record["exp_avg_sq"], list(parameter.shape))
            require(bool((square >= 0).all()), "nonnegative Adam second moments")
            existing = self.optimizer.state.get(parameter, {}).get("step")
            counter_dtype = existing.dtype if isinstance(existing, torch.Tensor) else torch.float32
            optimizer_state[index] = dict(step=torch.tensor(float(step), dtype=counter_dtype),
                                          exp_avg=avg, exp_avg_sq=square)
        history = checkpoint["history"]
        require(type(history) is dict and set(history) == set(self.history)
                and all(type(v) is list and len(v) == step for v in history.values()),
                "complete checkpoint training prefix")
        require(all(type(v) in (int, float) and math.isfinite(v) and v >= 0
                    for v in history["losses"]), "finite checkpoint losses")
        for update in range(1, step + 1):
            batch = [self.windows[i] for i in sample_indices(self.seed, update, len(self.windows),
                                                            self.config.batch_size)]
            require(history["batch_window_ids"][update - 1] == [r["id"] for r in batch]
                    and history["target_counts"][update - 1] == sum(len(r["targets"]) for r in batch)
                    and history["byte_counts"][update - 1] == sum(
                        sum(v < 256 for v in r["targets"]) for r in batch), "checkpoint schedule prefix")
        expected_work = dict(forwards=step, backwards=step, optimizer_steps=step,
            rows=step * self.config.batch_size, targets=sum(history["target_counts"]),
            bytes=sum(history["byte_counts"]))
        require(checkpoint["measured_work"] == expected_work, "checkpoint measured work")
        next_ids = [self.windows[i]["id"] for i in sample_indices(self.seed, step + 1,
                                                                 len(self.windows), self.config.batch_size)]
        require(checkpoint["next_batch_window_ids"] == next_ids, "checkpoint next batch schedule")
        rng_record = checkpoint["torch_rng"]
        rng = decode_tensor(rng_record, list(torch.get_rng_state().shape), "uint8")
        # Validate before mutating the owner; no new optimizer or training owner.
        restore_state(self.model, checkpoint["model"])
        groups = self.optimizer.state_dict()["param_groups"]
        self.optimizer.load_state_dict(dict(state=optimizer_state, param_groups=groups))
        torch.set_rng_state(rng)
        self.completed_step = step
        self.history = json.loads(blob(history))
        self.measured_work = expected_work
        self._check_optimizer()
        require(self.optimizer_record() == opt, "lossless JSON optimizer reload")
        require(all(p.grad is None for p in self.model.parameters()), "no gradient survives reload")

    def resources(self):
        tensors = [v for state in self.optimizer.state.values() for v in state.values()
                   if isinstance(v, torch.Tensor)]
        return dict(parameter_count=sum(p.numel() for p in self.model.parameters()),
            parameter_logical_bytes=sum(p.numel() * p.element_size() for p in self.model.parameters()),
            optimizer_state_logical_bytes=sum(t.numel() * t.element_size() for t in tensors),
            optimizer_state_tensor_count=len(tensors), training_seconds=self.wall_seconds,
            timing_scope="training updates and finite checks; excludes construction/checkpoint IO/evaluation",
            device="cpu", precision="float64", core_calls=0)

    def close(self):
        self._closed = True


@torch.inference_mode()
def evaluate_windows(model, windows, *, batch_size=None):
    """Yield ordered valid-target logits; padding positions are never exported."""
    validate_model(model)
    c = model.config
    batch_size = c.batch_size if batch_size is None else batch_size
    require(type(windows) is list and windows and type(batch_size) is int and batch_size > 0,
            "nonempty evaluation and positive batch")
    training = model.training
    model.eval()
    try:
        for offset in range(0, len(windows), batch_size):
            batch = windows[offset:offset + batch_size]
            tokens, targets = pack_windows(batch, c)
            logits, _ = model(tokens)
            valid = targets != IGNORE
            yield logits[valid].contiguous(), targets[valid].contiguous(), [r["id"] for r in batch]
    finally:
        model.train(training)
