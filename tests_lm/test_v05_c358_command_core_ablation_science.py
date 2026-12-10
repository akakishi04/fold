"""C358 producer contracts using a perfect, explicitly artificial zero-fit toy.

All 1,152 texts are replaced with unique toy strings before any model call.
The lookup model has canonical parameter schemas but does not learn or execute
the registered neural backbone.  Its evidence remains TEST_FIXTURE and native
verification rejects it.  No optimizer or registered command fit is executed.
"""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
import copy
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import torch
from torch import nn

from fold_lm.v05 import core_ablation_selector as selector
from fold_lm.v05_benchmarks import c358_command_data as data
from fold_lm.v05_benchmarks import c358_command_evidence as evidence
from fold_lm.v05_benchmarks import model_c358_command_core_ablation as science

FIXTURE_HEAD = "a" * 40
FIXTURE_PINS = {name: "b" * 40 for name in science.OWN}
_REGISTERED_DATASET = data.dataset


def toy_dataset():
    """Preserve complete metadata/class/group counts but replace every text."""
    rows = copy.deepcopy(_REGISTERED_DATASET())
    for index, row in enumerate(rows):
        row["text"] = f"toy-{index:04d}"
    return rows


@contextmanager
def toy_corpus():
    rows = toy_dataset()
    with patch.object(data, "dataset", return_value=rows):
        yield rows


class FixtureCore(nn.Module):
    def forward(self, value):
        return value


class FixtureSelector(nn.Module):
    """A test-only lookup with observable owner/core calls and canonical shapes."""

    events = []
    next_owner = 0
    forced = None

    def __init__(self, seed, arm):
        super().__init__()
        self.seed, self.arm = seed, arm
        self.owner = type(self).next_owner
        type(self).next_owner += 1
        self.lookup = {row["text"]: row for row in evidence.evaluation_rows()}
        if not all(text.startswith("toy-") for text in self.lookup):
            raise AssertionError("fixture attempted to evaluate registered command text")
        for name, shape in evidence.registered_state_shapes(arm).items():
            parent = self
            components = name.split(".")
            for component in components[:-1]:
                if not hasattr(parent, component):
                    parent.add_module(component, FixtureCore() if component == "core" else nn.Module())
                parent = getattr(parent, component)
            value = torch.zeros(shape, dtype=torch.float64)
            value.reshape(-1)[0] = seed / 1_000_000.0
            parent.register_parameter(components[-1], nn.Parameter(value))
        self.core_repeats = 4
        type(self).events.append(("construct", self.owner, seed, arm))

    def forward(self, tokens):
        type(self).events.append(("forward", self.owner, self.seed, self.arm, len(tokens)))
        result = torch.full((len(tokens), 11), -5.0, dtype=torch.float64)
        for index, encoded in enumerate(tokens.tolist()):
            text = bytes(value for value in encoded if value < 256).decode("utf-8")
            row = self.lookup[text]
            label = self.forced if self.forced is not None else row["label"]
            mentioned = row["mentioned_operation"] if label == "NOOP" else label
            result[index, selector.LABELS.index(label)] = 5.0
            result[index, 5 + int(label != "NOOP")] = 5.0
            result[index, 7 + selector.MENTIONED_LABELS.index(mentioned)] = 5.0
        if self.arm == "full":
            for _ in range(self.core_repeats):
                result = self.backbone.core(result)
        return result

    def load_state_dict(self, state_dict, strict=True, assign=False):
        type(self).events.append(("load", self.owner, self.seed, self.arm, strict))
        return super().load_state_dict(state_dict, strict=strict, assign=assign)


def forbidden(*_args, **_kwargs):
    raise AssertionError("software fixture entered forbidden training or neural verification")


@contextmanager
def fixture_run(folder):
    """Keep the same toy data/manifest patched while callers inspect evidence."""
    FixtureSelector.events, FixtureSelector.next_owner = [], 0
    with toy_corpus(), patch.object(selector, "CommandSelector", FixtureSelector), \
            patch.object(selector, "train_selector", forbidden), patch.object(torch.optim, "Adam", forbidden):
        summary = science.run(folder, commit_sha=FIXTURE_HEAD, source_pins=FIXTURE_PINS, zero_fit=True)
        yield summary, list(FixtureSelector.events)


