"""Invented C363 input fixtures; no real parent weights or corpus inference."""
import copy
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from fold_lm.v05_benchmarks import c363_frozen_contract as contract
from fold_lm.v05_benchmarks import c363_frozen_inputs as inputs


def _fixture_configuration():
    c = contract.native_configuration()
    c.update(width=4, window=8, batch_size=2, steps=2, mid_step=1, rank=1, fixture=True)
    return c


def configuration():
    return _fixture_configuration()


def fixture_documents():
    return [dict(id="fixture/TEST/0", text="abé\n"),
            dict(id="fixture/TEST/1", text="different bytes")]


def fixture_models(configuration=None):
    c = _fixture_configuration() if configuration is None else dict(configuration)
    contract.validate_configuration(c)
    contract.require(c["fixture"] is True, "invented model helper requires fixture config")
    first, rows = {}, []
    for seed in contract.SEEDS:
        for arm in contract.ARMS:
            state = {name: dict(shape=list(shape), dtype="float64", values=[0.0] * math.prod(shape))
                     for name, shape in contract.shape_registry(arm, c).items()}
            first[seed, arm] = state
            rows.append(dict(seed=seed, arm=arm, stage="INITIAL", state=state,
                             state_sha256=contract.digest(state)))
    for seed in contract.SEEDS:
        for arm in contract.parent.fit_order(seed):
            state = copy.deepcopy(first[seed, arm])
            state["decoder.bias"]["values"][0] = 0.05 + contract.SEEDS.index(seed) * 0.01
            rows.append(dict(seed=seed, arm=arm, stage="FINAL", state=state,
                             state_sha256=contract.digest(state)))
    return dict(schema="fold-c362-models-v1", test_fixture=True, configuration=c, records=rows)


