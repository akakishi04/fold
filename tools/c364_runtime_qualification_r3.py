"""C364-R3 scoped qualification with lossless explicit PowerShell transport.

Q1 remains immutable historical evidence. This module does not edit, relax or
call its runtime-equality gate with substituted observations. A complete new
runtime is reconstructed from independently reviewable fixed evidence and every
current byte is compared against it. Readiness is limited to the enclosing
C364 attempt; the executor must run current contracts and a fresh verifier.
"""
from __future__ import annotations

from collections import Counter
import copy
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verification_boundary as b
import c364_subprocess_transport as transport_api

QUALIFICATION_ID = "C364-RUNTIME-Q2"
CERTIFICATE_PATH = "runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json"
CERTIFICATE_SHA = "c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5"
DIAGNOSTIC_PUBLICATION = "c15ca88daf3d662be025a751aaa4864759f02cd9"
DIAGNOSTIC_EXECUTION = "d90e1d9f3a79ad4843599657379c8016a3fcd68d"
DIAGNOSTIC_LOG_SHA = "3cce042f5c1ee781fea8c6ce62f1d6e2f463f6d910bca9a1054590b12517913a"
DIAGNOSTIC_LOG_BYTES = 281704
EXPECTED_RUNTIME_SHA = "ce908901714ed8626a178eaf65f8b58b519ea29b2d54070671d126551cf01416"
Q1_RUNTIME_SHA = "bf1783fd924e3000ab38b259d7749236ea837c53309594a8a19d70d066cbcd67"
EXPECTED_VERSION = "7.6.11"
PRESERVATION_ANCHOR = "2b2d335761d9d6f8f24f3abc9819cf88b82937f4"
PROBE_SCRIPT = "tools/c364_runtime_probe_r2.ps1"
PROBE_PATHS = ("tools/invoke_active_v5.ps1", "tools/invoke_c364_r3.ps1",
               "tools/publish_experiment_log.ps1")
PROBE_SCHEMA = "fold-c364-powershell-probe-v2"
MAX_PROBE_BYTES = 1024 * 1024
PROBE_ARGUMENTS = ["plain", "two words", "日本語", "", 'quote"inside', "literal$`value"]
PROBE_ENVIRONMENT = "C364 日本語 space $ literal"


def inventory_summary(inventory):
    b.require(type(inventory) is dict and type(inventory.get("files")) is dict,
              "complete runtime inventory required")
    roots, total = {}, 0
    for name, row in inventory["files"].items():
        b.safe_relative(name)
        b.require(type(row) is list and len(row) == 2 and type(row[0]) is int and row[0] >= 0
                  and type(row[1]) is str and b.HEX64.fullmatch(row[1]), "runtime file descriptor")
        item = roots.setdefault(name.split("/", 1)[0], dict(files=0, bytes=0))
        item["files"] += 1
        item["bytes"] += row[0]
        total += row[0]
    actual = b.digest(inventory["files"])
    b.require(actual == inventory.get("files_sha256"), "runtime inventory seal")
    return dict(file_count=len(inventory["files"]), payload_bytes=total,
                reported_files_sha256=actual, calculated_files_sha256=actual,
                seal_matches=True, per_root=roots)


def runtime_metadata(runtime):
    return {key: value for key, value in runtime["inventory"].items() if key != "files"}


def apply_runtime_delta(expected, report):
    """Reconstruct all bytes; reject partial, non-PowerShell or equivocal deltas."""
    b.require(type(expected) is dict and type(report) is dict, "runtime delta objects")
    b.require(report.get("diagnostic_execution_valid") is True
              and report.get("diagnostic_only") is True and report.get("status") == "MISMATCH"
              and report.get("file_comparison_complete") is True
              and report.get("details_truncated") is False
              and report.get("collection_errors") == [] and report.get("unavailable_components") == []
              and report.get("qualification_granted") is False
              and report.get("runtime_modified") is False and report.get("q1_modified") is False
              and report.get("scientific_executed") is False
              and report.get("scientific_result") == "NOT_JUDGED"
              and type(report.get("current_tests_executed")) is int and report["current_tests_executed"] == 0,
              "complete diagnostic-only evidence required")
    b.require(b.digest(expected) == report.get("expected_runtime_sha256")
              and inventory_summary(expected["inventory"]) == report.get("expected_inventory")
              and runtime_metadata(expected) == report.get("expected_runtime_metadata"),
              "diagnostic expected runtime differs from Q1")
    component = report.get("component_digests")
    b.require(type(component) is dict and set(component) == {"identity", "inventory"}
              and component["identity"] == dict(expected_sha256=b.digest(expected["identity"]),
                                                 observed_sha256=b.digest(expected["identity"]))
              and component["inventory"].get("expected_sha256") == b.digest(expected["inventory"]),
              "unchanged numerical identity and exact expected inventory")
    rows = report.get("detail_rows")
    b.require(type(rows) is list and rows
              and type(report.get("detail_rows_total")) is int
              and type(report.get("detail_rows_emitted")) is int
              and len(rows) == report["detail_rows_total"] == report["detail_rows_emitted"],
              "complete diagnostic difference rows")
    observed = copy.deepcopy(expected)
    fields, seen, counts = {}, set(), Counter()
    files = observed["inventory"]["files"]

    def descriptor(value):
        b.require(type(value) is dict and set(value) == {"bytes", "sha256"}
                  and type(value["bytes"]) is int and value["bytes"] >= 0
                  and type(value["sha256"]) is str and b.HEX64.fullmatch(value["sha256"]),
                  "delta descriptor")
        return [value["bytes"], value["sha256"]]

    for row in rows:
        b.require(type(row) is dict and type(row.get("path")) is str, "delta row")
        name, category = row["path"], row.get("category")
        b.require(name not in seen, "duplicate or equivocal diagnostic path")
        seen.add(name)
        if category == "field":
            b.require(set(row) == {"category", "change", "expected", "expected_present",
                                  "observed", "observed_present", "path"}
                      and row["change"] == "changed" and row["expected_present"] is True
                      and row["observed_present"] is True
                      and name in {"/inventory/files_sha256", "/inventory/versions/powershell"},
                      "only the exact PowerShell version and resulting inventory seal may differ")
            fields[name] = row
            counts["field_differences"] += 1
            continue
        b.safe_relative(name)
        b.require(name.startswith("powershell/"), "non-PowerShell file change is outside C364-Q2")
        shape = {"category", "expected", "observed", "path"}
        if category == "changed-file":
            shape.add("changed_fields")
        b.require(set(row) == shape, "exact file-delta fields")
        if category == "added-file":
            b.require(name not in files and row["expected"] is None, "added path already existed")
            files[name] = descriptor(row["observed"])
            counts["added_files"] += 1
        elif category == "removed-file":
            b.require(name in files and descriptor(row["expected"]) == files[name]
                      and row["observed"] is None, "removed path/descriptor mismatch")
            del files[name]
            counts["removed_files"] += 1
        elif category == "changed-file":
            old, new = descriptor(row["expected"]), descriptor(row["observed"])
            differences = [key for index, key in enumerate(("bytes", "sha256")) if old[index] != new[index]]
            b.require(name in files and files[name] == old and differences
                      and row["changed_fields"] == differences, "changed path/descriptor mismatch")
            files[name] = new
            counts["changed_files"] += 1
        else:
            raise ValueError("unknown diagnostic change category")
    expected_counts = {key: counts[key] for key in
                       ("added_files", "changed_files", "field_differences", "removed_files")}
    b.require(report.get("difference_counts") == expected_counts and set(fields) == {
              "/inventory/files_sha256", "/inventory/versions/powershell"}, "complete exact delta counts")
    version = fields["/inventory/versions/powershell"]
    b.require(expected["inventory"]["versions"]["powershell"] == version["expected"] == "7.6.10"
              and version["observed"] == EXPECTED_VERSION, "only reviewed PowerShell transition")
    observed["inventory"]["versions"]["powershell"] = EXPECTED_VERSION
    seal = fields["/inventory/files_sha256"]
    actual = b.digest(files)
    b.require(seal["expected"] == expected["inventory"]["files_sha256"]
              and seal["observed"] == actual, "observed file seal from complete delta")
    observed["inventory"]["files_sha256"] = actual
    b.require(runtime_metadata(observed) == report.get("observed_runtime_metadata")
              and inventory_summary(observed["inventory"]) == report.get("observed_inventory")
              and component["inventory"].get("observed_sha256") == b.digest(observed["inventory"])
              and b.digest(observed) == report.get("observed_runtime_sha256")
              == report.get("observed_partial_runtime_sha256"), "complete reconstructed runtime identity")
    return observed


