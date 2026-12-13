"""Finite invented runtime comparisons; no native scan or qualification runs."""
from __future__ import annotations

from contextlib import ExitStack, contextmanager, redirect_stdout
import copy
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import c364_runtime_diagnostic as diagnostic

HEAD = "1" * 40


def fixture_runtime():
    files = {"venv/a.py": [4, "a" * 64], "powershell/pwsh.exe": [12, "b" * 64]}
    inventory = dict(files=files, files_sha256=diagnostic.b.digest(files),
                     roots={"venv": "fixture/venv"}, tools={"pwsh": "fixture/pwsh"},
                     versions={"powershell": "invented-1"})
    return dict(schema=diagnostic.RUNTIME_SCHEMA, scope=diagnostic.RUNTIME_SCOPE,
                identity={"python": "invented", "threads": 2, "path": ["first", "second"], "flag": True},
                inventory=inventory)


def reseal(runtime):
    runtime["inventory"]["files_sha256"] = diagnostic.b.digest(runtime["inventory"]["files"])
    return runtime


def observed_record(runtime, errors=()):
    return dict(schema="fold-c364-observed-runtime-v1", runtime=runtime, errors=list(errors),
                basic_observations={"fixture": True}, hashing={"fixture": True},
                partial_file_observations={}, collection_seconds=0.01,
                observation_scope="invented fixture only")


@contextmanager
def run_fixture(observed=None):
    with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
        root = Path(temporary).resolve()
        folder = root / "runs" / (diagnostic.RUN_PREFIX + "a" * 32)
        cert = root / diagnostic.CERTIFICATE_PATH
        cert.parent.mkdir(parents=True)
        cert.write_bytes(b"invented-certificate")
        expected = fixture_runtime()
        for owner, name, value in (
            (diagnostic, "diagnostic_guard", lambda *_: HEAD),
            (diagnostic, "basic_native_guard", lambda *_: None),
            (diagnostic, "accepted_certificate", lambda *_: {"runtime": expected}),
            (diagnostic, "failed_publication", lambda *_: {"fixture": True}),
            (diagnostic, "collect_runtime", lambda: observed or observed_record(copy.deepcopy(expected))),
        ):
            stack.enter_context(patch.object(owner, name, value))
        stack.enter_context(patch.object(diagnostic, "CERTIFICATE_SHA", diagnostic.b.sha256_file(cert)))
        yield root, folder


