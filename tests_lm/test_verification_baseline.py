"""Executor tamper/failure and fresh-process contracts using disposable fixtures."""
from __future__ import annotations

import contextlib
import copy
import importlib.machinery
import io
import json
from pathlib import Path
import subprocess
import sys
import types
import unittest
from unittest.mock import patch

from tools import verification_baseline as runner
from tests_lm.test_verification_boundary import RepositoryFixture, certificate_fixture, qualified_fixture
from tests_lm.test_verification_publication import powershell

b = runner.boundary
ROOT = Path(__file__).resolve().parents[1]


def module_fixture(head="a" * 40):
    module = b.CURRENT_TEST_MODULES[0]
    ids = [module + ".Fixture.test_case"]
    group = dict(module=module, test_ids=ids)
    identity = dict(invocation_head=head, pid=102, parent_pid=101, runtime_identity_sha256=b.digest({"fixture": True}))
    plan = dict(scope="current", source_head=head, invocation_head=head, groups=[group])
    record = dict(schema="fold-verification-module-v1", scope="current", source_head=head,
                  plan_sha256="d" * 64, index=0, module=module, identity=identity,
                  result=dict(tests=1, failures=0, errors=0, skipped=0, expected_failures=0,
                              unexpected_successes=0, successful=True, started_ids=ids, success_ids=ids))
    marker = dict(scope="current", index=0, module=module, tests=1, **identity)
    text = "".join(name + " = " + json.dumps(marker, sort_keys=True) + "\n"
                   for name in ("qualification_module_begin", "qualification_module_complete"))
    return group, plan, record, text