def pinned_diagnostic(root):
    payload = {}
    for name in ("latest.log", "latest.json"):
        payload[name] = subprocess.check_output(["git", "-C", str(root), "show",
            DIAGNOSTIC_PUBLICATION + ":docs/experiment-run-logs/c364/" + name])
    native = payload["latest.log"].replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    b.require(len(native) == DIAGNOSTIC_LOG_BYTES
              and hashlib.sha256(native).hexdigest() == DIAGNOSTIC_LOG_SHA, "immutable diagnostic native log")
    meta = b.strict_loads(payload["latest.json"].decode("utf-8"))
    b.require(meta == dict(schema="fold-experiment-run-log-v1", experiment_id="C364",
              execution_head=DIAGNOSTIC_EXECUTION, log_sha256=DIAGNOSTIC_LOG_SHA,
              log_bytes=DIAGNOSTIC_LOG_BYTES), "immutable diagnostic publication metadata")
    lines = native.decode("utf-8").splitlines()
    prefix = "c364_runtime_diagnostic_record = "
    records = [b.strict_loads(line[len(prefix):]) for line in lines if line.startswith(prefix)]
    b.require(len(records) == 1 and lines.count("diagnostic_execution_valid = true") == 1
              and lines.count('scientific_result = "NOT_JUDGED"') == 1
              and lines.count("scientific_executed = false") == 1, "unique completed diagnostic record")
    report = records[0]
    b.require(report["schema"] == "fold-c364-runtime-diagnostic-v1"
              and report["invocation_head"] == DIAGNOSTIC_EXECUTION
              and report["certificate_sha256"] == CERTIFICATE_SHA
              and report["certificate_path"] == CERTIFICATE_PATH
              and report["expected_runtime_sha256"] == Q1_RUNTIME_SHA
              and report["observed_runtime_sha256"] == EXPECTED_RUNTIME_SHA
              and report["difference_counts"] == dict(added_files=1, changed_files=842,
                                                       field_differences=2, removed_files=1),
              "exact reviewed diagnostic anchors")
    return report


