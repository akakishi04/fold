"""Invented R2 proof closures; no native qualification or science is executed.

The ten capture receipts below are explicitly fabricated test data, not process
observations. The real saved-file and transport readers must accept their exact
closure and reject semantic substitutions even after hashes are recomputed.
"""
from __future__ import annotations

import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import c364_runtime_qualification_r2 as q
from tests_lm import test_c364_runtime_qualification as old_fixtures

HEAD = "1" * 40


def replace_json(path, value):
    Path(path).write_bytes(q.b.canonical_bytes(value))


def write_fabricated_probe(root):
    """Reuse unchanged scientific-free fixtures, then add strict raw closure."""
    root = Path(root).resolve()
    with patch.object(old_fixtures, "q", q):
        record = old_fixtures.write_probe_fixture(root)
    work = root / "runs/invented/powershell-probe"
    publisher, interface = record["publisher"], record["interface"]
    launcher = publisher["launcher"]
    publisher["schema"] = "fold-c364-publisher-probe-v2"
    launcher["schema"] = "fold-c364-launcher-probe-v2"
    launcher["calls"][0]["head"] = "c" * 40
    interface.update(stdout_encoding="utf-8", stderr_encoding="utf-8")
    record["powershell_executable"] = str(root / "invented-pwsh.exe")
    interface["powershell_executable"] = record["powershell_executable"]
    record["transport_cases"] = dict(interface=0)
    publisher["transport_cases"] = dict(stale_head=1, wrong_branch=2, dirty_tree=3, success=4)
    launcher["transport_cases"] = dict(stale=5, wrong=6, dirty=7, reserve_failure=8, success=9)
    (root / q.PROBE_SCRIPT).write_bytes(b"# Invented interface target; never executed.\n")
    launch_script = work / "launcher-repo/tools/invoke_active_v4.ps1"
    launch_script.parent.mkdir(exist_ok=True)
    launch_script.write_bytes((root / q.PROBE_PATHS[0]).read_bytes())
    calls = work / "launcher-repo/runs/fixture-calls.jsonl"
    calls.write_bytes(b"".join(q.b.canonical_bytes(row) for row in launcher["calls"]))
    launcher["files"] = [q.b.descriptor(root, root / row["path"], row["role"])
                         for row in launcher["files"]]
    replace_json(work / "interface.json", interface)
    result = q.b.read_json(work / "python-result.json")
    result.update(stdout_encoding="utf-8", stderr_encoding="utf-8")
    replace_json(work / "python-result.json", result)
    replace_json(work / "publisher-proof.json", publisher)
    record["files"] = [q.b.descriptor(root, root / row["path"], row["role"])
                       for row in record["files"]]

    pubrepo, launchrepo = work / "publisher-repo", work / "launcher-repo"
    plan = [(root / q.PROBE_SCRIPT, root,
             dict(Root=str(root), Folder=str(work), ExpectedHead=HEAD), 0,
             "c364_powershell_interface_probe = PASS\n", "")]
    for expected, exit_code, stdout, stderr in (
        ("0" * 40, 1, "", "Execution HEAD changed\n"),
        (publisher["initial_head"], 1, "", "Unexpected branch\n"),
        (publisher["initial_head"], 1, "", "Tracked tree must be clean: 日本語 …\n"),
        (publisher["initial_head"], 0, "execution_log_publish = PASS\n", ""),
    ):
        plan.append((pubrepo / "tools/publish_experiment_log.ps1", pubrepo,
                     dict(ExperimentId="C364", LogPath=str(pubrepo / "runs/probe/execution.log"),
                          ExecutionHead=expected), exit_code, stdout, stderr))
    for expected, exit_code, marker in (
        ("0" * 40, 0, "STALE_EXPECTED_HEAD"),
        (launcher["calls"][0]["head"], 0, "WRONG_BRANCH"),
        (launcher["calls"][0]["head"], 0, "DIRTY_TRACKED_TREE"),
        (launcher["calls"][0]["head"], 17, "C364_R2_PREFLIGHT_SKIPPED"),
    ):
        plan.append((launch_script, launchrepo, dict(ExpectedHead=expected), exit_code,
                     "invocation_skipped = " + marker + "\nexecution_log_publish_attempted = False\n", ""))
    plan.append((launch_script, launchrepo, dict(ExpectedHead=launcher["execution_head"]), 0,
                 "execution_log_publish = PASS\nfixture_scientific_executed = False\n", ""))

    transport = q.transport_api
    folder = work / "transport"
    folder.mkdir()
    records, total = [], 0
    for index, (script, cwd, parameters, exit_code, stdout, stderr) in enumerate(plan):
        prefix = folder / ("call-" + format(index, "04d"))
        descriptors, sizes = {}, {}
        for stream, text in (("stdout", stdout), ("stderr", stderr)):
            path = Path(str(prefix) + "." + stream + ".bin")
            raw = text.encode("utf-8")
            path.write_bytes(raw)
            descriptors[stream] = q.b.descriptor(root, path, "transport-raw-" + stream)
            sizes[stream] = len(raw)
            total += len(raw)
        protocol = dict(schema="fold-c364-powershell-utf8-v1", executable=record["powershell_executable"],
                        script=str(script), script_sha256=q.b.sha256_file(script), parameters=parameters,
                        bootstrap_sha256=transport.BOOTSTRAP_SHA, output_format="Text",
                        console_encoding="utf-8", input_encoding="utf-8")
        capture = dict(schema="fold-c364-subprocess-capture-v1", policy=transport.POLICY, index=index,
                       arguments=transport.powershell_arguments(record["powershell_executable"], script, parameters),
                       cwd=str(cwd), protocol=protocol, environment=dict(explicit=False, path_sha256="0" * 64),
                       isolation="WINDOWS_PRIVATE_HIDDEN_CONSOLE", pid=10 if index == 0 else 100 + index, exit_code=exit_code,
                       process_outcome="EXITED", timeout_seconds=90.0, max_output_bytes=transport.MAX_OUTPUT_BYTES,
                       observed_bytes=sizes, stored_bytes=sizes, truncated=False,
                       cleanup=dict(requested=False, method="none", exit_code=None), spawn_error=None,
                       reader_errors=[], **descriptors)
        capture_path = Path(str(prefix) + ".capture.json")
        replace_json(capture_path, capture)
        metadata = dict(schema="fold-c364-subprocess-result-v1", index=index,
                        capture=q.b.descriptor(root, capture_path, "transport-capture"), status="COMPLETED",
                        decoding={name: dict(status="PASS") for name in ("stdout", "stderr")})
        metadata_path = Path(str(prefix) + ".json")
        replace_json(metadata_path, metadata)
        records.append(q.b.descriptor(root, metadata_path, "transport-result"))
    manifest = dict(schema="fold-c364-transport-manifest-v1", policy=transport.POLICY,
                    folder=folder.relative_to(root).as_posix(), command_count=len(records),
                    commands=records, stored_bytes=total)
    replace_json(folder / "manifest.json", manifest)
    record["transport"] = dict(schema="fold-c364-transport-receipt-v1", policy=transport.POLICY,
        manifest=q.b.descriptor(root, folder / "manifest.json", "transport-manifest"),
        command_count=len(records), complete=True)
    return record