class BaselineTests(RepositoryFixture):
    def test_exclusive_attempt_marker_blocks_retry_even_without_log(self):
        folder = self.root / "runs" / ("verification-c350-baseline-" + "1" * 32)
        record = runner.claim_attempt(self.root, self.head, folder)
        self.assertTrue(folder.is_dir())
        self.assertFalse((folder / "qualification.log").exists())
        second = self.root / "runs" / ("verification-c350-baseline-" + "2" * 32)
        with self.assertRaises(FileExistsError):
            runner.claim_attempt(self.root, self.head, second)
        self.assertEqual(b.read_json(runner.attempt_path(self.root, self.head)), record)
        self.assertFalse(second.exists())

    def test_attempt_binding_cannot_move_to_another_run_folder(self):
        folder = self.root / "runs" / ("verification-c350-baseline-" + "1" * 32)
        runner.claim_attempt(self.root, self.head, folder)
        runner.check_attempt(self.root, self.head, folder)
        with self.assertRaisesRegex(ValueError, "attempt binding"):
            runner.check_attempt(self.root, self.head, self.root / "runs/other")

    def test_historical_clone_preserves_original_control_and_current_worktree(self):
        old_head, old_tree = self.head, self.git("rev-parse", "HEAD^{tree}")
        old_control = (self.root / "docs/experiment-ledger-and-handoff.md").read_bytes()
        (self.root / "docs/experiment-ledger-and-handoff.md").write_text("current deferred state\n", encoding="utf-8")
        self.commit()
        folder = self.root / "runs/clone-fixture"
        folder.mkdir(parents=True)
        with patch.object(b, "HISTORICAL_HEAD", old_head), patch.object(b, "HISTORICAL_TREE", old_tree):
            clone = runner.create_historical_source(self.root, folder)
        self.assertEqual(b.git(clone, "rev-parse", "HEAD"), old_head)
        self.assertEqual(b.git(clone, "branch", "--show-current"), b.BRANCH)
        self.assertEqual((clone / "docs/experiment-ledger-and-handoff.md").read_bytes(), old_control)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.head)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_historical_clone_never_overwrites_an_existing_directory(self):
        folder = self.root / "runs/clone-fixture"
        (folder / "historical-source").mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "already exists"):
            runner.create_historical_source(self.root, folder)

    def test_fresh_worker_command_has_isolation_faulthandler_and_unused_cache(self):
        folder = self.root / "runs/fixture"
        command = runner.fresh_command(self.root, folder, self.head, "module", scope="historical", index=17, plan_sha="d" * 64)
        self.assertEqual(command[0], sys.executable)
        self.assertIn("-I", command)
        self.assertIn("-B", command)
        self.assertIn("faulthandler", command)
        cache = next(value.split("=", 1)[1] for value in command if value.startswith("pycache_prefix="))
        self.assertFalse(Path(cache).exists())
        self.assertIn("module-historical-17", cache)
        self.assertEqual(command[command.index("--module-index") + 1], "17")

    def test_real_failed_child_is_called_once_and_preserves_its_log(self):
        marker, log = self.root / "called.txt", self.root / "failed.log"
        program = ("from pathlib import Path; import sys; "
                   "p=Path(sys.argv[1]); p.write_text(p.read_text()+'x' if p.exists() else 'x'); "
                   "print('failure fixture',flush=True); raise SystemExit(3)")
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "no automatic retry"):
            runner.run_logged(self.root, [sys.executable, "-c", program, str(marker)], log, "fixture", timeout=10)
        self.assertEqual(marker.read_text(), "x")
        self.assertIn("failure fixture", log.read_text())
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(FileExistsError):
            runner.run_logged(self.root, [sys.executable, "-c", "pass"], log, "fixture", timeout=10)

    def test_real_worker_timeout_stops_without_second_invocation(self):
        log = self.root / "timeout.log"
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "worker timeout"):
            runner.run_logged(self.root, [sys.executable, "-c", "import time; print('started',flush=True); time.sleep(10)"],
                              log, "bounded-fixture", timeout=.2)
        self.assertTrue(log.is_file())

    def test_two_real_interpreters_do_not_share_test_module_globals(self):
        fixture = self.root / "fixture-import"
        package = fixture / "tests_lm"
        package.mkdir(parents=True)
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "test_fresh_fixture.py").write_text(
            "import unittest\nvalue=0\nclass Fresh(unittest.TestCase):\n"
            " def test_one(self):\n  global value\n  self.assertEqual(value,0)\n  value+=1\n", encoding="utf-8")
        program = ("import sys; sys.path.insert(0,sys.argv[1]); from tools import verification_baseline as r; "
                   "sys.path.insert(0,sys.argv[2]); "
                   "ids=['tests_lm.test_fresh_fixture.Fresh.test_one']; "
                   "v=r.execute_tests('tests_lm.test_fresh_fixture',ids,historical=False); "
                   "r.boundary.check_test_result(v,ids); print('fresh_success')")
        for index in range(2):
            output = subprocess.run([sys.executable, "-I", "-B", "-X", "pycache_prefix=" + str(self.root / f"unused-{index}"),
                                     "-c", program, str(ROOT), str(fixture)], capture_output=True, encoding="utf-8", timeout=30)
            self.assertEqual(output.returncode, 0, output.stdout + output.stderr)
            self.assertIn("fresh_success", output.stdout)

    def test_module_proof_accepts_redirector_and_binds_log_markers(self):
        group, plan, record, text = module_fixture()
        logfile = self.root / "module.log"
        logfile.write_text(text, encoding="utf-8")
        self.assertEqual(runner.validate_module_proof(record, group, plan, "d" * 64, 0, 101, logfile,
                                                      {"identity": {"fixture": True}}), "redirected-child")
        logfile.write_text(text + text.splitlines()[0] + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "marker/identity"):
            runner.validate_module_proof(record, group, plan, "d" * 64, 0, 101, logfile, {"identity": {"fixture": True}})

    def test_module_proof_rejects_wrong_source_runtime_or_stale_plan(self):
        group, plan, good, text = module_fixture()
        logfile = self.root / "module.log"
        logfile.write_text(text, encoding="utf-8")
        for change in ({"source_head": "c" * 40}, {"plan_sha256": "e" * 64}, {"index": True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                runner.validate_module_proof(dict(good, **change), group, plan, "d" * 64, 0, 101, logfile,
                                             {"identity": {"fixture": True}})
        bad = copy.deepcopy(good)
        bad["identity"]["runtime_identity_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "runtime/HEAD"):
            runner.validate_module_proof(bad, group, plan, "d" * 64, 0, 101, logfile, {"identity": {"fixture": True}})

    def test_module_proof_rejects_missing_complete_and_duplicate_json_keys(self):
        group, plan, record, text = module_fixture()
        logfile = self.root / "module.log"
        for altered in (text.splitlines()[0] + "\n", text.replace('"index": 0', '"index": 0, "index": 0')):
            logfile.write_text(altered, encoding="utf-8")
            with self.subTest(altered=altered), self.assertRaises(ValueError):
                runner.validate_module_proof(record, group, plan, "d" * 64, 0, 101, logfile, {"identity": {"fixture": True}})

    def test_current_loader_derives_actual_ids_for_all_four_owned_modules(self):
        plan = runner.make_current_plan(self.head)
        ids = b.validate_plan(plan)
        self.assertEqual(tuple(group["module"] for group in plan["groups"]), b.CURRENT_TEST_MODULES)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn(__name__ + ".BaselineTests.test_current_loader_derives_actual_ids_for_all_four_owned_modules", ids)
        self.assertNotIn("tests_lm.test_v05_c352_text_memory_connection", [group["module"] for group in plan["groups"]])

    def test_unqualified_science_import_is_rejected_by_current_scope_audit(self):
        name = "fold_lm.v05_benchmarks.model_c352_text_memory_connection"
        fake = types.ModuleType(name)
        fake.__file__ = str(self.root / "fold_lm/v05_benchmarks/model_c352_text_memory_connection.py")
        with patch.dict(sys.modules, {name: fake}), self.assertRaisesRegex(ValueError, "unqualified consumer"):
            runner.assert_no_unqualified_imports(self.root)

    def test_unqualified_science_spec_origin_is_rejected_without_own_file(self):
        name = "fold_lm.v05_benchmarks.model_c352_text_memory_connection"
        fake = types.ModuleType(name)
        fake.__spec__ = importlib.machinery.ModuleSpec(name, loader=None,
            origin=str(self.root / "fold_lm/v05_benchmarks/model_c352_text_memory_connection.py"))
        fake.__spec__.has_location = True
        self.assertNotIn("__file__", vars(fake))
        with patch.dict(sys.modules, {name: fake}), self.assertRaisesRegex(ValueError, "unqualified consumer"):
            runner.assert_no_unqualified_imports(self.root)

    def test_inconsistent_file_and_spec_cannot_conceal_unqualified_import(self):
        name = "fold_lm.v05_benchmarks.model_c352_text_memory_connection"
        unqualified = str(self.root / "fold_lm/v05_benchmarks/model_c352_text_memory_connection.py")
        ordinary = str(self.root / "core.py")
        for own_file, origin in ((ordinary, unqualified), (unqualified, ordinary)):
            with self.subTest(own_file=own_file, origin=origin):
                fake = types.ModuleType(name)
                fake.__file__ = own_file
                fake.__spec__ = importlib.machinery.ModuleSpec(name, loader=None, origin=origin)
                fake.__spec__.has_location = True
                with patch.dict(sys.modules, {name: fake}), self.assertRaisesRegex(ValueError, "unqualified consumer"):
                    runner.assert_no_unqualified_imports(self.root)

    def test_synthetic_inherited_origin_is_not_resolved_against_current_directory(self):
        lookups = []

        class SyntheticModule(types.ModuleType):
            __file__ = "fold_lm/v05_benchmarks/model_c352_text_memory_connection.py"

            def __getattr__(self, name):
                lookups.append(name)
                raise AssertionError("dynamic module metadata lookup: " + name)

        name = "fold_verification_synthetic_namespace"
        fake = SyntheticModule(name)
        self.assertNotIn("__file__", vars(fake))
        with contextlib.chdir(self.root), patch.dict(sys.modules, {name: fake}):
            runner.assert_no_unqualified_imports(self.root)
        self.assertEqual(lookups, [])

    def test_preflight_failure_cannot_claim_attempt_or_enter_qualification(self):
        folder = self.root / "runs" / ("verification-c350-baseline-" + "f" * 32)
        with patch.object(b, "operational_guard", side_effect=ValueError("review pending")), \
             patch.object(runner, "claim_attempt") as claim, self.assertRaisesRegex(ValueError, "review pending"):
            runner.preflight(self.root, self.head, folder)
        claim.assert_not_called()
        self.assertFalse(folder.exists())
        self.assertFalse(runner.attempt_path(self.root, self.head).exists())

    def test_reserve_main_source_snapshot_failure_creates_no_attempt(self):
        folder = self.root / "runs" / ("verification-c350-baseline-" + "e" * 32)
        arguments = ["verification_baseline.py", "--root", str(self.root), "--folder", str(folder),
                     "--expected-head", self.head, "--mode", "reserve"]
        historical_tree = self.git("rev-parse", "HEAD^{tree}")
        failure = "loaded repository module outside tracked source protection: injected fixture"
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), \
             patch.object(sys, "argv", arguments), \
             patch.object(sys, "executable", str(self.root / ".venv-py31315/Scripts/python.exe")), \
             patch.object(b, "operational_guard", return_value=self.head), \
             patch.object(b, "native_runtime_identity", return_value={}) as native, \
             patch.object(b, "HISTORICAL_HEAD", self.head), patch.object(b, "HISTORICAL_TREE", historical_tree), \
             patch.object(b, "source_snapshot", side_effect=ValueError(failure)) as snapshot, \
             patch.object(runner, "claim_attempt") as claim, patch.object(runner, "qualify") as qualify, \
             self.assertRaisesRegex(ValueError, "loaded repository module outside tracked source protection"):
            runner.main()
        native.assert_called_once_with()
        snapshot.assert_called_once_with(self.root.resolve(), self.head)
        claim.assert_not_called()
        qualify.assert_not_called()
        self.assertFalse(folder.exists())
        self.assertFalse(runner.attempt_path(self.root, self.head).exists())

    def test_published_attempt_blocks_a_new_head_before_expensive_runtime_work(self):
        published = self.root / "docs/verification-run-logs/c350-baseline/latest.log"
        published.parent.mkdir(parents=True)
        published.write_text("previous reported failure\n", encoding="utf-8")
        with patch.object(b, "operational_guard", return_value=self.head), \
             patch.object(b, "native_runtime_identity") as native, self.assertRaisesRegex(ValueError, "existing qualification publication"):
            runner.preflight(self.root, self.head, self.root / "runs/new-attempt")
        native.assert_not_called()

    def test_finalizer_requires_matching_fresh_verifier_and_process_relation(self):
        candidate = certificate_fixture()
        receipt = dict(schema="fold-verification-independent-v1", status="PASS", invocation_head=candidate["invocation_head"],
                       candidate_sha256=b.digest(candidate), pid=202, parent_pid=201, seconds=.1)
        value = runner.complete_certificate(candidate, receipt, 201)
        self.assertEqual(value["status"], "QUALIFIED")
        self.assertEqual(value["verification"]["process_relation"], "redirected-child")
        self.assertEqual(candidate["status"], "CANDIDATE")
        for change in ({"status": "FAIL"}, {"candidate_sha256": "0" * 64}, {"invocation_head": "b" * 40},
                       {"parent_pid": 999}, {"pid": True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                runner.complete_certificate(candidate, dict(receipt, **change), 201)

    def test_parent_contract_keeps_valid_negative_separate_from_execution_failure(self):
        pins = {f"source-{i}.py": "b" * 40 for i in range(972)}
        inputs = {f"fixture-input-{i}": "c" * 64 for i in range(11219)}
        summary = dict(candidate_gate=False, eligible_seed_count=3,
            gate_components=dict(all_candidates_full_pass=False, candidate_full_pass_count=3,
                nonnegative_counts=dict(mean_ce=dict(passed=114, total=120)),
                nonnegative_vs_mean_ce=False, strict_interior_vs_mean_ce=False),
            strict_interior_ceiling=True,
            strict_interior_gains={s: dict(answer_gain=0, query_pair_gain=0) for s in ("TRAIN", "HOLDOUT")},
            strict_interior_headroom={s: dict(answer_headroom=0, query_pair_headroom=0) for s in ("TRAIN", "HOLDOUT")})
        primary = dict(schema="fold-c350-trained-v1", commit_sha=b.HISTORICAL_HEAD, status="FAIL",
            scientific_execution_valid=True, capability_gate_applicable=True, gate_f_candidate=False,
            production_adoption=False, validation_summary=summary, source_blobs=pins, input_sha256=inputs,
            manifest_sha256=b.HISTORICAL_MANIFEST_SHA)
        envelope = dict(schema="fold-c350-execution-envelope-v1", commit_sha=b.HISTORICAL_HEAD,
            scientific_status="FAIL", source_blobs=pins, source_count=972, input_sha256=inputs, input_count=11219,
            manifest_sha256=b.HISTORICAL_MANIFEST_SHA, scientific_summary_sha256=b.HISTORICAL_SUMMARY_SHA,
            native_preflight_sha256=b.HISTORICAL_PREFLIGHT_SHA, saved_semantic_reconstruction=True, ancestor_semantic_reruns=0)
        with patch.object(b, "HISTORICAL_SOURCES_SHA", b.digest(pins)):
            runner.accepted_parent_contract(primary, envelope)
            for change in ({"scientific_execution_valid": False}, {"status": "PASS"}, {"production_adoption": True}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    runner.accepted_parent_contract(dict(primary, **change), envelope)
            bad = copy.deepcopy(primary)
            bad["validation_summary"]["eligible_seed_count"] = True
            with self.assertRaisesRegex(ValueError, "accepted C350 gates"):
                runner.accepted_parent_contract(bad, envelope)

    def test_history_primary_bytes_are_bound_before_json_is_parsed(self):
        events = []
        def reject_descriptor(*args, **kwargs):
            events.append("hash")
            raise ValueError("bad original bytes")
        with patch.object(b, "descriptor", side_effect=reject_descriptor), patch.object(b, "read_json") as read, \
             self.assertRaisesRegex(ValueError, "bad original bytes"):
            runner.inspect_historical_evidence(self.root, self.root, self.root, self.head, lambda path: "0" * 64)
        self.assertEqual(events, ["hash"])
        read.assert_not_called()

    def test_consumer_allows_control_update_but_requires_frozen_raw_bytes(self):
        candidate = certificate_fixture()
        candidate["invocation_head"] = candidate["reviewed_source_head"] = self.head
        candidate["current_source"] = b.source_snapshot(self.root, self.head)
        for scope in ("historical", "current"):
            candidate["executed"][scope]["plan"]["invocation_head"] = self.head
        candidate["executed"]["current"]["plan"]["source_head"] = self.head
        final = qualified_fixture(candidate)
        runtime_patch = patch.object(b, "runtime_fingerprint", return_value=final["runtime"])
        runtime_patch.start()
        self.addCleanup(runtime_patch.stop)
        path = self.root / "runs/certificate.json"
        path.parent.mkdir()
        b.write_new_json(path, final)
        sha = b.sha256_file(path)
        (self.root / "docs/experiment-ledger-and-handoff.md").write_text("future operation state\n", encoding="utf-8")
        self.commit()
        b.load_verified_baseline(self.root, path, sha, expected_head=self.head)
        (self.root / "core.py").write_text("VALUE = 2\n", encoding="utf-8")
        self.commit()
        with self.assertRaisesRegex(ValueError, "frozen baseline source changed"):
            b.load_verified_baseline(self.root, path, sha, expected_head=self.head)

    def test_consumer_requires_exact_current_unqualified_pins_and_runtime(self):
        name = "fold_lm/v05_benchmarks/model_c352_text_memory_connection.py"
        file = self.root / name
        file.parent.mkdir(parents=True)
        file.write_text("VALUE=1\n", encoding="utf-8")
        self.commit()
        candidate = certificate_fixture()
        candidate["invocation_head"] = candidate["reviewed_source_head"] = self.head
        candidate["current_source"] = b.source_snapshot(self.root, self.head)
        for scope in ("historical", "current"):
            candidate["executed"][scope]["plan"]["invocation_head"] = self.head
        candidate["executed"]["current"]["plan"]["source_head"] = self.head
        final = qualified_fixture(candidate)
        runtime_patch = patch.object(b, "runtime_fingerprint", return_value=final["runtime"])
        runtime_patch.start()
        self.addCleanup(runtime_patch.stop)
        path = self.root / "runs/certificate.json"
        path.parent.mkdir()
        b.write_new_json(path, final)
        sha = b.sha256_file(path)
        file.write_text("VALUE=2\n", encoding="utf-8")
        self.commit()
        with self.assertRaisesRegex(ValueError, "current consumer pins"):
            b.load_verified_baseline(self.root, path, sha, expected_head=self.head)
        pins = {name: self.git("rev-parse", "HEAD:" + name)}
        b.load_verified_baseline(self.root, path, sha, expected_head=self.head,
                                consumer_source_pins=pins)
        b.runtime_fingerprint.return_value = {"wrong": True}
        with self.assertRaisesRegex(ValueError, "qualified runtime changed"):
            b.load_verified_baseline(self.root, path, sha, expected_head=self.head,
                                    consumer_source_pins=pins)

    def test_new_source_addition_needs_both_explicit_name_and_exact_pin(self):
        candidate = certificate_fixture()
        candidate["invocation_head"] = candidate["reviewed_source_head"] = self.head
        candidate["current_source"] = b.source_snapshot(self.root, self.head)
        for scope in ("historical", "current"):
            candidate["executed"][scope]["plan"]["invocation_head"] = self.head
        candidate["executed"]["current"]["plan"]["source_head"] = self.head
        final = qualified_fixture(candidate)
        runtime_patch = patch.object(b, "runtime_fingerprint", return_value=final["runtime"])
        runtime_patch.start()
        self.addCleanup(runtime_patch.stop)
        path = self.root / "runs/certificate.json"
        path.parent.mkdir()
        b.write_new_json(path, final)
        sha = b.sha256_file(path)
        (self.root / "new_science.py").write_text("VALUE=1\n", encoding="utf-8")
        self.commit()
        with self.assertRaisesRegex(ValueError, "additive source scope"):
            b.load_verified_baseline(self.root, path, sha, expected_head=self.head)
        pins = {"new_science.py": self.git("rev-parse", "HEAD:new_science.py")}
        b.load_verified_baseline(self.root, path, sha, expected_head=self.head, allowed_additions=("new_science.py",),
                                consumer_source_pins=pins)

    def test_launcher_parses_with_real_powershell_and_skips_before_missing_dependencies(self):
        target = self.root / "tools/invoke_verification_baseline.ps1"
        target.parent.mkdir()
        target.write_bytes((ROOT / "tools/invoke_verification_baseline.ps1").read_bytes())
        parse = self.root / "parse.ps1"
        parse.write_text("param([string]$Target)\n$t=$null;$e=$null\n"
                         "[System.Management.Automation.Language.Parser]::ParseFile($Target,[ref]$t,[ref]$e) | Out-Null\n"
                         "if ($e.Count -gt 0) { throw ($e | Out-String) }\n'PARSE_PASS'\n", encoding="utf-8")
        output = subprocess.run([powershell(), "-NoProfile", "-File", str(parse), "-Target", str(target)],
                                capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(output.returncode, 0, output.stdout + output.stderr)
        self.assertIn("PARSE_PASS", output.stdout)
        output = subprocess.run([powershell(), "-NoProfile", "-File", str(target), "-ExpectedHead", self.head],
                                capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(output.returncode, 0, output.stdout + output.stderr)
        self.assertIn("qualification_executed = False", output.stdout)
        self.assertIn("qualification_log_publish_attempted = False", output.stdout)
        self.assertFalse((self.root / "runs").exists())


if __name__ == "__main__":
    unittest.main()
