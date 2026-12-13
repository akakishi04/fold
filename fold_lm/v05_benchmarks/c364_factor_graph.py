"""Pure numerical local factor elimination for the C364 consolidation probe.

This is a limited V5-B numeric precursor, not a Gate F implementation or a
claim of learned structure formation.  The exact arm uses cached min-fill
schedules and NumPy batch operations.  The separate exhaustive implementation
is an audit oracle for small invented fixtures, never the timed exact arm.

All factors are strictly positive, represented by finite logarithms.  Each
fixed instance has eight internal variables, three ordered boundary ports and
an incoming factor on internal variables (0, 1, 2).  Features contain every
internal unary field, every edge coupling, and all eight *unnormalized* incoming
log weights.  No exterior-only factor belongs to this local interface.

Importing this module creates no data, starts no training, and changes no RNG.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import hashlib
import itertools
import json
from types import MappingProxyType
from typing import Sequence

import numpy as np


INTERNAL = tuple(range(8))
BOUNDARY = (8, 9, 10)
INCOMING_SCOPE = (0, 1, 2)
BOUNDARY_SIZE = 8
EDGE_COUNT = 18
FEATURE_DIM = len(INTERNAL) + EDGE_COUNT + BOUNDARY_SIZE
UNARY_SLICE = slice(0, 8)
COUPLING_SLICE = slice(8, 26)
INCOMING_SLICE = slice(26, 34)
GENERATOR_VERSION = "c364-positive-ising-v1"

# Every motif is connected and loopy, with twelve internal edges and six
# internal-to-boundary edges.  Tuple order is the coupling feature order.
MOTIFS = MappingProxyType({
    "ring_chords": (
        (0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (0, 7),
        (0, 4), (1, 5), (2, 6), (3, 7),
        (0, 8), (4, 8), (1, 9), (5, 9), (2, 10), (6, 10),
    ),
    "ladder_diagonals": (
        (0, 1), (1, 2), (2, 3), (4, 5), (5, 6), (6, 7),
        (0, 4), (1, 5), (2, 6), (3, 7), (0, 5), (2, 7),
        (0, 8), (7, 8), (2, 9), (4, 9), (3, 10), (5, 10),
    ),
    "hub_branches": (
        (0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (0, 6), (0, 7),
        (1, 2), (2, 3), (3, 4), (4, 5), (5, 6),
        (1, 8), (4, 8), (2, 9), (5, 9), (3, 10), (6, 10),
    ),
})


@dataclass(frozen=True)
class LogFactor:
    """A factor with values shaped ``(batch, 2, ..., 2)`` in scope order."""

    scope: tuple[int, ...]
    log_values: np.ndarray


@dataclass(frozen=True)
class _Alignment:
    source: int
    transpose: tuple[int, ...]
    dimensions: tuple[int, ...]


@dataclass(frozen=True)
class _Step:
    variable: int
    joint_scope: tuple[int, ...]
    inputs: tuple[_Alignment, ...]
    axis: int


@dataclass(frozen=True)
class _Schedule:
    steps: tuple[_Step, ...]
    final_inputs: tuple[_Alignment, ...]
    boundary: tuple[int, ...]


def _variable_tuple(values: Sequence[int], name: str) -> tuple[int, ...]:
    try:
        result = tuple(values)
    except TypeError as exc:
        raise ValueError(f"{name} must be a sequence of integer variables") from exc
    if any(isinstance(x, (bool, np.bool_)) or not isinstance(x, (int, np.integer))
           for x in result) or len(set(result)) != len(result):
        raise ValueError(f"{name} must contain distinct integer variables")
    return tuple(int(x) for x in result)


def _finite_array(values, name: str) -> np.ndarray:
    raw = np.asarray(values)
    if raw.dtype.kind not in "iuf":
        raise ValueError(f"{name} must be real numeric values")
    result = np.asarray(raw, dtype=np.float64)
    if not np.isfinite(result).all():
        raise ValueError(f"{name} must contain finite log weights")
    return result


def _motif_edges(motif: str) -> tuple[tuple[int, int], ...]:
    if not isinstance(motif, str) or motif not in MOTIFS:
        raise ValueError(f"unknown C364 motif: {motif!r}")
    return MOTIFS[motif]


def _features(motif: str, features) -> np.ndarray:
    _motif_edges(motif)
    result = _finite_array(features, "features")
    if result.ndim != 2 or result.shape[1] != FEATURE_DIM:
        raise ValueError(f"features must have shape (batch, {FEATURE_DIM})")
    return result


def generate_features(split: str, seed: int, count: int, motif: str) -> np.ndarray:
    """Generate independent, prefix-consistent numeric inputs without targets.

    Splits share the preregistered input distribution but have independent
    SHA256-derived PCG64 streams.  Split embargo and provenance are owned by
    the experiment runner; author checks should use invented fixture names.
    The seed includes the generator version, split, user seed and motif,
    never ``count``.  Global NumPy RNG state is neither read nor changed.
    """
    _motif_edges(motif)
    if not isinstance(split, str) or not split or split != split.strip():
        raise ValueError("split must be a nonempty name without surrounding whitespace")
    if isinstance(seed, (bool, np.bool_)) or not isinstance(seed, (int, np.integer)):
        raise ValueError("seed must be an integer")
    if (isinstance(count, (bool, np.bool_)) or
            not isinstance(count, (int, np.integer)) or count < 0):
        raise ValueError("count must be a nonnegative integer")
    encoded = json.dumps([GENERATOR_VERSION, split, int(seed), motif],
                         separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    stream_seed = int.from_bytes(hashlib.sha256(encoded).digest(), "little")
    rng = np.random.Generator(np.random.PCG64(stream_seed))
    features = rng.uniform(-1.0, 1.0, size=(int(count), FEATURE_DIM))
    features[:, UNARY_SLICE] *= 0.6
    features[:, COUPLING_SLICE] *= 0.5
    features[:, INCOMING_SLICE] *= 0.8
    return features


def factors_from_features(motif: str, features) -> tuple[LogFactor, ...]:
    """Expand the compact interface into all 27 incident log factors."""
    values = _features(motif, features)
    spin = np.array([-1.0, 1.0])
    pair_spin = spin[:, None] * spin[None, :]
    factors = [LogFactor((variable,), values[:, index, None] * spin)
               for index, variable in enumerate(INTERNAL)]
    factors.extend(LogFactor(edge, values[:, len(INTERNAL) + index, None, None] * pair_spin)
                   for index, edge in enumerate(_motif_edges(motif)))
    factors.append(LogFactor(INCOMING_SCOPE,
                             values[:, INCOMING_SLICE].reshape((-1, 2, 2, 2))))
    return tuple(factors)


def _alignment(source: int, scope: tuple[int, ...],
               joint: tuple[int, ...]) -> _Alignment:
    ordered = tuple(variable for variable in joint if variable in scope)
    transpose = (0,) + tuple(1 + scope.index(variable) for variable in ordered)
    dimensions = tuple(2 if variable in scope else 1 for variable in joint)
    return _Alignment(source, transpose, dimensions)


@lru_cache(maxsize=128)
def _compile_schedule(internal: tuple[int, ...], boundary: tuple[int, ...],
                      scopes: tuple[tuple[int, ...], ...]) -> _Schedule:
    """Compile deterministic min-fill elimination once per complete topology."""
    rank = {variable: index for index, variable in enumerate(internal + boundary)}
    active = {index: scope for index, scope in enumerate(scopes)}
    todo = set(internal)
    steps = []
    while todo:
        adjacency = {variable: set() for variable in internal + boundary}
        for scope in active.values():
            for variable in scope:
                adjacency[variable].update(set(scope) - {variable})

        def cost(variable):
            neighbors = sorted(adjacency[variable], key=rank.__getitem__)
            fills = sum(right not in adjacency[left]
                        for left, right in itertools.combinations(neighbors, 2))
            return fills, len(neighbors), rank[variable]

        variable = min(todo, key=cost)
        sources = tuple(index for index, scope in active.items() if variable in scope)
        joint = tuple(sorted(set().union(*(active[index] for index in sources)),
                             key=rank.__getitem__))
        inputs = tuple(_alignment(index, active[index], joint) for index in sources)
        steps.append(_Step(variable, joint, inputs, 1 + joint.index(variable)))
        for source in sources:
            del active[source]
        active[len(scopes) + len(steps) - 1] = tuple(v for v in joint if v != variable)
        todo.remove(variable)
    final = tuple(_alignment(index, scope, boundary) for index, scope in active.items())
    return _Schedule(tuple(steps), final, boundary)


def _join(values: list[np.ndarray | None], inputs: tuple[_Alignment, ...],
          batch: int, width: int) -> np.ndarray:
    combined = np.zeros((batch,) + (2,) * width, dtype=np.float64)
    for item in inputs:
        source = values[item.source]
        # Source availability follows from the compiled factor-use schedule.
        if source is None:
            raise RuntimeError("elimination schedule reused a consumed factor")
        aligned = source.transpose(item.transpose).reshape((batch,) + item.dimensions)
        np.add(combined, aligned, out=combined)
    return combined


def _execute(schedule: _Schedule, arrays: Sequence[np.ndarray], batch: int) -> np.ndarray:
    values: list[np.ndarray | None] = list(arrays)
    with np.errstate(over="raise", invalid="raise"):
        for step in schedule.steps:
            combined = _join(values, step.inputs, batch, len(step.joint_scope))
            reduced = np.logaddexp.reduce(combined, axis=step.axis)
            values.append(reduced)
            for item in step.inputs:
                values[item.source] = None
        result = _join(values, schedule.final_inputs, batch, len(schedule.boundary))
    if not np.isfinite(result).all():
        raise FloatingPointError("nonfinite exact boundary output")
    return result.reshape((batch, 2 ** len(schedule.boundary)))


def eliminate_log_factors(internal: Sequence[int], boundary: Sequence[int],
                          factors: Sequence[LogFactor]) -> np.ndarray:
    """Eliminate all ``internal`` variables and return every ordered boundary entry.

    ``factors`` must be the caller's complete set of factors incident to the
    internal region.  This routine checks the declared union, port order,
    scopes, batch shapes and finiteness, and rejects exterior-only factors.
    An arbitrary generic interface cannot infer an unlisted factor; the fixed
    C364 feature width and edge registry make such omissions rejectable.
    Internal variables cannot be queried through this result.
    """
    inside = _variable_tuple(internal, "internal")
    ports = _variable_tuple(boundary, "boundary")
    if not inside or set(inside) & set(ports):
        raise ValueError("internal must be nonempty and disjoint from boundary")
    region = set(inside)
    expected = region | set(ports)
    scopes, arrays = [], []
    seen = set()
    batch = None
    for factor in factors:
        if not isinstance(factor, LogFactor):
            raise ValueError("factors must contain LogFactor objects")
        scope = _variable_tuple(factor.scope, "factor scope")
        if not scope or not set(scope) & region:
            raise ValueError("each local factor must touch an internal variable")
        if not set(scope) <= expected:
            raise ValueError("a factor mentions an undeclared boundary variable")
        values = _finite_array(factor.log_values, "factor values")
        if values.ndim != 1 + len(scope) or values.shape[1:] != (2,) * len(scope):
            raise ValueError("factor values must have shape (batch, 2, ..., 2)")
        if batch is None:
            batch = values.shape[0]
        elif batch != values.shape[0]:
            raise ValueError("all factor batch dimensions must agree")
        scopes.append(scope)
        arrays.append(values)
        seen.update(scope)
    if batch is None or seen != expected:
        raise ValueError("factors must cover every declared internal and boundary variable")
    schedule = _compile_schedule(inside, ports, tuple(scopes))
    return _execute(schedule, arrays, batch)


def exact_log_boundary(motif: str, features) -> np.ndarray:
    """Return unnormalized log Phi on ports (8, 9, 10), shape ``(batch, 8)``.

    Output columns are assignments 000, 001, ..., 111; bit 0 has spin -1.
    Every row is evaluated together by the cached variable-elimination plan.
    An incoming constant shifts every output entry by the same constant.
    """
    factors = factors_from_features(motif, features)
    schedule = _compile_schedule(INTERNAL, BOUNDARY, tuple(f.scope for f in factors))
    return _execute(schedule, [f.log_values for f in factors], factors[0].log_values.shape[0])


def brute_log_boundary(motif: str, features) -> np.ndarray:
    """Independent exhaustive oracle for small fixtures; not the exact baseline.

    This intentionally does not reuse factor expansion, schedule compilation,
    or elimination.  It directly evaluates the Ising expression at all 2^11
    assignments, accumulating each boundary assignment in log space.
    """
    values = _features(motif, features)
    edges = _motif_edges(motif)
    result = np.full((values.shape[0], BOUNDARY_SIZE), -np.inf, dtype=np.float64)
    with np.errstate(over="raise", invalid="raise"):
        for bits in itertools.product((0, 1), repeat=len(INTERNAL) + len(BOUNDARY)):
            spins = tuple(2 * bit - 1 for bit in bits)
            log_weight = np.zeros(values.shape[0], dtype=np.float64)
            for index in INTERNAL:
                log_weight += values[:, index] * spins[index]
            for index, (left, right) in enumerate(edges, start=len(INTERNAL)):
                log_weight += values[:, index] * spins[left] * spins[right]
            incoming_index = 4 * bits[0] + 2 * bits[1] + bits[2]
            log_weight += values[:, INCOMING_SLICE.start + incoming_index]
            output_index = 4 * bits[8] + 2 * bits[9] + bits[10]
            result[:, output_index] = np.logaddexp(result[:, output_index], log_weight)
    if not np.isfinite(result).all():
        raise FloatingPointError("nonfinite exhaustive boundary output")
    return result


def normalize_log_boundary(log_values) -> tuple[np.ndarray, np.ndarray]:
    """Return normalized log probabilities and the retained log scale.

    The returned scale has shape ``(batch,)``; reconstruct with
    ``log_q + log_scale[:, None]``.  No boundary entry or scale is discarded.
    """
    values = _finite_array(log_values, "boundary table")
    if values.ndim != 2 or values.shape[1] != BOUNDARY_SIZE:
        raise ValueError("boundary table must have shape (batch, 8)")
    log_scale = np.logaddexp.reduce(values, axis=1)
    log_q = values - log_scale[:, None]
    if not np.isfinite(log_scale).all() or not np.isfinite(log_q).all():
        raise FloatingPointError("nonfinite normalized boundary output")
    return log_q, log_scale


def permute_boundary_table(log_values, permutation: Sequence[int]) -> np.ndarray:
    """Reorder ports: new axis j is old axis ``permutation[j]``.

    This changes only the external table representation, retaining all eight
    entries.  For example (2, 0, 1) returns port order (10, 8, 9).
    """
    values = _finite_array(log_values, "boundary table")
    if values.ndim != 2 or values.shape[1] != BOUNDARY_SIZE:
        raise ValueError("boundary table must have shape (batch, 8)")
    order = _variable_tuple(permutation, "port permutation")
    if set(order) != {0, 1, 2}:
        raise ValueError("port permutation must contain 0, 1, 2 exactly once")
    tensor = values.reshape((-1, 2, 2, 2))
    return tensor.transpose((0,) + tuple(axis + 1 for axis in order)).reshape((-1, 8))


def schedule_summary(motif: str) -> dict:
    """JSON-ready structural cost metadata; costs are per instance, not timings."""
    edges = _motif_edges(motif)
    scopes = tuple((v,) for v in INTERNAL) + edges + (INCOMING_SCOPE,)
    schedule = _compile_schedule(INTERNAL, BOUNDARY, scopes)
    joint_entries = [2 ** len(step.joint_scope) for step in schedule.steps]
    factor_add_entries = sum(entries * len(step.inputs)
                             for entries, step in zip(joint_entries, schedule.steps))
    factor_add_entries += BOUNDARY_SIZE * len(schedule.final_inputs)
    return {
        "motif": motif,
        "internal": list(INTERNAL),
        "boundary": list(BOUNDARY),
        "incoming_scope": list(INCOMING_SCOPE),
        "edge_count": len(edges),
        "feature_dim": FEATURE_DIM,
        "elimination_order": [step.variable for step in schedule.steps],
        "max_joint_entries": max(joint_entries),
        "sum_joint_entries": sum(joint_entries),
        "factor_add_entries": factor_add_entries,
        "reduction_output_entries": sum(entries // 2 for entries in joint_entries),
    }
