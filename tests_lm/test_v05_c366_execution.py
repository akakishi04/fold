"""C366 execution boundaries using invented data and disposable Git only.

Fabricated worker/probe records are unit-test inputs, never native evidence.
The actual publisher round trip runs only against a temporary local bare repo.
"""
from __future__ import annotations

import contextlib
import copy
import io
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
import torch

from tools import c366_execution as e
from tools import c366_runtime_boundary as q
from tests_lm import test_c364_runtime_qualification as old_fixtures

ROOT = Path(__file__).resolve().parents[1]
HEAD, REVIEWED, CONTEXT = "a" * 40, "b" * 40, "c" * 64


def groups():
    return [dict(module=name, test_ids=[t.id() for t in e.shared.flatten(
        unittest.defaultTestLoader.loadTestsFromName(name))]) for name in e.TEST_MODULES]


def registration_fixture():
    return dict(schema="fold-c366-execution-registration-v1", experiment_id=e.EXPERIMENT_ID,
        revision=e.REVISION, scientific_revision=e.SCIENCE_REVISION, stage=e.STAGE,
        qualification_id=q.QUALIFICATION_ID, expected_runtime_sha256=q.EXPECTED_RUNTIME_SHA,
        preflight_revision=q.PREFLIGHT_REVISION, p1_runtime_delta=q.p1_delta(),
        scientific_execution_automatic_retry=False, science=e.science.specification(),
        source_anchor=e.SOURCE_ANCHOR, allowed_additions=list(e.NEW_PATHS),
        qualification_scope="THIS_ATTEMPT", direct_inputs=[], direct_input_bytes=0,
        tests=groups(), current_test_exclusions=[], worker_timeout_seconds=30,
        max_science_output_bytes=e.science.MAX_SCIENCE_BYTES)


def invented_probe():
    # This helper controls test-fixture data only; production module state is unchanged.
    with mock.patch.object(old_fixtures, "q", q):
        record = old_fixtures.probe_fixture()
    record["interface"].update(stdout_encoding="utf-8", stderr_encoding="utf-8")
    publisher, launcher = record["publisher"], record["publisher"]["launcher"]
    publisher["schema"] = "fold-c366-publisher-probe-v2"
    launcher["schema"] = "fold-c366-launcher-probe-v2"
    publisher["changed_paths"] = ["docs/experiment-run-logs/c366/latest.json",
                                  "docs/experiment-run-logs/c366/latest.log"]
    record["transport"] = dict(schema="fold-c364-transport-receipt-v1", policy=q.transport_api.POLICY,
        manifest=dict(path="runs/invented/powershell-probe/transport/manifest.json",
                      sha256="d" * 64, bytes=1, role="invented"), command_count=10, complete=True)
    record["transport_cases"] = dict(interface=0)
    publisher["transport_cases"] = dict(stale_head=1, wrong_branch=2, dirty_tree=3, success=4)
    launcher["transport_cases"] = dict(stale=5, wrong=6, dirty=7, reserve_failure=8, success=9)
    record["files"][0]["path"] = "runs/invented/powershell-probe/request.json"
    return record


