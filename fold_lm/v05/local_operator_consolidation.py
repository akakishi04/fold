"""C364 CPU-double boundary operators with exactly matched parameter counts.

The fixed processor shares one hidden transformation across five iterations.
The dedicated operator uses five separately parameterized transformations.
Both apply SiLU at the input and five residual updates with fixed scale 0.2.
They have six hidden stages, consume the complete 34-scalar local interface,
and return all eight *unnormalized* boundary log weights.  This comparison is
about those parameterizations, not a claim that library registration alone
or a learned structure-selection rule improves reasoning.

Incoming log weights are centered by their log-sum-exp.  That removed scale is
added back exactly.  The learned scale is a residual around 8 * log(2): with
unit unary/edge factors and a normalized incoming table on three internal
variables, summing over the remaining five internal and three boundary bits
has total mass 2**8.  Thus a zero readout also has the correct unit-factor
normalization.  No exact elimination is called by either neural operator.

Import performs no model construction, fitting, data generation, or CUDA work.
"""
from __future__ import annotations

import math

import torch
from torch import nn
from torch.nn import functional as F

from ..v05_benchmarks.c364_factor_graph import FEATURE_DIM, INCOMING_SLICE, MOTIFS


ARMS = ("tied", "dedicated")
ROLES = ("TRAINED", "REPLAY")
WIDTHS = {"tied": 82, "dedicated": 41}
HIDDEN_ITERATIONS = 5
RESIDUAL_SCALE = 0.2
OUTPUT_DIM = 8
SCALE_BASELINE = 8.0 * math.log(2.0)


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _configuration(configuration):
    value = {"fixture": False} if configuration is None else configuration
    _require(type(value) is dict and set(value) == {"fixture"}
             and type(value["fixture"]) is bool,
             "configuration must contain exactly a boolean fixture flag")
    return dict(value)


def _arm(arm):
    _require(type(arm) is str and arm in ARMS, "registered C364 neural arm required")
    return arm


def shape_registry(arm):
    """Return independent parameter shapes without constructing an owner."""
    arm = _arm(arm)
    width = WIDTHS[arm]
    result = {"input.weight": [width, FEATURE_DIM], "input.bias": [width],
              "head.weight": [OUTPUT_DIM + 1, width], "head.bias": [OUTPUT_DIM + 1]}
    names = ("recurrent",) if arm == "tied" else tuple(
        f"stages.{index}" for index in range(HIDDEN_ITERATIONS))
    for name in names:
        result[name + ".weight"] = [width, width]
        result[name + ".bias"] = [width]
    return dict(sorted(result.items()))


def parameter_count(arm):
    return sum(math.prod(shape) for shape in shape_registry(arm).values())


class BoundaryOperator(nn.Module):
    """One local learned map; callers own training, dispatch, and call accounting."""

    def __init__(self, seed, arm, motif, role="TRAINED", configuration=None):
        super().__init__()
        _require(type(seed) is int and 0 <= seed < 2**63, "nonnegative CPU seed required")
        _arm(arm)
        _require(type(motif) is str and motif in MOTIFS, "registered C364 motif required")
        _require(type(role) is str and role in ROLES, "TRAINED or REPLAY role required")
        self.seed, self.arm, self.motif, self.role = seed, arm, motif, role
        self.configuration = _configuration(configuration)
        self.width = WIDTHS[arm]
        # Unlike torch.manual_seed/fork_rng, this touches only the CPU generator.
        # Restoring in finally also preserves caller state if construction fails.
        previous_rng = torch.random.get_rng_state()
        try:
            torch.random.default_generator.manual_seed(seed)
            options = {"dtype": torch.float64, "device": "cpu"}
            self.input = nn.Linear(FEATURE_DIM, self.width, **options)
            if arm == "tied":
                self.recurrent = nn.Linear(self.width, self.width, **options)
            else:
                self.stages = nn.ModuleList([
                    nn.Linear(self.width, self.width, **options)
                    for _ in range(HIDDEN_ITERATIONS)])
            self.head = nn.Linear(self.width, OUTPUT_DIM + 1, **options)
        finally:
            torch.random.set_rng_state(previous_rng)
        validate_model(self)

    def forward(self, features):
        _require(isinstance(features, torch.Tensor)
                 and features.device.type == "cpu" and features.dtype == torch.float64
                 and features.ndim == 2 and features.shape[0] > 0
                 and features.shape[1] == FEATURE_DIM,
                 "nonempty CPU-float64 features with shape (batch, 34) required")
        _require(bool(torch.isfinite(features).all()), "finite feature values required")
        _require(self.input.weight.device.type == "cpu"
                 and self.input.weight.dtype == torch.float64,
                 "operator must remain on CPU in float64")
        incoming = features[:, INCOMING_SLICE]
        scale = torch.logsumexp(incoming, dim=1, keepdim=True)
        centered = torch.cat((features[:, :INCOMING_SLICE.start], incoming - scale), dim=1)
        hidden = F.silu(self.input(centered))
        if self.arm == "tied":
            for _ in range(HIDDEN_ITERATIONS):
                hidden = hidden + RESIDUAL_SCALE * F.silu(self.recurrent(hidden))
        else:
            for stage in self.stages:
                hidden = hidden + RESIDUAL_SCALE * F.silu(stage(hidden))
        output = self.head(hidden)
        log_q = torch.log_softmax(output[:, :OUTPUT_DIM], dim=1)
        log_weights = log_q + output[:, OUTPUT_DIM:] + SCALE_BASELINE + scale
        _require(bool(torch.isfinite(log_weights).all()), "finite boundary output required")
        return log_weights


