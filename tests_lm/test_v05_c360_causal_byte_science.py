"""Complete C360 producer checks using only tiny invented documents."""
from __future__ import annotations

import copy
from dataclasses import asdict
import math
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import numpy as np
import torch

from fold_lm.v05 import causal_byte_core_ablation as model_api
from fold_lm.v05_benchmarks import c360_core_evidence as evidence
from fold_lm.v05_benchmarks import c360_wikitext_data as data
from fold_lm.v05_benchmarks import model_c360_causal_byte_core_ablation as science


def invented_prepared():
    documents = {}
    for split, texts in {
        "TRAIN": ("qxqx", "jpjj", "ffk", "word"),
        "TRAIN_PROBE": ("qxqx", "jpjj"),
        "DEV": ("abca", "mno"),
        "TEST": ("hihi", "test"),
    }.items():
        documents[split] = [dict(id=f"toy-{split}-{i}", text=text)
                             for i, text in enumerate(texts)]
    return dict(manifest=dict(schema="software-invented-text-v1", test_fixture=True),
                documents=documents)


def native_shape_schema_fixture(folder, prepared):
    """Invent native-shaped records only; never execute or publish this fixture.

    The caller replaces the complete corpus and manifest identity. All payloads
    live in a TemporaryDirectory. No model, optimizer, forward or fit is needed.
    """
    folder.mkdir()
    artifacts = []
    spec = evidence.specification()
    spec["data_manifest_sha256"] = evidence.digest(prepared["manifest"])
    plan = dict(schema="fold-c360-science-plan-v1", test_fixture=False,
        specification=spec, invocation_head="3" * 40, source_pins_sha256="4" * 64,
        data_manifest_sha256=spec["data_manifest_sha256"])
    artifacts.append(science._write_json(folder / "science-plan.json", plan))
    train_windows = data.training_windows(prepared)
    eval_windows = data.evaluation_windows(prepared)
    owners, fits, evals, pairing = [], [], [], []
    config = model_api.CausalCoreConfig()
    work = dict(model_constructions=9, optimizer_constructions=9, optimizer_steps=4608,
        training_forwards=4608, backwards=4608, training_core_calls=3072,
        training_rows=36864, training_targets=0, training_bytes=0)
    for seed in evidence.SEEDS:
        pairing.append(dict(seed=seed, common_names=sorted(evidence.parameter_shapes("gru64")),
                            equal=True, independent_storage=True))
        for arm in model_api.ARMS:
            shapes = evidence.parameter_shapes(arm)
            zero = {name: dict(shape=list(shape), dtype="float64", values=[0.0] * math.prod(shape))
                    for name, shape in shapes.items()}
            initial, final = copy.deepcopy(zero), copy.deepcopy(zero)
            final["decoder.bias"]["values"][0] = 0.01
            owners.append(dict(seed=seed, arm=arm, initial=initial, final=final))
            history = dict(losses=[6.0] * 512, batch_window_ids=[], target_counts=[], byte_counts=[])
            for step in range(1, 513):
                rows = [train_windows[i] for i in evidence.sample_indices(seed, step, len(train_windows))]
                history["batch_window_ids"].append([r["id"] for r in rows])
                history["target_counts"].append(sum(len(r["targets"]) for r in rows))
                history["byte_counts"].append(sum(sum(v < 256 for v in r["targets"]) for r in rows))
            optimizer = dict(algorithm="Adam", hyperparameters=model_api.optimizer_settings(config),
                states={name: dict(step=256, exp_avg=zero[name], exp_avg_sq=zero[name]) for name in shapes})
            prefix = {k: v[:256] for k, v in history.items()}
            checkpoint = dict(schema="fold-c360-checkpoint-v1", test_fixture=False, seed=seed, arm=arm,
                completed_step=256, configuration=asdict(config),
                identities={k: plan[k] for k in ("invocation_head", "source_pins_sha256", "data_manifest_sha256")},
                schedule_version="c360-window-v1", training_windows_sha256=evidence.digest(train_windows),
                model=initial, model_sha256=evidence.digest(initial), optimizer=optimizer,
                torch_rng=dict(shape=[3], dtype="uint8", values=[1, 2, 3]), history=prefix,
                measured_work=dict(forwards=256, backwards=256, optimizer_steps=256, rows=2048,
                    core_calls=512 if arm == "core64" else 0,
                    targets=sum(prefix["target_counts"]), bytes=sum(prefix["byte_counts"])),
                next_batch_window_ids=[train_windows[i]["id"] for i in evidence.sample_indices(seed, 257, len(train_windows))])
            checkpoint_file = f"seed-{seed}-{arm}-step256.json"
            descriptor = science._write_json(folder / checkpoint_file, checkpoint)
            artifacts.append(descriptor)
            count = sum(math.prod(shape) for shape in shapes.values())
            fits.append(dict(seed=seed, arm=arm, updates=512, **history,
                checkpoint_file=checkpoint_file, checkpoint_sha256=descriptor["sha256"],
                resume=dict(step=256, model_equal=True, optimizer_equal=True, rng_equal=True,
                    next_batch_equal=True, same_model_and_optimizer=True,
                    mode="same-owner JSON checkpoint reload; no additional update"),
                resources=dict(parameters=count, parameter_bytes=count * 8, optimizer_bytes=count * 16 + len(shapes) * 4,
                    parameter_tensor_count=len(shapes), optimizer_state_tensor_count=len(shapes) * 3,
                    training_seconds=0.0, checkpoint_seconds=0.0,
                    timing_scope="training updates and finite checks; excludes construction/checkpoint IO/evaluation",
                    checkpoint_timing_scope="midpoint serialization, exclusive write/fsync, file hash, reread, "
                        "same-owner model/optimizer/RNG reload and equality verification",
                    device="cpu", precision="float64", core_calls=1024 if arm == "core64" else 0,
                    core_call_scope="training forwards only; each candidate forward calls the shared core twice")))
            work["training_targets"] += sum(history["target_counts"])
            work["training_bytes"] += sum(history["byte_counts"])
            for phase in evidence.PHASES:
                for split in evidence.SPLITS:
                    rows = eval_windows[split]
                    targets = sum(len(r["targets"]) for r in rows)
                    forwards = math.ceil(len(rows) / 8)
                    core_calls = forwards * 2 if arm == "core64" else 0
                    name = f"seed-{seed}-{arm}-{phase}-{split.lower()}.f64"
                    (folder / name).write_bytes(np.zeros((targets, 259), dtype="<f8").tobytes())
                    descriptor = science._descriptor(folder / name)
                    artifacts.append(descriptor)
                    replay = None if phase == "initial" else dict(seed=seed, arm=arm, labels_match=True,
                        state_unchanged=True, max_abs_logit_difference=0.0,
                        forwards=forwards, core_calls=core_calls, decisions=targets,
                        state_sha256=evidence.digest(final), replay_sha256=descriptor["sha256"],
                        raw_bytes_identical=True, wall_seconds=0.0)
                    evals.append(dict(seed=seed, arm=arm, phase=phase, split=split, logits_file=name,
                        dtype="<f8", shape=[targets, 259], window_ids=[r["id"] for r in rows],
                        sha256=descriptor["sha256"], bytes=descriptor["bytes"], replay=replay,
                        state_sha256=evidence.digest(initial if phase == "initial" else final),
                        forwards=forwards, core_calls=core_calls, wall_seconds=0.0))
    count = 9 * sum(sum(len(r["targets"]) for r in rows) for rows in eval_windows.values())
    forwards = 9 * sum(math.ceil(len(rows) / 8) for rows in eval_windows.values())
    core_calls = 6 * sum(math.ceil(len(rows) / 8) for rows in eval_windows.values())
    eval_work = dict(model_constructions=18, initial_evaluation_forwards=forwards,
        final_evaluation_forwards=forwards, replay_forwards=forwards,
        initial_evaluation_core_calls=core_calls, final_evaluation_core_calls=core_calls,
        replay_core_calls=core_calls, evaluation_decisions=2 * count, replay_decisions=count)
    artifacts.append(science._write_json(folder / "models.json", dict(schema="fold-c360-models-v1",
        owners=owners, initial_pairing=pairing)))
    artifacts.append(science._write_json(folder / "training.json", dict(schema="fold-c360-training-v1", owners=fits, work=work)))
    events = [f"fit_complete:{seed}:{arm}" for seed in evidence.SEEDS for arm in model_api.fit_order(seed)]
    events += ["all_final_states_saved"]
    events += [f"evaluate:{seed}:{arm}:{phase}:{split}" for seed in evidence.SEEDS
               for arm in model_api.ARMS for phase in evidence.PHASES for split in evidence.SPLITS]
    missing_memory = dict(available=False, bytes=None, reason="synthetic schema fixture; not measured")
    artifacts.append(science._write_json(folder / "evaluations.json", dict(
        schema="fold-c360-evaluations-v1", records=evals, work=eval_work, phase_events=events,
        process_memory_before=missing_memory, process_memory_after=missing_memory)))
    science._write_json(folder / "artifacts-manifest.json", dict(schema="fold-c360-artifacts-v1",
        files=sorted(artifacts, key=lambda row: row["path"])))
    return spec


class ScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_threads = torch.get_num_threads()
        cls.old_deterministic = torch.are_deterministic_algorithms_enabled()
        cls.old_dtype = torch.get_default_dtype()
        torch.set_num_threads(2)
        torch.use_deterministic_algorithms(True)
        torch.set_default_dtype(torch.float32)
        cls.temporary = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temporary.name) / "science"
        cls.prepared = invented_prepared()
        cls.config = model_api.CausalCoreConfig(width=4, wide_width=6, window=8, batch_size=2,
            steps=6, mid_step=3, fixture=True)
        with mock.patch.object(science.data, "load_prepared", return_value=cls.prepared):
            cls.summary = science.run(cls.folder, Path(cls.temporary.name) / "toy-data",
                invocation_head="1" * 40, source_pins_sha256="2" * 64,
                fixture=True, config=cls.config)
        cls.models = evidence.read_json(cls.folder / "models.json")
        cls.training = evidence.read_json(cls.folder / "training.json")
        cls.evaluation = evidence.read_json(cls.folder / "evaluations.json")

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()
        torch.set_num_threads(cls.old_threads)
        torch.use_deterministic_algorithms(cls.old_deterministic)
        torch.set_default_dtype(cls.old_dtype)

    def test_fixture_never_claims_scientific_success(self):
        self.assertTrue(self.summary["test_fixture"])
        self.assertFalse(self.summary["scientific_execution_valid"])
        self.assertEqual(self.summary["status"], "SOFTWARE_FIXTURE")
        self.assertNotIn("gate", self.summary)

    def test_exact_new_model_optimizer_and_update_inventory(self):
        train, evaluation = self.training["work"], self.evaluation["work"]
        self.assertEqual(train["model_constructions"] + evaluation["model_constructions"], 27)
        self.assertEqual(train["optimizer_constructions"], 9)
        self.assertEqual(train["optimizer_steps"], 54)
        self.assertEqual(train["training_forwards"], 54)
        self.assertEqual(train["backwards"], 54)
        self.assertEqual(train["training_rows"], 108)
        self.assertEqual(train["training_core_calls"], 36)

    def test_all_final_states_are_frozen_before_any_evaluation(self):
        events = self.evaluation["phase_events"]
        expected_fits = [f"fit_complete:{seed}:{arm}" for seed in science.SEEDS
                         for arm in model_api.fit_order(seed)]
        self.assertEqual(events[:10], expected_fits + ["all_final_states_saved"])
        self.assertEqual(events[10:], [f"evaluate:{seed}:{arm}:{phase}:{split}"
            for seed in science.SEEDS for arm in model_api.ARMS for phase in science.PHASES
            for split in science.SPLITS])

    def test_all_nine_owners_changed_and_unused_embedding_rows_remain(self):
        self.assertEqual([(row["seed"], row["arm"]) for row in self.models["owners"]],
            [(seed, arm) for seed in science.SEEDS for arm in model_api.ARMS])
        for row in self.models["owners"]:
            self.assertNotEqual(evidence.digest(row["initial"]), evidence.digest(row["final"]))
            width = model_api.arm_width(row["arm"], self.config)
            for token in (model_api.PAD, model_api.EOS):
                lo, hi = token * width, (token + 1) * width
                self.assertEqual(row["initial"]["embedding.weight"]["values"][lo:hi],
                                 row["final"]["embedding.weight"]["values"][lo:hi])

    def test_midpoint_restores_same_owner_without_extra_steps(self):
        for row in self.training["owners"]:
            self.assertEqual(row["updates"], 6)
            resume = row["resume"]
            self.assertEqual(resume["step"], 3)
            self.assertTrue(all(resume[key] for key in ("model_equal", "optimizer_equal",
                "rng_equal", "next_batch_equal", "same_model_and_optimizer")))
            checkpoint = evidence.read_json(self.folder / row["checkpoint_file"])
            self.assertEqual(checkpoint["completed_step"], 3)
            self.assertEqual(checkpoint["history"]["losses"], row["losses"][:3])
            self.assertEqual(evidence.sha256_file(self.folder / row["checkpoint_file"]),
                             row["checkpoint_sha256"])

    def test_training_schedule_is_independently_reconstructed(self):
        windows = data.make_windows(self.prepared["documents"]["TRAIN"], self.config.window)
        for owner in self.training["owners"]:
            for step in range(1, 7):
                indices = evidence.sample_indices(owner["seed"], step, len(windows), 2)
                batch = [windows[i] for i in indices]
                self.assertEqual(owner["batch_window_ids"][step - 1], [r["id"] for r in batch])
                self.assertEqual(owner["target_counts"][step - 1], sum(len(r["targets"]) for r in batch))

    def test_raw_files_include_exact_ordered_valid_targets(self):
        self.assertEqual(len(self.evaluation["records"]), 54)
        for record in self.evaluation["records"]:
            rows = data.make_windows(self.prepared["documents"][record["split"]], self.config.window)
            target_count = sum(len(r["targets"]) for r in rows)
            path = self.folder / record["logits_file"]
            self.assertEqual(record["shape"], [target_count, 259])
            self.assertEqual(record["bytes"], target_count * 259 * 8)
            self.assertEqual(record["dtype"], "<f8")
            self.assertEqual(record["window_ids"], [r["id"] for r in rows])
            self.assertEqual(path.stat().st_size, record["bytes"])
            self.assertEqual(evidence.sha256_file(path), record["sha256"])

    def test_json_final_reload_replays_raw_logits_and_decisions(self):
        for record in self.evaluation["records"]:
            replay = record["replay"]
            if record["phase"] == "initial":
                self.assertIsNone(replay)
            else:
                self.assertTrue(replay["labels_match"])
                self.assertTrue(replay["state_unchanged"])
                self.assertTrue(replay["raw_bytes_identical"])
                self.assertLessEqual(replay["max_abs_logit_difference"], 1e-12)
                self.assertEqual(replay["replay_sha256"], record["sha256"])

    def test_saved_logits_nll_matches_torch_cross_entropy(self):
        record = self.evaluation["records"][0]
        rows = data.make_windows(self.prepared["documents"][record["split"]], self.config.window)
        metrics = evidence.reconstruct_logits(self.folder / record["logits_file"], rows)
        logits = np.fromfile(self.folder / record["logits_file"], dtype="<f8").reshape(record["shape"])
        labels = torch.tensor([v for row in rows for v in row["targets"]])
        losses = torch.nn.functional.cross_entropy(torch.from_numpy(logits), labels, reduction="none")
        self.assertAlmostEqual(metrics["byte"]["nll"], float(losses[labels < 256].mean()), places=12)
        self.assertAlmostEqual(metrics["eos"]["nll"], float(losses[labels == model_api.EOS].mean()), places=12)

    def test_artifact_inventory_is_complete_and_no_raw_logits_are_in_json(self):
        inventory = evidence.read_json(self.folder / "artifacts-manifest.json")
        names = {row["path"] for row in inventory["files"]}
        actual = {p.name for p in self.folder.iterdir()} - {"artifacts-manifest.json", "validation-summary.json"}
        self.assertEqual(names, actual)
        self.assertEqual(len(names), 67)
        self.assertEqual(len(list(self.folder.iterdir())), 69)
        for row in inventory["files"]:
            self.assertEqual(row["sha256"], evidence.sha256_file(self.folder / row["path"]))
        for record in self.evaluation["records"]:
            self.assertNotIn("logits", record)

    def test_native_validation_rejects_software_fixture(self):
        with mock.patch.object(data, "load_prepared", return_value=self.prepared):
            with self.assertRaises(ValueError):
                evidence.validate_saved(self.folder, Path("not-real-data"))

    def test_native_schema_consumer_integration_with_invented_records_only(self):
        folder = Path(self.temporary.name) / "schema-only-no-execution"
        spec = native_shape_schema_fixture(folder, self.prepared)
        with mock.patch.object(data, "load_prepared", return_value=self.prepared), \
                mock.patch.object(evidence, "specification", return_value=spec), \
                mock.patch.object(model_api.CausalByteCoreComparison, "__init__", side_effect=AssertionError("no models in schema fixture")), \
                mock.patch.object(model_api.TrainingSession, "update", side_effect=AssertionError("no fit in schema fixture")):
            summary = evidence.validate_saved(folder, "entirely-invented-input")
        self.assertEqual(summary["schema"], "fold-c360-validation-summary-v1")
        self.assertEqual(summary["work"]["optimizer_steps"], 4608)
        self.assertEqual(summary["work"]["model_constructions"], 27)
        self.assertEqual(summary["status"], "FAIL")
        self.assertFalse(summary["gate"]["passed"])
        for row in summary["metrics"]["per_owner"]:
            self.assertAlmostEqual(row["final"]["TEST"]["byte"]["nll"], math.log(259), places=12)

    def test_native_run_refuses_a_fixture_config_before_loading_data(self):
        with mock.patch.object(data, "load_prepared") as loader:
            with self.assertRaises(ValueError):
                science.run(Path(self.temporary.name) / "invalid", "not-data",
                    invocation_head="1" * 40, source_pins_sha256="2" * 64, config=self.config)
            loader.assert_not_called()

    def test_fixture_mode_requires_replacing_the_whole_corpus(self):
        invalid = copy.deepcopy(self.prepared); invalid["manifest"].pop("test_fixture")
        with mock.patch.object(data, "load_prepared", return_value=invalid), self.assertRaises(ValueError):
            science.run(Path(self.temporary.name) / "bad-fixture", "not-data",
                invocation_head="1" * 40, source_pins_sha256="2" * 64,
                fixture=True, config=self.config)

    def test_existing_output_cannot_be_overwritten(self):
        with mock.patch.object(data, "load_prepared") as loader, self.assertRaises(ValueError):
            science.run(self.folder, "not-data", invocation_head="1" * 40,
                source_pins_sha256="2" * 64, fixture=True, config=self.config)
        loader.assert_not_called()

    def test_complete_failed_run_preserves_partial_artifacts_without_summary(self):
        target = Path(self.temporary.name) / "interrupted"
        original = model_api.TrainingSession.update
        def stop(session):
            if session.completed_step == 2:
                raise ValueError("invented interruption")
            return original(session)
        with mock.patch.object(data, "load_prepared", return_value=self.prepared), \
                mock.patch.object(model_api.TrainingSession, "update", new=stop), self.assertRaises(ValueError):
            science.run(target, "not-data", invocation_head="1" * 40,
                source_pins_sha256="2" * 64, fixture=True, config=self.config)
        self.assertTrue((target / "science-plan.json").is_file())
        self.assertFalse((target / "validation-summary.json").exists())
        self.assertFalse((target / "models.json").exists())

    def test_shared_initial_tensors_and_pairing_records_are_exact(self):
        self.assertEqual([row["seed"] for row in self.models["initial_pairing"]], list(science.SEEDS))
        by_owner = {(row["seed"], row["arm"]): row for row in self.models["owners"]}
        for pairing in self.models["initial_pairing"]:
            self.assertTrue(pairing["equal"])
            self.assertTrue(pairing["independent_storage"])
            self.assertEqual(pairing["common_names"], sorted(model_api.shape_registry("gru64", self.config)))
            seed = pairing["seed"]
            for name in pairing["common_names"]:
                self.assertEqual(by_owner[(seed, "core64")]["initial"][name],
                                 by_owner[(seed, "gru64")]["initial"][name])

    def test_within_seed_training_byte_schedule_is_identical_across_arms(self):
        by_owner = {(row["seed"], row["arm"]): row for row in self.training["owners"]}
        for seed in science.SEEDS:
            for key in ("batch_window_ids", "target_counts", "byte_counts"):
                self.assertEqual(by_owner[(seed, "gru64")][key], by_owner[(seed, "core64")][key])
                self.assertEqual(by_owner[(seed, "gru64")][key], by_owner[(seed, "gru88")][key])

    def test_measured_core_calls_include_training_evaluation_and_replay(self):
        for row in self.training["owners"]:
            self.assertEqual(row["resources"]["core_calls"], 12 if row["arm"] == "core64" else 0)
            self.assertGreaterEqual(row["resources"]["checkpoint_seconds"], 0)
            self.assertIn("reread", row["resources"]["checkpoint_timing_scope"])
        for row in self.evaluation["records"]:
            self.assertEqual(row["core_calls"], 2 * row["forwards"] if row["arm"] == "core64" else 0)
            if row["replay"] is not None:
                self.assertEqual(row["replay"]["arm"], row["arm"])
                self.assertEqual(row["replay"]["core_calls"], row["core_calls"])
        for key in ("initial_evaluation_core_calls", "final_evaluation_core_calls", "replay_core_calls"):
            self.assertEqual(self.evaluation["work"][key], 18)

    def test_live_producer_calls_match_inventory_and_all_state_reread_order(self):
        target = Path(self.temporary.name) / "observed-order"
        original_init = model_api.CausalByteCoreComparison.__init__
        original_update = model_api.TrainingSession.update
        original_evaluate = model_api.evaluate_windows
        original_read = evidence.read_json
        original_core = model_api.HighPrecisionFixedRoutingCore.forward
        observed = dict(constructions=[], updates=[], evaluations=[], core_calls=0, frozen_reread=False)
        def initialize(owner, seed, arm, config=None):
            original_init(owner, seed, arm, config)
            observed["constructions"].append((seed, arm))
        def update(session):
            self.assertFalse(observed["evaluations"])
            seed_owners = {arm for seed, arm in observed["constructions"] if seed == session.seed}
            self.assertEqual(seed_owners, set(model_api.ARMS))
            result = original_update(session)
            observed["updates"].append((session.seed, session.arm))
            return result
        def read(path, *args, **kwargs):
            value = original_read(path, *args, **kwargs)
            if Path(path).name == "models.json":
                self.assertEqual(len(observed["updates"]), 9 * self.config.steps)
                observed["frozen_reread"] = True
            return value
        def evaluate(owner, windows, **kwargs):
            self.assertTrue(observed["frozen_reread"])
            self.assertEqual(len(observed["updates"]), 9 * self.config.steps)
            observed["evaluations"].append((owner.seed, owner.arm))
            return original_evaluate(owner, windows, **kwargs)
        def core(owner, *args, **kwargs):
            observed["core_calls"] += 1
            return original_core(owner, *args, **kwargs)
        with mock.patch.object(data, "load_prepared", return_value=self.prepared), \
                mock.patch.object(model_api.CausalByteCoreComparison, "__init__", new=initialize), \
                mock.patch.object(model_api.TrainingSession, "update", new=update), \
                mock.patch.object(model_api, "evaluate_windows", new=evaluate), \
                mock.patch.object(evidence, "read_json", new=read), \
                mock.patch.object(model_api.HighPrecisionFixedRoutingCore, "forward", new=core):
            summary = science.run(target, "entirely-invented", invocation_head="1" * 40,
                source_pins_sha256="2" * 64, fixture=True, config=self.config)
        self.assertEqual(len(observed["constructions"]), 27)
        self.assertEqual(len(observed["updates"]), 54)
        self.assertEqual(len(observed["evaluations"]), 81)
        self.assertEqual(observed["core_calls"], 90)
        self.assertEqual(summary["training_work"]["training_core_calls"], 36)
        self.assertEqual(observed["updates"], [(seed, arm) for seed in science.SEEDS
            for arm in model_api.fit_order(seed) for _ in range(self.config.steps)])



if __name__ == "__main__":
    unittest.main()
