"""Deterministic C364 factor data, complete exterior tasks, and provenance.

Native construction is explicit and belongs to the registered scientific run.
Author checks use the fixed invented fixture configuration.  Import performs
no data construction, teacher evaluation, training, or external access.
"""
from __future__ import annotations

import hashlib
import math
import time

import numpy as np

from . import c364_factor_graph as core
from . import c364_local_operator_contract as contract


DATA_SCHEMA = "fold-c364-operator-data-v1"
OUTER_VERSION = "c364-positive-exterior-v1"
PORT_PERMUTATIONS = ((0, 1, 2), (0, 2, 1), (1, 0, 2),
                     (1, 2, 0), (2, 0, 1), (2, 1, 0))


def _real_finite(values, name):
    raw = np.asarray(values)
    if raw.dtype.kind not in "iuf":
        raise ValueError(f"{name} must contain real numeric values")
    result = np.asarray(raw, dtype=np.float64)
    if not np.isfinite(result).all():
        raise ValueError(f"{name} must contain finite values")
    return result


def array_descriptor(array) -> dict:
    """Hash canonical contiguous little-endian float64 bytes and retain shape."""
    values = np.ascontiguousarray(_real_finite(array, "descriptor array"), dtype="<f8")
    return dict(shape=list(values.shape), dtype="<f8",
                sha256=hashlib.sha256(values.tobytes(order="C")).hexdigest())


def _key(domain: str, split: str, kind: str, **coordinates) -> str:
    return contract.digest(dict(schema=DATA_SCHEMA, domain=domain, split=split,
                                kind=kind, **coordinates))


def _boundary_bits() -> np.ndarray:
    return (np.arange(core.BOUNDARY_SIZE)[:, None] >> np.array([2, 1, 0])) & 1


def outer_log_factor(domain: str, split: str, case_key: str, template: str,
                     index: int = 0) -> np.ndarray:
    """Construct a positive exterior factor over the three retained ports.

    Unary fields are uniform in [-0.8, 0.8].  Pair-cycle and triple templates
    add coefficients in [-0.9, 0.9] on their specified interaction terms.
    Concentrated factors have log weight +6 at ``index % 8`` and -6 elsewhere;
    the native 64 cases per template balance all eight favored assignments.
    Domain, split and key isolate all random streams, including fixture data.
    """
    if any(not isinstance(value, str) or not value for value in (domain, split, case_key)):
        raise ValueError("exterior domain, split and case key must be nonempty strings")
    if template not in ("unary",) + contract.TEST_TEMPLATES:
        raise ValueError("unregistered exterior template")
    if type(index) is not int or index < 0:
        raise ValueError("exterior index must be a nonnegative integer")
    key = _key(domain, split, "outer", case_key=case_key, template=template,
               version=OUTER_VERSION)
    rng = np.random.Generator(np.random.PCG64(int(key, 16)))
    if template == "concentrated":
        result = np.full(core.BOUNDARY_SIZE, -6.0, dtype=np.float64)
        result[index % core.BOUNDARY_SIZE] = 6.0
        return result
    spin = 2.0 * _boundary_bits() - 1.0
    result = spin @ rng.uniform(-0.8, 0.8, size=3)
    if template == "pair_cycle":
        pairs = spin[:, (0, 1, 2)] * spin[:, (1, 2, 0)]
        result += pairs @ rng.uniform(-0.9, 0.9, size=3)
    elif template == "triple":
        result += np.prod(spin, axis=1) * rng.uniform(-0.9, 0.9)
    return np.asarray(result, dtype=np.float64)


def finalize(log_phi, outer) -> dict:
    """Apply an exterior factor and query only the three retained variables.

    Inputs are unnormalized log tables of shape (8,).  Returns log Z and the
    probability of bit one for each ordered boundary variable (8, 9, 10).
    Probabilities are normalized from shifted weights, retaining accuracy
    when a large common log scale would obscure a small log-sum correction.
    """
    local = _real_finite(log_phi, "local log factor")
    external = _real_finite(outer, "outer log factor")
    if local.shape != (core.BOUNDARY_SIZE,) or external.shape != (core.BOUNDARY_SIZE,):
        raise ValueError("finalize requires two complete shape-(8,) boundary tables")
    with np.errstate(over="raise", invalid="raise"):
        joint = local + external
        peak = float(np.max(joint))
        weights = np.exp(joint - peak)
        mass = float(weights.sum())
        probabilities = weights / mass
        log_z = peak + math.log(mass)
        marginal = probabilities @ _boundary_bits()
    if not math.isfinite(log_z) or not np.isfinite(marginal).all():
        raise FloatingPointError("nonfinite whole-task boundary result")
    return dict(log_z=float(log_z), marginal=[float(value) for value in marginal])


