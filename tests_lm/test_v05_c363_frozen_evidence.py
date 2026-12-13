"""Independent invented C363 saved evidence; no producer or model required."""
from __future__ import annotations

from contextlib import contextmanager
import copy
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from fold_lm.v05_benchmarks import c363_frozen_contract as contract
from fold_lm.v05_benchmarks import c363_frozen_evidence as evidence
from fold_lm.v05_benchmarks import c363_frozen_inputs as inputs
from tests_lm.test_v05_c363_frozen_inputs import configuration, fixture_documents, fixture_models

HEAD = "a" * 40


class SavedFixture:
    """Write independently invented logits and bindings, never run a network."""

    def __init__(self, root, *, shared_good=True):
        self.root = Path(root)
        self.folder = self.root / "runs" / "invented-c363" / "science"
        (self.folder / "logits").mkdir(parents=True)
        self.configuration = c = configuration()
        self.documents, self.models = fixture_documents(), fixture_models(c)
        self.dataset = d = inputs.build_dataset(self.root, fixture_documents=self.documents, configuration=c)
        self.parent = p = inputs.load_parent(self.root, fixture_models=self.models, configuration=c)
        self.descriptors = {}
        self.save("parents.json", p["record"], "parents")
        self.save("dataset.json", d["record"], "dataset")
        owners, evaluations = [], []
        for stage in contract.STAGES:
            for seed in contract.SEEDS:
                for arm in contract.ARMS:
                    import hashlib
                    state_sha = hashlib.sha256(p["states"][seed, arm]).hexdigest()
                    forwards = d["record"]["counts"]["batches"]
                    owners.append(dict(seed=seed, arm=arm, stage=stage,
                        parent_state_sha256=state_sha, restored_state_sha256=state_sha,
                        after_state_sha256=state_sha, forwards=forwards, core_calls=forwards * 2,
                        construction_seconds=0.0, restore_seconds=0.0))
                    labels = np.asarray(d["labels"], dtype=np.int64)
                    raw = np.zeros((len(labels), contract.VOCAB), dtype="<f8")
                    boost = 2.0 if arm == "dense" or shared_good else 0.0
                    raw[np.arange(len(labels)), labels] = np.where(labels < 256, boost, 1.0)
                    name = f"logits/{seed}-{arm}-{stage.lower()}-test.f64"
                    (self.folder / name).write_bytes(raw.tobytes())
                    descriptor = evidence.file_descriptor(self.root, self.folder / name, "logits")
                    self.descriptors[name] = descriptor
                    evaluations.append(dict(seed=seed, arm=arm, stage=stage, split="TEST",
                        model_state_sha256=state_sha, labels_sha256=d["record"]["labels_sha256"],
                        windows_sha256=d["record"]["windows_sha256"], rows=len(labels),
                        columns=contract.VOCAB, dtype="<f8", logits=descriptor,
                        forwards=forwards, core_calls=forwards * 2,
                        forward_seconds=0.0, output_seconds=0.0))
        common = dict(test_fixture=True, configuration=c,
                      parent_binding=p["binding"], dataset_binding=d["binding"])
        self.save("owners.json", dict(schema="fold-c363-owner-bindings-v1", **common,
                                      records=owners), "owners")
        self.save("evaluations.json", dict(schema="fold-c363-evaluations-v1", **common,
                                           records=evaluations), "evaluations")
        forwards = sum(row["forwards"] for row in evaluations)
        self.work = dict(model_constructions=12, parent_model_restores=12, unique_parent_models=6,
            optimizer_constructions=0, backward_calls=0, optimizer_updates=0, training_forwards=0,
            evaluation_forwards=forwards, neural_forwards=forwards, core_calls=forwards * 2,
            memory_sessions_executed=0)
        self.save("work.json", dict(schema="fold-c363-work-v1", **common,
            specification_sha256=contract.specification_sha256(), invocation_head=HEAD,
            work=self.work, resources=dict(science_seconds=0.0, peak_rss_bytes=1024,
                rss_source="invented fixture bytes", rss_scope="invented fixture only",
                owner_construction_seconds=0.0, restore_seconds=0.0,
                raw_logit_bytes=sum(row["logits"]["bytes"] for row in evaluations))), "work")
        self.seal()

    def save(self, name, value, role):
        path = self.folder / name
        path.write_bytes(contract.canonical_bytes(value))
        descriptor = evidence.file_descriptor(self.root, path, role)
        self.descriptors[name] = descriptor
        return descriptor

    def read(self, name):
        return evidence.read_json(self.folder / name)

    def seal(self):
        manifest = dict(schema="fold-c363-artifact-manifest-v1", invocation_head=HEAD,
            specification_sha256=contract.specification_sha256(), test_fixture=True,
            files=sorted(self.descriptors.values(), key=lambda row: row["path"]))
        (self.folder / "artifact-manifest.json").write_bytes(contract.canonical_bytes(manifest))

    def rewrite(self, name, value):
        self.save(name, value, self.descriptors[name]["role"])
        self.seal()

    def rewrite_raw(self, name, array):
        path = self.folder / name
        path.write_bytes(np.asarray(array, dtype="<f8").tobytes())
        self.descriptors[name] = evidence.file_descriptor(self.root, path, "logits")
        evaluations = self.read("evaluations.json")
        for row in evaluations["records"]:
            if row["logits"]["path"] == self.descriptors[name]["path"]:
                row["logits"] = self.descriptors[name]
        self.rewrite("evaluations.json", evaluations)

    def verify(self):
        return evidence.verify_fixture_outputs(self.root, self.folder, HEAD,
            self.documents, self.models, self.configuration)

    def close(self):
        summary = self.verify()
        (self.folder / "summary.json").write_bytes(contract.canonical_bytes(summary))
        files = list(self.descriptors.values()) + [
            evidence.file_descriptor(self.root, self.folder / "artifact-manifest.json", "artifact_manifest"),
            evidence.file_descriptor(self.root, self.folder / "summary.json", "summary")]
        receipt = dict(schema="fold-c363-science-receipt-v1", experiment_id=contract.EXPERIMENT_ID,
            revision=contract.REVISION, invocation_head=HEAD, specification_sha256=contract.specification_sha256(),
            parent_binding=self.parent["binding"], dataset_binding=self.dataset["binding"],
            summary=summary, summary_sha256=contract.digest(summary), files=sorted(files, key=lambda row: row["path"]),
            work=self.work, science_seconds=0.0)
        (self.folder / "receipt.json").write_bytes(contract.canonical_bytes(receipt))
        return summary