def prepare_context(root, head, allowed_additions, consumer_pins, hash_file=b.sha256_file):
    """Check all current bytes under the caller's leases; grant no qualification."""
    root = Path(root).resolve()
    b.guard_tree(root, head)
    path = b.regular_path(root, CERTIFICATE_PATH)
    b.require(path.stat().st_size <= b.MAX_CERTIFICATE_BYTES and hash_file(path) == CERTIFICATE_SHA,
              "exact historical Q1 certificate")
    certificate = b.validate_certificate(b.read_json(path))
    b.require(certificate["status"] == "QUALIFIED"
              and b.digest(certificate["runtime"]) == Q1_RUNTIME_SHA, "accepted historical Q1 identity")
    for ancestor in (certificate["invocation_head"], PRESERVATION_ANCHOR):
        b.git(root, "merge-base", "--is-ancestor", ancestor, head)
    source = b.source_snapshot(root, head, hash_file)
    frozen = certificate["current_source"]["frozen"]
    b.require(all(source["frozen"].get(name) == row for name, row in frozen.items()),
              "frozen Q1 source changed")
    original = {name: oid for name, oid in b.tree_blobs(root, PRESERVATION_ANCHOR).items()
                if not b.mutable_control(name)}
    current = b.tree_blobs(root, head)
    b.require(all(current.get(name) == oid for name, oid in original.items()),
              "prior C364/accepted noncontrol source changed")
    additions = set(source["frozen"]) - set(frozen)
    b.require(type(allowed_additions) in (tuple, list)
              and len(allowed_additions) == len(set(allowed_additions))
              and additions == set(allowed_additions)
              and all(b.safe_relative(name) for name in allowed_additions)
              and not set(allowed_additions) & set(frozen), "exact registered source additions")
    pins = {name: row["blob"] for name, row in source["unqualified_consumer"].items()}
    pins.update({name: source["frozen"][name]["blob"] for name in additions})
    b.require(consumer_pins == pins, "complete explicit current consumer source pins")
    report = pinned_diagnostic(root)
    expected = apply_runtime_delta(certificate["runtime"], report)
    b.require(b.digest(expected) == EXPECTED_RUNTIME_SHA, "reviewed complete runtime identity")
    observed = b.runtime_fingerprint(hash_file)
    b.require(b.canonical_bytes(observed) == b.canonical_bytes(expected),
              "current runtime differs from explicitly reviewed C364-Q2 runtime")
    return dict(schema="fold-c364-runtime-qualification-context-v1", qualification_id=QUALIFICATION_ID,
                scope="THIS_ATTEMPT", acceptance="PENDING_EXTERNAL_REVIEW",
                historical_q1=dict(path=CERTIFICATE_PATH, sha256=CERTIFICATE_SHA,
                                   invocation_head=certificate["invocation_head"]),
                diagnostic=dict(publication_head=DIAGNOSTIC_PUBLICATION, execution_head=DIAGNOSTIC_EXECUTION,
                                log_sha256=DIAGNOSTIC_LOG_SHA, log_bytes=DIAGNOSTIC_LOG_BYTES),
                source=source, runtime=observed)


def _git(repo, *arguments, env=None, transport):
    result = transport.run(["git", "-C", str(repo), *arguments], env=env)
    b.require(result["exit_code"] == 0, "local probe Git failed: " + result["stderr"])
    return result["stdout"].strip()


def native_powershell_probe(root, folder, head, *, launcher_paths=PROBE_PATHS):
    """Exercise actual shell interfaces and the unchanged publisher on local Git."""
    root, folder = Path(root).resolve(), Path(folder).resolve()
    b.require(os.name == "nt" and sys.platform == "win32", "native Windows probe required")
    b.require(b.HEX40.fullmatch(head) and tuple(launcher_paths) == PROBE_PATHS,
              "registered exact native probe source paths")
    report = pinned_diagnostic(root)
    pwsh = Path(os.environ.get("FOLD_TEST_PWSH", "")).resolve()
    b.require(pwsh == Path(report["observed_runtime_metadata"]["tools"]["pwsh"]).resolve(),
              "actual reviewed PowerShell executable required")
    work = folder / "powershell-probe"
    b.require(work.is_relative_to(root / "runs") and not work.exists(), "exclusive local probe folder")
    work.mkdir()
    transport = transport_api.Transport(root, work / "transport")
    targets = [dict(path=name, sha256=b.sha256_file(b.regular_path(root, name))) for name in PROBE_PATHS]
    request = dict(schema="fold-c364-powershell-probe-request-v1", invocation_head=head,
                   version=EXPECTED_VERSION, python=str(Path(sys.executable).resolve()),
                   arguments=PROBE_ARGUMENTS, environment=PROBE_ENVIRONMENT, targets=targets)
    b.write_new_json(work / "request.json", request)
    interface = transport.powershell(str(pwsh), root / PROBE_SCRIPT,
        dict(Root=str(root), Folder=str(work), ExpectedHead=head), cwd=root)
    b.require(interface["exit_code"] == 0, "native PowerShell interface failed: " + interface["stderr"])
    shell = b.read_json(work / "interface.json")
    _validate_interface(shell, head, targets)
    publisher = publisher_probe(root, work, head, str(pwsh), transport=transport)
    files = [b.descriptor(root, work / name, "powershell-probe") for name in
             ("request.json", "interface.json", "python-result.json", "interface.log", "publisher-proof.json")]
    record = dict(schema=PROBE_SCHEMA, qualification_id=QUALIFICATION_ID, invocation_head=head,
                  scope="THIS_ATTEMPT", acceptance="PENDING_EXTERNAL_REVIEW", status="PASS",
                  native=True, qualification_granted=False, network_used=False,
                  project_publisher_invoked=False, powershell_executable=str(pwsh),
                  powershell_version=EXPECTED_VERSION, interface=shell, publisher=publisher,
                  interface_process=dict(pid=interface["pid"], exit_code=interface["exit_code"]), files=files,
                  transport=transport.close(), transport_cases=dict(interface=interface["transport"]["index"]))
    validate_probe_record(record, head)
    b.write_new_json(work / "probe.json", record)
    return record


def _validate_interface(value, head, targets):
    b.require(type(value) is dict and set(value) == {"schema", "invocation_head", "powershell_version",
              "powershell_executable", "pid", "targets", "arguments", "environment", "isolated",
              "write_bytecode", "stdout_encoding", "stderr_encoding", "native_exit_code", "catch_seen", "finally_seen", "stdout_seen", "stderr_seen"}
              and value["schema"] == "fold-c364-powershell-interface-v1"
              and value["invocation_head"] == head and value["powershell_version"] == EXPECTED_VERSION
              and type(value["pid"]) is int and value["pid"] > 0
              and value["targets"] == targets and value["arguments"] == PROBE_ARGUMENTS
              and value["environment"] == PROBE_ENVIRONMENT
              and type(value["isolated"]) is int and value["isolated"] == 1
              and value["write_bytecode"] is False
              and value["stdout_encoding"] == value["stderr_encoding"] == "utf-8"
              and type(value["native_exit_code"]) is int and value["native_exit_code"] == 23
              and all(value[k] is True for k in ("catch_seen", "finally_seen", "stdout_seen", "stderr_seen")),
              "actual PowerShell argument/environment/exit/Tee/AST contract")


