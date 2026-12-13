"""Invented runtime/proof cases; no native qualification or science is executed."""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
import copy
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import c364_runtime_qualification as q
from tools import c364_runtime_diagnostic as diagnostic

ROOT = Path(__file__).resolve().parents[1]
HEAD = "1" * 40


def invented_runtime():
    value = dict(schema="fold-verification-runtime-v1", scope="invented full scope",
                 identity=dict(python="invented", environment={}, order=["one", "two"]),
                 inventory=dict(roots=dict(powershell="C:/pwsh", venv="M:/venv"),
                                tools=dict(pwsh="C:/pwsh/pwsh.exe", git="C:/git/git.exe"),
                                versions=dict(powershell="7.6.10", git="invented"),
                                files={"powershell/old.dll": [1, "a" * 64],
                                       "powershell/same-size.dll": [2, "b" * 64],
                                       "venv/torch.py": [3, "c" * 64]}))
    value["inventory"]["files_sha256"] = q.b.digest(value["inventory"]["files"])
    return value


def delta_fixture():
    before = invented_runtime()
    after = copy.deepcopy(before)
    files = after["inventory"]["files"]
    del files["powershell/old.dll"]
    files["powershell/new.dll"] = [4, "d" * 64]
    files["powershell/same-size.dll"] = [2, "e" * 64]
    after["inventory"]["versions"]["powershell"] = "7.6.11"
    after["inventory"]["files_sha256"] = q.b.digest(files)
    report = diagnostic.console_record(diagnostic.runtime_differences(before, after))
    return before, after, report


@contextmanager
def prepared_fixture():
    before, after, report = delta_fixture()
    with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
        root = Path(temporary)
        path = root / q.CERTIFICATE_PATH
        path.parent.mkdir(parents=True)
        frozen = {"kept.py": dict(blob="a" * 40, sha256="a" * 64, bytes=1)}
        addition = dict(blob="b" * 40, sha256="b" * 64, bytes=2)
        source = dict(frozen={**frozen, "new.py": addition}, unqualified_consumer={}, controls={})
        certificate = dict(status="QUALIFIED", runtime=before, invocation_head="2" * 40,
                           current_source=dict(frozen=frozen))
        q.b.write_new_json(path, certificate)
        pins = {"new.py": "b" * 40}
        tree = {"kept.py": "a" * 40, "new.py": "b" * 40}
        stack.enter_context(patch.object(q, "CERTIFICATE_SHA", q.b.sha256_file(path)))
        stack.enter_context(patch.object(q, "Q1_RUNTIME_SHA", q.b.digest(before)))
        stack.enter_context(patch.object(q, "EXPECTED_RUNTIME_SHA", q.b.digest(after)))
        stack.enter_context(patch.object(q.b, "validate_certificate", lambda value: value))
        stack.enter_context(patch.object(q.b, "guard_tree"))
        stack.enter_context(patch.object(q.b, "git"))
        stack.enter_context(patch.object(q.b, "source_snapshot", return_value=source))
        stack.enter_context(patch.object(q.b, "tree_blobs", side_effect=lambda _, h:
                                      {"kept.py": "a" * 40} if h == q.DIAGNOSTIC_PUBLICATION else tree))
        stack.enter_context(patch.object(q, "pinned_diagnostic", return_value=report))
        collector = stack.enter_context(patch.object(q.b, "runtime_fingerprint", return_value=after))
        yield root, source, pins, tree, collector


