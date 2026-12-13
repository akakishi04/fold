"""Read-only runtime comparison for the failed C364 attempt.

This additive diagnostic never qualifies a runtime or executes science. It uses
the unchanged Q1 identity and installed-file collectors without read leases;
the result is a point-in-time comparison, including when it reports MATCH.
Only its exclusive diagnostic output directory is written.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verification_boundary as b

SOURCE_ANCHOR = "9d30523bd4a961d75aef0cf00d81e81a0f70af57"
FAILED_PUBLICATION = SOURCE_ANCHOR
FAILED_EXECUTION = "71ef4589757814b3bd99d5a7e6568faf05751459"
FAILED_LOG = "docs/experiment-run-logs/c364/latest.log"
FAILED_METADATA = "docs/experiment-run-logs/c364/latest.json"
FAILED_LOG_SHA = "9a04b9c69d45649001d1125f98493d48f93ad78407a5e5599320ffab192ab013"
FAILED_LOG_BYTES = 9352
CERTIFICATE_PATH = "runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json"
CERTIFICATE_SHA = "c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5"
RUN_PREFIX = "c364-runtime-diagnostic-"
RUNTIME_SCHEMA = "fold-verification-runtime-v1"
RUNTIME_SCOPE = "actual Python base/stdlib/venv packages, PowerShell installation, Git executable/bin runtime; OS build identity only"
REPORT_SCHEMA = "fold-c364-runtime-diagnostic-v1"
MAX_LOCAL_BYTES = 32 * 1024 * 1024
MAX_CONSOLE_BYTES = 8 * 1024 * 1024
MAX_CONSOLE_ROWS = 1000
MAX_RUNTIME_FILES = 100000


def emit(name, value):
    print(name + " = " + b.canonical_bytes(value).decode("utf-8").rstrip(), flush=True)


def diagnostic_guard(root, head):
    b.guard_tree(root, head)
    b.git(root, "merge-base", "--is-ancestor", SOURCE_ANCHOR, head)
    original = {name: oid for name, oid in b.tree_blobs(root, SOURCE_ANCHOR).items()
                if not b.mutable_control(name)}
    current = b.tree_blobs(root, head)
    b.require(all(current.get(name) == oid for name, oid in original.items()),
              "failed-publication noncontrol source changed")
    b.reject_untracked_code(root, current)
    handoff = (Path(root) / "docs/experiment-ledger-and-handoff.md").read_text(encoding="utf-8")
    sections = re.findall(r"(?ms)^## Formal state\s+(.*?)(?=^## |\Z)", handoff)
    b.require(len(sections) == 1, "unique Formal state required for runtime diagnostic")
    section = sections[0]
    mode = re.findall(r"(?m)^c364_recovery_mode\s*=\s*(\S+)\s*$", section)
    review = re.findall(r"(?m)^c364_runtime_diagnostic_review\s*=\s*(\S+)\s*$", section)
    reviewed = re.findall(r"(?m)^c364_runtime_diagnostic_reviewed_source_head\s*=\s*([0-9a-f]{40})\s*$", section)
    b.require(mode == ["RUNTIME_DIFF_DIAGNOSTIC"] and review == ["PASS"] and len(reviewed) == 1,
              "unique reviewed C364 runtime diagnostic mode required")
    b.review_bridge(root, head, reviewed[0])
    return reviewed[0]


def basic_native_guard(root):
    """Do not require the runtime equality which this diagnostic must investigate."""
    b.require(os.name == "nt" and sys.platform == "win32", "native Windows diagnostic required")
    b.require(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.pycache_prefix
              and not Path(sys.pycache_prefix).exists(), "isolated native interpreter with fresh unused bytecode prefix")
    b.require(Path(sys.executable).resolve() == (Path(root) / ".venv-py31315/Scripts/python.exe").resolve(),
              "registered project interpreter path required")


def accepted_certificate(root):
    path = b.regular_path(root, CERTIFICATE_PATH)
    b.require(path.stat().st_size <= b.MAX_CERTIFICATE_BYTES and b.sha256_file(path) == CERTIFICATE_SHA,
              "exact accepted Q1 certificate bytes required")
    value = b.validate_certificate(b.read_json(path))
    b.require(value["status"] == "QUALIFIED", "accepted Q1 certificate status")
    return value


def failed_publication(root):
    """Read the immutable publication object, even after latest.* is replaced."""
    payload = {}
    for name in (FAILED_LOG, FAILED_METADATA):
        payload[name] = subprocess.check_output(
            ["git", "-C", str(root), "show", FAILED_PUBLICATION + ":" + name])
    native = payload[FAILED_LOG].replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    b.require(len(native) == FAILED_LOG_BYTES and hashlib.sha256(native).hexdigest() == FAILED_LOG_SHA,
              "exact failed C364 native log identity")
    meta = b.strict_loads(payload[FAILED_METADATA].decode("utf-8"))
    b.require(type(meta) is dict and meta.get("schema") == "fold-experiment-run-log-v1"
              and meta.get("experiment_id") == "C364" and meta.get("execution_head") == FAILED_EXECUTION
              and type(meta.get("log_bytes")) is int and meta["log_bytes"] == FAILED_LOG_BYTES
              and meta.get("log_sha256") == FAILED_LOG_SHA, "exact failed C364 publication metadata")
    lines = native.decode("utf-8").splitlines()
    statuses = [b.strict_loads(line.split(" = ", 1)[1]) for line in lines
                if line.startswith("run_execution_valid = ")]
    b.require(statuses == [False] and "ValueError: qualified runtime changed" in lines
              and not any(line.startswith(("c364_context = ", "c364_phase = ",
                                           "c364_execution_summary_record = ")) for line in lines),
              "failed runtime gate before current tests or science")
    return dict(publication_head=FAILED_PUBLICATION, execution_head=FAILED_EXECUTION,
                log_path=FAILED_LOG, metadata_path=FAILED_METADATA,
                native_log_sha256=FAILED_LOG_SHA, native_log_bytes=FAILED_LOG_BYTES,
                scientific_result="NOT_JUDGED", failure="qualified runtime changed")


def folder_contract(root, folder):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    b.require(folder.parent == root / "runs"
              and re.fullmatch(RUN_PREFIX + r"[0-9a-f]{32}", folder.name), "exclusive diagnostic folder name")
    for path in (root / "runs", folder):
        b.require(not path.is_symlink() and not (hasattr(path, "is_junction") and path.is_junction()),
                  "linked diagnostic output path forbidden")
    return folder


def reservation_record(root, folder, head, reviewed):
    return dict(schema="fold-c364-runtime-diagnostic-reservation-v1", invocation_head=head,
                reviewed_source_head=reviewed, source_anchor=SOURCE_ANCHOR,
                failed_execution_head=FAILED_EXECUTION, failed_publication_head=FAILED_PUBLICATION,
                certificate_path=CERTIFICATE_PATH, certificate_sha256=CERTIFICATE_SHA,
                folder=folder.relative_to(Path(root).resolve()).as_posix(), diagnostic_only=True,
                scientific_executed=False, runtime_modified=False, q1_modified=False)


def preflight(root, folder, head):
    root, folder = Path(root).resolve(), folder_contract(root, folder)
    reviewed = diagnostic_guard(root, head)
    basic_native_guard(root)
    accepted_certificate(root)
    failed_publication(root)
    b.require(not folder.exists(), "diagnostic output already exists; no automatic overwrite")
    folder.mkdir(parents=True, exist_ok=False)
    record = reservation_record(root, folder, head, reviewed)
    b.write_new_json(folder / "reserved.json", record)
    return record


def _error(stage, error):
    message = str(error)
    return dict(stage=stage, exception=type(error).__name__, message=message[:4096],
                message_truncated=len(message) > 4096)


def basic_observations():
    versions = {}
    for name in ("numpy", "torch"):
        try:
            versions[name] = importlib.metadata.version(name)
        except Exception as error:
            versions[name] = dict(error=_error("package-version:" + name, error))
    return dict(python=sys.version, executable=str(Path(sys.executable).resolve()),
                base_prefix=str(Path(sys.base_prefix).resolve()), prefix=str(Path(sys.prefix).resolve()),
                platform=sys.platform, os_name=os.name, isolated=sys.flags.isolated,
                write_bytecode=not sys.dont_write_bytecode, package_versions=versions,
                path_sha256=hashlib.sha256(os.environ.get("PATH", "").encode("utf-8")).hexdigest(),
                powershell_selector=os.environ.get("FOLD_TEST_PWSH"))


class HashProgress:
    """Raw SHA256 reads for the frozen inventory; no cache, leases, or filtering."""

    def __init__(self, callback=emit, clock=time.monotonic):
        self.callback, self.clock = callback, clock
        self.started = clock()
        self.next_progress = self.started
        self.calls = self.completed = self.bytes = 0
        self.partial = {}

    def stats(self):
        return dict(hash_calls=self.calls, completed_reads=self.completed, bytes_hashed=self.bytes,
                    elapsed_seconds=round(self.clock() - self.started, 6),
                    native_read_leases=False, hash_cache_reused=False)

    def progress(self, force=False):
        now = self.clock()
        if force or now >= self.next_progress:
            self.callback("c364_runtime_hash_progress", self.stats())
            self.next_progress = now + 10

    def sha(self, path):
        self.calls += 1
        b.require(self.calls <= MAX_RUNTIME_FILES, "bounded diagnostic file hash calls")
        digest, count = hashlib.sha256(), 0
        with Path(path).open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
                count += len(block)
                self.bytes += len(block)
                self.progress()
        result = digest.hexdigest()
        row = dict(bytes=count, sha256=result)
        name = str(Path(path).resolve())
        b.require(name not in self.partial or self.partial[name] == row,
                  "runtime path changed between diagnostic reads: " + name)
        self.partial[name] = row
        self.completed += 1
        self.progress()
        return result


def collect_runtime():
    """Keep an inventory result even if the strict native identity collector fails.

    These are exactly the component calls, ordering, schema, and scope of the
    frozen runtime_fingerprint. An identity exception is retained as an error;
    it is never replaced by a successful synthetic identity.
    """
    started = time.monotonic()
    progress = HashProgress()
    runtime = dict(schema=RUNTIME_SCHEMA, identity=None, inventory=None, scope=RUNTIME_SCOPE)
    errors = []
    for component, collector in (("identity", b.native_runtime_identity),
                                 ("inventory", lambda: b.runtime_file_inventory(progress.sha))):
        try:
            runtime[component] = collector()
        except Exception as error:
            errors.append(_error(component, error))
            emit("c364_runtime_collection_error", errors[-1])
    progress.progress(force=True)
    return dict(schema="fold-c364-observed-runtime-v1", runtime=runtime, errors=errors,
                basic_observations=basic_observations(), hashing=progress.stats(),
                partial_file_observations=progress.partial if runtime["inventory"] is None else {},
                collection_seconds=time.monotonic() - started,
                observation_scope="point-in-time; no held read leases; not qualification")


def _pointer(path, item):
    return path + "/" + str(item).replace("~", "~0").replace("/", "~1")


def field_differences(expected, observed, path=""):
    """Type-aware differences, including absent keys and ordered list entries."""
    rows = []
    if type(expected) is dict and type(observed) is dict:
        for key in sorted(set(expected) | set(observed)):
            child = _pointer(path, key)
            if key not in expected or key not in observed:
                rows.append(dict(path=child, change="added" if key not in expected else "removed",
                    expected_present=key in expected, observed_present=key in observed,
                    expected=expected.get(key), observed=observed.get(key)))
            else:
                rows.extend(field_differences(expected[key], observed[key], child))
    elif type(expected) is list and type(observed) is list:
        for index in range(max(len(expected), len(observed))):
            child = _pointer(path, index)
            if index >= len(expected) or index >= len(observed):
                rows.append(dict(path=child, change="added" if index >= len(expected) else "removed",
                    expected_present=index < len(expected), observed_present=index < len(observed),
                    expected=expected[index] if index < len(expected) else None,
                    observed=observed[index] if index < len(observed) else None))
            else:
                rows.extend(field_differences(expected[index], observed[index], child))
    elif type(expected) is not type(observed) or expected != observed:
        rows.append(dict(path=path or "/", change="changed", expected_present=True,
                         observed_present=True, expected=expected, observed=observed))
    return rows


def inventory_summary(inventory):
    b.require(type(inventory) is dict and type(inventory.get("files")) is dict,
              "complete inventory file mapping required")
    files = inventory["files"]
    b.require(0 < len(files) <= MAX_RUNTIME_FILES, "bounded nonempty runtime inventory")
    roots = {}
    for name, row in files.items():
        b.require(type(name) is str and name and type(row) is list and len(row) == 2
                  and type(row[0]) is int and row[0] >= 0 and type(row[1]) is str
                  and b.HEX64.fullmatch(row[1]), "exact runtime size and SHA256 descriptor")
        label = name.split("/", 1)[0]
        total = roots.setdefault(label, dict(files=0, bytes=0))
        total["files"] += 1
        total["bytes"] += row[0]
    calculated = b.digest(files)
    return dict(file_count=len(files), payload_bytes=sum(row[0] for row in files.values()),
                per_root=dict(sorted(roots.items())), reported_files_sha256=inventory.get("files_sha256"),
                calculated_files_sha256=calculated, seal_matches=inventory.get("files_sha256") == calculated)


def runtime_differences(expected, observed, collection_errors=()):
    """Compare all fingerprint components without reducing the Q1 boundary."""
    errors = [dict(row) for row in collection_errors]
    fields, unavailable = [], []
    expected_inventory = inventory_summary(expected["inventory"])
    b.require(expected_inventory["seal_matches"], "accepted expected inventory seal")
    metadata = lambda value: {key: item for key, item in value.items() if key not in ("identity", "inventory")}
    fields.extend(field_differences(metadata(expected), metadata(observed)))
    if observed.get("identity") is None:
        unavailable.append("identity")
        if not any(row["stage"] == "identity" for row in errors):
            errors.append(_error("identity", ValueError("identity observation is unavailable")))
    else:
        fields.extend(field_differences(expected["identity"], observed["identity"], "/identity"))
    files = dict(added=[], removed=[], changed=[], comparison_complete=False)
    observed_inventory = None
    if observed.get("inventory") is None:
        unavailable.append("inventory")
        if not any(row["stage"] == "inventory" for row in errors):
            errors.append(_error("inventory", ValueError("inventory observation is unavailable")))
    else:
        try:
            observed_inventory = inventory_summary(observed["inventory"])
            if not observed_inventory["seal_matches"]:
                errors.append(_error("inventory-seal", ValueError("observed inventory seal differs from its file mapping")))
            before, after = expected["inventory"]["files"], observed["inventory"]["files"]
            fields.extend(field_differences(
                {key: value for key, value in expected["inventory"].items() if key != "files"},
                {key: value for key, value in observed["inventory"].items() if key != "files"}, "/inventory"))
            descriptor = lambda row: dict(bytes=row[0], sha256=row[1])
            for name in sorted(set(before) | set(after)):
                if name not in before:
                    files["added"].append(dict(path=name, expected=None, observed=descriptor(after[name])))
                elif name not in after:
                    files["removed"].append(dict(path=name, expected=descriptor(before[name]), observed=None))
                elif before[name] != after[name]:
                    files["changed"].append(dict(path=name, expected=descriptor(before[name]), observed=descriptor(after[name]),
                        changed_fields=[key for index, key in enumerate(("bytes", "sha256")) if before[name][index] != after[name][index]]))
            files["comparison_complete"] = True
        except (ValueError, KeyError, TypeError) as error:
            unavailable.append("inventory-files")
            errors.append(_error("inventory-shape", error))
    counts = dict(field_differences=len(fields), added_files=len(files["added"]),
                  removed_files=len(files["removed"]), changed_files=len(files["changed"]))
    status = "COLLECTION_ERROR" if errors else ("MISMATCH" if any(counts.values()) else "MATCH")
    component_digests = {}
    for name in ("identity", "inventory"):
        component_digests[name] = dict(expected_sha256=b.digest(expected[name]),
            observed_sha256=b.digest(observed[name]) if observed.get(name) is not None else None)
    return dict(status=status, diagnostic_execution_valid=not errors, diagnostic_only=True,
                scientific_result="NOT_JUDGED", scientific_executed=False, current_tests_executed=0,
                qualification_granted=False, q1_modified=False, runtime_modified=False,
                expected_runtime_sha256=b.digest(expected),
                observed_runtime_sha256=b.digest(observed) if not errors else None,
                observed_partial_runtime_sha256=b.digest(observed), component_digests=component_digests,
                expected_inventory=expected_inventory, observed_inventory=observed_inventory,
                expected_runtime_metadata={key: value for key, value in expected["inventory"].items() if key != "files"},
                observed_runtime_metadata={key: value for key, value in observed["inventory"].items() if key != "files"}
                    if type(observed.get("inventory")) is dict else None,
                difference_counts=counts, field_differences=fields, file_differences=files,
                unavailable_components=unavailable, collection_errors=errors,
                observation_scope="point-in-time; no held read leases; MATCH does not qualify or authorize science")


def console_record(report, max_rows=MAX_CONSOLE_ROWS, max_bytes=MAX_CONSOLE_BYTES):
    b.require(type(max_rows) is int and max_rows >= 0 and type(max_bytes) is int and max_bytes > 0,
              "bounded console limits")
    excluded = {"field_differences", "file_differences"}
    result = {key: value for key, value in report.items() if key not in excluded}
    candidates = [dict(category="field", **row) for row in report["field_differences"]]
    for name in ("added", "removed", "changed"):
        candidates.extend(dict(category=name + "-file", **row) for row in report["file_differences"][name])
    result.update(detail_rows=[], detail_rows_total=len(candidates), detail_rows_emitted=0,
                  details_truncated=bool(candidates), detail_row_limit=max_rows,
                  file_comparison_complete=report["file_differences"]["comparison_complete"])
    prefix_bytes = len(b"c364_runtime_diagnostic_record = ")
    b.require(len(b.canonical_bytes(result)) + prefix_bytes <= max_bytes, "bounded diagnostic console summary")
    for row in candidates[:max_rows]:
        result["detail_rows"].append(row)
        result["detail_rows_emitted"] = len(result["detail_rows"])
        result["details_truncated"] = result["detail_rows_emitted"] != len(candidates)
        if len(b.canonical_bytes(result)) + prefix_bytes > max_bytes:
            result["detail_rows"].pop()
            result["detail_rows_emitted"] = len(result["detail_rows"])
            result["details_truncated"] = True
            break
    return result


def run(root, folder, head):
    root, folder = Path(root).resolve(), folder_contract(root, folder)
    reviewed = diagnostic_guard(root, head)
    basic_native_guard(root)
    certificate = accepted_certificate(root)
    failure = failed_publication(root)
    b.require(folder.is_dir() and {path.name for path in folder.iterdir()} <= {"reserved.json", "execution.log"},
              "fresh reserved diagnostic folder required; no automatic rerun")
    reserved = b.read_json(b.regular_path(folder, "reserved.json"))
    b.require(reserved == reservation_record(root, folder, head, reviewed), "diagnostic reservation binding")
    if (folder / "execution.log").exists():
        b.regular_path(folder, "execution.log")
    b.write_new_json(folder / "diagnostic-started.json", dict(invocation_head=head, pid=os.getpid(), diagnostic_only=True))
    emit("c364_runtime_diagnostic_started", dict(invocation_head=head, diagnostic_only=True,
        scientific_executed=False, runtime_modified=False, q1_modified=False, qualification_granted=False))
    observed = collect_runtime()
    result = runtime_differences(certificate["runtime"], observed["runtime"], observed["errors"])
    report = dict(schema=REPORT_SCHEMA, invocation_head=head, reviewed_source_head=reviewed,
                  source_anchor=SOURCE_ANCHOR, failed_attempt=failure,
                  certificate_path=CERTIFICATE_PATH, certificate_sha256=CERTIFICATE_SHA,
                  collector="unchanged verification_boundary.native_runtime_identity + runtime_file_inventory",
                  collection_seconds=observed["collection_seconds"], hashing=observed["hashing"],
                  basic_observations=observed["basic_observations"], **result)
    diagnostic_guard(root, head)
    b.require(b.sha256_file(b.regular_path(root, CERTIFICATE_PATH)) == CERTIFICATE_SHA,
              "accepted Q1 certificate changed during diagnostic")
    observed_bytes = b.canonical_bytes(observed)
    report["observed_file"] = dict(path="observed-runtime.json", bytes=len(observed_bytes),
                                   sha256=hashlib.sha256(observed_bytes).hexdigest())
    report_bytes = b.canonical_bytes(report)
    b.require(len(observed_bytes) + len(report_bytes) <= MAX_LOCAL_BYTES, "combined diagnostic JSON byte cap exceeded")
    for name, raw in (("observed-runtime.json", observed_bytes), ("report.json", report_bytes)):
        with (folder / name).open("xb") as stream:
            b.require(stream.write(raw) == len(raw), "complete diagnostic output write")
            stream.flush()
            os.fsync(stream.fileno())
    console = console_record(dict(report, report_file=dict(path="report.json", bytes=len(report_bytes),
                                                          sha256=hashlib.sha256(report_bytes).hexdigest())))
    b.require(len(b.canonical_bytes(console)) + len(b"c364_runtime_diagnostic_record = ") <= MAX_CONSOLE_BYTES,
              "bounded final diagnostic console record")
    emit("c364_runtime_diagnostic_record", console)
    emit("diagnostic_execution_valid", report["diagnostic_execution_valid"])
    emit("scientific_result", "NOT_JUDGED")
    emit("scientific_executed", False)
    return report


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="strict")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--mode", choices=("preflight", "run"), required=True)
    args = parser.parse_args(argv)
    b.require(b.HEX40.fullmatch(args.expected_head), "exact diagnostic invocation HEAD")
    if args.mode == "preflight":
        record = preflight(args.root, args.folder, args.expected_head)
        emit("c364_runtime_diagnostic_preflight", dict(status="PASS", reservation=record))
        return 0
    try:
        report = run(args.root, args.folder, args.expected_head)
    except BaseException:
        traceback.print_exc()
        emit("diagnostic_execution_valid", False)
        emit("scientific_result", "NOT_JUDGED")
        emit("scientific_executed", False)
        raise
    return 2 if report["status"] == "COLLECTION_ERROR" else 0


if __name__ == "__main__":
    raise SystemExit(main())
