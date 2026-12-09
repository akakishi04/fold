"""C355 orchestration contracts using an explicitly labelled zero-fit toy.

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

from fold_lm.v05 import factored_command_selector as selector
from fold_lm.v05_benchmarks import c355_command_data as data
from fold_lm.v05_benchmarks import c355_command_evidence as evidence
from fold_lm.v05_benchmarks import model_c355_factored_commands as science

FIXTURE_HEAD = "a" * 40
FIXTURE_PINS = {name: "b" * 40 for name in science.OWN}


class FixtureSelector(nn.Module):
    """Test-only table predictor; never passed to a native C355 scientific fit."""

    events = []
    forced = None

    def __init__(self, seed, arm):
        super().__init__()
        self.seed, self.arm = seed, arm
        self.lookup = {row["text"]: row for row in data.dataset()}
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


class C355FactoredCommandsScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="c355-zero-fit-science-")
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
        self.assertEqual(len(cases), 256)
        self.assertEqual(manifest["dataset_sha256"], evidence.digest(cases))
        self.assertEqual(manifest["memory_trajectory_count"], 0)
        self.assertFalse(manifest["regression_is_fresh_holdout"])

    def test_02_registered_work_matches_fifteen_fixed_fits_and_three_split_evaluations(self):
        work = science.work_inventory()
        owners = len(selector.ARMS) * len(selector.SEEDS)
        train_rows = data.rows("TRAIN")
        self.assertEqual(work["training_optimizer_steps"], owners * selector.STEPS)
        self.assertEqual(work["training_row_presentations"], owners * selector.STEPS * len(train_rows))
        self.assertEqual(work["training_nonpadding_tokens"], owners * selector.STEPS *
                         sum(len(row["text"].encode("utf-8")) + 2 for row in train_rows))
        self.assertEqual(work["direct_evaluation_forwards"], owners * len(data.SPLITS))
        self.assertEqual(work["direct_evaluation_rows"], owners * len(data.dataset()))
        self.assertEqual(work["selector_model_constructions"], owners * 3)
        self.assertEqual(work["parent_weight_loads"], 0)
        self.assertEqual(work["memory_dispatches"], 0)

    def test_03_registered_state_abi_and_active_coordinate_inventories_are_distinct(self):
        self.assertEqual(sum(math.prod(shape) for shape in science.registered_state_shapes().values()), selector.PARAMETERS)
        self.assertEqual(science.registered_state_shapes()["backbone.decoder.weight"], [11, 16])
        for arm in selector.ARMS:
            self.assertEqual(evidence.parameter_usage(arm), selector.parameter_usage(arm))
        self.assertEqual([evidence.parameter_usage(arm)["backbone_plus_active_head_parameters"] for arm in selector.ARMS],
                         [9221, 9289, 9238])

    def test_04_saved_float_state_fingerprint_and_strict_tensor_reload_agree(self):
        model = FixtureSelector(selector.SEEDS[0], "flat")
        record = science.state_record(model)
        self.assertEqual(evidence.state_fingerprint(record), selector.model_fingerprint(model))
        tensors = science.tensor_state(record)
        self.assertEqual(selector.tensor_fingerprint(tensors), evidence.state_fingerprint(record))
        self.assertTrue(all(value.dtype == torch.float64 and value.device.type == "cpu" for value in tensors.values()))

    def test_05_data_only_training_digest_binds_tokens_and_all_supervision(self):
        rows = data.rows("TRAIN")
        tensors = selector.training_tensors([row["text"] for row in rows], [row["label"] for row in rows],
                                            [row["mentioned_operation"] for row in rows])
        self.assertEqual(evidence.training_tensors_fingerprint(rows), selector.tensor_fingerprint(tensors))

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
        self.assertEqual(kinds.count("forward"), 90)
        self.assertEqual(kinds.count("reload"), 15)
        self.assertEqual(sum(event[3] for event in self.events if event[0] == "forward"), 7680)
        self.assertTrue(all(event[3] is True for event in self.events if event[0] == "reload"))

    def test_09_initial_audits_precede_owner_evaluation_and_final_reload_phase(self):
        self.assertTrue(all(event[0] == "construct" for event in self.events[:15]))
        first_reload = next(index for index, event in enumerate(self.events) if event[0] == "reload")
        before = self.events[:first_reload]
        self.assertEqual(sum(event[0] == "forward" for event in before), 45)
        self.assertEqual(sum(event[0] == "construct" for event in before), 31)
        reloaded = [(event[1], event[2]) for event in self.events if event[0] == "reload"]
        self.assertEqual(reloaded, [(seed, arm) for seed in selector.SEEDS for arm in selector.ARMS])

    def test_10_correctness_and_superiority_are_separate_even_for_perfect_toy(self):
        self.assertTrue(self.summary["absolute_readiness"])
        self.assertFalse(self.summary["comparative_gate_pass"])
        self.assertTrue(self.summary["paired_comparison"]["flat_aux_confirmation_ceiling"])
        self.assertEqual(self.summary["paired_comparison"]["pooled_difference"], 0)

    def test_11_evaluation_preserves_wrong_decisions_without_gold_repair(self):
        model = FixtureSelector(selector.SEEDS[0], "flat")
        model.forced = "ASSERT"
        before = selector.model_fingerprint(model)
        result = science.evaluate(model, "flat")
        self.assertEqual({row["prediction"] for row in result["records"]}, {"ASSERT"})
        self.assertTrue(any(row["label"] == "NOOP" for row in data.dataset()))
        self.assertEqual(before, selector.model_fingerprint(model))
        self.assertEqual(result["work"]["forward_calls"], 3)

    def test_12_native_summary_scope_never_claims_memory_or_population_adoption(self):
        for name in ("automatic_operation_adoption", "memory_integration", "full_session_noop_state_preservation",
                     "gate_f_passed", "c354_verdict_changed", "parent_weight_loading", "general_language",
                     "pure_factorization_causal_proof", "superiority_population_significance"):
            self.assertIs(self.summary["claims"][name], False)

    def test_13_saved_verification_uses_no_neural_tensor_or_optimizer_entry(self):
        with patch.object(selector, "CommandSelector", forbidden), patch.object(nn.Module, "__call__", forbidden), \
             patch.object(torch, "tensor", forbidden), patch.object(torch, "load", forbidden), \
             patch.object(torch, "save", forbidden), patch.object(torch.optim, "Adam", forbidden):
            result = evidence.verify_output(self.folder, expected_commit_sha=FIXTURE_HEAD,
                                            source_pins=FIXTURE_PINS, allow_test_fixture=True)
        self.assertEqual(result, self.summary)

    def test_14_native_executor_rejects_actual_scientific_runner_fixture_return(self):
        from tools import c355_execution as executor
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
        model = FixtureSelector(selector.SEEDS[0], "flat")
        with patch.object(model, "forward", lambda tokens: torch.zeros((len(tokens), 5), dtype=torch.float64)):
            with self.assertRaisesRegex(ValueError, "finite evaluation batch"):
                science.evaluate(model, "flat")

    def test_18_torch_context_restores_rng_threads_even_after_failure(self):
        threads, state = torch.get_num_threads(), torch.random.get_rng_state().clone()
        with self.assertRaisesRegex(RuntimeError, "test-only interruption"):
            with science.torch_context():
                torch.manual_seed(123)
                torch.rand(2)
                raise RuntimeError("test-only interruption")
        self.assertEqual(torch.get_num_threads(), threads)
        self.assertTrue(torch.equal(torch.random.get_rng_state(), state))


if __name__ == "__main__":
    unittest.main()
