"""Synthetic C360 consumer contracts; no corpus download or scientific fit."""
from __future__ import annotations

import contextlib
import copy
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import torch

from tools import c360_execution as ex

HEAD = "1" * 40
SHA = "2" * 64
REPO = Path(__file__).resolve().parents[1]


def work_receipt():
    instances, optimizers = [], []
    for phase in range(3):
        for seed in ex.SEEDS:
            for arm in ex.ARMS:
                tf = ex.STEPS if phase == 0 else 0
                index = len(instances)
                instances.append(dict(index=index, seed=seed, arm=arm, parameters=ex.PARAMETERS[arm],
                    training_forwards=tf, evaluation_forwards=30,
                    core_calls=2 * (tf + 30) if arm == "core64" else 0))
                if phase == 0:
                    optimizers.append(dict(index=len(optimizers), model_instance=index, seed=seed, arm=arm, updates=512))
    return dict(policy=ex.TRAINING_POLICY, model_instances=instances, optimizers=optimizers,
        optimizer_updates=4608, backward_calls=4608, training_forwards=4608, evaluation_forwards=810,
        core_calls=3612, training_core_calls=3072, evaluation_core_calls=540,
        torch_checkpoint_reads=0, torch_checkpoint_writes=0, parent_models_loaded=0)


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.folder = self.root / "runs" / (ex.RUN_PREFIX + "a" * 32)
        torch.set_num_threads(2)

    def preflight_mocks(self, prepare):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        calls = []
        stack.enter_context(patch.object(ex, "active_guard", side_effect=lambda *a: calls.append("guard") or HEAD))
        stack.enter_context(patch.object(ex.b, "native_runtime_identity", return_value={"identity": "fixture"}))
        stack.enter_context(patch.object(ex.sys, "executable", str(self.root / ".venv-py31315/Scripts/python.exe")))
        stack.enter_context(patch.object(ex, "accepted_certificate", return_value={"runtime": {"identity": {"identity": "fixture"}}}))
        stack.enter_context(patch.object(ex, "check_source_reuse", side_effect=lambda *a: calls.append("source") or {}))
        stack.enter_context(patch.object(ex, "accepted_parent", return_value={}))
        stack.enter_context(patch.object(ex, "data_spec", return_value=SimpleNamespace(prepare_data=prepare)))
        stack.enter_context(patch.object(ex, "direct_inputs", side_effect=lambda *a: calls.append("data-verified") or []))
        stack.enter_context(patch.object(ex.b, "source_snapshot", return_value={}))
        stack.enter_context(patch.object(ex, "emit"))
        return calls

    def test_registration_seal_and_explicit_scope(self):
        self.assertEqual(ex.validate_registration(), ex.registration())
        self.assertEqual(len(ex.ADDITIONS), len(set(ex.ADDITIONS)))
        self.assertEqual(len(ex.NEW_PATHS), 15)
        self.assertIn("docs/research-direction-after-c359.md", ex.ADDITIONS)
        self.assertIn("docs/experiment-ledger-addendum-c359-acceptance.md", ex.ADDITIONS)
        self.assertEqual(ex.registration()["parent_models_loaded"], 0)

    def test_modified_registration_rejected(self):
        value = copy.deepcopy(ex.registration())
        value["steps_per_owner"] += 1
        with patch.object(ex, "registration", return_value=value):
            with self.assertRaisesRegex(ValueError, "seal"):
                ex.validate_registration()

    def test_source_review_and_prepare_precede_reservation(self):
        calls = []
        def prepare(*args, **kwargs):
            calls.append("prepare")
            self.assertFalse((self.root / ex.ATTEMPT_DIRECTORY).exists())
            self.assertFalse(self.folder.exists())
        ordering = self.preflight_mocks(prepare)
        checked = ex.preflight(self.root, HEAD, self.folder)
        self.assertEqual(checked["reviewed_source_head"], HEAD)
        self.assertEqual(calls, ["prepare"])
        self.assertEqual(ordering, ["guard", "source", "data-verified", "guard"])
        self.assertFalse((self.root / ex.ATTEMPT_DIRECTORY).exists())
        ex.claim_attempt(self.root, HEAD, self.folder)
        self.assertTrue(ex.attempt_path(self.root, HEAD).is_file())

    def test_prepare_failure_does_not_consume_attempt(self):
        def fail(*args, **kwargs):
            raise OSError("synthetic network failure")
        self.preflight_mocks(fail)
        with self.assertRaisesRegex(OSError, "synthetic network"):
            ex.preflight(self.root, HEAD, self.folder)
        self.assertFalse((self.root / ex.ATTEMPT_DIRECTORY).exists())
        self.assertFalse(self.folder.exists())

    def test_source_failure_prevents_prepare(self):
        prepare = unittest.mock.Mock()
        self.preflight_mocks(prepare)
        with patch.object(ex, "check_source_reuse", side_effect=ValueError("source mismatch")):
            with self.assertRaisesRegex(ValueError, "source mismatch"):
                ex.preflight(self.root, HEAD, self.folder)
        prepare.assert_not_called()

    def test_attempt_is_exclusive_across_heads(self):
        first = ex.claim_attempt(self.root, HEAD, self.folder)
        self.assertEqual(ex.check_attempt(self.root, HEAD, self.folder), first)
        with self.assertRaisesRegex(ValueError, "existing C360"):
            ex.claim_attempt(self.root, "3" * 40, self.root / "runs" / (ex.RUN_PREFIX + "b" * 32))

    def test_partial_reservation_still_prevents_retry(self):
        (self.root / ex.ATTEMPT_DIRECTORY).mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "existing C360"):
            ex.no_prior_attempt(self.root)

    def test_corrupt_attempt_binding_rejected(self):
        ex.claim_attempt(self.root, HEAD, self.folder)
        path = ex.attempt_path(self.root, HEAD)
        value = ex.b.read_json(path)
        value["automatic_retry"] = True
        path.write_bytes(ex.b.canonical_bytes(value))
        with self.assertRaisesRegex(ValueError, "attempt binding"):
            ex.check_attempt(self.root, HEAD, self.folder)

    def test_attempt_folder_must_stay_in_runs(self):
        with self.assertRaisesRegex(ValueError, "unique C360"):
            ex.folder_contract(self.root, self.root / "outside")

    def test_active_state_and_review_are_current_only(self):
        doc = self.root / "docs/experiment-ledger-and-handoff.md"
        doc.parent.mkdir()
        text = ("## Formal state\nC360 ACTIVE / NOT YET JUDGED\n"
                "c360_post_authoring_review = PASS\nc360_reviewed_source_head = " + HEAD + "\n## History\n")
        doc.write_text(text)
        with patch.object(ex, "validate_registration"), patch.object(ex.b, "guard_tree"), patch.object(ex.b, "review_bridge"):
            self.assertEqual(ex.active_guard(self.root, HEAD), HEAD)
            for changed in (text.replace("C360 ACTIVE", "C359 ACTIVE"),
                            text.replace("review = PASS", "review = PENDING"),
                            text.replace("## History", "C361 ACTIVE / NOT YET JUDGED\n## History")):
                doc.write_text(changed)
                with self.assertRaises(ValueError):
                    ex.active_guard(self.root, HEAD)

    def test_additions_cannot_hide_frozen_or_unregistered_source(self):
        certificate = {"current_source": {"frozen": {"old.py": {"blob": "old"}}}}
        source = {"frozen": {"old.py": {"blob": "old"}, "new.py": {"blob": "new"}}, "unqualified_consumer": {}}
        with patch.object(ex, "preserve_accepted_source"), patch.object(ex.b, "source_snapshot", return_value=source), \
             patch.object(ex, "ADDITIONS", ("new.py",)), patch.object(ex, "consumer_pins", return_value={"new.py": "new"}):
            self.assertEqual(ex.check_source_reuse(self.root, HEAD, certificate), source)
            source["frozen"]["extra.py"] = {"blob": "extra"}
            with self.assertRaisesRegex(ValueError, "unregistered"):
                ex.check_source_reuse(self.root, HEAD, certificate)
            del source["frozen"]["extra.py"]
            source["frozen"]["old.py"] = {"blob": "changed"}
            with self.assertRaisesRegex(ValueError, "frozen Q1"):
                ex.check_source_reuse(self.root, HEAD, certificate)

    def test_prepared_bytes_are_hashed_before_parsing(self):
        target = self.root / ex.PREPARED_DIRECTORY
        target.mkdir(parents=True)
        for name in ex.PREPARED_FILES:
            (target / name).write_bytes(name.encode())
        events = []
        def hashing(path):
            events.append(Path(path).name)
            return ex.b.sha256_file(path)
        def load(*args, **kwargs):
            self.assertEqual(events, list(ex.PREPARED_FILES))
            return {}
        with patch.object(ex, "data_spec", return_value=SimpleNamespace(load_prepared=load)):
            rows = ex.direct_inputs(self.root, hashing)
        self.assertEqual(len(rows), 3)
        self.assertEqual(events, list(ex.PREPARED_FILES) * 2)

    def test_actual_loader_plan_uses_ids_not_hardcoded_count(self):
        groups = [{"module": "tests.synthetic", "test_ids": ["tests.synthetic.T.test_a", "tests.synthetic.T.test_b"]}]
        with patch.object(ex, "loaded_groups", return_value=groups), patch.object(ex, "TEST_MODULES", ("tests.synthetic",)), \
             patch.object(ex, "validate_registration"):
            plan = ex.build_plan(HEAD)
            self.assertEqual(ex.validate_plan(plan), groups[0]["test_ids"])
            plan["test_ids_sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "ordered test"):
                ex.validate_plan(plan)

    def test_worker_command_has_isolation_and_bound_module_args(self):
        args = ex.fresh_command(self.root, self.folder, HEAD, "module", SHA, index=2, plan_sha="4"*64)
        for expected in ("-I", "-B", "faulthandler", "--module-index", "2", "--context-sha256", SHA):
            self.assertIn(expected, args)
        self.assertTrue(any(a.startswith("pycache_prefix=") for a in args))
        with self.assertRaisesRegex(ValueError, "module arguments"):
            ex.fresh_command(self.root, self.folder, HEAD, "science", SHA, index=0)

    def test_log_markers_are_unique(self):
        path = self.root / "child.log"
        line = "event = " + ex.b.canonical_bytes({"id": 1}).decode()
        path.write_text(line)
        ex.marker(path, "event", {"id": 1})
        path.write_text(line + line)
        with self.assertRaisesRegex(ValueError, "unique log marker"):
            ex.marker(path, "event", {"id": 1})

    def test_work_receipt_requires_all_seeds_and_full_budget(self):
        ex.validate_training_scope(work_receipt())
        for name in ("optimizer_updates", "backward_calls", "training_forwards", "evaluation_forwards",
                     "core_calls", "training_core_calls", "evaluation_core_calls"):
            value = work_receipt()
            value[name] -= 1
            with self.assertRaisesRegex(ValueError, "actual C360"):
                ex.validate_training_scope(value)
        value = work_receipt()
        value["optimizers"][0]["updates"] -= 1
        with self.assertRaises(ValueError):
            ex.validate_training_scope(value)

    def test_native_scope_rejects_fixture_constructor(self):
        model = ex.model_spec()
        config = model.CausalCoreConfig(width=4, window=4, batch_size=1, steps=2, mid_step=1, fixture=True)
        with ex.training_scope():
            with self.assertRaisesRegex(ValueError, "fixture forbidden"):
                model.CausalByteCoreComparison(ex.SEEDS[0], "core64", config)

    def test_native_scope_observes_synthetic_step_and_effective_settings(self):
        model_module = ex.model_spec()
        with ex.training_scope() as observed:
            model = model_module.CausalByteCoreComparison(ex.SEEDS[0], "core64")
            optimizer = torch.optim.Adam(model.parameters(), lr=.003, foreach=False)
            x = torch.tensor([[257, 65]], dtype=torch.int64)
            logits, _ = model(x)
            loss = torch.nn.functional.cross_entropy(logits.reshape(-1, 259), torch.tensor([65, 66]))
            loss.backward()
            optimizer.step()
            self.assertEqual(observed["training_forwards"], 1)
            self.assertEqual(observed["backward_calls"], 1)
            self.assertEqual(observed["optimizer_updates"], 1)
            self.assertEqual(observed["core_calls"], 2)
            self.assertEqual(observed["training_core_calls"], 2)
            optimizer.param_groups[0]["lr"] = .004
            optimizer.zero_grad()
            logits, _ = model(x)
            logits.sum().backward()
            with self.assertRaisesRegex(ValueError, "Adam settings"):
                optimizer.step()

    def test_native_scope_rejects_partial_foreign_and_duplicate_optimizers(self):
        model_module = ex.model_spec()
        with ex.training_scope():
            model = model_module.CausalByteCoreComparison(ex.SEEDS[0], "core64")
            with self.assertRaisesRegex(ValueError, "omits"):
                torch.optim.Adam([next(model.parameters())], lr=.003, foreach=False)
            with self.assertRaisesRegex(ValueError, "foreign"):
                torch.optim.Adam([torch.nn.Parameter(torch.ones(1, dtype=torch.float64))], lr=.003, foreach=False)
            torch.optim.Adam(model.parameters(), lr=.003, foreach=False)
            with self.assertRaisesRegex(ValueError, "one optimizer"):
                torch.optim.Adam(model.parameters(), lr=.003, foreach=False)

    def test_real_native_guard_survives_synthetic_json_continuation(self):
        model_module = ex.model_spec()
        rows = [dict(id="invented-only", inputs=[257, 120, 113, 120], targets=[120, 113, 120, 258])]
        with ex.training_scope() as observed:
            session = model_module.TrainingSession(ex.SEEDS[0], rows, arm="core64", identities={"fixture_data": "invented bytes only"})
            try:
                session.update()
                checkpoint = session.checkpoint()
                path = self.root / "synthetic-checkpoint.json"
                ex.b.write_new_json(path, checkpoint)
                model_id, optimizer_id = id(session.model), id(session.optimizer)
                session.restore_checkpoint(ex.b.read_json(path))
                self.assertEqual(id(session.model), model_id)
                self.assertEqual(id(session.optimizer), optimizer_id)
                session.update()
            finally:
                session.close()
        self.assertEqual(len(observed["model_instances"]), 1)
        self.assertEqual(len(observed["optimizers"]), 1)
        self.assertEqual(observed["core_calls"], 4)
        for name in ("optimizer_updates", "training_forwards", "backward_calls"):
            self.assertEqual(observed[name], 2)

    def test_native_scope_rejects_checkpoint_io(self):
        with ex.training_scope():
            with self.assertRaisesRegex(ValueError, "torch.load/save"):
                torch.load(self.root / "nothing.pt", weights_only=True)
            with self.assertRaisesRegex(ValueError, "torch.load/save"):
                torch.save({}, self.root / "nothing.pt")

    def test_saved_verification_rejects_neural_work(self):
        model = torch.nn.Linear(1, 1)
        x = torch.ones(1, requires_grad=True)
        with ex.saved_only():
            for action in (lambda: torch.nn.Linear(1, 1), lambda: model(x), lambda: x.backward(),
                           lambda: torch.load(self.root / "absent.pt", weights_only=True),
                           lambda: torch.optim.Adam(model.parameters())):
                with self.assertRaisesRegex(ValueError, "saved verifier"):
                    action()

    def test_output_inventory_hashes_manifest_members_and_summary(self):
        directory = self.folder / "science"
        directory.mkdir(parents=True)
        (directory / "payload.f64").write_bytes(b"12345678")
        manifest = {"schema": "fold-c360-artifacts-v1", "files": [{"path": "payload.f64", "bytes": 8,
                     "sha256": ex.b.sha256_file(directory / "payload.f64")}]}
        ex.b.write_new_json(directory / "artifacts-manifest.json", manifest)
        ex.b.write_new_json(directory / "validation-summary.json", {"synthetic": True})
        rows = ex.output_inventory(self.root, self.folder)
        self.assertEqual({r["path"] for r in rows}, {"payload.f64", "artifacts-manifest.json", "validation-summary.json"})
        # The complete-output bound includes both metadata files; the payload
        # alone fits even when the actual closed directory is one byte over.
        total = sum(row["bytes"] for row in rows)
        with patch.object(ex, "MAX_SCIENCE_OUTPUT_BYTES", total):
            self.assertEqual(ex.output_inventory(self.root, self.folder), rows)
        with patch.object(ex, "MAX_SCIENCE_OUTPUT_BYTES", total - 1):
            with self.assertRaisesRegex(ValueError, "complete science output byte budget"):
                ex.output_inventory(self.root, self.folder)
        (directory / "unexpected.bin").write_bytes(b"x")
        with self.assertRaisesRegex(ValueError, "unregistered science output"):
            ex.output_inventory(self.root, self.folder)

    def test_output_inventory_rejects_changed_payload(self):
        directory = self.folder / "science"
        directory.mkdir(parents=True)
        (directory / "payload.f64").write_bytes(b"12345678")
        ex.b.write_new_json(directory / "artifacts-manifest.json", {"schema": "fold-c360-artifacts-v1",
            "files": [{"path": "payload.f64", "bytes": 8, "sha256": "0"*64}]})
        with self.assertRaisesRegex(ValueError, "output bytes"):
            ex.output_inventory(self.root, self.folder)

    def test_final_artifacts_follow_final_uncached_reread(self):
        # Exercise the production parent ordering with synthetic stage receipts.
        events = []
        self.folder.mkdir(parents=True)
        source = {"tree": "4"*40, "frozen_sha256": SHA, "controls_sha256": SHA,
                  "unqualified_consumer_sha256": SHA}
        certificate = {"runtime": {"identity": {}, "inventory": {"files": {}}}}
        identity = {"invocation_head": HEAD, "pid": 10, "parent_pid": 1,
                    "runtime_identity_sha256": ex.b.digest({})}
        @contextlib.contextmanager
        def cache(*args):
            yield SimpleNamespace(sha=ex.b.sha256_file)
            events.append("final-reread")
        def verifier(*args, **kwargs):
            candidate = ex.b.read_json(self.folder / "execution-candidate.json")
            receipt = {"schema": "fold-c360-independent-v1", "status": "PASS", "invocation_head": HEAD,
                       "candidate_sha256": ex.b.digest(candidate), "context_sha256": candidate["context_sha256"],
                       "identity": identity, "model_constructions": 0, "model_forwards": 0,
                       "saved_reconstruction": True, "seconds": .1}
            ex.b.write_new_json(self.folder / "independent-verification.json", receipt)
            (self.folder / "independent-verification.log").write_text("c360_independent_verifier = " + ex.b.canonical_bytes(receipt).decode())
            return 10
        def guard(*args):
            events.append("guard")
            return HEAD
        original_write = ex.b.write_new_json
        def writing(path, value):
            if Path(path).name in ("summary.json", "execution-envelope.json"):
                self.assertIn("final-reread", events)
                self.assertEqual(events[-1], "guard")
            original_write(path, value)
        science = {"summary": {"status": "FAIL"}, "outputs": [], "training_scope": work_receipt()}
        with contextlib.ExitStack() as stack:
            for owner, name, value in (
                (ex, "active_guard", guard), (ex, "check_attempt", lambda *a: None),
                (ex.shared, "locked_cache", cache), (ex.b, "load_verified_baseline", lambda *a, **k: certificate),
                (ex, "consumer_pins", lambda *a: {}), (ex, "check_source_reuse", lambda *a: source),
                (ex, "direct_inputs", lambda *a: []), (ex, "accepted_parent", lambda *a: {}),
                (ex, "registration", lambda: {}), (ex.b, "tree_blobs", lambda *a: {}),
                (ex, "execute_current_tests", lambda *a: {}), (ex, "run_science", lambda *a: (science, {})),
                (ex, "validate_candidate", lambda x: x), (ex.shared, "run_logged", verifier),
                (ex.shared, "check_phase_identity", lambda *a: "direct"),
                (ex, "verify_current_tests", lambda *a: None), (ex, "validate_science_proof", lambda *a: None),
                (ex.shared, "phase_identity", lambda *a: identity), (ex.b, "write_new_json", writing),
                (ex, "emit", lambda *a: None)):
                stack.enter_context(patch.object(owner, name, value))
            result = ex.run(self.root, self.folder, HEAD)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(result["scientific_execution_valid"])
        self.assertEqual(events, ["guard", "final-reread", "guard"])

    def test_immutable_c359_publication_contract(self):
        head = ex.b.git(REPO, "rev-parse", "HEAD")
        value = ex.accepted_parent(REPO, head)
        self.assertEqual(value["scientific_status"], "PASS")
        self.assertTrue(value["scientific_execution_valid"])
        self.assertFalse(value["parent_raw_archives_read"])

    def test_scope_rejects_wrong_arm_and_owner_parameter_accounting(self):
        for mutation in (lambda value: value["model_instances"][0].update(arm="core64"),
                         lambda value: value["model_instances"][0].update(parameters=93011),
                         lambda value: value["optimizers"][0].update(model_instance=9),
                         lambda value: value["model_instances"][1].update(core_calls=0)):
            value = work_receipt()
            mutation(value)
            with self.assertRaisesRegex(ValueError, "actual C360"):
                ex.validate_training_scope(value)

    def test_paired_owners_get_distinct_native_optimizers(self):
        model = ex.model_spec()
        with ex.training_scope() as observed:
            owners, pairing = model.initialize_seed_owners(ex.SEEDS[0])
            for arm in ex.ARMS:
                torch.optim.Adam(owners[arm].parameters(), lr=.003, foreach=False)
            self.assertTrue(pairing["equal"] and pairing["independent_storage"])
            self.assertEqual([r["arm"] for r in observed["model_instances"]], list(ex.ARMS))
            self.assertEqual([r["arm"] for r in observed["optimizers"]], list(ex.ARMS))
            self.assertEqual(observed["core_calls"], 0)

    def test_controls_do_not_call_core_and_candidate_evaluation_calls_twice(self):
        model = ex.model_spec()
        with ex.training_scope() as observed:
            owners, _ = model.initialize_seed_owners(ex.SEEDS[0])
            with torch.no_grad():
                for arm in ex.ARMS:
                    owners[arm].eval()(torch.tensor([[257, 120]], dtype=torch.int64))
            self.assertEqual(observed["training_forwards"], 0)
            self.assertEqual(observed["evaluation_forwards"], 3)
            self.assertEqual(observed["training_core_calls"], 0)
            self.assertEqual(observed["evaluation_core_calls"], 2)
            self.assertEqual([r["core_calls"] for r in observed["model_instances"]], [0, 2, 0])

    def test_unowned_core_is_rejected(self):
        model = ex.model_spec()
        core = model.HighPrecisionFixedRoutingCore(model.LearnedCoreConfig(width=64, slots=1, modules=1, hidden_mult=2)).double()
        with ex.training_scope():
            with self.assertRaisesRegex(ValueError, "unowned core"):
                core(torch.zeros(1, 1, 64, dtype=torch.float64),
                     torch.zeros(1, 1, 64, dtype=torch.float64), route_index=0)

    def test_science_worker_emits_only_compact_closed_receipt_once(self):
        self.folder.mkdir(parents=True)
        context = {"source_pins": {}, "source": {}, "direct_inputs": []}
        identity = {"pid": 12, "parent_pid": 1, "invocation_head": HEAD, "runtime_identity_sha256": SHA}
        summary = {"status": "FAIL", "work": {"model_forwards": 5418, "core_calls": 3612}}
        @contextlib.contextmanager
        def scope():
            yield work_receipt()
        with contextlib.ExitStack() as stack:
            for owner, name, value in (
                (ex, "worker_context", lambda *a: (context, identity)),
                (ex, "training_scope", scope),
                (ex, "science_spec", lambda: SimpleNamespace(run=lambda *a, **k: summary)),
                (ex, "validate_scientific_summary", lambda *a: None),
                (ex, "output_inventory", lambda *a: []),
                (ex.b, "source_snapshot", lambda *a: {}),
                (ex.shared, "phase_identity", lambda *a: identity),
                (ex, "direct_inputs", lambda *a: []), (ex, "active_guard", lambda *a: HEAD)):
                stack.enter_context(patch.object(owner, name, value))
            emitted = stack.enter_context(patch.object(ex, "emit"))
            ex.science_worker(self.root, self.folder, HEAD, SHA)
        record = ex.b.read_json(self.folder / "science-receipt.json")
        publications = [args.args[1] for args in emitted.call_args_list
                        if args.args[0] == "c360_science_receipt_closed"]
        self.assertEqual(publications, [dict(bytes=len(ex.b.canonical_bytes(record)), sha256=ex.b.digest(record))])
        self.assertNotIn("c360_science_receipt_record", [args.args[0] for args in emitted.call_args_list])
        self.assertEqual(ex.b.digest(record), ex.b.sha256_file(self.folder / "science-receipt.json"))
        self.assertIn("seconds", record)

    def test_science_proof_requires_matching_unique_closed_receipt_marker(self):
        self.folder.mkdir(parents=True)
        identity = {"pid": 10, "parent_pid": 1}
        context = {"invocation_head": HEAD, "runtime": {}}
        record = {"schema": "fold-c360-science-receipt-v1", "invocation_head": HEAD,
                  "context_sha256": SHA, "registration_sha256": ex.REGISTRATION_SHA, "identity": identity,
                  "training_scope": work_receipt(), "outputs": [],
                  "summary": {"work": {"model_forwards": 5418, "core_calls": 3612}}, "seconds": .125}
        ex.b.write_new_json(self.folder / "science-receipt.json", record)
        event = dict(context_sha256=SHA, **identity)
        closed = dict(bytes=len(ex.b.canonical_bytes(record)), sha256=ex.b.digest(record))
        lines = [("c360_science_begin", event), ("c360_science_complete", event),
                 ("c360_science_receipt_closed", closed)]
        logfile = self.folder / "science.log"
        def write(rows):
            logfile.write_text("".join(name + " = " + ex.b.canonical_bytes(value).decode() for name, value in rows))
        def proof():
            return {"exit_code": 0, "launcher_pid": 10, "process_relation": "direct",
                    "receipt_sha256": ex.b.digest(record), "log_sha256": ex.b.sha256_file(logfile)}
        with patch.object(ex.shared, "check_phase_identity", return_value="direct"), \
             patch.object(ex, "output_inventory", return_value=[]), \
             patch.object(ex, "validate_scientific_summary", side_effect=lambda value, context: value):
            write(lines)
            self.assertEqual(ex.validate_science_proof(self.root, self.folder, record, proof(), context, SHA), record["summary"])
            for rows in (lines[:2], lines + [lines[-1]],
                         lines[:2] + [(lines[-1][0], dict(closed, bytes=closed["bytes"] + 1))],
                         lines[:2] + [(lines[-1][0], dict(closed, sha256="0" * 64))]):
                write(rows)
                with self.assertRaisesRegex(ValueError, "unique log marker"):
                    ex.validate_science_proof(self.root, self.folder, record, proof(), context, SHA)

    def test_parent_publishes_full_receipt_once_after_child_and_validation(self):
        self.folder.mkdir(parents=True)
        record = {"identity": {"pid": 10, "parent_pid": 1}, "seconds": .125, "invented": "x" * 32768}
        ex.b.write_new_json(self.folder / "science-receipt.json", record)
        (self.folder / "science.log").write_text("synthetic closed child log\n")
        events = []
        def child(*args, **kwargs):
            events.append("child-closed")
            return 10
        def validate(*args, **kwargs):
            self.assertEqual(events, ["child-closed"])
            self.assertEqual(args[2], record)
            events.append("validated")
        def publish(name, value):
            self.assertEqual(events, ["child-closed", "validated"])
            self.assertEqual(name, "c360_science_receipt_record")
            self.assertEqual(value, record)
            events.append("published")
        with patch.object(ex.shared, "run_logged", side_effect=child), \
             patch.object(ex.shared, "check_phase_identity", return_value="direct"), \
             patch.object(ex, "validate_science_proof", side_effect=validate), \
             patch.object(ex, "emit", side_effect=publish) as emitted:
            actual, proof = ex.run_science(self.root, self.folder, HEAD, {"runtime": {}}, SHA)
        self.assertEqual(actual, record)
        self.assertEqual(proof["receipt_sha256"], ex.b.digest(record))
        self.assertEqual(events, ["child-closed", "validated", "published"])
        emitted.assert_called_once_with("c360_science_receipt_record", record)

    def test_parent_does_not_publish_full_receipt_on_child_or_proof_failure(self):
        self.folder.mkdir(parents=True)
        record = {"identity": {"pid": 10, "parent_pid": 1}, "seconds": .125}
        ex.b.write_new_json(self.folder / "science-receipt.json", record)
        (self.folder / "science.log").write_text("synthetic closed child log\n")
        for failed_stage in ("child", "proof"):
            with self.subTest(failed_stage=failed_stage), \
                 patch.object(ex.shared, "run_logged", return_value=10,
                              side_effect=ValueError("child rejected") if failed_stage == "child" else None), \
                 patch.object(ex.shared, "check_phase_identity", return_value="direct"), \
                 patch.object(ex, "validate_science_proof", side_effect=ValueError("proof rejected")) as validation, \
                 patch.object(ex, "emit") as emitted:
                with self.assertRaisesRegex(ValueError, failed_stage + " rejected"):
                    ex.run_science(self.root, self.folder, HEAD, {"runtime": {}}, SHA)
                emitted.assert_not_called()
                self.assertEqual(validation.call_count, int(failed_stage == "proof"))

    def test_powershell_launcher_and_dispatcher_parse(self):
        executable = os.environ.get("FOLD_TEST_PWSH") or shutil.which("pwsh") or shutil.which("pwsh.exe")
        self.assertTrue(executable, "Set FOLD_TEST_PWSH to the actual PowerShell 7 executable")
        for name in ("tools/invoke_c360.ps1", "tools/invoke_active_v2.ps1", "tools/publish_experiment_log.ps1"):
            literal = str(REPO / name).replace("'", "''")
            script = ("$tokens=$null; $errors=$null; "
                      "[System.Management.Automation.Language.Parser]::ParseFile('" + literal +
                      "',[ref]$tokens,[ref]$errors) | Out-Null; if ($errors.Count -gt 0) { $errors | Out-String | Write-Error; exit 1 }")
            result = subprocess.run([executable, "-NoProfile", "-NonInteractive", "-Command", script],
                                    capture_output=True, text=True, timeout=30, check=False)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