class C363FrozenInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = configuration()
        cls.models = fixture_models(cls.c)

    def test_pure_contract_keeps_parent_identity_and_full_remaining_frontier(self):
        spec = contract.specification()
        prior = contract.C359_OBSERVED_TEST_SOURCE_IDS + contract.C360_OBSERVED_TEST_SOURCE_IDS
        selected = contract.SELECTED_TEST_SOURCE_IDS
        self.assertEqual(len(prior), 32)
        self.assertEqual(len(selected), 28)
        self.assertEqual(len(set(prior + selected)), 60)
        self.assertEqual(set(prior + selected), {f"WT2R1/TEST/{i:04d}" for i in range(60)})
        self.assertEqual(spec["seeds"], [362001, 362002, 362003])
        self.assertEqual(spec["configuration"], contract.parent.native_configuration())
        counts = spec["counts"]
        self.assertEqual(counts["bytes"], 28 * 512)
        self.assertEqual(counts["targets"], counts["bytes"] + counts["eos"])
        self.assertEqual(counts["batches"], math.ceil(counts["windows"] / contract.BATCH_SIZE))
        self.assertEqual(spec["work"]["neural_forwards"], 12 * counts["batches"])
        self.assertEqual(spec["work"]["core_calls"], len(contract.ROUTES) * spec["work"]["neural_forwards"])
        self.assertEqual(spec["raw_logit_bytes"], 12 * counts["targets"] * contract.VOCAB * 8)
        self.assertEqual(spec["gate"], {"pooled_shared_primary_test_byte_nll_ratio_max": 1.01})
        self.assertEqual(contract.specification_sha256(), contract.digest(spec))

    def test_imports_do_not_load_torch_or_activate_native_inputs(self):
        code = ("import sys; sys.path.insert(0,sys.argv[1]); "
                "assert sys.flags.isolated and sys.dont_write_bytecode; "
                "assert sys.pycache_prefix == sys.argv[2]; from unittest.mock import patch; "
                "import pathlib; "
                "guard=patch.object(pathlib.Path,'open',side_effect=AssertionError('unexpected file IO')); "
                "guard.start(); "
                "from fold_lm.v05_benchmarks import c363_frozen_contract,c363_frozen_inputs; "
                "assert 'torch' not in sys.modules; "
                "assert c363_frozen_contract.specification()['additional_fit'] is False")
        repository = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix="c363-isolated-import-") as temporary:
            prefix = Path(temporary) / "unused-bytecode"
            result = subprocess.run([sys.executable, "-I", "-B", "-X", "pycache_prefix=" + str(prefix),
                "-c", code, str(repository), str(prefix)], text=True, capture_output=True,
                cwd=repository, timeout=30)
            self.assertFalse(prefix.exists())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_fixture_data_counts_utf8_eos_and_order_without_file_reads(self):
        docs = fixture_documents()
        with patch.object(inputs, "_read_authenticated", side_effect=AssertionError("native read")):
            got = inputs.build_dataset("unused", fixture_documents=docs, configuration=self.c)
        self.assertEqual(got["record"]["counts"]["bytes"], sum(len(row["text"].encode()) for row in docs))
        self.assertEqual(got["record"]["counts"]["eos"], len(docs))
        expected_labels = [label for doc in docs for label in (*doc["text"].encode(), contract.EOS)]
        expected_ids = [doc["id"] for doc in docs for _ in range(len(doc["text"].encode()) + 1)]
        self.assertEqual(got["labels"], expected_labels)
        self.assertEqual(got["document_ids"], expected_ids)
        self.assertEqual(got["binding"], contract.digest(got["record"]))
        self.assertEqual(got["record"]["labels_sha256"], contract.digest(expected_labels))
        self.assertIsNone(got["record"]["archive"])
        self.assertTrue(all("text" not in row for row in got["record"]["documents"]))

    def test_fixture_and_native_configuration_boundaries_reject_substitution(self):
        for call in (
            lambda: inputs.build_dataset("unused", fixture_documents=fixture_documents()),
            lambda: inputs.build_dataset("unused", configuration=self.c),
            lambda: inputs.load_parent("unused", fixture_models=self.models),
            lambda: inputs.load_parent("unused", configuration=self.c),
        ):
            with self.subTest(call=call), self.assertRaisesRegex(ValueError, "boundary"):
                call()
        wrong = dict(self.models, test_fixture=False)
        with self.assertRaisesRegex(ValueError, "inventory"):
            inputs.load_parent("unused", fixture_models=wrong, configuration=self.c)

    def test_fixture_document_omission_duplicate_and_oversize_rejected(self):
        bad = [[], [{"id": "a", "text": ""}], [{"id": "a", "text": "z" * 513}],
               [{"id": "a", "text": "x"}, {"id": "a", "text": "y"}],
               [{"id": "a", "text": "x", "source_id": "invented"}]]
        for docs in bad:
            with self.subTest(docs=docs), self.assertRaises(ValueError):
                inputs.build_dataset("unused", fixture_documents=docs, configuration=self.c)

    def test_changed_native_exposure_frontier_stops_before_prefix_selection(self):
        ids = (contract.C359_OBSERVED_TEST_SOURCE_IDS + contract.C360_OBSERVED_TEST_SOURCE_IDS
               + contract.SELECTED_TEST_SOURCE_IDS)
        source = {
            "TRAIN": [dict(title="invented TRAIN") for _ in range(600)],
            "DEV": [dict(title="invented DEV") for _ in range(60)],
            "TEST": [dict(title="invented TEST", id=doc_id, body_sha256=f"{rank:064x}")
                     for rank, doc_id in enumerate(ids)],
        }
        # Replace one still-unscored ID with an exposed one. No real corpus is
        # read, and the invalid inventory must stop before any prefix is made.
        source["TEST"][32]["id"] = ids[0]
        prefix = Mock()
        c360_seam = SimpleNamespace(_load_source=Mock(return_value=source),
                                   SOURCE_SPLITS=("TRAIN", "DEV", "TEST"))
        c359_seam = SimpleNamespace(_audit_duplicates=Mock(return_value={"passed": True}),
                                   _utf8_prefix=prefix)
        with patch.object(inputs, "c360", c360_seam), patch.object(inputs, "c359", c359_seam):
            with self.assertRaisesRegex(ValueError, "frontier"):
                inputs._native_documents(b"invented archive seam")
            prefix.assert_not_called()

    def test_parent_returns_only_complete_final_canonical_immutable_states(self):
        with patch.object(inputs, "_read_authenticated", side_effect=AssertionError("native read")):
            got = inputs.load_parent("unused", fixture_models=self.models, configuration=self.c)
        self.assertEqual(list(got["states"]), [(s, a) for s in contract.SEEDS for a in contract.ARMS])
        final = {(r["seed"], r["arm"]): r for r in self.models["records"] if r["stage"] == "FINAL"}
        for key, raw in got["states"].items():
            self.assertIsInstance(raw, bytes)
            self.assertEqual(raw, contract.canonical_bytes(final[key]["state"]))
            self.assertEqual(hashlib.sha256(raw).hexdigest(), final[key]["state_sha256"])
        decoded = json.loads(got["states"][contract.SEEDS[0], "dense"])
        decoded["decoder.bias"]["values"][0] = 99
        self.assertNotEqual(json.loads(got["states"][contract.SEEDS[0], "dense"]), decoded)
        self.assertEqual(got["binding"], contract.digest(got["record"]))

    def test_exact_writer_order_wrong_identity_duplicate_and_missing_rejected(self):
        for mode in ("wrong_seed", "bool_seed", "wrong_arm", "wrong_stage", "swap_fit_order", "duplicate", "missing"):
            with self.subTest(mode=mode):
                doc = copy.deepcopy(self.models)
                rows = doc["records"]
                if mode == "wrong_seed":
                    rows[0]["seed"] = 363001
                elif mode == "bool_seed":
                    rows[0]["seed"] = True
                elif mode == "wrong_arm":
                    rows[0]["arm"] = "shared"
                elif mode == "wrong_stage":
                    rows[0]["stage"] = "FINAL"
                elif mode == "swap_fit_order":
                    rows[8], rows[9] = rows[9], rows[8]
                elif mode == "duplicate":
                    rows[8] = rows[7]
                else:
                    rows.pop()
                with self.assertRaises(ValueError):
                    inputs.load_parent("unused", fixture_models=doc, configuration=self.c)

    def test_model_shape_dtype_boolean_nonfinite_and_state_hash_rejected(self):
        for mode in ("shape", "dtype", "short", "bool", "nan", "hash", "extra"):
            with self.subTest(mode=mode):
                doc = copy.deepcopy(self.models)
                row = doc["records"][6]
                field = row["state"]["decoder.bias"]
                if mode == "shape":
                    field["shape"] = [1, 259]
                elif mode == "dtype":
                    field["dtype"] = "float32"
                elif mode == "short":
                    field["values"].pop()
                elif mode == "bool":
                    field["values"][0] = True
                elif mode == "nan":
                    field["values"][0] = float("nan")
                elif mode == "extra":
                    row["state"]["unregistered"] = field
                if mode not in ("hash", "nan"):
                    row["state_sha256"] = contract.digest(row["state"])
                elif mode == "hash":
                    row["state_sha256"] = "0" * 64
                with self.assertRaises(ValueError):
                    inputs.load_parent("unused", fixture_models=doc, configuration=self.c)

    def test_initial_substitution_padding_eos_and_common_pair_mutation_rejected(self):
        for mode in ("initial", "pad", "eos", "pair"):
            with self.subTest(mode=mode):
                doc = copy.deepcopy(self.models)
                row = doc["records"][6]
                if mode == "initial":
                    row["state"] = copy.deepcopy(doc["records"][0]["state"])
                elif mode == "pair":
                    row = doc["records"][1]
                    row["state"]["decoder.bias"]["values"][3] = 0.25
                else:
                    token = contract.PAD if mode == "pad" else contract.EOS
                    row["state"]["embedding.weight"]["values"][token * self.c["width"]] = 0.25
                row["state_sha256"] = contract.digest(row["state"])
                with self.assertRaises(ValueError):
                    inputs.load_parent("unused", fixture_models=doc, configuration=self.c)

    def test_strict_json_rejects_duplicate_keys_and_nonfinite_literals(self):
        for raw in (b'{"schema":"x","schema":"y"}', b'{"value":NaN}', b'{"value":Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                inputs._parse_models(raw, self.c, fixture=True)

    def test_missing_wrong_size_and_hash_fail_before_model_or_archive_parse(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(inputs, "_parse_models") as model_parse, \
                 patch.object(inputs, "_parse_receipt") as receipt_parse, \
                 patch.object(inputs, "_native_documents") as data_parse:
                with self.assertRaisesRegex(ValueError, "required regular"):
                    inputs.load_parent(tmp)
                path = Path(tmp) / contract.ARCHIVE_PATH
                path.parent.mkdir(parents=True)
                path.write_bytes(b"wrong")
                with self.assertRaisesRegex(ValueError, "byte count"):
                    inputs.build_dataset(tmp)
                with self.assertRaisesRegex(ValueError, "SHA256"):
                    inputs._read_authenticated(tmp, contract.ARCHIVE_PATH, 5, "0" * 64, "test")
                model_parse.assert_not_called()
                receipt_parse.assert_not_called()
                data_parse.assert_not_called()

    def test_both_native_parent_artifacts_authenticate_before_either_parse(self):
        with patch.object(inputs, "_read_authenticated", side_effect=[
                (b"authenticated models seam", {}), ValueError("receipt authentication failed")]) as read, \
             patch.object(inputs, "_parse_models") as model_parse, \
             patch.object(inputs, "_parse_receipt") as receipt_parse:
            with self.assertRaisesRegex(ValueError, "receipt authentication failed"):
                inputs.load_parent("unused")
            self.assertEqual(read.call_count, 2)
            self.assertEqual(read.call_args_list[0].args[1], contract.PARENT_MODELS_PATH)
            self.assertEqual(read.call_args_list[1].args[1], contract.PARENT_RECEIPT_PATH)
            model_parse.assert_not_called()
            receipt_parse.assert_not_called()

    def test_authenticated_reader_returns_same_bytes_and_rejects_link_and_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = b"invented frozen input"
            (root / "source.bin").write_bytes(raw)
            sha = hashlib.sha256(raw).hexdigest()
            got, descriptor = inputs._read_authenticated(root, "source.bin", len(raw), sha, "fixture")
            self.assertEqual(got, raw)
            self.assertEqual(descriptor, dict(path="source.bin", bytes=len(raw), sha256=sha, role="fixture"))
            with self.assertRaises(ValueError):
                inputs._read_authenticated(root, "../source.bin", len(raw), sha, "fixture")
            with patch.object(Path, "is_symlink", return_value=True), self.assertRaises(ValueError):
                inputs._read_authenticated(root, "source.bin", len(raw), sha, "fixture")


if __name__ == "__main__":
    unittest.main()