class C364RuntimeDiagnosticTests(unittest.TestCase):
    def test_match_is_a_point_in_time_diagnostic_and_never_qualification(self):
        expected = fixture_runtime()
        result = diagnostic.runtime_differences(expected, copy.deepcopy(expected))
        self.assertEqual(result["status"], "MATCH")
        self.assertTrue(result["diagnostic_execution_valid"])
        self.assertTrue(result["diagnostic_only"])
        self.assertEqual(result["scientific_result"], "NOT_JUDGED")
        self.assertEqual(result["current_tests_executed"], 0)
        for name in ("qualification_granted", "scientific_executed", "q1_modified", "runtime_modified"):
            self.assertIs(result[name], False)
        self.assertEqual(result["expected_runtime_sha256"], result["observed_runtime_sha256"])
        self.assertTrue(result["file_differences"]["comparison_complete"])

    def test_same_size_changed_hash_and_missing_extra_files_are_distinct(self):
        expected = fixture_runtime()
        observed = copy.deepcopy(expected)
        observed["inventory"]["files"]["venv/a.py"] = [4, "c" * 64]
        del observed["inventory"]["files"]["powershell/pwsh.exe"]
        observed["inventory"]["files"]["stdlib/new.py"] = [7, "d" * 64]
        result = diagnostic.runtime_differences(expected, reseal(observed))
        self.assertEqual(result["status"], "MISMATCH")
        self.assertTrue(result["diagnostic_execution_valid"])
        self.assertEqual(result["difference_counts"]["added_files"], 1)
        self.assertEqual(result["difference_counts"]["removed_files"], 1)
        self.assertEqual(result["difference_counts"]["changed_files"], 1)
        changed = result["file_differences"]["changed"][0]
        self.assertEqual(changed["changed_fields"], ["sha256"])
        self.assertEqual(changed["expected"], {"bytes": 4, "sha256": "a" * 64})
        self.assertEqual(changed["observed"], {"bytes": 4, "sha256": "c" * 64})
        self.assertEqual(result["observed_inventory"]["payload_bytes"], 11)
        self.assertEqual(result["observed_inventory"]["per_root"]["stdlib"], {"files": 1, "bytes": 7})

    def test_schema_scope_identity_order_roots_tools_and_versions_all_compare(self):
        expected = fixture_runtime()
        mutations = (
            (lambda value: value.update(schema="other"), "/schema"),
            (lambda value: value.update(scope="other"), "/scope"),
            (lambda value: value["identity"].update(threads=3), "/identity/threads"),
            (lambda value: value["identity"]["path"].reverse(), "/identity/path/0"),
            (lambda value: value["inventory"]["roots"].update(venv="elsewhere"), "/inventory/roots/venv"),
            (lambda value: value["inventory"]["tools"].update(pwsh="elsewhere"), "/inventory/tools/pwsh"),
            (lambda value: value["inventory"]["versions"].update(powershell="invented-2"), "/inventory/versions/powershell"),
        )
        for mutate, path in mutations:
            observed = copy.deepcopy(expected)
            mutate(observed)
            with self.subTest(path=path):
                result = diagnostic.runtime_differences(expected, observed)
                self.assertEqual(result["status"], "MISMATCH")
                self.assertIn(path, [row["path"] for row in result["field_differences"]])

    def test_type_and_absence_are_not_silently_equivalent(self):
        rows = diagnostic.field_differences({"flag": True, "missing": None}, {"flag": 1, "added": None})
        self.assertEqual({row["path"] for row in rows}, {"/flag", "/missing", "/added"})
        self.assertFalse(next(row for row in rows if row["path"] == "/missing")["observed_present"])

    def test_identity_error_keeps_inventory_differences_but_cannot_match(self):
        expected = fixture_runtime()
        observed = copy.deepcopy(expected)
        observed["identity"] = None
        observed["inventory"]["files"]["venv/a.py"][0] = 8
        error = diagnostic._error("identity", ValueError("invented version mismatch"))
        result = diagnostic.runtime_differences(expected, reseal(observed), [error])
        self.assertEqual(result["status"], "COLLECTION_ERROR")
        self.assertFalse(result["diagnostic_execution_valid"])
        self.assertIsNone(result["observed_runtime_sha256"])
        self.assertIn("identity", result["unavailable_components"])
        self.assertEqual(result["difference_counts"]["changed_files"], 1)
        self.assertTrue(result["file_differences"]["comparison_complete"])

    def test_inventory_error_does_not_turn_unknown_files_into_removed_files(self):
        expected = fixture_runtime()
        observed = dict(expected, inventory=None)
        result = diagnostic.runtime_differences(expected, observed)
        self.assertEqual(result["status"], "COLLECTION_ERROR")
        self.assertFalse(result["file_differences"]["comparison_complete"])
        self.assertEqual(result["difference_counts"]["removed_files"], 0)
        self.assertIsNone(result["observed_inventory"])

    def test_inconsistent_inventory_seal_and_invalid_file_descriptor_never_match(self):
        expected = fixture_runtime()
        for mutate in (lambda value: value["inventory"].update(files_sha256="0" * 64),
                       lambda value: value["inventory"]["files"]["venv/a.py"].__setitem__(0, True)):
            observed = copy.deepcopy(expected)
            mutate(observed)
            result = diagnostic.runtime_differences(expected, observed)
            self.assertEqual(result["status"], "COLLECTION_ERROR")
            self.assertFalse(result["diagnostic_execution_valid"])

    def test_component_collection_matches_frozen_composition_and_continues_on_identity_error(self):
        expected = fixture_runtime()
        events = []
        def identity():
            events.append("identity")
            return expected["identity"]
        def inventory(_hash):
            events.append("inventory")
            return expected["inventory"]
        with patch.object(diagnostic.b, "native_runtime_identity", side_effect=identity), \
             patch.object(diagnostic.b, "runtime_file_inventory", side_effect=inventory), \
             patch.object(diagnostic, "basic_observations", return_value={"fixture": True}), redirect_stdout(io.StringIO()):
            frozen = diagnostic.b.runtime_fingerprint(lambda _: "0" * 64)
            events.clear()
            observed = diagnostic.collect_runtime()
            self.assertEqual(observed["runtime"], frozen)
            self.assertEqual(events, ["identity", "inventory"])
        with patch.object(diagnostic.b, "native_runtime_identity", side_effect=ValueError("invented wrong version")), \
             patch.object(diagnostic.b, "runtime_file_inventory", side_effect=inventory) as reader, \
             patch.object(diagnostic, "basic_observations", return_value={"fixture": True}), redirect_stdout(io.StringIO()):
            observed = diagnostic.collect_runtime()
            reader.assert_called_once()
            self.assertIsNone(observed["runtime"]["identity"])
            self.assertEqual(observed["runtime"]["inventory"], expected["inventory"])
            self.assertEqual(observed["errors"][0]["stage"], "identity")

    def test_hash_progress_reads_actual_bytes_and_retains_completed_partial_observations(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "invented.bin"
            raw = b"finite invented runtime bytes"
            path.write_bytes(raw)
            ticks = iter(range(0, 1000, 11))
            rows = []
            progress = diagnostic.HashProgress(callback=lambda key, value: rows.append((key, value)), clock=lambda: next(ticks))
            self.assertEqual(progress.sha(path), hashlib.sha256(raw).hexdigest())
            self.assertEqual(progress.partial[str(path.resolve())], {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
            self.assertTrue(rows)
            self.assertEqual(progress.completed, 1)
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed between"):
                progress.sha(path)

    def test_console_limits_rows_and_bytes_without_changing_complete_counts(self):
        expected = fixture_runtime()
        observed = copy.deepcopy(expected)
        for index in range(12):
            observed["inventory"]["files"][f"venv/new-{index}.py"] = [index, "e" * 64]
        report = diagnostic.runtime_differences(expected, reseal(observed))
        console = diagnostic.console_record(report, max_rows=2)
        self.assertEqual(console["detail_rows_emitted"], 2)
        self.assertTrue(console["details_truncated"])
        self.assertEqual(console["difference_counts"], report["difference_counts"])
        self.assertNotIn("files", console["observed_runtime_metadata"])
        minimum = diagnostic.console_record(report, max_rows=0)
        minimum["detail_row_limit"] = 100
        bound = len(diagnostic.b.canonical_bytes(minimum)) + len(b"c364_runtime_diagnostic_record = ") + 1
        limited = diagnostic.console_record(report, max_rows=100, max_bytes=bound)
        self.assertEqual(limited["detail_rows_emitted"], 0)
        self.assertTrue(limited["details_truncated"])
        self.assertLessEqual(len(diagnostic.b.canonical_bytes(limited)) + len(b"c364_runtime_diagnostic_record = "), bound)

    def test_preflight_does_not_collect_or_require_runtime_equality_and_is_exclusive(self):
        with run_fixture() as (root, folder), \
             patch.object(diagnostic.b, "runtime_fingerprint", side_effect=AssertionError("no qualification scan")), \
             patch.object(diagnostic.b, "native_runtime_identity", side_effect=AssertionError("no identity gate")), \
             patch.object(diagnostic.b, "runtime_file_inventory", side_effect=AssertionError("no inventory gate")):
            record = diagnostic.preflight(root, folder, HEAD)
            self.assertEqual(diagnostic.b.read_json(folder / "reserved.json"), record)
            self.assertEqual({path.name for path in folder.iterdir()}, {"reserved.json"})
            with self.assertRaisesRegex(ValueError, "already exists"):
                diagnostic.preflight(root, folder, HEAD)

    def test_run_closes_full_reports_preserves_original_attempt_and_never_requalifies(self):
        with run_fixture() as (root, folder), \
             patch.object(diagnostic.b, "load_verified_baseline", side_effect=AssertionError("qualification forbidden")), \
             redirect_stdout(io.StringIO()):
            original = root / "runs/c364-attempts/keep.json"
            original.parent.mkdir()
            original.write_bytes(b"preserved original failure")
            diagnostic.preflight(root, folder, HEAD)
            (folder / "execution.log").write_bytes(b"launcher header\n")
            result = diagnostic.run(root, folder, HEAD)
            self.assertEqual(result["status"], "MATCH")
            self.assertEqual(original.read_bytes(), b"preserved original failure")
            self.assertEqual(diagnostic.b.sha256_file(folder / "observed-runtime.json"), result["observed_file"]["sha256"])
            self.assertEqual(diagnostic.b.read_json(folder / "report.json"), result)
            with self.assertRaisesRegex(ValueError, "no automatic rerun"):
                diagnostic.run(root, folder, HEAD)

    def test_output_cap_or_collection_error_cannot_report_a_successful_match(self):
        with run_fixture() as (root, folder), redirect_stdout(io.StringIO()):
            diagnostic.preflight(root, folder, HEAD)
            with patch.object(diagnostic, "MAX_LOCAL_BYTES", 1), self.assertRaisesRegex(ValueError, "byte cap"):
                diagnostic.run(root, folder, HEAD)
            self.assertTrue((folder / "diagnostic-started.json").is_file())
            self.assertFalse((folder / "report.json").exists())
        observed = fixture_runtime()
        observed["identity"] = None
        error = diagnostic._error("identity", ValueError("invented"))
        with run_fixture(observed_record(observed, [error])) as (root, folder), redirect_stdout(io.StringIO()):
            diagnostic.preflight(root, folder, HEAD)
            result = diagnostic.run(root, folder, HEAD)
            self.assertEqual(result["status"], "COLLECTION_ERROR")
            self.assertFalse(result["diagnostic_execution_valid"])
            self.assertTrue((folder / "report.json").is_file())

    def test_synthetic_source_review_control_guard_rejects_pending_duplicate_and_changed_source(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "docs/experiment-ledger-and-handoff.md"
            path.parent.mkdir()
            text = ("## Formal state\nACTIVE = NONE\nc364_recovery_mode = RUNTIME_DIFF_DIAGNOSTIC\n"
                    "c364_runtime_diagnostic_review = PASS\nc364_runtime_diagnostic_reviewed_source_head = " + HEAD + "\n")
            old = {"old.py": "a" * 40}
            with patch.object(diagnostic.b, "guard_tree"), patch.object(diagnostic.b, "git"), \
                 patch.object(diagnostic.b, "review_bridge") as bridge, \
                 patch.object(diagnostic.b, "tree_blobs", return_value=old):
                path.write_text(text, encoding="utf-8")
                self.assertEqual(diagnostic.diagnostic_guard(root, HEAD), HEAD)
                bridge.assert_called_once_with(root, HEAD, HEAD)
                for changed in (text.replace("review = PASS", "review = PENDING"),
                                text + "c364_recovery_mode = RUNTIME_DIFF_DIAGNOSTIC\n",
                                text + "## Formal state\nACTIVE = NONE\n"):
                    path.write_text(changed, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        diagnostic.diagnostic_guard(root, HEAD)
                path.write_text(text, encoding="utf-8")
                with patch.object(diagnostic.b, "tree_blobs", side_effect=[old, {"old.py": "b" * 40}]), \
                     self.assertRaisesRegex(ValueError, "noncontrol source"):
                    diagnostic.diagnostic_guard(root, HEAD)

    def test_exact_failed_publication_is_authenticated_before_parsing(self):
        root = Path(__file__).resolve().parents[1]
        record = diagnostic.failed_publication(root)
        self.assertEqual(record["publication_head"], diagnostic.FAILED_PUBLICATION)
        self.assertEqual(record["execution_head"], diagnostic.FAILED_EXECUTION)
        self.assertEqual(record["native_log_bytes"], diagnostic.FAILED_LOG_BYTES)
        self.assertEqual(record["native_log_sha256"], diagnostic.FAILED_LOG_SHA)
        self.assertEqual(record["scientific_result"], "NOT_JUDGED")
        with patch.object(diagnostic.subprocess, "check_output", side_effect=[b"changed log", b"untrusted JSON"]), \
             patch.object(diagnostic.b, "strict_loads", side_effect=AssertionError("must authenticate before parse")) as parser, \
             self.assertRaisesRegex(ValueError, "native log identity"):
            diagnostic.failed_publication(root)
        parser.assert_not_called()

    def test_cli_mode_dispatch_and_collection_error_exit_code(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            args = ["--root", str(root), "--folder", str(root / "runs" / (diagnostic.RUN_PREFIX + "a" * 32)),
                    "--expected-head", HEAD]
            with patch.object(diagnostic, "preflight", return_value={"fixture": True}) as preflight, redirect_stdout(io.StringIO()):
                self.assertEqual(diagnostic.main(args + ["--mode", "preflight"]), 0)
                preflight.assert_called_once()
            for status, exit_code in (("MATCH", 0), ("MISMATCH", 0), ("COLLECTION_ERROR", 2)):
                with patch.object(diagnostic, "run", return_value={"status": status}) as run:
                    self.assertEqual(diagnostic.main(args + ["--mode", "run"]), exit_code)
                    run.assert_called_once()


if __name__ == "__main__":
    unittest.main()
