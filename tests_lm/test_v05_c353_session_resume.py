"""C353 software checks: synthetic predictors, real typed state, no native weights."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import uuid

import torch

from fold_lm.v05_benchmarks import model_c353_session_resume as science
from tests_lm.test_v05_c352_text_memory_connection import ToyText, ToyWriter, toy_stacks


def models(force=None):
    return {seed: ToyText(force=force) for seed in science.TEXT_SEEDS}


class C353SessionResumeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_threads = torch.get_num_threads()
        torch.set_num_threads(2)
        cls.temp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temp.name)
        cls.fixture = [science.cases()[0], science.cases()[-1]]
        cls.producer_models, cls.producer_stacks = models(), toy_stacks()
        cls.prepared = science.prepare(cls.folder, cls.producer_models, cls.producer_stacks, fixture=cls.fixture)
        cls.timeline = []
        read, act = science._read, science._acting_with_restore_meter

        def recorded_read(folder, name):
            cls.timeline.append(("read", name))
            return read(folder, name)

        def recorded_act(*args):
            result = act(*args)
            cls.timeline.append(("acted", args[0]["cut"]))
            return result

        cls.consumer_models, cls.consumer_stacks = models(), toy_stacks()
        with patch.object(science, "_read", side_effect=recorded_read), \
                patch.object(science, "_acting_with_restore_meter", side_effect=recorded_act):
            cls.completed = science.resume(cls.folder, cls.consumer_models, cls.consumer_stacks, fixture=cls.fixture)
        cls.data = [science._read(cls.folder, name) for name in science.OUTPUTS]

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()
        torch.set_num_threads(cls.old_threads)

    def changed(self):
        return copy.deepcopy(self.data[:5])

    def assert_invalid(self, data):
        with self.assertRaises((ValueError, KeyError, TypeError)):
            science.summarize(*data)

    def one_case(self, *, force=None, writer=None):
        fixture = self.fixture[:1]
        with tempfile.TemporaryDirectory() as folder:
            for phase in ("prepare", "resume"):
                stacks = toy_stacks()
                if writer is not None:
                    for stack in stacks:
                        stack["writer"] = ToyWriter(forced=writer)
                result = getattr(science, phase)(folder, models(force), stacks, fixture=fixture)
            return result["summary"]

    def test_01_full_manifest_and_prospective_work_are_exact(self):
        plan = science.manifest()
        self.assertEqual(len(plan["cases"]), 120)
        self.assertEqual(plan["cuts"], ["hot", "committed", "replaced", "retracted", "ended"])
        work = science.work_inventory()
        self.assertEqual((work["sessions"], work["restore_cases"]), (1800, 9000))
        self.assertEqual((work["total_text_forward_calls"], work["total_text_rows"]), (8400, 16800))
        self.assertEqual(work["resume_snapshots"], 27000)
        self.assertEqual(work["resume_foreign_owner_probes"], 18000)
        self.assertFalse(plan["gate_f_candidate"])
        self.assertFalse(plan["production_adoption"])
        self.assertNotIn("software_fixture_only", plan)
        self.assertEqual(plan["outputs"], list(science.OUTPUTS))

    def test_02_uninterrupted_path_matches_unchanged_reference(self):
        baselines = self.data[1]["rows"]
        self.assertEqual(len(baselines), 30)
        self.assertTrue(all(row["reference"] == row["uninterrupted"] for row in baselines))
        summary = self.completed["summary"]
        self.assertEqual(summary["scientific_status"], "PASS")
        self.assertTrue(summary["fidelity_only"])
        for arm in ("reference", "uninterrupted"):
            for stratum in ("primary", "original6_stress"):
                self.assertEqual(summary["semantic_quality"][arm][stratum]["exact"], 15)

    def test_03_all_five_cut_suffixes_and_hooks_are_present(self):
        result = self.data[4]
        self.assertEqual(len(result["rows"]), 150)
        self.assertEqual(sum(len(row["states"]) for row in result["rows"]), 450)
        self.assertEqual(result["measured_forwards"]["text"], {"calls": 60, "rows": 120})
        self.assertEqual(self.data[3]["measured_forwards"]["text"], {"calls": 80, "rows": 160})
        self.assertTrue(all(row == {"calls": 0, "rows": 0}
                            for row in result["restore_measured_forwards"].values()))
        self.assertEqual(sum(len(row["foreign_owner_probes"]) for row in result["rows"]), 300)
        self.assertEqual(sum(len(row["result"]["stale"]) for row in result["rows"]), 600)

    def test_04_consumer_does_not_read_reference_before_actual_acting(self):
        self.assertEqual(self.timeline[:3], [("read", science.PREPARED_OUTPUTS[i]) for i in (0, 2, 3)])
        reference = self.timeline.index(("read", "baseline-results.json"))
        self.assertEqual(reference, 153)
        self.assertTrue(all(kind == "acted" for kind, _ in self.timeline[3:reference]))
        self.assertTrue(all(self.producer_models[seed] is not self.consumer_models[seed]
                            for seed in science.TEXT_SEEDS))

    def test_05_checkpoint_contains_only_available_raw_observations_and_state(self):
        for row in self.data[2]["rows"]:
            payload = json.loads(row["checkpoint_json"])
            self.assertEqual(set(payload), {"schema", "names", "binding", "state", "observations", "source_index"})
            expected = ["initial"] if row["cut"] in ("hot", "committed") else ["initial", "replacement"]
            self.assertEqual([o["phase"] for o in payload["observations"]], expected)
            self.assertNotIn("operations", payload)
            self.assertNotIn("snapshots", payload)
            self.assertEqual(science.sha_bytes(row["checkpoint_json"].encode()), row["checkpoint_sha256"])

    def test_06_saved_verifier_performs_no_model_restore_or_forward(self):
        with patch.object(ToyText, "forward", side_effect=AssertionError("neural forward")), \
                patch.object(science.sessions.TextMemorySession, "restore", side_effect=AssertionError("model restore")), \
                patch.object(science.parent, "load_native_models", side_effect=AssertionError("native weights")):
            actual = science.verify_outputs(self.folder, self.completed["artifacts"], fixture=self.fixture)
        self.assertEqual(actual, self.completed["summary"])

    def test_07_default_saved_verifier_rejects_software_subset(self):
        self.assertTrue(self.data[0]["software_fixture_only"])
        with self.assertRaisesRegex(ValueError, "full registered fixture"):
            science.verify_outputs(self.folder, self.completed["artifacts"])

    def test_08_fixture_cannot_change_case_semantics_or_duplicate_identity(self):
        with self.assertRaises(ValueError):
            science._fixture([self.fixture[0], self.fixture[0]])
        changed = copy.deepcopy(self.fixture)
        changed[0]["initial"][0] = 99
        with self.assertRaises(ValueError):
            science._fixture(changed)
        with self.assertRaises(ValueError):
            science._fixture([])

    def test_09_closed_artifacts_are_not_overwritten(self):
        before = science.inventory(self.folder)
        with self.assertRaisesRegex(ValueError, "already exist"):
            science.prepare(self.folder, models(), toy_stacks(), fixture=self.fixture)
        with self.assertRaisesRegex(ValueError, "already exist"):
            science.resume(self.folder, models(), toy_stacks(), fixture=self.fixture)
        self.assertEqual(science.inventory(self.folder), before)

    def test_10_changed_artifact_hash_or_summary_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in science.OUTPUTS:
                shutil.copyfile(self.folder / name, Path(folder) / name)
            summary = copy.deepcopy(self.data[5])
            summary["sessions"] += 1
            (Path(folder) / science.FINAL_OUTPUTS[1]).write_bytes(science.blob(summary))
            with self.assertRaisesRegex(ValueError, "hashes/sizes changed"):
                science.verify_outputs(folder, self.completed["artifacts"], fixture=self.fixture)
            with self.assertRaisesRegex(ValueError, "reconstructed evidence"):
                science.verify_outputs(folder, science.inventory(folder), fixture=self.fixture)
            # Rehash the outer artifact inventory: typed state validation must still reject.
            (Path(folder) / science.FINAL_OUTPUTS[1]).write_bytes(science.blob(self.data[5]))
            resumed = copy.deepcopy(self.data[4])
            state = resumed["rows"][0]["states"][1]
            state["memory_revision"] = float(state["memory_revision"])
            (Path(folder) / science.FINAL_OUTPUTS[0]).write_bytes(science.blob(resumed))
            with self.assertRaisesRegex(ValueError, "saved state contradicts actual actions"):
                science.verify_outputs(folder, science.inventory(folder), fixture=self.fixture)

    def test_11_missing_duplicate_or_reordered_inventory_is_rejected(self):
        for artifact in (1, 2, 4):
            for operation in ("missing", "duplicate", "reordered"):
                with self.subTest(artifact=artifact, operation=operation):
                    data = self.changed()
                    rows = data[artifact]["rows"]
                    if operation == "missing":
                        rows.pop()
                    elif operation == "duplicate":
                        rows[1] = copy.deepcopy(rows[0])
                    else:
                        rows[0], rows[1] = rows[1], rows[0]
                    self.assert_invalid(data)
            for field, value in (("stack", False), ("stack", 0.0), ("seed", float(science.TEXT_SEEDS[0]))):
                with self.subTest(artifact=artifact, field=field, value=value):
                    data = self.changed()
                    data[artifact]["rows"][0][field] = value
                    self.assert_invalid(data)

    def test_12_extraction_input_hash_and_actual_prediction_adoption_are_checked(self):
        for field, value in (("input_sha256", "0" * 64), ("predictions", [255, 255]), ("nonpadding_tokens", 0)):
            data = self.changed()
            data[4]["rows"][0]["extractions"][0][field] = value
            self.assert_invalid(data)

    def test_13_checkpoint_binding_and_future_event_metadata_are_protected(self):
        data = self.changed()
        data[2]["rows"][0]["binding"]["models"]["text"] = "0" * 64
        self.assert_invalid(data)
        data = self.changed()
        data[2]["rows"][0]["future"][1]["observation"]["text"] += ";injected=2"
        self.assert_invalid(data)
        data = self.changed()
        data[3]["bindings"][0]["unexpected"] = 1
        self.assert_invalid(data)
        data = self.changed()
        data[3]["bindings"][0]["stack"] = False
        self.assert_invalid(data)
        data = self.changed()
        data[1]["rows"][0]["reference"]["result"]["snapshots"][0]["unexpected"] = 1
        self.assert_invalid(data)

    def test_14_h2_payload_cannot_hide_behind_matching_reduced_and_full_reads(self):
        data = self.changed()
        row = data[2]["rows"][1]
        payload = json.loads(row["checkpoint_json"])
        payload["state"]["h2"]["W"]["values"][0][0] += 1.0
        raw = science.blob(payload)
        row.update(checkpoint_json=raw.decode(), checkpoint_sha256=science.sha_bytes(raw), checkpoint_bytes=len(raw))
        descriptor = data[1]["rows"][0]["checkpoints"][1]
        descriptor.update(sha256=row["checkpoint_sha256"], serialized_bytes=len(raw))
        self.assert_invalid(data)

    def test_15_suffix_operation_or_saved_state_contradictions_are_invalid(self):
        data = self.changed()
        data[4]["rows"][0]["result"]["operations"][1]["proposed"]["relation"] = "alpha-class-2"
        self.assert_invalid(data)
        data = self.changed()
        data[4]["rows"][0]["states"][1]["memory_revision"] += 1
        self.assert_invalid(data)
        for artifact, arm in ((4, None), (1, "reference")):
            data = self.changed()
            row = data[artifact]["rows"][0]
            target = row if arm is None else row[arm]
            target["states"][1]["memory_revision"] = float(target["states"][1]["memory_revision"])
            self.assert_invalid(data)
        data = self.changed()
        proposal = data[4]["rows"][0]["result"]["operations"][1]["proposed"]
        proposal["expected_memory_revision"] = float(proposal["expected_memory_revision"])
        self.assert_invalid(data)

    def test_16_numeric_descriptor_audit_rejects_two_identically_wrong_reads(self):
        data = self.changed()
        snapshot = data[4]["rows"][0]["result"]["snapshots"][0]
        snapshot["numeric_value"][0] += 1.0
        snapshot["numeric_reference"][0] += 1.0
        self.assert_invalid(data)

    def test_17_extra_forwards_and_forged_work_are_rejected(self):
        data = self.changed()
        data[4]["measured_forwards"]["text"]["calls"] += 1
        data[4]["measured_forwards"]["text"]["rows"] += 2
        self.assert_invalid(data)
        data = self.changed()
        data[4]["rows"][0]["result"]["work"]["numeric_audit_reads"] += 1
        self.assert_invalid(data)
        data = self.changed()
        data[4]["rows"][0]["result"]["warm_raw_replay_bytes"] = False
        self.assert_invalid(data)
        data = self.changed()
        work = data[4]["rows"][0]["result"]["work"]
        work["commit_calls"] = True
        self.assert_invalid(data)

    def test_18_storage_counts_are_reconstructed_and_limits_are_explicit(self):
        summary = self.completed["summary"]
        storage = summary["storage"]
        self.assertEqual(storage["snapshot_payload_bytes"], sum(r["checkpoint_bytes"] for r in self.data[2]["rows"]))
        self.assertGreater(storage["retained_raw_utf8_bytes"], 0)
        self.assertGreater(storage["fixed_bank_logical_tensor_bytes"], 0)
        self.assertEqual(storage["frozen_model_logical_tensor_bytes"], 5 * 8)
        self.assertEqual((storage["peak_ram_bytes"], storage["peak_vram_bytes"]), ("not_measured", "not_measured"))
        self.assertTrue(storage["fragment_totals_overlap"])
        data = self.changed()
        data[3]["model_tensor_storage"][0]["tensors"][0]["bytes"] += 1
        self.assert_invalid(data)

    def test_19_well_formed_wrong_answer_is_fidelity_fail_not_invalid(self):
        data = self.changed()
        answer = data[4]["rows"][0]["result"]["snapshots"][0]["decisions"][0]["result"]
        answer["answer"] = (answer["answer"] + 1) % 3
        summary = science.summarize(*data)
        self.assertEqual(summary["scientific_status"], "FAIL")
        self.assertFalse(summary["all_restores_equal"])

    def test_20_coherent_typed_restore_difference_is_fidelity_fail(self):
        data = self.changed()
        checkpoint = data[2]["rows"][4]  # Ended cut has no future mutation.
        payload = json.loads(checkpoint["checkpoint_json"])
        payload["state"]["h2"]["storage_epoch"] += 1
        raw = science.blob(payload)
        texts, stacks = models(), toy_stacks()
        current = science.sessions.TextMemorySession.restore(raw, science.sha_bytes(raw),
            texts[checkpoint["seed"]], stacks[checkpoint["stack"]], tuple(checkpoint["names"]), checkpoint["binding"])
        counts = {family: dict(calls=0, rows=0) for family in ("text", *science.MEMORY_FAMILIES)}
        actual = science._continue_restored(checkpoint, current, 0, counts)
        actual.pop("restore_measured_forwards")
        data[4]["rows"][4] = science._plain(actual)
        summary = science.summarize(*data)
        self.assertEqual(summary["scientific_status"], "FAIL")
        self.assertFalse(summary["all_restores_equal"])

    def test_21_coherent_checkpoint_difference_is_fidelity_fail(self):
        data = self.changed()
        row = data[2]["rows"][4]
        payload = json.loads(row["checkpoint_json"])
        payload["state"]["h2"]["storage_epoch"] += 1
        raw = science.blob(payload)
        row.update(checkpoint_json=raw.decode(), checkpoint_sha256=science.sha_bytes(raw), checkpoint_bytes=len(raw))
        data[1]["rows"][0]["checkpoints"][4].update(sha256=row["checkpoint_sha256"], serialized_bytes=len(raw))
        data[4]["rows"][4]["checkpoint_sha256"] = row["checkpoint_sha256"]
        summary = science.summarize(*data)
        self.assertEqual(summary["scientific_status"], "FAIL")
        self.assertFalse(summary["serialized_states_equal"])

    def test_22_actual_restore_forward_is_recorded_as_failed_zero_forward_gate(self):
        texts, stacks = models(), toy_stacks()
        checkpoint = self.data[2]["rows"][4]
        original = science.sessions.TextMemorySession.restore

        def replaying_restore(raw, expected_sha, text_model, stack, names, binding):
            restored = original(raw, expected_sha, text_model, stack, names, binding)
            science.parent.extract_values(text_model, science.parent.observation(self.fixture[0], "initial"))
            return restored

        actual = science._acting_with_restore_meter(checkpoint, texts[checkpoint["seed"]],
            stacks[checkpoint["stack"]], texts, stacks, replaying_restore)
        measured = actual["restore_measured_forwards"]
        self.assertEqual(measured["text"], dict(calls=1, rows=2))
        data = self.changed()
        data[4]["restore_measured_forwards"] = measured
        for family, counts in measured.items():
            for name, count in counts.items():
                data[4]["measured_forwards"][family][name] += count
        summary = science.summarize(*data)
        self.assertEqual(summary["scientific_status"], "FAIL")
        self.assertFalse(summary["zero_restore_model_forwards"])
        self.assertEqual(summary["old_text_inference_calls_on_restore"], 1)

    def test_23_equivalent_supported_wrong_predictions_preserve_fidelity(self):
        summary = self.one_case(force=50)
        self.assertEqual(summary["scientific_status"], "PASS")
        self.assertEqual(summary["semantic_quality"]["reference"]["primary"]["exact"], 0)
        self.assertEqual(summary["restore_cases"], 75)

    def test_24_equivalent_unsupported_predictions_keep_full_inventory(self):
        summary = self.one_case(force=255)
        self.assertEqual(summary["scientific_status"], "PASS")
        self.assertEqual(summary["restore_cases"], 75)
        self.assertEqual(summary["producer_measured_forwards"]["writer"]["calls"], 0)
        self.assertEqual(summary["resume_measured_forwards"]["writer"]["calls"], 0)
        self.assertEqual(summary["semantic_quality"]["reference"]["primary"]["exact"], 0)

    def test_25_equivalent_wrong_writer_actions_are_not_truth_repaired(self):
        summary = self.one_case(writer=5)
        self.assertEqual(summary["scientific_status"], "PASS")
        self.assertEqual(summary["semantic_quality"]["reference"]["primary"]["exact"], 0)
        self.assertLess(summary["semantic_quality"]["reference"]["primary"]["writes_correct"], 60)

    def test_26_changed_consumer_model_is_rejected_before_any_restore(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in science.PREPARED_OUTPUTS:
                shutil.copyfile(self.folder / name, Path(folder) / name)
            changed = models()
            next(iter(changed.values())).identity.add_(1)
            with patch.object(science.sessions.TextMemorySession, "restore", side_effect=AssertionError("acting")):
                with self.assertRaisesRegex(ValueError, "model identity"):
                    science.resume(folder, changed, toy_stacks(), fixture=self.fixture)

    def test_27_real_fresh_python_producer_and_consumer_use_closed_files(self):
        script = """
