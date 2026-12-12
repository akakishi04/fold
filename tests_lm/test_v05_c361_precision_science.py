"""C361 producer integration using only invented text and untrained owners.

The public native workload has no fixture switch. Its orchestration is tested
by replacing authenticated inputs and the native host boundary in this module;
those replacements do not exist in the registered executable path.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

from fold_lm.v05 import causal_byte_core_ablation as original
from fold_lm.v05 import c361_precision_adapter as adapter
from fold_lm.v05_benchmarks import c360_wikitext_data as data
from fold_lm.v05_benchmarks.c360_final_parent import FinalOwner
from fold_lm.v05_benchmarks import c361_precision_evidence as evidence
from fold_lm.v05_benchmarks import model_c361_precision_bridge as producer


class C361PrecisionScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        objects = (torch.backends, torch.backends.cuda.matmul, torch.backends.cudnn,
                   torch.backends.cudnn.conv, torch.backends.cudnn.rnn)
        saved = dict(threads=torch.get_num_threads(), deterministic=torch.are_deterministic_algorithms_enabled(),
            warn=torch.is_deterministic_algorithms_warn_only_enabled(), benchmark=torch.backends.cudnn.benchmark,
            cudnn_deterministic=torch.backends.cudnn.deterministic,
            precision=[(obj, obj.fp32_precision) for obj in objects],
            configured=adapter._CONFIGURED, cuda_configured=adapter._CUDA_CONFIGURED)

        def restore_policy():
            torch.set_num_threads(saved["threads"])
            torch.use_deterministic_algorithms(saved["deterministic"], warn_only=saved["warn"])
            torch.backends.cudnn.benchmark = saved["benchmark"]
            torch.backends.cudnn.deterministic = saved["cudnn_deterministic"]
            for obj, value in saved["precision"]:
                obj.fp32_precision = value
            adapter._CONFIGURED = saved["configured"]
            adapter._CUDA_CONFIGURED = saved["cuda_configured"]

        cls.addClassCleanup(restore_policy)
        adapter.configure_runtime("cpu")
        cls.owners = {}
        for seed in original.SEEDS:
            for arm in original.ARMS:
                model = original.CausalByteCoreComparison(seed, arm, original.CausalCoreConfig(fixture=True))
                state = evidence.canonical_bytes(original.state_record(model))
                cls.owners[seed, arm] = FinalOwner(seed, arm, state, hashlib.sha256(state).hexdigest())
        cls.short_windows = data.make_windows([dict(id=f"invented-short-{i}", text=chr(65 + i) * 3)
                                               for i in range(9)])

    def test_all_cpu_paths_save_replay_without_hidden_carry_or_state_mutation(self):
        batches = adapter.prepare_batches(self.short_windows, "cpu")
        labels, _ = evidence.parent.ordered_targets(self.short_windows)
        for arm in original.ARMS:
            arrays = {}
            for pathway in ("original_cpu64", "adapter_cpu64", "adapter_cpu32"):
                with self.subTest(arm=arm, pathway=pathway), tempfile.TemporaryDirectory() as temp:
                    model = producer._restore_owner(self.owners[360001, arm], pathway)
                    hidden_calls = []

                    def check_hidden(_module, _args, kwargs):
                        self.assertIsNone(kwargs["hidden"])
                        self.assertTrue(torch.is_inference_mode_enabled())
                        self.assertFalse(torch.is_grad_enabled())
                        hidden_calls.append(None)

                    handle = model.register_forward_pre_hook(check_hidden, with_kwargs=True)
                    try:
                        costs = {}
                        result = producer._measure_owner(model, batches, temp, pathway=pathway,
                            device="cpu", started=time.perf_counter(), costs=costs)
                    finally:
                        handle.remove()
                    self.assertEqual(len(hidden_calls), 18)
                    self.assertEqual(model.forward_calls, 18)
                    self.assertEqual(model.core_calls, 36 if arm == "core64" else 0)
                    self.assertTrue(result["state_unchanged"])
                    self.assertEqual([p["name"] for p in result["phases"]], list(evidence.PHASES))
                    self.assertEqual(sum(p["captured"] for p in result["phases"]), 2)
                    self.assertTrue(all(p["cuda_event_seconds"] is None for p in result["phases"]))
                    self.assertTrue(all(p.grad is None for p in model.parameters()))
                    if pathway == "original_cpu64":
                        self.assertTrue(all(p.requires_grad for p in model.parameters()))
                    else:
                        self.assertTrue(all(not p.requires_grad for p in model.parameters()))
                    raws = []
                    for descriptor in result["outputs"]:
                        raw = (Path(temp) / descriptor["path"]).read_bytes()
                        self.assertEqual(hashlib.sha256(raw).hexdigest(), descriptor["sha256"])
                        self.assertEqual(len(raw), descriptor["bytes"])
                        self.assertEqual(descriptor["shape"], [len(labels), 259])
                        raws.append(raw)
                    self.assertEqual(raws[0], raws[1])
                    arrays[pathway] = np.frombuffer(raws[0], dtype=evidence.dtype_for(pathway)).reshape(-1, 259)
                    self.assertGreaterEqual(costs["cold_first_saved_output_seconds"],
                                            costs["cold_first_inference_seconds"])
            for pathway, tolerance in (("adapter_cpu64", "float64"), ("adapter_cpu32", "float32")):
                metrics, _ = evidence.compare_logits(arrays["original_cpu64"], arrays[pathway], labels,
                                                     evidence.specification()[tolerance])
                self.assertTrue(metrics["passed"])

    def test_public_native_sized_worker_accounts_for_real_ninety_forward_fixture(self):
        """Real CPU computation and raw writes; only source/host boundaries are injected."""
        windows = data.make_windows([dict(id=f"invented-full-{i}", text=chr(65 + i) * 512)
                                     for i in range(16)])
        job = next(j for j in evidence.jobs() if j["seed"] == 360001
                   and j["arm"] == "core64" and j["pathway"] == "adapter_cpu32")
        events = []

        def observed(name, function):
            def wrapped(*args, **kwargs):
                events.append(name)
                return function(*args, **kwargs)
            return wrapped

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); prepared = root / evidence.PREPARED_DIRECTORY; prepared.mkdir(parents=True)
            for name, size in evidence.PREPARED_FILE_BYTES.items():
                with (prepared / name).open("wb") as stream:
                    stream.write(b"invented"); stream.truncate(size)
            output = root / "science" / job["directory"]
            memory = dict(peak_rss_bytes=12345678, current_rss_bytes=9876543, source="Windows GetProcessMemoryInfo")
            with patch.object(producer, "sys", SimpleNamespace(platform="win32")), \
                 patch.object(producer, "_process_memory", return_value=memory), \
                 patch.object(producer.parent_loader, "load_c360_final_states", side_effect=
                    observed("parent", lambda _root: tuple(self.owners.values()))) as load_parent, \
                 patch.object(data, "load_prepared", side_effect=observed("data", lambda *a, **k: {})) as load_data, \
                 patch.object(evidence, "selected_windows", return_value=windows), \
                 patch.object(adapter, "configure_runtime", side_effect=observed("configure", adapter.configure_runtime)), \
                 patch.object(producer, "_restore_owner", side_effect=observed("restore", producer._restore_owner)), \
                 patch.object(adapter, "prepare_batches", side_effect=observed("pack", adapter.prepare_batches)), \
                 patch.object(producer, "_forward_pass", side_effect=observed("pass", producer._forward_pass)), \
                 patch.object(producer, "_write_json", side_effect=observed("receipt", producer._write_json)), \
                 patch.object(original, "TrainingSession", side_effect=AssertionError("no training session")), \
                 patch.object(torch.optim, "Adam", side_effect=AssertionError("no optimizer")), \
                 patch.object(torch.Tensor, "backward", side_effect=AssertionError("no backward")):
                receipt = producer.run_job(root, output, job_index=job["index"],
                    invocation_head="1" * 40, context_sha256="2" * 64)
            self.assertEqual(events, ["configure", "parent", "data", "restore", "pack", *(["pass"] * 9), "receipt"])
            load_parent.assert_called_once_with(root.resolve())
            load_data.assert_called_once_with(prepared.resolve(), verify=False)
            self.assertEqual(receipt, evidence.read_json(output / "receipt.json"))
            self.assertEqual(receipt["work"]["forwards"], 90)
            self.assertEqual(receipt["work"]["core_calls"], 180)
            self.assertEqual(receipt["work"]["targets"], 9 * 8208)
            self.assertEqual(receipt["prepared"]["file_read_bytes"], evidence.PREPARED_READ_BYTES)
            self.assertEqual(receipt["source_state_sha256"], self.owners[360001, "core64"].state_sha256)
            self.assertEqual(receipt["parent_models"]["file_read_operations"], 1)
            self.assertEqual(receipt["parent_models"]["final_records_validated"], 9)
            self.assertTrue(receipt["state_unchanged"])
            self.assertTrue(all(n == 0 for n in receipt["transfers"].values()))
            self.assertEqual({p.name for p in output.iterdir()}, {"cold.f32", "replay.f32", "receipt.json"})
            self.assertEqual((output / "cold.f32").read_bytes(), (output / "replay.f32").read_bytes())
            self.assertEqual((output / "cold.f32").stat().st_size, 8208 * 259 * 4)
            for descriptor in receipt["outputs"]:
                self.assertEqual(evidence.sha256_file(output / descriptor["path"]), descriptor["sha256"])

    def test_invalid_native_entry_never_reads_inputs_or_initializes_runtime(self):
        with patch.object(producer.parent_loader, "load_c360_final_states") as load, \
             patch.object(adapter, "configure_runtime") as configure:
            for platform, index, head in (("linux", 0, "1" * 40), ("win32", 36, "1" * 40),
                                           ("win32", True, "1" * 40), ("win32", 0, "bad-head")):
                with self.subTest(platform=platform, index=index, head=head), \
                     patch.object(producer, "sys", SimpleNamespace(platform=platform)), self.assertRaises(ValueError):
                    producer.run_job("unused", "unused", job_index=index,
                                     invocation_head=head, context_sha256="2" * 64)
            load.assert_not_called(); configure.assert_not_called()

    def test_nonfinite_output_cannot_create_completed_evidence(self):
        model = producer._restore_owner(self.owners[360001, "gru64"], "adapter_cpu32")
        batches = adapter.prepare_batches(self.short_windows[:1], "cpu")

        def spoil(_module, _args, output):
            logits, hidden = output
            logits = logits.clone(); logits[0, 0, 0] = float("nan")
            return logits, hidden

        handle = model.register_forward_hook(spoil)
        try:
            with tempfile.TemporaryDirectory() as temp:
                with self.assertRaisesRegex(ValueError, "finite valid-target"):
                    producer._measure_owner(model, batches, temp, pathway="adapter_cpu32",
                        device="cpu", started=time.perf_counter(), costs={})
                self.assertEqual(list(Path(temp).iterdir()), [])
        finally:
            handle.remove()

    def test_finite_parameter_mutation_is_detected_after_real_passes(self):
        model = producer._restore_owner(self.owners[360001, "gru64"], "adapter_cpu32")
        batches = adapter.prepare_batches(self.short_windows[:1], "cpu")

        def mutate(module, _args, _output):
            if module.forward_calls == 1:
                with torch.no_grad():
                    module.decoder.bias[0] += .125

        handle = model.register_forward_hook(mutate)
        try:
            with tempfile.TemporaryDirectory() as temp:
                with self.assertRaisesRegex(ValueError, "state/gradients changed"):
                    producer._measure_owner(model, batches, temp, pathway="adapter_cpu32",
                        device="cpu", started=time.perf_counter(), costs={})
                self.assertEqual(model.forward_calls, 9)
                self.assertFalse((Path(temp) / "receipt.json").exists())
        finally:
            handle.remove()

    def test_output_creation_is_exclusive_and_preserves_existing_bytes(self):
        logits = torch.zeros((2, 259), dtype=torch.float32)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "cold.f32"; path.write_bytes(b"existing output")
            with self.assertRaises(FileExistsError):
                producer._save_logits(temp, "cold", logits, "adapter_cpu32", "cpu")
            self.assertEqual(path.read_bytes(), b"existing output")
            receipt = Path(temp) / "receipt.json"; receipt.write_bytes(b"existing receipt")
            with self.assertRaises(FileExistsError):
                producer._write_json(receipt, {"test": "invented"})
            self.assertEqual(receipt.read_bytes(), b"existing receipt")


if __name__ == "__main__":
    unittest.main()