def publisher_probe(root, work, head, pwsh, *, transport):
    """Real unchanged publisher, exclusively disposable repositories and local bare remote."""
    root, work = Path(root), Path(work)
    bare, repo = work / "akakishi04/fold.git", work / "publisher-repo"
    bare.parent.mkdir()
    repo.mkdir()
    environment = {name: value for name, value in os.environ.items() if not name.upper().startswith("GIT_")}
    environment.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(work / "empty-git-config"),
                       GIT_TERMINAL_PROMPT="0")
    (work / "empty-git-config").write_text("", encoding="utf-8")
    result = transport.run(["git", "init", "--bare", str(bare)], env=environment)
    b.require(result["exit_code"] == 0, "local bare probe repository")
    _git(repo, "init", "-b", b.BRANCH, env=environment, transport=transport)
    for name, value in (("user.name", "FOLD C364 fixture"), ("user.email", "fixture@example.invalid"),
                        ("core.autocrlf", "false"), ("commit.gpgsign", "false"),
                        ("core.hooksPath", str(work / "no-hooks"))):
        _git(repo, "config", name, value, env=environment, transport=transport)
    # A local absolute path ending in the canonical repository suffix passes
    # the unchanged publisher's origin check. It is never an HTTP/SSH remote.
    _git(repo, "remote", "add", "origin", bare.as_posix(), env=environment, transport=transport)
    (repo / "tools").mkdir()
    source = root / "tools/publish_experiment_log.ps1"
    target = repo / "tools/publish_experiment_log.ps1"
    shutil.copyfile(source, target)
    b.require(target.read_bytes() == source.read_bytes(), "unchanged actual publisher fixture bytes")
    (repo / ".gitignore").write_text("runs/\n", encoding="utf-8")
    _git(repo, "add", ".", env=environment, transport=transport)
    _git(repo, "commit", "-m", "C364 local publisher fixture", env=environment, transport=transport)
    initial = _git(repo, "rev-parse", "HEAD", env=environment, transport=transport)
    local = repo / "runs/probe"
    local.mkdir(parents=True)
    log = local / "execution.log"
    raw = ("fixture_only = True\r\n日本語の標準出力\r\nscientific_executed = false\r\n").encode("utf-8")
    log.write_bytes(raw)

    def invoke(expected):
        return transport.powershell(pwsh, target,
            dict(ExperimentId="C364", LogPath=str(log), ExecutionHead=expected), cwd=repo, env=environment)

    stale = invoke("0" * 40)
    b.require(stale["exit_code"] != 0 and "Execution HEAD changed" in stale["stderr"] + stale["stdout"]
              and _git(repo, "rev-parse", "HEAD", env=environment, transport=transport) == initial
              and not (repo / "docs").exists(), "publisher stale HEAD rejection")
    _git(repo, "checkout", "-b", "fixture-wrong-branch", env=environment, transport=transport)
    wrong = invoke(initial)
    b.require(wrong["exit_code"] != 0 and "Unexpected branch" in wrong["stderr"] + wrong["stdout"]
              and _git(repo, "rev-parse", "HEAD", env=environment, transport=transport) == initial
              and not (repo / "docs").exists(), "publisher wrong branch rejection")
    _git(repo, "checkout", b.BRANCH, env=environment, transport=transport)
    (repo / ".gitignore").write_text("runs/\nchanged/\n", encoding="utf-8")
    dirty = invoke(initial)
    b.require(dirty["exit_code"] != 0 and "Tracked tree must be clean" in dirty["stderr"] + dirty["stdout"]
              and _git(repo, "rev-parse", "HEAD", env=environment, transport=transport) == initial
              and not (repo / "docs").exists(), "publisher dirty source rejection")
    (repo / ".gitignore").write_text("runs/\n", encoding="utf-8")
    success = invoke(initial)
    b.require(success["exit_code"] == 0 and "execution_log_publish = PASS" in success["stdout"],
              "actual publisher local round trip")
    prefix = repo / "docs/experiment-run-logs/c364"
    meta = b.read_json(prefix / "latest.json")
    expected_meta = dict(schema="fold-experiment-run-log-v1", experiment_id="C364", execution_head=initial,
                         log_sha256=hashlib.sha256(raw).hexdigest(), log_bytes=len(raw))
    b.require(meta == expected_meta and (prefix / "latest.log").read_bytes() == raw,
              "publisher UTF-8/CRLF bytes and metadata")
    final = _git(repo, "rev-parse", "HEAD", env=environment, transport=transport)
    remote = transport.run(["git", "--git-dir", str(bare), "rev-parse", "refs/heads/" + b.BRANCH], env=environment)
    changed = _git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD", env=environment, transport=transport).splitlines()
    b.require(_git(repo, "rev-parse", "HEAD^", env=environment, transport=transport) == initial
              and remote["exit_code"] == 0 and remote["stdout"].strip() == final
              and changed == ["docs/experiment-run-logs/c364/latest.json", "docs/experiment-run-logs/c364/latest.log"]
              and not _git(repo, "status", "--porcelain", "--untracked-files=no", env=environment, transport=transport),
              "publisher only two log paths committed to local bare remote")
    record = dict(schema="fold-c364-publisher-probe-v2", invocation_head=head,
                  source_sha256=b.sha256_file(source), fixture_source_sha256=b.sha256_file(target),
                  initial_head=initial, final_head=final, remote_head=final, changed_paths=changed,
                  metadata=meta, stale_head_rejected=True, dirty_tree_rejected=True,
                  wrong_branch_rejected=True,
                  utf8_crlf_preserved=True, local_bare_only=True, network_used=False,
                  success_exit_code=success["exit_code"], stale_exit_code=stale["exit_code"],
                  dirty_exit_code=dirty["exit_code"], wrong_branch_exit_code=wrong["exit_code"],
                  files=[b.descriptor(root, path, "publisher-probe") for path in
                         (target, log, prefix / "latest.json", prefix / "latest.log")])
    # Keep direct-publisher outputs immutable while exercising the real entry
    # scripts in another fixture. The fixture interpreter runs only a visibly
    # marked stub; it never imports FOLD or executes the registered experiment.
    record["transport_cases"] = dict(stale_head=stale["transport"]["index"],
        wrong_branch=wrong["transport"]["index"], dirty_tree=dirty["transport"]["index"],
        success=success["transport"]["index"])
    record["launcher"] = launcher_probe(root, work, head, pwsh, environment, transport=transport)
    b.write_new_json(work / "publisher-proof.json", record)
    return record


