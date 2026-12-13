"""Actual bounded fitting and saved replay on the separate invented population."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import torch

from fold_lm.v05 import local_operator_consolidation as models
from fold_lm.v05_benchmarks import c364_factor_graph as graph
from fold_lm.v05_benchmarks import c364_local_operator_contract as contract
from fold_lm.v05_benchmarks import c364_local_operator_evidence as evidence
from fold_lm.v05_benchmarks import c364_local_operator_experiment as science
from fold_lm.v05_benchmarks import c364_operator_data as data

HEAD = "a" * 40


class C364LocalOperatorScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_runtime = (torch.get_num_threads(), torch.are_deterministic_algorithms_enabled(),
                                torch.get_default_dtype())
        torch.set_num_threads(2)
        torch.use_deterministic_algorithms(True)
        torch.set_default_dtype(torch.float32)
        cls.temporary = tempfile.TemporaryDirectory(prefix="c364-science-fixture-")
        cls.root = Path(cls.temporary.name)
        cls.folder = cls.root / "runs" / "invented"
        cls.events, cls.progress = [], []
        original_init, original_forward = models.BoundaryOperator.__init__, models.BoundaryOperator.forward
        original_step, original_backward = torch.optim.Adam.step, torch.autograd.backward
        original_case = science.execute_case
        original_optimizer_init = torch.optim.Adam.__init__
        original_counter = science.time.perf_counter
        clock_offset = [0.0]

        def counter():
            return original_counter() + clock_offset[0]

        def optimizer_init(optimizer, *args, **kwargs):
            started = counter()
            original_optimizer_init(optimizer, *args, **kwargs)
            # Invented time, not a sleep or a performance measurement. It makes
            # missing optimizer acquisition time observable on every platform.
            clock_offset[0] += 1.0
            owner = next(row for row in reversed(cls.events) if row["kind"] == "construct")
            cls.events.append(dict(kind="optimizer", seed=owner["seed"], arm=owner["arm"],
                                   seconds=counter() - started))

        def construct(owner, *args, **kwargs):
            original_init(owner, *args, **kwargs)
            cls.events.append(dict(kind="construct", seed=owner.seed, arm=owner.arm, role=owner.role))

        def forward(owner, inputs):
            cls.events.append(dict(kind="forward", seed=owner.seed, arm=owner.arm, role=owner.role,
                training=owner.training, grad=torch.is_grad_enabled(), device=inputs.device.type,
                dtype=inputs.dtype, inputs=inputs.detach().numpy().copy()))
            return original_forward(owner, inputs)

        def step(optimizer, *args, **kwargs):
            result = original_step(optimizer, *args, **kwargs)
            cls.events.append(dict(kind="step"))
            return result

        def backward(*args, **kwargs):
            result = original_backward(*args, **kwargs)
            cls.events.append(dict(kind="backward"))
            return result

        def case(record, **kwargs):
            cls.events.append(dict(kind="case", seed=kwargs["seed"], arm=kwargs["arm"],
                                   stage=kwargs["stage"], case_id=record["id"]))
            return original_case(record, **kwargs)

        try:
            with patch.object(models.BoundaryOperator, "__init__", construct), \
                 patch.object(models.BoundaryOperator, "forward", forward), \
                 patch.object(torch.optim.Adam, "__init__", optimizer_init), \
                 patch.object(torch.optim.Adam, "step", step), \
                 patch.object(torch.autograd, "backward", backward), \
                 patch.object(science.time, "perf_counter", counter), \
                 patch.object(science, "execute_case", case):
                cls.receipt = science.run_fixture(cls.root, cls.folder, HEAD,
                    emit=lambda key, value: cls.progress.append((key, value)))
            cls.payloads = {name: json.loads((cls.folder / (name + ".json")).read_text())
                            for name in evidence.PAYLOAD_NAMES}
            cls.dataset = data.build_dataset(contract.fixture_configuration())
        except BaseException:
            cls.temporary.cleanup()
            cls.restore_runtime()
            raise

    @classmethod
    def restore_runtime(cls):
        threads, deterministic, dtype = cls.previous_runtime
        torch.set_num_threads(threads)
        torch.use_deterministic_algorithms(deterministic)
        torch.set_default_dtype(dtype)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()
        cls.restore_runtime()

    def test_actual_owners_forwards_backward_and_updates_match_saved_work(self):
        work = self.receipt["work"]
        constructors = [row for row in self.events if row["kind"] == "construct"]
        self.assertEqual([(r["seed"], r["arm"], r["role"]) for r in constructors],
            [(r["seed"], r["arm"], r["role"]) for r in contract.owner_plan(contract.fixture_configuration())])
        forwards = [row for row in self.events if row["kind"] == "forward"]
        self.assertEqual(len(forwards), work["neural_forwards"])
        self.assertEqual(sum(r["training"] for r in forwards), work["training_forwards"])
        self.assertEqual(sum(not r["training"] for r in forwards), work["evaluation_forwards"])
        self.assertEqual(sum(r["kind"] == "backward" for r in self.events), work["backward_calls"])
        self.assertEqual(sum(r["kind"] == "step" for r in self.events), work["optimizer_updates"])
        self.assertTrue(all(r["training"] == r["grad"] and r["device"] == "cpu"
                            and r["dtype"] == torch.float64 for r in forwards))
        self.assertFalse(any(r["training"] and r["role"] == "REPLAY" for r in forwards))
        optimizers = [row for row in self.events if row["kind"] == "optimizer"]
        self.assertEqual(len(optimizers), work["optimizer_constructions"])
        for row in self.payloads["training"]["records"]:
            setup = next(item for item in optimizers if (item["seed"], item["arm"]) == (row["seed"], row["arm"]))
            self.assertGreater(row["training_seconds"], setup["seconds"])
            self.assertGreaterEqual(row["training_seconds"], 1.0)

    def test_every_training_minibatch_comes_from_registered_train_partition(self):
        cfg = contract.fixture_configuration()
        for plan in contract.owner_plan(cfg):
            rows = [r for r in self.events if r["kind"] == "forward" and r["training"]
                    and (r["seed"], r["arm"], r["role"]) == (plan["seed"], plan["arm"], plan["role"])]
            self.assertEqual(len(rows), plan["training_forwards"])
            for step, row in enumerate(rows, 1):
                indices = contract.sample_indices(plan["seed"], step, cfg["train_count"], cfg["batch_size"])
                np.testing.assert_array_equal(row["inputs"], self.dataset["train_x"][indices])

    def test_primary_timing_is_interleaved_after_all_training_and_owner_construction(self):
        first_case = next(index for index, row in enumerate(self.events) if row["kind"] == "case")
        self.assertTrue(all(index < first_case for index, row in enumerate(self.events)
                            if row["kind"] in ("construct", "step", "backward")))
        rows = [r for r in self.events if r["kind"] == "case" and r["stage"] != "REPLAY"]
        arms = ("exact",) + contract.ARMS
        for index, record in enumerate(self.dataset["cases"]):
            group = rows[3 * index:3 * index + 3]
            rotation = index % len(arms)
            self.assertEqual([r["arm"] for r in group], list(arms[rotation:] + arms[:rotation]))
            self.assertEqual([r["case_id"] for r in group], [record["id"]] * len(arms))
        self.assertEqual(len(rows), len(self.dataset["cases"]) * len(arms))

    def test_real_saved_bundle_reconstructs_without_neural_or_training_work(self):
        with patch.object(models.BoundaryOperator, "__init__", side_effect=AssertionError("model forbidden")), \
             patch.object(models.BoundaryOperator, "forward", side_effect=AssertionError("forward forbidden")), \
             patch.object(torch.optim.Adam, "step", side_effect=AssertionError("training forbidden")):
            checked = evidence.verify_fixture_outputs(self.root, self.folder, HEAD)
        self.assertEqual(checked, self.receipt["summary"])
        self.assertTrue(checked["scientific_execution_valid"])
        self.assertTrue(checked["test_fixture"])
        self.assertEqual(checked["status"], "FAIL")
        with self.assertRaisesRegex(ValueError, "native verifier cannot accept fixture"):
            evidence.verify_outputs(self.root, self.folder, HEAD)

    def test_fitted_states_are_changed_frozen_and_identical_after_fresh_restore(self):
        owners = self.payloads["models"]["owners"]
        for row in self.payloads["training"]["records"]:
            self.assertNotEqual(row["initial_state_sha256"], row["final_state_sha256"])
            pair = [owner for owner in owners if (owner["seed"], owner["arm"]) == (row["seed"], row["arm"])]
            self.assertEqual(len(pair), 2)
            self.assertEqual(pair[0]["state"], pair[1]["state"])
            self.assertEqual(pair[0]["state_sha256"], row["final_state_sha256"])
        for owner in owners:
            self.assertEqual(owner["before_evaluation_sha256"], owner["after_evaluation_sha256"])
        final = {(r["seed"], r["arm"], r["case_id"]): r for r in self.payloads["evaluations"]["records"]
                 if r["stage"] == "FINAL"}
        for row in self.payloads["evaluations"]["records"]:
            if row["stage"] == "REPLAY":
                prior = final[row["seed"], row["arm"], row["case_id"]]
                np.testing.assert_allclose(row["outputs"], prior["outputs"], rtol=0, atol=contract.REPLAY_TOLERANCE)

    def test_self_fed_calls_receive_their_own_outputs_and_never_the_scoring_oracle(self):
        record = next(row for row in self.dataset["cases"]
                      if row["motif"] == contract.selected_motif() and row["depth"] == 4)
        original = record["features"].copy()

        class NumericalOwner(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.seed, self.arm, self.motif = 910364, "dedicated", record["motif"]
                self.inputs = []

            def forward(self, inputs):
                self.inputs.append(inputs.detach().numpy().copy())
                return inputs[:, graph.INCOMING_SLICE] + torch.arange(8, dtype=torch.float64) / 10

        owner = NumericalOwner().eval()
        with torch.no_grad(), patch.object(graph, "exact_log_boundary", side_effect=AssertionError("oracle leak")):
            result = science.execute_case(record, seed=owner.seed, arm=owner.arm, stage="FINAL", owner=owner)
        self.assertEqual(result["neural_calls"], record["depth"])
        self.assertEqual(result["exact_calls"], 0)
        for step in range(1, record["depth"]):
            expected = graph.permute_boundary_table(np.array(result["outputs"][step - 1:step]),
                                                     record["permutations"][step - 1])
            np.testing.assert_array_equal(owner.inputs[step][:, graph.INCOMING_SLICE], expected)
        np.testing.assert_array_equal(record["features"], original)
        self.assertEqual(data.finalize(np.array(result["outputs"][-1]), record["outer"])["log_z"], result["log_z"])

    def test_loss_tensor_matches_independent_numeric_loss_and_has_finite_gradients(self):
        target, outer = self.dataset["dev_y"], self.dataset["dev_outer"]
        prediction = torch.tensor(target + np.arange(8)[None, :] / 20, requires_grad=True)
        loss = science.loss_tensor(prediction, torch.from_numpy(target), torch.from_numpy(outer))
        self.assertAlmostEqual(float(loss.detach()), evidence.dev_loss(prediction.detach().numpy(), target, outer), places=13)
        loss.backward()
        self.assertTrue(torch.isfinite(prediction.grad).all())
        self.assertGreater(float(prediction.grad.abs().sum()), 0)

    def test_completed_attempt_is_preserved_without_automatic_retry(self):
        before = {path.name: path.read_bytes() for path in self.folder.iterdir()}
        with self.assertRaisesRegex(ValueError, "exclusive fresh output"):
            science.run_fixture(self.root, self.folder, HEAD)
        self.assertEqual(before, {path.name: path.read_bytes() for path in self.folder.iterdir()})
        self.assertEqual(set(before), set(contract.science_file_names()) | {"receipt.json"})
        self.assertTrue(any(key == "c364_science_elapsed_seconds" for key, _ in self.progress))

    def test_native_entry_and_runtime_fail_before_any_dataset_or_model_work(self):
        with patch.object(science.sys, "platform", "linux"), \
             patch.object(data, "build_dataset", side_effect=AssertionError("native population forbidden")):
            with self.assertRaisesRegex(ValueError, "Windows only"):
                science.run(self.root, self.root / "runs" / "native", HEAD)
        with patch.object(torch, "are_deterministic_algorithms_enabled", return_value=False), \
             patch.object(data, "build_dataset", side_effect=AssertionError("data forbidden")):
            with self.assertRaisesRegex(ValueError, "qualified deterministic"):
                science.run_fixture(self.root, self.root / "runs" / "wrong-runtime", HEAD)
        self.assertFalse((self.root / "runs" / "native").exists())
        self.assertFalse((self.root / "runs" / "wrong-runtime").exists())


if __name__ == "__main__":
    unittest.main()