def _discovery(configuration: dict) -> tuple[str, dict, list[dict]]:
    registry = {}
    for motif in contract.MOTIFS:
        summary = core.schedule_summary(motif)
        contract.require(summary["factor_add_entries"] == contract.OPERATION_COUNTS[motif],
                         "compiled operation count differs from registered discovery score")
        registry[motif] = dict(edges=[list(edge) for edge in core.MOTIFS[motif]],
                               schedule=summary)
    observed = []
    for index, motif in enumerate(contract.discovery_trace()):
        identity = _key(configuration["domain"], "TRAIN_DISCOVERY", "trace",
                        index=index, motif=motif)
        features = core.generate_features(
            f"{configuration['domain']}|TRAIN_DISCOVERY|{identity}",
            contract.DATA_SEED, 1, motif)
        targets = core.exact_log_boundary(motif, features)
        observed.append(dict(id=identity, split="TRAIN_DISCOVERY", motif=motif,
                             index=index, features=array_descriptor(features),
                             targets=array_descriptor(targets)))
    selection = contract.selection_record()
    contract.require([row["motif"] for row in observed] == selection["trace"],
                     "observed TRAIN discovery differs from selection trace")
    candidates = [dict(motif=motif,
                       count=sum(row["motif"] == motif for row in observed),
                       operations=registry[motif]["schedule"]["factor_add_entries"])
                  for motif in contract.MOTIFS]
    for row in candidates:
        row["score"] = row["count"] * row["operations"]
    selected = sorted(candidates, key=lambda row: (-row["score"], row["motif"]))[0]["motif"]
    contract.require(candidates == selection["candidates"] and selected == selection["selected_motif"],
                     "observed discovery selection differs from registered selection")
    return selected, registry, observed


def _teaching_arrays(configuration: dict, motif: str, split: str,
                     count: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    features = core.generate_features(f"{configuration['domain']}|{split}",
                                      contract.DATA_SEED, count, motif)
    targets = core.exact_log_boundary(motif, features)
    outer = np.stack([outer_log_factor(configuration["domain"], split,
                                      _key(configuration["domain"], split, "teaching", index=index),
                                      "unary", index=index) for index in range(count)])
    return features, targets, outer


def _case(configuration: dict, split: str, motif: str, depth: int,
          template: str, index: int) -> dict:
    identity = _key(configuration["domain"], split, "case", motif=motif,
                    depth=depth, template=template, index=index)
    features = core.generate_features(f"{configuration['domain']}|{split}|{identity}",
                                      contract.DATA_SEED, depth, motif)
    permutations = []
    for step in range(depth - 1):
        permutation_key = _key(configuration["domain"], split, "port-order",
                               case_id=identity, step=step)
        permutations.append(list(PORT_PERMUTATIONS[int(permutation_key, 16) % len(PORT_PERMUTATIONS)]))
    return dict(id=identity, split=split, motif=motif, depth=depth, template=template,
                features=features, permutations=permutations,
                outer=outer_log_factor(configuration["domain"], split, identity, template, index))


def _case_descriptor(case: dict) -> dict:
    return dict(id=case["id"], split=case["split"], motif=case["motif"],
                depth=case["depth"], template=case["template"],
                features=array_descriptor(case["features"]),
                permutations=[list(order) for order in case["permutations"]],
                outer=array_descriptor(case["outer"]))


def build_dataset(configuration=None) -> dict:
    """Explicitly construct the registered native dataset or invented fixture.

    TEST cases cover every motif independently of selection.  No TEST teacher
    or whole-task answer is produced here.  At steps after the first, each arm
    must replace the stored incoming columns with its own previous output,
    using the recorded port permutation.  Retention is the earlier supported
    exact unary-context task family, with new inputs and exterior fields.

    The deterministic ``record`` contains hashes and descriptors, not numeric
    payloads or measured timings.  ``binding`` is contract.digest(record).
    """
    start = time.perf_counter()
    cfg = contract.validate_configuration(dict(
        contract.native_configuration() if configuration is None else configuration))
    # Copy the mutable seed list so returned configuration cannot alias caller data.
    cfg = dict(cfg, seeds=list(cfg["seeds"]))
    phase_start = time.perf_counter()
    selected, registry, discovery = _discovery(cfg)
    timings = dict(discovery=time.perf_counter() - phase_start)

    phase_start = time.perf_counter()
    train_x, train_y, train_outer = _teaching_arrays(cfg, selected, "TRAIN", cfg["train_count"])
    timings["train_teacher_and_data"] = time.perf_counter() - phase_start
    phase_start = time.perf_counter()
    dev_x, dev_y, dev_outer = _teaching_arrays(cfg, selected, "DEV", cfg["dev_count"])
    timings["dev_teacher_and_data"] = time.perf_counter() - phase_start

    phase_start = time.perf_counter()
    cases = [_case(cfg, "TEST", motif, depth, template, index)
             for motif in contract.MOTIFS for depth in contract.DEPTHS
             for template in contract.TEST_TEMPLATES
             for index in range(cfg["cases_per_template"])]
    cases.extend(_case(cfg, "RETENTION", motif, 1, "unary", index)
                 for motif in contract.MOTIFS for index in range(cfg["retention_count"]))
    timings["case_generation"] = time.perf_counter() - phase_start

    arrays = dict(train_x=train_x, train_y=train_y, train_outer=train_outer,
                  dev_x=dev_x, dev_y=dev_y, dev_outer=dev_outer)
    record = dict(schema=DATA_SCHEMA,
                  specification_digest=contract.digest(contract.specification()),
                  configuration=dict(cfg, seeds=list(cfg["seeds"])),
                  generator_version=core.GENERATOR_VERSION, outer_version=OUTER_VERSION,
                  selection=contract.selection_record(), motif_registry=registry,
                  discovery=discovery,
                  arrays={name: array_descriptor(value) for name, value in arrays.items()},
                  cases=[_case_descriptor(case) for case in cases],
                  incoming_policy="first-generated; later-own-previous-output-with-recorded-port-order",
                  query_policy="all-three-retained-boundary-marginals-and-full-log-normalizer")
    binding = contract.digest(record)
    timings["total"] = time.perf_counter() - start
    return dict(configuration=cfg, selected_motif=selected, **arrays, cases=cases,
                record=record, binding=binding, preparation_seconds=timings)
