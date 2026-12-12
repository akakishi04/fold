"""C361 saved-evidence fixtures; no learned parent, corpus or model execution."""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from fold_lm.v05_benchmarks import c360_wikitext_data as data
from fold_lm.v05_benchmarks import c361_precision_evidence as evidence


def fixture_windows():
    return data.make_windows([dict(id=f"invented-{i}", text=chr(65 + i) * 512) for i in range(16)])


def fixture_receipt(job, windows):
    gpu = job["pathway"] == "adapter_cuda32"
    dtype = evidence.dtype_for(job["pathway"])
    parameter_bytes = evidence.PARAMETERS[job["arm"]] * np.dtype(dtype).itemsize
    outputs = [dict(phase=p, path=p + (".f64" if dtype == "<f8" else ".f32"), dtype=dtype,
        shape=[evidence.TARGETS, evidence.VOCAB], bytes=evidence.TARGETS * evidence.VOCAB * np.dtype(dtype).itemsize,
        sha256="a" * 64) for p in ("cold", "replay")]
    snapshots = {}
    for index, name in enumerate(("before_owner", "after_cold", "after_all_passes"), 1):
        snapshots[name] = dict(process=dict(peak_rss_bytes=index * 1000000, current_rss_bytes=index * 900000,
            source="Windows GetProcessMemoryInfo"), cuda=dict(allocated_bytes=index * 1024,
            reserved_bytes=index * 2048, peak_allocated_bytes=index * 1024,
            peak_reserved_bytes=index * 2048, device_free_bytes=2 ** 30 - index * 2048,
            device_total_bytes=2 ** 30) if gpu else None)
    return dict(schema="fold-c361-job-v1", experiment_id=evidence.EXPERIMENT_ID,
        revision=evidence.REVISION, invocation_head="1" * 40, context_sha256="2" * 64,
        specification_sha256=evidence.digest(evidence.specification()), job=job,
        runtime=dict(execution_device="cuda:0" if gpu else "cpu", intraop_threads=2,
            default_dtype="torch.float32", deterministic_algorithms=True, deterministic_warn_only=False,
            cudnn_benchmark=False, cudnn_deterministic=True, autocast_cpu=False, autocast_cuda=False,
            tf32_environment_override=None, fp32_precision=dict.fromkeys(
                ("global", "cuda_matmul", "cudnn", "cudnn_conv", "cudnn_rnn"), "ieee"),
            device_identity={"name": "invented"} if gpu else None,
            cublas_workspace_config=":4096:8" if gpu else None),
        parent_models=dict(path=evidence.PARENT_SCIENCE_DIRECTORY + "/models.json",
            bytes=evidence.PARENT_MODELS_BYTES, sha256=evidence.PARENT_MODELS_SHA256,
            file_read_operations=1, final_records_validated=9, selected_owners=1),
        prepared=dict(contract=evidence.window_contract(windows), directory=evidence.PREPARED_DIRECTORY,
            manifest_sha256=evidence.MANIFEST_SHA256, file_read_operations=3,
            file_read_bytes=evidence.PREPARED_READ_BYTES),
        source_state_sha256="c" * 64, cast_state_sha256=("c" if dtype == "<f8" else "d") * 64,
        state_unchanged=True, parameter_count=evidence.PARAMETERS[job["arm"]], parameter_bytes=parameter_bytes,
        requires_grad_parameter_tensors=(22 if job["arm"] == "core64" else 9)
            if job["pathway"] == "original_cpu64" else 0, all_forwards_inference_mode=True,
        work=dict(model_constructions=1, parent_state_restores=1, full_passes=9, forwards=90,
            core_calls=180 if job["arm"] == "core64" else 0, optimizers=0, backwards=0, updates=0,
            fits=0, input_rows=720, targets=73872, bytes=73728),
        phases=[dict(name=name, forwards=10, core_calls=20 if job["arm"] == "core64" else 0,
            seconds=0.1, cuda_event_seconds=0.09 if gpu else None, captured=name in ("cold", "replay"))
            for name in evidence.PHASES], outputs=outputs,
        costs=dict.fromkeys(("runtime_configuration_seconds", "parent_load_decode_seconds",
            "prepared_data_load_seconds", "model_construct_restore_cast_transfer_seconds",
            "batch_pack_transfer_validation_seconds", "initial_state_fingerprint_seconds",
            "final_state_fingerprint_seconds", "cold_first_inference_seconds",
            "cold_first_saved_output_seconds", "raw_output_transfer_seconds", "raw_output_encode_seconds",
            "raw_output_write_seconds", "worker_measured_seconds"), 0.1),
        transfers=dict(model_parameters_to_device_bytes=parameter_bytes if gpu else 0,
            prepared_inputs_to_device_bytes=80 * 128 * 8 * 2 if gpu else 0,
            packed_labels_to_host_bytes=8208 * 8 if gpu else 0,
            captured_logits_to_host_bytes=sum(o["bytes"] for o in outputs) if gpu else 0,
            state_fingerprints_to_host_bytes=3 * parameter_bytes if gpu else 0),
        memory=dict(process_peak_rss_bytes=3000000, **snapshots, process_scope=evidence.PROCESS_MEMORY_SCOPE,
            cuda_scope=evidence.CUDA_MEMORY_SCOPE), timing_scope=evidence.timing_scope())


