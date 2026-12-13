"""Reusable frozen reference tests with invented UTF-8 and invented weights."""
from __future__ import annotations

from contextlib import ExitStack
import copy
from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
import torch

from fold_lm.v05 import causal_byte_shared_basis as model_api
from fold_lm.v05 import frozen_byte_reference as reference
from fold_lm.v05_benchmarks import c360_wikitext_data as data
from fold_lm.v05_benchmarks import c362_final_reference as final
from fold_lm.v05_benchmarks import c362_shared_basis_contract as contract
from fold_lm.v05_benchmarks import c362_shared_basis_evidence as evidence
from fold_lm.v05_benchmarks import c363_frozen_inputs as inputs
from tests_lm.test_v05_c363_frozen_inputs import configuration, fixture_models


def invented_models():
    """Nonconstant shape-valid weights; no fit, optimizer or real parent data."""
    c = configuration()
    models = fixture_models(c)
    for row in models["records"]:
        for name, tensor in row["state"].items():
            offset = sum(name.encode("utf-8")) * .01 + (row["seed"] % 100) * .001
            values = [.06 * math.sin(index * .37 + offset) for index in range(len(tensor["values"]))]
            if name.endswith("norm.weight") or ("norms." in name and name.endswith(".weight")):
                values = [1.0 + value for value in values]
            if name == "embedding.weight":
                values[contract.PAD * c["width"]:(contract.PAD + 1) * c["width"]] = [0.0] * c["width"]
            tensor["values"] = values
        if row["stage"] == "FINAL":
            row["state"]["decoder.bias"]["values"][0] += .05
        row["state_sha256"] = contract.digest(row["state"])
    return c, models


def invented_documents():
    return [dict(id="invented-a", text="abé\n123456789"),
            dict(id="invented-b", text="雪 glyphs 🦊 x"), dict(id="tiny", text="z")]


class FrozenByteReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.threads = torch.get_num_threads()
        cls.dtype = torch.get_default_dtype()
        cls.deterministic = torch.are_deterministic_algorithms_enabled()
        torch.set_num_threads(2)
        torch.set_default_dtype(torch.float32)
        torch.use_deterministic_algorithms(True)
        cls.configuration, cls.models = invented_models()
        cls.bundle = final.fixture_final_bundle(cls.models, cls.configuration)

    @classmethod
    def tearDownClass(cls):
        torch.use_deterministic_algorithms(cls.deterministic)
        torch.set_default_dtype(cls.dtype)
        torch.set_num_threads(cls.threads)

    def owner(self, arm="shared"):
        return self.bundle.select(contract.SEEDS[0], arm)

    def test_import_does_not_load_torch_or_read_model_data(self):
        code = ("import sys; sys.path.insert(0,sys.argv[1]); "
                "assert sys.flags.isolated and sys.dont_write_bytecode; "
                "assert sys.pycache_prefix == sys.argv[2]; "
                "from unittest.mock import patch; from pathlib import Path; "
                "guard=patch.object(Path,'open',side_effect=AssertionError('data read')); guard.start(); "
                "from fold_lm.v05.frozen_byte_reference import FrozenByteReference; "
                "assert 'torch' not in sys.modules")
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix="byte-reference-import-") as temporary:
            prefix = Path(temporary) / "unused-bytecode"
            result = subprocess.run([sys.executable, "-I", "-B", "-X", "pycache_prefix=" + str(prefix),
                "-c", code, str(root), str(prefix)], cwd=root, capture_output=True, text=True, timeout=30)
            self.assertFalse(prefix.exists())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_explicit_fixture_native_and_missing_parent_boundaries_precede_constructor(self):
        owner = self.owner()
        with mock.patch.object(model_api.CausalByteSharedBasis, "__init__",
                               side_effect=AssertionError("invalid owner constructed a model")):
            with self.assertRaises(ValueError):
                reference.FrozenByteReference(owner)
            with self.assertRaises(ValueError):
                reference.FrozenByteReference.from_fixture(replace(owner, test_fixture=False))
            with self.assertRaises(ValueError):
                reference.FrozenByteReference.from_fixture(replace(owner, state_sha256="0" * 64))
            with tempfile.TemporaryDirectory() as root, self.assertRaises(ValueError):
                reference.FrozenByteReference.from_repository(root, seed=owner.seed, arm=owner.arm)

    def test_one_retained_model_reuses_state_across_calls_without_training_or_file_io(self):
        created, restored = [], []
        original_init, original_restore = model_api.CausalByteSharedBasis.__init__, model_api.restore_state
        def construct(model, *args, **kwargs):
            original_init(model, *args, **kwargs)
            created.append(model)
        def restore(model, state):
            restored.append(model)
            return original_restore(model, state)
        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(model_api.CausalByteSharedBasis, "__init__", construct))
            stack.enter_context(mock.patch.object(model_api, "restore_state", restore))
            for obj, name in ((model_api, "TrainingSession"), (model_api, "initialize_seed_owners"),
                (torch.optim.Optimizer, "__init__"), (torch.Tensor, "backward"),
                (torch.autograd, "backward"), (torch.autograd, "grad"),
                (torch, "load"), (torch, "save"), (data, "load_prepared"),
                (inputs, "build_dataset"), (inputs, "_read_authenticated"),
                (Path, "open"), (torch.cuda, "init"), (torch.cuda, "_lazy_init")):
                stack.enter_context(mock.patch.object(obj, name,
                    side_effect=AssertionError("unexpected reference operation: " + name)))
            ref = reference.FrozenByteReference.from_fixture(self.owner())
            first = ref.score_documents(invented_documents())
            second = ref.score_documents(invented_documents())
        self.assertEqual(len(created), 1)
        self.assertEqual(restored, created)
        self.assertIs(ref._model, created[0])
        self.assertNotIsInstance(ref, torch.nn.Module)
        self.assertTrue(all(not hasattr(ref, name) for name in ("train", "fit", "optimizer", "generate")))
        self.assertEqual(first["metrics"], second["metrics"])
        self.assertEqual(first["input"], second["input"])
        self.assertEqual(first["work"], second["work"])
        self.assertEqual(ref._model.forward_calls, first["work"]["evaluation_forwards"] * 2)
        self.assertEqual(ref._model.core_calls, ref._model.forward_calls * 2)
        self.assertEqual(contract.digest(model_api.state_record(ref._model)), self.owner().state_sha256)
        self.assertTrue(all(p.requires_grad and p.grad is None for p in ref._model.parameters()))
        for key in ("model_constructions_this_call", "parent_restores_this_call", "optimizer_constructions",
                    "backward_calls", "optimizer_updates", "training_forwards", "memory_sessions_executed"):
            self.assertEqual(first["work"][key], 0)

    def test_both_arms_match_unchanged_raw_logits_and_metrics_for_utf8_padding_and_global_batches(self):
        documents = invented_documents()
        for arm in contract.ARMS:
            with self.subTest(arm=arm):
                owner = self.owner(arm)
                ref = reference.FrozenByteReference.from_fixture(owner)
                raw_seen = []
                original_metrics = evidence._metrics
                def inspect(raw, labels, document_ids):
                    raw_seen.append(raw.copy())
                    return original_metrics(raw, labels, document_ids)
                with mock.patch.object(evidence, "_metrics", inspect):
                    result = ref.score_documents(documents)
                model = model_api.CausalByteSharedBasis(owner.seed, owner.arm,
                    model_api.SharedBasisConfig(**self.configuration))
                model_api.restore_state(model, owner.state_record())
                model.eval()
                windows = data.make_windows(documents, seq_len=self.configuration["window"])
                labels, ids = evidence._ordered_targets(windows, self.configuration["window"])
                blocks = [logits.numpy() for logits, _, _ in model_api.evaluate_windows(model, windows)]
                raw = np.concatenate(blocks)
                np.testing.assert_array_equal(raw_seen[0], raw)
                self.assertGreater(float(np.max(np.abs(raw[0] - raw[-1]))), 0)
                self.assertEqual(result["metrics"], original_metrics(raw, labels, ids))
                self.assertEqual(result["input"]["counts"]["batches"],
                                 math.ceil(len(windows) / self.configuration["batch_size"]))
                self.assertEqual(result["work"]["evaluation_forwards"], model.forward_calls)
                self.assertEqual(result["resources"]["logit_buffer_bytes"], len(labels) * 259 * 8)
                self.assertEqual(result["metrics"]["eos"]["targets"], len(documents))
                self.assertEqual(result["metrics"]["byte"]["targets"], sum(len(d["text"].encode()) for d in documents))

    def test_input_snapshot_and_every_returned_mutable_value_are_detached(self):
        ref = reference.FrozenByteReference.from_fixture(self.owner())
        documents = invented_documents()
        expected = ref.score_documents(copy.deepcopy(documents))
        original_evaluate = model_api.evaluate_windows
        def mutate_caller(model, windows):
            documents[0]["text"] = "caller changed this after validation"
            documents[1]["id"] = "changed caller id"
            return original_evaluate(model, windows)
        with mock.patch.object(model_api, "evaluate_windows", mutate_caller):
            got = ref.score_documents(documents)
        self.assertEqual(got["input"], expected["input"])
        self.assertEqual(got["metrics"], expected["metrics"])
        got["configuration"]["width"] = 1000
        got["provenance"]["final_state_hashes"][0]["state_sha256"] = "0" * 64
        got["owner_load_resources"]["model_constructions"] = 999
        got["input"]["documents"][0]["sha256"] = "0" * 64
        got["metrics"]["documents"].clear()
        got["work"]["optimizer_updates"] = 100
        again = ref.score_documents(invented_documents())
        for key in ("configuration", "provenance", "owner_load_resources", "input", "metrics", "work"):
            self.assertEqual(again[key], expected[key])
        json.dumps(again, allow_nan=False)

    def test_invalid_or_oversized_input_is_rejected_before_any_forward_and_does_not_poison_reuse(self):
        ref = reference.FrozenByteReference.from_fixture(self.owner())
        bad = [None, [], (), [dict(id="x", text="")], [dict(id="", text="a")],
            [dict(id="x", text=True)], [dict(id="x", text="a", extra=0)],
            [dict(id="x", text="a"), dict(id="x", text="b")],
            [dict(id="x\0", text="a")], [dict(id="x\r", text="a")], [dict(id="x\n", text="a")],
            [dict(id="é" * 65, text="a")], [dict(id="x", text="a" * 8193)],
            [dict(id="x", text="é" * 4097)], [dict(id="x", text="\ud800")],
            [dict(id=str(i), text="a") for i in range(65)],
            [dict(id=str(i), text="a" * 8192) for i in range(9)]]
        with mock.patch.object(model_api.CausalByteSharedBasis, "forward",
                               side_effect=AssertionError("invalid input forwarded")):
            for case in bad:
                with self.subTest(case_type=type(case).__name__), self.assertRaises(ValueError):
                    ref.score_documents(case)
        self.assertEqual((ref._model.forward_calls, ref._model.core_calls), (0, 0))
        self.assertGreater(ref.score_documents(invented_documents())["work"]["evaluation_forwards"], 0)

    def test_exact_input_bounds_are_accepted_without_silent_prefixing(self):
        maximum = [dict(id=str(i), text="a" * 8192) for i in range(8)]
        copied, metadata, total = reference._documents_snapshot(maximum)
        self.assertEqual(copied, maximum)
        self.assertIsNot(copied[0], maximum[0])
        self.assertEqual(total, 65536)
        self.assertEqual(sum(d["utf8_bytes"] for d in metadata), 65536)
        documents = [dict(id="é" * 64 if i == 0 else str(i), text="a") for i in range(64)]
        self.assertEqual(len(reference._documents_snapshot(documents)[0]), 64)
        raw_limit = (reference.MAX_TOTAL_BYTES + reference.MAX_DOCUMENTS) * contract.VOCAB * 8
        self.assertEqual(raw_limit, 135923200)

    def test_parameter_mode_dtype_gradient_and_identity_mutations_fail_before_forward(self):
        mutations = (
            lambda m: m.decoder.bias.data.add_(.25),
            lambda m: m.train(),
            lambda m: m.gru.train(),
            lambda m: m.core.set_execution_mode("gemm_native"),
            lambda m: m.float(),
            lambda m: setattr(m.decoder.bias, "grad", torch.zeros_like(m.decoder.bias)),
            lambda m: setattr(m, "seed", contract.SEEDS[1]),
        )
        for index, mutate in enumerate(mutations):
            with self.subTest(mutation=index):
                ref = reference.FrozenByteReference.from_fixture(self.owner())
                mutate(ref._model)
                with mock.patch.object(model_api.CausalByteSharedBasis, "forward",
                                       side_effect=AssertionError("changed owner forwarded")), self.assertRaises(ValueError):
                    ref.score_documents(invented_documents())
                self.assertEqual(ref._model.forward_calls, 0)

    def test_end_of_call_state_check_blocks_a_mutation_during_scoring(self):
        ref = reference.FrozenByteReference.from_fixture(self.owner())
        original = model_api.evaluate_windows
        def mutate(model, windows):
            for batch in original(model, windows):
                yield batch
            model.decoder.bias.data.add_(.25)
        with mock.patch.object(model_api, "evaluate_windows", mutate), \
             self.assertRaisesRegex(ValueError, "FINAL state changed"):
            ref.score_documents(invented_documents())

    def test_external_or_incomplete_forward_work_is_detected_before_reuse(self):
        ref = reference.FrozenByteReference.from_fixture(self.owner())
        original = model_api.evaluate_windows
        def incomplete(model, windows):
            for batch in original(model, windows):
                yield batch
                raise RuntimeError("invented interrupted scoring")
        with mock.patch.object(model_api, "evaluate_windows", incomplete), \
             self.assertRaisesRegex(RuntimeError, "interrupted scoring"):
            ref.score_documents(invented_documents())
        with mock.patch.object(model_api.CausalByteSharedBasis, "forward",
                               side_effect=AssertionError("incomplete reference reused")), \
             self.assertRaisesRegex(ValueError, "incomplete previous"):
            ref.score_documents(invented_documents())

        # GRU work happens before either accepted owner counter advances. A
        # failure here must still permanently stop this reference's reuse.
        ref = reference.FrozenByteReference.from_fixture(self.owner())
        original_gru = ref._model.gru.forward
        def incomplete_gru(*args, **kwargs):
            original_gru(*args, **kwargs)
            raise RuntimeError("invented interrupted GRU")
        with mock.patch.object(ref._model.gru, "forward", incomplete_gru), \
             self.assertRaisesRegex(RuntimeError, "interrupted GRU"):
            ref.score_documents(invented_documents())
        self.assertEqual((ref._model.forward_calls, ref._model.core_calls), (0, 0))
        with mock.patch.object(model_api.CausalByteSharedBasis, "forward",
                               side_effect=AssertionError("partially evaluated reference reused")), \
             self.assertRaisesRegex(ValueError, "incomplete previous"):
            ref.score_documents(invented_documents())

    def test_cpu_rng_and_explicit_global_settings_are_preserved(self):
        before = torch.get_rng_state().clone()
        python_rng = random.getstate()
        numpy_rng = np.random.get_state()
        ref = reference.FrozenByteReference.from_fixture(self.owner())
        self.assertTrue(torch.equal(before, torch.get_rng_state()))
        ref.score_documents(invented_documents())
        self.assertTrue(torch.equal(before, torch.get_rng_state()))
        self.assertEqual(python_rng, random.getstate())
        after = np.random.get_state()
        self.assertEqual(numpy_rng[0], after[0])
        np.testing.assert_array_equal(numpy_rng[1], after[1])
        self.assertEqual(numpy_rng[2:], after[2:])
        self.assertEqual(torch.get_num_threads(), 2)
        self.assertEqual(torch.get_default_dtype(), torch.float32)
        self.assertTrue(torch.are_deterministic_algorithms_enabled())

    def test_unqualified_global_settings_reject_without_repair_or_constructor(self):
        for name, changed in (("get_num_threads", 1), ("get_default_dtype", torch.float64),
                              ("are_deterministic_algorithms_enabled", False)):
            with self.subTest(setting=name), mock.patch.object(torch, name, return_value=changed), \
                 mock.patch.object(model_api.CausalByteSharedBasis, "__init__",
                                   side_effect=AssertionError("bad settings constructed a model")), \
                 mock.patch.object(torch, "set_num_threads", side_effect=AssertionError("changed threads")), \
                 mock.patch.object(torch, "set_default_dtype", side_effect=AssertionError("changed dtype")), \
                 mock.patch.object(torch, "use_deterministic_algorithms", side_effect=AssertionError("changed determinism")), \
                 self.assertRaises(ValueError):
                reference.FrozenByteReference.from_fixture(self.owner())
        ref = reference.FrozenByteReference.from_fixture(self.owner())
        with mock.patch.object(torch, "are_deterministic_algorithms_enabled", return_value=False), \
             mock.patch.object(model_api.CausalByteSharedBasis, "forward",
                               side_effect=AssertionError("bad settings forwarded")), self.assertRaises(ValueError):
            ref.score_documents(invented_documents())

    def test_scores_report_bound_provenance_and_costs_without_a_scientific_gate(self):
        owner = self.owner()
        ref = reference.FrozenByteReference.from_fixture(owner)
        result = ref.score_documents(invented_documents())
        self.assertTrue(result["software_score_only"])
        self.assertTrue(result["test_fixture"])
        self.assertEqual((result["seed"], result["arm"]), (owner.seed, owner.arm))
        self.assertEqual(result["parent_binding"], owner.parent_binding)
        self.assertEqual(result["parent_state_sha256"], owner.state_sha256)
        self.assertEqual(result["configuration"], owner.configuration())
        self.assertEqual(result["provenance"], owner.provenance_record())
        self.assertEqual(result["owner_load_resources"]["model_constructions"], 1)
        self.assertEqual(result["owner_load_resources"]["parent_model_restores"], 1)
        self.assertIsNone(result["owner_load_resources"]["source_load_seconds"])
        self.assertEqual(result["owner_load_resources"]["logical_parameter_bytes"],
                         sum(p.numel() * p.element_size() for p in ref._model.parameters()))
        self.assertTrue(all(result["resources"][k] >= 0 for k in
            ("evaluation_seconds", "metric_seconds", "state_verification_seconds", "score_wall_seconds")))
        self.assertGreaterEqual(result["resources"]["score_wall_seconds"], result["resources"]["evaluation_seconds"])
        self.assertFalse({"gate", "status", "scientific_execution_valid", "raw_logits", "hidden_state"} & set(result))
        for source, record in zip(invented_documents(), result["input"]["documents"]):
            self.assertEqual(record["sha256"], hashlib.sha256(source["text"].encode()).hexdigest())
        self.assertEqual(result["semantics"]["runtime_qualification"], "not assessed by this API")


if __name__ == "__main__":
    unittest.main()
