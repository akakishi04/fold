"""Software tests using explicit toy predictors and the real accepted memory runtime.

These tests never restore an accepted scientific checkpoint or rerun C350/C223.
The toy text parser is a test double, not a proposed production semantic adapter.
"""
from __future__ import annotations

import copy
from dataclasses import fields
import inspect
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import torch
from torch import nn

from fold_lm.v05_benchmarks import model_c352_text_memory_connection as pilot


class ToyText(nn.Module):
    def __init__(self, force=None):
        super().__init__()
        self.register_buffer("identity", torch.tensor([352.0], dtype=torch.float64))
        self.force = force
        self.seen = []

    def forward(self, tokens, tasks):
        output = torch.full((len(tokens), 256), -8.0, dtype=torch.float64)
        self.seen.append(tokens.detach().clone())
        for i, row in enumerate(tokens):
            text = bytes(x for x in row.tolist() if x < 256).decode("utf-8")
            first, second, query = text.split(";")
            values = dict(item.split("=") for item in (first, second))
            wanted = ord(values[query[:-1]]) if self.force is None else self.force
            output[i, wanted] = 8.0
        return output


class ToyWriter(nn.Module):
    def __init__(self, forced=None):
        super().__init__()
        self.forced = forced
        self.calls = 0

    def forward(self, x):
        self.calls += 1
        out = torch.full((len(x), 6), -9.0)
        for i, row in enumerate(x):
            result = int(row[:2].argmax()) * 3 + int(row[2].item()) + 1
            out[i, result if self.forced is None else self.forced] = 9.0
        return out


class ToyCoverage(nn.Module):
    def forward(self, x):
        out = torch.full((len(x), 4), -9.0)
        for i, row in enumerate(x):
            target = 3 if not row[4] else 1 if row[3] else 0 if row[2] else 2
            out[i, target] = 9.0
        return out


class ToySelector(nn.Module):
    def forward(self, x):
        return x[:, :2] * 10


class ToyReader(nn.Module):
    def forward(self, x):
        out = torch.full((len(x), 3), -9.0)
        for i, row in enumerate(x):
            out[i, 0 if row[0] < -.05 else 2 if row[0] > .05 else 1] = 9.0
        return out


def toy_stacks():
    return tuple(dict(writer=ToyWriter(), coverage=ToyCoverage(),
                      selector=ToySelector(), reader=ToyReader()) for _ in range(3))


