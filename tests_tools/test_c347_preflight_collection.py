"""Operational collector fixtures; outside C347's registered scientific suite."""
from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from tools import collect_c347_preflight_failure as c

ROOT = Path(__file__).resolve().parents[1]
ATTEMPT = "c347-saved-loss-transition-e2d5ca1308da480aa6c5c3045d552a6a"
OLD_HEAD = "a" * 40
PWSH = os.environ.get("FOLD_COLLECTOR_PWSH") or shutil.which("pwsh")


def marker(name, value):
    return name + " = " + json.dumps(value, ensure_ascii=False) + "\r\n"


def no_events(stamp, runtime_pid):
    return c.event_result("NO_MATCHING_EVENTS", timewindow={"center_utc": stamp}, runtime_pid=runtime_pid)


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "runs").mkdir()
        self.folder = self.root / "runs" / ATTEMPT
        self.folder.mkdir()
        (self.root / "tools").mkdir()
        for name in ("collect_c347_preflight_failure.py", "collect_c347_windows_events.ps1"):
            shutil.copyfile(ROOT / "tools" / name, self.root / "tools" / name)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=FOLD fixture",
                        "-c", "user.email=fixture@example.invalid", "commit", "--allow-empty",
                        "-qm", "Collector fixture"], check=True, capture_output=True)
        groups = [{"module": "fixture.only", "test_ids": []} for _ in range(245)]
        groups[231] = {"module": c.MODULE,
                       "test_ids": [c.MODULE + f".C341ScienceTests.test_{i:02d}_fixture" for i in range(1, 33)]}
        self.plan = dict(schema="fold-c347-regression-plan-v1", commit_sha=OLD_HEAD,
                         manifest_sha256=c.MANIFEST, test_ids_sha256="b" * 64, groups=groups)
        self.write_plan()
        self.begin = dict(index=231, module=c.MODULE, tests=32, pid=100756, parent_pid=96372)
        self.exit = dict(phase=c.MODULE, pid=96372, decimal=3221225477, hexadecimal="0xC0000005")
        module = marker("regression_module_begin", self.begin)
        module += "." * 27 + "Windows fatal exception: access violation\r\n日本語の完全な証拠\r\n"
        self.module_bytes = module.encode("utf-8")
        (self.folder / "module-231.log").write_bytes(self.module_bytes)
        regression = module + marker("process_exit", self.exit)
        (self.folder / "regression.log").write_bytes(regression.encode("utf-8"))
        validation = marker("authoring_runtime_preflight_begin", {"commit_sha": OLD_HEAD, "run_folder": str(self.folder)})
        validation += regression + marker("process_exit", {"phase": "regression", "pid": 31596,
                                                            "decimal": 1, "hexadecimal": "0x00000001"})
        (self.folder / "validation.log").write_bytes(validation.encode("utf-8"))

    def write_plan(self):
        (self.folder / "regression-plan.json").write_text(json.dumps(self.plan), encoding="utf-8")

    def collect(self, events=no_events):
        return c.collect(self.root, self.folder, event_reader=events)

    def test_complete_capture_preserves_original_bytes_and_never_writes_attempt(self):
        original = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        path, report = self.collect()
        self.assertTrue(report["collection_complete"])
        self.assertFalse(report["native_diagnosis_complete"])
        self.assertFalse(report["experiment_executed"])
        self.assertFalse(report["publication_attempted"])
        self.assertEqual({p.name: p.read_bytes() for p in self.folder.iterdir()}, original)
        self.assertEqual(path.parent.parent, self.root / "runs")
        self.assertNotEqual(path.parent, self.folder)
        reread = json.loads(path.read_text(encoding="utf-8"))
        log = reread["files"]["module-231.log"]
        self.assertEqual(log["text"].encode("utf-8"), self.module_bytes)
        self.assertEqual(log["sha256"], hashlib.sha256(self.module_bytes).hexdigest())
        self.assertEqual(log["bytes"], len(self.module_bytes))
        self.assertNotIn("text", report["files"]["regression-plan.json"])
        self.assertEqual(len(report["plan"]["test_ids"]), 32)

    def test_old_execution_head_and_new_collector_head_are_separate(self):
        _, report = self.collect()
        new_head = subprocess.check_output(["git", "-C", str(self.root), "rev-parse", "HEAD"], text=True).strip()
        self.assertEqual(report["attempt_execution_head"], OLD_HEAD)
        self.assertEqual(report["collector"]["collector_current_head"], new_head)
        self.assertNotEqual(OLD_HEAD, new_head)
        self.assertEqual(report["process_records"]["validation_head_status"], "MATCH")

    def test_native_exit_is_not_coordinator_exit(self):
        _, report = self.collect()
        records = report["process_records"]
        self.assertEqual(records["module_exits"], [self.exit])
        self.assertEqual(records["regression_exits"][0]["decimal"], 1)
        self.assertEqual(report["files"]["module-231.json"]["status"], "MISSING")
        self.assertTrue(report["collection_complete"])

    def test_signed_native_exit_retains_exact_observation(self):
        self.exit["decimal"] = -1073741819
        (self.folder / "regression.log").write_text(marker("process_exit", self.exit), encoding="utf-8")
        _, report = self.collect()
        self.assertTrue(report["collection_complete"])
        self.assertEqual(report["process_records"]["module_exits"][0]["decimal"], -1073741819)

    def test_module_exit_requires_direct_or_single_redirector_identity(self):
        for process_id, complete in ((96372, True), (100756, True), (123, False), (None, False), (True, False)):
            with self.subTest(process_id=process_id):
                row = dict(self.exit, pid=process_id)
                (self.folder / "regression.log").write_text(marker("process_exit", row), encoding="utf-8")
                _, report = self.collect()
                self.assertEqual(report["collection_complete"], complete)
                self.assertEqual(report["process_records"]["module_exits"], [row])

    def test_native_exit_cannot_silently_wrap_out_of_range(self):
        for code in (3221225477 + 2**32, -1073741819 - 2**32):
            with self.subTest(code=code):
                (self.folder / "regression.log").write_text(marker("process_exit", dict(self.exit, decimal=code)), encoding="utf-8")
                _, report = self.collect()
                self.assertFalse(report["collection_complete"])

    def test_missing_duplicate_malformed_and_inconsistent_module_exit_are_partial(self):
        for text in ("", marker("process_exit", self.exit) * 2,
                     'process_exit = {"phase":\r\n',
                     marker("process_exit", dict(self.exit, hexadecimal="0x00000001"))):
            with self.subTest(text=text):
                (self.folder / "regression.log").write_bytes(text.encode("utf-8"))
                path, report = self.collect()
                self.assertFalse(report["collection_complete"])
                self.assertTrue(path.is_file())
                self.assertEqual(report["files"]["regression.log"]["text"], text)

    def test_changed_log_is_retained_but_never_complete(self):
        def mutate(stamp, runtime_pid):
            (self.folder / "module-231.log").write_bytes(self.module_bytes + b"changed")
            return no_events(stamp, runtime_pid)
        _, report = self.collect(mutate)
        self.assertFalse(report["collection_complete"])
        self.assertEqual(report["files"]["module-231.log"]["final_check"]["status"], "CHANGED")
        self.assertEqual(report["files"]["module-231.log"]["text"].encode(), self.module_bytes)

    def test_changed_optional_validation_is_not_hidden(self):
        def mutate(stamp, runtime_pid):
            (self.folder / "validation.log").write_bytes(b"changed")
            return no_events(stamp, runtime_pid)
        _, report = self.collect(mutate)
        self.assertFalse(report["collection_complete"])

    def test_plan_or_validation_identity_mismatch_preserves_logs(self):
        for alteration in ("module", "manifest", "validation"):
            with self.subTest(alteration=alteration):
                if alteration == "module":
                    self.plan["groups"][231]["module"] = "wrong.module"
                elif alteration == "manifest":
                    self.plan["groups"][231]["module"] = c.MODULE
                    self.plan["manifest_sha256"] = "0" * 64
                else:
                    self.plan["manifest_sha256"] = c.MANIFEST
                    (self.folder / "validation.log").write_text(marker("authoring_runtime_preflight_begin",
                        {"commit_sha": "c" * 40}), encoding="utf-8")
                self.write_plan()
                _, report = self.collect()
                self.assertFalse(report["collection_complete"])
                self.assertEqual(report["files"]["module-231.log"]["text"].encode(), self.module_bytes)

    def test_duplicate_json_key_is_an_error_not_last_value_wins(self):
        text = (self.folder / "regression-plan.json").read_text()
        text = text.replace('"commit_sha":', '"commit_sha":"' + "c" * 40 + '","commit_sha":', 1)
        (self.folder / "regression-plan.json").write_text(text, encoding="utf-8")
        _, report = self.collect()
        self.assertFalse(report["collection_complete"])
        self.assertIn("duplicate", report["plan"]["error"])

    def test_missing_required_invalid_utf8_and_oversize_are_explicit(self):
        target = self.folder / "module-231.log"
        target.unlink()
        _, report = self.collect()
        self.assertEqual(report["files"][target.name]["status"], "MISSING")
        self.assertFalse(report["collection_complete"])
        target.write_bytes(b"\xff\xfeinvalid")
        _, report = self.collect()
        entry = report["files"][target.name]
        self.assertEqual(entry["status"], "INVALID_UTF8")
        self.assertEqual(base64.b64decode(entry["raw_base64"]), target.read_bytes())
        target.write_bytes(self.module_bytes)
        with patch.dict(c.FILES, {target.name: 3}):
            _, report = self.collect()
        self.assertEqual(report["files"][target.name]["status"], "TOO_LARGE")
        self.assertNotIn("text", report["files"][target.name])
        self.assertFalse(report["collection_complete"])

    def test_outside_and_ambiguous_attempt_paths_are_rejected(self):
        outside = self.root / ATTEMPT
        outside.mkdir()
        for path in (outside, self.root / "runs", "runs/c347-saved-loss-transition-latest"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                c.collect(self.root, path, no_events)
        self.assertEqual(len(list((self.root / "runs").iterdir())), 1)

    @unittest.skipIf(os.name == "nt", "Symlink creation requires privileges on Windows")
    def test_linked_file_is_not_read_and_directory_link_is_rejected(self):
        target = self.folder / "module-231.log"
        outside = self.root / "private.txt"
        outside.write_text("DO_NOT_COPY_THIS", encoding="utf-8")
        target.unlink()
        target.symlink_to(outside)
        path, report = self.collect()
        self.assertEqual(report["files"][target.name]["status"], "UNSAFE_FILE")
        self.assertNotIn("DO_NOT_COPY_THIS", path.read_text())
        linked = self.root / "runs" / ("c347-saved-loss-transition-" + "f" * 32)
        linked.symlink_to(self.folder, target_is_directory=True)
        with self.assertRaises(ValueError):
            c.collect(self.root, linked, no_events)

    def test_file_replaced_after_lstat_is_rejected_before_content_read(self):
        target = self.folder / "module-231.log"
        fake_handle = unittest.mock.MagicMock()
        fake_handle.__enter__.return_value = fake_handle
        fake_handle.fileno.return_value = 999
        changed = SimpleNamespace(st_mode=0o100644, st_dev=0, st_ino=-1, st_size=12, st_mtime_ns=0)
        with patch.object(Path, "open", return_value=fake_handle), patch.object(c.os, "fstat", return_value=changed):
            value = c.snapshot(target, 1 << 20)
        fake_handle.read.assert_not_called()
        self.assertNotEqual(value["status"], "OK")
        self.assertNotIn("text", value)
        self.assertNotIn("raw_base64", value)

    def test_existing_output_is_never_overwritten(self):
        token = type("Token", (), {"hex": "f" * 32})()
        with patch.object(c.uuid, "uuid4", return_value=token):
            path, _ = self.collect()
            original = path.read_bytes()
            with self.assertRaises(FileExistsError):
                self.collect()
        self.assertEqual(path.read_bytes(), original)

    def test_event_none_error_truncation_and_bad_response_stay_distinct(self):
        for status in ("NO_MATCHING_EVENTS", "QUERY_FAILED", "TRUNCATED", "UNAVAILABLE", "NOT_WINDOWS"):
            with self.subTest(status=status):
                _, report = self.collect(lambda *args: c.event_result(status))
                self.assertEqual(report["windows_events"]["status"], status)
                self.assertTrue(report["required_log_capture_complete"])
                self.assertEqual(report["collection_complete"], status == "NO_MATCHING_EVENTS")
                self.assertFalse(report["native_diagnosis_complete"])
        _, report = self.collect(lambda *args: {"events": []})
        self.assertEqual(report["windows_events"]["status"], "QUERY_FAILED")
        self.assertFalse(report["collection_complete"])

    def test_cli_uses_only_existing_evidence_and_reports_path(self):
        before = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        result = subprocess.run([sys.executable, "-B", str(self.root / "tools" / "collect_c347_preflight_failure.py"),
            "--run-folder", "runs/" + ATTEMPT], cwd=self.root, capture_output=True, text=True, timeout=45)
        self.assertIn(result.returncode, (0, 2), result.stderr)
        self.assertIn("experiment_executed = False", result.stdout)
        self.assertIn("publication_attempted = False", result.stdout)
        path = Path(next(line.split(" = ", 1)[1] for line in result.stdout.splitlines() if line.startswith("report_path = ")))
        self.assertTrue(path.is_file())
        report = json.loads(path.read_text(encoding="utf-8"))
        self.assertTrue(report["required_log_capture_complete"])
        if os.name != "nt":
            self.assertEqual(result.returncode, 2)
            self.assertFalse(report["collection_complete"])
            self.assertEqual(report["windows_events"]["status"], "NOT_WINDOWS")
        self.assertEqual({p.name: p.read_bytes() for p in self.folder.iterdir()}, before)
        self.assertFalse((self.root / "docs").exists())


@unittest.skipUnless(PWSH, "Set FOLD_COLLECTOR_PWSH to exercise actual PowerShell parser and event fixtures")
class PowerShellEventTests(unittest.TestCase):
    def run_ps(self, body):
        helper = str(ROOT / "tools" / "collect_c347_windows_events.ps1").replace("'", "''")
        setup = f"$ErrorActionPreference='Stop'; . '{helper}' -LogTimestampUtc '2026-11-29T00:00:00Z';\n"
        setup += r'''
function New-FixtureEvent([string]$App='python.exe',[int]$EventId=1000,[string]$XmlOverride='') {
    $xml = if ($EventId -eq 1001) {
        "<Event><EventData><Data Name='P1'>$App</Data><Data Name='P4'>python313.dll</Data><Data Name='P7'>c0000005</Data></EventData></Event>"
    } else {
        "<Event><EventData><Data Name='AppName'>$App</Data><Data Name='ModuleName'>python313.dll</Data><Data Name='ExceptionCode'>c0000005</Data><Data Name='ProcessId'>0x18994</Data><Data Name='MachineName'>DO_NOT_COPY_HOST</Data></EventData></Event>"
    }
    if ($XmlOverride) { $xml=$XmlOverride }
    $record=[pscustomobject]@{TimeCreated=[datetime]'2026-11-29T00:00:00Z';Id=$EventId;RecordId=17;
        ProviderName=$(if($EventId -eq 1001){'Windows Error Reporting'}else{'Application Error'});
        Message='Incidental python.exe text must not override a non-Python AppName';RawXml=$xml}
    $record | Add-Member -MemberType ScriptMethod -Name ToXml -Value { $this.RawXml }
    return $record
}
'''
        encoded = base64.b64encode((setup + body).encode("utf-16-le")).decode("ascii")
        run = subprocess.run([PWSH, "-NoLogo", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                             capture_output=True, text=True, timeout=25, cwd=ROOT)
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def test_actual_parser_and_nonwindows_json_contract(self):
        result = self.run_ps(r'''
$tokens=$null;$errors=$null
[System.Management.Automation.Language.Parser]::ParseFile((Join-Path $PWD 'tools/collect_c347_windows_events.ps1'),[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw ($errors|Out-String)}
Get-C347WindowsEventReport -LogTimestampUtc '2026-11-29T00:00:00Z' -WindowsHost $false | ConvertTo-Json -Depth 8 -Compress
''')
        self.assertEqual(result["status"], "NOT_WINDOWS")
        self.assertEqual(result["timewindow"]["start_utc"], "2026-11-28T23:50:00.0000000Z")

    def test_structured_python_events_and_pid_correlation_exclude_other_apps(self):
        result = self.run_ps(r'''
function Get-WinEvent { param($FilterHashtable,$MaxEvents,$ErrorAction)
 if($MaxEvents -ne 201 -or $FilterHashtable.LogName -ne 'Application'){throw 'unbounded query'}
 New-FixtureEvent;New-FixtureEvent -EventId 1001;New-FixtureEvent -App 'unrelated.exe'
}
Get-C347WindowsEventReport -LogTimestampUtc '2026-11-29T00:00:00Z' -RuntimePid 100756 -WindowsHost $true | ConvertTo-Json -Depth 8 -Compress
''')
        self.assertEqual(result["status"], "OK")
        self.assertEqual(len(result["events"]), 2)
        self.assertEqual(result["events"][0]["runtime_pid_relation"], "MATCH")
        self.assertNotIn("DO_NOT_COPY_HOST", json.dumps(result))
        self.assertNotIn("unrelated.exe", json.dumps(result))

    def test_no_events_and_query_denial_are_distinct(self):
        for function, expected in (("function Get-WinEvent { param($FilterHashtable,$MaxEvents,$ErrorAction); @() }", "NO_MATCHING_EVENTS"),
            ("function Get-WinEvent { param($FilterHashtable,$MaxEvents,$ErrorAction); throw [UnauthorizedAccessException]::new('fixture denied') }", "QUERY_FAILED")):
            with self.subTest(expected=expected):
                result = self.run_ps(function + "\nGet-C347WindowsEventReport -LogTimestampUtc '2026-11-29T00:00:00Z' -WindowsHost $true | ConvertTo-Json -Depth 8 -Compress")
                self.assertEqual(result["status"], expected)

    def test_query_cap_is_explicitly_truncated(self):
        result = self.run_ps(r'''
function Get-WinEvent { param($FilterHashtable,$MaxEvents,$ErrorAction); 1..201 | ForEach-Object { New-FixtureEvent } }
Get-C347WindowsEventReport -LogTimestampUtc '2026-11-29T00:00:00Z' -WindowsHost $true | ConvertTo-Json -Depth 8 -Compress
''')
        self.assertEqual(result["status"], "TRUNCATED")
        self.assertTrue(result["query_truncated"])
        self.assertEqual(len(result["events"]), 200)

    def test_bad_xml_or_missing_timestamp_offset_is_not_no_events(self):
        result = self.run_ps(r'''
function Get-WinEvent { param($FilterHashtable,$MaxEvents,$ErrorAction); New-FixtureEvent -XmlOverride '<broken' }
Get-C347WindowsEventReport -LogTimestampUtc '2026-11-29T00:00:00Z' -WindowsHost $true | ConvertTo-Json -Depth 8 -Compress
''')
        self.assertEqual(result["status"], "QUERY_FAILED")
        self.assertGreater(result["parse_failures"], 0)
        bad = self.run_ps("Get-C347WindowsEventReport -LogTimestampUtc '2026-11-29T00:00:00' -WindowsHost $false | ConvertTo-Json -Depth 8 -Compress")
        self.assertEqual(bad["status"], "QUERY_FAILED")


if __name__ == "__main__":
    unittest.main()
