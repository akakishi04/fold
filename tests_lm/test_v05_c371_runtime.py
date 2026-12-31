"""C371 execution boundaries using invented data and disposable Git only.

Fabricated worker/probe records are unit-test inputs, never native evidence.
The actual publisher round trip runs only against a temporary local bare repo.
"""
from __future__ import annotations

import contextlib
import copy
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

from tools import c371_runtime_boundary as q
from tests_lm import test_c364_runtime_qualification as old_fixtures

ROOT = Path(__file__).resolve().parents[1]
HEAD, REVIEWED, CONTEXT = "a" * 40, "b" * 40, "c" * 64


def invented_probe():
    # This helper controls test-fixture data only; production module state is unchanged.
    with mock.patch.object(old_fixtures, "q", q):
        record = old_fixtures.probe_fixture()
    record["interface"].update(stdout_encoding="utf-8", stderr_encoding="utf-8")
    publisher, launcher = record["publisher"], record["publisher"]["launcher"]
    publisher["schema"] = "fold-c371-publisher-probe-v2"
    launcher["schema"] = "fold-c371-launcher-probe-v2"
    publisher["changed_paths"] = ["docs/experiment-run-logs/c371/latest.json",
                                  "docs/experiment-run-logs/c371/latest.log"]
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
            dict(ExperimentId="C371", LogPath=str(repo / "runs/probe/execution.log"), ExecutionHead=expected),
            exit_code, marker + "\n" if exit_code == 0 else "", marker + "\n" if exit_code else ""))
    repo = work / "launcher-repo"
    for expected, exit_code, marker in (("0" * 40, 0, "STALE_EXPECTED_HEAD"),
            (launcher["calls"][0]["head"], 0, "WRONG_BRANCH"),
            (launcher["calls"][0]["head"], 0, "DIRTY_TRACKED_TREE"),
            (launcher["calls"][0]["head"], 17, "C371_R0_PREFLIGHT_SKIPPED")):
        plan.append((repo / "tools/invoke_active_v12.ps1", repo, dict(ExpectedHead=expected), exit_code,
                     "invocation_skipped = " + marker + "\nexecution_log_publish_attempted = False\n", ""))
    plan.append((repo / "tools/invoke_active_v12.ps1", repo,
        dict(ExpectedHead=launcher["execution_head"]), 0,
        "execution_log_publish_attempted = True\nexecution_log_publish = PASS\nfixture_scientific_executed = False\n", ""))
    results = []
    for index, (script, cwd, parameters, code, stdout, stderr) in enumerate(plan):
        pid = record["interface"]["pid"] if index == 0 else index + 100
        capture = dict(index=index, environment=dict(path_sha256=q.REVIEWED_PATH_SHA),
                       isolation="WINDOWS_PRIVATE_HIDDEN_CONSOLE", cwd=str(cwd), exit_code=code,
                       protocol=dict(executable=record["powershell_executable"],
                                     script=str(script), parameters=parameters))
        results.append(dict(pid=pid, exit_code=code, stdout=stdout, stderr=stderr, capture=capture))
    return results