def invented_case_results(root, record):
    head = record["invocation_head"]
    work = root / "runs/invented/powershell-probe"
    publisher, launcher = record["publisher"], record["publisher"]["launcher"]
    repo = work / "publisher-repo"
    plan = [(root / q.PROBE_SCRIPT, root, dict(Root=str(root), Folder=str(work), ExpectedHead=head),
             0, "c364_powershell_interface_probe = PASS\n", "")]
    for expected, exit_code, marker in (("0" * 40, 1, "Execution HEAD changed"),
            (publisher["initial_head"], 1, "Unexpected branch"),
            (publisher["initial_head"], 1, "Tracked tree must be clean"),
            (publisher["initial_head"], 0, "execution_log_publish = PASS")):
        plan.append((repo / "tools/publish_experiment_log.ps1", repo,
            dict(ExperimentId="C366", LogPath=str(repo / "runs/probe/execution.log"), ExecutionHead=expected),
            exit_code, marker + "\n" if exit_code == 0 else "", marker + "\n" if exit_code else ""))
    repo = work / "launcher-repo"
    for expected, exit_code, marker in (("0" * 40, 0, "STALE_EXPECTED_HEAD"),
            (launcher["calls"][0]["head"], 0, "WRONG_BRANCH"),
            (launcher["calls"][0]["head"], 0, "DIRTY_TRACKED_TREE"),
            (launcher["calls"][0]["head"], 17, "C366_R0_PREFLIGHT_SKIPPED")):
        plan.append((repo / "tools/invoke_active_v7.ps1", repo, dict(ExpectedHead=expected), exit_code,
                     "invocation_skipped = " + marker + "\nexecution_log_publish_attempted = False\n", ""))
    plan.append((repo / "tools/invoke_active_v7.ps1", repo,
        dict(ExpectedHead=launcher["execution_head"]), 0,
        "execution_log_publish = PASS\nfixture_scientific_executed = False\n", ""))
    results = []
    for index, (script, cwd, parameters, code, stdout, stderr) in enumerate(plan):
        pid = record["interface"]["pid"] if index == 0 else index + 100
        capture = dict(index=index, environment=dict(path_sha256=q.REVIEWED_PATH_SHA),
                       isolation="WINDOWS_PRIVATE_HIDDEN_CONSOLE", cwd=str(cwd), exit_code=code,
                       protocol=dict(executable=record["powershell_executable"],
                                     script=str(script), parameters=parameters))
        results.append(dict(pid=pid, exit_code=code, stdout=stdout, stderr=stderr, capture=capture))
    return results