class C361PrecisionEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.labels = np.array([0, 1, 2, 258], dtype=np.int64)
        self.logits = np.arange(4 * 259, dtype=np.float64).reshape(4, 259) / 300.0

    def test_jobs_and_actual_workload_reconcile(self):
        jobs = evidence.jobs()
        self.assertEqual(len(jobs), 36)
        self.assertEqual(len({(j["seed"], j["arm"], j["pathway"]) for j in jobs}), 36)
        self.assertEqual([j["index"] for j in jobs], list(range(36)))
        self.assertEqual(len(set(j["directory"] for j in jobs)), 36)
        self.assertEqual(evidence.specification()["forwards"], len(jobs) * len(evidence.PHASES) * 10)
        self.assertEqual(evidence.specification()["core_calls"],
                         sum(180 for j in jobs if j["arm"] == "core64"))
        raw_bytes = sum(2 * 8208 * 259 * np.dtype(evidence.dtype_for(j["pathway"])).itemsize for j in jobs)
        self.assertEqual(raw_bytes, evidence.specification()["saved_logits_bytes"])
        changed = evidence.specification(); changed["float32"]["max_abs"] = 100
        self.assertEqual(evidence.specification()["float32"]["max_abs"], 1e-3)

    def test_identical_logits_and_constant_shift_have_expected_nll(self):
        for delta, threshold in ((0.0, "float64"), (1e-5, "float32")):
            with self.subTest(delta=delta):
                result, detail = evidence.compare_logits(self.logits, self.logits + delta, self.labels,
                                                         evidence.specification()[threshold])
                self.assertTrue(result["passed"])
                self.assertLess(result["byte_nll_abs_difference"], 1e-12)
                self.assertLess(result["eos_nll_abs_difference"], 1e-12)
                self.assertEqual(detail["flip_positions"], [])

    def test_absolute_and_mixed_violations_are_valid_negatives(self):
        zero = np.zeros_like(self.logits)
        for delta, expected_absolute in ((0.002, 1), (0.0002, 0)):
            with self.subTest(delta=delta):
                other = zero.copy(); other[0, 100] = delta
                result, _ = evidence.compare_logits(zero, other, self.labels, evidence.specification()["float32"])
                self.assertFalse(result["passed"])
                self.assertEqual(result["absolute_violation_elements"], expected_absolute)
                self.assertEqual(result["mixed_violation_elements"], 1)

    def test_byte_and_eos_nll_are_separate_gates(self):
        tolerance = dict(max_abs=1, atol=1, rtol=0, byte_nll=1e-5, eos_nll=1e-5)
        for row, kind in ((0, "byte"), (3, "eos")):
            with self.subTest(kind=kind):
                changed = self.logits.copy(); changed[row, self.labels[row]] += 0.1
                result, _ = evidence.compare_logits(self.logits, changed, self.labels, tolerance)
                self.assertFalse(result["passed"])
                self.assertGreater(result[kind + "_nll_abs_difference"], 1e-5)
                self.assertEqual(result["absolute_violation_elements"], 0)

    def test_near_tie_flip_is_reported_and_replay_requires_exact_labels(self):
        left = np.full((2, 259), -1.0); left[:, 0] = 0; left[:, 1] = -1e-7
        right = left.copy(); right[1, 1] += 2e-7
        labels = np.array([0, 258])
        result, detail = evidence.compare_logits(left, right, labels, evidence.specification()["float32"])
        self.assertTrue(result["passed"])
        self.assertEqual(detail["flip_positions"], [1])
        self.assertEqual(result["argmax_flips"], 1)
        self.assertEqual(result["large_margin_argmax_flips"], 0)
        self.assertAlmostEqual(detail["reference_top_two_margins"][0], 1e-7)
        replay, _ = evidence.compare_logits(left, right, labels,
            evidence.specification()["replay_float32"], require_same_argmax=True)
        self.assertFalse(replay["passed"])

    def test_nonfinite_and_wrong_shapes_are_invalid(self):
        for value in (float("nan"), float("inf")):
            other = self.logits.copy(); other[1, 1] = value
            with self.assertRaises(ValueError):
                evidence.compare_logits(self.logits, other, self.labels, evidence.specification()["float32"])
        with self.assertRaises(ValueError):
            evidence.compare_logits(self.logits[:, :258], self.logits[:, :258], self.labels,
                                    evidence.specification()["float32"])

    def test_window_contract_binds_exact_labels_and_window_order(self):
        windows = fixture_windows()
        first = evidence.window_contract(windows)
        self.assertEqual((first["windows"], first["targets"], first["byte_targets"], first["eos_targets"]),
                         (80, 8208, 8192, 16))
        reordered = evidence.window_contract(list(reversed(windows)))
        self.assertNotEqual(first["window_ids_sha256"], reordered["window_ids_sha256"])
        self.assertNotEqual(first["labels_sha256"], reordered["labels_sha256"])

    def test_receipts_require_fixed_work_and_runtime_integrity(self):
        windows = fixture_windows()
        for job in evidence.jobs():
            record = fixture_receipt(job, windows)
            self.assertIs(evidence.validate_job_receipt(record, job, windows,
                invocation_head="1" * 40, context_sha256="2" * 64), record)
        source = fixture_receipt(evidence.jobs()[0], windows)
        for mutation in ("forward", "phase", "identity", "frozen", "precision", "nan", "transfer", "extra"):
            bad = copy.deepcopy(source)
            if mutation == "forward": bad["work"]["forwards"] -= 1
            elif mutation == "phase": bad["phases"].pop()
            elif mutation == "identity": bad["context_sha256"] = "f" * 64
            elif mutation == "frozen": bad["state_unchanged"] = False
            elif mutation == "precision": bad["runtime"]["fp32_precision"]["cudnn_rnn"] = "tf32"
            elif mutation == "nan": bad["costs"]["worker_measured_seconds"] = float("nan")
            elif mutation == "transfer": bad["transfers"]["captured_logits_to_host_bytes"] = 1
            else: bad["unknown"] = True
            with self.subTest(mutation=mutation), self.assertRaises((ValueError, KeyError)):
                evidence.validate_job_receipt(bad, evidence.jobs()[0], windows,
                    invocation_head="1" * 40, context_sha256="2" * 64)

    def test_parent_evaluation_authentication_precedes_json_parse(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "evaluations.json"; path.write_bytes(b"{}")
            with patch.object(evidence, "read_json", side_effect=AssertionError("must not parse")) as parser:
                with self.assertRaises(ValueError):
                    evidence.parent_references(temp, fixture_windows())
                parser.assert_not_called()

    def test_resource_metadata_is_complete_finite_typed_and_consistent(self):
        windows = fixture_windows()
        cpu = evidence.jobs()[0]
        gpu = next(job for job in evidence.jobs() if job["pathway"] == "adapter_cuda32")
        alterations = [
            (cpu, ("memory", "after_cold"), None),
            (cpu, ("memory", "after_cold", "cuda"), {}),
            (cpu, ("memory", "after_cold", "unexpected"), 1),
            (cpu, ("memory", "after_cold", "process", "peak_rss_bytes"), float("nan")),
            (cpu, ("memory", "after_cold", "process", "current_rss_bytes"), -1),
            (cpu, ("memory", "after_cold", "process", "peak_rss_bytes"), True),
            (cpu, ("memory", "after_cold", "process", "current_rss_bytes"), 3000000),
            (cpu, ("memory", "after_cold", "process", "source"), "software-fixture getrusage"),
            (cpu, ("memory", "process_peak_rss_bytes"), 9999999),
            (cpu, ("memory", "process_scope"), "unqualified process GPU footprint"),
            (cpu, ("prepared", "file_read_bytes"), evidence.PREPARED_READ_BYTES + 1),
            (cpu, ("prepared", "file_read_bytes"), float(evidence.PREPARED_READ_BYTES)),
            (cpu, ("timing_scope", "transfers"), "all CUDA traffic"),
            (cpu, ("costs", "cold_first_saved_output_seconds"), 0),
            (gpu, ("memory", "after_cold", "cuda"), None),
            (gpu, ("memory", "after_cold", "cuda", "allocated_bytes"), float("inf")),
            (gpu, ("memory", "after_cold", "cuda", "reserved_bytes"), -1),
            (gpu, ("memory", "after_cold", "cuda", "allocated_bytes"), 1024.0),
            (gpu, ("memory", "after_cold", "cuda", "allocated_bytes"), 100000),
            (gpu, ("memory", "after_cold", "cuda", "peak_allocated_bytes"), 1),
            (gpu, ("memory", "after_cold", "cuda", "peak_reserved_bytes"), 1),
            (gpu, ("memory", "after_cold", "cuda", "device_free_bytes"), 2 ** 30 + 1),
            (gpu, ("memory", "after_cold", "cuda", "device_total_bytes"), 2 ** 30 + 1),
            (gpu, ("memory", "after_cold", "cuda", "unknown_counter"), 0),
        ]
        for job, path, value in alterations:
            record = fixture_receipt(job, windows)
            target = record
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            with self.subTest(path=path, value=value), self.assertRaises((ValueError, KeyError)):
                evidence.validate_job_receipt(record, job, windows,
                    invocation_head="1" * 40, context_sha256="2" * 64)
        for path in (("memory", "after_all_passes"), ("memory", "after_cold", "cuda", "device_free_bytes"),
                     ("timing_scope", "warm"), ("prepared", "file_read_bytes")):
            record = fixture_receipt(gpu, windows)
            target = record
            for key in path[:-1]:
                target = target[key]
            del target[path[-1]]
            with self.subTest(missing=path), self.assertRaises((ValueError, KeyError)):
                evidence.validate_job_receipt(record, gpu, windows,
                    invocation_head="1" * 40, context_sha256="2" * 64)

    def test_saved_verifier_reconstructs_all_jobs_and_rejects_unbound_outputs(self):
        """Sparse invented zero arrays exercise all native-sized saved comparisons."""
        windows = fixture_windows()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); science = root / "science"; science.mkdir(); parent = root / "parent"; parent.mkdir()
            hashes = {}
            for dtype in ("<f8", "<f4"):
                size = evidence.TARGETS * evidence.VOCAB * np.dtype(dtype).itemsize
                hashes[dtype] = hashlib.sha256(bytes(size)).hexdigest()
            references = {}
            for seed in evidence.SEEDS:
                for arm in evidence.ARMS:
                    name = f"seed-{seed}-{arm}-final-test.f64"
                    with (parent / name).open("wb") as stream:
                        stream.truncate(8208 * 259 * 8)
                    references[seed, arm] = dict(logits_file=name, state_sha256="c" * 64)
            for job in evidence.jobs():
                directory = science / job["directory"]; directory.mkdir()
                record = fixture_receipt(job, windows)
                for out in record["outputs"]:
                    out["sha256"] = hashes[out["dtype"]]
                    with (directory / out["path"]).open("wb") as stream:
                        stream.truncate(out["bytes"])
                (directory / "receipt.json").write_bytes(evidence.canonical_bytes(record))
            with patch.object(data, "load_prepared", return_value={}), \
                 patch.object(evidence, "selected_windows", return_value=windows), \
                 patch.object(evidence, "parent_references", return_value=references):
                result = evidence.validate_saved(science, root, parent,
                    expected_invocation_head="1" * 40, expected_context_sha256="2" * 64)
                self.assertEqual(result["status"], "PASS")
                self.assertEqual(len(result["comparisons"]), 81)
                self.assertEqual(len(result["resources"]), 36)
                self.assertEqual(len(result["comparison_details"]), 81)
                self.assertEqual(result["saved_verifier"]["forwards"], 0)
                first = science / "job-00" / "receipt.json"
                altered = evidence.read_json(first); altered["source_state_sha256"] = "e" * 64
                first.write_bytes(evidence.canonical_bytes(altered))
                with self.assertRaisesRegex(ValueError, "authenticated FINAL"):
                    evidence.validate_saved(science, root, parent,
                        expected_invocation_head="1" * 40, expected_context_sha256="2" * 64)


if __name__ == "__main__":
    unittest.main()