class C371RuntimeTests(unittest.TestCase):
    def test_runtime_comparison_creates_new_attempt_scope_without_inheriting_q2(self):
        certificate = dict(runtime={"fixture": True}, invocation_head=REVIEWED)
        observed = {"identity": "invented"}
        with mock.patch.object(q, "checked_source", return_value=(certificate, {})) as check, \
                mock.patch.object(q, "reviewed_runtime", return_value=copy.deepcopy(observed)), \
                mock.patch.object(q.b, "runtime_fingerprint", return_value=observed) as read, \
                mock.patch.object(q, "EXPECTED_RUNTIME_SHA", q.b.digest(observed)):
            result = q.prepare_context(ROOT, HEAD, ["new.py"], {"new.py": "d" * 40})
            self.assertEqual(result["runtime_reconstruction_evidence"]["p1_delta"], q.p1_delta())
        check.assert_called_once()
        read.assert_called_once_with(q.b.sha256_file)
        self.assertIs(result["runtime"], observed)
        self.assertEqual(result["qualification_id"], "C371-BIT-RUNTIME-1")
        self.assertEqual(result["scope"], "THIS_ATTEMPT")
        self.assertEqual(result["acceptance"], "PENDING_EXTERNAL_REVIEW")
        self.assertFalse(result["reusable_certificate"])
        self.assertFalse(result["prior_q2_qualification_inherited"])
        self.assertFalse(result["prior_c365_qualification_inherited"])
        self.assertFalse(result["prior_c366_qualification_inherited"])
        self.assertFalse(result["prior_c367_qualification_inherited"])
        self.assertFalse(result["prior_c368_qualification_inherited"])
        self.assertFalse(result["prior_c369_qualification_inherited"])
        self.assertFalse(result["prior_c370_qualification_inherited"])
        self.assertEqual(result["schema"], "fold-c371-runtime-comparison-v2")

    def test_historical_witness_is_unchanged_and_separate_from_current_preflight(self):
        witness = q.p1_delta()
        self.assertEqual(witness["preflight"], "C366-P1")
        self.assertEqual(q.b.digest(witness), q.P1_DELTA_SHA)
        self.assertEqual(witness["status"], "MISMATCH")
        self.assertEqual(witness["identity"]["path_sha256"], [q.OLD_PATH_SHA, q.REVIEWED_PATH_SHA])
        self.assertEqual(q.PREFLIGHT_REVISION, "C371-P0")
        self.assertEqual(q.PROBE_PATHS, ("tools/invoke_active_v12.ps1", "tools/invoke_c371.ps1",
                                         "tools/publish_experiment_log.ps1"))

    def test_probe_inventory_binds_current_scripts_and_all_ten_distinct_cases(self):
        record = invented_probe()
        self.assertEqual(q.validate_probe_record(record, old_fixtures.HEAD), record)
        for change in (lambda r: r.update(qualification_id="C370-ROUTE-RUNTIME-1"),
                       lambda r: r.update(qualification_granted=True),
                       lambda r: r.update(network_used=True),
                       lambda r: r["publisher"].update(schema="fold-c369-publisher-probe-v2"),
                       lambda r: r["publisher"]["launcher"].update(schema="fold-c370-launcher-probe-v2"),
                       lambda r: r["publisher"]["launcher"]["calls"].append({"mode": "run"}),
                       lambda r: r["interface"]["targets"][1].update(path="tools/invoke_c370.ps1"),
                       lambda r: r["interface"]["targets"][0].update(path="tools/invoke_active_v11.ps1"),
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
                    (1, lambda r: r["capture"]["protocol"]["parameters"].update(ExperimentId="C370")),
                    (8, lambda r: r.update(stdout=r["stdout"].replace("C371_R0", "C370_R0"))),
                    (5, lambda r: r.update(stdout=r["stdout"] + "execution_log_publish = PASS\n")),
                    (5, lambda r: r.update(stdout=r["stdout"] + "execution_log_publish_attempted = True\n")),
                    (9, lambda r: r.update(stdout=r["stdout"] + "invocation_skipped = WRONG_BRANCH\n")),
                    (9, lambda r: r["capture"]["protocol"].update(script=str(root / "tools/invoke_active_v11.ps1")))):
                changed = copy.deepcopy(results)
                change(changed[index])
                with self.assertRaises(ValueError):
                    q.verify_transport_cases(root, record, changed)

    def test_dispatcher_refuses_missing_review_or_inactive_revision_before_launcher(self):
        executable = os.environ.get("FOLD_TEST_PWSH") or shutil.which("pwsh")
        self.assertIsNotNone(executable)
        with tempfile.TemporaryDirectory(prefix="c371 dispatch ") as temp:
            root = Path(temp).resolve()
            (root / "tools").mkdir()
            (root / "docs").mkdir()
            entry = root / q.PROBE_PATHS[0]
            shutil.copyfile(ROOT / q.PROBE_PATHS[0], entry)
            handoff = root / "docs/experiment-ledger-and-handoff.md"
            env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
            env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(root / "empty"),
                       GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="file")
            work = root / "runs/fixture"
            work.mkdir(parents=True)
            transport = q.transport_api.Transport(root, work / "transport")
            def git(*args):
                return q._git(root, *args, env=env, transport=transport)
            git("init", "-b", q.b.BRANCH)
            git("-c", "user.name=C371 fixture", "-c", "user.email=fixture@example.invalid",
                "-c", "core.hooksPath=" + str(root / "no-hooks"), "commit", "--allow-empty", "-m", "fixture")
            initial = git("rev-parse", "HEAD")
            active = ("## Formal state\n\nC371 ACTIVE / NOT YET JUDGED\n"
                      "c371_execution_revision = C371-R0\n")
            for content, reason in (
                    (active + "C370 ACTIVE / OTHER\n", "ACTIVE_EXPERIMENT_UNRESOLVED"),
                    (active.replace("C371 ACTIVE", "C370 ACTIVE"), "REVIEWED_REVISION_UNRESOLVED"),
                    (active.replace("C371-R0", "C370-R0"), "REVIEWED_REVISION_UNRESOLVED"),
                    (active + "c371_post_authoring_review = PENDING\n", "C371_R0_REVIEW_REQUIRED"),
                    (active + "c371_post_authoring_review = PASS\n", "C371_R0_REVIEW_REQUIRED")):
                handoff.write_text(content, encoding="utf-8")
                result = transport.powershell(executable, entry, dict(ExpectedHead=initial), cwd=root, env=env)
                self.assertEqual(result["exit_code"], 0)
                self.assertIn("invocation_skipped = " + reason, result["stdout"])
                self.assertIn("execution_log_publish_attempted = False", result["stdout"])
                self.assertNotIn("execution_log_publish_attempted = True", result["stdout"])
                self.assertFalse((root / "docs/experiment-run-logs").exists())
                self.assertEqual(git("rev-parse", "HEAD"), initial)
            q.transport_api.verify(root, transport.close())

    def test_actual_c371_publisher_refusals_and_roundtrip_on_local_bare_remote(self):
        executable = os.environ.get("FOLD_TEST_PWSH") or shutil.which("pwsh")
        self.assertIsNotNone(executable, "current transport tests require the explicitly selected PowerShell")
        with tempfile.TemporaryDirectory(prefix="c371 publisher 日本語 ") as temporary:
            root = Path(temporary).resolve()
            (root / "tools").mkdir()
            source = ROOT / "tools/publish_experiment_log.ps1"
            target = root / "tools/publish_experiment_log.ps1"
            shutil.copyfile(source, target)
            self.assertEqual(source.read_bytes(), target.read_bytes())
            work = root / "runs/probe"
            work.mkdir(parents=True)
            transport = q.transport_api.Transport(root, work / "transport")
            # The real C371 launcher requires Windows/7.6.11 and is exercised by
            # native_powershell_probe. This test's publisher proof is explicitly incomplete.
            with mock.patch.object(q, "launcher_probe", return_value={"author_publisher_only": True}):
                record = q.publisher_probe(root, work, HEAD, executable, transport=transport)
            self.assertEqual(record["metadata"]["experiment_id"], "C371")
            self.assertEqual(record["changed_paths"], ["docs/experiment-run-logs/c371/latest.json",
                                                     "docs/experiment-run-logs/c371/latest.log"])
            self.assertTrue(record["stale_head_rejected"] and record["wrong_branch_rejected"]
                            and record["dirty_tree_rejected"] and record["utf8_crlf_preserved"])
            closed = transport.close()
            results = q.transport_api.verify(root, closed)
            self.assertEqual(sum(r["capture"]["protocol"] is not None for r in results), 4)


class C371ReviewedRuntimeTests(unittest.TestCase):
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
        from tools import c371_execution as e
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            record = dict(schema="fold-c371-runtime-readiness-v1", qualification_id="C370-ROUTE-RUNTIME-1",
                          invocation_head=HEAD, context_sha256=CONTEXT, candidate_sha256="c" * 64,
                          verification_pid=123, verification_sha256="d" * 64, verification_log_sha256="e" * 64)
            e.b.write_new_json(folder / "runtime-readiness.json", record)
            with self.assertRaisesRegex(ValueError, "runtime readiness identity"):
                e.require_runtime_readiness(ROOT, folder, {"invocation_head": HEAD}, CONTEXT, e.b.digest(record))


if __name__ == "__main__":
    unittest.main()