def launcher_probe(root, work, head, pwsh, environment, *, transport):
    repo, bare = work / "launcher-repo", work / "launcher-remote/akakishi04/fold.git"
    repo.mkdir()
    bare.parent.mkdir(parents=True)
    b.require(transport.run(["git", "init", "--bare", str(bare)], env=environment)["exit_code"] == 0,
              "launcher local bare remote")
    _git(repo, "init", "-b", b.BRANCH, env=environment, transport=transport)
    for name, value in (("user.name", "FOLD C364 launcher fixture"), ("user.email", "fixture@example.invalid"),
                        ("core.autocrlf", "false"), ("commit.gpgsign", "false"),
                        ("core.hooksPath", str(work / "no-hooks"))):
        _git(repo, "config", name, value, env=environment, transport=transport)
    _git(repo, "remote", "add", "origin", bare.as_posix(), env=environment, transport=transport)
    (repo / "tools").mkdir()
    (repo / "docs").mkdir()
    sources = []
    for name in PROBE_PATHS:
        target = repo / name
        shutil.copyfile(root / name, target)
        sources.append(dict(path=name, sha256=b.sha256_file(root / name),
                            fixture_sha256=b.sha256_file(target)))
    legacy = (root / "tools/invoke_active.ps1").read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    (repo / "tools/invoke_active.ps1").write_bytes(legacy)
    (repo / ".gitattributes").write_text("tools/invoke_active.ps1 text eol=crlf\n", encoding="utf-8")
    (repo / ".gitignore").write_text("runs/\n.venv-py31315/\n", encoding="utf-8")
    (repo / "docs/experiment-ledger-and-handoff.md").write_text(
        "# Explicit local launcher fixture\n\n## Formal state\n\n"
        "C364 ACTIVE / NOT YET JUDGED\n"
        "c364_execution_revision = C364-R3\n"
        "c364_r3_post_authoring_review = PASS\n", encoding="utf-8")
    mode = repo / "fixture-mode.txt"
    mode.write_text("reserve_failure\n", encoding="utf-8")
    stub = r'''"""Local shell-interface fixture; no FOLD imports, learning or scientific work."""
import argparse, json, pathlib, sys
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", errors="strict")
p = argparse.ArgumentParser()
for key in ('root', 'folder', 'expected-head', 'mode'):
    p.add_argument('--' + key, required=True)
a = p.parse_args()
root, folder = pathlib.Path(a.root), pathlib.Path(a.folder)
calls = root / 'runs/fixture-calls.jsonl'
calls.parent.mkdir(exist_ok=True)
with calls.open('a', encoding='utf-8') as stream:
    stream.write(json.dumps(dict(mode=a.mode, head=a.expected_head, fixture_only=True)) + '\n')
if a.mode == 'reserve':
    if (root / 'fixture-mode.txt').read_text().strip() == 'reserve_failure':
        sys.exit(17)
    folder.mkdir(exist_ok=False)
    print('fixture_only = True', flush=True)
elif a.mode == 'run':
    print('fixture_only = True', flush=True)
    print('fixture_scientific_executed = False', flush=True)
    print('C364 launcher 日本語 transport', flush=True)
else:
    raise ValueError('No scientific or worker mode exists in this fixture')
'''
    (repo / "tools/c364_execution_r3.py").write_text(stub, encoding="utf-8")
    venv = repo / ".venv-py31315"
    (venv / "Scripts").mkdir(parents=True)
    shutil.copyfile(root / ".venv-py31315/pyvenv.cfg", venv / "pyvenv.cfg")
    shutil.copyfile(root / ".venv-py31315/Scripts/python.exe", venv / "Scripts/python.exe")
    _git(repo, "add", ".", env=environment, transport=transport)
    _git(repo, "commit", "-m", "Explicit C364 launcher fixture", env=environment, transport=transport)
    initial = _git(repo, "rev-parse", "HEAD", env=environment, transport=transport)
    b.require(_git(repo, "rev-parse", "HEAD:tools/invoke_active.ps1", env=environment, transport=transport)
              == "86b5606a5b212b12f416abedac0923da634f88e3"
              and hashlib.sha256(legacy).hexdigest()
              == "57a0f1ffa3a9370b5261ec5bf1e9eb3d778dc84f19f35c51e21174f61735a95b",
              "actual legacy dispatcher fixture pins")
    entry = repo / "tools/invoke_active_v5.ps1"
    def invoke(expected):
        return transport.powershell(pwsh, entry, dict(ExpectedHead=expected), cwd=repo, env=environment)
    calls = repo / "runs/fixture-calls.jsonl"
    preflight_cases = {}
    for label, expected in (("stale", "0" * 40), ("wrong", initial), ("dirty", initial)):
        if label == "wrong":
            _git(repo, "checkout", "-b", "fixture-wrong-branch", env=environment, transport=transport)
        if label == "dirty":
            mode.write_text("dirty\n", encoding="utf-8")
        result = invoke(expected)
        preflight_cases[label] = result["transport"]["index"]
        reason = {"stale": "STALE_EXPECTED_HEAD", "wrong": "WRONG_BRANCH", "dirty": "DIRTY_TRACKED_TREE"}[label]
        b.require(result["exit_code"] == 0 and "invocation_skipped = " + reason in result["stdout"]
                  and "execution_log_publish_attempted = False" in result["stdout"]
                  and not calls.exists() and _git(repo, "rev-parse", "HEAD", env=environment, transport=transport) == initial,
                  "dispatcher preflight must skip without executing or publishing")
        if label == "wrong":
            _git(repo, "checkout", b.BRANCH, env=environment, transport=transport)
        if label == "dirty":
            mode.write_text("reserve_failure\n", encoding="utf-8")
    failure = invoke(initial)
    first = [b.strict_loads(line) for line in calls.read_text(encoding="utf-8").splitlines()]
    b.require(failure["exit_code"] == 17 and first == [dict(mode="reserve", head=initial, fixture_only=True)]
              and "invocation_skipped = C364_R3_PREFLIGHT_SKIPPED" in failure["stdout"]
              and "execution_log_publish_attempted = False" in failure["stdout"]
              and _git(repo, "rev-parse", "HEAD", env=environment, transport=transport) == initial
              and not (repo / "docs/experiment-run-logs").exists(), "launcher failed reserve must not publish")
    mode.write_text("success\n", encoding="utf-8")
    _git(repo, "add", "fixture-mode.txt", env=environment, transport=transport)
    _git(repo, "commit", "-m", "C364 successful launcher transport fixture", env=environment, transport=transport)
    execution = _git(repo, "rev-parse", "HEAD", env=environment, transport=transport)
    success = invoke(execution)
    actual = [b.strict_loads(line) for line in calls.read_text(encoding="utf-8").splitlines()]
    b.require(success["exit_code"] == 0 and "execution_log_publish = PASS" in success["stdout"]
              and actual == first + [dict(mode=key, head=execution, fixture_only=True) for key in ("reserve", "run")],
              "actual dispatcher/launcher runs one reserve and one stub then publishes")
    final = _git(repo, "rev-parse", "HEAD", env=environment, transport=transport)
    remote = transport.run(["git", "--git-dir", str(bare), "rev-parse", "refs/heads/" + b.BRANCH], env=environment)
    paths = _git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD", env=environment, transport=transport).splitlines()
    metadata = b.read_json(repo / "docs/experiment-run-logs/c364/latest.json")
    raw = (repo / "docs/experiment-run-logs/c364/latest.log").read_bytes()
    b.require(_git(repo, "rev-parse", "HEAD^", env=environment, transport=transport) == execution
              and remote["exit_code"] == 0 and remote["stdout"].strip() == final
              and paths == ["docs/experiment-run-logs/c364/latest.json", "docs/experiment-run-logs/c364/latest.log"]
              and metadata == dict(schema="fold-experiment-run-log-v1", experiment_id="C364",
                                   execution_head=execution, log_sha256=hashlib.sha256(raw).hexdigest(), log_bytes=len(raw))
              and "C364 launcher 日本語 transport" in raw.decode("utf-8")
              and "fixture_scientific_executed = False" in raw.decode("utf-8"), "launcher fixture transport closure")
    return dict(schema="fold-c364-launcher-probe-v2", invocation_head=head, source=sources,
                fixture_only=True, scientific_executed=False, local_bare_only=True, network_used=False,
                wrong_branch_skipped=True, dirty_tree_skipped=True, stale_head_skipped=True,
                failed_reserve_no_publication=True, positive_dispatch=True,
                execution_head=execution, publication_head=final, remote_head=final, calls=actual,
                transport_cases=dict(**preflight_cases, reserve_failure=failure["transport"]["index"],
                                     success=success["transport"]["index"]),
                files=[b.descriptor(root, repo / name, "launcher-probe") for name in
                       ("runs/fixture-calls.jsonl", "docs/experiment-run-logs/c364/latest.json",
                        "docs/experiment-run-logs/c364/latest.log")])


