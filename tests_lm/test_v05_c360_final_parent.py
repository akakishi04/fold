"""Invented C360 FINAL loader fixtures; no parent read, model or training."""
import copy
import hashlib
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fold_lm.v05_benchmarks import c360_core_evidence as evidence
from fold_lm.v05_benchmarks import c360_final_parent as loader


def fixture():
    common = sorted(evidence.parameter_shapes("gru64"))
    rows = []
    for seed in evidence.SEEDS:
        for arm in evidence.ARMS:
            initial = {name: {"shape": list(shape), "dtype": "float64",
                              "values": [0.0] * math.prod(shape)}
                       for name, shape in evidence.parameter_shapes(arm).items()}
            final = copy.deepcopy(initial)
            final["decoder.bias"]["values"][0] = float(seed) / 1000000.0
            rows.append(dict(seed=seed, arm=arm, initial=initial, final=final))
    pairing = [dict(seed=seed, common_names=common, equal=True, independent_storage=True)
               for seed in evidence.SEEDS]
    return dict(schema="fold-c360-models-v1", owners=rows, initial_pairing=pairing)


class C360FinalParentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = fixture()
        cls.raw = evidence.canonical_bytes(cls.doc)

    def test_fixed_parent_identity(self):
        self.assertEqual(loader.PARENT_MODELS_BYTES, 29765470)
        self.assertEqual(loader.PARENT_MODELS_SHA256,
                         "f8ffc3d581dff816ea237a7ba49603b827d1ffeb0ab9d96d1153092254870a94")
        self.assertEqual(loader.PARENT_EXECUTION_HEAD, "5b8c7dc9f8aa53e3dabfd86b0c2e53d53e892e1a")
        self.assertEqual(loader.PARENT_PUBLICATION_HEAD, "93d333981392096de44eab7ae79cdcc75dcf5535")
        self.assertEqual(loader.PARENT_ACCEPTANCE_HEAD, "0aaa39e65e267ba0f3a46e04cd8b5423f6077cf3")

    def test_complete_ordered_final_only_and_no_mutable_alias(self):
        owners = loader._parse_models(self.raw)
        self.assertEqual([(x.seed, x.arm) for x in owners],
                         [(s, a) for s in evidence.SEEDS for a in evidence.ARMS])
        for item, row in zip(owners, self.doc["owners"]):
            self.assertEqual(item.state_record(), row["final"])
            self.assertNotEqual(item.state_record(), row["initial"])
            self.assertEqual(item.state_sha256, evidence.digest(row["final"]))
            self.assertEqual(hashlib.sha256(item.state_json).hexdigest(), item.state_sha256)
        record = owners[0].state_record()
        record["decoder.bias"]["values"][0] = 100.0
        self.assertEqual(owners[0].state_record(), self.doc["owners"][0]["final"])

    def test_wrong_identity_and_missing_owner_rejected(self):
        for mode in ("wrong_seed", "wrong_arm", "missing", "duplicate"):
            with self.subTest(mode=mode):
                doc = dict(self.doc)
                rows = list(doc["owners"])
                if mode == "wrong_seed":
                    rows[0] = dict(rows[0], seed=360002)
                elif mode == "wrong_arm":
                    rows[0] = dict(rows[0], arm="core64")
                elif mode == "missing":
                    rows.pop()
                else:
                    rows[0] = rows[1]
                doc["owners"] = rows
                with self.assertRaises(ValueError):
                    loader._parse_models(evidence.canonical_bytes(doc))

    def test_bad_state_shape_dtype_values_and_initial_selection(self):
        for mode in ("shape", "dtype", "short", "bool", "initial"):
            with self.subTest(mode=mode):
                doc = dict(self.doc)
                doc["owners"] = list(doc["owners"])
                row = copy.deepcopy(doc["owners"][0])
                doc["owners"][0] = row
                field = row["final"]["decoder.bias"]
                if mode == "shape":
                    field["shape"] = [1, 259]
                elif mode == "dtype":
                    field["dtype"] = "float32"
                elif mode == "short":
                    field["values"].pop()
                elif mode == "bool":
                    field["values"][0] = True
                else:
                    row["final"] = row["initial"]
                with self.assertRaises(ValueError):
                    loader._parse_models(evidence.canonical_bytes(doc))

    def test_padding_and_eos_mutation_rejected(self):
        for token in (loader.PAD, loader.EOS):
            with self.subTest(token=token):
                doc = dict(self.doc)
                doc["owners"] = list(doc["owners"])
                row = copy.deepcopy(doc["owners"][0])
                doc["owners"][0] = row
                width = row["final"]["embedding.weight"]["shape"][1]
                row["final"]["embedding.weight"]["values"][token * width] = 0.125
                with self.assertRaises(ValueError):
                    loader._parse_models(evidence.canonical_bytes(doc))

    def test_duplicate_json_keys_and_nonfinite_constants_rejected(self):
        for raw in (b'{"schema":"a","schema":"b"}', b'{"value":NaN}',
                    b'{"value":Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                loader._parse_models(raw)

    def test_missing_wrong_size_and_wrong_hash_stop_before_parse(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / loader.PARENT_MODELS_PATH
            path.parent.mkdir(parents=True)
            with patch.object(loader, "_parse_models") as parse:
                with self.assertRaisesRegex(ValueError, "file required"):
                    loader.load_c360_final_states(tmp)
                path.write_bytes(b"wrong")
                with self.assertRaisesRegex(ValueError, "byte count"):
                    loader.load_c360_final_states(tmp)
                # A tiny invented input exercises the hash branch; the native
                # size/hash literals are never changed outside this fixture.
                with patch.object(loader, "PARENT_MODELS_BYTES", 5):
                    with self.assertRaisesRegex(ValueError, "SHA256"):
                        loader.load_c360_final_states(tmp)
                parse.assert_not_called()

    def test_authenticated_bytes_are_the_bytes_given_to_parser(self):
        # Exercise the I/O seam on invented bytes only, not the real artifact.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / loader.PARENT_MODELS_PATH
            path.parent.mkdir(parents=True)
            path.write_bytes(b"fixture")
            with patch.object(loader, "PARENT_MODELS_BYTES", 7), \
                 patch.object(loader, "PARENT_MODELS_SHA256", hashlib.sha256(b"fixture").hexdigest()), \
                 patch.object(loader, "_parse_models", return_value=()) as parse:
                self.assertEqual(loader.load_c360_final_states(tmp), ())
                parse.assert_called_once_with(b"fixture")


if __name__ == "__main__":
    unittest.main()
