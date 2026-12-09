"""C354 orchestration/evidence contracts, using explicit zero-fit software fixtures.

The real command architecture is initialized but the scientific command dataset
is never fitted by these tests. Frozen text/memory components are synthetic. A
fixture marker and zero training work cannot pass the native/default verifier.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import torch

from fold_lm.v05_benchmarks import model_c354_text_memory_commands as science
from tests_lm.test_v05_c352_text_memory_connection import ToyText, toy_stacks


def zero_fit(texts, labels, seed, **kwargs):
    """Explicitly report zero fit work; never pretend to have performed updates."""
    model = science.selector.CommandSelector(seed).eval()
    tokens = science.selector.encode_commands(texts)
    targets = torch.tensor([science.LABELS.index(label) for label in labels], dtype=torch.int64)
    weights = torch.tensor(science.selector.CLASS_WEIGHTS, dtype=torch.float64)
    fingerprint = science.selector.model_fingerprint(model)
    return model, dict(seed=seed, steps=0, train_rows=len(texts),
        training_tensors_sha256=science.selector.tensor_fingerprint(dict(tokens=tokens, targets=targets, weights=weights)),
        initial_sha256=fingerprint, final_sha256=fingerprint, weights_changed=False,
        parameter_count=9221, losses=[], measured_work=dict(forward_calls=0, rows=0, backward_calls=0,
            optimizer_steps=0, nonpadding_tokens=0), optimizer_creations=0,
        evaluation_calls_during_fit=0, wall_seconds=0.)


def frozen_models():
    texts = {seed: ToyText().eval().requires_grad_(False) for seed in science.parent.TEXT_SEEDS}
    stacks = toy_stacks()
    for stack in stacks:
        for model in stack.values():
            model.eval().requires_grad_(False)
    return texts, stacks


class C354CommandScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_threads = torch.get_num_threads()
        torch.set_num_threads(2)
        cls.temp = tempfile.TemporaryDirectory(prefix="fold-c354-science-software-")
        cls.folder = Path(cls.temp.name)
        cls.fixture = [science.cases()[0], science.cases()[-1]]
        texts, stacks = frozen_models()
        cls.timeline = []
        real = science.trajectory
        def tracked(*args, **kwargs):
            cls.timeline.append("oracle" if kwargs.get("oracle") else "candidate")
            return real(*args, **kwargs)
        with patch.object(science, "trajectory", side_effect=tracked):
            cls.result = science.run_science(cls.folder, texts, stacks, fixture=cls.fixture, trainer=zero_fit)
        cls.values = [science.read_json(cls.folder, name) for name in science.OUTPUTS]

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()
        torch.set_num_threads(cls.old_threads)

    def changed(self):
        return copy.deepcopy(self.values[:-1])

    def invalid(self, values):
        with self.assertRaises((ValueError, KeyError, TypeError)):
            science.summarize(*values, fixture=self.fixture)

    def test_01_full_work_is_derived_from_complete_data_and_cases(self):
        work = science.work_inventory()
        rows, cases = science.data.dataset(), science.cases()
        self.assertEqual(len(rows), work["unique_commands"])
        self.assertEqual(len(cases) * len(science.SEEDS) * 3, work["trajectories"])
        self.assertEqual(work["trajectories"] * len(science.COMMAND_LABELS), work["learned_commands"])
        self.assertEqual(work["trajectories"] * 2 * len(science.STAGES) * 2, work["fresh_query_decisions"])
        self.assertEqual(work["new_training_steps"], len(science.SEEDS) * science.STEPS)
        self.assertEqual(science.manifest()["selector_state_shapes"], science.registered_state_shapes())

    def test_02_every_heldout_command_is_prospectively_used(self):
        scheduled = [row["command"] for case in science.cases() for row in science.schedule(case)]
        self.assertEqual({row["id"] for row in scheduled}, {row["id"] for row in science.command_rows("HOLDOUT")})
        for case in science.cases():
            self.assertTrue(all(row["command"]["language"] == case["language"].upper() for row in science.schedule(case)))
            self.assertEqual([row["command"]["label"] for row in science.schedule(case)], list(science.COMMAND_LABELS))

    def test_03_payload_never_exposes_future_replacement_early(self):
        case = science.cases()[0]
        rows = science.schedule(case)
        for index, row in enumerate(rows):
            message = science.message_for(case, row)
            phase = "initial" if index < 3 else "replacement"
            self.assertEqual(message.observation.text, science.parent.observation(case, phase).text)
            self.assertEqual(message.evidence_time, 1 + 3 * index)
        self.assertEqual(len({science.message_for(case, row).observation.source_id for row in rows}), 8)

    def test_04_fixture_is_not_a_native_result(self):
        self.assertTrue(self.result["summary"]["software_fixture_only"])
        self.assertEqual(self.result["summary"]["new_training_steps"], 0)
        with self.assertRaisesRegex(ValueError, "full registered fixture"):
            science.verify_outputs(self.folder, self.result["artifacts"])

    def test_05_saved_verifier_does_not_construct_or_run_models(self):
        with patch.object(science.selector, "CommandSelector", side_effect=AssertionError("new model")), \
             patch.object(science.selector, "predict", side_effect=AssertionError("forward")), \
             patch.object(science.parent, "load_native_models", side_effect=AssertionError("native load")), \
             patch.object(science.sessions.TextMemorySession, "restore", side_effect=AssertionError("session restore")), \
             patch.object(torch, "load", side_effect=AssertionError("checkpoint load")):
            rebuilt = science.verify_outputs(self.folder, self.result["artifacts"], fixture=self.fixture)
        self.assertEqual(rebuilt, self.result["summary"])

    def test_06_candidate_finishes_before_oracle_and_is_not_repaired(self):
        self.assertEqual(self.timeline, ["candidate", "oracle"] * 30)
        result = self.result["summary"]
        self.assertEqual(result["scientific_status"], "FAIL")
        self.assertLess(result["runtime"]["candidate"]["commands_correct"], 240)
        self.assertEqual(result["runtime"]["oracle"]["commands_correct"], 240)
        self.assertTrue(result["frozen_models_unchanged"])

    def test_07_missing_or_duplicate_trajectory_is_invalid(self):
        for mutation in (lambda rows: rows.pop(), lambda rows: rows.__setitem__(1, rows[0])):
            value = self.changed()
            mutation(value[5]["rows"])
            self.invalid(value)

    def test_08_wrong_selector_text_seed_pair_is_invalid(self):
        value = self.changed()
        value[5]["rows"][0]["text_seed"] += 1
        self.invalid(value)

    def test_09_training_cannot_use_holdout_targets_or_rows(self):
        value = self.changed()
        value[2][0]["training_tensors_sha256"] = "0" * 64
        self.invalid(value)
        value = self.changed()
        value[2][0]["train_rows"] = 128
        self.invalid(value)

    def test_10_unreported_or_invented_fit_work_is_invalid(self):
        value = self.changed()
        value[2][0]["measured_work"]["optimizer_steps"] = 1
        self.invalid(value)
        value = self.changed()
        value[2][0]["evaluation_calls_during_fit"] = 1
        self.invalid(value)

    def test_11_state_tensor_shape_or_nonfinite_is_invalid(self):
        value = self.changed()
        row = value[3][0]["final"]["backbone.decoder.bias"]
        row["shape"] = [1, 5]
        self.invalid(value)
        value = self.changed()
        value[3][0]["final"]["backbone.decoder.bias"]["values"][0] = float("nan")
        self.invalid(value)

    def test_12_saved_final_selector_replay_is_required(self):
        value = self.changed()
        value[4][0]["splits"]["HOLDOUT"]["replay"]["logits"][0][0] += .01
        self.invalid(value)

    def test_13_all_ordered_command_ids_are_required(self):
        value = self.changed()
        value[4][0]["splits"]["HOLDOUT"]["original"]["row_ids"].reverse()
        self.invalid(value)

    def test_14_nonfinite_or_partial_logits_are_invalid(self):
        for replacement in ([0., 1.], [float("inf"), 0., 0., 0., 0.]):
            value = self.changed()
            value[4][0]["splits"]["TRAIN"]["original"]["logits"][0] = replacement
            self.invalid(value)

    def test_15_evaluation_forward_work_is_measured(self):
        value = self.changed()
        value[4][0]["splits"]["HOLDOUT"]["original"]["measured_work"]["calls"] = 0
        self.invalid(value)

    def test_16_frozen_weight_drift_is_invalid(self):
        value = self.changed()
        value[6]["frozen_after"]["text"][str(science.parent.TEXT_SEEDS[0])] = "1" * 64
        self.invalid(value)

    def test_17_trajectory_model_binding_cannot_drift(self):
        value = self.changed()
        value[5]["rows"][0]["candidate"]["binding"]["models"]["text"] = "2" * 64
        self.invalid(value)

    def test_18_route_forward_hooks_must_match_saved_actions(self):
        value = self.changed()
        value[6]["measured_frozen_forwards"]["text"]["calls"] += 1
        self.invalid(value)

    def test_19_actual_command_hooks_must_match_every_message(self):
        value = self.changed()
        value[6]["measured_command_forwards"]["calls"] -= 1
        self.invalid(value)

    def test_20_summary_has_separate_command_and_semantic_results(self):
        result = self.result["summary"]
        self.assertEqual(set(result["semantic_quality"]), {"candidate", "oracle"})
        self.assertEqual(len(result["command_selection"]), 5)
        self.assertFalse(result["gate_f_candidate"])
        self.assertFalse(result["production_adoption"])
        self.assertFalse(result["command_adapter_persistence_tested"])
        self.assertFalse(result["general_language_claim"])
        self.assertTrue(result["storage"]["route_evidence_is_not_live_session_memory"])

    def test_21_closed_outputs_cannot_be_overwritten(self):
        with self.assertRaisesRegex(ValueError, "already exist"):
            science.run_science(self.folder, *frozen_models(), fixture=self.fixture, trainer=zero_fit)

    def test_22_software_trainer_requires_explicit_fixture(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, "explicit fixture"):
                science.run_science(folder, *frozen_models(), trainer=zero_fit)

    def test_23_fixture_cannot_invent_change_or_duplicate_cases(self):
        for fixture in ([], self.fixture + self.fixture, [dict(self.fixture[0], initial=[99, 99])]):
            with self.assertRaises(ValueError):
                science.plan_for(fixture)

    def test_24_native_plan_cannot_accept_zero_training(self):
        value = self.changed()
        value[0]["software_fixture_only"] = False
        with self.assertRaises(ValueError):
            science.validate_training(value[0], value[2], value[3])

    def test_25_missing_artifact_or_changed_hash_is_invalid(self):
        with self.assertRaises(ValueError):
            science.verify_outputs(self.folder, self.result["artifacts"][:-1], fixture=self.fixture)
        inventory = copy.deepcopy(self.result["artifacts"])
        inventory[0]["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            science.verify_outputs(self.folder, inventory, fixture=self.fixture)

    def test_26_torch_global_state_is_preserved(self):
        dtype, threads, random = torch.get_default_dtype(), torch.get_num_threads(), torch.get_rng_state().clone()
        with science.torch_context():
            torch.rand(3)
        self.assertEqual(torch.get_default_dtype(), dtype)
        self.assertEqual(torch.get_num_threads(), threads)
        self.assertTrue(torch.equal(random, torch.get_rng_state()))

    def test_27_native_complete_manifest_excludes_fixture_training(self):
        manifest = science.manifest()
        self.assertNotIn("software_fixture_only", manifest)
        self.assertFalse(manifest["training"]["heldout_tuning"])
        self.assertEqual(manifest["training"]["steps_per_seed"], 400)
        self.assertEqual(manifest["work"]["new_training_steps"], 2000)

    def test_28_artifacts_are_canonical_and_separately_accounted(self):
        for name in science.OUTPUTS:
            raw = (self.folder / name).read_bytes()
            self.assertEqual(raw, science.blob(json.loads(raw)))
        self.assertEqual(self.result["summary"]["storage"]["retained_new_selector_logical_tensor_bytes"], 5 * 9221 * 8)


if __name__ == "__main__":
    unittest.main()
