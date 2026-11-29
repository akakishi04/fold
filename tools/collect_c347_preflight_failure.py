"""Collect existing C347 failure evidence locally; never invoke an experiment.

collect(root, run_folder, event_reader=None) returns (report_path, report_dict).
An injected event_reader(timestamp_utc, runtime_pid) returns the event-helper JSON.
The only writes are exclusive creates in a new ignored runs/ capture directory.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import uuid

SCHEMA = "fold-c347-preflight-capture-v1"
EVENT_SCHEMA = "fold-c347-windows-events-v1"
MODULE = "tests_lm.test_v05_c341_saved_length_gate_localization"
MANIFEST = "8e85821c7d4e69c49cd0695ccb5126a7dbb8b5cc0f5b9ca77f5fb0cd98a0aee3"
FILES = {"module-231.log": 10 << 20, "regression.log": 10 << 20,
         "validation.log": 10 << 20, "regression-plan.json": 5 << 20,
         "module-231.json": 10 << 20}
REQUIRED = ("module-231.log", "regression.log", "regression-plan.json")
EVENT_STATUSES = {"OK", "NO_MATCHING_EVENTS", "QUERY_FAILED", "TRUNCATED",
                  "NOT_WINDOWS", "UNAVAILABLE"}


def utc_time(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def exact_folder(root, run_folder):
    root = Path(root).resolve(strict=True)
    runs = root / "runs"
    candidate = Path(run_folder)
    if not candidate.is_absolute():
        candidate = root / candidate
    if candidate.parent != runs or not re.fullmatch(r"c347-saved-loss-transition-[0-9a-f]{32}", candidate.name):
        raise ValueError("Supply the exact C347 attempt directly under this repository's runs/ directory")
    for path in (runs, candidate):
        info = path.lstat()
        if linked(info) or not stat.S_ISDIR(info.st_mode):
            raise ValueError("Evidence directories must be ordinary directories, not links or junctions")
    if candidate.resolve(strict=True).parent != runs:
        raise ValueError("Evidence directory escapes repository runs/")
    return root, candidate


def snapshot(path, limit):
    result = {"name": path.name}
    try:
        before = path.lstat()
        if linked(before) or not stat.S_ISREG(before.st_mode):
            return dict(result, status="UNSAFE_FILE")
        result.update(bytes=before.st_size, mtime_utc=utc_time(before.st_mtime),
                      mtime_ns=before.st_mtime_ns)
        if before.st_size > limit:
            return dict(result, status="TOO_LARGE", limit_bytes=limit)
        identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns)
        with path.open("rb") as stream:
            opened = os.fstat(stream.fileno())
            if linked(opened) or not stat.S_ISREG(opened.st_mode):
                return dict(result, status="UNSAFE_FILE")
            if identity(before) != identity(opened):
                return dict(result, status="CHANGED_DURING_READ")
            data = stream.read(limit + 1)
            after = os.fstat(stream.fileno())
        if len(data) > limit:
            return dict(result, status="TOO_LARGE", limit_bytes=limit)
        result.update(bytes=len(data), sha256=digest(data), status="OK")
        try:
            result["text"] = data.decode("utf-8")
        except UnicodeDecodeError:
            result.update(status="INVALID_UTF8", raw_base64=base64.b64encode(data).decode("ascii"))
        if identity(opened) != identity(after):
            result["status"] = "CHANGED_DURING_READ"
        return result
    except FileNotFoundError:
        return dict(result, status="MISSING")
    except OSError as exc:
        return dict(result, status="READ_ERROR", error=f"{type(exc).__name__}: {exc}"[:2048])


def strict_json(text):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON key: " + key)
            result[key] = value
        return result
    def constant(value):
        raise ValueError("non-finite JSON value: " + value)
    return json.loads(text, object_pairs_hook=pairs, parse_constant=constant)


def inspect_plan(source):
    result = {"status": "UNAVAILABLE", "attempt_execution_head": None}
    if source["status"] != "OK":
        return result
    try:
        plan = strict_json(source["text"])
        if not isinstance(plan, dict):
            raise ValueError("plan is not an object")
        head = plan.get("commit_sha")
        result["attempt_execution_head"] = head if isinstance(head, str) else None
        groups = plan.get("groups")
        if (plan.get("schema") != "fold-c347-regression-plan-v1"
                or plan.get("manifest_sha256") != MANIFEST
                or not isinstance(head, str) or not re.fullmatch(r"[0-9a-f]{40}", head)
                or not isinstance(groups, list) or len(groups) != 245):
            raise ValueError("C347 plan schema, manifest, HEAD or module count mismatch")
        group = groups[231]
        ids = group.get("test_ids") if isinstance(group, dict) else None
        if (not isinstance(group, dict) or group.get("module") != MODULE
                or not isinstance(ids, list) or len(ids) != 32
                or not all(isinstance(item, str) and item.startswith(MODULE + ".") for item in ids)
                or len(set(ids)) != 32):
            raise ValueError("C341 module231 identity or planned test IDs mismatch")
        result.update(status="OK", schema=plan["schema"], manifest_sha256=plan["manifest_sha256"],
                      module_count=len(groups), module_index=231, module=MODULE, planned_tests=32, test_ids=ids,
                      full_test_ids_sha256=plan.get("test_ids_sha256"),
                      scope="Plan locator checks only; not scientific regression verification")
    except (ValueError, TypeError, KeyError, IndexError, RecursionError) as exc:
        result.update(status="IDENTITY_MISMATCH", error=str(exc)[:2048])
    return result


def parse_records(source, label):
    values, errors = [], []
    prefix = label + " = "
    for number, line in enumerate(source.get("text", "").splitlines(), 1):
        if line.startswith(prefix):
            try:
                value = strict_json(line[len(prefix):])
                if not isinstance(value, dict):
                    raise ValueError("record is not an object")
                values.append(value)
            except (ValueError, TypeError, RecursionError) as exc:
                errors.append({"line": number, "label": label, "error": str(exc)[:512]})
    return values, errors


def process_records(files):
    result = {"parse_errors": []}
    for key, filename, marker in (("module_begin", "module-231.log", "regression_module_begin"),
                                  ("module_complete", "module-231.log", "regression_module_complete"),
                                  ("module_exits", "regression.log", "process_exit"),
                                  ("regression_exits", "validation.log", "process_exit"),
                                  ("validation_begin", "validation.log", "authoring_runtime_preflight_begin")):
        rows, errors = parse_records(files[filename], marker)
        if key.endswith("exits"):
            phase = MODULE if key == "module_exits" else "regression"
            rows = [row for row in rows if row.get("phase") == phase]
        result[key] = rows
        result["parse_errors"].extend(dict(item, source=filename) for item in errors)
    begin = result["module_begin"]
    result["module_identity_ok"] = (len(begin) == 1 and type(begin[0].get("index")) is int
        and begin[0]["index"] == 231 and begin[0].get("module") == MODULE
        and type(begin[0].get("tests")) is int and begin[0]["tests"] == 32
        and type(begin[0].get("pid")) is int and begin[0]["pid"] > 0
        and type(begin[0].get("parent_pid")) is int and begin[0]["parent_pid"] > 0
        and begin[0]["pid"] != begin[0]["parent_pid"])
    exits = result["module_exits"]
    result["module_exit_status"] = "MISSING" if not exits else "INCONSISTENT"
    result["process_relation"] = None
    valid_exit = (len(exits) == 1 and type(exits[0].get("decimal")) is int
        and -(2 ** 31) <= exits[0]["decimal"] <= 2 ** 32 - 1
        and exits[0].get("hexadecimal") == f"0x{exits[0]['decimal'] & 0xffffffff:08X}"
        and type(exits[0].get("pid")) is int and exits[0]["pid"] > 0)
    if valid_exit and result["module_identity_ok"]:
        launcher_pid = exits[0]["pid"]
        if launcher_pid == begin[0]["pid"]:
            result["process_relation"] = "direct"
        elif launcher_pid == begin[0]["parent_pid"]:
            result["process_relation"] = "redirected-child"
        if result["process_relation"] is not None:
            result["module_exit_status"] = "OK"
    return result


def event_result(status, **extra):
    result = dict(schema=EVENT_SCHEMA, status=status, events=[], timewindow=None)
    result.update(extra)
    return result


def windows_events(root, timestamp, runtime_pid):
    if os.name != "nt":
        return event_result("NOT_WINDOWS")
    executable = shutil.which("pwsh")
    helper = root / "tools" / "collect_c347_windows_events.ps1"
    if not executable or not helper.is_file():
        return event_result("UNAVAILABLE", reason="PowerShell 7 or event helper not available")
    try:
        args = [executable, "-NoProfile", "-NonInteractive", "-File", str(helper),
                "-LogTimestampUtc", timestamp, "-RuntimePid", str(runtime_pid)]
        completed = subprocess.run(args, capture_output=True, timeout=30, check=False)
        if completed.returncode != 0:
            return event_result("QUERY_FAILED", exit_code=completed.returncode,
                stderr=completed.stderr[:4096].decode("utf-8", errors="backslashreplace"))
        if len(completed.stdout) > 1 << 20:
            return event_result("QUERY_FAILED", reason="Event helper response exceeds 1 MiB")
        return strict_json(completed.stdout.decode("utf-8-sig"))
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError) as exc:
        return event_result("QUERY_FAILED", error=f"{type(exc).__name__}: {exc}"[:2048])


def inspect_events(root, timestamp, runtime_pid, event_reader):
    if not timestamp:
        return event_result("UNAVAILABLE", reason="Module log timestamp unavailable")
    try:
        result = (event_reader(timestamp, runtime_pid) if event_reader is not None
                  else windows_events(root, timestamp, runtime_pid))
        if (not isinstance(result, dict) or result.get("schema") != EVENT_SCHEMA
                or result.get("status") not in EVENT_STATUSES or not isinstance(result.get("events"), list)
                or "timewindow" not in result or len(json.dumps(result, allow_nan=False)) > 1 << 20):
            raise ValueError("Invalid or oversized event-helper response")
        return result
    except Exception as exc:
        return event_result("QUERY_FAILED", error=f"{type(exc).__name__}: {exc}"[:2048])


def collector_identity(root):
    result = {"collector_current_head": None, "git_status": "UNAVAILABLE", "sources": {}}
    try:
        process = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "HEAD"],
                                 capture_output=True, timeout=10, check=False)
        head = process.stdout.decode("ascii", errors="replace").strip()
        if process.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", head):
            result.update(collector_current_head=head, git_status="OK")
        else:
            result["git_status"] = "HEAD_UNAVAILABLE"
    except (OSError, subprocess.SubprocessError):
        result["git_status"] = "QUERY_FAILED"
    for name in ("collect_c347_preflight_failure.py", "collect_c347_windows_events.ps1"):
        item = snapshot(root / "tools" / name, 1 << 20)
        result["sources"]["tools/" + name] = {k: v for k, v in item.items() if k not in ("text", "raw_base64")}
    return result


def collect(root, run_folder, event_reader=None):
    root, folder = exact_folder(root, run_folder)
    files = {name: snapshot(folder / name, limit) for name, limit in FILES.items()}
    plan = inspect_plan(files["regression-plan.json"])
    records = process_records(files)
    begins = records["validation_begin"]
    records["validation_head_status"] = "NOT_PRESENT"
    if begins:
        valid = (len(begins) == 1 and begins[0].get("commit_sha") == plan["attempt_execution_head"]
                 and plan["status"] == "OK")
        records["validation_head_status"] = "MATCH" if valid else "MISMATCH"
    runtime_pid = records["module_begin"][0]["pid"] if records["module_identity_ok"] else 0
    events = inspect_events(root, files["module-231.log"].get("mtime_utc"), runtime_pid, event_reader)
    for name, first in files.items():
        final = snapshot(folder / name, FILES[name])
        same = all(first.get(key) == final.get(key) for key in ("status", "bytes", "sha256", "mtime_ns"))
        first["final_check"] = dict(status="UNCHANGED" if same else "CHANGED",
            observed_status=final["status"], bytes=final.get("bytes"), sha256=final.get("sha256"),
            mtime_utc=final.get("mtime_utc"))
    stable = all(files[name]["status"] == "OK" and files[name]["final_check"]["status"] == "UNCHANGED"
                 for name in REQUIRED)
    stable = stable and all((item["status"] in ("OK", "MISSING")
                            and item["final_check"]["status"] == "UNCHANGED")
                           for name, item in files.items() if name not in REQUIRED)
    complete = stable and plan["status"] == "OK" and records["module_identity_ok"]
    complete = complete and records["module_exit_status"] == "OK" and not records["parse_errors"]
    complete = complete and records["validation_head_status"] != "MISMATCH"
    required_log_capture_complete = bool(complete)
    complete = complete and events["status"] in ("OK", "NO_MATCHING_EVENTS")
    if plan["status"] == "OK":
        files["regression-plan.json"].pop("text", None)
        files["regression-plan.json"]["text_omitted"] = "Full inventory omitted; raw digest and module231 IDs retained"
    report = dict(schema=SCHEMA, experiment_id="C347", collection_status="COMPLETE" if complete else "PARTIAL",
        collection_complete=bool(complete), required_log_capture_complete=required_log_capture_complete,
        native_diagnosis_complete=False, created_utc=utc_time(datetime.now(timezone.utc).timestamp()),
        experiment_executed=False, publication_attempted=False, attempt_directory=str(folder),
        attempt_execution_head=plan["attempt_execution_head"], collector=collector_identity(root),
        plan=plan, process_records=records, windows_events=events, files=files,
        interpretation="Existing evidence capture only. No scientific result, repaired cause or retry authorization.")
    runs = root / "runs"
    info = runs.lstat()
    if linked(info) or not stat.S_ISDIR(info.st_mode) or runs.resolve(strict=True) != runs:
        raise ValueError("Capture output parent changed or is no longer an ordinary repository directory")
    output = runs / ("c347-preflight-capture-" + uuid.uuid4().hex)
    output.mkdir(mode=0o700)
    path = output / "report.json"
    data = (json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")
    with path.open("xb") as stream:
        stream.write(data)
    return path, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-folder", required=True, help="Exact existing C347 attempt; never selects latest")
    args = parser.parse_args(argv)
    path, report = collect(Path(__file__).resolve().parents[1], args.run_folder)
    print("collection_status = " + report["collection_status"])
    print("required_log_capture_complete = " + str(report["required_log_capture_complete"]))
    print("windows_event_status = " + report["windows_events"]["status"])
    print("experiment_executed = False")
    print("publication_attempted = False")
    print("report_path = " + str(path))
    print("report_sha256 = " + digest(path.read_bytes()))
    return 0 if report["collection_complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