import json, os, sys
sys.path.insert(0, sys.argv[4])
import torch
from fold_lm.v05_benchmarks import model_c353_session_resume as s
from tests_lm.test_v05_c352_text_memory_connection import ToyText, toy_stacks
torch.set_num_threads(2)
fixture = [s.cases()[0]]
result = getattr(s, sys.argv[1])(sys.argv[2], {seed: ToyText() for seed in s.TEXT_SEEDS}, toy_stacks(), fixture=fixture)
print(json.dumps(dict(pid=os.getpid(), launch_token=sys.argv[3], phase=result['phase'], sessions=result['sessions'], restores=result['restore_cases'], status=result['summary'].get('scientific_status'))))
"""
        with tempfile.TemporaryDirectory() as folder:
            receipts, tokens = [], []
            for phase in ("prepare", "resume"):
                token = uuid.uuid4().hex
                tokens.append(token)
                root = Path(__file__).resolve().parents[1]
                cache = str(Path(folder) / ("unused-pycache-" + token))
                result = subprocess.run([sys.executable, "-I", "-B", "-X", "pycache_prefix=" + cache,
                    "-c", script, phase, folder, token, str(root)],
                    cwd=root, text=True, capture_output=True, timeout=90, check=True)
                receipts.append(json.loads(result.stdout))
            self.assertEqual([r["launch_token"] for r in receipts], tokens)
            self.assertEqual(len(set(tokens)), 2)
            self.assertTrue(all(type(r["pid"]) is int and r["pid"] > 0 for r in receipts))
            self.assertEqual([r["phase"] for r in receipts], ["prepare", "resume"])
            self.assertEqual(receipts[1]["status"], "PASS")
            self.assertEqual((receipts[1]["sessions"], receipts[1]["restores"]), (15, 75))
            summary = science.verify_outputs(folder, science.inventory(folder), fixture=self.fixture[:1])
            self.assertEqual(summary["scientific_status"], "PASS")


if __name__ == "__main__":
    unittest.main()