def probe_fixture():
    targets = [dict(path=path, sha256=str(index + 1) * 64) for index, path in enumerate(q.PROBE_PATHS)]
    interface = dict(schema="fold-c364-powershell-interface-v1", invocation_head=HEAD,
                     powershell_version="7.6.11", powershell_executable="C:/pwsh/pwsh.exe", pid=10,
                     targets=targets, arguments=list(q.PROBE_ARGUMENTS), environment=q.PROBE_ENVIRONMENT,
                     isolated=1, write_bytecode=False, native_exit_code=23,
                     catch_seen=True, finally_seen=True, stdout_seen=True, stderr_seen=True)
    files = lambda count: [dict(path=f"runs/invented/{index}.json", sha256="a" * 64, bytes=1,
                               role="invented") for index in range(count)]
    launcher = dict(schema="fold-c364-launcher-probe-v1", invocation_head=HEAD,
                    source=[dict(path=item["path"], sha256=item["sha256"], fixture_sha256=item["sha256"])
                            for item in targets], fixture_only=True, scientific_executed=False,
                    local_bare_only=True, network_used=False, wrong_branch_skipped=True,
                    dirty_tree_skipped=True, stale_head_skipped=True, failed_reserve_no_publication=True,
                    positive_dispatch=True, execution_head="a" * 40, publication_head="b" * 40,
                    remote_head="b" * 40,
                    calls=[dict(mode="reserve", head="0" * 40, fixture_only=True)]
                    + [dict(mode=mode, head="a" * 40, fixture_only=True) for mode in ("reserve", "run")], files=files(3))
    publisher = dict(schema="fold-c364-publisher-probe-v1", invocation_head=HEAD,
                     source_sha256=targets[-1]["sha256"], fixture_source_sha256=targets[-1]["sha256"],
                     initial_head="a" * 40, final_head="b" * 40, remote_head="b" * 40,
                     changed_paths=["docs/experiment-run-logs/c364/latest.json", "docs/experiment-run-logs/c364/latest.log"],
                     stale_head_rejected=True, dirty_tree_rejected=True, wrong_branch_rejected=True,
                     utf8_crlf_preserved=True, local_bare_only=True, network_used=False,
                     success_exit_code=0, stale_exit_code=1, dirty_exit_code=1, wrong_branch_exit_code=1,
                     files=files(4), launcher=launcher)
    return dict(schema=q.PROBE_SCHEMA, qualification_id=q.QUALIFICATION_ID, invocation_head=HEAD,
                scope="THIS_ATTEMPT", acceptance="PENDING_EXTERNAL_REVIEW", status="PASS",
                native=True, qualification_granted=False, network_used=False, project_publisher_invoked=False,
                powershell_executable="C:/pwsh/pwsh.exe", powershell_version="7.6.11",
                interface=interface, publisher=publisher, interface_process=dict(pid=10, exit_code=0), files=files(5))