@contextmanager
def fixture(**kwargs):
    with tempfile.TemporaryDirectory(prefix="c363-evidence-") as directory:
        yield SavedFixture(Path(directory), **kwargs)


class FrozenEvidenceTests(unittest.TestCase):
    def test_complete_independent_saved_pass_and_analytic_metrics(self):
        with fixture() as f:
            first = f.close()
            self.assertEqual(first, f.verify())
            self.assertEqual(first["status"], "PASS")
            expected_byte = math.log(math.exp(2.0) + 258.0) - 2.0
            expected_eos = math.log(math.exp(1.0) + 258.0) - 1.0
            for arm in contract.ARMS:
                self.assertAlmostEqual(first["pooled"][arm]["byte_nll"], expected_byte, places=13)
                self.assertAlmostEqual(first["pooled"][arm]["eos_nll"], expected_eos, places=13)
                self.assertEqual(first["pooled"][arm]["byte_targets"],
                                 f.dataset["record"]["counts"]["bytes"] * 3)
            self.assertEqual(first["artifacts"]["payload_count"], 17)
            self.assertEqual(len(list(f.folder.rglob("*.f64"))), 12)
            self.assertEqual(len([p for p in f.folder.rglob("*") if p.is_file()]), 20)
            self.assertEqual(len(first["comparisons"]), 6)
            self.assertTrue(all(row["argmax_flips"] == 0 for row in first["comparisons"]))
            self.assertEqual(first["work"]["optimizer_updates"], 0)

    def test_scientific_gate_miss_is_valid_negative_and_closes(self):
        with fixture(shared_good=False) as f:
            summary = f.close()
            self.assertEqual(summary["status"], "FAIL")
            self.assertTrue(summary["scientific_execution_valid"])
            self.assertFalse(summary["gate"]["passed"])
            self.assertGreater(summary["pooled"]["shared_dense_ratio"], 1.01)
            self.assertEqual(summary, f.verify())

    def test_unresealed_logit_mutation_fails_authentication(self):
        with fixture() as f:
            path = next((f.folder / "logits").glob("*.f64"))
            raw = bytearray(path.read_bytes())
            raw[0] ^= 1
            path.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, "authentication"):
                f.verify()

    def test_resealed_replay_drift_fails_numerical_contract(self):
        with fixture() as f:
            name = f"logits/{contract.SEEDS[0]}-dense-replay-test.f64"
            raw = np.fromfile(f.folder / name, dtype="<f8").reshape(-1, contract.VOCAB)
            raw[0, 0] += 0.01
            f.rewrite_raw(name, raw)
            with self.assertRaisesRegex(ValueError, "numerical consistency"):
                f.verify()

    def test_resealed_nonfinite_logit_is_invalid(self):
        with fixture() as f:
            name = f"logits/{contract.SEEDS[0]}-dense-primary-test.f64"
            raw = np.fromfile(f.folder / name, dtype="<f8").reshape(-1, contract.VOCAB)
            raw[0, 0] = np.nan
            f.rewrite_raw(name, raw)
            with self.assertRaisesRegex(ValueError, "finite raw"):
                f.verify()

    def test_midpoint_or_other_owner_binding_is_rejected(self):
        for field in ("parent_state_sha256", "restored_state_sha256", "after_state_sha256"):
            with self.subTest(field=field), fixture() as f:
                value = f.read("owners.json")
                value["records"][0][field] = "0" * 64
                f.rewrite("owners.json", value)
                with self.assertRaisesRegex(ValueError, "accepted FINAL"):
                    f.verify()

    def test_extra_training_and_boolean_work_counters_are_rejected(self):
        for field, value in (("optimizer_updates", 1), ("backward_calls", 1),
                             ("model_constructions", True), ("parent_model_restores", 6)):
            with self.subTest(field=field), fixture() as f:
                work = f.read("work.json")
                work["work"][field] = value
                f.rewrite("work.json", work)
                with self.assertRaisesRegex(ValueError, "complete frozen work"):
                    f.verify()

    def test_target_or_owner_order_tampering_is_rejected(self):
        for kind in ("target", "owner_order", "eval_order"):
            with self.subTest(kind=kind), fixture() as f:
                name = "owners.json" if kind == "owner_order" else "evaluations.json"
                value = f.read(name)
                if kind == "target":
                    value["records"][0]["labels_sha256"] = "0" * 64
                else:
                    value["records"][0], value["records"][1] = value["records"][1], value["records"][0]
                f.rewrite(name, value)
                with self.assertRaises(ValueError):
                    f.verify()

    def test_missing_duplicate_and_unregistered_manifest_files_rejected(self):
        for kind in ("missing", "duplicate", "unregistered"):
            with self.subTest(kind=kind), fixture() as f:
                value = f.read("artifact-manifest.json")
                if kind == "missing":
                    value["files"].pop()
                elif kind == "duplicate":
                    value["files"][-1] = copy.deepcopy(value["files"][0])
                else:
                    value["files"][0]["path"] = "outside.json"
                (f.folder / "artifact-manifest.json").write_bytes(contract.canonical_bytes(value))
                with self.assertRaises(ValueError):
                    f.verify()

    def test_extra_output_and_missing_payload_rejected(self):
        with fixture() as f:
            (f.folder / "unregistered.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "closure"):
                f.verify()
        with fixture() as f:
            (f.folder / "owners.json").unlink()
            with self.assertRaises(ValueError):
                f.verify()

    def test_summary_and_receipt_cannot_override_reconstruction(self):
        for kind in ("summary", "receipt_summary", "receipt_files"):
            with self.subTest(kind=kind), fixture() as f:
                f.close()
                name = "summary.json" if kind == "summary" else "receipt.json"
                value = f.read(name)
                if kind == "summary":
                    value["pooled"]["dense"]["byte_nll"] += 1.0
                elif kind == "receipt_summary":
                    value["summary_sha256"] = "0" * 64
                else:
                    value["files"].pop()
                (f.folder / name).write_bytes(contract.canonical_bytes(value))
                with self.assertRaises(ValueError):
                    f.verify()

    def test_native_entry_rejects_fixture_before_parent_access(self):
        with fixture() as f:
            with self.assertRaisesRegex(ValueError, "source/specification/native"):
                evidence.verify_outputs(f.root, f.folder, HEAD)

    def test_resource_totals_and_raw_bytes_are_checked(self):
        for field in ("owner_construction_seconds", "restore_seconds", "raw_logit_bytes"):
            with self.subTest(field=field), fixture() as f:
                value = f.read("work.json")
                value["resources"][field] += 1
                f.rewrite("work.json", value)
                with self.assertRaises(ValueError):
                    f.verify()

    def test_saved_verification_completes_without_importing_torch(self):
        script = ("import sys; sys.path.insert(0,sys.argv[1]); "
                  "assert sys.flags.isolated and sys.dont_write_bytecode; "
                  "assert sys.pycache_prefix == sys.argv[2]; "
                  "from tests_lm.test_v05_c363_frozen_evidence import fixture; "
                  "assert 'torch' not in sys.modules; "
                  "fctx=fixture(); f=fctx.__enter__(); f.close(); f.verify(); "
                  "assert 'torch' not in sys.modules; fctx.__exit__(None,None,None)")
        repository = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix="c363-isolated-evidence-") as temporary:
            prefix = Path(temporary) / "unused-bytecode"
            result = subprocess.run([sys.executable, "-I", "-B", "-X", "pycache_prefix=" + str(prefix),
                "-c", script, str(repository), str(prefix)], cwd=repository,
                capture_output=True, text=True, timeout=60)
            self.assertFalse(prefix.exists())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