class C366ExecutionTests(unittest.TestCase):
    configuration = e.science.fixture_configuration()

    def test_registration_requires_generated_cases_only_and_no_exclusions(self):
        good = registration_fixture()
        for change in (None, lambda v: v["direct_inputs"].append({"path": "runs/old/data"}),
                       lambda v: v.update(direct_input_bytes=1),
                       lambda v: v.update(qualification_scope="INHERITED"),
                       lambda v: v.update(qualification_id="C364-RUNTIME-Q2"),
                       lambda v: v.update(preflight_revision="C366-P1"),
                       lambda v: v["p1_runtime_delta"].update(status="MATCH"),
                       lambda v: v.update(expected_runtime_sha256=q.frozen.EXPECTED_RUNTIME_SHA),
                       lambda v: v.update(current_test_exclusions=["invented.omission"]),
                       lambda v: v["allowed_additions"].pop(),
                       lambda v: v.update(scientific_execution_automatic_retry=True)):
            value = copy.deepcopy(good)
            if change:
                change(value)
            with mock.patch.object(e.b, "read_json", return_value=value), \
                    mock.patch.object(e, "REGISTRATION_SHA", e.b.digest(value)):
                if change:
                    with self.assertRaises(ValueError):
                        e.registration()
                else:
                    self.assertEqual(e.registration(), good)

    def test_actual_loader_rejects_omitted_duplicate_or_reordered_ids(self):
        actual = groups()
        with mock.patch.object(e, "registration", return_value=dict(tests=actual)):
            self.assertEqual(e.loaded_groups(), actual)
        group = actual[0]
        self.assertEqual(len(e.selected_tests(group["module"], group["test_ids"])), len(group["test_ids"]))
        for changed in (group["test_ids"][:-1], group["test_ids"][::-1], group["test_ids"] * 2):
            with self.assertRaises(ValueError):
                e.selected_tests(group["module"], changed)

    def test_active_guard_parses_real_formal_state_and_rejects_old_or_ambiguous_state(self):
        valid = ("# Invented control fixture\n\n## Formal state\n\nC366 ACTIVE / NOT YET JUDGED\n"
                 "c366_execution_revision = C366-R0\nc366_post_authoring_review = PASS\n"
                 "c366_reviewed_source_head = " + REVIEWED + "\n\n## History\nC364 ACTIVE / NOT YET JUDGED\n")
        with tempfile.TemporaryDirectory() as temporary, contextlib.ExitStack() as stack:
            root = Path(temporary)
            (root / "docs").mkdir()
            path = root / "docs/experiment-ledger-and-handoff.md"
            stack.enter_context(mock.patch.object(e, "registration"))
            stack.enter_context(mock.patch.object(e, "preserve_source"))
            guard = stack.enter_context(mock.patch.object(e.b, "guard_tree"))
            bridge = stack.enter_context(mock.patch.object(e.b, "review_bridge"))
            path.write_text(valid, encoding="utf-8")
            self.assertEqual(e.active_guard(root, HEAD), REVIEWED)
            guard.assert_called_with(root, HEAD)
            bridge.assert_called_once_with(root, HEAD, REVIEWED)
            for changed in (valid.replace("C366 ACTIVE", "C365 ACTIVE"),
                    valid.replace("c366_execution_revision = C366-R0", "c366_execution_revision = C365-R0"),
                    valid.replace("c366_post_authoring_review = PASS", "c366_post_authoring_review = PENDING"),
                    valid.replace("## History", "C366 ACTIVE / NOT YET JUDGED\n\n## History"),
                    valid.replace("## History", "## Formal state")):
                path.write_text(changed, encoding="utf-8")
                with self.assertRaises(ValueError):
                    e.active_guard(root, HEAD)

    def test_attempt_is_exclusive_and_failure_marker_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / "runs" / (e.RUN_PREFIX + "1" * 32)
            value = e.claim_attempt(root, HEAD, folder)
            before = e.attempt_path(root, HEAD).read_bytes()
            self.assertEqual(e.check_attempt(root, HEAD, folder), value)
            with self.assertRaises(ValueError):
                e.claim_attempt(root, "f" * 40, root / "runs" / (e.RUN_PREFIX + "2" * 32))
            self.assertEqual(e.attempt_path(root, HEAD).read_bytes(), before)
            with self.assertRaises(ValueError):
                e.folder_contract(root, root / "elsewhere" / folder.name)

    def test_fresh_worker_cli_binds_phase_and_readiness_without_fixture_option(self):
        root, folder = Path("/invented"), Path("/invented/runs/attempt")
        for mode in ("module", "powershell", "qualify", "science", "verify"):
            kwargs = dict(index=0) if mode == "module" else {}
            if mode in ("qualify", "verify"):
                kwargs["execution_sha"] = "d" * 64
            if mode in ("science", "verify"):
                kwargs["qualification_sha"] = "e" * 64
            command = e.fresh_command(root, folder, HEAD, mode, CONTEXT, **kwargs)
            self.assertIn(str(root / "tools/c366_execution.py"), command)
            self.assertEqual(command[command.index("--mode") + 1], mode)
            self.assertIn("-I", command)
            self.assertIn("-B", command)
            self.assertNotIn("--fixture", command)
        for mode, kwargs in (("science", {}), ("verify", dict(execution_sha="d" * 64)),
                             ("module", dict(index=True)), ("powershell", dict(index=0))):
            with self.assertRaises(ValueError):
                e.fresh_command(root, folder, HEAD, mode, CONTEXT, **kwargs)

    def test_real_worker_capture_preserves_unicode_and_retains_failed_attempt(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(e, "registration", return_value={
                "worker_timeout_seconds": 30}), contextlib.redirect_stdout(io.StringIO()):
            root = Path(temporary)
            good = root / "good.log"
            pid = e.run_worker(root, [sys.executable, "-u", "-c",
                "import sys; sys.stdout.reconfigure(encoding='utf-8'); print('日本語')"], good, "invented")
            self.assertGreater(pid, 0)
            self.assertEqual(good.read_bytes().decode("utf-8").splitlines(), ["日本語"])
            failed = root / "failed.log"
            with self.assertRaisesRegex(ValueError, "no automatic retry"):
                e.run_worker(root, [sys.executable, "-u", "-c", "print('preserve'); raise SystemExit(7)"],
                             failed, "invented failure")
            self.assertIn(b"preserve", failed.read_bytes())
            with self.assertRaises(FileExistsError):
                e.run_worker(root, [sys.executable, "-c", "pass"], failed, "forbidden retry")

    def test_saved_worker_requires_unique_console_marker_and_exact_context(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            runtime = dict(identity={"fixture": "invented"})
            context = dict(invocation_head=HEAD, runtime=runtime)
            identity = dict(invocation_head=HEAD, pid=os.getpid() + 10000, parent_pid=os.getpid(),
                            runtime_identity_sha256=e.b.digest(runtime["identity"]))
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                proof = e.close_worker(folder, "module-00.json", identity, CONTEXT, {"fixture": True})
            (folder / "module-00.log").write_text(printed.getvalue(), encoding="utf-8")
            self.assertEqual(e.read_worker(folder, "module-00.json", identity["pid"], context, CONTEXT), proof)
            with self.assertRaises(ValueError):
                e.read_worker(folder, "module-00.json", identity["pid"], context, "d" * 64)
            (folder / "module-00.log").write_text(printed.getvalue() * 2, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unique worker"):
                e.read_worker(folder, "module-00.json", identity["pid"], context, CONTEXT)

    def test_no_neural_guard_rejects_caught_work_and_restores_framework_api(self):
        original = torch.nn.Module.__init__
        with self.assertRaisesRegex(ValueError, "attempted neural work"):
            with e.no_neural_work():
                try:
                    torch.nn.Linear(1, 1)
                except ValueError:
                    pass
        self.assertIs(torch.nn.Module.__init__, original)
        with e.no_neural_work() as observed:
            self.assertEqual(float(np.sum([1.0, 2.0])), 3.0)
        self.assertTrue(all(value == 0 for value in observed.values()))

    def test_real_fixture_producer_and_verifier_observe_distinct_work(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / "runs/invented/science"
            with e.comparison_scope(self.configuration) as observed:
                receipt = e.science_api().run_fixture(root, folder, HEAD)
            e.bind_observed_work(observed, receipt["work"], self.configuration)
            with e.comparison_scope(self.configuration, "verifier") as verified:
                summary = e.evidence_api().verify_fixture_outputs(root, folder, HEAD)
            self.assertEqual(summary, receipt["summary"])
            e.bind_observed_work(verified, summary["verifier_work"], self.configuration, "verifier")
            self.assertEqual(observed["work"]["tasks"], e.science.PASSES * verified["work"]["tasks"])
            self.assertEqual(observed["work"]["conditional_oracle_calls"],
                             verified["work"]["conditional_oracle_calls"])
            self.assertGreater(observed["work"]["kernel_builds"], 0)
            self.assertTrue(all(n == 0 for n in observed["no_neural_work"].values()))
            with self.assertRaises(ValueError):
                e.bind_observed_work(observed, summary["verifier_work"], self.configuration, "verifier")
            with self.assertRaises(ValueError):
                e.validate_science_receipt(root, folder.parent, HEAD, receipt)

    def test_observer_rejects_missing_or_extra_kernel_work_even_if_claims_are_unchanged(self):
        api = e.science_api()
        original = api.transfer.log_kernel
        with self.assertRaisesRegex(ValueError, "actual numerical calls"):
            with e.comparison_scope(self.configuration):
                pass
        self.assertIs(api.transfer.log_kernel, original)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaisesRegex(ValueError, "actual numerical calls"):
                with e.comparison_scope(self.configuration):
                    e.science_api().run_fixture(root, root / "runs/invented/science", HEAD)
                    api.transfer.log_kernel(np.zeros((1, 26)), "cluster1")
        self.assertIs(api.transfer.log_kernel, original)

    def test_science_worker_will_not_enter_measurement_without_current_readiness(self):
        with mock.patch.object(e, "worker_context", return_value=({}, {})), \
                mock.patch.object(e, "require_runtime_readiness", side_effect=ValueError("no readiness")), \
                mock.patch.object(e, "science_api") as api, mock.patch.object(e, "close_worker") as close:
            with self.assertRaisesRegex(ValueError, "no readiness"):
                e.science_worker(ROOT, ROOT / "runs/invented", HEAD, CONTEXT, "e" * 64)
            api.assert_not_called()
            close.assert_not_called()

    def test_runtime_comparison_creates_new_attempt_scope_without_inheriting_q2(self):
        certificate = dict(runtime={"fixture": True}, invocation_head=REVIEWED)
        observed = {"identity": "invented"}
        with mock.patch.object(q, "checked_source", return_value=(certificate, {})) as check, \
                mock.patch.object(q, "reviewed_runtime", return_value=copy.deepcopy(observed)), \
                mock.patch.object(q.b, "runtime_fingerprint", return_value=observed) as read, \
                mock.patch.object(q, "EXPECTED_RUNTIME_SHA", q.b.digest(observed)):
            result = q.prepare_context(ROOT, HEAD, ["new.py"], {"new.py": "d" * 40})
        check.assert_called_once()
        read.assert_called_once_with(q.b.sha256_file)
        self.assertIs(result["runtime"], observed)
        self.assertEqual(result["qualification_id"], "C366-OPERATOR-RUNTIME-2")
        self.assertEqual(result["scope"], "THIS_ATTEMPT")
        self.assertEqual(result["acceptance"], "PENDING_EXTERNAL_REVIEW")
        self.assertFalse(result["reusable_certificate"])
        self.assertFalse(result["prior_q2_qualification_inherited"])
        self.assertFalse(result["prior_c365_qualification_inherited"])

    def test_probe_inventory_binds_current_scripts_and_all_ten_distinct_cases(self):
        record = invented_probe()
        self.assertEqual(q.validate_probe_record(record, old_fixtures.HEAD), record)
        for change in (lambda r: r.update(qualification_id="C364-RUNTIME-Q2"),
                       lambda r: r["interface"]["targets"][0].update(path="tools/invoke_active_v6.ps1"),
                       lambda r: r["publisher"]["launcher"]["transport_cases"].pop("reserve_failure"),
                       lambda r: r["transport_cases"].update(interface=True)):
            altered = copy.deepcopy(record)
            change(altered)
            with self.assertRaises(ValueError):
                q.validate_probe_record(altered, old_fixtures.HEAD)

    def test_raw_case_semantics_reject_old_experiment_target_or_false_negative_publish(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            record = invented_probe()
            results = invented_case_results(root, record)
            self.assertEqual(q.verify_transport_cases(root, record, results), list(range(10)))
            for index, change in ((0, lambda r: r["capture"]["environment"].update(path_sha256=q.OLD_PATH_SHA)),
                    (1, lambda r: r["capture"]["protocol"]["parameters"].update(ExperimentId="C365")),
                    (8, lambda r: r.update(stdout=r["stdout"].replace("C366_R0", "C365_R0"))),
                    (5, lambda r: r.update(stdout=r["stdout"] + "execution_log_publish = PASS\n")),
                    (9, lambda r: r["capture"]["protocol"].update(script=str(root / "tools/invoke_active_v6.ps1")))):
                changed = copy.deepcopy(results)
                change(changed[index])
                with self.assertRaises(ValueError):
                    q.verify_transport_cases(root, record, changed)

    def test_actual_c366_publisher_refusals_and_roundtrip_on_local_bare_remote(self):
        executable = os.environ.get("FOLD_TEST_PWSH") or shutil.which("pwsh")
        self.assertIsNotNone(executable, "current transport tests require the explicitly selected PowerShell")
        with tempfile.TemporaryDirectory(prefix="c366 publisher 日本語 ") as temporary:
            root = Path(temporary).resolve()
            (root / "tools").mkdir()
            source = ROOT / "tools/publish_experiment_log.ps1"
            target = root / "tools/publish_experiment_log.ps1"
            shutil.copyfile(source, target)
            self.assertEqual(source.read_bytes(), target.read_bytes())
            work = root / "runs/probe"
            work.mkdir(parents=True)
            transport = q.transport_api.Transport(root, work / "transport")
            # The real C366 launcher requires Windows/7.6.11 and is exercised by
            # native_probe. This test's publisher proof is explicitly incomplete.
            with mock.patch.object(q, "launcher_probe", return_value={"author_publisher_only": True}):
                record = q.publisher_probe(root, work, HEAD, executable, transport=transport)
            self.assertEqual(record["metadata"]["experiment_id"], "C366")
            self.assertEqual(record["changed_paths"], ["docs/experiment-run-logs/c366/latest.json",
                                                     "docs/experiment-run-logs/c366/latest.log"])
            self.assertTrue(record["stale_head_rejected"] and record["wrong_branch_rejected"]
                            and record["dirty_tree_rejected"] and record["utf8_crlf_preserved"])
            closed = transport.close()
            results = q.transport_api.verify(root, closed)
            self.assertEqual(sum(r["capture"]["protocol"] is not None for r in results), 4)


class C366PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        (self.root / "runs").mkdir()
        self.folder = self.root / "runs" / (e.RUN_PREFIX + "3" * 32)
        self.expected = dict(identity=dict(path_sha256="1" * 64, windows=["11", "10.0.1", "SP0", ""],
            environment={"OMP_NUM_THREADS": None}, prefix="private-directory", isolated=1),
            inventory=dict(roots={"venv": "private-venv"}, files={"venv/old": [3, "4" * 64]},
                           versions={"git": "old"}))
        self.current = copy.deepcopy(self.expected)
        self.logs = {}
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(mock.patch.object(e.qualification, "reviewed_runtime", return_value=self.expected))
        stack.enter_context(mock.patch.object(e.qualification, "EXPECTED_IDENTITY_SHA",
                                              e.b.digest(self.expected["identity"])))
        stack.enter_context(mock.patch.object(e, "emit", side_effect=self.logs.__setitem__))
        self.collect = stack.enter_context(mock.patch.object(e.b, "runtime_fingerprint", return_value=self.current))

    def check(self, first=None):
        e.check_preflight_runtime(self.root, HEAD, self.folder, {"runtime": self.expected},
                                  self.current["identity"] if first is None else first)

    def test_matching_preflight_is_read_only_and_grants_no_qualification(self):
        self.check()
        self.collect.assert_called_once()
        self.assertFalse(self.logs["c366_preflight_inventory_match"]["qualification_granted"])
        self.assertNotIn("c366_runtime_delta", self.logs)
        self.assertEqual(list(self.folder.parent.iterdir()), [])

    def test_identity_mismatch_discloses_only_policy_fields_and_never_reserves(self):
        observed = self.current["identity"]
        observed.update(path_sha256="2" * 64, prefix="private-changed",
                        environment={"OMP_NUM_THREADS": "private-value"})
        observed["windows"][1] = "10.0.2"
        with self.assertRaisesRegex(ValueError, "before reservation"):
            self.check()
        record = self.logs["c366_runtime_delta"]
        self.assertEqual(record["identity"]["path_sha256"], ["1" * 64, "2" * 64])
        self.assertEqual(record["identity"]["environment"], ["OMP_NUM_THREADS"])
        self.assertEqual(record["identity"]["windows"][1][1], "10.0.2")
        self.assertNotIn("private", str(self.logs))
        self.assertEqual(record["inventory"]["files"], {})
        self.assertEqual(list(self.folder.parent.iterdir()), [])

    def test_file_changes_remain_local_and_cannot_overwrite_a_previous_record(self):
        self.current["inventory"]["files"] = {"venv/private-added": [5, "5" * 64]}
        self.current["inventory"]["versions"]["git"] = "new"
        with self.assertRaisesRegex(ValueError, "before reservation"):
            self.check()
        record = self.logs["c366_runtime_delta"]
        self.assertEqual(record["inventory"]["files"], {"venv": {"added": 1, "removed": 1}})
        self.assertEqual(record["inventory"]["metadata"], ["versions"])
        self.assertNotIn("private", str(self.logs))
        path = self.folder.parent / record["local_detail"]
        self.assertEqual(e.b.sha256_file(path), record["local_sha256"])
        self.assertIn("venv/private-added", e.b.read_json(path)["changes"])
        self.current["inventory"]["files"]["venv/old"] = [3, "6" * 64]
        with self.assertRaisesRegex(ValueError, "before reservation"):
            self.check()
        second = self.logs["c366_runtime_delta"]
        self.assertEqual(second["inventory"]["files"]["venv"]["changed"], 1)
        self.assertEqual(second["local_detail"], "unavailable")
        self.assertEqual(e.b.sha256_file(path), record["local_sha256"])
        self.assertFalse(self.folder.exists())
        self.assertFalse((self.root / e.ATTEMPT_DIRECTORY).exists())

    def test_identity_change_during_scan_and_bool_integer_collision_stop(self):
        first = dict(self.expected["identity"], isolated=True)
        with self.assertRaisesRegex(ValueError, "before reservation"):
            self.check(first)
        self.assertEqual(self.logs["c366_runtime_delta"]["status"], "UNSTABLE")
        self.assertIn("isolated", self.logs["c366_runtime_delta"]["identity"])
        self.assertNotIn("c366_preflight_inventory_match", self.logs)

    def test_collection_failure_keeps_identity_and_omits_raw_error(self):
        self.current["identity"]["path_sha256"] = "3" * 64
        self.collect.side_effect = OSError("private-path")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.check()
        record = self.logs["c366_runtime_delta"]
        self.assertEqual(record["status"], "INCOMPLETE")
        self.assertEqual(record["identity"]["path_sha256"][-1], "3" * 64)
        self.assertNotIn("private", str(self.logs))
        self.assertEqual(list(self.folder.parent.iterdir()), [])


class C366ReviewedRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.base = dict(identity=dict(path_sha256=q.OLD_PATH_SHA, threads=2),
                         inventory=dict(files={"venv/fixture": [3, "1" * 64]}, versions={"git": "v1"}))
        self.target = copy.deepcopy(self.base)
        self.target["identity"]["path_sha256"] = q.REVIEWED_PATH_SHA
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.historical = copy.deepcopy(self.base)
        stack.enter_context(mock.patch.object(q.frozen, "apply_runtime_delta", return_value=self.base))
        stack.enter_context(mock.patch.object(q.frozen, "pinned_diagnostic", return_value={}))
        stack.enter_context(mock.patch.object(q.frozen, "EXPECTED_RUNTIME_SHA", q.b.digest(self.base)))
        for name, value in (("PRIOR_IDENTITY_SHA", self.base["identity"]),
                            ("EXPECTED_INVENTORY_SHA", self.base["inventory"]),
                            ("EXPECTED_IDENTITY_SHA", self.target["identity"]),
                            ("EXPECTED_RUNTIME_SHA", self.target)):
            stack.enter_context(mock.patch.object(q, name, q.b.digest(value)))
        stack.enter_context(mock.patch.object(q, "P1_DELTA_SHA", q.b.digest(q.p1_delta())))

    def test_only_path_is_rebased_without_editing_prior_or_observation(self):
        before = copy.deepcopy(self.base)
        got = q.reviewed_runtime(ROOT, self.historical)
        self.assertEqual(got, self.target)
        self.assertEqual(self.base, before)
        self.assertEqual(self.historical, before)
        self.assertIsNot(got["identity"], self.base["identity"])
        self.assertEqual([k for k in got["identity"] if got["identity"][k] != before["identity"][k]],
                         ["path_sha256"])

    def test_wrong_prior_or_rebound_report_is_rejected(self):
        with mock.patch.object(q, "REVIEWED_PATH_SHA", "c" * 64), self.assertRaises(ValueError):
            q.reviewed_runtime(ROOT, self.historical)
        self.base["identity"]["threads"] += 1
        with self.assertRaises(ValueError):
            q.reviewed_runtime(ROOT, self.historical)

    def test_full_observation_never_accepts_old_third_path_or_other_drift(self):
        certificate = dict(runtime=self.historical, invocation_head=REVIEWED)
        marker = mock.Mock()
        with mock.patch.object(q, "checked_source", return_value=(certificate, {})), \
                mock.patch.object(q.b, "runtime_fingerprint") as read:
            for mutate in (lambda x: x["identity"].update(path_sha256=q.OLD_PATH_SHA),
                           lambda x: x["identity"].update(path_sha256="f" * 64),
                           lambda x: x["identity"].update(threads=3),
                           lambda x: x["inventory"]["versions"].update(git="v2"),
                           lambda x: x["inventory"]["files"]["venv/fixture"].__setitem__(1, "d" * 64)):
                observed = copy.deepcopy(self.target)
                mutate(observed)
                original = copy.deepcopy(observed)
                read.return_value = observed
                with self.assertRaisesRegex(ValueError, "current runtime differs"):
                    q.prepare_context(ROOT, HEAD, [], {}, marker)
                read.assert_called_with(marker)
                self.assertEqual(observed, original)

    def test_stale_readiness_for_same_head_stops_before_worker_loading(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            record = dict(schema="fold-c366-runtime-readiness-v1", qualification_id="C366-OPERATOR-RUNTIME-1",
                          invocation_head=HEAD, context_sha256=CONTEXT, candidate_sha256="c" * 64,
                          verification_pid=123, verification_sha256="d" * 64, verification_log_sha256="e" * 64)
            e.b.write_new_json(folder / "runtime-readiness.json", record)
            with self.assertRaisesRegex(ValueError, "runtime readiness identity"):
                e.require_runtime_readiness(ROOT, folder, {"invocation_head": HEAD}, CONTEXT, e.b.digest(record))


if __name__ == "__main__":
    unittest.main()
