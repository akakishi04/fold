"""Prepared, read-only C360 FINAL parent loader; no scientific activation.

The fixed accepted artifact is read once as bounded bytes and authenticated
before JSON decoding. This is not a runtime lease or execution registration.
Import does not read artifacts, construct models, fit, or evaluate.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import numpy as np

from . import c360_core_evidence as evidence

PARENT_EXECUTION_HEAD = "5b8c7dc9f8aa53e3dabfd86b0c2e53d53e892e1a"
PARENT_PUBLICATION_HEAD = "93d333981392096de44eab7ae79cdcc75dcf5535"
PARENT_ACCEPTANCE_HEAD = "0aaa39e65e267ba0f3a46e04cd8b5423f6077cf3"
PARENT_MODELS_PATH = Path(
    "runs/c360-causal-byte-core-comparison-82cbf729ed194a38b4ae467d5e647aec/science/models.json"
)
PARENT_MODELS_BYTES = 29765470
PARENT_MODELS_SHA256 = "f8ffc3d581dff816ea237a7ba49603b827d1ffeb0ab9d96d1153092254870a94"
PAD, EOS = 256, 258


@dataclass(frozen=True)
class FinalOwner:
    seed: int
    arm: str
    state_json: bytes
    state_sha256: str

    def state_record(self):
        """Return a new mutable record, never an alias of the stored bytes."""
        evidence.require(hashlib.sha256(self.state_json).hexdigest() == self.state_sha256,
                         "FINAL owner state digest")
        return json.loads(self.state_json.decode("utf-8"))


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        evidence.require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("non-finite JSON constant: " + value)


def _parse_models(raw):
    """Validate the writer schema; caller must authenticate production bytes.

    Kept separate so invented software fixtures never need real parent data.
    This function does not grant scientific or runtime authorization.
    """
    doc = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs,
                     parse_constant=_reject_constant)
    evidence.require(type(doc) is dict and set(doc) == {"schema", "owners", "initial_pairing"}
                     and doc["schema"] == "fold-c360-models-v1", "C360 models schema")
    rows = doc["owners"]
    keys = [(seed, arm) for seed in evidence.SEEDS for arm in evidence.ARMS]
    evidence.require(type(rows) is list and len(rows) == len(keys),
                     "exactly nine ordered owners")
    common = sorted(evidence.parameter_shapes("gru64"))
    expected_pairing = [{"seed": seed, "common_names": common, "equal": True,
                         "independent_storage": True} for seed in evidence.SEEDS]
    evidence.require(evidence.canonical_bytes(doc["initial_pairing"]) ==
                     evidence.canonical_bytes(expected_pairing), "initial pairing descriptor")
    result = []
    common_initial = None
    for row, (seed, arm) in zip(rows, keys):
        evidence.require(type(row) is dict and set(row) == {"seed", "arm", "initial", "final"}
                         and type(row["seed"]) is int and row["seed"] == seed
                         and row["arm"] == arm, "ordered owner identity and exact fields")
        initial = evidence.check_state(row["initial"], arm)
        final = evidence.check_state(row["final"], arm)
        evidence.require(evidence.digest(row["initial"]) != evidence.digest(row["final"]),
                         "INITIAL and FINAL must differ")
        for state in (initial, final):
            evidence.require(bool(np.all(state["embedding.weight"][PAD] == 0)),
                             "zero padding row")
        for token in (PAD, EOS):
            evidence.require(np.array_equal(initial["embedding.weight"][token],
                                            final["embedding.weight"][token]),
                             "unused input embedding row unchanged")
        if arm == "gru64":
            common_initial = {name: row["initial"][name] for name in common}
        elif arm == "core64":
            evidence.require(common_initial is not None and
                             all(common_initial[name] == row["initial"][name] for name in common),
                             "paired initial backbone equality")
            common_initial = None
        state_json = evidence.canonical_bytes(row["final"])
        result.append(FinalOwner(seed, arm, state_json,
                                 hashlib.sha256(state_json).hexdigest()))
    return tuple(result)


def load_c360_final_states(root):
    """Read the exact accepted local artifact; return only its nine FINAL states.

    The caller's future execution contract must still lease/protect the parent,
    bind all direct inputs, and account for each read and model construction.
    A missing or modified artifact is a hard error, never a refit request.
    """
    path = Path(root) / PARENT_MODELS_PATH
    evidence.require(path.is_file() and not path.is_symlink(), "C360 models file required")
    with path.open("rb") as stream:
        raw = stream.read(PARENT_MODELS_BYTES + 1)
    evidence.require(len(raw) == PARENT_MODELS_BYTES, "C360 models byte count")
    evidence.require(hashlib.sha256(raw).hexdigest() == PARENT_MODELS_SHA256,
                     "C360 models SHA256")
    return _parse_models(raw)