def reseal_fabricated_capture(root, record, index, *, stdout=None, stderr=None, change=None):
    """Invent a self-consistent alteration, so rejection cannot rely on old hashes."""
    receipt = record["transport"]
    manifest_path = root / receipt["manifest"]["path"]
    manifest = q.b.read_json(manifest_path)
    metadata_path = root / manifest["commands"][index]["path"]
    metadata = q.b.read_json(metadata_path)
    capture_path = root / metadata["capture"]["path"]
    capture = q.b.read_json(capture_path)
    before = sum(capture["stored_bytes"].values())
    for name, raw in (("stdout", stdout), ("stderr", stderr)):
        if raw is not None:
            path = root / capture[name]["path"]
            path.write_bytes(raw)
            capture[name] = q.b.descriptor(root, path, "transport-raw-" + name)
            capture["stored_bytes"][name] = capture["observed_bytes"][name] = len(raw)
    if change:
        change(capture)
    replace_json(capture_path, capture)
    metadata["capture"] = q.b.descriptor(root, capture_path, "transport-capture")
    replace_json(metadata_path, metadata)
    manifest["commands"][index] = q.b.descriptor(root, metadata_path, "transport-result")
    manifest["stored_bytes"] += sum(capture["stored_bytes"].values()) - before
    replace_json(manifest_path, manifest)
    receipt["manifest"] = q.b.descriptor(root, manifest_path, "transport-manifest")


