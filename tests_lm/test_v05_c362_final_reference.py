"""Invented typed FINAL reference tests; no native weights or corpus access."""
import copy
from dataclasses import FrozenInstanceError, replace
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from fold_lm.v05_benchmarks import c362_final_reference as reference
from fold_lm.v05_benchmarks import c363_frozen_contract as contract
from tests_lm.test_v05_c363_frozen_inputs import configuration, fixture_models


def rebound_fixture_state(owner, raw):
    """Invented corruption seam: reseal state/provenance to reach shape checks."""
    state_hash = hashlib.sha256(raw).hexdigest()
    record = owner.provenance_record()
    for row in record["final_state_hashes"]:
        if (row["seed"], row["arm"]) == (owner.seed, owner.arm):
            row["state_sha256"] = state_hash
    parent_raw = contract.canonical_bytes(record)
    return replace(owner, state_json=raw, state_sha256=state_hash,
                   parent_record_json=parent_raw, parent_binding=contract.digest(record))


class C362FinalReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.configuration = configuration()
        cls.models = fixture_models(cls.configuration)
        cls.bundle = reference.fixture_final_bundle(cls.models, cls.configuration)
        cls.owner = cls.bundle.select(contract.SEEDS[0], "shared")

    def test_native_identity_pins_cover_every_ordered_final(self):
        keys = [(seed, arm) for seed, arm, _ in reference.ACCEPTED_FINAL_STATE_HASHES]
        self.assertEqual(keys, [(s, a) for s in contract.SEEDS for a in contract.ARMS])
        self.assertEqual(len({h for _, _, h in reference.ACCEPTED_FINAL_STATE_HASHES}), 6)
        self.assertEqual(reference.ACCEPTED_PARENT_BINDING,
                         "10845b650c147abd15bf47d2f0d9e4e1facfe2d65bac0c6f470cf6c642937fe4")
        self.assertEqual(reference.C363_SUMMARY_SHA256,
                         "b16a6e704472fc30528b741cbb66350fcbfaf011a3660472c9b09bb537c327e2")

    def test_complete_final_bundle_uses_writer_semantics_and_explicit_selection(self):
        finals = {(r["seed"], r["arm"]): r for r in self.models["records"] if r["stage"] == "FINAL"}
        initials = {(r["seed"], r["arm"]): r for r in self.models["records"] if r["stage"] == "INITIAL"}
        self.assertIs(type(self.bundle), reference.FinalByteBundle)
        self.assertIs(type(self.bundle.owners), tuple)
        for key, row in finals.items():
            owner = self.bundle.select(*key)
            self.assertIs(owner, next(o for o in self.bundle.owners if (o.seed, o.arm) == key))
            self.assertEqual(owner.state_json, contract.canonical_bytes(row["state"]))
            self.assertEqual(owner.state_sha256, row["state_sha256"])
            self.assertNotEqual(owner.state_sha256, initials[key]["state_sha256"])
            self.assertIs(reference.validate_owner(owner, allow_fixture=True), owner)
        with self.assertRaises(TypeError):
            self.bundle.select()
        for key in ((True, "shared"), (362004, "shared"), (362001, "best")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.bundle.select(*key)

    def test_dataclass_fields_and_decoded_results_are_independent(self):
        with self.assertRaises(FrozenInstanceError):
            self.owner.seed = 0
        with self.assertRaises(FrozenInstanceError):
            self.bundle.owners = ()
        state, config, parent = self.owner.state_record(), self.owner.configuration(), self.owner.provenance_record()
        state["decoder.bias"]["values"][0] = 999.0
        config["width"] = 999
        parent["final_state_hashes"][0]["state_sha256"] = "0" * 64
        self.assertNotEqual(self.owner.state_record(), state)
        self.assertNotEqual(self.owner.configuration(), config)
        self.assertNotEqual(self.owner.provenance_record(), parent)
        models = copy.deepcopy(self.models)
        bundle = reference.fixture_final_bundle(models, self.configuration)
        before = bundle.select(362001, "dense").state_json
        models["records"][6]["state"]["decoder.bias"]["values"][0] = 999.0
        self.assertEqual(bundle.select(362001, "dense").state_json, before)

    def test_fixture_owner_cannot_enter_native_validation(self):
        with self.assertRaisesRegex(ValueError, "native reference rejects fixture"):
            reference.validate_owner(self.owner)
        for value in (1, None, "yes"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "boolean"):
                reference.validate_owner(self.owner, allow_fixture=value)
        with self.assertRaises(ValueError):
            reference.fixture_final_bundle(self.models, contract.native_configuration())
        with self.assertRaises(ValueError):
            reference.validate_owner(replace(self.owner, test_fixture=1), allow_fixture=True)

    def test_dataclass_construction_does_not_authorize_fake_native_provenance(self):
        parent = self.owner.provenance_record()
        parent.update(test_fixture=False, configuration=contract.native_configuration(),
            sources=[dict(path=contract.PARENT_MODELS_PATH, bytes=contract.PARENT_MODELS_BYTES,
                sha256=contract.PARENT_MODELS_SHA256, role="c363-parent-models"),
                dict(path=contract.PARENT_RECEIPT_PATH, bytes=contract.PARENT_RECEIPT_BYTES,
                sha256=contract.PARENT_RECEIPT_SHA256, role="c363-parent-receipt")],
            parent_identities=contract.parent_identities(),
            accepted_summary_sha256=contract.PARENT_SUMMARY_SHA256,
            models_inventory_sha256=contract.PARENT_MODELS_SHA256,
            writer_semantics="INITIAL6 before fit; FINAL6 after 512 updates in fit_order; no checkpoints or refits")
        owner = replace(self.owner, test_fixture=False,
            configuration_json=contract.canonical_bytes(contract.native_configuration()),
            parent_record_json=contract.canonical_bytes(parent), parent_binding=contract.digest(parent))
        with self.assertRaisesRegex(ValueError, "accepted native parent binding"):
            reference.validate_owner(owner)
        # Replacing just the claimed binding with the accepted digest does not
        # authenticate invented metadata bytes.
        with self.assertRaisesRegex(ValueError, "parent record binding"):
            reference.validate_owner(replace(owner, parent_binding=reference.ACCEPTED_PARENT_BINDING))

    def test_owner_type_identity_and_corrupted_digests_rejected(self):
        class OtherOwner(reference.FinalByteOwner):
            pass
        wrong_type = OtherOwner(**self.owner.__dict__)
        bad = [wrong_type, replace(self.owner, seed=True), replace(self.owner, arm="best"),
               replace(self.owner, state_json=self.owner.state_json + b" "),
               replace(self.owner, state_sha256="0" * 64),
               replace(self.owner, parent_binding="0" * 64),
               replace(self.owner, state_json=bytearray(self.owner.state_json))]
        for owner in bad:
            with self.subTest(owner_type=type(owner)), self.assertRaises(ValueError):
                reference.validate_owner(owner, allow_fixture=True)

    def test_resealed_malformed_state_cannot_skip_shape_dtype_or_padding_checks(self):
        for mode in ("shape", "dtype", "missing", "short", "boolean", "pad"):
            with self.subTest(mode=mode):
                state = self.owner.state_record()
                if mode == "shape":
                    state["decoder.bias"]["shape"] = [1, 259]
                elif mode == "dtype":
                    state["decoder.bias"]["dtype"] = "float32"
                elif mode == "missing":
                    state.pop("decoder.bias")
                elif mode == "short":
                    state["decoder.bias"]["values"].pop()
                elif mode == "boolean":
                    state["decoder.bias"]["values"][0] = True
                else:
                    state["embedding.weight"]["values"][contract.PAD * self.configuration["width"]] = 1.0
                owner = rebound_fixture_state(self.owner, contract.canonical_bytes(state))
                with self.assertRaises(ValueError):
                    reference.validate_owner(owner, allow_fixture=True)

    def test_resealed_duplicate_nonfinite_and_noncanonical_json_rejected(self):
        state = self.owner.state_record()
        raws = [b'{"x":0,"x":1}\n', b'{"x":NaN}\n', b'{"x":Infinity}\n',
                json.dumps(state, sort_keys=True).encode("utf-8")]
        for raw in raws:
            with self.subTest(raw_length=len(raw)), self.assertRaises(ValueError):
                reference.validate_owner(rebound_fixture_state(self.owner, raw), allow_fixture=True)

    def test_configuration_and_parent_metadata_remain_bound(self):
        config = self.owner.configuration()
        config["window"] -= 1
        with self.assertRaisesRegex(ValueError, "configuration match"):
            reference.validate_owner(replace(self.owner, configuration_json=contract.canonical_bytes(config)),
                                     allow_fixture=True)
        for mode in ("row_order", "missing_row", "row_bool", "runtime_claim", "fixture_native_claim"):
            with self.subTest(mode=mode):
                parent = self.owner.provenance_record()
                if mode == "row_order":
                    parent["final_state_hashes"][0], parent["final_state_hashes"][1] = \
                        parent["final_state_hashes"][1], parent["final_state_hashes"][0]
                elif mode == "missing_row":
                    parent["final_state_hashes"].pop()
                elif mode == "row_bool":
                    parent["final_state_hashes"][0]["seed"] = True
                elif mode == "runtime_claim":
                    parent["Q1_qualified"] = True
                else:
                    parent["accepted_summary_sha256"] = contract.PARENT_SUMMARY_SHA256
                owner = replace(self.owner, parent_record_json=contract.canonical_bytes(parent),
                                parent_binding=contract.digest(parent))
                with self.assertRaises(ValueError):
                    reference.validate_owner(owner, allow_fixture=True)

    def test_bundle_omission_duplicate_and_mismatched_parent_rejected(self):
        bad = [replace(self.bundle, owners=self.bundle.owners[:-1]),
               replace(self.bundle, owners=(self.bundle.owners[1],) + self.bundle.owners[1:]),
               replace(self.bundle, owners=list(self.bundle.owners)),
               replace(self.bundle, parent_binding="0" * 64),
               replace(self.bundle, test_fixture=False)]
        for bundle in bad:
            with self.subTest(owner_count=len(bundle.owners)), self.assertRaises(ValueError):
                bundle.select(362001, "shared")

    def test_native_factory_delegates_once_without_archive_or_fixture_fallback(self):
        parent = object()
        expected = object()
        loader = Mock(return_value=parent)
        seam = SimpleNamespace(load_parent=loader, build_dataset=Mock(side_effect=AssertionError("archive")))
        with patch.object(reference, "inputs", seam), patch.object(reference, "_bundle", return_value=expected) as wrap:
            self.assertIs(reference.load_final_bundle("explicit root"), expected)
            loader.assert_called_once_with("explicit root")
            wrap.assert_called_once_with(parent, fixture=False)
            seam.build_dataset.assert_not_called()
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, "required regular input"):
            reference.load_final_bundle(tmp)

    def test_fixture_factory_uses_actual_typed_loader_and_rejects_bad_inventory(self):
        for mode in ("native_flag", "missing_final", "fake_hash", "checkpoint_schema"):
            with self.subTest(mode=mode):
                models = copy.deepcopy(self.models)
                if mode == "native_flag":
                    models["test_fixture"] = False
                elif mode == "missing_final":
                    models["records"].pop()
                elif mode == "fake_hash":
                    models["records"][6]["state_sha256"] = "0" * 64
                else:
                    models["schema"] = "fold-c362-checkpoint-v1"
                with self.assertRaises(ValueError):
                    reference.fixture_final_bundle(models, self.configuration)

    def test_import_is_torch_free_and_performs_no_file_access(self):
        repository = Path(__file__).resolve().parents[1]
        script = ("import sys; sys.path.insert(0,sys.argv[1]); "
                  "assert sys.flags.isolated and sys.dont_write_bytecode; "
                  "assert sys.pycache_prefix==sys.argv[2]; "
                  "from unittest.mock import patch; import pathlib; "
                  "guard=patch.object(pathlib.Path,'open',side_effect=AssertionError('unexpected IO')); "
                  "guard.start(); from fold_lm.v05_benchmarks import c362_final_reference; "
                  "assert 'torch' not in sys.modules")
        with tempfile.TemporaryDirectory(prefix="c362-reference-import-") as tmp:
            prefix = Path(tmp) / "unused-bytecode"
            result = subprocess.run([sys.executable, "-I", "-B", "-X", "pycache_prefix=" + str(prefix),
                "-c", script, str(repository), str(prefix)], cwd=repository,
                capture_output=True, text=True, timeout=30)
            self.assertFalse(prefix.exists())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
