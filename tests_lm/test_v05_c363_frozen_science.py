"""C363 producer integration on invented parents and bytes only."""
from __future__ import annotations

from contextlib import ExitStack
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import torch

from fold_lm.v05 import causal_byte_shared_basis as model_api
from fold_lm.v05_benchmarks import c363_frozen_contract as contract
from fold_lm.v05_benchmarks import c363_frozen_evidence as evidence
from fold_lm.v05_benchmarks import c363_frozen_inputs as inputs
from fold_lm.v05_benchmarks import model_c363_frozen_shared_basis_test as producer
from tests_lm.test_v05_c363_frozen_inputs import configuration, fixture_documents, fixture_models


class FrozenScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.threads = torch.get_num_threads()
        cls.dtype = torch.get_default_dtype()
        cls.deterministic = torch.are_deterministic_algorithms_enabled()
        torch.set_num_threads(2)
        torch.set_default_dtype(torch.float32)
        torch.use_deterministic_algorithms(True)
        cls.temp = tempfile.TemporaryDirectory(prefix="c363-science-")
        cls.root = Path(cls.temp.name)
        cls.folder = cls.root / "runs" / "invented" / "science"
        cls.head = "b" * 40
        cls.config, cls.documents = configuration(), fixture_documents()
        cls.models = fixture_models(cls.config)
        cls.parent_before = contract.canonical_bytes(cls.models)
        cls.observed, cls.events, cls.model_owners = [], [], []
        original_init = model_api.CausalByteSharedBasis.__init__
        original_restore = model_api.restore_state
        original_forward = model_api.CausalByteSharedBasis.forward

        def construct(owner, seed, arm, config=None):
            original_init(owner, seed, arm, config)
            cls.model_owners.append(owner)
            cls.events.append(("construct", len(cls.model_owners) - 1, seed, arm))

        def restore(owner, state):
            index = next(i for i, item in enumerate(cls.model_owners) if item is owner)
            cls.events.append(("restore", index, owner.seed, owner.arm))
            return original_restore(owner, state)

        def forward(owner, *args, **kwargs):
            index = next(i for i, item in enumerate(cls.model_owners) if item is owner)
            cls.events.append(("forward", index, owner.seed, owner.arm))
            cls.observed.append(dict(index=index, seed=owner.seed, arm=owner.arm,
                training=owner.training, grad_enabled=torch.is_grad_enabled(),
                mode=owner.core.execution_mode if owner.arm == "shared" else "dense",
                device=next(owner.parameters()).device.type, dtype=next(owner.parameters()).dtype))
            return original_forward(owner, *args, **kwargs)

        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(model_api.CausalByteSharedBasis, "__init__", construct))
            stack.enter_context(mock.patch.object(model_api, "restore_state", restore))
            stack.enter_context(mock.patch.object(model_api.CausalByteSharedBasis, "forward", forward))
            for target, name in ((model_api, "TrainingSession"), (torch.optim.Optimizer, "__init__"),
                                 (torch.Tensor, "backward"), (torch.autograd, "backward"),
                                 (torch, "save"), (torch, "load"),
                                 (model_api.SharedBasisFixedRoutingCore, "set_execution_mode")):
                stack.enter_context(mock.patch.object(target, name,
                    side_effect=AssertionError("forbidden frozen operation: " + name)))
            cls.receipt = producer.run_fixture(cls.root, cls.folder, cls.head,
                cls.documents, cls.models, cls.config)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()
        torch.use_deterministic_algorithms(cls.deterministic)
        torch.set_default_dtype(cls.dtype)
        torch.set_num_threads(cls.threads)

    def read(self, name):
        return json.loads((self.folder / name).read_bytes())

    def test_closed_bundle_reconstructs_without_constructing_or_forwarding(self):
        with mock.patch.object(model_api.CausalByteSharedBasis, "__init__",
                               side_effect=AssertionError("saved verifier constructed a model")), \
             mock.patch.object(model_api.CausalByteSharedBasis, "forward",
                               side_effect=AssertionError("saved verifier forwarded a model")):
            summary = evidence.verify_fixture_outputs(self.root, self.folder, self.head,
                self.documents, self.models, self.config)
        self.assertEqual(summary, self.receipt["summary"])
        self.assertEqual(summary, self.read("summary.json"))
        self.assertEqual(contract.digest(summary), self.receipt["summary_sha256"])
        self.assertEqual(self.read("receipt.json"), self.receipt)
        self.assertTrue(summary["scientific_execution_valid"])

    def test_actual_call_order_is_twelve_fresh_final_restores_primary_then_replay(self):
        dataset = inputs.build_dataset(self.root, fixture_documents=self.documents, configuration=self.config)
        batches = dataset["record"]["counts"]["batches"]
        expected_owners = [(seed, arm, stage) for stage in contract.STAGES
                           for seed in contract.SEEDS for arm in contract.ARMS]
        owners = self.read("owners.json")["records"]
        self.assertEqual([(row["seed"], row["arm"], row["stage"]) for row in owners], expected_owners)
        events = []
        for index, (seed, arm, _) in enumerate(expected_owners):
            events.extend([("construct", index, seed, arm), ("restore", index, seed, arm)])
            events.extend([("forward", index, seed, arm)] * batches)
        self.assertEqual(self.events, events)
        self.assertEqual(len({id(owner) for owner in self.model_owners}), 12)
        pointers = [p.data_ptr() for owner in self.model_owners for p in owner.parameters()]
        self.assertEqual(len(set(pointers)), len(pointers))

    def test_saved_final_states_are_exact_and_unchanged_in_all_twelve_owners(self):
        final = {(row["seed"], row["arm"]): row["state_sha256"]
                 for row in self.models["records"] if row["stage"] == "FINAL"}
        initial = {(row["seed"], row["arm"]): row["state_sha256"]
                   for row in self.models["records"] if row["stage"] == "INITIAL"}
        for row, owner in zip(self.read("owners.json")["records"], self.model_owners):
            key = row["seed"], row["arm"]
            self.assertNotEqual(final[key], initial[key])
            for field in ("parent_state_sha256", "restored_state_sha256", "after_state_sha256"):
                self.assertEqual(row[field], final[key])
            self.assertEqual(contract.digest(model_api.state_record(owner)), final[key])
        self.assertEqual(self.parent_before, contract.canonical_bytes(self.models))

    def test_every_forward_is_inference_only_cpu_double_materialized(self):
        self.assertTrue(self.observed)
        for row in self.observed:
            self.assertIs(row["training"], False)
            self.assertIs(row["grad_enabled"], False)
            self.assertEqual(row["dtype"], torch.float64)
            self.assertEqual(row["device"], "cpu")
            self.assertEqual(row["mode"], "materialized" if row["arm"] == "shared" else "dense")
        work = self.receipt["work"]
        self.assertEqual(work["model_constructions"], 12)
        self.assertEqual(work["parent_model_restores"], 12)
        self.assertEqual(work["unique_parent_models"], 6)
        self.assertEqual(work["evaluation_forwards"], len(self.observed))
        self.assertEqual(work["neural_forwards"], len(self.observed))
        self.assertEqual(work["core_calls"], len(self.observed) * 2)
        for field in ("optimizer_constructions", "backward_calls", "optimizer_updates",
                      "training_forwards", "memory_sessions_executed"):
            self.assertEqual(work[field], 0)

    def test_all_test_targets_and_classes_are_written_and_fresh_replay_is_exact(self):
        dataset = self.read("dataset.json")
        rows = self.read("evaluations.json")["records"]
        expected = [(seed, arm, stage, "TEST") for stage in contract.STAGES
                    for seed in contract.SEEDS for arm in contract.ARMS]
        self.assertEqual([tuple(row[key] for key in ("seed", "arm", "stage", "split"))
                          for row in rows], expected)
        indexed = {(row["seed"], row["arm"], row["stage"]): row for row in rows}
        for row in rows:
            self.assertEqual(row["columns"], 259)
            self.assertEqual(row["dtype"], "<f8")
            self.assertEqual(row["rows"], dataset["counts"]["targets"])
            self.assertEqual(row["logits"]["bytes"], row["rows"] * 259 * 8)
            self.assertEqual(row["labels_sha256"], dataset["labels_sha256"])
            self.assertEqual(row["windows_sha256"], dataset["windows_sha256"])
        for seed in contract.SEEDS:
            for arm in contract.ARMS:
                self.assertEqual(indexed[seed, arm, "PRIMARY"]["logits"]["sha256"],
                                 indexed[seed, arm, "REPLAY"]["logits"]["sha256"])
        for comparison in self.receipt["summary"]["comparisons"]:
            self.assertEqual(comparison["max_abs_error"], 0.0)
            self.assertEqual(comparison["argmax_flips"], 0)

    def test_actual_payloads_receipt_and_resource_account_are_complete(self):
        payloads = self.read("artifact-manifest.json")["files"]
        self.assertEqual(len(payloads), 17)
        self.assertEqual(len(self.receipt["files"]), 19)
        expected = {row["path"] for row in self.receipt["files"]}
        expected.add((self.folder / "receipt.json").relative_to(self.root).as_posix())
        actual = {p.relative_to(self.root).as_posix() for p in self.folder.rglob("*") if p.is_file()}
        self.assertEqual(actual, expected)
        self.assertEqual(len(actual), 20)
        for row in self.receipt["files"]:
            self.assertEqual(set(row), {"path", "bytes", "sha256", "role"})
            raw = (self.root / row["path"]).read_bytes()
            self.assertEqual(len(raw), row["bytes"])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), row["sha256"])
            if row["path"].endswith(".json"):
                self.assertEqual(contract.canonical_bytes(json.loads(raw)), raw)
        resources = self.read("work.json")["resources"]
        owners = self.read("owners.json")["records"]
        self.assertEqual(resources["owner_construction_seconds"], sum(r["construction_seconds"] for r in owners))
        self.assertEqual(resources["restore_seconds"], sum(r["restore_seconds"] for r in owners))
        self.assertGreater(resources["peak_rss_bytes"], 0)
        self.assertGreaterEqual(self.receipt["science_seconds"], resources["science_seconds"])
        self.assertEqual(resources["raw_logit_bytes"], sum(r["bytes"] for r in payloads if r["role"] == "logits"))

    def test_scientific_gate_miss_still_saves_complete_valid_negative(self):
        models = copy.deepcopy(self.models)
        for row in models["records"]:
            if row["arm"] == "shared" and row["stage"] == "FINAL":
                row["state"]["decoder.bias"]["values"][contract.PAD] = 100.0
                row["state_sha256"] = contract.digest(row["state"])
        folder = self.root / "runs" / "invented-negative" / "science"
        receipt = producer.run_fixture(self.root, folder, self.head,
            self.documents, models, self.config)
        self.assertEqual(receipt["summary"]["status"], "FAIL")
        self.assertIs(receipt["summary"]["scientific_execution_valid"], True)
        self.assertEqual(receipt["summary"], evidence.verify_fixture_outputs(
            self.root, folder, self.head, self.documents, models, self.config))
        self.assertTrue((folder / "receipt.json").is_file())

    def test_native_fixture_boundary_and_missing_parent_fail_before_model_construction(self):
        with mock.patch.object(model_api.CausalByteSharedBasis, "__init__",
                               side_effect=AssertionError("invalid input constructed a model")):
            with self.assertRaises(ValueError):
                producer.run_fixture(self.root, self.root / "native-mislabel", self.head,
                    self.documents, self.models, contract.native_configuration())
            with self.assertRaises(ValueError):
                producer.run(self.root, self.root / "native-missing-input", self.head)
            malformed = copy.deepcopy(self.models)
            malformed["records"].pop()
            with self.assertRaises(ValueError):
                producer.run_fixture(self.root, self.root / "malformed-parent", self.head,
                    self.documents, malformed, self.config)
        self.assertFalse((self.root / "native-mislabel").exists())
        self.assertFalse((self.root / "native-missing-input").exists())
        self.assertFalse((self.root / "malformed-parent").exists())
        with self.assertRaises(ValueError):
            evidence.verify_outputs(self.root, self.folder, self.head)

    def test_completed_and_interrupted_attempts_are_preserved_without_retry(self):
        before = (self.folder / "receipt.json").read_bytes()
        with mock.patch.object(model_api.CausalByteSharedBasis, "__init__",
                               side_effect=AssertionError("repeat attempt constructed a model")):
            with self.assertRaises(ValueError):
                producer.run_fixture(self.root, self.folder, self.head,
                    self.documents, self.models, self.config)
        self.assertEqual(before, (self.folder / "receipt.json").read_bytes())
        interrupted = self.root / "runs" / "interrupted" / "science"
        with mock.patch.object(producer, "_export_logits", side_effect=RuntimeError("invented interruption")):
            with self.assertRaisesRegex(RuntimeError, "invented interruption"):
                producer.run_fixture(self.root, interrupted, self.head,
                    self.documents, self.models, self.config)
        parents_before = (interrupted / "parents.json").read_bytes()
        with self.assertRaises(ValueError):
            producer.run_fixture(self.root, interrupted, self.head,
                self.documents, self.models, self.config)
        self.assertEqual(parents_before, (interrupted / "parents.json").read_bytes())
        self.assertFalse((interrupted / "receipt.json").exists())

    def test_owner_cannot_enter_without_qualified_deterministic_runtime(self):
        folder = self.root / "bad-runtime"
        with mock.patch.object(torch, "are_deterministic_algorithms_enabled", return_value=False), \
             mock.patch.object(model_api.CausalByteSharedBasis, "__init__",
                               side_effect=AssertionError("unqualified runtime constructed a model")):
            with self.assertRaises(ValueError):
                producer.run_fixture(self.root, folder, self.head,
                    self.documents, self.models, self.config)
        self.assertFalse(folder.exists())


if __name__ == "__main__":
    unittest.main()