def write_probe_fixture(root):
    record = probe_fixture()
    work = root / "runs/invented/powershell-probe"
    work.mkdir(parents=True)
    targets = []
    for name in q.PROBE_PATHS:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"invented source\n")
        targets.append(dict(path=name, sha256=q.b.sha256_file(path)))
    record["interface"]["targets"] = targets
    publisher = record["publisher"]
    publisher["source_sha256"] = publisher["fixture_source_sha256"] = targets[-1]["sha256"]
    publisher["launcher"]["source"] = [dict(path=item["path"], sha256=item["sha256"],
                                            fixture_sha256=item["sha256"]) for item in targets]
    for name in ("publisher-repo/tools/publish_experiment_log.ps1", "publisher-repo/runs/probe/execution.log",
                 "publisher-repo/docs/experiment-run-logs/c364/latest.json", "publisher-repo/docs/experiment-run-logs/c364/latest.log",
                 "launcher-repo/runs/fixture-calls.jsonl", "launcher-repo/docs/experiment-run-logs/c364/latest.json",
                 "launcher-repo/docs/experiment-run-logs/c364/latest.log"):
        (work / name).parent.mkdir(parents=True, exist_ok=True)
    (work / "publisher-repo/tools/publish_experiment_log.ps1").write_bytes(b"invented source\n")
    pub_raw = b"invented\r\n"
    for name in ("publisher-repo/runs/probe/execution.log", "publisher-repo/docs/experiment-run-logs/c364/latest.log"):
        (work / name).write_bytes(pub_raw)
    metadata = dict(schema="fold-experiment-run-log-v1", experiment_id="C364", execution_head=publisher["initial_head"],
                    log_sha256=q.hashlib.sha256(pub_raw).hexdigest(), log_bytes=len(pub_raw))
    q.b.write_new_json(work / "publisher-repo/docs/experiment-run-logs/c364/latest.json", metadata)
    publisher["metadata"] = metadata
    publisher["files"] = [q.b.descriptor(root, work / name, "publisher-probe") for name in
                          ("publisher-repo/tools/publish_experiment_log.ps1", "publisher-repo/runs/probe/execution.log",
                           "publisher-repo/docs/experiment-run-logs/c364/latest.json", "publisher-repo/docs/experiment-run-logs/c364/latest.log")]
    launcher = publisher["launcher"]
    with (work / "launcher-repo/runs/fixture-calls.jsonl").open("wb") as stream:
        for row in launcher["calls"]:
            stream.write(q.b.canonical_bytes(row))
    raw = "C364 launcher 日本語 transport\nfixture_scientific_executed = False\n".encode("utf-8")
    (work / "launcher-repo/docs/experiment-run-logs/c364/latest.log").write_bytes(raw)
    q.b.write_new_json(work / "launcher-repo/docs/experiment-run-logs/c364/latest.json",
                      dict(schema="fold-experiment-run-log-v1", experiment_id="C364", execution_head=launcher["execution_head"],
                           log_sha256=q.hashlib.sha256(raw).hexdigest(), log_bytes=len(raw)))
    launcher["files"] = [q.b.descriptor(root, work / name, "launcher-probe") for name in
                         ("launcher-repo/runs/fixture-calls.jsonl", "launcher-repo/docs/experiment-run-logs/c364/latest.json",
                          "launcher-repo/docs/experiment-run-logs/c364/latest.log")]
    request = dict(schema="fold-c364-powershell-probe-request-v1", invocation_head=HEAD, version=q.EXPECTED_VERSION,
                   python=sys.executable, arguments=q.PROBE_ARGUMENTS, environment=q.PROBE_ENVIRONMENT, targets=targets)
    q.b.write_new_json(work / "request.json", request)
    q.b.write_new_json(work / "interface.json", record["interface"])
    q.b.write_new_json(work / "python-result.json", dict(arguments=q.PROBE_ARGUMENTS, environment=q.PROBE_ENVIRONMENT,
                                                       isolated=1, write_bytecode=False))
    (work / "interface.log").write_text("C364 日本語 stdout\nC364 日本語 stderr\n", encoding="utf-8")
    q.b.write_new_json(work / "publisher-proof.json", publisher)
    record["files"] = [q.b.descriptor(root, work / name, "powershell-probe") for name in
                       ("request.json", "interface.json", "python-result.json", "interface.log", "publisher-proof.json")]
    return record