class C358CommandCoreAblationScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="c358-zero-fit-science-")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.folder = Path(cls.temp.name)
        with fixture_run(cls.folder) as result:
            cls.summary, cls.events = result

    def test_01_manifest_and_cases_are_data_only_and_keep_primary_scope(self):
        with patch.object(selector, "CommandSelector", forbidden), patch.object(torch, "tensor", forbidden), \
                patch.object(nn.Module, "__call__", forbidden):
            manifest, rows = science.manifest(), science.cases()
        self.assertEqual(Counter(row["split"] for row in rows), data.EXPECTED_ROWS)
        self.assertEqual(manifest["dataset_sha256"], evidence.digest(rows))
        self.assertIn("FRESH_FRAME", manifest["primary_comparison"])
        self.assertFalse(manifest["parameter_budget_matched"])
        self.assertFalse(manifest["compute_budget_matched"])
        self.assertFalse(manifest["cold_semantics_taught"])
        self.assertFalse(manifest["gate_f_candidate"])
        self.assertFalse(manifest["automatic_operation_adoption"])

    def test_02_work_inventory_is_ten_fits_and_18_batches_per_evaluation(self):
        work = science.work_inventory()
        self.assertEqual(work["selector_model_constructions"], 30)
        self.assertEqual(work["training_optimizer_steps"], 4000)
        self.assertEqual(work["training_row_presentations"], 1_024_000)
        self.assertEqual(work["training_core_calls"], 8000)
        self.assertEqual(work["direct_evaluation_forwards"], 180)
        self.assertEqual(work["direct_evaluation_rows"], 11_520)
        self.assertEqual(work["direct_evaluation_core_calls"], 360)
        self.assertEqual(work["saved_replay_forwards"], 180)
        self.assertEqual(work["saved_replay_rows"], 11_520)
        self.assertEqual(work["saved_replay_core_calls"], 360)
        train_tokens = sum(len(r["text"].encode("utf-8")) + 2 for r in data.rows("TRAIN"))
        self.assertEqual(work["training_nonpadding_tokens"], 4000 * train_tokens)
        for key in ("parent_weight_loads", "memory_dispatches", "saved_verifier_neural_forwards"):
            self.assertEqual(work[key], 0)

    def test_03_per_arm_state_shapes_and_allocations_agree(self):
        for arm in selector.ARMS:
            shapes = science.registered_state_shapes(arm)
            self.assertEqual({k: tuple(v) for k, v in shapes.items()}, selector.shape_registry(arm))
            self.assertEqual(sum(math.prod(v) for v in shapes.values()), selector.PARAMETERS[arm])
            self.assertEqual(evidence.parameter_usage(arm), selector.parameter_usage(arm))
        self.assertFalse(any(k.startswith("backbone.core.") for k in science.registered_state_shapes("gru_only")))

    def test_04_per_arm_float_json_state_round_trips_exactly(self):
        with toy_corpus():
            for arm in selector.ARMS:
                model = FixtureSelector(selector.SEEDS[0], arm)
                record = science.state_record(model)
                tensors = science.tensor_state(record, arm)
                self.assertEqual(evidence.state_fingerprint(record, arm), selector.model_fingerprint(model))
                self.assertEqual(selector.tensor_fingerprint(tensors), evidence.state_fingerprint(record, arm))
                self.assertTrue(all(v.dtype == torch.float64 and v.device.type == "cpu" for v in tensors.values()))
                with self.assertRaises(ValueError):
                    science.tensor_state(record, "gru_only" if arm == "full" else "full")

    def test_05_training_digest_binds_all_256_toy_rows_and_supervision(self):
        with toy_corpus():
            rows = data.rows("TRAIN")
            tensors = selector.training_tensors([r["text"] for r in rows], [r["label"] for r in rows],
                                                [r["mentioned_operation"] for r in rows])
            original = evidence.training_tensors_fingerprint(rows)
            self.assertEqual(original, selector.tensor_fingerprint(tensors))
            self.assertNotEqual(original, evidence.training_tensors_fingerprint(rows[128:] + rows[:128]))
            with self.assertRaises(ValueError):
                evidence.training_tensors_fingerprint(rows[:128])

    def test_06_complete_zero_fit_output_is_explicitly_not_science(self):
        self.assertEqual(self.summary["status"], "TEST_FIXTURE")
        self.assertTrue(self.summary["test_fixture"])
        self.assertFalse(self.summary["scientific_execution_valid"])
        for name in ("training_optimizer_steps", "optimizer_creations", "trained_selector_owners", "training_core_calls"):
            self.assertEqual(self.summary["work"][name], 0)
        self.assertEqual({p.name for p in self.folder.iterdir()}, set(science.OUTPUTS))

    def test_07_default_verification_rejects_real_fixture_evidence(self):
        with toy_corpus(), self.assertRaisesRegex(ValueError, "rejects zero-fit"):
            evidence.verify_output(self.folder, expected_commit_sha=FIXTURE_HEAD, source_pins=FIXTURE_PINS)

    def test_08_actual_fixture_constructors_forwards_and_loads_have_exact_owners(self):
        constructs = [event for event in self.events if event[0] == "construct"]
        forwards = [event for event in self.events if event[0] == "forward"]
        loads = [event for event in self.events if event[0] == "load"]
        expected = [(seed, arm) for seed in selector.SEEDS for arm in selector.ARMS]
        self.assertEqual(len(constructs), 30)
        self.assertEqual([(e[2], e[3]) for e in constructs], expected * 3)
        self.assertEqual(len(forwards), 360)
        self.assertEqual(sum(e[4] for e in forwards), 23_040)
        self.assertEqual(len(loads), 20)  # 10 explicit initial common copies, then 10 final reloads.
        self.assertTrue(all(e[4] is True for e in loads))
        self.assertEqual([(e[2], e[3]) for e in loads if e[1] >= 20], expected)

    def test_09_both_training_owners_exist_before_either_paired_evaluation(self):
        for seed in selector.SEEDS:
            training = [index for index, event in enumerate(self.events)
                        if event[0] == "construct" and 10 <= event[1] < 20 and event[2] == seed]
            direct = [index for index, event in enumerate(self.events)
                      if event[0] == "forward" and 10 <= event[1] < 20 and event[2] == seed]
            self.assertEqual(len(training), 2)
            self.assertTrue(max(training) < min(direct))
        first_forward = next(i for i, event in enumerate(self.events) if event[0] == "forward")
        self.assertEqual(sum(e[0] == "construct" for e in self.events[:first_forward]), 12)
        first_replay = next(i for i, e in enumerate(self.events) if e[0] == "construct" and e[1] == 20)
        self.assertEqual(sum(e[0] == "forward" for e in self.events[:first_replay]), 180)

    def test_10_perfect_toy_does_not_satisfy_fit_or_comparative_margin(self):
        self.assertTrue(self.summary["absolute_readiness"])
        self.assertFalse(self.summary["comparative_gate_pass"])
        self.assertFalse(self.summary["gates"]["both_arms_fit_train_every_seed"])
        self.assertFalse(self.summary["gates"]["fresh_macro_gain_at_least_two_points"])
        self.assertEqual(self.summary["paired_comparison"]["pooled"]["difference"], 0)
        self.assertEqual(self.summary["paired_comparison"]["interpretation"], "fixed_recipe_trainability_confounded")

    def test_11_evaluation_keeps_wrong_model_decisions_without_gold_repair(self):
        with toy_corpus():
            model = FixtureSelector(selector.SEEDS[0], "gru_only")
            model.forced = "ASSERT"
            before = selector.model_fingerprint(model)
            result = science.evaluate(model, "gru_only")
        self.assertEqual({r["prediction"] for r in result["records"]}, {"ASSERT"})
        self.assertEqual(result["work"]["core_calls"], 0)
        self.assertEqual(before, selector.model_fingerprint(model))
        self.assertEqual(result["batch_rows"], [64] * 18)

    def test_12_claims_and_resources_do_not_overstate_the_ablation(self):
        for key in ("automatic_operation_adoption", "memory_integration", "gate_f_passed", "c357_verdict_changed",
                    "parent_weight_loading", "general_language", "parameter_matched", "compute_matched",
                    "pure_core_causal_proof", "superiority_population_significance", "cold_phrase_semantics_taught"):
            self.assertIs(self.summary["claims"][key], False)
        resources = self.summary["resources"]
        self.assertFalse(resources["isolated_per_arm_peak_ram_measured"])
        self.assertEqual(resources["memory_scope"], selector.MEMORY_SCOPE)
        for arm in selector.ARMS:
            self.assertEqual(len(resources["per_arm"][arm]), 5)
            self.assertTrue(all(r["optimizer_state_logical_bytes"] == 0 for r in resources["per_arm"][arm]))

    def test_13_saved_verifier_uses_no_neural_entry_or_optimizer(self):
        with toy_corpus(), patch.object(selector, "CommandSelector", forbidden), \
                patch.object(nn.Module, "__call__", forbidden), patch.object(torch, "tensor", forbidden), \
                patch.object(torch, "load", forbidden), patch.object(torch, "save", forbidden), \
                patch.object(torch.optim, "Adam", forbidden):
            result = evidence.verify_output(self.folder, expected_commit_sha=FIXTURE_HEAD,
                                            source_pins=FIXTURE_PINS, allow_test_fixture=True)
        self.assertEqual(result, self.summary)

    def test_14_native_consumer_rejects_the_real_producer_fixture(self):
        from tools import c358_execution as executor
        self.assertEqual(self.summary["experiment_id"], executor.EXPERIMENT_ID)
        with self.assertRaises(ValueError):
            executor.validate_scientific_summary(self.summary, head=FIXTURE_HEAD, source_pins=FIXTURE_PINS)

    def test_15_retained_outputs_cannot_be_silently_overwritten(self):
        before = {name: (self.folder / name).read_bytes() for name in science.OUTPUTS}
        with self.assertRaisesRegex(ValueError, "cannot be overwritten"):
            science.run(self.folder, commit_sha=FIXTURE_HEAD, source_pins=FIXTURE_PINS, zero_fit=True)
        self.assertEqual(before, {name: (self.folder / name).read_bytes() for name in science.OUTPUTS})

    def test_16_invalid_identity_stops_before_model_work_or_output(self):
        with patch.object(selector, "CommandSelector", forbidden):
            for head, pins in (("not-a-commit", FIXTURE_PINS), (FIXTURE_HEAD, {})):
                with tempfile.TemporaryDirectory() as folder:
                    with self.assertRaises(ValueError):
                        science.run(folder, commit_sha=head, source_pins=pins, zero_fit=True)
                    self.assertEqual(list(Path(folder).iterdir()), [])

    def test_17_malformed_outputs_are_errors_and_evaluation_hooks_are_removed(self):
        with toy_corpus():
            model = FixtureSelector(selector.SEEDS[0], "gru_only")
            for value in (torch.zeros((64, 5), dtype=torch.float64),
                          torch.full((64, 11), float("nan"), dtype=torch.float64)):
                with patch.object(model, "forward", lambda _tokens: value):
                    with self.assertRaisesRegex(ValueError, "finite evaluation batch"):
                        science.evaluate(model, "gru_only")
                self.assertFalse(model._forward_hooks)

    def test_18_actual_core_work_is_enforced_and_counting_hooks_are_removed(self):
        with toy_corpus():
            model = FixtureSelector(selector.SEEDS[0], "full")
            model.core_repeats = 3
            with self.assertRaisesRegex(ValueError, "actual per-batch core call"):
                science.evaluate(model, "full")
            self.assertFalse(model._forward_hooks)
            self.assertFalse(model.backbone.core._forward_hooks)

    def test_19_torch_context_restores_rng_and_threads_after_failure(self):
        threads, state = torch.get_num_threads(), torch.random.get_rng_state().clone()
        with self.assertRaisesRegex(RuntimeError, "test interruption"):
            with science.torch_context():
                torch.manual_seed(123)
                torch.rand(2)
                raise RuntimeError("test interruption")
        self.assertEqual(torch.get_num_threads(), threads)
        self.assertTrue(torch.equal(torch.random.get_rng_state(), state))

    def test_20_direct_and_replay_use_identical_complete_row_and_batch_order(self):
        evaluations = evidence.read_json(self.folder, "command-evaluations.json")[0]["records"]
        with toy_corpus():
            expected = [r["id"] for r in evidence.evaluation_rows()]
            token_count = sum(len(r["text"].encode("utf-8")) + 2 for r in evidence.evaluation_rows())
        for record in evaluations:
            for mode in ("direct", "replay"):
                actual = record[mode]
                self.assertEqual([r["index"] for r in actual["records"]], list(range(1152)))
                self.assertEqual([r["id"] for r in actual["records"]], expected)
                self.assertEqual(actual["batch_rows"], [64] * 18)
                self.assertEqual(actual["work"]["nonpadding_tokens"], token_count)
                self.assertEqual(actual["work"]["core_calls"], 72 if record["arm"] == "full" else 0)
            self.assertEqual(record["replay_max_abs_error"], 0.0)

    def test_21_default_path_dispatches_preconstructed_pair_and_train_only_arguments(self):
        class EndOfDispatch(RuntimeError):
            pass

        calls = []

        def intercepted(texts, labels, mentioned, seed, arm, *, steps, model_factory, emit):
            model = model_factory(seed, arm)
            calls.append((texts, labels, mentioned, seed, arm, steps, model.owner))
            if arm == "gru_only":
                raise EndOfDispatch("software dispatch checked; no fit")
            return model, science._zero_fit_receipt(model, seed, arm, data.rows("TRAIN"))

        FixtureSelector.events, FixtureSelector.next_owner = [], 0
        with tempfile.TemporaryDirectory() as folder, toy_corpus(), \
                patch.object(selector, "CommandSelector", FixtureSelector), \
                patch.object(selector, "train_selector", intercepted), patch.object(torch.optim, "Adam", forbidden):
            with self.assertRaisesRegex(EndOfDispatch, "no fit"):
                science.run(folder, commit_sha=FIXTURE_HEAD, source_pins=FIXTURE_PINS)
            rows = data.rows("TRAIN")
        self.assertEqual([(c[3], c[4], c[5], c[6]) for c in calls],
                         [(selector.SEEDS[0], "full", 400, 10), (selector.SEEDS[0], "gru_only", 400, 11)])
        for texts, labels, mentioned, *_ in calls:
            self.assertEqual(texts, [r["text"] for r in rows])
            self.assertEqual(labels, [r["label"] for r in rows])
            self.assertEqual(mentioned, [r["mentioned_operation"] for r in rows])
            self.assertTrue(all(text.startswith("toy-") for text in texts))

    def test_22_default_path_rejects_unselected_route_mutation_before_evaluation(self):
        def changed(texts, labels, mentioned, seed, arm, *, steps, model_factory, emit):
            model = model_factory(seed, arm)
            receipt = science._zero_fit_receipt(model, seed, arm, data.rows("TRAIN"))
            with torch.no_grad():
                model.backbone.core.module_set._modules["1"].up.bias.add_(1)
            receipt["final_sha256"] = selector.model_fingerprint(model)
            receipt["final_common_sha256"] = selector.common_fingerprint(model)
            return model, receipt

        FixtureSelector.events, FixtureSelector.next_owner = [], 0
        with tempfile.TemporaryDirectory() as folder, toy_corpus(), \
                patch.object(selector, "CommandSelector", FixtureSelector), \
                patch.object(selector, "train_selector", changed), patch.object(torch.optim, "Adam", forbidden):
            with self.assertRaisesRegex(ValueError, "inactive intent rows or unselected route changed"):
                science.run(folder, commit_sha=FIXTURE_HEAD, source_pins=FIXTURE_PINS)
        self.assertFalse(any(e[0] == "forward" for e in FixtureSelector.events))

    def test_23_fixture_flags_and_callback_types_are_validated_before_outputs(self):
        with patch.object(selector, "CommandSelector", forbidden):
            for extra in ({"zero_fit": 1}, {"zero_fit": "yes"}, {"emit": 1}):
                with tempfile.TemporaryDirectory() as folder:
                    with self.assertRaises(ValueError):
                        science.run(folder, commit_sha=FIXTURE_HEAD, source_pins=FIXTURE_PINS, **extra)
                    self.assertEqual(list(Path(folder).iterdir()), [])

    def test_24_manifest_gate_names_equal_saved_decision_and_fit_miss_is_not_invalid(self):
        self.assertEqual(set(science.manifest()["primary_gate"]), set(self.summary["gates"]))
        self.assertTrue(all(science.manifest()["primary_gate"].values()))
        self.assertIn("remains valid", science.manifest()["fit_qualification_miss"])
        with toy_corpus():
            models = evidence.read_json(self.folder, "selector-models.json")[0]["records"]
        for index in range(0, len(models), 2):
            self.assertEqual(evidence.common_state(models[index]["initial"]),
                             evidence.common_state(models[index + 1]["initial"]))
        self.assertTrue(self.summary["models"]["unused_route_parameters_unchanged"])