class C364RuntimeQualificationR2Tests(unittest.TestCase):
    def test_invented_complete_closure_reloads_all_raw_cases_under_held_hasher(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            record = write_fabricated_probe(root)
            seen = []
            def held(path):
                seen.append(Path(path))
                return q.b.sha256_file(path)
            self.assertEqual(len(q.verify_probe_files(root, record, held)), 12)
            results = q.transport_api.verify(root, record["transport"])
            self.assertEqual(q.verify_transport_cases(root, record, results), list(range(10)))
            self.assertIn("日本語 …", results[3]["stderr"])
            self.assertIn(root / results[3]["transport"]["stderr"]["path"], seen)
            self.assertIn(root / record["transport"]["manifest"]["path"], seen)
            self.assertFalse(record["qualification_granted"])
            self.assertFalse(record["publisher"]["launcher"]["scientific_executed"])

    def test_probe_record_rejects_incomplete_duplicate_unordered_or_boolean_case_indices(self):
        with tempfile.TemporaryDirectory() as temporary:
            record = write_fabricated_probe(Path(temporary).resolve())
            for change in (
                lambda v: v["transport"].update(complete=False),
                lambda v: v["transport"].update(command_count=9),
                lambda v: v["transport_cases"].update(interface=True),
                lambda v: v["publisher"]["transport_cases"].update(dirty_tree=2),
                lambda v: v["publisher"]["transport_cases"].update(wrong_branch=3, dirty_tree=2),
                lambda v: v["publisher"]["launcher"]["transport_cases"].pop("reserve_failure"),
                lambda v: v["transport_cases"].update(unregistered=0),
            ):
                value = copy.deepcopy(record)
                change(value)
                with self.assertRaises(ValueError):
                    q.validate_probe_record(value, HEAD)

    def test_interface_requires_both_explicit_utf8_streams_and_no_qualification_claim(self):
        with tempfile.TemporaryDirectory() as temporary:
            record = write_fabricated_probe(Path(temporary).resolve())
            for change in (lambda v: v["interface"].update(stdout_encoding="cp932"),
                           lambda v: v["interface"].update(stderr_encoding="cp932"),
                           lambda v: v["interface_process"].update(pid=11),
                           lambda v: v.update(qualification_granted=True)):
                value = copy.deepcopy(record)
                change(value)
                with self.assertRaises(ValueError):
                    q.validate_probe_record(value, HEAD)

    def test_negative_cases_require_actual_refusal_exit_and_no_success_marker(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            record = write_fabricated_probe(root)
            results = q.transport_api.verify(root, record["transport"])
            for index in (1, 2, 3, 5, 6, 7, 8):
                for field in ("marker", "code", "publication"):
                    with self.subTest(index=index, field=field):
                        rows = copy.deepcopy(results)
                        if field == "marker":
                            rows[index]["stdout"] = rows[index]["stderr"] = "invented unrelated refusal"
                        elif field == "code":
                            rows[index]["exit_code"] = rows[index]["capture"]["exit_code"] = 99
                        else:
                            rows[index]["stdout"] += "execution_log_publish = PASS\n"
                        with self.assertRaises(ValueError):
                            q.verify_transport_cases(root, record, rows)

    def test_case_semantics_bind_executable_target_parameters_cwd_index_and_interface_pid(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            record = write_fabricated_probe(root)
            results = q.transport_api.verify(root, record["transport"])
            for change in (
                lambda r: r[0].update(pid=999),
                lambda r: r[3]["capture"].update(index=2),
                lambda r: r[3]["capture"].update(cwd=str(root)),
                lambda r: r[3]["capture"].update(isolation="POSIX_SESSION"),
                lambda r: r[3]["capture"]["protocol"].update(executable="unregistered-pwsh"),
                lambda r: r[3]["capture"]["protocol"].update(script=str(root / q.PROBE_SCRIPT)),
                lambda r: r[3]["capture"]["protocol"]["parameters"].update(ExecutionHead="f" * 40),
                lambda r: r[8]["capture"]["protocol"]["parameters"].update(ExpectedHead="f" * 40),
            ):
                rows = copy.deepcopy(results)
                change(rows)
                with self.assertRaises(ValueError):
                    q.verify_transport_cases(root, record, rows)

    def test_transport_inventory_rejects_missing_or_additional_shell_capture(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            record = write_fabricated_probe(root)
            results = q.transport_api.verify(root, record["transport"])
            with self.assertRaises(ValueError):
                q.verify_transport_cases(root, record, results[:-1])
            changed = copy.deepcopy(results)
            changed[3]["capture"]["protocol"] = None
            with self.assertRaises(ValueError):
                q.verify_transport_cases(root, record, changed)
            extra = copy.deepcopy(record)
            extra["transport"]["command_count"] += 1
            with self.assertRaises(ValueError):
                q.verify_transport_cases(root, extra, results + [copy.deepcopy(results[-1])])

    def test_positive_markers_must_be_stdout_and_launcher_must_remain_fixture(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            record = write_fabricated_probe(root)
            results = q.transport_api.verify(root, record["transport"])
            for index in (0, 4, 9):
                rows = copy.deepcopy(results)
                rows[index]["stderr"], rows[index]["stdout"] = rows[index]["stdout"], ""
                with self.assertRaises(ValueError):
                    q.verify_transport_cases(root, record, rows)
            rows = copy.deepcopy(results)
            rows[9]["stdout"] = "execution_log_publish = PASS\n"
            with self.assertRaises(ValueError):
                q.verify_transport_cases(root, record, rows)
            rows = copy.deepcopy(results)
            rows[8]["stdout"] = "invocation_skipped = C364_R2_PREFLIGHT_SKIPPED\n"
            with self.assertRaises(ValueError):
                q.verify_transport_cases(root, record, rows)

    def test_saved_raw_tamper_is_rejected_through_full_probe_verification(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            record = write_fabricated_probe(root)
            path = root / "runs/invented/powershell-probe/transport/call-0003.stderr.bin"
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "direct input changed"):
                q.verify_probe_files(root, record)

    def test_self_consistent_invalid_utf8_is_rejected_without_replacement(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            record = write_fabricated_probe(root)
            raw = b"Tracked tree must be clean: " + b"\x81\x63"
            reseal_fabricated_capture(root, record, 3, stderr=raw)
            with self.assertRaises(UnicodeDecodeError):
                q.verify_probe_files(root, record)
            self.assertEqual((root / "runs/invented/powershell-probe/transport/call-0003.stderr.bin").read_bytes(), raw)

    def test_resealed_hashes_cannot_turn_wrong_head_or_missing_refusal_into_valid_probe(self):
        for mutation in ("wrong-head", "missing-refusal"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary).resolve()
                record = write_fabricated_probe(root)
                if mutation == "wrong-head":
                    def change(capture):
                        protocol = capture["protocol"]
                        protocol["parameters"]["ExecutionHead"] = "f" * 40
                        capture["arguments"] = q.transport_api.powershell_arguments(
                            protocol["executable"], protocol["script"], protocol["parameters"])
                    reseal_fabricated_capture(root, record, 3, change=change)
                else:
                    reseal_fabricated_capture(root, record, 3, stderr="別のエラー\n".encode("utf-8"))
                self.assertEqual(len(q.transport_api.verify(root, record["transport"])), 10)
                with self.assertRaises(ValueError):
                    q.verify_probe_files(root, record)

    def test_native_probe_rejects_author_platform_before_any_transport_or_folder(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(q.sys, "platform", "author"), \
             patch.object(q.transport_api, "Transport") as transport:
            root = Path(temporary)
            with self.assertRaisesRegex(ValueError, "native Windows"):
                q.native_powershell_probe(root, root / "runs/attempt", HEAD)
            self.assertFalse((root / "runs").exists())
            transport.assert_not_called()


if __name__ == "__main__":
    unittest.main()