def validate_probe_record(record, head):
    b.require(type(record) is dict and set(record) == {"schema", "qualification_id", "invocation_head", "scope",
              "acceptance", "status", "native", "qualification_granted", "network_used", "project_publisher_invoked",
              "powershell_executable", "powershell_version", "interface", "publisher", "interface_process", "files",
              "transport", "transport_cases"}
              and record["schema"] == PROBE_SCHEMA and record["qualification_id"] == QUALIFICATION_ID
              and record["invocation_head"] == head and record["scope"] == "THIS_ATTEMPT"
              and record["acceptance"] == "PENDING_EXTERNAL_REVIEW" and record["status"] == "PASS"
              and record["native"] is True and record["qualification_granted"] is False
              and record["network_used"] is False and record["project_publisher_invoked"] is False
              and record["powershell_version"] == EXPECTED_VERSION, "bounded prospective native probe proof")
    interface = record["interface"]
    targets = interface["targets"]
    b.require(type(targets) is list and [item["path"] for item in targets] == list(PROBE_PATHS)
              and all(set(item) == {"path", "sha256"} and b.HEX64.fullmatch(item["sha256"]) for item in targets),
              "exact AST-probed source inventory")
    _validate_interface(interface, head, targets)
    b.require(interface["powershell_executable"] == record["powershell_executable"]
              and record["interface_process"] == dict(pid=interface["pid"], exit_code=0),
              "actual shell process identity")
    publisher = record["publisher"]
    b.require(type(publisher) is dict and publisher.get("schema") == "fold-c364-publisher-probe-v2"
              and publisher.get("invocation_head") == head
              and publisher.get("source_sha256") == publisher.get("fixture_source_sha256")
              == targets[-1]["sha256"] and b.HEX64.fullmatch(publisher["source_sha256"])
              and all(publisher.get(k) is True for k in
                      ("stale_head_rejected", "dirty_tree_rejected", "wrong_branch_rejected",
                       "utf8_crlf_preserved", "local_bare_only"))
              and publisher.get("network_used") is False
              and type(publisher.get("success_exit_code")) is int and publisher["success_exit_code"] == 0
              and all(type(publisher.get(k)) is int and publisher[k] != 0 for k in
                      ("stale_exit_code", "dirty_exit_code", "wrong_branch_exit_code"))
              and b.HEX40.fullmatch(publisher.get("initial_head", ""))
              and b.HEX40.fullmatch(publisher.get("final_head", ""))
              and publisher["initial_head"] != publisher["final_head"] == publisher.get("remote_head")
              and publisher.get("changed_paths") == ["docs/experiment-run-logs/c364/latest.json",
                                                      "docs/experiment-run-logs/c364/latest.log"],
              "real unchanged publisher success and refusal contracts")
    launcher = publisher.get("launcher")
    b.require(type(launcher) is dict and launcher.get("schema") == "fold-c364-launcher-probe-v2"
              and launcher.get("invocation_head") == head and launcher.get("fixture_only") is True
              and launcher.get("scientific_executed") is False and launcher.get("network_used") is False
              and all(launcher.get(key) is True for key in
                      ("local_bare_only", "wrong_branch_skipped", "dirty_tree_skipped", "stale_head_skipped",
                       "failed_reserve_no_publication", "positive_dispatch"))
              and launcher.get("publication_head") == launcher.get("remote_head")
              and b.HEX40.fullmatch(launcher.get("execution_head", ""))
              and b.HEX40.fullmatch(launcher.get("publication_head", ""))
              and launcher["execution_head"] != launcher["publication_head"]
              and launcher.get("source") == [dict(path=item["path"], sha256=item["sha256"],
                                                  fixture_sha256=item["sha256"]) for item in targets]
              and type(launcher.get("calls")) is list and len(launcher["calls"]) == 3
              and launcher["calls"][-2:] == [dict(mode=key, head=launcher["execution_head"], fixture_only=True)
                                             for key in ("reserve", "run")]
              and launcher["calls"][0].get("mode") == "reserve"
              and launcher["calls"][0].get("fixture_only") is True
              and b.HEX40.fullmatch(launcher["calls"][0].get("head", "")),
              "actual copied dispatcher and launcher interface proof")
    b.require(type(record["files"]) is list and len(record["files"]) == 5
              and type(publisher.get("files")) is list and len(publisher["files"]) == 4
              and type(launcher.get("files")) is list and len(launcher["files"]) == 3
              and len(b.canonical_bytes(record)) <= MAX_PROBE_BYTES, "complete bounded probe file closure")
    _case_indices(record)
    return record


