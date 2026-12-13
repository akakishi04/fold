"""Typed, opt-in access to the six accepted C362 FINAL byte-model states.

This is reference software integration, not a new experiment or runtime
qualification. Import does not load Torch, read a corpus or read model files.
The native loader reads only the exact existing models and science receipt.
Dataclass construction itself grants no authority; consumers must validate.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib

from . import c362_shared_basis_evidence as saved
from . import c363_frozen_contract as contract
from . import c363_frozen_inputs as inputs

require = contract.require
ACCEPTED_PARENT_BINDING = "10845b650c147abd15bf47d2f0d9e4e1facfe2d65bac0c6f470cf6c642937fe4"
C363_SUMMARY_SHA256 = "b16a6e704472fc30528b741cbb66350fcbfaf011a3660472c9b09bb537c327e2"
ACCEPTED_FINAL_STATE_HASHES = (
    (362001, "dense", "6d2fda0402436ace9086289ec66465d13259b7d14f9912289c01c044ad40c2ec"),
    (362001, "shared", "8692d81e5dab020f4e72c41d3d4ffc3af94904362f9ac6b2bf20b68b7bac5344"),
    (362002, "dense", "5e8914c1561c1e9687d0d0f56d4ad8891f7bd46bccb06c88c150d9e1df4b25bf"),
    (362002, "shared", "336f4aff7cb8d008f7f7befabbb6109dee64f6652aae82bd4e01db2908009fbd"),
    (362003, "dense", "1a6021ac14f8f15fc8117132d58c0021a23697145c81454f5e3c3779e1912673"),
    (362003, "shared", "ecaf0363874650af05fadd2efe973b4b7e590449d407a92214bc8eb403212805"),
)
STATE_JSON_LIMIT = 8 * 1024 * 1024
CONFIGURATION_JSON_LIMIT = 16 * 1024
PARENT_JSON_LIMIT = 64 * 1024
DIRECT_DEPENDENCY_PATHS = (
    "fold_lm/v05_benchmarks/c362_shared_basis_evidence.py",
    "fold_lm/v05_benchmarks/c363_frozen_contract.py",
    "fold_lm/v05_benchmarks/c363_frozen_inputs.py",
)


def _decode(raw, limit, label):
    require(type(raw) is bytes and 0 < len(raw) <= limit, "bounded immutable " + label)
    value = saved._decode_json(raw)
    require(contract.canonical_bytes(value) == raw, "canonical " + label)
    return value


def _keys():
    return tuple((seed, arm) for seed in contract.SEEDS for arm in contract.ARMS)


def _parent_record(raw, binding, fixture):
    require(type(fixture) is bool, "exact fixture boolean")
    saved._hex(binding, "parent binding SHA256")
    require(hashlib.sha256(raw).hexdigest() == binding, "parent record binding")
    record = _decode(raw, PARENT_JSON_LIMIT, "parent record")
    saved._fields(record, ("schema", "test_fixture", "sources", "parent_identities",
        "configuration", "parent_stage", "models_inventory_sha256", "accepted_summary_sha256",
        "final_state_hashes", "writer_semantics"), "exact FINAL parent record")
    require(record["schema"] == "fold-c363-parent-binding-v1"
            and record["test_fixture"] is fixture and record["parent_stage"] == "FINAL",
            "explicit FINAL native/fixture parent")
    contract.validate_configuration(record["configuration"])
    require(record["configuration"]["fixture"] is fixture, "parent configuration fixture identity")
    saved._hex(record["models_inventory_sha256"], "parent models inventory SHA256")
    rows = record["final_state_hashes"]
    require(type(rows) is list and len(rows) == 6, "exact six FINAL hashes")
    hashes = {}
    for row, (seed, arm) in zip(rows, _keys()):
        saved._fields(row, ("seed", "arm", "state_sha256"), "exact FINAL hash row")
        require(type(row["seed"]) is int and row["seed"] == seed
                and type(row["arm"]) is str and row["arm"] == arm,
                "ordered FINAL hash identities")
        saved._hex(row["state_sha256"], "FINAL state SHA256")
        hashes[seed, arm] = row["state_sha256"]
    if fixture:
        require(record["sources"] == [] and record["parent_identities"] is None
                and record["accepted_summary_sha256"] is None
                and record["writer_semantics"] == "invented shape-valid INITIAL/FINAL states; no training",
                "fixture provenance cannot claim native evidence")
    else:
        require(binding == ACCEPTED_PARENT_BINDING, "accepted native parent binding")
        require(hashes == {(seed, arm): sha for seed, arm, sha in ACCEPTED_FINAL_STATE_HASHES},
                "all six accepted native FINAL hashes")
    return record, hashes


def _owner_payloads(owner, allow_fixture):
    require(type(owner) is FinalByteOwner, "exact FinalByteOwner required")
    require(type(allow_fixture) is bool and type(owner.test_fixture) is bool,
            "explicit fixture validation boolean")
    require(allow_fixture or owner.test_fixture is False, "native reference rejects fixture owner")
    require(type(owner.seed) is int and owner.seed in contract.SEEDS
            and type(owner.arm) is str and owner.arm in contract.ARMS, "registered explicit owner identity")
    require(type(owner.parent_record_json) is bytes, "immutable parent record bytes")
    parent, hashes = _parent_record(owner.parent_record_json, owner.parent_binding, owner.test_fixture)
    configuration = _decode(owner.configuration_json, CONFIGURATION_JSON_LIMIT, "configuration")
    contract.validate_configuration(configuration)
    require(configuration["fixture"] is owner.test_fixture, "owner configuration fixture identity")
    saved._same(configuration, parent["configuration"], "owner and parent configuration match")
    saved._hex(owner.state_sha256, "owner state SHA256")
    require(type(owner.state_json) is bytes and hashlib.sha256(owner.state_json).hexdigest() == owner.state_sha256,
            "immutable owner state digest")
    require(owner.state_sha256 == hashes[owner.seed, owner.arm], "owner state bound to FINAL inventory")
    state = _decode(owner.state_json, STATE_JSON_LIMIT, "FINAL state")
    saved._state(state, owner.arm, configuration)
    return state, configuration, parent


@dataclass(frozen=True)
class FinalByteOwner:
    seed: int
    arm: str
    state_json: bytes
    state_sha256: str
    configuration_json: bytes
    parent_record_json: bytes
    parent_binding: str
    test_fixture: bool

    def state_record(self):
        """Return a validated fresh mutable copy, never an alias of the bytes."""
        return _owner_payloads(self, True)[0]

    def configuration(self):
        return _owner_payloads(self, True)[1]

    def provenance_record(self):
        return _owner_payloads(self, True)[2]


def validate_owner(owner, *, allow_fixture=False):
    """Validate native pins or an explicitly allowed invented owner.

    This checks data identity only. It grants no Q1 qualification, filesystem
    lease, runtime authority, new scientific acceptance or memory-write right.
    """
    _owner_payloads(owner, allow_fixture)
    return owner


@dataclass(frozen=True)
class FinalByteBundle:
    owners: tuple[FinalByteOwner, ...]
    parent_record_json: bytes
    parent_binding: str
    test_fixture: bool

    def select(self, seed, arm):
        """Select one explicit seed/arm; there is no default or winning model."""
        require(type(self) is FinalByteBundle and type(self.test_fixture) is bool,
                "exact FINAL bundle and fixture flag")
        require(type(seed) is int and seed in contract.SEEDS
                and type(arm) is str and arm in contract.ARMS, "explicit registered seed and arm")
        require(type(self.parent_record_json) is bytes, "immutable bundle parent record")
        _parent_record(self.parent_record_json, self.parent_binding, self.test_fixture)
        require(type(self.owners) is tuple and len(self.owners) == 6, "exact immutable six-owner bundle")
        chosen = None
        for owner, key in zip(self.owners, _keys()):
            validate_owner(owner, allow_fixture=self.test_fixture)
            require((owner.seed, owner.arm) == key and owner.test_fixture is self.test_fixture
                    and owner.parent_binding == self.parent_binding
                    and owner.parent_record_json == self.parent_record_json,
                    "complete ordered owners with identical parent binding")
            if key == (seed, arm):
                chosen = owner
        require(chosen is not None, "requested owner exists")
        return chosen


def _bundle(parent, *, fixture):
    saved._fields(parent, ("record", "binding", "states"), "typed loader result fields")
    require(type(parent["record"]) is dict and parent["record"]["test_fixture"] is fixture,
            "typed loader native/fixture boundary")
    parent_json = contract.canonical_bytes(parent["record"])
    _, hashes = _parent_record(parent_json, parent["binding"], fixture)
    require(type(parent["states"]) is dict and set(parent["states"]) == set(_keys()),
            "exact complete FINAL state key set")
    configuration_json = contract.canonical_bytes(parent["record"]["configuration"])
    owners = tuple(FinalByteOwner(seed, arm, parent["states"][seed, arm], hashes[seed, arm],
                                 configuration_json, parent_json, parent["binding"], fixture)
                   for seed, arm in _keys())
    for owner in owners:
        validate_owner(owner, allow_fixture=fixture)
    return FinalByteBundle(owners, parent_json, parent["binding"], fixture)


def load_final_bundle(root):
    """Read only accepted native models/receipt; no archive, fit or inference."""
    return _bundle(inputs.load_parent(root), fixture=False)


def fixture_final_bundle(models, configuration):
    """Explicit invented counterpart; returned owners cannot enter native use."""
    require(type(models) is dict and type(configuration) is dict
            and configuration.get("fixture") is True, "explicit invented FINAL bundle required")
    return _bundle(inputs.load_parent(None, fixture_models=models, configuration=configuration), fixture=True)
