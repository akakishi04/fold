"""Saved-evidence software checks using fabricated, explicitly tagged fixtures.

Predictions here are constructed numerically to test auditing arithmetic.
They are not claimed to come from fitted models or to be scientific results.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import numpy as np

from fold_lm.v05_benchmarks import c364_factor_graph as core
from fold_lm.v05_benchmarks import c364_local_operator_contract as contract
from fold_lm.v05_benchmarks import c364_local_operator_evidence as evidence
from fold_lm.v05_benchmarks import c364_operator_data as data


HEAD = "a" * 40


def fixture_payloads(dataset):
    cfg = dataset["configuration"]

    def envelope(name, **fields):
        return dict(schema=evidence.ENVELOPE_SCHEMAS[name], configuration=cfg,
                    invocation_head=HEAD, specification_sha256=contract.digest(contract.specification()),
                    dataset_binding=dataset["binding"], **fields)

    owners = []
    for planned in contract.owner_plan(cfg):
        state = {name: dict(shape=shape, dtype="float64", values=[0.0] * int(np.prod(shape)))
                 for name, shape in evidence._parameter_shapes(planned["arm"]).items()}
        state_hash = contract.digest(state)
        owners.append(dict(seed=planned["seed"], arm=planned["arm"], motif=planned["motif"],
            role=planned["role"], parameters=contract.PARAMETERS, state=state,
            state_sha256=state_hash, before_evaluation_sha256=state_hash,
            after_evaluation_sha256=state_hash, construction_seconds=.001,
            load_seconds=.001 if planned["role"] == "REPLAY" else 0.0, state_capture_seconds=.001))
    training = []
    for owner in owners:
        if owner["role"] != "TRAINED":
            continue
        initial, final = dataset["dev_y"] + .25, dataset["dev_y"] + .01
        schedule = [contract.sample_indices(owner["seed"], step, cfg["train_count"], cfg["batch_size"])
                    for step in range(1, cfg["steps"] + 1)]
        training.append(dict(seed=owner["seed"], arm=owner["arm"], motif=owner["motif"],
            initial_state_sha256="0" * 64, final_state_sha256=owner["state_sha256"],
            initial_dev_outputs=initial.tolist(), final_dev_outputs=final.tolist(),
            initial_dev_loss=evidence.dev_loss(initial, dataset["dev_y"], dataset["dev_outer"]),
            final_dev_loss=evidence.dev_loss(final, dataset["dev_y"], dataset["dev_outer"]),
            losses=[.1] * cfg["steps"], batch_schedule_sha256=contract.digest(schedule),
            updates=cfg["steps"], training_seconds=.01, initial_dev_seconds=.001, final_dev_seconds=.001))
    evaluations = []
    for seed in cfg["seeds"]:
        for arm, stage in (("exact", "REFERENCE"), ("tied", "FINAL"), ("dedicated", "FINAL"),
                           ("tied", "REPLAY"), ("dedicated", "REPLAY")):
            for case in dataset["cases"]:
                outputs = []
                neural = arm != "exact" and case["motif"] == dataset["selected_motif"]
                for step in range(case["depth"]):
                    features = case["features"][step:step + 1].copy()
                    if step:
                        features[:, core.INCOMING_SLICE] = core.permute_boundary_table(
                            np.asarray(outputs[-1:]), case["permutations"][step - 1])
                    result = core.exact_log_boundary(case["motif"], features)[0]
                    outputs.append(result + (.01 if neural else 0.0))
                final = data.finalize(outputs[-1], case["outer"])
                evaluations.append(dict(seed=seed, arm=arm, stage=stage, case_id=case["id"],
                    outputs=np.asarray(outputs).tolist(), **final,
                    wall_seconds={"exact": .003, "tied": .001, "dedicated": .0001}[arm],
                    cpu_seconds=.0001, neural_calls=case["depth"] if neural else 0,
                    exact_calls=0 if neural else case["depth"]))
    return dict(dataset=dataset["record"], models=envelope("models", owners=owners),
        training=envelope("training", records=training), evaluations=envelope("evaluations", records=evaluations),
        resources=envelope("resources", preparation=dict(discovery=.002, train_teacher_and_data=.001,
            dev_teacher_and_data=.001, case_generation=.001, total=.006),
            validation_seconds=.001, process_peak_rss_bytes=4 * 1024 * 1024,
            rss_source="invented fixture measurement", producer_seconds=1.0, gpu_execution=False))


def save_fixture(root, folder, payloads, dataset):
    folder.mkdir(parents=True, exist_ok=True)
    for name, payload in payloads.items():
        (folder / (name + ".json")).write_bytes(contract.canonical_bytes(payload))
    summary = evidence.analyze_payloads(payloads, dataset, HEAD)

    def descriptor(name):
        path = folder / name
        raw = path.read_bytes()
        return dict(path=path.relative_to(root).as_posix(), bytes=len(raw),
                    sha256=hashlib.sha256(raw).hexdigest(), role=path.stem)

    manifest = dict(schema=evidence.MANIFEST_SCHEMA, invocation_head=HEAD,
        specification_sha256=summary["specification_sha256"], test_fixture=True,
        files=[descriptor(name + ".json") for name in evidence.PAYLOAD_NAMES])
    (folder / "artifact-manifest.json").write_bytes(contract.canonical_bytes(manifest))
    (folder / "summary.json").write_bytes(contract.canonical_bytes(summary))
    receipt = dict(schema=evidence.RECEIPT_SCHEMA, experiment_id=contract.EXPERIMENT_ID,
        revision=contract.REVISION, invocation_head=HEAD,
        specification_sha256=summary["specification_sha256"], dataset_binding=dataset["binding"],
        summary=summary, summary_sha256=contract.digest(summary),
        files=[descriptor(name) for name in contract.science_file_names()],
        work=contract.expected_work(dataset["configuration"]), science_seconds=1.0)
    (folder / "receipt.json").write_bytes(contract.canonical_bytes(receipt))
    return summary


class C364LocalOperatorEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset = data.build_dataset(contract.fixture_configuration())
        cls.payloads = fixture_payloads(cls.dataset)

    def analyze(self, payloads=None):
        return evidence.analyze_payloads(self.payloads if payloads is None else payloads, self.dataset, HEAD)

    def test_saved_numeric_fixture_recomputes_every_registered_stratum_and_work_count(self):
        summary = self.analyze()
        self.assertEqual(summary["status"], "PASS")
        self.assertTrue(summary["test_fixture"])
        self.assertTrue(summary["scientific_execution_valid"])
        self.assertEqual(summary["work"], contract.expected_work(contract.fixture_configuration()))
        self.assertEqual(len(summary["quality"]), 2 * (len(contract.DEPTHS) * len(contract.TEST_TEMPLATES) + 1))
        self.assertTrue(all(row["eligible_coverage"] == 1 for row in summary["quality"]))
        self.assertEqual(summary["architecture"]["activation"], "SiLU")
        self.assertEqual(summary["architecture"]["residual_scale"], .2)
        self.assertEqual(summary["architecture"]["parameters_per_arm"], 10423)
        self.assertFalse(summary["learned_structure_formation"])
        self.assertFalse(summary["gate_f_passed"])

    def test_dev_loss_matches_constant_shift_identity_and_train_mean_baseline(self):
        targets, outer = self.dataset["dev_y"], self.dataset["dev_outer"]
        self.assertAlmostEqual(evidence.dev_loss(targets + .25, targets, outer), .25 ** 2, places=14)
        self.assertAlmostEqual(evidence.dev_loss(targets, targets, outer), 0.0, places=14)
        train_scale = np.logaddexp.reduce(self.dataset["train_x"][:, core.INCOMING_SLICE], axis=1)
        mean = (self.dataset["train_y"] - train_scale[:, None]).mean(0)
        dev_scale = np.logaddexp.reduce(self.dataset["dev_x"][:, core.INCOMING_SLICE], axis=1)
        expected = evidence.dev_loss(mean[None, :] + dev_scale[:, None], targets, outer)
        for row in self.analyze()["learning"]:
            self.assertAlmostEqual(row["scale_preserving_train_mean_dev_loss"], expected, places=13)
            self.assertTrue(row["mean_baseline_gate"])

    def test_learning_and_quality_failures_remain_valid_negative_results(self):
        changed = copy.deepcopy(self.payloads)
        row = next(row for row in changed["training"]["records"] if row["arm"] == "dedicated")
        output = self.dataset["dev_y"] + 1.0
        row["final_dev_outputs"] = output.tolist()
        row["final_dev_loss"] = evidence.dev_loss(output, self.dataset["dev_y"], self.dataset["dev_outer"])
        summary = self.analyze(changed)
        self.assertEqual(summary["status"], "FAIL")
        self.assertTrue(summary["scientific_execution_valid"])
        self.assertFalse(summary["conditions"]["both_arms_learned"])
        self.assertFalse(summary["conditions"]["dedicated_beats_train_mean"])

    def test_local_oracle_uses_each_arms_own_prior_approximation(self):
        changed = copy.deepcopy(self.payloads)
        case = next(case for case in self.dataset["cases"]
                    if case["motif"] == self.dataset["selected_motif"] and case["depth"] == 2)
        for row in changed["evaluations"]["records"]:
            if row["arm"] == "dedicated" and row["case_id"] == case["id"]:
                row["outputs"][0] = (np.asarray(row["outputs"][0]) + .1).tolist()
        summary = self.analyze(changed)
        group = next(row for row in summary["quality"] if row["arm"] == "dedicated"
                     and row["split"] == case["split"] and row["template"] == case["template"]
                     and row["depth"] == 2)
        # First error .11; second error .09, measured on the changed first output.
        self.assertAlmostEqual(group["local_logfactor_error_p95"], .109, places=12)

    def test_cost_includes_complete_task_mix_retention_validation_and_replay_acquisition(self):
        row = self.analyze()["costs"][0]
        self.assertEqual(row["test_tasks_per_arm"], 27)
        self.assertAlmostEqual(row["mean_complete_test_task_seconds"]["dedicated"], .0001)
        # Preparation + validation + two owner records + fit/dev + all FINAL/REPLAY cases.
        expected = .006 + .001 + .005 + .012 + 2 * 30 * .0001
        self.assertAlmostEqual(row["acquisition_seconds"]["dedicated"], expected)
        self.assertAlmostEqual(row["total_horizon_seconds"]["dedicated"], expected + 100.0)
        self.assertAlmostEqual(row["acquisition_seconds"]["exact"], .002)
        self.assertTrue(row["cost_gate"])
        summary = self.analyze()
        self.assertIn("first-independent-validation", summary["acquisition_scope"])
        self.assertEqual(summary["exclusions"], contract.specification()["cost_exclusions"])
        self.assertIn("artifact serialization and producer saved-file reread", summary["exclusions"])
        self.assertIn("duplicate producer consistency analysis", summary["exclusions"])
        changed = copy.deepcopy(self.payloads)
        for record in changed["evaluations"]["records"]:
            if record["arm"] == "dedicated":
                record["wall_seconds"] = .01
        failed = self.analyze(changed)
        self.assertEqual(failed["status"], "FAIL")
        self.assertIsNone(failed["costs"][0]["break_even_complete_tasks"]["exact"])

    def test_dev_losses_schedule_state_identity_and_frozen_weights_are_verified(self):
        mutations = [lambda p: p["training"]["records"][0].update(final_dev_loss=99.0),
                     lambda p: p["training"]["records"][0].update(batch_schedule_sha256="0" * 64),
                     lambda p: p["training"]["records"][0].update(updates=0),
                     lambda p: p["models"]["owners"][0].update(after_evaluation_sha256="0" * 64),
                     lambda p: p["models"]["owners"][0].update(parameters=1)]
        for index, mutate in enumerate(mutations):
            changed = copy.deepcopy(self.payloads)
            mutate(changed)
            with self.subTest(case=index), self.assertRaises(ValueError):
                self.analyze(changed)
        changed = copy.deepcopy(self.payloads)
        state = changed["models"]["owners"][0]["state"]
        state[next(iter(state))]["values"][0] = float("nan")
        with self.assertRaises(ValueError):
            self.analyze(changed)

    def test_duplicate_missing_evaluations_and_hidden_fallback_are_rejected(self):
        for mode in ("duplicate", "missing", "fallback"):
            changed = copy.deepcopy(self.payloads)
            records = changed["evaluations"]["records"]
            if mode == "duplicate":
                records[-1] = copy.deepcopy(records[0])
            elif mode == "missing":
                records.pop()
            else:
                row = next(row for row in records if row["neural_calls"])
                row["neural_calls"] -= 1
                row["exact_calls"] += 1
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                self.analyze(changed)

    def test_replay_and_unselected_exact_outputs_are_verified(self):
        for mode in ("replay", "unselected"):
            changed = copy.deepcopy(self.payloads)
            records = changed["evaluations"]["records"]
            if mode == "replay":
                row = next(row for row in records if row["stage"] == "REPLAY" and row["neural_calls"])
            else:
                row = next(row for row in records if row["stage"] == "FINAL" and not row["neural_calls"])
            case = next(case for case in self.dataset["cases"] if case["id"] == row["case_id"])
            row["outputs"][-1] = (np.asarray(row["outputs"][-1]) + .1).tolist()
            row.update(data.finalize(row["outputs"][-1], case["outer"]))
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                self.analyze(changed)

    def test_final_queries_and_envelope_provenance_cannot_be_substituted(self):
        mutations = [lambda p: p["evaluations"]["records"][0].update(log_z=0.0),
                     lambda p: p["resources"].update(gpu_execution=True),
                     lambda p: p["models"].update(invocation_head="b" * 40),
                     lambda p: p["training"].update(dataset_binding="0" * 64),
                     lambda p: p["dataset"]["selection"].update(selected_motif="other")]
        for index, mutate in enumerate(mutations):
            changed = copy.deepcopy(self.payloads)
            mutate(changed)
            with self.subTest(case=index), self.assertRaises(ValueError):
                self.analyze(changed)

    def test_saved_file_verifier_recomputes_without_model_import_and_rejects_native_fixture_claim(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / "runs" / "invented-c364-evidence"
            expected = save_fixture(root, folder, self.payloads, self.dataset)
            with mock.patch.dict("sys.modules", {"torch": None,
                 "fold_lm.v05.local_operator_consolidation": None}):
                self.assertEqual(evidence.verify_fixture_outputs(root, folder, HEAD), expected)
                with self.assertRaisesRegex(ValueError, "fixture evidence"):
                    evidence.verify_outputs(root, folder, HEAD)

    def test_manifest_receipt_inventory_and_stale_extra_file_are_rejected(self):
        for mode in ("manifest", "receipt", "extra"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                folder = root / "runs" / "invented-c364-evidence"
                save_fixture(root, folder, self.payloads, self.dataset)
                if mode == "extra":
                    (folder / "stale.json").write_text("{}", encoding="utf-8")
                else:
                    path = folder / ("artifact-manifest.json" if mode == "manifest" else "receipt.json")
                    value = json.loads(path.read_text(encoding="utf-8"))
                    value["files"][0]["sha256"] = "0" * 64
                    path.write_bytes(contract.canonical_bytes(value))
                with self.assertRaises(ValueError):
                    evidence.verify_fixture_outputs(root, folder, HEAD)

    def test_duplicate_json_fields_nonfinite_constants_and_linked_artifacts_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "bad.json"
            for content in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}'):
                path.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    evidence._read_json(path)
            folder = root / "runs" / "invented-c364-evidence"
            save_fixture(root, folder, self.payloads, self.dataset)
            original = (folder / "models.json").read_bytes()
            (root / "outside.json").write_bytes(original)
            (folder / "models.json").unlink()
            try:
                (folder / "models.json").symlink_to(root / "outside.json")
            except OSError:
                self.skipTest("fixture host does not permit symlink creation")
            with self.assertRaises(ValueError):
                evidence.verify_fixture_outputs(root, folder, HEAD)


if __name__ == "__main__":
    unittest.main()
