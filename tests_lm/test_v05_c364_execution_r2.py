"""Invented proof fixtures for C364-R2 scoped qualification and unchanged science.

These tests never collect the native runtime, run the native probe, or execute
the registered scientific population. Complete fixtures exercise real canonical
proof readers and both fresh-verifier entrypoints under mocked lease transport.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager, redirect_stderr, redirect_stdout
import copy
import io
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import c364_execution_r2 as execution
from tests_lm.test_v05_c364_execution import observed_fixture, success, write_science_fixture

HEAD, CONTEXT_SHA, CANDIDATE_SHA, READINESS_SHA = "1" * 40, "2" * 64, "3" * 64, "4" * 64
REPOSITORY = Path(__file__).resolve().parents[1]


@contextmanager
def orchestration_fixture(failure=None, status="PASS"):
    with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
        root = Path(temporary).resolve()
        folder = root / "runs" / (execution.RUN_PREFIX + "a" * 32)
        execution.claim_attempt(root, HEAD, folder)
        events, launched = [], []
        groups = [dict(module=name, test_ids=[name + ".Invented.test_ok"]) for name in execution.TEST_MODULES]
        identity, source = dict(runtime="invented-cpu"), dict(tree="f" * 40)
        prepared = dict(schema="fold-c364-runtime-qualification-context-v1", qualification_id="C364-RUNTIME-Q2",
                        scope="THIS_ATTEMPT", acceptance="PENDING_EXTERNAL_REVIEW", historical_q1=dict(invented=True),
                        diagnostic=dict(invented=True), source=source, runtime=dict(identity=identity, inventory=[]))
        reg = dict(allowed_additions=[], worker_timeout_seconds=10)

        def held(path):
            events.append(("held", Path(path).name))
            return execution.b.sha256_file(path)

        @contextmanager
        def locked(_root, _folder, phase):
            events.append(("lease-open", phase))
            try:
                yield SimpleNamespace(sha=held)
            finally:
                events.append(("lease-close", phase))
                if failure == "final-reread" and phase == "c364-r2-parent":
                    raise ValueError("invented final reread failure")
                if failure == "qualification-reread" and phase == "c364-r2-qualification-verifier":
                    raise ValueError("invented qualification reread failure")

        def prepare(*_args, **_kwargs):
            events.append("complete-runtime-source-check")
            return copy.deepcopy(prepared)

        def probe(*_args, **_kwargs):
            if failure == "probe":
                raise ValueError("invented native interface failure")
            path = folder / "invented-probe-output.json"
            execution.b.write_new_json(path, dict(invented=True))
            return dict(invocation_head=HEAD, files=[execution.b.descriptor(root, path, "invented-probe")])

        def probe_files(_root, record, hash_file=execution.b.sha256_file):
            return execution.b.verify_direct_inputs(_root, record["files"], hash_file)

        def worker(_root, command, logfile, label):
            mode = command[command.index("--mode") + 1]
            index = int(command[command.index("--index") + 1]) if "--index" in command else None
            context_sha = command[command.index("--context-sha256") + 1]
            launched.append((mode, index))
            events.append((mode, index))
            pid = 1000 + len(launched)
            phase = dict(invocation_head=HEAD, pid=pid, parent_pid=77,
                         runtime_identity_sha256=execution.b.digest(identity))
            with logfile.open("w", encoding="utf-8") as stream, redirect_stdout(stream), \
                 patch.object(execution.shared, "phase_identity", return_value=phase):
                if mode == "module":
                    result = success(groups[index]["test_ids"])
                    if failure == "module":
                        result.update(failures=1, successful=False, success_ids=[])
                    execution.close_worker(folder, f"module-{index:02d}.json", phase, context_sha,
                                           dict(index=index, group=groups[index], result=result))
                elif mode == "powershell":
                    execution.powershell_worker(root, folder, HEAD, context_sha)
                elif mode == "qualify":
                    if failure == "qualify":
                        raise ValueError("invented fresh qualification failure")
                    execution.qualification_worker(root, folder, HEAD, context_sha,
                        command[command.index("--execution-sha256") + 1])
                    if failure == "qualification-proof":
                        p = folder / "runtime-qualification.json"
                        value = execution.b.read_json(p)
                        value["payload"]["reusable_certificate"] = True
                        p.write_bytes(execution.b.canonical_bytes(value))
                elif mode == "science":
                    readiness_sha = command[command.index("--qualification-sha256") + 1]
                    context = execution.b.read_json(folder / "context.json")
                    execution.require_runtime_readiness(root, folder, context, context_sha, readiness_sha)
                    receipt = write_science_fixture(root, folder, status=status)
                    execution.close_worker(folder, "science-worker.json", phase, context_sha,
                        dict(receipt=receipt, receipt_sha256=execution.b.digest(receipt), observed_work=observed_fixture()))
                    if failure == "output":
                        (folder / "science/summary.json").write_bytes(b"tamper")
                elif mode == "verify":
                    if failure == "verify":
                        raise ValueError("invented saved verifier failure")
                    expected = execution.b.read_json(folder / "science/summary.json")
                    def verify(*args):
                        events.append("saved-only-verification")
                        return expected
                    with patch.object(execution, "evidence_api", return_value=SimpleNamespace(verify_outputs=verify)):
                        execution.verify_worker(root, folder, HEAD, context_sha,
                            command[command.index("--execution-sha256") + 1],
                            command[command.index("--qualification-sha256") + 1])
                else:
                    raise AssertionError("unexpected synthetic mode")
            return pid

        for owner, name, value in (
            (execution, "registration", lambda: reg), (execution, "active_guard", lambda *_: HEAD),
            (execution, "loaded_groups", lambda: groups), (execution, "direct_inputs", lambda *_: []),
            (execution, "consumer_pins", lambda *_: {}), (execution, "run_worker", worker),
            (execution.shared, "locked_cache", locked),
            (execution.qualification, "prepare_context", prepare),
            (execution.qualification, "native_powershell_probe", probe),
            (execution.qualification, "validate_probe_record", lambda *_: None),
            (execution.qualification, "verify_probe_files", probe_files),
            (execution.b, "source_snapshot", lambda *_a, **_k: source),
            (execution.b, "tree_blobs", lambda *_: {}),
            (execution.b, "native_runtime_identity", lambda: identity),
        ):
            stack.enter_context(patch.object(owner, name, value))
        yield root, folder, events, launched


class C364R2ExecutionTests(unittest.TestCase):
    def test_registration_binds_execution_revision_runtime_and_unchanged_science(self):
        value = dict(schema="fold-c364-r2-execution-registration-v1", experiment_id=execution.EXPERIMENT_ID,
                     revision="C364-R2", scientific_revision=execution.SCIENCE_REVISION,
                     qualification_id="C364-RUNTIME-Q2",
                     expected_runtime_sha256="ce908901714ed8626a178eaf65f8b58b519ea29b2d54070671d126551cf01416",
                     stage=execution.STAGE, scientific_execution_automatic_retry=False,
                     science=execution.contract.specification(), source_anchor=execution.SOURCE_ANCHOR,
                     direct_inputs=[], allowed_additions=list(execution.NEW_PATHS),
                     tests=[dict(module=name, test_ids=[name + ".Invented.test_ok"])
                            for name in execution.TEST_MODULES], worker_timeout_seconds=3600,
                     max_science_output_bytes=execution.contract.MAX_SCIENCE_BYTES)
        with patch.object(execution.b, "read_json", return_value=value), \
             patch.object(execution, "REGISTRATION_SHA", execution.b.digest(value)):
            self.assertEqual(execution.registration(), value)
        for mutate in (
            lambda row: row.update(revision="C364-R0"),
            lambda row: row.update(scientific_revision="C364-R2"),
            lambda row: row.update(qualification_id="Q1"),
            lambda row: row.update(expected_runtime_sha256="f" * 64),
            lambda row: row.update(source_anchor="0" * 40),
            lambda row: row.update(scientific_execution_automatic_retry=0),
            lambda row: row.update(science={}),
            lambda row: row["tests"].reverse(),
            lambda row: row["allowed_additions"].remove("tools/c364_execution_r2.py"),
        ):
            changed = copy.deepcopy(value)
            mutate(changed)
            with patch.object(execution.b, "read_json", return_value=changed), \
                 patch.object(execution, "REGISTRATION_SHA", execution.b.digest(changed)), self.assertRaises(ValueError):
                execution.registration()

    def test_actual_loader_selects_complete_shared_original_and_successor_modules(self):
        rows = []
        for name in execution.TEST_MODULES:
            tests = list(execution.shared.flatten(unittest.defaultTestLoader.loadTestsFromName(name)))
            self.assertTrue(tests)
            self.assertTrue(all(type(test).__module__ == name for test in tests))
            rows.append(dict(module=name, test_ids=[test.id() for test in tests]))
        from tools import c364_execution_r1 as old
        self.assertTrue(set(execution.b.CURRENT_TEST_MODULES) <= set(execution.TEST_MODULES))
        self.assertTrue(set(old.TEST_MODULES) <= set(execution.TEST_MODULES))
        self.assertTrue({"tests_lm.test_c364_subprocess_transport",
                         "tests_lm.test_c364_runtime_qualification_r2",
                         "tests_lm.test_v05_c364_execution_r2"} <= set(execution.TEST_MODULES))
        with patch.object(execution, "registration", return_value=dict(tests=rows)):
            self.assertEqual(execution.loaded_groups(), rows)
        changed = copy.deepcopy(rows)
        changed[-1]["test_ids"] = changed[-1]["test_ids"][:-1]
        with patch.object(execution, "registration", return_value=dict(tests=changed)), self.assertRaises(ValueError):
            execution.loaded_groups()

    def test_active_guard_rejects_old_revision_pending_duplicate_or_foreign_state(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            ledger = root / "docs/experiment-ledger-and-handoff.md"
            ledger.parent.mkdir()
            text = ("## Formal state\nC364 ACTIVE / NOT YET JUDGED\n"
                    "c364_execution_revision = C364-R2\n"
                    "c364_r2_post_authoring_review = PASS\n"
                    "c364_r2_reviewed_source_head = " + HEAD + "\n")
            with patch.object(execution, "registration"), patch.object(execution.b, "guard_tree"), \
                 patch.object(execution, "preserve_source"), patch.object(execution.b, "review_bridge") as bridge:
                ledger.write_text(text, encoding="utf-8")
                self.assertEqual(execution.active_guard(root, HEAD), HEAD)
                bridge.assert_called_once_with(root, HEAD, HEAD)
                for changed in (text.replace("C364-R2", "C364-R1"), text.replace("C364-R2", "C364-R0"),
                                text.replace("C364 ACTIVE", "C363 ACTIVE"),
                                text.replace("review = PASS", "review = PENDING"),
                                text + "C363 ACTIVE / NOT YET JUDGED\n",
                                text + "c364_execution_revision = C364-R2\n",
                                text + "## Formal state\nNo ACTIVE\n"):
                    ledger.write_text(changed, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        execution.active_guard(root, HEAD)

    def test_attempt_preserves_r0_r1_markers_and_rejects_any_r2_reuse(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            old = root / "runs/c364-attempts/old.json"
            old.parent.mkdir(parents=True)
            old.write_bytes(b"preserve-r0")
            r1 = root / "runs/c364-r1-attempts/old.json"
            r1.parent.mkdir(parents=True)
            r1.write_bytes(b"preserve-r1")
            folder = root / "runs" / (execution.RUN_PREFIX + "a" * 32)
            marker = execution.claim_attempt(root, HEAD, folder)
            self.assertEqual(marker["revision"], "C364-R2")
            self.assertEqual(execution.check_attempt(root, HEAD, folder), marker)
            self.assertEqual(old.read_bytes(), b"preserve-r0")
            with self.assertRaises(ValueError):
                execution.claim_attempt(root, "f" * 40, root / "runs" / (execution.RUN_PREFIX + "b" * 32))
            self.assertEqual(old.read_bytes(), b"preserve-r0")
            self.assertEqual(r1.read_bytes(), b"preserve-r1")

    def test_cli_requires_distinct_proof_arguments_for_qualification_and_science(self):
        root, folder = REPOSITORY, REPOSITORY / "runs" / (execution.RUN_PREFIX + "a" * 32)
        for mode, target, extra in (
            ("powershell", "powershell_worker", {}),
            ("qualify", "qualification_worker", dict(execution_sha=CANDIDATE_SHA)),
            ("science", "science_worker", dict(qualification_sha=READINESS_SHA)),
            ("verify", "verify_worker", dict(execution_sha=CANDIDATE_SHA, qualification_sha=READINESS_SHA)),
        ):
            command = execution.fresh_command(root, folder, HEAD, mode, CONTEXT_SHA, **extra)
            self.assertIn(str(root / "tools/c364_execution_r2.py"), command)
            with patch.object(execution, target) as worker:
                execution.main(command[command.index("--root"):])
                self.assertEqual(worker.call_count, 1)
        for mode, index, candidate, readiness in (
            ("qualify", None, None, None), ("qualify", None, CANDIDATE_SHA, READINESS_SHA),
            ("science", None, None, None), ("science", 0, None, READINESS_SHA),
            ("verify", None, CANDIDATE_SHA, None), ("powershell", None, None, READINESS_SHA),
            ("module", True, None, None), ("module", len(execution.TEST_MODULES), None, None),
        ):
            with self.assertRaises(ValueError):
                execution.fresh_command(root, folder, HEAD, mode, CONTEXT_SHA, index=index,
                                        execution_sha=candidate, qualification_sha=readiness)
        with patch.object(execution, "run") as run, self.assertRaises(ValueError):
            execution.main(["--root", str(root), "--folder", str(folder), "--expected-head", HEAD,
                            "--mode", "run", "--qualification-sha256", READINESS_SHA])
        run.assert_not_called()

    def test_complete_pipeline_qualifies_before_science_under_continuous_parent_leases(self):
        with orchestration_fixture() as (root, folder, events, launched), redirect_stdout(io.StringIO()):
            result = execution.run(root, folder, HEAD)
            self.assertEqual(launched, [("powershell", None)]
                             + [("module", i) for i in range(len(execution.TEST_MODULES))]
                             + [("qualify", None), ("science", None), ("verify", None)])
            self.assertEqual(result["revision"], "C364-R2")
            self.assertEqual(result["scientific_revision"], "C364-R0")
            self.assertEqual(result["status"], "PASS")
            self.assertFalse(result["runtime_qualification"]["reusable_certificate"])
            self.assertEqual(result["runtime_qualification"]["acceptance"], "PENDING_EXTERNAL_REVIEW")
            self.assertEqual(result["q1_attribution"]["scope"], "HISTORICAL_EVIDENCE_ONLY")
            self.assertFalse(result["q1_attribution"]["historical_test_results_promoted_to_new_runtime"])
            self.assertLess(events.index(("lease-close", "c364-r2-qualification-verifier")), events.index(("science", None)))
            self.assertLess(events.index(("held", "runtime-readiness.json")), events.index(("science", None)))
            self.assertLess(events.index("saved-only-verification"), events.index(("lease-close", "c364-r2-verifier")))
            self.assertEqual(events[-1], ("lease-close", "c364-r2-parent"))
            self.assertEqual(events.count("complete-runtime-source-check"), 3)

    def test_incomplete_module_probe_or_qualification_cannot_start_science(self):
        for failure in ("module", "probe", "qualify", "qualification-proof", "qualification-reread"):
            with self.subTest(failure=failure), orchestration_fixture(failure) as (root, folder, _events, launched), \
                 redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                try:
                    execution.run(root, folder, HEAD)
                finally:
                    self.assertNotIn(("science", None), launched)
                    self.assertFalse((folder / "summary.json").exists())
                    if failure == "probe":
                        self.assertEqual(launched, [("powershell", None)])
                        self.assertFalse(list(folder.glob("module-*.json")))
                        self.assertFalse((folder / "qualification-candidate.json").exists())
                    if failure == "qualification-reread":
                        self.assertFalse((folder / "runtime-qualification.json").exists())

    def test_output_saved_verifier_or_parent_reread_failure_never_reports_completion(self):
        for failure in ("output", "verify", "final-reread"):
            with self.subTest(failure=failure), orchestration_fixture(failure) as (root, folder, _events, launched), \
                 redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                try:
                    execution.run(root, folder, HEAD)
                finally:
                    self.assertFalse((folder / "summary.json").exists())
                    self.assertEqual(launched.count(("science", None)), 1)

    def test_scientific_negative_remains_valid_without_retry_or_gate_change(self):
        with orchestration_fixture(status="FAIL") as (root, folder, _events, launched), redirect_stdout(io.StringIO()):
            result = execution.run(root, folder, HEAD)
            self.assertTrue(result["scientific_execution_valid"])
            self.assertEqual(result["status"], "FAIL")
            self.assertEqual(result["training_updates"], execution.contract.expected_work()["optimizer_updates"])
            self.assertEqual(launched.count(("science", None)), 1)
            self.assertFalse(result["production_adoption"])

    def test_science_worker_checks_readiness_before_constructing_or_training(self):
        with patch.object(execution, "worker_context", return_value=({}, {})), \
             patch.object(execution, "require_runtime_readiness", side_effect=ValueError("readiness missing")), \
             patch.object(execution, "training_scope") as training, patch.object(execution, "science_api") as science, \
             self.assertRaisesRegex(ValueError, "readiness missing"):
            execution.science_worker(REPOSITORY, REPOSITORY / "runs/fixture", HEAD, CONTEXT_SHA, READINESS_SHA)
        training.assert_not_called()
        science.assert_not_called()

    def test_readiness_rejects_wrong_hash_altered_pid_and_reusable_claim(self):
        with orchestration_fixture() as (root, folder, _events, _launched), redirect_stdout(io.StringIO()):
            execution.run(root, folder, HEAD)
            context = execution.b.read_json(folder / "context.json")
            context_sha = execution.b.sha256_file(folder / "context.json")
            path = folder / "runtime-readiness.json"
            original = execution.b.read_json(path)
            execution.require_runtime_readiness(root, folder, context, context_sha, execution.b.digest(original))
            with self.assertRaises(ValueError):
                execution.require_runtime_readiness(root, folder, context, context_sha, "f" * 64)
            altered = dict(original, verification_pid=99999)
            path.write_bytes(execution.b.canonical_bytes(altered))
            with self.assertRaises(ValueError):
                execution.require_runtime_readiness(root, folder, context, context_sha, execution.b.digest(altered))
            path.write_bytes(execution.b.canonical_bytes(original))
            proof_path = folder / "runtime-qualification.json"
            proof = execution.b.read_json(proof_path)
            proof["payload"]["reusable_certificate"] = True
            proof_path.write_bytes(execution.b.canonical_bytes(proof))
            with self.assertRaises(ValueError):
                execution.require_runtime_readiness(root, folder, context, context_sha, execution.b.digest(original))

    def test_readiness_rejects_missing_or_failed_test_and_changed_probe_file(self):
        with orchestration_fixture() as (root, folder, _events, _launched), redirect_stdout(io.StringIO()):
            execution.run(root, folder, HEAD)
            context = execution.b.read_json(folder / "context.json")
            context_sha = execution.b.sha256_file(folder / "context.json")
            candidate = execution.b.read_json(folder / "qualification-candidate.json")
            altered = copy.deepcopy(candidate)
            altered["tests"].pop()
            with self.assertRaises(ValueError):
                execution.verify_qualification_candidate(root, folder, altered, context, context_sha)
            (folder / "invented-probe-output.json").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                execution.verify_qualification_candidate(root, folder, candidate, context, context_sha)

    def test_original_science_receipt_revision_and_work_are_preserved(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            folder = root / "attempt"
            folder.mkdir()
            receipt = write_science_fixture(root, folder)
            self.assertEqual(receipt["revision"], "C364-R0")
            execution.validate_science_receipt(root, folder, HEAD, receipt)
            execution.bind_observed_work(observed_fixture(), execution.contract.expected_work())
            wrong = copy.deepcopy(receipt)
            wrong["revision"] = "C364-R2"
            with self.assertRaises(ValueError):
                execution.validate_science_receipt(root, folder, HEAD, wrong)

    def test_escaped_console_diagnostics_cannot_accept_non_utf8_worker_proof(self):
        with orchestration_fixture() as (root, folder, _events, _launched), redirect_stdout(io.StringIO()):
            execution.run(root, folder, HEAD)
            context = execution.b.read_json(folder / "context.json")
            context_sha = execution.b.sha256_file(folder / "context.json")
            candidate = execution.b.read_json(folder / "qualification-candidate.json")
            log = folder / "powershell-interface.log"
            raw = log.read_bytes()
            # The public live display may escape these bytes, but acceptance
            # must inspect the original log and reject its invalid UTF-8.
            log.write_bytes(raw + b"\x81\x63\n")
            with self.assertRaises(UnicodeDecodeError):
                execution.read_worker(folder, "powershell-interface.json",
                    candidate["powershell"]["pid"], context, context_sha)
            self.assertEqual(log.read_bytes(), raw + b"\x81\x63\n")

    def test_cli_failure_preserves_invalid_without_claiming_qualification(self):
        console = io.StringIO()
        with patch.object(execution, "run", side_effect=ValueError("invented qualification error")), \
             redirect_stdout(console), redirect_stderr(io.StringIO()), self.assertRaises(ValueError):
            execution.main(["--root", str(REPOSITORY), "--folder", str(REPOSITORY / "runs/fixture"),
                            "--expected-head", HEAD, "--mode", "run"])
        self.assertEqual(console.getvalue().splitlines(), ["run_execution_valid = false"])


if __name__ == "__main__":
    unittest.main()