class C352TextMemoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_threads = torch.get_num_threads()
        torch.set_num_threads(2)
        cls.fixture = [pilot.cases()[0], pilot.cases()[-1]]
        cls.texts = {seed: ToyText() for seed in pilot.TEXT_SEEDS}
        cls.stacks = toy_stacks()
        cls.bundle = pilot.evaluate(cls.texts, cls.stacks, fixture=cls.fixture)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.old_threads)

    def test_01_prospective_inventory_and_separate_stress(self):
        rows = pilot.cases()
        self.assertEqual(sum(r["stratum"] == "primary" for r in rows), 96)
        self.assertEqual(sum(r["stratum"] == "original6_stress" for r in rows), 24)
        for row in rows:
            self.assertNotEqual(*row["initial"])
            self.assertNotEqual(*row["replacement"])
            self.assertEqual(row["initial"][0], row["replacement"][0])
            self.assertNotEqual(row["initial"][1], row["replacement"][1])
        work = pilot.work_inventory()
        self.assertEqual(work["text_rows"], len(rows) * 2 * 2 * 5)
        self.assertEqual(work["trajectories"], len(rows) * 3 * 6)
        self.assertFalse(work["full_memory_cartesian_product_tested"])

    def test_02_all_prompts_fit_without_truncation_including_japanese_six(self):
        lengths = []
        for row in pilot.cases():
            for phase in ("initial", "replacement"):
                event = pilot.observation(row, phase)
                for prompt in pilot.observation_prompts(event):
                    tokens = pilot.encode_prompt(prompt)
                    lengths.append(len(prompt.encode("utf-8")) + 2)
                    self.assertEqual(tokens.shape, (64,))
                    self.assertEqual(bytes(v for v in tokens.tolist() if v < 256).decode("utf-8"), prompt)
        self.assertEqual(max(lengths), 63)
        with self.assertRaisesRegex(ValueError, "overflow"):
            pilot.encode_prompt("a" * 63)

    def test_03_candidate_observation_abi_has_no_gold_or_future_query(self):
        self.assertEqual([x.name for x in fields(pilot.Observation)], ["text", "names", "source_id"])
        self.assertEqual(list(inspect.signature(pilot.extract_values).parameters), ["model", "event"])
        event = pilot.observation(self.fixture[0], "initial")
        self.assertEqual(pilot.observation_prompts(event), ("aa=0;bb=1;aa=", "aa=0;bb=1;bb="))
        with self.assertRaises(ValueError):
            pilot.Observation("aa=0", ("aa", "aa"), "source")

    def test_04_ascii_bytes_map_to_existing_writer_semantics(self):
        for role in range(2):
            for byte, semantic in zip((48, 49, 50), (-1, 0, 1), strict=True):
                row = pilot.descriptor(byte, role)
                self.assertEqual(row.dtype, torch.float32)
                self.assertEqual(row.tolist(), [[float(role == 0), float(role == 1), float(semantic), 1., 1.]])
        for unsupported in (0, 1, 2, 47, 51, 255):
            self.assertIsNone(pilot.descriptor(unsupported, 0))

    def test_05_full256_argmax_is_not_filtered_or_repaired(self):
        event = pilot.observation(self.fixture[0], "initial")
        record = pilot.extract_values(ToyText(force=255), event)
        self.assertEqual(record["predictions"], [255, 255])
        writer = ToyWriter()
        self.assertEqual(pilot.writer_prediction(writer, 255, 0)["status"], "UNSUPPORTED_VALUE_BYTE")
        self.assertEqual(writer.calls, 0)

    def test_06_malformed_text_and_writer_logits_are_invalid(self):
        class Bad(nn.Module):
            def forward(self, *args):
                return torch.full((2, 256), float("nan"))
        with self.assertRaisesRegex(ValueError, "full256"):
            pilot.extract_values(Bad(), pilot.observation(self.fixture[0], "initial"))
        with self.assertRaisesRegex(ValueError, "Writer output"):
            pilot.writer_prediction(Bad(), 48, 0)

    def test_07_complete_toy_connection_uses_real_memory_and_passes(self):
        self.assertEqual(self.bundle["summary"]["scientific_status"], "PASS")
        self.assertEqual(self.bundle["summary"]["trajectories"], 36)
        self.assertEqual(self.bundle["summary"]["current_queries"], 360)
        self.assertEqual(self.bundle["summary"]["stale_queries"], 288)
        self.assertTrue(all(row["score"]["exact_pass"] for row in self.bundle["results"]))

    def test_08_commit_and_correction_preserve_actual_semantic_clock(self):
        world = self.bundle["results"][0]["result"]
        self.assertEqual([r["clocks"] for r in world["snapshots"]],
                         [[2, 2, 2, 0], [2, 2, 2, 1], [4, 4, 4, 1], [5, 5, 5, 1], [6, 5, 5, 1]])
        self.assertEqual(world["snapshots"][0]["numeric_status"], "HOT_REQUIRED")
        self.assertEqual(world["snapshots"][1]["numeric_status"], "SUPPORTED")
        self.assertEqual(world["snapshots"][2]["records"][1]["relation"], "beta-class-2")
        self.assertEqual(world["snapshots"][3]["tombstones"], [["project", "beta"]])
        self.assertEqual(world["snapshots"][4]["ended_scopes"], ["project"])

    def test_09_future_replacement_is_not_extracted_before_initial_reads(self):
        events = []
        original = pilot.World.snapshot
        def observed(world, label):
            events.append(label)
            return original(world, label)
        def extract(event):
            if event.source_id.endswith(":replacement"):
                self.assertEqual(events, ["hot", "committed"] * 3)
            return pilot.extract_values(ToyText(), event)
        with patch.object(pilot.World, "snapshot", observed):
            records, _ = pilot.run_trajectory(self.fixture[0], toy_stacks(), extract)
        self.assertEqual([r["phase"] for r in records], ["initial", "replacement"])

    def test_10_subsequent_queries_do_not_reinvoke_text_encoder(self):
        for model in self.texts.values():
            self.assertEqual(len(model.seen), 4)
            self.assertTrue(all(x.shape == (2, 64) for x in model.seen))
        self.assertEqual(self.bundle["summary"]["text_forward_calls"], 20)
        self.assertEqual(self.bundle["summary"]["text_rows"], 40)
        self.assertEqual(self.bundle["summary"]["warm_raw_replay_bytes"], 0)

    def test_11_actual_forward_hooks_reconcile_every_family(self):
        measured = self.bundle["summary"]["measured_forwards"]
        self.assertEqual(measured["writer"], dict(calls=144, rows=144))
        self.assertEqual(measured["coverage"], dict(calls=360, rows=360))
        for family in ("selector", "reader"):
            self.assertEqual(measured[family], dict(calls=288, rows=288))
        self.assertTrue(all(not model._forward_hooks for model in self.texts.values()))

    def test_12_retained_old_requests_are_blocked_before_models(self):
        for row in self.bundle["results"]:
            self.assertEqual(len(row["result"]["stale"]), 8)
            self.assertTrue(all(r["status"] == "STALE_REQUEST" and r["trace"] == ["freshness"]
                                and r["bank_reads"] == 0 and r["result"] is None for r in row["result"]["stale"]))

    def test_13_unsupported_value_finishes_as_semantic_failure_without_retry(self):
        _, results = pilot.run_trajectory(self.fixture[0], toy_stacks(),
                                         lambda event: pilot.extract_values(ToyText(force=255), event))
        for result in results:
            score = pilot.score_world(self.fixture[0], result)
            self.assertEqual(score["unsupported_bytes"], 4)
            self.assertFalse(score["exact_pass"])
            self.assertEqual(result["work"]["writer_calls"], 0)
            self.assertEqual(len(result["snapshots"]), 5)
            self.assertEqual(score["stale_correct"], 8)

    def test_14_wrong_supported_value_is_not_repaired_by_memory(self):
        _, results = pilot.run_trajectory(self.fixture[0], toy_stacks(),
                                         lambda event: pilot.extract_values(ToyText(force=50), event))
        result = results[0]
        self.assertEqual(result["snapshots"][0]["decisions"][0]["result"]["answer"], 2)
        self.assertEqual(result["snapshots"][0]["records"][0]["relation"], "alpha-class-2")
        self.assertFalse(pilot.score_world(self.fixture[0], result)["exact_pass"])

    def test_15_wrong_writer_factor_is_adopted_but_internal_errors_propagate(self):
        stack = toy_stacks()[0]
        stack["writer"] = ToyWriter(forced=5)
        world = pilot.World(stack)
        world.write(pilot.observation(self.fixture[0], "initial"), (48, 49), "initial")
        self.assertEqual(world.operations[0]["proposed"]["factor"], "beta")
        self.assertEqual(world.operations[0]["proposed"]["relation"], "beta-class-2")
        self.assertEqual(world.operations[1]["status"], "OPERATION_REJECTED")
        self.assertEqual(world.bank.to_memory_state(world.state).records[0].factor_id, "beta")
        for action in ("write", "withdraw", "end_scope"):
            for message in ("non-finite H2 state", "STALE_REVISION", "unknown runtime invariant"):
                isolated = pilot.World(toy_stacks()[0])
                with self.subTest(action=action, message=message):
                    with patch.object(isolated.bank, "apply", side_effect=ValueError(message)):
                        with self.assertRaisesRegex(ValueError, message):
                            if action == "write":
                                isolated.write(pilot.observation(self.fixture[0], "initial"), (48, 49), "initial")
                            else:
                                getattr(isolated, action)()
        self.assertFalse(pilot.semantic_rejection("ASSERT", ValueError("REPLACE requires a live observed factor")))

    def test_16_pre_replacement_snapshot_is_unchanged_after_later_writes(self):
        initial = self.bundle["results"][0]["result"]["snapshots"][0]
        self.assertEqual([r["relation"] for r in initial["records"]], ["alpha-class-0", "beta-class-1"])
        self.assertEqual([r["result"]["answer"] for r in initial["decisions"]], [0, 1])

    def test_17_missing_or_duplicate_lifecycle_rows_are_invalid(self):
        for mutate in (lambda b: b["results"].pop(),
                       lambda b: b["results"].append(copy.deepcopy(b["results"][0])),
                       lambda b: b["results"][0]["result"]["snapshots"].pop()):
            broken = copy.deepcopy(self.bundle)
            mutate(broken)
            with self.assertRaises(ValueError):
                pilot.summarize(broken, fixture=self.fixture)

    def test_18_saved_prediction_and_actual_write_must_match(self):
        broken = copy.deepcopy(self.bundle)
        broken["bindings"][0]["extracted"][0]["predictions"][0] = 50
        with self.assertRaisesRegex(ValueError, "adoption"):
            pilot.summarize(broken, fixture=self.fixture)

    def test_19_fresh_saved_reconstruction_does_not_call_a_model(self):
        restored = json.loads(pilot.blob(self.bundle))
        with patch.object(nn.Module, "_call_impl", side_effect=AssertionError("model forward forbidden")):
            self.assertEqual(pilot.summarize(restored, fixture=self.fixture), restored["summary"])

    def test_20_partial_fixture_cannot_be_saved_as_complete_science(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "science"
            with self.assertRaises(ValueError):
                pilot.save_outputs(target, self.bundle)
            self.assertFalse(target.exists())

    def test_21_changed_source_or_checkpoint_input_is_rejected_before_loading(self):
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp) / "summary.json"
            parent.write_text("{}\n", encoding="utf-8")
            with patch.object(torch, "load", side_effect=AssertionError("must not load")):
                with self.assertRaisesRegex(ValueError, "C350 summary"):
                    pilot.load_native_models(parent, parent, root=temp, source_pins={})
        with self.assertRaisesRegex(ValueError, "source closure"):
            pilot.check_protected_sources(".", {}, {})

    def test_22_exact_parent_artifact_hash_size_and_duplicate_detection(self):
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp) / "summary.json"
            artifact = Path(temp) / "models.pt"
            artifact.write_bytes(b"checkpoint-fixture")
            row = dict(file="models.pt", sha256=pilot.sha_file(artifact), serialized_bytes=artifact.stat().st_size)
            self.assertEqual(pilot._checked_artifact(parent, {"artifacts": [row]}, "models.pt"), artifact)
            with self.assertRaisesRegex(ValueError, "unique"):
                pilot._checked_artifact(parent, {"artifacts": [row, row]}, "models.pt")
            artifact.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed"):
                pilot._checked_artifact(parent, {"artifacts": [row]}, "models.pt")

    def test_23_no_seed_selection_or_shared_memory_model_alias(self):
        missing = dict(self.texts)
        missing.pop(pilot.TEXT_SEEDS[-1])
        with self.assertRaisesRegex(ValueError, "cohort"):
            pilot.evaluate(missing, self.stacks, fixture=self.fixture)
        with self.assertRaisesRegex(ValueError, "distinct"):
            with pilot.counted_models(self.texts, (self.stacks[0],) * 3):
                pass

    def test_24_prepared_state_and_zero_training_are_not_gate_f_completion(self):
        plan = pilot.manifest()
        self.assertEqual(plan["authoring_state"], "PREPARED / NOT ACTIVE")
        self.assertEqual(plan["prerequisite"], "C350-VERIFICATION-BASELINE-1")
        self.assertEqual(plan["text_seeds"], list(range(350001, 350006)))
        self.assertEqual([list(row.values()) for row in plan["memory_stacks"]], [list(row) for row in pilot.MEMORY_STACKS])
        self.assertEqual(plan["work"]["training_steps"], 0)
        self.assertFalse(plan["gate_f_candidate"])
        self.assertFalse(plan["production_adoption"])
        self.assertTrue(self.bundle["summary"]["stress_does_not_override_primary"])

    def test_25_saved_observed_records_and_provenance_are_not_trusted(self):
        mutations = {
            "assumed": lambda s: s["records"][0].update(assumed=True),
            "forged source": lambda s: s["records"][0].update(source="forged"),
            "provenance kind": lambda s: s["records"][0].update(provenance_kind="assumed"),
            "provenance revision": lambda s: s["records"][0].update(provenance_revision=99),
            "provenance time": lambda s: s["records"][0].update(provenance_time=99),
            "missing records": lambda s: s.update(records=[]),
            "missing export bindings": lambda s: s.update(export_bindings=[]),
            "wrong export binding": lambda s: s["export_bindings"][0].update(factor_id="beta"),
            "missing export kinds": lambda s: s.update(export_kinds=[]),
            "wrong export clock": lambda s: s.update(export_clock=[-1, -1]),
        }
        for name, mutate in mutations.items():
            with self.subTest(name=name):
                broken = copy.deepcopy(self.bundle)
                mutate(broken["results"][0]["result"]["snapshots"][0])
                with self.assertRaisesRegex(ValueError, "contradicts adopted operations"):
                    pilot.summarize(broken, fixture=self.fixture)

    def test_26_saved_lifecycle_and_numeric_state_follow_actual_operations(self):
        mutations = {
            "negative clocks": lambda r: r["snapshots"][0].update(clocks=[-1, -2, -3, -4]),
            "bool clock": lambda r: r["snapshots"][0].update(clocks=[2, 2, 2, False]),
            "missing tombstone": lambda r: r["snapshots"][3].update(tombstones=[]),
            "missing ended scope": lambda r: r["snapshots"][4].update(ended_scopes=[]),
            "wrong commit": lambda r: r["operations"][2].update(status="NOOP"),
            "stale proposal": lambda r: r["operations"][0]["proposed"].update(expected_memory_revision=99),
            "forged proposal source": lambda r: r["operations"][0]["proposed"].update(source_id="forged"),
            "false rejection": lambda r: r["operations"][0].update(
                status="OPERATION_REJECTED", reason="ASSERT requires a fresh factor_id in scope"),
            "wrong placement": lambda r: r["snapshots"][0].update(
                numeric_status="SUPPORTED", numeric_reference_status="SUPPORTED"),
            "matching forged numeric views": lambda r: r["snapshots"][0].update(
                numeric_value=[0., 0.], numeric_reference=[0., 0.]),
        }
        for name, mutate in mutations.items():
            with self.subTest(name=name):
                broken = copy.deepcopy(self.bundle)
                mutate(broken["results"][0]["result"])
                with self.assertRaises(ValueError):
                    pilot.summarize(broken, fixture=self.fixture)

    def test_27_saved_replay_and_work_claims_require_consistent_observed_trace(self):
        mutations = {
            "nonzero raw replay": lambda r: r.update(warm_raw_replay_bytes=10),
            "bool raw replay": lambda r: r.update(warm_raw_replay_bytes=False),
            "coverage work": lambda r: r["work"].update(coverage_calls=11),
            "extra writer work": lambda r: r["work"].update(writer_calls=5),
            "missing publication": lambda r: r["work"].update(state_publications=0),
            "extra downstream trace": lambda r: r["snapshots"][0]["decisions"][0].update(
                trace=[*r["snapshots"][0]["decisions"][0]["trace"], "reader"]),
            "stale downstream work": lambda r: r["stale"][0].update(bank_reads=1),
        }
        for name, mutate in mutations.items():
            with self.subTest(name=name):
                broken = copy.deepcopy(self.bundle)
                mutate(broken["results"][0]["result"])
                with self.assertRaises(ValueError):
                    pilot.summarize(broken, fixture=self.fixture)

    def test_28_all_wrong_writer_classes_remain_valid_semantic_negatives(self):
        for forced in range(6):
            with self.subTest(forced=forced):
                stacks = toy_stacks()
                for stack in stacks:
                    stack["writer"] = ToyWriter(forced=forced)
                _, worlds = pilot.run_trajectory(self.fixture[0], stacks,
                    lambda event: pilot.extract_values(ToyText(), event))
                for result in worlds:
                    score = pilot.score_world(self.fixture[0], result)
                    self.assertFalse(score["exact_pass"])
                    self.assertTrue(score["observed_only"])
                    self.assertEqual(result["operations"][1]["status"], "OPERATION_REJECTED")
                    self.assertEqual(result["operations"][0]["writer_class"], forced)

    def test_29_actual_extra_text_forward_at_query_time_is_detected(self):
        texts = {seed: ToyText() for seed in pilot.TEXT_SEEDS}
        original = pilot.World.snapshot
        event = pilot.observation(self.fixture[0], "initial")
        tokens = torch.stack([pilot.encode_prompt(t) for t in pilot.observation_prompts(event)])
        tasks = torch.zeros(2, dtype=torch.long)
        def replay_at_query(world, label):
            texts[pilot.TEXT_SEEDS[0]](tokens, tasks)
            return original(world, label)
        with patch.object(pilot.World, "snapshot", replay_at_query):
            with self.assertRaisesRegex(ValueError, "actual text forward accounting"):
                pilot.evaluate(texts, toy_stacks(), fixture=self.fixture[:1])
        self.assertTrue(all(not model._forward_hooks for model in texts.values()))

    def test_30_wrong_coverage_selector_and_reader_remain_valid_negatives(self):
        class Forced(nn.Module):
            def __init__(self, count, selected):
                super().__init__()
                self.count, self.selected = count, selected
            def forward(self, x):
                output = torch.full((len(x), self.count), -9.)
                output[:, self.selected] = 9.
                return output
        for family, count, selected in (("coverage", 4, 3), ("selector", 2, 1), ("reader", 3, 2)):
            with self.subTest(family=family):
                stacks = toy_stacks()
                for stack in stacks:
                    stack[family] = Forced(count, selected)
                _, worlds = pilot.run_trajectory(self.fixture[0], stacks,
                    lambda event: pilot.extract_values(ToyText(), event))
                self.assertTrue(all(not pilot.score_world(self.fixture[0], r)["exact_pass"] for r in worlds))


if __name__ == "__main__":
    unittest.main()