def _case_indices(record):
    """Bind every claimed refusal/success to a different ordered raw capture."""
    groups = ((record, ("interface",)),
              (record["publisher"], ("stale_head", "wrong_branch", "dirty_tree", "success")),
              (record["publisher"]["launcher"], ("stale", "wrong", "dirty", "reserve_failure", "success")))
    receipt = record["transport"]
    b.require(type(receipt) is dict and set(receipt) == {
              "schema", "policy", "manifest", "command_count", "complete"}
              and receipt["schema"] == "fold-c364-transport-receipt-v1"
              and receipt["policy"] == transport_api.POLICY and receipt["complete"] is True
              and type(receipt["command_count"]) is int and 10 <= receipt["command_count"] <= transport_api.MAX_CALLS,
              "complete subprocess transport closure required")
    indices = []
    for group, names in groups:
        cases = group.get("transport_cases")
        b.require(type(cases) is dict and set(cases) == set(names), "exact transport case names")
        indices.extend(cases[name] for name in names)
    b.require(all(type(index) is int and 0 <= index < receipt["command_count"] for index in indices)
              and indices == sorted(set(indices)), "unique ordered integer transport case indices")
    return indices


def verify_transport_cases(root, record, results):
    """Recheck raw exit/text against each actual target, argument and case claim."""
    root = Path(root).resolve()
    indices = _case_indices(record)
    b.require(type(results) is list and len(results) == record["transport"]["command_count"],
              "all transport results must be reconstructed")
    actual = [index for index, result in enumerate(results) if result["capture"]["protocol"] is not None]
    b.require(actual == indices, "exact complete PowerShell transport case closure")
    names = {Path(item["path"]).name: item["path"] for item in record["files"]}
    b.require("request.json" in names, "probe request required for transport scope")
    parent = Path(b.safe_relative(names["request.json"])).parent
    b.require(parent.parts[0] == "runs" and parent.name == "powershell-probe",
              "transport cases belong to the enclosing attempt")
    work = root / parent
    b.require(record["transport"]["manifest"]["path"] == (parent / "transport/manifest.json").as_posix(),
              "transport receipt belongs to the enclosing probe")
    publisher = record["publisher"]
    launcher = publisher["launcher"]
    pubrepo, launchrepo = work / "publisher-repo", work / "launcher-repo"
    plan = [(root / PROBE_SCRIPT, root,
             dict(Root=str(root), Folder=str(work), ExpectedHead=record["invocation_head"]),
             0, "c364_powershell_interface_probe = PASS", None)]
    for name, expected, code, marker in (
        ("stale_head", "0" * 40, publisher["stale_exit_code"], "Execution HEAD changed"),
        ("wrong_branch", publisher["initial_head"], publisher["wrong_branch_exit_code"], "Unexpected branch"),
        ("dirty_tree", publisher["initial_head"], publisher["dirty_exit_code"], "Tracked tree must be clean"),
        ("success", publisher["initial_head"], 0, "execution_log_publish = PASS"),
    ):
        plan.append((pubrepo / "tools/publish_experiment_log.ps1", pubrepo,
                     dict(ExperimentId="C364", LogPath=str(pubrepo / "runs/probe/execution.log"), ExecutionHead=expected),
                     code, marker, "PUBLISH" if name == "success" else "REJECT"))
    for name, expected, code, marker in (
        ("stale", "0" * 40, 0, "invocation_skipped = STALE_EXPECTED_HEAD"),
        ("wrong", launcher["calls"][0]["head"], 0, "invocation_skipped = WRONG_BRANCH"),
        ("dirty", launcher["calls"][0]["head"], 0, "invocation_skipped = DIRTY_TRACKED_TREE"),
        ("reserve_failure", launcher["calls"][0]["head"], 17, "invocation_skipped = C364_R3_PREFLIGHT_SKIPPED"),
        ("success", launcher["execution_head"], 0, "execution_log_publish = PASS"),
    ):
        plan.append((launchrepo / "tools/invoke_active_v5.ps1", launchrepo, dict(ExpectedHead=expected),
                     code, marker, "LAUNCH" if name == "success" else "SKIP"))
    for index, (script, cwd, parameters, code, marker, mode) in zip(indices, plan, strict=True):
        result = results[index]
        capture = result["capture"]
        protocol = capture["protocol"]
        b.require(type(capture["index"]) is int and capture["index"] == index
                  and capture["isolation"] == "WINDOWS_PRIVATE_HIDDEN_CONSOLE"
                  and protocol["executable"] == record["powershell_executable"]
                  and protocol["script"] == str(script) and protocol["parameters"] == parameters
                  and capture["cwd"] == str(cwd)
                  and type(result["exit_code"]) is int and result["exit_code"] == capture["exit_code"] == code,
                  "transport case actual target, arguments, directory and exit code")
        combined = result["stdout"] + result["stderr"]
        b.require(marker in combined, "transport case expected raw output marker")
        if mode in {"REJECT", "SKIP"}:
            b.require("execution_log_publish = PASS" not in combined,
                      "negative transport case must not publish")
        if mode == "SKIP":
            b.require("execution_log_publish_attempted = False" in result["stdout"],
                      "skipped transport case must not attempt publication")
        if mode == "LAUNCH":
            b.require("fixture_scientific_executed = False" in result["stdout"],
                      "launcher transport success remains a fixture")
        if mode in {"PUBLISH", "LAUNCH"} or mode is None:
            b.require(marker in result["stdout"], "positive transport result comes from stdout")
    interface = results[indices[0]]
    b.require(interface["pid"] == record["interface_process"]["pid"] == record["interface"]["pid"],
              "raw interface transport process identity")
    return indices


