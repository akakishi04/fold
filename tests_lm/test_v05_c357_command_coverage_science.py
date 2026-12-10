"""C357 orchestration contracts using an explicitly labelled zero-fit toy.

No registered command fitting or inherited neural weights are used. The toy's
authored lookup intentionally supplies perfect software-fixture decisions; the
default saved verifier and the native executor both reject this evidence.
"""
from __future__ import annotations

from contextlib import contextmanager
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import torch
from torch import nn

from fold_lm.v05 import coverage_selector as selector
from fold_lm.v05_benchmarks import c357_command_data as data
from fold_lm.v05_benchmarks import c357_command_evidence as evidence
from fold_lm.v05_benchmarks import model_c357_command_coverage as science

FIXTURE_HEAD = "a" * 40
FIXTURE_PINS = {name: "b" * 40 for name in science.OWN}


class FixtureSelector(nn.Module):
    """Test-only table predictor; never passed to a native C357 scientific fit."""

    events = []
    forced = None

    def __init__(self, seed, arm):
        super().__init__()
        self.seed, self.arm = seed, arm
        self.lookup = {row["text"]: row for row in evidence.evaluation_rows(arm)}
        for name, shape in evidence.registered_state_shapes().items():
            parent = self
            components = name.split(".")
            for component in components[:-1]:
                if not hasattr(parent, component):
                    parent.add_module(component, nn.Module())
                parent = getattr(parent, component)
            value = torch.zeros(shape, dtype=torch.float64)
            value.reshape(-1)[0] = seed / 1_000_000.0
            parent.register_parameter(components[-1], nn.Parameter(value))
        type(self).events.append(("construct", seed, arm))

    def forward(self, tokens):
        type(self).events.append(("forward", self.seed, self.arm, len(tokens)))
        result = torch.full((len(tokens), 11), -5.0, dtype=torch.float64)
        for index, encoded in enumerate(tokens.tolist()):
            text = bytes(value for value in encoded if value < 256).decode("utf-8")
            row = self.lookup[text]
            label = self.forced if self.forced is not None else row["label"]
            mentioned = row["mentioned_operation"] if label == "NOOP" else label
            result[index, selector.LABELS.index(label)] = 5.0
            result[index, 5 + int(label != "NOOP")] = 5.0
            result[index, 7 + selector.MENTIONED_LABELS.index(mentioned)] = 5.0
        return result

    def load_state_dict(self, state_dict, strict=True, assign=False):
        type(self).events.append(("reload", self.seed, self.arm, strict))
        return super().load_state_dict(state_dict, strict=strict, assign=assign)


def forbidden(*_args, **_kwargs):
    raise AssertionError("software fixture entered forbidden training or neural verification")


@contextmanager
def fixture_run(folder):
    FixtureSelector.events = []
    with patch.object(selector, "CommandSelector", FixtureSelector), \
         patch.object(selector, "train_selector", forbidden), \
         patch.object(torch.optim, "Adam", forbidden):
        summary = science.run(folder, commit_sha=FIXTURE_HEAD, source_pins=FIXTURE_PINS, zero_fit=True)
    yield summary, list(FixtureSelector.events)