def validate_model(model):
    """Validate owner identity, every independent tensor, and the fixed layout."""
    _require(isinstance(model, BoundaryOperator), "BoundaryOperator required")
    _require(type(model.seed) is int and 0 <= model.seed < 2**63,
             "nonnegative CPU seed required")
    _arm(model.arm)
    _require(type(model.motif) is str and model.motif in MOTIFS
             and type(model.role) is str and model.role in ROLES,
             "registered motif and owner role required")
    _configuration(model.configuration)
    _require(model.width == WIDTHS[model.arm], "fixed arm width required")
    registry = shape_registry(model.arm)
    parameters = dict(model.named_parameters())
    _require(set(parameters) == set(registry) and not list(model.buffers()),
             "exact independent parameter names and no hidden buffers required")
    _require({name: list(value.shape) for name, value in model.state_dict().items()} == registry,
             "exact registered parameter shapes required")
    _require(all(value.requires_grad and value.device.type == "cpu"
                 and value.dtype == torch.float64 and bool(torch.isfinite(value).all())
                 for value in parameters.values()),
             "finite trainable CPU-float64 parameters required")
    _require(len({value.data_ptr() for value in parameters.values()}) == len(parameters),
             "independently allocated parameter tensors required")
    _require(sum(value.numel() for value in parameters.values()) == parameter_count(model.arm),
             "exact registered parameter count required")
    _require(type(model.input) is nn.Linear and type(model.head) is nn.Linear,
             "registered input and readout layers required")
    if model.arm == "tied":
        _require(type(model.recurrent) is nn.Linear and not hasattr(model, "stages"),
                 "one shared recurrent hidden layer required")
    else:
        _require(type(model.stages) is nn.ModuleList and len(model.stages) == HIDDEN_ITERATIONS
                 and all(type(stage) is nn.Linear for stage in model.stages)
                 and not hasattr(model, "recurrent"),
                 "five distinct dedicated hidden layers required")


def state_record(model):
    """Produce a finite, explicit JSON tensor record; owner metadata is separate."""
    validate_model(model)
    return {name: {"shape": list(value.shape), "dtype": "float64",
                   "values": value.detach().reshape(-1).tolist()}
            for name, value in sorted(model.state_dict().items())}


def load_state(model, record):
    """Restore an exact JSON state, rejecting the whole record before mutation."""
    validate_model(model)
    registry = shape_registry(model.arm)
    _require(type(record) is dict and set(record) == set(registry),
             "exact saved parameter names required")
    tensors = {}
    for name, shape in registry.items():
        item = record[name]
        _require(type(item) is dict and set(item) == {"shape", "dtype", "values"},
                 "exact tensor record fields required")
        _require(type(item["shape"]) is list
                 and all(type(size) is int for size in item["shape"])
                 and item["shape"] == shape and item["dtype"] == "float64",
                 "exact saved shape and float64 dtype required")
        values = item["values"]
        _require(type(values) is list and len(values) == math.prod(shape)
                 and all(type(value) is float and math.isfinite(value) for value in values),
                 "finite flat JSON float values required")
        tensors[name] = torch.tensor(values, dtype=torch.float64, device="cpu").reshape(shape)
    model.load_state_dict(tensors, strict=True)
    validate_model(model)
    _require(state_record(model) == record, "lossless JSON state reload required")
    return model