def verify_probe_files(root, record, hash_file=b.sha256_file):
    validate_probe_record(record, record["invocation_head"])
    all_files = record["files"] + record["publisher"]["files"] + record["publisher"]["launcher"]["files"]
    verified = b.verify_direct_inputs(root, all_files, hash_file)
    by_name = {Path(item["path"]).name: item["path"] for item in record["files"]}
    b.require(set(by_name) == {"request.json", "interface.json", "python-result.json", "interface.log", "publisher-proof.json"},
              "exact closed probe evidence names")
    parent = Path(by_name["request.json"]).parent
    b.require(parent.parts[0] == "runs" and parent.name == "powershell-probe"
              and all(Path(item["path"]).parent == parent for item in record["files"]),
              "probe files share one exclusive native attempt folder")
    read = lambda name: b.read_json(b.regular_path(root, by_name[name]))
    b.require(read("interface.json") == record["interface"]
              and read("publisher-proof.json") == record["publisher"], "closed probe JSON matches process proof")
    request = read("request.json")
    result = read("python-result.json")
    b.require(set(request) == {"schema", "invocation_head", "version", "python", "arguments", "environment", "targets"}
              and request["schema"] == "fold-c364-powershell-probe-request-v1"
              and request["invocation_head"] == record["invocation_head"]
              and Path(request["python"]).resolve() == Path(sys.executable).resolve()
              and request["version"] == EXPECTED_VERSION and request["arguments"] == PROBE_ARGUMENTS
              and request["environment"] == PROBE_ENVIRONMENT
              and request["targets"] == record["interface"]["targets"]
              and result == dict(arguments=PROBE_ARGUMENTS, environment=PROBE_ENVIRONMENT,
                                 isolated=1, write_bytecode=False, stdout_encoding="utf-8", stderr_encoding="utf-8"),
              "reloaded actual Python interface observation")
    log = b.regular_path(root, by_name["interface.log"]).read_text(encoding="utf-8-sig")
    b.require("C364 日本語 stdout" in log and "C364 日本語 stderr" in log,
              "closed UTF-8 Tee console includes both streams")
    for target in record["interface"]["targets"]:
        b.require(hash_file(b.regular_path(root, target["path"])) == target["sha256"],
                  "AST-probed source changed")
    publisher = record["publisher"]
    publisher_names = ("tools/publish_experiment_log.ps1", "runs/probe/execution.log",
                       "docs/experiment-run-logs/c364/latest.json", "docs/experiment-run-logs/c364/latest.log")
    expected = [(parent / "publisher-repo" / name).as_posix() for name in publisher_names]
    b.require([item["path"] for item in publisher["files"]] == expected,
              "exact actual publisher fixture closure")
    original = b.regular_path(root, expected[1]).read_bytes()
    published = b.regular_path(root, expected[3]).read_bytes()
    metadata = b.read_json(b.regular_path(root, expected[2]))
    b.require(original == published and metadata == publisher["metadata"]
              == dict(schema="fold-experiment-run-log-v1", experiment_id="C364",
                      execution_head=publisher["initial_head"], log_sha256=hashlib.sha256(original).hexdigest(),
                      log_bytes=len(original))
              and hash_file(b.regular_path(root, expected[0])) == publisher["source_sha256"],
              "independently reloaded publisher bytes/metadata/source")
    launcher = publisher["launcher"]
    expected = [(parent / "launcher-repo" / name).as_posix() for name in
                ("runs/fixture-calls.jsonl", "docs/experiment-run-logs/c364/latest.json",
                 "docs/experiment-run-logs/c364/latest.log")]
    b.require([item["path"] for item in launcher["files"]] == expected, "exact launcher fixture closure")
    calls = [b.strict_loads(line) for line in b.regular_path(root, expected[0]).read_text(encoding="utf-8").splitlines()]
    raw = b.regular_path(root, expected[2]).read_bytes()
    meta = b.read_json(b.regular_path(root, expected[1]))
    b.require(calls == launcher["calls"] and meta == dict(schema="fold-experiment-run-log-v1",
              experiment_id="C364", execution_head=launcher["execution_head"],
              log_sha256=hashlib.sha256(raw).hexdigest(), log_bytes=len(raw))
              and "C364 launcher 日本語 transport" in raw.decode("utf-8")
              and "fixture_scientific_executed = False" in raw.decode("utf-8"),
              "independently reloaded launcher argument/order/transport evidence")
    transport = transport_api.verify(root, record["transport"], hash_file)
    verify_transport_cases(root, record, transport)
    return verified