class C357CommandCoverageScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="c357-zero-fit-science-")
        cls.folder = Path(cls.temp.name)
        with fixture_run(cls.folder) as result:
            cls.summary, cls.events = result

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_01_manifest_and_cases_construct_no_models_or_tensors(self):
        with patch.object(selector, "CommandSelector", forbidden), patch.object(torch, "tensor", forbidden), \
             patch.object(nn.Module, "__call__", forbidden):
            manifest = science.manifest()
            cases = science.cases()
        self.assertEqual({name: len(rows) for name, rows in cases.items()},
                         {"repeat_a": 128, "repeat_b": 128, "union": 128, "REGRESSION": 64, "CONFIRMATION": 128})
        self.assertEqual(manifest["dataset_sha256"], evidence.digest(cases))
        self.assertEqual(manifest["memory_trajectory_count"], 0)
        self.assertFalse(manifest["regression_is_fresh_holdout"])

    def test_02_registered_work_matches_fifteen_fixed_fits_and_three_split_evaluations(self):
        work = science.work_inventory()
        owners = len(selector.ARMS) * len(selector.SEEDS)
        train_tokens, eval_tokens = [], []
        for arm in selector.ARMS:
            train_tokens.append(sum(len(row["text"].encode("utf-8")) + 2 for row in data.rows("TRAIN", arm)))
            eval_tokens.append(sum(len(row["text"].encode("utf-8")) + 2 for row in evidence.evaluation_rows(arm)))
        self.assertEqual(set(train_tokens), {6128})
        self.assertEqual(work["training_optimizer_steps"], owners * selector.STEPS)
        self.assertEqual(work["training_row_presentations"], owners * selector.STEPS * 128)
        self.assertEqual(work["training_nonpadding_tokens"], len(selector.SEEDS) * selector.STEPS * sum(train_tokens))
        self.assertEqual(work["direct_evaluation_forwards"], owners * 4)
        self.assertEqual(work["direct_evaluation_rows"], owners * work["commands_per_arm"])
        self.assertEqual(work["direct_evaluation_nonpadding_tokens"], len(selector.SEEDS) * sum(eval_tokens))
        self.assertEqual(work["saved_replay_nonpadding_tokens"], work["direct_evaluation_nonpadding_tokens"])
        self.assertEqual(work["unique_commands"], len({r["text"] for group in data.dataset().values() for r in group}))
        self.assertEqual(work["selector_model_constructions"], owners * 3)
        self.assertEqual(work["parent_weight_loads"], 0)
        self.assertEqual(work["memory_dispatches"], 0)

    def test_03_registered_state_abi_and_active_coordinate_inventories_agree(self):
        self.assertEqual(sum(math.prod(shape) for shape in science.registered_state_shapes().values()), selector.PARAMETERS)
        self.assertEqual(science.registered_state_shapes()["backbone.decoder.weight"], [11, 16])
        for arm in selector.ARMS:
            self.assertEqual(evidence.parameter_usage(arm), selector.parameter_usage(arm))
        self.assertEqual([evidence.parameter_usage(arm)["backbone_plus_active_head_parameters"] for arm in selector.ARMS],
                         [9289] * len(selector.ARMS))

    def test_04_saved_float_state_fingerprint_and_strict_tensor_reload_agree(self):
        model = FixtureSelector(selector.SEEDS[0], "repeat_a")
        record = science.state_record(model)
        self.assertEqual(evidence.state_fingerprint(record), selector.model_fingerprint(model))
        tensors = science.tensor_state(record)
        self.assertEqual(selector.tensor_fingerprint(tensors), evidence.state_fingerprint(record))
        self.assertTrue(all(value.dtype == torch.float64 and value.device.type == "cpu" for value in tensors.values()))

    def test_05_data_only_training_digest_binds_tokens_and_all_supervision(self):
        fingerprints = []
        for arm in selector.ARMS:
            rows = data.rows("TRAIN", arm)
            tensors = selector.training_tensors([row["text"] for row in rows], [row["label"] for row in rows],
                                                [row["mentioned_operation"] for row in rows])
            fingerprints.append(evidence.training_tensors_fingerprint(rows))
            self.assertEqual(fingerprints[-1], selector.tensor_fingerprint(tensors))
        self.assertEqual(len(set(fingerprints)), len(selector.ARMS))

    def test_06_real_zero_fit_run_is_explicitly_not_scientific_evidence(self):
        self.assertEqual(self.summary["status"], "TEST_FIXTURE")
        self.assertTrue(self.summary["test_fixture"])
        self.assertFalse(self.summary["scientific_execution_valid"])
        self.assertEqual(self.summary["work"]["training_optimizer_steps"], 0)
        self.assertEqual(self.summary["work"]["optimizer_creations"], 0)
        self.assertEqual(self.summary["work"]["trained_selector_owners"], 0)
        self.assertEqual(set(path.name for path in self.folder.iterdir()), set(science.OUTPUTS))

    def test_07_default_verifier_rejects_the_real_fixture(self):
        with self.assertRaisesRegex(ValueError, "rejects zero-fit"):
            evidence.verify_output(self.folder, expected_commit_sha=FIXTURE_HEAD, source_pins=FIXTURE_PINS)

    def test_08_actual_fixture_constructor_forward_and_reload_counts_match_scope(self):
        kinds = [event[0] for event in self.events]
        self.assertEqual(kinds.count("construct"), 45)
        self.assertEqual(kinds.count("forward"), 120)
        self.assertEqual(kinds.count("reload"), 15)
        self.assertEqual(sum(event[3] for event in self.events if event[0] == "forward"), 9600)
        self.assertTrue(all(event[3] is True for event in self.events if event[0] == "reload"))

    def test_09_initial_audits_precede_owner_evaluation_and_final_reload_phase(self):
        self.assertTrue(all(event[0] == "construct" for event in self.events[:15]))
        first_reload = next(index for index, event in enumerate(self.events) if event[0] == "reload")
        before = self.events[:first_reload]
        self.assertEqual(sum(event[0] == "forward" for event in before), 60)
        self.assertEqual(sum(event[0] == "construct" for event in before), 31)
        reloaded = [(event[1], event[2]) for event in self.events if event[0] == "reload"]
        self.assertEqual(reloaded, [(seed, arm) for seed in selector.SEEDS for arm in selector.ARMS])

    def test_10_correctness_and_superiority_are_separate_even_for_perfect_toy(self):
        self.assertTrue(self.summary["absolute_readiness"])
        self.assertFalse(self.summary["comparative_gate_pass"])
        self.assertTrue(all(self.summary["paired_comparison"]["control_confirmation_ceiling"].values()))
        self.assertEqual(self.summary["paired_comparison"]["pooled"]["twice_union_minus_controls"], 0)

    def test_11_evaluation_preserves_wrong_decisions_without_gold_repair(self):
        model = FixtureSelector(selector.SEEDS[0], "repeat_a")
        model.forced = "ASSERT"
        before = selector.model_fingerprint(model)
        result = science.evaluate(model, "repeat_a")
        self.assertEqual({row["prediction"] for row in result["records"]}, {"ASSERT"})
        self.assertTrue(any(row["label"] == "NOOP" for row in data.rows("CONFIRMATION", "repeat_a")))
        self.assertEqual(before, selector.model_fingerprint(model))
        self.assertEqual(result["work"]["forward_calls"], 4)

    def test_12_native_summary_scope_never_claims_memory_or_population_adoption(self):
        for name in ("automatic_operation_adoption", "memory_integration", "full_session_noop_state_preservation",
                     "gate_f_passed", "c356_verdict_changed", "parent_weight_loading", "general_language",
                     "pure_coverage_causal_proof", "superiority_population_significance"):
            self.assertIs(self.summary["claims"][name], False)

    def test_13_saved_verification_uses_no_neural_tensor_or_optimizer_entry(self):
        with patch.object(selector, "CommandSelector", forbidden), patch.object(nn.Module, "__call__", forbidden), \
             patch.object(torch, "tensor", forbidden), patch.object(torch, "load", forbidden), \
             patch.object(torch, "save", forbidden), patch.object(torch.optim, "Adam", forbidden):
            result = evidence.verify_output(self.folder, expected_commit_sha=FIXTURE_HEAD,
                                            source_pins=FIXTURE_PINS, allow_test_fixture=True)
        self.assertEqual(result, self.summary)

    def test_14_native_executor_rejects_actual_scientific_runner_fixture_return(self):
        from tools import c357_execution as executor
        self.assertEqual(self.summary["experiment_id"], executor.EXPERIMENT_ID)
        with self.assertRaisesRegex(ValueError, "native scientific summary"):
            executor.validate_scientific_summary(self.summary, head=FIXTURE_HEAD, source_pins=FIXTURE_PINS)

    def test_15_existing_output_slots_are_retained_and_never_silently_overwritten(self):
        before = {name: (self.folder / name).read_bytes() for name in science.OUTPUTS}
        with self.assertRaisesRegex(ValueError, "cannot be overwritten"):
            science.run(self.folder, commit_sha=FIXTURE_HEAD, source_pins=FIXTURE_PINS, zero_fit=True)
        self.assertEqual(before, {name: (self.folder / name).read_bytes() for name in science.OUTPUTS})

    def test_16_bad_execution_or_missing_deciding_source_identity_stops_before_model_work(self):
        with patch.object(selector, "CommandSelector", forbidden):
            for head, pins in (("not-a-commit", FIXTURE_PINS), (FIXTURE_HEAD, {})):
                with self.subTest(head=head, pin_count=len(pins)), tempfile.TemporaryDirectory() as folder:
                    with self.assertRaises(ValueError):
                        science.run(folder, commit_sha=head, source_pins=pins, zero_fit=True)
                    self.assertEqual(list(Path(folder).iterdir()), [])

    def test_17_bad_model_logit_shape_is_an_execution_error(self):
        model = FixtureSelector(selector.SEEDS[0], "repeat_a")
        with patch.object(model, "forward", lambda tokens: torch.zeros((len(tokens), 5), dtype=torch.float64)):
            with self.assertRaisesRegex(ValueError, "finite evaluation batch"):
                science.evaluate(model, "repeat_a")

    def test_18_torch_context_restores_rng_threads_even_after_failure(self):
        threads, state = torch.get_num_threads(), torch.random.get_rng_state().clone()
        with self.assertRaisesRegex(RuntimeError, "test-only interruption"):
            with science.torch_context():
                torch.manual_seed(123)
                torch.rand(2)
                raise RuntimeError("test-only interruption")
        self.assertEqual(torch.get_num_threads(), threads)
        self.assertTrue(torch.equal(torch.random.get_rng_state(), state))

    def test_19_each_arm_uses_its_train_rows_and_the_same_two_out_of_fit_splits(self):
        evaluations = evidence.read_json(self.folder, "command-evaluations.json")[0]["records"]
        training = evidence.read_json(self.folder, "selector-training.json")[0]["records"]
        expected = {arm: [row["id"] for split in data.SPLITS for row in data.rows(split, arm)]
                    for arm in selector.ARMS}
        for arm in evidence.CONTROLS:
            self.assertEqual(expected[arm][128:], expected["union"][128:])
            self.assertEqual(expected[arm][:64], expected[arm][64:128])
        self.assertEqual(expected["union"][:128], expected["repeat_a"][:64] + expected["repeat_b"][:64])
        for record, fit in zip(evaluations, training, strict=True):
            arm = record["arm"]
            self.assertEqual(fit["training_tensors_sha256"],
                             evidence.training_tensors_fingerprint(data.rows("TRAIN", arm)))
            for mode in ("direct", "replay"):
                self.assertEqual([row["index"] for row in record[mode]["records"]], list(range(320)))
                self.assertEqual([row["id"] for row in record[mode]["records"]], expected[arm])



    def test_20_training_tensor_fingerprint_covers_the_second_half_and_order(self):
        rows = data.rows("TRAIN", "union")
        original = evidence.training_tensors_fingerprint(rows)
        self.assertNotEqual(original, evidence.training_tensors_fingerprint(rows[64:] + rows[:64]))
        for bad in (rows[:64], rows * 2, rows[:-1] + data.rows("REGRESSION", "union")[:1]):
            with self.assertRaisesRegex(ValueError, "TRAIN-only tensor"):
                evidence.training_tensors_fingerprint(bad)

    def test_21_expected_gate_set_matches_reconstructed_fixture(self):
        self.assertEqual(set(science.manifest()["primary_gate"]), set(self.summary["gates"]))
        self.assertTrue(all(science.manifest()["primary_gate"].values()))
        self.assertTrue(science.manifest()["nonpadding_tokens_matched"])

    def test_22_position_dependent_roundoff_requires_matched_train_slots(self):
        # A single 128-row TRAIN call makes duplicates differ by one ULP.
        # Two actual 64-row calls must preserve both independent outputs.
        for arm in selector.ARMS:
            model = FixtureSelector(selector.SEEDS[0], arm)
            original = model.forward
            calls = []

            def positioned(tokens):
                values = original(tokens)
                calls.append(tokens.tolist())
                tail = values[64:, 10]
                tail.copy_(torch.nextafter(tail, torch.zeros_like(tail)))
                return values

            train = data.rows("TRAIN", arm)
            if arm in evidence.CONTROLS:
                old = positioned(selector.encode_commands([r["text"] for r in train]))
                self.assertNotEqual(old[0].tolist(), old[64].tolist())
                calls.clear()
            with patch.object(model, "forward", positioned):
                value = science.evaluate(model, arm)
            self.assertEqual(value["batch_rows"], [64, 64, 64, 128])
            expected = [train[:64], train[64:], data.rows("REGRESSION", arm), data.rows("CONFIRMATION", arm)]
            self.assertEqual(calls, [selector.encode_commands([r["text"] for r in batch]).tolist()
                                     for batch in expected])
            self.assertEqual(len(evidence._evaluation(value, evidence.evaluation_rows(arm), arm)), 320)

    def test_23_second_forward_one_ulp_drift_rejected_before_more_fits(self):
        model = FixtureSelector(selector.SEEDS[0], "repeat_b")
        original = model.forward
        calls = []

        def changed(tokens):
            values = original(tokens)
            calls.append(len(tokens))
            if len(calls) == 2:
                values[0, 10] = math.nextafter(values[0, 10].item(), 0.0)
            return values

        with patch.object(model, "forward", changed):
            with self.assertRaisesRegex(ValueError, "positions=0,64 same_id=True same_prediction=True"):
                science.evaluate(model, "repeat_b")
        self.assertEqual(calls, [64, 64])
        self.assertFalse(model._forward_hooks)

    def test_24_real_untrained_selector_on_varied_synthetic_bytes(self):
        # Exercise the native CPU tensor path without fitting or scoring the research cohort.
        def toy(split, arm):
            size = 64 if split == "REGRESSION" else 128
            distinct = 64 if split == "TRAIN" else size
            return [dict(text=f"{split}-{i % distinct}-" + "文" * (i % 32), id=f"{split}-{i % distinct}")
                    for i in range(size)]

        with science.torch_context(), patch.object(data, "rows", toy):
            model = selector.CommandSelector(selector.SEEDS[0], "repeat_a")
            direct = science.evaluate(model, model.arm)
            restored = selector.CommandSelector(selector.SEEDS[0], model.arm)
            restored.load_state_dict(science.tensor_state(science.state_record(model)), strict=True)
            replay = science.evaluate(restored, model.arm)
            self.assertTrue(evidence.same(direct["records"], replay["records"]))
            self.assertEqual(direct["batch_rows"], [64, 64, 64, 128])
            for result in (direct, replay):
                self.assertEqual(len(evidence._evaluation(result, evidence.evaluation_rows(model.arm), model.arm)), 320)


if __name__ == "__main__":
    unittest.main()
