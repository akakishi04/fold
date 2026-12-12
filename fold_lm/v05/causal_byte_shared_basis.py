"""C362 paired dense/Shared Basis causal-byte owners.

The two arms use the same position-local route sequence and initially implement
the same function.  Only the routed-weight representation differs.  Import
does not construct an owner, read a corpus, fit a model, or initialize CUDA.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import math
import time

import torch
from torch import nn
from torch.nn import functional as F

from ..v05_benchmarks import c362_shared_basis_contract as contract
from .causal_byte_core_ablation import decode_tensor, tensor_record
from .modules import HighPrecisionFixedRoutingCore, LearnedCoreConfig, SharedBasisFixedRoutingCore

ARMS, SEEDS, ROUTES = contract.ARMS, contract.SEEDS, contract.ROUTES
VOCAB, PAD, BOS, EOS, IGNORE = contract.VOCAB, contract.PAD, contract.BOS, contract.EOS, contract.IGNORE
SCHEDULE_VERSION = contract.SCHEDULE_VERSION
REPLAY_TOLERANCE, GEMM_TOLERANCE = contract.REPLAY_TOLERANCE, contract.GEMM_TOLERANCE
require, digest, blob = contract.require, contract.digest, contract.canonical_bytes
sample_indices, fit_order = contract.sample_indices, contract.fit_order
_NATIVE = contract.native_configuration()


@dataclass(frozen=True)
class SharedBasisConfig:
    width: int = _NATIVE["width"]
    window: int = _NATIVE["window"]
    batch_size: int = _NATIVE["batch_size"]
    steps: int = _NATIVE["steps"]
    mid_step: int = _NATIVE["mid_step"]
    learning_rate: float = _NATIVE["learning_rate"]
    modules: int = _NATIVE["modules"]
    internal_steps: int = _NATIVE["internal_steps"]
    hidden_mult: int = _NATIVE["hidden_mult"]
    rank: int = _NATIVE["rank"]
    fixture: bool = _NATIVE["fixture"]

    def __post_init__(self):
        contract.validate_configuration(asdict(self))


def _configuration(config=None):
    c = SharedBasisConfig() if config is None else config
    require(isinstance(c, SharedBasisConfig), "SharedBasisConfig required")
    contract.validate_configuration(asdict(c))
    return c


def shape_registry(arm, config=None):
    return contract.shape_registry(arm, asdict(_configuration(config)))


class CausalByteSharedBasis(nn.Module):
    """Causal GRU plus two position-local updates through routes zero and one."""

    def __init__(self, seed, arm, config=None):
        super().__init__()
        self.config = c = _configuration(config)
        require(type(seed) is int and seed >= 0 and (c.fixture or seed in SEEDS),
                "registered seed or explicitly tagged fixture")
        require(type(arm) is str and arm in ARMS, "registered arm")
        require(torch.get_default_dtype() == torch.float32,
                "unchanged float32 default for core initialization and Adam scalar state")
        self.seed, self.arm, self.width = seed, arm, c.width
        self.forward_calls = self.core_calls = 0
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(seed)
            self.embedding = nn.Embedding(VOCAB, c.width, padding_idx=PAD,
                                          dtype=torch.float64, device="cpu")
            self.gru = nn.GRU(c.width, c.width, num_layers=1, batch_first=True,
                             dropout=0.0, bidirectional=False, dtype=torch.float64, device="cpu")
            self.norm = nn.LayerNorm(c.width, dtype=torch.float64, device="cpu")
            self.decoder = nn.Linear(c.width, VOCAB, dtype=torch.float64, device="cpu")
            source = HighPrecisionFixedRoutingCore(LearnedCoreConfig(
                width=c.width, slots=1, modules=c.modules, hidden_mult=c.hidden_mult)).to(
                    device="cpu", dtype=torch.float64)
            # The accepted constructor performs its initial SVD in float32.
            # Its returned factors have the source's float64 dtype.  This
            # temporary source is not retained as another training owner.
            self.core = (source if arm == "dense" else
                         SharedBasisFixedRoutingCore(source, c.rank, execution_mode="materialized"))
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
                    and tuple(hidden.shape) == (1, len(tokens), self.width)
                    and hidden.dtype == torch.float64 and hidden.device.type == "cpu"
                    and bool(torch.isfinite(hidden).all()), "finite continuation hidden state")
        if self.arm == "shared":
            require(self.core.execution_mode in SharedBasisFixedRoutingCore.EXECUTION_MODES,
                    "explicit supported Shared Basis arithmetic")
            require(not self.training or self.core.execution_mode == "materialized",
                    "Shared Basis training requires materialized arithmetic")
        encoded, _ = self.gru(self.embedding(tokens), hidden)
        context = encoded.reshape(-1, 1, self.width)
        working = torch.zeros_like(context)
        for route in ROUTES:
            working = self.core(working, context, route_index=route)
            self.core_calls += 1
        logits = self.decoder(self.norm(working.reshape_as(encoded)))
        require(bool(torch.isfinite(logits).all()), "finite causal byte logits")
        # A padded suffix must not become part of the next causal state.
        next_hidden = encoded[torch.arange(len(tokens)), lengths - 1].unsqueeze(0).clone()
        self.forward_calls += 1
        return logits, next_hidden


def validate_model(model):
    require(isinstance(model, CausalByteSharedBasis), "C362 owner required")
    c = _configuration(model.config)
    require(type(model.seed) is int and model.seed >= 0 and (c.fixture or model.seed in SEEDS)
            and type(model.arm) is str and model.arm in ARMS and model.width == c.width,
            "registered owner identity")
    state = model.state_dict()
    registry = shape_registry(model.arm, c)
    require({name: list(value.shape) for name, value in state.items()} == registry,
            "exact arm parameter shapes")
    parameters = dict(model.named_parameters())
    require(set(parameters) == set(registry)
            and all(p.requires_grad and p.dtype == torch.float64 and p.device.type == "cpu"
                    and bool(torch.isfinite(p).all()) for p in parameters.values()),
            "finite trainable CPU-double parameters")
    require(len({p.data_ptr() for p in parameters.values()}) == len(parameters),
            "independent allocated parameter tensors")
    require(not list(model.buffers()), "no hidden owner buffers")
    require(bool((model.embedding.weight[PAD] == 0).all()), "fixed zero PAD embedding")
    require(model.core.config == LearnedCoreConfig(width=c.width, slots=1, modules=c.modules,
                                                   hidden_mult=c.hidden_mult),
            "two-route position-local core configuration")
    if model.arm == "dense":
        require(type(model.core) is HighPrecisionFixedRoutingCore, "unchanged dense core type")
    else:
        require(type(model.core) is SharedBasisFixedRoutingCore and model.core.rank == c.rank
                and model.core.execution_mode in SharedBasisFixedRoutingCore.EXECUTION_MODES,
                "unchanged Shared Basis core type, rank and explicit arithmetic")


def initialize_seed_owners(seed, config=None):
    """Pair initial functions without any forward, fit, or shared storage."""
    c = _configuration(config)
    owners = {arm: CausalByteSharedBasis(seed, arm, c) for arm in ARMS}
    dense, shared = owners["dense"], owners["shared"]
    left, right = dict(dense.named_parameters()), dict(shared.named_parameters())
    common_names = sorted(set(left) & set(right))
    with torch.no_grad():
        for name in common_names:
            left[name].copy_(right[name])
        for route in ROUTES:
            target = dense.core.module_set[route]
            source_norm = shared.core.norms[route]
            up, down = shared.core.materialized_role_weights(route)
            target.norm.weight.copy_(source_norm.weight)
            target.norm.bias.copy_(source_norm.bias)
            target.up.weight.copy_(up)
            target.down.weight.copy_(down)
            target.up.bias.copy_(shared.core.up_biases[route])
            target.down.bias.copy_(shared.core.down_biases[route])
            require(torch.equal(target.up.weight, up) and torch.equal(target.down.weight, down)
                    and torch.equal(target.norm.weight, source_norm.weight)
                    and torch.equal(target.norm.bias, source_norm.bias)
                    and torch.equal(target.up.bias, shared.core.up_biases[route])
                    and torch.equal(target.down.bias, shared.core.down_biases[route]),
                    "exact independently copied effective routed initialization")
    require(all(torch.equal(left[name], right[name]) for name in common_names),
            "exact independently copied common initialization")
    parameters = [p for owner in owners.values() for p in owner.parameters()]
    require(len({p.data_ptr() for p in parameters}) == len(parameters),
            "independent parameter storage across both owners")
    for owner in owners.values():
        validate_model(owner)
        require(owner.forward_calls == owner.core_calls == 0, "initialization performs no forward")
    return owners, dict(seed=seed, common_names=common_names, materialized_routes=list(ROUTES),
                        equal=True, independent_storage=True, source_conversion_dtype="float32",
                        effective_weight_dtype="float64")


def state_record(model):
    validate_model(model)
    return {name: tensor_record(value) for name, value in sorted(model.state_dict().items())}


def _decode_model_state(model, record):
    registry = shape_registry(model.arm, model.config)
    require(type(record) is dict and set(record) == set(registry), "exact saved model names")
    tensors = {name: decode_tensor(record[name], shape) for name, shape in registry.items()}
    require(bool((tensors["embedding.weight"][PAD] == 0).all()), "saved zero PAD embedding")
    return tensors


def restore_state(model, record):
    validate_model(model)
    tensors = _decode_model_state(model, record)
    model.load_state_dict(tensors, strict=True)
    validate_model(model)
    require(digest(state_record(model)) == digest(record), "lossless JSON state reload")


def pack_windows(rows, config=None):
    c = _configuration(config)
    require(type(rows) is list and rows, "nonempty window batch")
    x = torch.full((len(rows), c.window), PAD, dtype=torch.int64, device="cpu")
    y = torch.full_like(x, IGNORE)
    for index, row in enumerate(rows):
        require(type(row) is dict and type(row.get("id")) is str and row["id"],
                "identified window row")
        inputs, targets = row.get("inputs"), row.get("targets")
        require(type(inputs) is list and type(targets) is list
                and 0 < len(inputs) == len(targets) <= c.window, "bounded aligned targets")
        require(all(type(v) is int and 0 <= v < VOCAB and v not in (PAD, EOS) for v in inputs),
                "byte or BOS inputs without padding metadata")
        require(all(type(v) is int and (0 <= v < 256 or v == EOS) for v in targets),
                "byte/EOS targets; never PAD or BOS")
        require(EOS not in targets[:-1] and BOS not in inputs[1:]
                and inputs[1:] == targets[:-1], "contiguous causal window")
        x[index, :len(inputs)] = torch.tensor(inputs, dtype=torch.int64)
        y[index, :len(targets)] = torch.tensor(targets, dtype=torch.int64)
    return x, y


def optimizer_settings(config):
    return dict(lr=float(config.learning_rate), betas=[0.9, 0.999], eps=1e-8,
                weight_decay=0.0, foreach=False, amsgrad=False)


class TrainingSession:
    """One independent owner and Adam optimizer under the pure fixed contract."""

    def __init__(self, seed, windows, *, arm, config=None, identities=None, model=None):
        self.config = _configuration(config)
        require(type(seed) is int and seed >= 0 and (self.config.fixture or seed in SEEDS)
                and type(arm) is str and arm in ARMS, "registered training owner identity")
        require(type(windows) is list and windows, "nonempty TRAIN windows")
        # Copy the supplied invented/native records so caller-side mutation
        # cannot change the registered training schedule after construction.
        self.windows = json.loads(blob(windows))
        for offset in range(0, len(self.windows), self.config.batch_size):
            pack_windows(self.windows[offset:offset + self.config.batch_size], self.config)
        require(len({row["id"] for row in self.windows}) == len(self.windows), "unique TRAIN windows")
        require(identities is None or type(identities) is dict, "identity mapping")
        self.identities = json.loads(blob({} if identities is None else identities))
        self.window_binding = digest(self.windows)
        self.seed, self.arm = seed, arm
        self.model = model if model is not None else CausalByteSharedBasis(seed, arm, self.config)
        validate_model(self.model)
        require(self.model.seed == seed and self.model.arm == arm and self.model.config == self.config,
                "fit owner identity")
        require(arm != "shared" or self.model.core.execution_mode == "materialized",
                "Shared Basis training requires materialized arithmetic")
        self.optimizer = torch.optim.Adam(self.model.parameters(), lr=self.config.learning_rate,
            betas=(0.9, 0.999), eps=1e-8, weight_decay=0.0, amsgrad=False,
            foreach=False, maximize=False, capturable=False, differentiable=False)
        self.completed_step = 0
        self.history = dict(losses=[], batch_window_ids=[], target_counts=[], byte_counts=[])
        self.measured_work = dict(forwards=0, backwards=0, optimizer_steps=0,
                                  core_calls=0, rows=0, targets=0, bytes=0)
        self.wall_seconds = 0.0
        self._closed = False
        self._check_optimizer()

    def _check_optimizer(self):
        require(torch.get_default_dtype() == torch.float32, "float32 Adam scalar initialization")
        require(type(self.optimizer) is torch.optim.Adam and len(self.optimizer.param_groups) == 1,
                "one registered Adam optimizer")
        group = self.optimizer.param_groups[0]
        for key, value in optimizer_settings(self.config).items():
            actual = list(group[key]) if key == "betas" else group[key]
            require(actual == value and (key != "foreach" or actual is False),
                    "effective Adam setting " + key)
        require(not any(group.get(key, False) for key in ("maximize", "capturable", "differentiable")),
                "ordinary CPU Adam policy")
        require([id(p) for p in group["params"]] == [id(p) for p in self.model.parameters()],
                "optimizer owns exactly all model parameters")

    def next_indices(self):
        return sample_indices(self.seed, self.completed_step + 1, len(self.windows), self.config.batch_size)

    def update(self):
        require(not self._closed, "training session is closed")
        require(self.completed_step < self.config.steps, "fixed update budget exhausted")
        require(self.measured_work["optimizer_steps"] == self.completed_step,
                "measured optimizer prefix before update")
        self._check_optimizer()
        require(self.arm != "shared" or self.model.core.execution_mode == "materialized",
                "Shared Basis training requires materialized arithmetic")
        batch = [self.windows[index] for index in self.next_indices()]
        tokens, targets = pack_windows(batch, self.config)
        count = int((targets != IGNORE).sum())
        byte_count = int(((targets >= 0) & (targets < 256)).sum())
        require(count > 0, "positive supervised target count")
        started = time.perf_counter()
        self.model.train()
        self.optimizer.zero_grad(set_to_none=True)
        core_before = self.model.core_calls
        logits, _ = self.model(tokens)
        self.measured_work["forwards"] += 1
        core_delta = self.model.core_calls - core_before
        require(core_delta == self.config.internal_steps, "two actual core calls per training forward")
        self.measured_work["core_calls"] += core_delta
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
        next_step = self.completed_step + 1
        # Read actual per-parameter Adam counters.  Hook notifications can be
        # duplicated by profiler wrappers and are not update evidence.
        for parameter in self.model.parameters():
            counter = self.optimizer.state[parameter].get("step")
            require(isinstance(counter, torch.Tensor) and counter.device.type == "cpu"
                    and counter.dtype == torch.float32 and counter.ndim == 0
                    and bool(torch.isfinite(counter)) and float(counter) == next_step,
                    "exact actual Adam update on every owned parameter")
        self.measured_work["optimizer_steps"] = next_step
        self.optimizer.zero_grad(set_to_none=True)
        validate_model(self.model)
        self.completed_step = next_step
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
            require(isinstance(step, torch.Tensor) and step.device.type == "cpu"
                    and step.dtype == torch.float32 and step.ndim == 0 and bool(torch.isfinite(step))
                    and float(step) == self.completed_step, "actual Adam update count")
            require(bool((current["exp_avg_sq"] >= 0).all()), "nonnegative Adam second moments")
            states[name] = dict(step=self.completed_step, exp_avg=tensor_record(current["exp_avg"]),
                                exp_avg_sq=tensor_record(current["exp_avg_sq"]))
        return dict(algorithm="Adam", hyperparameters=optimizer_settings(self.config), states=states)

    def checkpoint(self):
        require(not self._closed and self.completed_step == self.config.mid_step,
                "registered midpoint checkpoint only")
        state = state_record(self.model)
        return dict(schema="fold-c362-checkpoint-v1", test_fixture=self.config.fixture,
            seed=self.seed, arm=self.arm, completed_step=self.completed_step, configuration=asdict(self.config),
            identities=json.loads(blob(self.identities)), schedule_version=SCHEDULE_VERSION,
            training_windows_sha256=self.window_binding, model=state, model_sha256=digest(state),
            optimizer=self.optimizer_record(), torch_rng=tensor_record(torch.get_rng_state(), "uint8"),
            history=json.loads(blob(self.history)), measured_work=dict(self.measured_work),
            next_batch_window_ids=[self.windows[index]["id"] for index in self.next_indices()])

    def restore_checkpoint(self, checkpoint):
        require(not self._closed, "training session is closed")
        self._check_optimizer()
        require(self.arm != "shared" or self.model.core.execution_mode == "materialized",
                "Shared Basis training requires materialized arithmetic")
        required = {"schema", "test_fixture", "seed", "arm", "completed_step", "configuration", "identities",
                    "schedule_version", "training_windows_sha256", "model", "model_sha256", "optimizer",
                    "torch_rng", "history", "measured_work", "next_batch_window_ids"}
        require(type(checkpoint) is dict and set(checkpoint) == required
                and checkpoint["schema"] == "fold-c362-checkpoint-v1", "checkpoint schema")
        contract.validate_configuration(checkpoint["configuration"])
        require(checkpoint["test_fixture"] is self.config.fixture and type(checkpoint["seed"]) is int
                and checkpoint["seed"] == self.seed and checkpoint["arm"] == self.arm
                and checkpoint["configuration"] == asdict(self.config)
                and checkpoint["identities"] == self.identities
                and checkpoint["schedule_version"] == SCHEDULE_VERSION
                and checkpoint["training_windows_sha256"] == self.window_binding,
                "checkpoint experiment, source, data, configuration and schedule binding")
        step = checkpoint["completed_step"]
        require(type(step) is int and step == self.config.mid_step, "registered checkpoint step boundary")
        require(digest(checkpoint["model"]) == checkpoint["model_sha256"], "checkpoint model hash")
        _decode_model_state(self.model, checkpoint["model"])
        registry = shape_registry(self.arm, self.config)
        opt = checkpoint["optimizer"]
        require(type(opt) is dict and set(opt) == {"algorithm", "hyperparameters", "states"}
                and opt["algorithm"] == "Adam" and opt["hyperparameters"] == optimizer_settings(self.config)
                and type(opt["states"]) is dict and set(opt["states"]) == set(registry),
                "checkpoint Adam contract")
        optimizer_state = {}
        for index, (name, parameter) in enumerate(self.model.named_parameters()):
            record = opt["states"][name]
            require(type(record) is dict and set(record) == {"step", "exp_avg", "exp_avg_sq"}
                    and type(record["step"]) is int and record["step"] == step,
                    "checkpoint per-tensor step")
            avg = decode_tensor(record["exp_avg"], list(parameter.shape))
            square = decode_tensor(record["exp_avg_sq"], list(parameter.shape))
            require(bool((square >= 0).all()), "nonnegative Adam second moments")
            optimizer_state[index] = dict(step=torch.tensor(float(step), dtype=torch.float32),
                                          exp_avg=avg, exp_avg_sq=square)
        history = checkpoint["history"]
        require(type(history) is dict and set(history) == set(self.history)
                and all(type(value) is list and len(value) == step for value in history.values()),
                "complete checkpoint training prefix")
        require(all(type(value) in (int, float) and math.isfinite(value) and value >= 0
                    for value in history["losses"]), "finite checkpoint losses")
        require(all(type(value) is int and value >= 0 for key in ("target_counts", "byte_counts")
                    for value in history[key]), "integer training counts")
        for update in range(1, step + 1):
            batch = [self.windows[index] for index in sample_indices(
                self.seed, update, len(self.windows), self.config.batch_size)]
            require(history["batch_window_ids"][update - 1] == [row["id"] for row in batch]
                    and history["target_counts"][update - 1] == sum(len(row["targets"]) for row in batch)
                    and history["byte_counts"][update - 1] == sum(
                        sum(value < 256 for value in row["targets"]) for row in batch),
                    "checkpoint schedule prefix")
        expected_work = dict(forwards=step, backwards=step, optimizer_steps=step,
            core_calls=step * self.config.internal_steps, rows=step * self.config.batch_size,
            targets=sum(history["target_counts"]), bytes=sum(history["byte_counts"]))
        require(type(checkpoint["measured_work"]) is dict
                and all(type(value) is int for value in checkpoint["measured_work"].values())
                and checkpoint["measured_work"] == expected_work, "checkpoint measured work")
        next_ids = [self.windows[index]["id"] for index in sample_indices(
            self.seed, step + 1, len(self.windows), self.config.batch_size)]
        require(checkpoint["next_batch_window_ids"] == next_ids, "checkpoint next batch schedule")
        rng = decode_tensor(checkpoint["torch_rng"], list(torch.get_rng_state().shape), "uint8")
        torch.Generator(device="cpu").set_state(rng)
        require(all(parameter.grad is None for parameter in self.model.parameters()),
                "no gradient survives reload")
        # Every supplied record is checked before mutating model/optimizer/RNG.
        # Reuse these exact owner objects; fresh-object tests keep actual calls.
        restore_state(self.model, checkpoint["model"])
        groups = self.optimizer.state_dict()["param_groups"]
        self.optimizer.load_state_dict(dict(state=optimizer_state, param_groups=groups))
        torch.set_rng_state(rng)
        self.completed_step = step
        self.history = json.loads(blob(history))
        self.measured_work = expected_work
        self._check_optimizer()
        require(self.optimizer_record() == opt, "lossless JSON optimizer reload")

    def resources(self):
        self._check_optimizer()
        tensors = [value for state in self.optimizer.state.values() for value in state.values()
                   if isinstance(value, torch.Tensor)]
        return dict(parameter_count=sum(p.numel() for p in self.model.parameters()),
            parameter_logical_bytes=sum(p.numel() * p.element_size() for p in self.model.parameters()),
            optimizer_state_logical_bytes=sum(value.numel() * value.element_size() for value in tensors),
            parameter_tensor_count=len(list(self.model.parameters())),
            optimizer_state_tensor_count=len(tensors), training_seconds=self.wall_seconds,
            timing_scope="training updates and finite checks; excludes construction/checkpoint IO/evaluation",
            device="cpu", precision="float64", core_calls=self.measured_work["core_calls"],
            core_call_scope="training forwards only; each arm calls routes zero then one")

    def close(self):
        self._closed = True


@torch.inference_mode()
def evaluate_windows(model, windows, *, batch_size=None):
    """Yield only valid-target logits in fixed row/target order."""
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
            yield logits[valid].contiguous(), targets[valid].contiguous(), [row["id"] for row in batch]
    finally:
        model.train(training)
