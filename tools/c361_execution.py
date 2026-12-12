"""One reviewed C361 frozen precision/runtime attempt; no training or automatic retry.

Current software checks, a fresh GPU prerequisite, 36 isolated measurements,
saved-only verification and publication are one reviewed invocation.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import traceback
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verification_baseline as shared
import verification_boundary as b
from tools import c361_runtime as runtime

EXPERIMENT_ID = "C361-v5f-frozen-precision-runtime"
STAGE = "V5-F-FROZEN-PRECISION-RUNTIME"
REVISION = "C361-R2"  # Execution repair; the scientific specification remains C361-R0.
SOURCE_ANCHOR = "d8ca896d19c26f0d2f99e654ae1820ab8ab8a93a"
REGISTRATION_PATH = "docs/c361-r2-execution-registration.json"
REGISTRATION_SHA = "1bd5a9452660a7be2eef4c25bfd8dda0b7532d0a9176c064ab8671993092d921"
RUN_PREFIX = "c361-frozen-precision-runtime-r2-"
ATTEMPT_DIRECTORY = "runs/c361-r2-attempts"
R0_HEAD = "2da8e70326fab601067cd9a29102fe0db383b13b"
R0_PUBLICATION = "c5b8f9ea0fa8ec009f01af8591be73f56c5a71db"
R0_LOG_PATH = "docs/experiment-run-logs/c361/latest.log"
R0_METADATA_PATH = "docs/experiment-run-logs/c361/latest.json"
R0_LOG_BLOB = "df10557feb28c2e2b23efbc4ed3f179a1841802a"
R0_METADATA_BLOB = "94bdbd91db52bc739590190b69c1b12b136751be"
R0_LOG_SHA = "1ef2de5fea63655bdfd099e6a55e0cbe065d76b5c0a7d93b3e40e844fda18cf3"
R0_LOG_BYTES = 53982
R0_CONTEXT_SHA = "88074497788da798275547a183ba77a3eb5affdb7080cf1ffbb4f43182849e86"
R0_ATTEMPT_DIRECTORY = "runs/c361-attempts"
R0_RUN_PREFIX = "c361-frozen-precision-runtime-"
R0_CHANGED_SOURCE = frozenset({"fold_lm/v05/c361_precision_adapter.py", "tools/c361_execution.py",
                               "tools/invoke_c361.ps1", "tests_lm/test_v05_c361_execution.py",
                               "tests_lm/test_v05_c361_precision_adapter.py"})
R1_HEAD = "bcd9dfb94758a8e244bdb08db24f6ac28166733e"
R1_PUBLICATION = "3d6e0758b52e2c90dcaa16ffd04367ce0615dca4"
R1_LOG_PATH = "docs/experiment-run-logs/c361/latest.log"
R1_METADATA_PATH = "docs/experiment-run-logs/c361/latest.json"
R1_LOG_BLOB = "89aea5b488fa5285c5975b489f9554c7f95c931e"
R1_METADATA_BLOB = "7c89c80a814aa651b60508756eb24c28933deeae"
R1_LOG_SHA = "2fab7f07399b194fa5ffa1c6bea781d57304a4dea6098ad2858579216471d1c0"
R1_LOG_BYTES = 15634
R1_CONTEXT_SHA = "a288b646adebea751d468e3d385ce1ce6ed41aa6c6684d31d30b1822db47a8c5"
R1_ATTEMPT_DIRECTORY = "runs/c361-r1-attempts"
R1_RUN_PREFIX = "c361-frozen-precision-runtime-r1-"
R1_CHANGED_SOURCE = R0_CHANGED_SOURCE | {"tests_lm/test_v05_c361_execution_recovery.py"}
INVALID_PREDECESSOR = R1_PUBLICATION
CERTIFICATE_PATH = "runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json"
CERTIFICATE_SHA = "c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5"
PARENT_FOLDER = "runs/c360-causal-byte-core-comparison-82cbf729ed194a38b4ae467d5e647aec/science"
PREPARED_DIRECTORY = "data/c360-wikitext-byte-v1"
MAX_SUMMARY_BYTES = 2 * 1024 * 1024
MODES = ("reserve", "run", "module", "probe", "job", "verify")


def emit(name, value):
    print(name + " = " + b.canonical_bytes(value).decode("utf-8").rstrip(), flush=True)


def evidence_api():
    return importlib.import_module("fold_lm.v05_benchmarks.c361_precision_evidence")


def registration():
    value = b.read_json(Path(__file__).resolve().parents[1] / REGISTRATION_PATH)
    b.require(b.digest(value) == REGISTRATION_SHA, "C361 registration digest")
    b.require(value["experiment_id"] == EXPERIMENT_ID and value["revision"] == REVISION
              and value["science"] == evidence_api().specification(), "C361 specification differs")
    return value


def preserve_source(root, head):
    old = {p: oid for p, oid in b.tree_blobs(root, SOURCE_ANCHOR).items() if not b.mutable_control(p)}
    current = b.tree_blobs(root, head)
    b.git(root, "merge-base", "--is-ancestor", SOURCE_ANCHOR, head)
    b.require(all(current.get(p) == oid for p, oid in old.items()), "accepted/prepared source changed")
    r0 = {p: oid for p, oid in b.tree_blobs(root, R0_HEAD).items()
          if not b.mutable_control(p) and p not in R0_CHANGED_SOURCE}
    b.require(all(current.get(p) == oid for p, oid in r0.items()), "R0 science/registration/reference source changed")
    r1 = {p: oid for p, oid in b.tree_blobs(root, R1_HEAD).items()
          if not b.mutable_control(p) and p not in R1_CHANGED_SOURCE}
    b.git(root, "merge-base", "--is-ancestor", R1_HEAD, head)
    b.require(all(current.get(p) == oid for p, oid in r1.items()), "R1 science/registration/regression source changed")


def active_guard(root, head):
    registration()
    b.guard_tree(root, head)
    preserve_source(root, head)
    text = (Path(root) / "docs/experiment-ledger-and-handoff.md").read_text(encoding="utf-8")
    sections = re.findall(r"(?ms)^## Formal state\s+(.*?)(?=^## |\Z)", text)
    b.require(len(sections) == 1, "unique Formal state")
    active = re.findall(r"\bC(\d{3}) ACTIVE\b(?: / ([A-Z ]+))?", sections[0])
    b.require([(n, s.strip()) for n, s in active] == [("361", "INVALID ATTEMPT RECOVERY")],
              "C361 uniquely ACTIVE / INVALID ATTEMPT RECOVERY required")
    revisions = re.findall(r"(?m)^c361_execution_revision = (\S+)\s*$", sections[0])
    b.require(revisions == [REVISION], "reviewed C361 R2 recovery required")
    reviews = re.findall(r"(?m)^c361_post_authoring_review = (\S+)\s*$", sections[0])
    heads = re.findall(r"(?m)^c361_reviewed_source_head = ([0-9a-f]{40})\s*$", sections[0])
    b.require(reviews == ["PASS"] and len(heads) == 1, "C361 independent source review required")
    b.review_bridge(root, head, heads[0])
    return heads[0]


def accepted_parent(root, head):
    reg = registration()["parent"]
    tree = b.tree_blobs(root, head)
    payload = {}
    for name, oid in reg["publication_blobs"].items():
        b.require(tree.get(name) == oid, "accepted C360 publication changed")
        payload[name] = b.verify_source_bytes(b.regular_path(root, name), oid)
    log = payload["docs/experiment-run-logs/c360/latest.log"]
    lines = log.decode("utf-8").splitlines()
    def one(key):
        values = [b.strict_loads(line[len(key) + 3:]) for line in lines if line.startswith(key + " = ")]
        b.require(len(values) == 1, "unique accepted C360 record: " + key)
        return values[0]
    receipt, summary = one("c360_science_receipt_record"), one("c360_execution_summary_record")
    b.require(b.digest(receipt) == reg["receipt_sha256"] and b.digest(summary) == reg["summary_sha256"]
              and receipt["invocation_head"] == summary["commit_sha"] == reg["execution_head"]
              and summary["status"] == "FAIL" and summary["scientific_execution_valid"] is True
              and one("run_execution_valid") is True, "C360 accepted valid-negative identity")
    meta = b.strict_loads(payload["docs/experiment-run-logs/c360/latest.json"].decode("utf-8"))
    native = log.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    b.require(meta["execution_head"] == reg["execution_head"] and meta["experiment_id"] == "C360"
              and meta["log_bytes"] == len(native) and meta["log_sha256"] == hashlib.sha256(native).hexdigest(),
              "C360 public native log binding")
    registered = registration()["direct_inputs"]
    by_name = {row["path"]: row for row in receipt["outputs"]}
    for row in registered:
        if row["path"].startswith(PARENT_FOLDER + "/"):
            actual = by_name[row["path"][len(PARENT_FOLDER) + 1:]]
        else:
            actual = next(x for x in summary["direct_inputs"] if x["path"] == row["path"])
        b.require(actual["bytes"] == row["bytes"] and actual["sha256"] == row["sha256"], "parent input descriptor")
    return dict(execution_head=reg["execution_head"], receipt_sha256=reg["receipt_sha256"],
                summary_sha256=reg["summary_sha256"], scientific_status="ACCEPTED VALID NEGATIVE", reexecuted=False)


def consumer_pins(root, head):
    reg, tree = registration(), b.tree_blobs(root, head)
    names = sorted(set(reg["allowed_additions"]) | set(b.NON_BASELINE_CONSUMER_FILES))
    return {p: tree[p] for p in names}


def direct_inputs(root, hash_file=b.sha256_file):
    return b.verify_direct_inputs(root, registration()["direct_inputs"], hash_file)


def invalid_publication(root, head, hash_file=b.sha256_file):
    """Authenticate the specific failed R0; it is never a numerical result."""
    b.git(root, "merge-base", "--is-ancestor", R0_PUBLICATION, head)
    tree, records = b.tree_blobs(root, head), {}
    for name, oid in ((R0_LOG_PATH, R0_LOG_BLOB), (R0_METADATA_PATH, R0_METADATA_BLOB)):
        b.require(tree.get(name) == oid, "R0 publication blob changed")
        path = b.regular_path(root, name)
        observed = hash_file(path)
        raw = b.verify_source_bytes(path, oid)
        b.require(hashlib.sha256(raw).hexdigest() == observed, "R0 publication changed while reading")
        records[name] = raw
    return _r0_publication_identity(records)


def _r0_publication_identity(records):
    native = records[R0_LOG_PATH].replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    meta = b.strict_loads(records[R0_METADATA_PATH].decode("utf-8"))
    b.require(meta == dict(schema="fold-experiment-run-log-v1", experiment_id="C361",
                           execution_head=R0_HEAD, log_sha256=R0_LOG_SHA, log_bytes=R0_LOG_BYTES)
              and len(native) == R0_LOG_BYTES and hashlib.sha256(native).hexdigest() == R0_LOG_SHA
              and native.splitlines().count(b"run_execution_valid = false") == 1
              and b"AttributeError: module 'torch.backends.cudnn.rnn' has no attribute 'fp32_precision'"
                  in native.splitlines(), "exact R0 invalid publication identity")
    return dict(execution_head=R0_HEAD, publication_head=R0_PUBLICATION,
                execution_log_sha256=R0_LOG_SHA, execution_log_bytes=R0_LOG_BYTES,
                context_sha256=R0_CONTEXT_SHA, status="INVALID ATTEMPT", scientific_status="NOT JUDGED")


def historical_invalid_publication(root, head):
    """Authenticate immutable R0 Git objects after latest has advanced to R1.

    Every returned byte is authenticated by its registered Git blob plus the
    native log SHA256. The native counterparts are separately held by leases.
    """
    b.git(root, "merge-base", "--is-ancestor", R0_PUBLICATION, head)
    tree, records = b.tree_blobs(root, R0_PUBLICATION), {}
    for name, oid in ((R0_LOG_PATH, R0_LOG_BLOB), (R0_METADATA_PATH, R0_METADATA_BLOB)):
        b.require(tree.get(name) == oid, "immutable R0 publication blob changed")
        raw = subprocess.check_output(["git", "-C", str(root), "show", R0_PUBLICATION + ":" + name])
        b.require(b.git_blob(raw) == oid, "immutable R0 Git bytes changed")
        records[name] = raw
    return _r0_publication_identity(records)


def retained_invalid_attempt(root, head, hash_file=b.sha256_file, *, publication=None):
    """Bind retained R0 files to its independently authenticated publication."""
    root = Path(root).resolve()
    if publication is None:
        publication = invalid_publication(root, head, hash_file)
    b.require(publication == dict(execution_head=R0_HEAD, publication_head=R0_PUBLICATION,
        execution_log_sha256=R0_LOG_SHA, execution_log_bytes=R0_LOG_BYTES,
        context_sha256=R0_CONTEXT_SHA, status="INVALID ATTEMPT", scientific_status="NOT JUDGED"),
        "authenticated R0 publication identity required")
    name = R0_HEAD + ".json"
    marker = b.regular_path(root, R0_ATTEMPT_DIRECTORY + "/" + name)
    b.require([p.name for p in marker.parent.iterdir()] == [name], "unexpected R0 attempt inventory")
    marker_hash = hash_file(marker)
    record = b.read_json(marker)
    relative = b.safe_relative(record["folder"])
    folder = root / relative
    b.require(folder.parent == root / "runs" and re.fullmatch(R0_RUN_PREFIX + r"[0-9a-f]{32}", folder.name),
              "retained R0 folder identity")
    expected = dict(schema="fold-c361-attempt-v1", invocation_head=R0_HEAD, experiment_id=EXPERIMENT_ID,
                    folder=relative, automatic_retry=False)
    b.require(record == expected and marker_hash == b.digest(expected), "retained R0 marker binding")
    log = b.regular_path(root, relative + "/execution.log")
    context = b.regular_path(root, relative + "/context.json")
    b.require(log.stat().st_size == R0_LOG_BYTES and hash_file(log) == R0_LOG_SHA,
              "retained R0 execution log changed")
    b.require(hash_file(context) == R0_CONTEXT_SHA, "retained R0 context changed")
    forbidden = (folder / "science", folder / "summary.json")
    b.require(not any(path.exists() or path.is_symlink()
                      or (hasattr(path, "is_junction") and path.is_junction()) for path in forbidden)
              and not list(folder.glob("job-*")), "R0 must have stopped before learned-model measurement")
    return dict(publication=publication,
                marker=b.descriptor(root, marker, "retained-invalid-r0-marker", hash_file),
                log=b.descriptor(root, log, "retained-invalid-r0-log", hash_file),
                context=b.descriptor(root, context, "retained-invalid-r0-context", hash_file))


def invalid_r1_publication(root, head, hash_file=b.sha256_file):
    """Authenticate all four CPU-isolation failures; no success is inferred."""
    b.git(root, "merge-base", "--is-ancestor", R1_PUBLICATION, head)
    tree, records = b.tree_blobs(root, head), {}
    for name, oid in ((R1_LOG_PATH, R1_LOG_BLOB), (R1_METADATA_PATH, R1_METADATA_BLOB)):
        b.require(tree.get(name) == oid, "R1 publication blob changed")
        path = b.regular_path(root, name)
        observed = hash_file(path)
        raw = b.verify_source_bytes(path, oid)
        b.require(hashlib.sha256(raw).hexdigest() == observed, "R1 publication changed while reading")
        records[name] = raw
    native = records[R1_LOG_PATH].replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    meta = b.strict_loads(records[R1_METADATA_PATH].decode("utf-8"))
    lines = native.decode("utf-8").splitlines()
    def one(key):
        values = [b.strict_loads(line[len(key) + 3:]) for line in lines if line.startswith(key + " = ")]
        b.require(len(values) == 1, "unique R1 failure record: " + key)
        return values[0]
    b.require(meta == dict(schema="fold-experiment-run-log-v1", experiment_id="C361",
                           execution_head=R1_HEAD, log_sha256=R1_LOG_SHA, log_bytes=R1_LOG_BYTES)
              and len(native) == R1_LOG_BYTES and hashlib.sha256(native).hexdigest() == R1_LOG_SHA
              and lines.count("run_execution_valid = false") == 1
              and lines.count("    assert not torch.cuda.is_initialized()") == 4
              and "FAILED (failures=4)" in lines, "exact R1 invalid publication identity")
    group = b.read_json(Path(root) / "docs/c361-r1-execution-registration.json")["tests"][0]
    failed_ids = re.findall(r"(?m)^FAIL: \w+ \(([^\r\n()]+)\)$", "\n".join(lines))
    b.require(failed_ids == group["test_ids"] and len(failed_ids) == 4,
              "exact R1 failed test IDs")
    b.require(one("c361_phase") == dict(phase="current-tests", module=group["module"], count=4)
              and one("c361_context")["sha256"] == R1_CONTEXT_SHA
              and one("c361_process_exit")["phase"] == "module-00.log"
              and one("c361_process_exit")["exit_code"] == 1
              and not any(line.startswith(("c361_execution_summary_record = ", "scientific_status = "))
                          for line in lines), "R1 stopped at its first current-test module")
    return dict(publication=dict(execution_head=R1_HEAD, publication_head=R1_PUBLICATION,
                execution_log_sha256=R1_LOG_SHA, execution_log_bytes=R1_LOG_BYTES,
                context_sha256=R1_CONTEXT_SHA, status="INVALID ATTEMPT", scientific_status="NOT JUDGED"),
                retained_r0=one("c361_r1_recovery"))


def retained_recovery_attempts(root, head, hash_file=b.sha256_file):
    """Preserve both failed attempts before reserving the separate R2 attempt."""
    root = Path(root).resolve()
    r0_publication = historical_invalid_publication(root, head)
    r0 = retained_invalid_attempt(root, head, hash_file, publication=r0_publication)
    published = invalid_r1_publication(root, head, hash_file)
    b.require(r0 == published["retained_r0"], "R1's retained R0 descriptors changed")
    name = R1_HEAD + ".json"
    marker = b.regular_path(root, R1_ATTEMPT_DIRECTORY + "/" + name)
    b.require([p.name for p in marker.parent.iterdir()] == [name], "unexpected R1 attempt inventory")
    marker_hash = hash_file(marker)
    record = b.read_json(marker)
    relative = b.safe_relative(record["folder"])
    folder = root / relative
    b.require(folder.parent == root / "runs" and re.fullmatch(R1_RUN_PREFIX + r"[0-9a-f]{32}", folder.name),
              "retained R1 folder identity")
    expected = dict(schema="fold-c361-attempt-v2", invocation_head=R1_HEAD, experiment_id=EXPERIMENT_ID,
                    execution_revision="C361-R1", invalid_predecessor=R0_PUBLICATION,
                    folder=relative, automatic_retry=False)
    b.require(record == expected and marker_hash == b.digest(expected), "retained R1 marker binding")
    log = b.regular_path(root, relative + "/execution.log")
    context = b.regular_path(root, relative + "/context.json")
    b.require(log.stat().st_size == R1_LOG_BYTES and hash_file(log) == R1_LOG_SHA,
              "retained R1 execution log changed")
    b.require(hash_file(context) == R1_CONTEXT_SHA, "retained R1 context changed")
    value = b.read_json(context)
    b.require(value["invocation_head"] == R1_HEAD and value["recovery"] == r0,
              "retained R1 context/recovery binding")
    forbidden = (folder / "science", folder / "summary.json", folder / "gpu-probe.log",
                 folder / "gpu-probe.json", folder / "module-00.json", folder / "execution-candidate.json")
    b.require(not any(path.exists() or path.is_symlink()
                      or (hasattr(path, "is_junction") and path.is_junction()) for path in forbidden)
              and not list(folder.glob("job-*"))
              and not any(path.name != "module-00.log" for path in folder.glob("module-*")),
              "R1 must have stopped at its first current-test module")
    r1 = dict(publication=published["publication"],
              marker=b.descriptor(root, marker, "retained-invalid-r1-marker", hash_file),
              log=b.descriptor(root, log, "retained-invalid-r1-log", hash_file),
              context=b.descriptor(root, context, "retained-invalid-r1-context", hash_file))
    return dict(r0=r0, r1=r1)


def folder_contract(root, folder):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    b.require(folder.parent == root / "runs" and re.fullmatch(RUN_PREFIX + r"[0-9a-f]{32}", folder.name),
              "registered exclusive C361 folder")
    for path in (root / "runs", root / ATTEMPT_DIRECTORY, folder):
        b.require(not path.is_symlink() and not (hasattr(path, "is_junction") and path.is_junction()), "attempt path link")
    return folder


def attempt_path(root, head):
    b.require(b.HEX40.fullmatch(head), "attempt HEAD")
    return Path(root) / ATTEMPT_DIRECTORY / (head + ".json")


def preflight(root, head, folder):
    reviewed = active_guard(root, head)
    folder_contract(root, folder)
    b.require(not folder.exists() and not (root / ATTEMPT_DIRECTORY).exists(), "C361 attempt exists; no automatic retry")
    identity = b.native_runtime_identity()
    b.require(Path(sys.executable).resolve() == (root / ".venv-py31315/Scripts/python.exe").resolve(), "retained interpreter required")
    certificate_path = b.regular_path(root, CERTIFICATE_PATH)
    b.require(certificate_path.stat().st_size <= b.MAX_CERTIFICATE_BYTES
              and b.sha256_file(certificate_path) == CERTIFICATE_SHA, "accepted certificate hash/bound")
    certificate = b.read_json(certificate_path)
    b.validate_certificate(certificate)
    b.require(identity == certificate["runtime"]["identity"], "Q1 CPU environment changed")
    accepted_parent(root, head)
    # Required files are never downloaded, refitted or reconstructed by this consumer.
    direct_inputs(root)
    retained_recovery_attempts(root, head)
    return reviewed


def claim_attempt(root, head, folder):
    b.require(not (root / ATTEMPT_DIRECTORY).exists() and not folder.exists(), "exclusive C361 attempt already used")
    (root / ATTEMPT_DIRECTORY).mkdir(parents=True, exist_ok=False)
    value = dict(schema="fold-c361-attempt-v2", invocation_head=head, experiment_id=EXPERIMENT_ID,
                 execution_revision=REVISION, invalid_predecessor=INVALID_PREDECESSOR,
                 folder=folder.relative_to(root).as_posix(), automatic_retry=False)
    b.write_new_json(attempt_path(root, head), value)
    folder.mkdir(exist_ok=False)
    return value


def check_attempt(root, head, folder):
    folder_contract(root, folder)
    value = b.read_json(b.regular_path(root, attempt_path(root, head).relative_to(root).as_posix()))
    b.require(value == dict(schema="fold-c361-attempt-v2", invocation_head=head, experiment_id=EXPERIMENT_ID,
                            execution_revision=REVISION, invalid_predecessor=INVALID_PREDECESSOR,
                            folder=folder.relative_to(root).as_posix(), automatic_retry=False), "reserved attempt binding")


def loaded_groups():
    result = []
    for expected in registration()["tests"]:
        module = expected["module"]
        tests = list(shared.flatten(unittest.defaultTestLoader.loadTestsFromName(module)))
        b.require(tests and all(type(t).__module__ == module for t in tests), "actual current-test loader")
        row = dict(module=module, test_ids=[t.id() for t in tests])
        b.require(row == expected, "registered current test IDs changed")
        result.append(row)
    return result


def fresh_command(root, folder, head, mode, context_sha, *, index=None, execution_sha=None):
    b.require(mode in ("module", "probe", "job", "verify") and b.HEX64.fullmatch(context_sha), "worker identity")
    b.require((type(index) is int and index >= 0) if mode in ("module", "job") else index is None, "worker index")
    b.require((type(execution_sha) is str and b.HEX64.fullmatch(execution_sha))
              if mode == "verify" else execution_sha is None, "verification execution hash")
    command = [sys.executable, "-I", "-B", "-X", "faulthandler", "-X",
               "pycache_prefix=" + str(folder / "unused-bytecode" / (mode + "-" + str(index))),
               "-u", str(root / "tools/c361_execution.py"), "--root", str(root), "--folder", str(folder),
               "--expected-head", head, "--mode", mode, "--context-sha256", context_sha]
    if index is not None:
        command += ["--index", str(index)]
    if execution_sha is not None:
        command += ["--execution-sha256", execution_sha]
    return command


def run_worker(root, command, logfile, label):
    """Single fresh process, explicit child environment, bounded wait, no retry."""
    started, heartbeat = time.monotonic(), time.monotonic() + 10
    timeout = registration()["worker_timeout_seconds"]
    env = dict(os.environ, PYTHONIOENCODING="utf-8", CUBLAS_WORKSPACE_CONFIG=runtime.WORKSPACE_CONFIG)
    with logfile.open("xb") as output:
        process = subprocess.Popen(command, cwd=root, stdout=output, stderr=subprocess.STDOUT, env=env)
        try:
            with logfile.open("r", encoding="utf-8", errors="backslashreplace") as live:
                while process.poll() is None:
                    text = live.read()
                    if text:
                        print(text, end="", flush=True)
                    now = time.monotonic()
                    b.require(now - started <= timeout, "C361 worker timeout")
                    if now >= heartbeat:
                        emit("c361_heartbeat", dict(phase=label, seconds=round(now - started, 3)))
                        heartbeat = now + 10
                    time.sleep(.1)
                print(live.read(), end="", flush=True)
        except BaseException:
            shared.stop_process_tree(process)
            raise
    emit("c361_process_exit", dict(phase=label, pid=process.pid, exit_code=process.returncode,
                                    seconds=round(time.monotonic() - started, 6)))
    b.require(process.returncode == 0, "C361 worker failed; retain attempt; no automatic retry: " + label)
    return process.pid


def worker_context(root, folder, head, sha):
    active_guard(root, head)
    check_attempt(root, head, folder)
    b.require(b.HEX64.fullmatch(sha) and b.sha256_file(folder / "context.json") == sha, "worker context hash")
    context = b.read_json(folder / "context.json")
    b.require(context["invocation_head"] == head and context["registration_sha256"] == REGISTRATION_SHA
              and context["source_pins"] == b.tree_blobs(root, head), "worker source/context identity")
    actual = b.native_runtime_identity()
    b.require(actual == runtime.child_base_identity(context["runtime"]["identity"]), "explicit C361 child runtime delta")
    return context, dict(invocation_head=head, pid=os.getpid(), parent_pid=os.getppid(),
                         base_runtime_sha256=b.digest(actual), cublas_workspace=runtime.WORKSPACE_CONFIG)


def close_worker(folder, filename, identity, context_sha, payload):
    proof = dict(schema="fold-c361-worker-v1", identity=identity, context_sha256=context_sha, payload=payload)
    path = folder / filename
    b.write_new_json(path, proof)
    emit("c361_worker_record", dict(path=filename, sha256=b.sha256_file(path), record=proof))
    return proof


@contextlib.contextmanager
def frozen_work(*, saved_only=False):
    """Enforce zero training/checkpoint I/O; the saved verifier also denies models."""
    import torch
    from unittest.mock import patch

    def denied(*args, **kwargs):
        raise ValueError("C361 frozen/saved work forbids training and checkpoint I/O")

    targets = [(torch, "load"), (torch, "save"), (torch.Tensor, "backward"),
               (torch.autograd, "backward"), (torch.autograd, "grad"),
               (torch.optim.Optimizer, "__init__"), (torch.optim.Optimizer, "add_param_group")]
    if saved_only:
        targets += [(torch.nn.Module, "__init__"), (torch.nn.Module, "__call__")]
    with contextlib.ExitStack() as stack:
        for owner, name in targets:
            stack.enter_context(patch.object(owner, name, denied))
        yield


def read_worker(folder, filename, launcher_pid, context, context_sha, hash_file=b.sha256_file):
    path = folder / filename
    proof = b.read_json(path)
    identity = proof["identity"]
    b.require(hash_file(path) == b.digest(proof) and proof["schema"] == "fold-c361-worker-v1"
              and proof["context_sha256"] == context_sha and identity["invocation_head"] == context["invocation_head"]
              and identity["cublas_workspace"] == runtime.WORKSPACE_CONFIG
              and identity["base_runtime_sha256"] == b.digest(runtime.child_base_identity(context["runtime"]["identity"])),
              "closed worker identity/proof")
    b.process_relation(launcher_pid, identity["pid"], identity["parent_pid"])
    log = path.with_suffix(".log")
    b.require(log.stat().st_size <= 16 * 1024 * 1024, "bounded worker console log")
    hash_file(log)
    prefix = "c361_worker_record = "
    markers = [b.strict_loads(line[len(prefix):]) for line in log.read_text(encoding="utf-8").splitlines()
               if line.startswith(prefix)]
    b.require(markers == [dict(path=filename, sha256=b.digest(proof), record=proof)],
              "closed worker console/proof binding")
    return proof


def module_worker(root, folder, head, context_sha, index):
    _, identity = worker_context(root, folder, head, context_sha)
    groups = loaded_groups()
    b.require(type(index) is int and 0 <= index < len(groups), "current module index")
    group = groups[index]
    result = shared.execute_tests(group["module"], group["test_ids"], historical=False)
    b.check_test_result(result, group["test_ids"])
    close_worker(folder, f"module-{index:02d}.json", identity, context_sha, dict(index=index, group=group, result=result))


def probe_worker(root, folder, head, context_sha):
    _, identity = worker_context(root, folder, head, context_sha)
    with frozen_work():
        probe = runtime.gpu_probe(root, folder)
    close_worker(folder, "gpu-probe.json", identity, context_sha, probe)


def job_worker(root, folder, head, context_sha, index):
    _, identity = worker_context(root, folder, head, context_sha)
    probe = b.read_json(folder / "gpu-probe.json")
    # Parent leases the probe and every listed loaded image before launching jobs.
    seal = b.read_json(folder / "runtime-seal.json")
    b.require(seal["probe_sha256"] == b.sha256_file(folder / "gpu-probe.json")
              and seal["context_sha256"] == context_sha, "GPU prerequisite seal")
    producer = importlib.import_module("fold_lm.v05_benchmarks.model_c361_precision_bridge")
    jobs = evidence_api().jobs()
    b.require(type(index) is int and 0 <= index < len(jobs), "registered measurement index")
    spec = jobs[index]
    output = folder / "science" / spec["directory"]
    with frozen_work():
        receipt = producer.run_job(root, output, job_index=index, invocation_head=head, context_sha256=context_sha)
    images = runtime.check_images(probe["payload"]["images"])
    if spec["pathway"] == "adapter_cuda32":
        b.require(receipt["runtime"] == probe["payload"]["runtime"], "GPU job device/precision identity changed")
    close_worker(folder, f"job-{index:02d}.json", identity, context_sha,
                 dict(index=index, job=spec, receipt=receipt, images=images,
                      receipt_sha256=b.sha256_file(output / "receipt.json")))


def verify_worker(root, folder, head, context_sha, execution_sha):
    context, identity = worker_context(root, folder, head, context_sha)
    b.require(b.HEX64.fullmatch(execution_sha) and b.sha256_file(folder / "execution-candidate.json") == execution_sha,
              "independent candidate hash")
    candidate = b.read_json(folder / "execution-candidate.json")
    b.require(candidate["context_sha256"] == context_sha and candidate["invocation_head"] == head, "candidate context")
    # Independent fresh verifier leases and rehashes actual installed bytes and
    # source/inputs; its environment delta is recorded, not hidden from Q1.
    with shared.locked_cache(root, folder, "c361-verifier") as cache:
        b.require(b.source_snapshot(root, head, cache.sha) == context["source"], "verifier source changed")
        b.require(b.runtime_file_inventory(cache.sha) == context["runtime"]["inventory"], "verifier runtime bytes changed")
        direct_inputs(root, cache.sha)
        b.require(retained_recovery_attempts(root, head, cache.sha) == context["recovery"],
                  "independent retained R0/R1 identities changed")
        b.require(cache.sha(root / CERTIFICATE_PATH) == CERTIFICATE_SHA, "verifier Q1 certificate")
        probe = b.read_json(folder / "gpu-probe.json")
        runtime.hold_images(probe["payload"]["images"], cache)
        b.verify_direct_inputs(root, candidate["science_outputs"], cache.sha)
        verify_proofs(folder, candidate, context, context_sha, cache.sha)
        with frozen_work(saved_only=True):
            summary = evidence_api().validate_saved(folder / "science", root / PREPARED_DIRECTORY,
                         root / PARENT_FOLDER, expected_context_sha256=context_sha, expected_invocation_head=head)
        details = summary.pop("comparison_details")
        b.write_new_json(folder / "comparison-details.json", details)
        detail = b.descriptor(root, folder / "comparison-details.json", "all-comparison-details", cache.sha)
        summary["comparison_details"] = detail
        b.require(len(b.canonical_bytes(summary)) <= MAX_SUMMARY_BYTES, "compact public result bound")
    close_worker(folder, "independent-verification.json", identity, context_sha,
                 dict(execution_sha256=execution_sha, scientific_summary=summary,
                      optimizer_constructions=0, backward_calls=0, neural_forwards=0))


def verify_proofs(folder, candidate, context, context_sha, hash_file=b.sha256_file):
    groups, jobs = loaded_groups(), evidence_api().jobs()
    b.require(len(candidate["tests"]) == len(groups) and len(candidate["jobs"]) == len(jobs), "complete process inventories")
    for index, record in enumerate(candidate["tests"]):
        proof = read_worker(folder, f"module-{index:02d}.json", record["pid"], context, context_sha, hash_file)
        b.require(proof["payload"]["group"] == groups[index], "current test group binding")
        b.check_test_result(proof["payload"]["result"], groups[index]["test_ids"])
        b.require(hash_file(folder / record["log"]) == record["log_sha256"], "test log changed")
    probe = read_worker(folder, "gpu-probe.json", candidate["probe"]["pid"], context, context_sha, hash_file)
    b.require(probe["payload"]["status"] == "PASS" and probe["payload"]["forwards"] == 21
              and probe["payload"]["core_calls"] == 14 and probe["payload"]["model_constructions"] == 9,
              "complete GPU prerequisite")
    b.require(probe["payload"]["discovery"] == dict(forwards=9, core_calls=6, model_constructions=9, deciding=False),
              "separate nondeciding library discovery work")
    b.require(hash_file(folder / candidate["probe"]["log"]) == candidate["probe"]["log_sha256"], "probe log changed")
    for index, record in enumerate(candidate["jobs"]):
        proof = read_worker(folder, f"job-{index:02d}.json", record["pid"], context, context_sha, hash_file)
        item = proof["payload"]
        path = folder / "science" / jobs[index]["directory"] / "receipt.json"
        b.require(item["index"] == index and item["job"] == jobs[index]
                  and hash_file(path) == item["receipt_sha256"] == b.digest(item["receipt"]), "job receipt binding")
        b.require(hash_file(folder / record["log"]) == record["log_sha256"], "measurement log changed")


def run(root, folder, head):
    reviewed = active_guard(root, head)
    check_attempt(root, head, folder)
    b.write_new_json(folder / "execution-started.json", dict(invocation_head=head, experiment_id=EXPERIMENT_ID))
    started = time.monotonic()
    with shared.locked_cache(root, folder, "c361-parent") as cache:
        certificate = b.load_verified_baseline(root, root / CERTIFICATE_PATH, CERTIFICATE_SHA,
            expected_head=head, allowed_additions=registration()["allowed_additions"],
            consumer_source_pins=consumer_pins(root, head), hash_file=cache.sha)
        source = b.source_snapshot(root, head, cache.sha)
        inputs = direct_inputs(root, cache.sha)
        parent = accepted_parent(root, head)
        recovery = retained_recovery_attempts(root, head, cache.sha)
        context = dict(schema="fold-c361-context-v1", invocation_head=head, reviewed_source_head=reviewed,
                       registration_sha256=REGISTRATION_SHA, source=source, source_pins=b.tree_blobs(root, head),
                       runtime=certificate["runtime"], direct_inputs=inputs, accepted_parent=parent, recovery=recovery)
        b.write_new_json(folder / "context.json", context)
        context_sha = cache.sha(folder / "context.json")
        emit("c361_context", dict(sha256=context_sha, parent=parent, direct_inputs=inputs,
             historical_tests_reused=7010, shared_tests_reused=80, historical_tests_reexecuted=False))
        emit("c361_r2_recovery", recovery)
        candidate = dict(invocation_head=head, context_sha256=context_sha, tests=[], jobs=[])
        for index, group in enumerate(loaded_groups()):
            name = f"module-{index:02d}.log"
            emit("c361_phase", dict(phase="current-tests", module=group["module"], count=len(group["test_ids"])))
            pid = run_worker(root, fresh_command(root, folder, head, "module", context_sha, index=index), folder / name, name)
            proof = read_worker(folder, f"module-{index:02d}.json", pid, context, context_sha, cache.sha)
            b.check_test_result(proof["payload"]["result"], group["test_ids"])
            candidate["tests"].append(dict(pid=pid, log=name, log_sha256=cache.sha(folder / name)))
        emit("c361_phase", dict(phase="GPU-prerequisite", next="36-frozen-model-jobs-on-success"))
        name = "gpu-probe.log"
        pid = run_worker(root, fresh_command(root, folder, head, "probe", context_sha), folder / name, name)
        probe = read_worker(folder, "gpu-probe.json", pid, context, context_sha, cache.sha)
        b.require(probe["payload"]["status"] == "PASS", "GPU prerequisite failed")
        runtime.hold_images(probe["payload"]["images"], cache)
        b.write_new_json(folder / "runtime-seal.json", dict(context_sha256=context_sha,
                         probe_sha256=cache.sha(folder / "gpu-probe.json")))
        cache.sha(folder / "runtime-seal.json")
        candidate["probe"] = dict(pid=pid, log=name, log_sha256=cache.sha(folder / name))
        (folder / "science").mkdir()
        for spec in evidence_api().jobs():
            index, name = spec["index"], f"job-{spec['index']:02d}.log"
            emit("c361_phase", dict(phase="measurement", **spec, remaining=36 - index))
            pid = run_worker(root, fresh_command(root, folder, head, "job", context_sha, index=index), folder / name, name)
            read_worker(folder, f"job-{index:02d}.json", pid, context, context_sha, cache.sha)
            candidate["jobs"].append(dict(pid=pid, log=name, log_sha256=cache.sha(folder / name)))
        verify_proofs(folder, candidate, context, context_sha, cache.sha)
        outputs = []
        for path in sorted((folder / "science").glob("*/*")):
            outputs.append(b.descriptor(root, path, "c361-science-output", cache.sha))
        b.require(len(outputs) == 108
                  and sum(row["bytes"] for row in outputs) <= registration()["max_science_output_bytes"],
                  "science output inventory/budget")
        candidate["science_outputs"] = outputs
        b.write_new_json(folder / "execution-candidate.json", candidate)
        candidate_sha = cache.sha(folder / "execution-candidate.json")
        name = "independent-verification.log"
        pid = run_worker(root, fresh_command(root, folder, head, "verify", context_sha, execution_sha=candidate_sha), folder / name, name)
        verified = read_worker(folder, "independent-verification.json", pid, context, context_sha, cache.sha)
        b.require(verified["payload"]["execution_sha256"] == candidate_sha, "verifier candidate binding")
        b.verify_direct_inputs(root, [verified["payload"]["scientific_summary"]["comparison_details"]], cache.sha)
        verification_sha = cache.sha(folder / "independent-verification.json")
        verification_log_sha = cache.sha(folder / name)
        b.require(b.native_runtime_identity() == context["runtime"]["identity"], "parent Q1 identity changed")
        # Cache exit independently rereads every held source/runtime/input/proof.
    active_guard(root, head)
    result = verified["payload"]["scientific_summary"]
    summary = dict(schema="fold-c361-execution-summary-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
                   revision=REVISION, commit_sha=head, scientific_execution_valid=True,
                   status=result["status"], numerical_result=result, context_sha256=context_sha,
                   registration_sha256=REGISTRATION_SHA, source_tree=source["tree"],
                   candidate_sha256=candidate_sha, verification_sha256=verification_sha,
                   verification_log_sha256=verification_log_sha, direct_inputs=inputs,
                   recovery=context["recovery"],
                   current_tests=sum(len(g["test_ids"]) for g in loaded_groups()),
                   current_test_modules=len(loaded_groups()), measurement_processes=36,
                   gpu_prerequisite=probe["payload"], elapsed_seconds=time.monotonic() - started,
                   gate_f_candidate=False, production_adoption=False, training_updates=0,
                   q1_reuse=dict(historical_tests=7010, shared_tests=80, rerun=False, gpu_qualification=False))
    b.require(len(b.canonical_bytes(summary)) <= MAX_SUMMARY_BYTES, "public summary bound")
    b.write_new_json(folder / "summary.json", summary)
    emit("c361_execution_summary_record", summary)
    emit("c361_execution_summary_sha256", b.sha256_file(folder / "summary.json"))
    emit("scientific_status", summary["status"])
    emit("run_execution_valid", True)
    return summary


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="strict")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--mode", choices=MODES, required=True)
    parser.add_argument("--context-sha256")
    parser.add_argument("--execution-sha256")
    parser.add_argument("--index", type=int)
    args = parser.parse_args()
    root, folder, head = args.root.resolve(), args.folder.absolute(), args.expected_head
    if args.mode == "reserve":
        reviewed = preflight(root, head, folder)
        emit("c361_attempt", claim_attempt(root, head, folder))
        emit("c361_preflight", dict(status="PASS", reviewed_source_head=reviewed))
        return
    if args.mode == "run":
        try:
            run(root, folder, head)
        except BaseException:
            traceback.print_exc()
            emit("run_execution_valid", False)
            raise
    elif args.mode == "module":
        module_worker(root, folder, head, args.context_sha256, args.index)
    elif args.mode == "probe":
        probe_worker(root, folder, head, args.context_sha256)
    elif args.mode == "job":
        job_worker(root, folder, head, args.context_sha256, args.index)
    else:
        verify_worker(root, folder, head, args.context_sha256, args.execution_sha256)


if __name__ == "__main__":
    main()
