"""C362 producer integration on invented bytes, never on the registered corpus."""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import torch

from fold_lm.v05 import causal_byte_shared_basis as model_api
from fold_lm.v05_benchmarks import c362_shared_basis_contract as contract
from fold_lm.v05_benchmarks import c362_shared_basis_evidence as evidence
from fold_lm.v05_benchmarks import model_c362_causal_byte_shared_basis as producer


def fixture_configuration():
    return asdict(model_api.SharedBasisConfig(width=8, window=8, batch_size=2,
        steps=4, mid_step=2, rank=2, fixture=True))


class ForbiddenTestDocuments:
    def __iter__(self):
        raise AssertionError("TEST must have no neural or selection use")

    def __getitem__(self, _):
        raise AssertionError("TEST must have no neural or selection use")


def invented_prepared():
    documents = {}
    samples = {"TRAIN": ("ab cab ab cab", "xy yx xy yx", "abab abba"),
               "TRAIN_PROBE": ("ab cab", "xy yx"), "DEV": ("uv wuv", "zz yy")}
    for split, texts in samples.items():
        documents[split] = [dict(id=f"invented/{split}/{index}", text=text,
            utf8_bytes=len(text.encode("utf-8")), sha256=hashlib.sha256(text.encode("utf-8")).hexdigest())
            for index, text in enumerate(texts)]
    documents["TEST"] = ForbiddenTestDocuments()
    return dict(manifest=dict(test_fixture=True, source="invented C362 software fixture"),
                documents=documents)


class SharedBasisScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.threads = torch.get_num_threads()
        cls.dtype = torch.get_default_dtype()
        cls.deterministic = torch.are_deterministic_algorithms_enabled()
        torch.set_num_threads(2)
        torch.set_default_dtype(torch.float32)
        torch.use_deterministic_algorithms(True)
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.folder = cls.root / "runs" / "invented" / "science"
        cls.head = "4" * 40
        cls.config = fixture_configuration()
        cls.prepared = invented_prepared()
        cls.observed = []
        original = model_api.CausalByteSharedBasis.forward

        def observe(owner, *args, **kwargs):
            cls.observed.append(dict(seed=owner.seed, arm=owner.arm, training=owner.training,
                mode=owner.core.execution_mode if owner.arm == "shared" else "dense"))
            return original(owner, *args, **kwargs)

        with mock.patch.object(model_api.CausalByteSharedBasis, "forward", observe):
            cls.receipt = producer.run_fixture(cls.root, cls.folder, cls.head, cls.prepared, cls.config)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()
        torch.use_deterministic_algorithms(cls.deterministic)
        torch.set_default_dtype(cls.dtype)
        torch.set_num_threads(cls.threads)

    def read(self, name):
        return json.loads((self.folder / name).read_bytes())

    def test_full_saved_bundle_reconstructs_identically_without_fitting(self):
        with mock.patch.object(model_api.CausalByteSharedBasis, "__init__",
                               side_effect=AssertionError("saved verifier constructed a model")):
            summary = evidence.verify_fixture_outputs(self.root, self.folder, self.head,
                                                       self.prepared, self.config)
        self.assertEqual(summary, self.receipt["summary"])
        self.assertEqual(summary, self.read("summary.json"))
        self.assertEqual(contract.digest(summary), self.receipt["summary_sha256"])
        self.assertEqual(self.read("receipt.json"), self.receipt)

    def test_all_three_seeds_and_both_arms_complete_the_registered_fixture_budget(self):
        rows = self.read("fits.json")["records"]
        self.assertEqual([(r["seed"], r["arm"]) for r in rows],
                         [(s, a) for s in contract.SEEDS for a in contract.fit_order(s)])
        for row in rows:
            self.assertEqual(row["completed_step"], self.config["steps"])
            self.assertEqual(len(row["history"]["losses"]), self.config["steps"])
            self.assertEqual(row["measured_work"]["optimizer_steps"], self.config["steps"])
            self.assertTrue(all(s["step"] == self.config["steps"] for s in row["optimizer"]["states"].values()))
        work = self.receipt["work"]
        self.assertEqual(work["model_constructions"], 12)
        self.assertEqual(work["optimizer_constructions"], 6)
        self.assertEqual(work["training_forwards"], 6 * self.config["steps"])
        self.assertEqual(work["backward_calls"], work["optimizer_updates"])
        self.assertEqual(work["neural_forwards"], len(self.observed))
        self.assertEqual(work["core_calls"], len(self.observed) * 2)

    def test_native_test_split_is_not_selected_and_gemm_is_evaluation_only(self):
        dataset = self.read("dataset.json")
        self.assertEqual(set(dataset["evaluations"]), {"TRAIN_PROBE", "DEV"})
        self.assertIs(dataset["test_neural_use"], False)
        self.assertIs(dataset["dev_exposed"], True)
        self.assertIs(dataset["test_fixture"], True)
        self.assertEqual(dataset["prepared_inputs"], [])
        self.assertEqual(self.receipt["work"]["test_neural_evaluations"], 0)
        gemm = [row for row in self.observed if row["mode"] == "gemm_native"]
        self.assertTrue(gemm)
        self.assertTrue(all(row["arm"] == "shared" and row["training"] is False for row in gemm))
        self.assertTrue(all(row["mode"] == "materialized" for row in self.observed
                            if row["training"] and row["arm"] == "shared"))

    def test_midpoint_reload_is_bound_to_exact_saved_source_data_and_optimizer(self):
        for fit in self.read("fits.json")["records"]:
            checkpoint = json.loads((self.root / fit["checkpoint"]["path"]).read_bytes())
            self.assertEqual(checkpoint["completed_step"], self.config["mid_step"])
            self.assertEqual(checkpoint["identities"], dict(invocation_head=self.head,
                specification_sha256=contract.digest(contract.specification()),
                dataset_binding=self.receipt["dataset_binding"]))
            for field in ("model", "optimizer", "rng"):
                self.assertEqual(fit["reload"][field + "_before_sha256"],
                                 fit["reload"][field + "_after_sha256"])
            self.assertEqual(checkpoint["history"]["losses"],
                             fit["history"]["losses"][:self.config["mid_step"]])

    def test_every_initial_final_replay_and_gemm_output_is_saved_with_full_classes(self):
        rows = self.read("evaluations.json")["records"]
        self.assertEqual(len(rows), 42)
        expected = {(seed, arm, stage, split) for seed in contract.SEEDS for arm in contract.ARMS
                    for stage in ("INITIAL", "FINAL", "REPLAY") for split in contract.SPLITS}
        expected.update((seed, "shared", "GEMM_NATIVE", split)
                        for seed in contract.SEEDS for split in contract.SPLITS)
        self.assertEqual({tuple(r[k] for k in ("seed", "arm", "stage", "split")) for r in rows}, expected)
        for row in rows:
            self.assertEqual(row["columns"], 259)
            self.assertEqual(row["dtype"], "<f8")
            self.assertEqual(row["logits"]["bytes"], row["rows"] * 259 * 8)

    def test_payload_and_receipt_closure_has_no_unlisted_science_files(self):
        payload = self.read("artifact-manifest.json")["files"]
        self.assertEqual(len(payload), 54)
        self.assertEqual(len(self.receipt["files"]), 56)
        expected = {row["path"] for row in self.receipt["files"]}
        expected.add((self.folder / "receipt.json").relative_to(self.root).as_posix())
        actual = {p.relative_to(self.root).as_posix() for p in self.folder.rglob("*") if p.is_file()}
        self.assertEqual(actual, expected)
        for row in self.receipt["files"]:
            raw = (self.root / row["path"]).read_bytes()
            self.assertEqual(len(raw), row["bytes"])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), row["sha256"])

    def test_fixture_cannot_enter_native_verification_or_native_configuration(self):
        with self.assertRaises(ValueError):
            evidence.verify_outputs(self.root, self.folder, self.head)
        with self.assertRaises(ValueError):
            producer.run_fixture(self.root, self.root / "native-mislabel", self.head,
                                 self.prepared, contract.native_configuration())
        self.assertFalse((self.root / "native-mislabel").exists())

    def test_completed_attempt_is_preserved_and_never_retried(self):
        before = (self.folder / "receipt.json").read_bytes()
        with mock.patch.object(model_api.CausalByteSharedBasis, "__init__",
                               side_effect=AssertionError("second attempt constructed a model")):
            with self.assertRaises(ValueError):
                producer.run_fixture(self.root, self.folder, self.head, self.prepared, self.config)
        self.assertEqual(before, (self.folder / "receipt.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