class C364RuntimeQualificationTests(unittest.TestCase):
    def test_complete_delta_reconstructs_all_fields_and_same_size_file_change_without_mutation(self):
        before, after, report = delta_fixture()
        original = copy.deepcopy(before)
        self.assertEqual(q.apply_runtime_delta(before, report), after)
        self.assertEqual(before, original)
        self.assertEqual(after["inventory"]["files"]["venv/torch.py"], before["inventory"]["files"]["venv/torch.py"])

    def test_partial_error_or_truncated_observation_cannot_qualify(self):
        before, _, report = delta_fixture()
        for key, value in (("details_truncated", True), ("file_comparison_complete", False),
                           ("collection_errors", [dict(error="invented")]), ("unavailable_components", ["identity"]),
                           ("diagnostic_execution_valid", False), ("qualification_granted", True)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                q.apply_runtime_delta(before, dict(report, **{key: value}))

    def test_non_powershell_file_change_is_rejected_even_when_all_report_hashes_are_consistent(self):
        before, after, _ = delta_fixture()
        after["inventory"]["files"]["venv/torch.py"] = [3, "f" * 64]
        after["inventory"]["files_sha256"] = q.b.digest(after["inventory"]["files"])
        report = diagnostic.console_record(diagnostic.runtime_differences(before, after))
        with self.assertRaisesRegex(ValueError, "non-PowerShell"):
            q.apply_runtime_delta(before, report)

    def test_identity_root_tool_or_unreviewed_version_changes_are_rejected(self):
        before, after, _ = delta_fixture()
        for key, value in (("identity", dict(python="changed")), ("roots", dict(powershell="C:/elsewhere")),
                           ("tools", dict(pwsh="C:/elsewhere/pwsh.exe")), ("versions", dict(powershell="7.6.12"))):
            changed = copy.deepcopy(after)
            if key == "identity":
                changed[key] = value
            else:
                changed["inventory"][key].update(value)
            report = diagnostic.console_record(diagnostic.runtime_differences(before, changed))
            with self.subTest(key=key), self.assertRaises(ValueError):
                q.apply_runtime_delta(before, report)

    def test_duplicate_equivocal_path_or_wrong_expected_descriptor_is_rejected(self):
        before, _, report = delta_fixture()
        changed = copy.deepcopy(report)
        changed["detail_rows"].append(copy.deepcopy(changed["detail_rows"][-1]))
        changed["detail_rows_total"] += 1
        changed["detail_rows_emitted"] += 1
        with self.assertRaisesRegex(ValueError, "duplicate"):
            q.apply_runtime_delta(before, changed)
        changed = copy.deepcopy(report)
        next(row for row in changed["detail_rows"] if row["category"] == "changed-file")["expected"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "descriptor"):
            q.apply_runtime_delta(before, changed)

    def test_wrong_counts_or_observed_seals_cannot_hide_a_missing_difference(self):
        before, _, report = delta_fixture()
        for change in (lambda r: r["difference_counts"].update(changed_files=0),
                       lambda r: r["component_digests"]["inventory"].update(observed_sha256="0" * 64),
                       lambda r: r.update(observed_runtime_sha256="0" * 64),
                       lambda r: r["observed_inventory"].update(payload_bytes=0)):
            altered = copy.deepcopy(report)
            change(altered)
            with self.assertRaises(ValueError):
                q.apply_runtime_delta(before, altered)

    def test_boolean_file_size_and_unsafe_relative_path_are_rejected(self):
        before, _, report = delta_fixture()
        for field, value in (("bytes", True), ("sha256", "not-a-hash")):
            altered = copy.deepcopy(report)
            next(row for row in altered["detail_rows"] if row["category"] == "added-file")["observed"][field] = value
            with self.assertRaises(ValueError):
                q.apply_runtime_delta(before, altered)
        altered = copy.deepcopy(report)
        next(row for row in altered["detail_rows"] if row["category"] == "added-file")["path"] = "powershell/../evil.dll"
        with self.assertRaises(ValueError):
            q.apply_runtime_delta(before, altered)

    def test_actual_pinned_diagnostic_and_historical_certificate_reconstruct_exact_full_runtime(self):
        raw = subprocess.check_output(["git", "-C", str(ROOT), "show", q.DIAGNOSTIC_PUBLICATION
            + ":docs/verification-run-logs/c350-baseline/latest.log"]).decode("utf-8")
        prefix = "qualification_certificate_record = "
        certificate = q.b.strict_loads(next(line[len(prefix):] for line in raw.splitlines() if line.startswith(prefix)))
        self.assertEqual(q.b.digest(certificate), q.CERTIFICATE_SHA)
        report = q.pinned_diagnostic(ROOT)
        observed = q.apply_runtime_delta(certificate["runtime"], report)
        self.assertEqual(q.b.digest(observed), q.EXPECTED_RUNTIME_SHA)
        self.assertEqual(len(observed["inventory"]["files"]), 18920)
        self.assertEqual(observed["identity"], certificate["runtime"]["identity"])

    def test_prepare_context_rechecks_fresh_full_runtime_and_keeps_q1_historical(self):
        with prepared_fixture() as (root, _, pins, _, collector):
            digest = q.b.sha256_file(root / q.CERTIFICATE_PATH)
            context = q.prepare_context(root, HEAD, ["new.py"], pins)
            self.assertEqual(context["scope"], "THIS_ATTEMPT")
            self.assertEqual(context["acceptance"], "PENDING_EXTERNAL_REVIEW")
            self.assertNotIn("qualified", context)
            self.assertEqual(q.b.sha256_file(root / q.CERTIFICATE_PATH), digest)
            collector.assert_called_once_with(q.b.sha256_file)

    def test_prepare_context_rejects_unregistered_addition_missing_pin_and_old_source_mutation(self):
        with prepared_fixture() as (root, source, pins, tree, collector):
            for additions, wrong_pins in (([], pins), (["new.py", "new.py"], pins), (["new.py"], {})):
                with self.assertRaises(ValueError):
                    q.prepare_context(root, HEAD, additions, wrong_pins)
            tree["kept.py"] = "f" * 40
            with self.assertRaisesRegex(ValueError, "noncontrol"):
                q.prepare_context(root, HEAD, ["new.py"], pins)
            tree["kept.py"] = "a" * 40
            source["frozen"]["kept.py"] = dict(blob="f" * 40, sha256="a" * 64, bytes=1)
            with self.assertRaisesRegex(ValueError, "frozen"):
                q.prepare_context(root, HEAD, ["new.py"], pins)
            collector.assert_not_called()

    def test_prepare_context_detects_changed_current_runtime_after_valid_diagnostic(self):
        with prepared_fixture() as (root, _, pins, _, collector):
            observed = copy.deepcopy(collector.return_value)
            observed["identity"]["python"] = "changed after diagnostic"
            collector.return_value = observed
            with self.assertRaisesRegex(ValueError, "current runtime differs"):
                q.prepare_context(root, HEAD, ["new.py"], pins)

    def test_probe_proof_keeps_actual_interface_and_fixture_scope_separate(self):
        value = probe_fixture()
        self.assertIs(q.validate_probe_record(value, HEAD), value)
        self.assertIs(value["qualification_granted"], False)
        self.assertIs(value["publisher"]["launcher"]["scientific_executed"], False)

    def test_probe_proof_rejects_stale_process_wrong_version_and_missing_stream(self):
        for mutate in (lambda v: v["interface_process"].update(pid=11),
                       lambda v: v["interface"].update(powershell_version="7.6.10"),
                       lambda v: v["interface"].update(stderr_seen=False),
                       lambda v: v["interface"].update(native_exit_code=True),
                       lambda v: v.update(qualification_granted=True)):
            value = probe_fixture()
            mutate(value)
            with self.assertRaises(ValueError):
                q.validate_probe_record(value, HEAD)

    def test_probe_proof_rejects_modified_publisher_extra_path_and_incomplete_launcher(self):
        for mutate in (lambda v: v["publisher"].update(fixture_source_sha256="f" * 64),
                       lambda v: v["publisher"]["changed_paths"].append("unrelated.py"),
                       lambda v: v["publisher"]["launcher"].update(positive_dispatch=False),
                       lambda v: v["publisher"]["launcher"].update(failed_reserve_no_publication=False),
                       lambda v: v["publisher"].update(wrong_branch_rejected=False)):
            value = probe_fixture()
            mutate(value)
            with self.assertRaises(ValueError):
                q.validate_probe_record(value, HEAD)

    def test_probe_file_verification_calls_real_direct_integrity_checker(self):
        record = probe_fixture()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaises((ValueError, FileNotFoundError)):
                q.verify_probe_files(root, record)

    def test_complete_probe_closure_reloads_semantics_and_rejects_saved_tampering(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record = write_probe_fixture(root)
            self.assertEqual(len(q.verify_probe_files(root, record)), 12)
            path = root / record["publisher"]["launcher"]["files"][0]["path"]
            path.write_bytes(path.read_bytes().replace(b'"run"', b'"bad"'))
            with self.assertRaisesRegex(ValueError, "direct input changed"):
                q.verify_probe_files(root, record)

    def test_prepare_context_uses_caller_held_hasher_and_rejects_certificate_tamper(self):
        with prepared_fixture() as (root, _, pins, _, collector):
            seen = []
            def held(path):
                seen.append(Path(path))
                return q.b.sha256_file(path)
            q.prepare_context(root, HEAD, ["new.py"], pins, held)
            self.assertIn(root / q.CERTIFICATE_PATH, seen)
            collector.assert_called_once_with(held)
            (root / q.CERTIFICATE_PATH).write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "historical Q1"):
                q.prepare_context(root, HEAD, ["new.py"], pins, held)

    def test_native_probe_rejects_author_platform_without_creating_folder(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(q.sys, "platform", "author"):
            root = Path(temporary)
            with self.assertRaisesRegex(ValueError, "native Windows"):
                q.native_powershell_probe(root, root / "runs/attempt", HEAD)
            self.assertFalse((root / "runs").exists())


if __name__ == "__main__":
    unittest.main()
