"""C365 saved-trajectory diagnosis with attempt-local runtime readiness.

Current contracts and actual entrypoint transport precede a single model-free
analysis. A fresh process independently reconstructs saved results; native
source/runtime/parent/output leases are finally reread before completion.
Import performs no scientific work. C364 negative evidence remains unchanged.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import math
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
import c365_runtime_boundary as qualification
from fold_lm.v05_benchmarks import c365_operator_error_diagnostic as science

EXPERIMENT_ID, STAGE, REVISION = science.EXPERIMENT_ID, science.STAGE, science.REVISION
SCIENCE_REVISION = REVISION
SOURCE_ANCHOR = "83f1d35e5933ef7df9872859cd8241a216f1c48b"
REGISTRATION_PATH = "docs/c365-execution-registration.json"
REGISTRATION_SHA = "36b6a0b57f80379415b1ce599e3bfdf08e2db5e9b538274bd32d3e88d32ca469"
RUN_PREFIX = "c365-operator-error-diagnosis-"
ATTEMPT_DIRECTORY = "runs/c365-attempts"
CERTIFICATE_PATH, CERTIFICATE_SHA = qualification.CERTIFICATE_PATH, qualification.CERTIFICATE_SHA
MAX_LOG_BYTES = 64 * 1024 * 1024
MODES = ("reserve", "run", "module", "powershell", "qualify", "science", "verify")
TEST_MODULES = (
    "tests_lm.test_c364_subprocess_transport_r3",
    "tests_lm.test_verification_boundary",
    "tests_lm.test_verification_baseline",
    "tests_lm.test_verification_publication",
    "tests_lm.test_verification_transition",
    "tests_lm.test_v05_c364_factor_graph",
    "tests_lm.test_v05_c364_operator_data",
    "tests_lm.test_v05_c364_local_operator_evidence",
    "tests_lm.test_v05_c365_operator_error_diagnostic",
    "tests_lm.test_v05_c365_execution",
)
NEW_PATHS = (
    "tools/c365_execution.py", "tools/c365_runtime_boundary.py",
    "tools/invoke_c365.ps1", "tools/invoke_active_v6.ps1",
    "fold_lm/v05_benchmarks/c365_operator_error_diagnostic.py",
    "tests_lm/test_v05_c365_operator_error_diagnostic.py",
    "tests_lm/test_v05_c365_execution.py",
    "docs/c365-execution-registration.md", REGISTRATION_PATH,
)


def science_api():
    return science


def evidence_api():
    return science


def registration():
    value = b.read_json(Path(__file__).resolve().parents[1] / REGISTRATION_PATH)
    b.require(b.digest(value) == REGISTRATION_SHA, "C365 registration digest")
    b.require(value["schema"] == "fold-c365-execution-registration-v1"
              and value["experiment_id"] == EXPERIMENT_ID and value["revision"] == REVISION
              and value["scientific_revision"] == SCIENCE_REVISION
              and value["qualification_id"] == qualification.QUALIFICATION_ID
              and value["expected_runtime_sha256"] == qualification.EXPECTED_RUNTIME_SHA
              and value["stage"] == STAGE and value["scientific_execution_automatic_retry"] is False
              and value["science"] == science.specification() and value["source_anchor"] == SOURCE_ANCHOR,
              "C365 registered diagnosis/source/runtime boundary")
    expected_inputs = [dict(path=science.PARENT_FOLDER + "/" + name, bytes=size,
                            sha256=sha, role=Path(name).stem)
                       for name, size, sha in science.PARENT_FILES]
    b.require(value["direct_inputs"] == expected_inputs,
              "complete immutable eight-file C364 parent closure")
    additions = value["allowed_additions"]
    b.require(type(additions) is list and len(additions) == len(set(additions))
              and all(b.safe_relative(p) == p for p in additions)
              and set(NEW_PATHS) <= set(additions), "explicit additive source inventory")
    b.require([g["module"] for g in value["tests"]] == list(TEST_MODULES)
              and value.get("current_test_exclusions") == []
              and type(value["worker_timeout_seconds"]) is int and value["worker_timeout_seconds"] > 0
              and value["max_science_output_bytes"] == science.MAX_SCIENCE_BYTES,
              "complete current modules without exclusions and bounded workers")
    return value


def direct_inputs(root, hash_file=b.sha256_file):
    rows = science.parent_inputs(root, hash_file)
    b.require(rows == registration()["direct_inputs"], "registered C364 parent inputs")
    return rows


def selected_tests(module, expected_ids):
    b.require(type(module) is str and module in TEST_MODULES, "registered current module")
    loaded = list(shared.flatten(unittest.defaultTestLoader.loadTestsFromName(module)))
    ids = [test.id() for test in loaded]
    b.require(loaded and all(type(test).__module__ == module for test in loaded)
              and len(ids) == len(set(ids)) and type(expected_ids) is list and ids == expected_ids,
              "exact complete loader IDs; omission or exclusion forbidden")
    return loaded


def loaded_groups():
    expected = registration()["tests"]
    b.require([g["module"] for g in expected] == list(TEST_MODULES), "ordered current modules")
    actual = [dict(module=g["module"], test_ids=[t.id() for t in selected_tests(g["module"], g["test_ids"])])
              for g in expected]
    ids = [name for group in actual for name in group["test_ids"]]
    b.require(actual == expected and len(ids) == len(set(ids)), "unique complete current test inventory")
    return actual


@contextlib.contextmanager
def no_neural_work():
    """Reject attempted neural work even if a caller catches the first error."""
    import torch
    from unittest.mock import patch
    record = {name: 0 for name in ("model_constructions", "neural_forwards", "backward_calls",
              "gradient_calls", "optimizer_constructions", "optimizer_updates", "parameter_group_changes",
              "checkpoint_reads", "checkpoint_writes")}

    def deny(name):
        def blocked(*args, **kwargs):
            record[name] += 1
            raise ValueError("C365 model-free scope forbids " + name)
        return blocked

    targets = ((torch.nn.Module, "__init__", "model_constructions"),
               (torch.nn.Module, "__call__", "neural_forwards"),
               (torch.Tensor, "backward", "backward_calls"),
               (torch.autograd, "backward", "backward_calls"),
               (torch.autograd, "grad", "gradient_calls"),
               (torch.optim.Optimizer, "__init__", "optimizer_constructions"),
               (torch.optim.Optimizer, "add_param_group", "parameter_group_changes"),
               (torch.optim.Adam, "step", "optimizer_updates"),
               (torch, "load", "checkpoint_reads"), (torch, "save", "checkpoint_writes"))
    with contextlib.ExitStack() as stack:
        for owner, name, counter in targets:
            stack.enter_context(patch.object(owner, name, deny(counter)))
        yield record
        b.require(all(value == 0 for value in record.values()), "attempted neural work in model-free scope")


@contextlib.contextmanager
def diagnostic_scope(configuration=None):
    """Count the one analyzer's numerical calls, separately from parent audits."""
    from unittest.mock import patch
    api = science_api()
    analyze, exact, finalize = api.analyze_parent, api.graph.exact_log_boundary, api.parent_data.finalize
    record = dict(analysis_calls=0, conditional_oracle_calls=0, final_queries=0, no_neural_work=None)

    def counted_exact(*args, **kwargs):
        record["conditional_oracle_calls"] += 1
        return exact(*args, **kwargs)

    def counted_finalize(*args, **kwargs):
        record["final_queries"] += 1
        return finalize(*args, **kwargs)

    def counted_analysis(*args, **kwargs):
        record["analysis_calls"] += 1
        b.require(record["analysis_calls"] == 1, "exactly one registered diagnostic analysis")
        with patch.object(api.graph, "exact_log_boundary", counted_exact), \
                patch.object(api.parent_data, "finalize", counted_finalize):
            return analyze(*args, **kwargs)

    with no_neural_work() as observed, patch.object(api, "analyze_parent", counted_analysis):
        record["no_neural_work"] = observed
        yield record
        bind_observed_work(record, api.expected_work(configuration), configuration)


def bind_observed_work(record, work, configuration=None):
    expected = science.expected_work(configuration)
    b.require(work == expected and set(record) == {"analysis_calls", "conditional_oracle_calls",
              "final_queries", "no_neural_work"} and record["analysis_calls"] == 1
              and record["conditional_oracle_calls"] == expected["conditional_oracle_calls"]
              and record["final_queries"] == expected["repair_queries"] + expected["exact_reference_queries"],
              "actual one-analysis numerical work differs from registered diagnostic work")
    zero_names = {"model_constructions", "neural_forwards", "backward_calls", "gradient_calls",
                 "optimizer_constructions", "optimizer_updates", "parameter_group_changes",
                 "checkpoint_reads", "checkpoint_writes"}
    b.require(type(record["no_neural_work"]) is dict and set(record["no_neural_work"]) == zero_names
              and all(type(v) is int and v == 0 for v in record["no_neural_work"].values())
              and all(type(record[k]) is int for k in ("analysis_calls", "conditional_oracle_calls", "final_queries")),
              "observed model-free execution and typed actual numerical counts")


def science_file_names():
    return set(science.science_file_names())


def validate_science_receipt(root, folder, head, receipt, hash_file=b.sha256_file):
    fields = {"schema", "experiment_id", "revision", "invocation_head", "specification_sha256",
              "parent_inputs", "parent_execution_head", "parent_publication", "summary", "summary_sha256",
              "files", "work", "science_seconds"}
    b.require(type(receipt) is dict and set(receipt) == fields
              and receipt["schema"] == "fold-c365-science-receipt-v1"
              and receipt["experiment_id"] == EXPERIMENT_ID and receipt["revision"] == SCIENCE_REVISION
              and receipt["invocation_head"] == head
              and receipt["specification_sha256"] == b.digest(science.specification())
              and receipt["parent_inputs"] == direct_inputs(root, hash_file)
              and receipt["parent_execution_head"] == science.PARENT_EXECUTION_HEAD
              and receipt["parent_publication"] == science.PARENT_PUBLICATION
              and type(receipt["science_seconds"]) in (int, float)
              and math.isfinite(receipt["science_seconds"]) and receipt["science_seconds"] >= 0,
              "bounded native diagnostic receipt identity and parent binding")
    summary = receipt["summary"]
    b.require(summary["experiment_id"] == EXPERIMENT_ID and summary["revision"] == SCIENCE_REVISION
              and summary["invocation_head"] == head and summary["test_fixture"] is False
              and summary["specification_sha256"] == receipt["specification_sha256"]
              and summary["parent_inputs"] == receipt["parent_inputs"]
              and summary["status"] == "COMPLETE" and summary["scientific_execution_valid"] is True
              and b.digest(summary) == receipt["summary_sha256"]
              and summary["work"] == receipt["work"] == science.expected_work(),
              "model-free diagnostic summary/work identity")
    output = Path(folder) / "science"
    prefix = output.relative_to(Path(root)).as_posix() + "/"
    rows = receipt["files"]
    b.require(type(rows) is list and len(rows) == len(science_file_names())
              and {r["path"] for r in rows} == {prefix + name for name in science_file_names()},
              "exact diagnostic output paths")
    b.verify_direct_inputs(root, rows, hash_file)
    path = b.regular_path(root, prefix + "receipt.json")
    b.require(path.stat().st_size <= science.MAX_PUBLIC_SUMMARY_BYTES
              and hash_file(path) == b.digest(receipt) and b.read_json(path) == receipt,
              "canonical saved diagnostic receipt")
    b.require(hash_file(output / "summary.json") == receipt["summary_sha256"], "saved summary bytes")
    actual = {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file() or p.is_symlink()}
    b.require(actual == science_file_names() | {"receipt.json"}
              and sum(r["bytes"] for r in rows) + path.stat().st_size <= science.MAX_SCIENCE_BYTES,
              "complete bounded diagnostic closure")
    return rows + [b.descriptor(root, path, "c365-science-receipt", hash_file)]


def science_worker(root, folder, head, context_sha, qualification_sha):
    context, identity = worker_context(root, folder, head, context_sha)
    require_runtime_readiness(root, folder, context, context_sha, qualification_sha)
    with diagnostic_scope() as observed:
        receipt = science_api().run(root, folder / "science", head, emit=emit)
    bind_observed_work(observed, receipt["work"])
    validate_science_receipt(root, folder, head, receipt)
    _, after = worker_context(root, folder, head, context_sha)
    b.require(after == identity, "diagnostic worker runtime changed")
    close_worker(folder, "science-worker.json", identity, context_sha,
                 dict(receipt=receipt, receipt_sha256=b.digest(receipt), observed_work=observed))


def emit(name, value):
    print(name + " = " + b.canonical_bytes(value).decode("utf-8").rstrip(), flush=True)


def preserve_source(root, head):
    b.git(root, "merge-base", "--is-ancestor", SOURCE_ANCHOR, head)
    old = {p: oid for p, oid in b.tree_blobs(root, SOURCE_ANCHOR).items() if not b.mutable_control(p)}
    current = b.tree_blobs(root, head)
    b.require(all(current.get(p) == oid for p, oid in old.items()), "accepted source changed")


def active_guard(root, head):
    registration()
    b.guard_tree(root, head)
    preserve_source(root, head)
    text = (Path(root) / "docs/experiment-ledger-and-handoff.md").read_text(encoding="utf-8")
    sections = re.findall(r"(?ms)^## Formal state\s+(.*?)(?=^## |\Z)", text)
    b.require(len(sections) == 1, "unique Formal state")
    active = re.findall(r"\bC(\d{3}) ACTIVE\b(?: / ([A-Z ]+))?", sections[0])
    b.require([(n, s.strip()) for n, s in active] == [("365", "NOT YET JUDGED")],
              "C365 uniquely ACTIVE / NOT YET JUDGED required")
    revisions = re.findall(r"(?m)^c365_execution_revision = (\S+)\s*$", sections[0])
    b.require(revisions == [REVISION], "unique C365-R0 execution revision required")
    reviews = re.findall(r"(?m)^c365_post_authoring_review = (\S+)\s*$", sections[0])
    heads = re.findall(r"(?m)^c365_reviewed_source_head = ([0-9a-f]{40})\s*$", sections[0])
    b.require(reviews == ["PASS"] and len(heads) == 1, "C365 independent source review required")
    b.review_bridge(root, head, heads[0])
    return heads[0]


def consumer_pins(root, head):
    tree = b.tree_blobs(root, head)
    names = sorted(set(registration()["allowed_additions"]) | set(b.NON_BASELINE_CONSUMER_FILES))
    b.require(all(name in tree for name in names), "complete explicit consumer pins")
    return {name: tree[name] for name in names}


def folder_contract(root, folder):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    b.require(folder.parent == root / "runs" and re.fullmatch(RUN_PREFIX + r"[0-9a-f]{32}", folder.name),
              "registered exclusive C365 folder")
    for path in (root / "runs", root / ATTEMPT_DIRECTORY, folder):
        b.require(not path.is_symlink() and not (hasattr(path, "is_junction") and path.is_junction()),
                  "linked C365 attempt path")
    return folder


def attempt_path(root, head):
    b.require(type(head) is str and b.HEX40.fullmatch(head), "attempt HEAD")
    return Path(root).resolve() / ATTEMPT_DIRECTORY / (head + ".json")


def preflight(root, head, folder):
    root = Path(root).resolve()
    folder = folder_contract(root, folder)
    reviewed = active_guard(root, head)
    b.require(not folder.exists() and not (root / ATTEMPT_DIRECTORY).exists(), "C365 attempt exists; no automatic retry")
    identity = b.native_runtime_identity()
    b.require(Path(sys.executable).resolve() == (root / ".venv-py31315/Scripts/python.exe").resolve(),
              "registered native interpreter required")
    path = b.regular_path(root, CERTIFICATE_PATH)
    b.require(path.stat().st_size <= b.MAX_CERTIFICATE_BYTES and b.sha256_file(path) == CERTIFICATE_SHA,
              "accepted certificate bytes")
    certificate = b.validate_certificate(b.read_json(path))
    b.require(identity == certificate["runtime"]["identity"], "unchanged Q1 CPU runtime required")
    direct_inputs(root)
    # The deciding parent cache repeats qualification under held native leases.
    return reviewed


def attempt_record(root, head, folder):
    return dict(schema="fold-c365-attempt-v1", invocation_head=head, experiment_id=EXPERIMENT_ID,
                revision=REVISION, folder=folder.relative_to(Path(root).resolve()).as_posix(),
                registration_sha256=REGISTRATION_SHA, automatic_retry=False)


def claim_attempt(root, head, folder):
    root, folder = Path(root).resolve(), folder_contract(root, folder)
    path = attempt_path(root, head)
    b.require(not (root / ATTEMPT_DIRECTORY).exists() and not folder.exists(), "exclusive C365 attempt already used")
    (root / ATTEMPT_DIRECTORY).mkdir(parents=True, exist_ok=False)
    value = attempt_record(root, head, folder)
    b.write_new_json(path, value)
    folder.mkdir(exist_ok=False)
    return value


def check_attempt(root, head, folder):
    folder = folder_contract(root, folder)
    path = attempt_path(root, head).relative_to(Path(root).resolve()).as_posix()
    value = b.read_json(b.regular_path(root, path))
    b.require(value == attempt_record(root, head, folder) and folder.is_dir(), "reserved attempt binding")
    return value


def execute_current_tests(module, expected_ids):
    """Execute all selected IDs with the unchanged shared start/success tracker."""
    selected = selected_tests(module, expected_ids)
    result = unittest.TextTestRunner(verbosity=1, resultclass=shared.TrackingResult).run(unittest.TestSuite(selected))
    return dict(tests=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped),
                expected_failures=len(result.expectedFailures), unexpected_successes=len(result.unexpectedSuccesses),
                successful=result.wasSuccessful(), started_ids=result.started_ids, success_ids=result.success_ids)


def fresh_command(root, folder, head, mode, context_sha, *, index=None, execution_sha=None,
                  qualification_sha=None):
    b.require(mode in ("module", "powershell", "qualify", "science", "verify") and type(context_sha) is str
              and b.HEX64.fullmatch(context_sha) and type(head) is str and b.HEX40.fullmatch(head), "fresh worker identity")
    b.require((type(index) is int and 0 <= index < len(TEST_MODULES)) if mode == "module" else index is None,
              "current module index only")
    b.require((type(execution_sha) is str and b.HEX64.fullmatch(execution_sha))
              if mode in ("qualify", "verify") else execution_sha is None, "verification candidate hash")
    b.require((type(qualification_sha) is str and b.HEX64.fullmatch(qualification_sha))
              if mode in ("science", "verify") else qualification_sha is None,
              "science requires scoped runtime readiness hash")
    command = [sys.executable, "-I", "-B", "-X", "faulthandler", "-X",
               "pycache_prefix=" + str(Path(folder) / "unused-bytecode" / (mode + "-" + str(index))),
               "-u", str(Path(root) / "tools/c365_execution.py"), "--root", str(root), "--folder", str(folder),
               "--expected-head", head, "--mode", mode, "--context-sha256", context_sha]
    if index is not None:
        command += ["--index", str(index)]
    if execution_sha is not None:
        command += ["--execution-sha256", execution_sha]
    if qualification_sha is not None:
        command += ["--qualification-sha256", qualification_sha]
    return command


def run_worker(root, command, logfile, label):
    """One child; only complete lines reach the publisher beside heartbeats.

    Escaped bytes are display diagnostics only. The raw log is retained, and
    read_worker strictly decodes that raw log before accepting any proof.
    """
    started, heartbeat, pending = time.monotonic(), time.monotonic() + 10, b""
    timeout = registration()["worker_timeout_seconds"]
    with Path(logfile).open("xb") as output:
        process = subprocess.Popen(command, cwd=root, stdout=output, stderr=subprocess.STDOUT,
                                   env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        try:
            with Path(logfile).open("rb") as live:
                while True:
                    pending += live.read()
                    b.require(live.tell() <= MAX_LOG_BYTES, "bounded worker console log")
                    split = pending.rfind(b"\n")
                    if split >= 0:
                        print(pending[:split + 1].decode("utf-8", errors="backslashreplace"), end="", flush=True)
                        pending = pending[split + 1:]
                    now = time.monotonic()
                    b.require(now - started <= timeout, "C365 worker timeout")
                    if process.poll() is not None:
                        pending += live.read()
                        b.require(live.tell() <= MAX_LOG_BYTES, "bounded completed worker log")
                        if pending:
                            print(pending.decode("utf-8", errors="backslashreplace"), end="" if pending.endswith(b"\n") else "\n", flush=True)
                        break
                    if now >= heartbeat:
                        emit("c365_heartbeat", dict(phase=label, seconds=round(now - started, 3)))
                        heartbeat = now + 10
                    time.sleep(.1)
        except BaseException:
            shared.stop_process_tree(process)
            raise
    emit("c365_process_exit", dict(phase=label, launcher_pid=process.pid, exit_code=process.returncode,
                                    seconds=round(time.monotonic() - started, 6)))
    b.require(process.returncode == 0, "C365 worker failed; retain attempt; no automatic retry: " + label)
    return process.pid


def worker_context(root, folder, head, sha):
    active_guard(root, head)
    check_attempt(root, head, folder)
    b.require(type(sha) is str and b.HEX64.fullmatch(sha) and b.sha256_file(folder / "context.json") == sha,
              "worker context hash")
    context = b.read_json(folder / "context.json")
    b.require(b.digest(context) == sha and context["schema"] == "fold-c365-context-v1"
              and context["invocation_head"] == head and context["registration_sha256"] == REGISTRATION_SHA
              and context["execution_revision"] == REVISION and context["scientific_revision"] == SCIENCE_REVISION
              and context["source_pins"] == b.tree_blobs(root, head)
              and b.source_snapshot(root, head) == context["source"], "worker source/context identity")
    identity = shared.phase_identity(head)
    b.require(identity["runtime_identity_sha256"] == b.digest(context["runtime"]["identity"])
              and direct_inputs(root) == context["direct_inputs"], "worker runtime/input identity")
    return context, identity


def close_worker(folder, filename, identity, context_sha, payload):
    proof = dict(schema="fold-c365-worker-v1", identity=identity, context_sha256=context_sha, payload=payload)
    b.require(len(b.canonical_bytes(proof)) <= science.MAX_PUBLIC_SUMMARY_BYTES, "bounded worker proof")
    path = folder / filename
    b.write_new_json(path, proof)
    emit("c365_worker_record", dict(path=filename, sha256=b.sha256_file(path), record=proof))
    return proof


def read_worker(folder, filename, launcher_pid, context, context_sha, hash_file=b.sha256_file):
    path = b.regular_path(folder, filename)
    b.require(path.stat().st_size <= science.MAX_PUBLIC_SUMMARY_BYTES, "bounded saved worker proof")
    expected = hash_file(path)
    proof = b.read_json(path)
    b.require(set(proof) == {"schema", "identity", "context_sha256", "payload"}
              and expected == b.digest(proof) and proof["schema"] == "fold-c365-worker-v1"
              and proof["context_sha256"] == context_sha, "closed worker canonical proof")
    shared.check_phase_identity(proof["identity"], context["invocation_head"], context["runtime"], launcher_pid)
    log = b.regular_path(folder, str(Path(filename).with_suffix(".log")))
    b.require(log.stat().st_size <= MAX_LOG_BYTES, "bounded saved worker console")
    before = hash_file(log)
    raw = log.read_bytes()
    b.require(hashlib.sha256(raw).hexdigest() == before, "worker console changed while reading")
    prefix = "c365_worker_record = "
    markers = [b.strict_loads(line[len(prefix):]) for line in raw.decode("utf-8").splitlines()
               if line.startswith(prefix)]
    b.require(markers == [dict(path=filename, sha256=expected, record=proof)], "unique worker console/proof binding")
    return proof


def module_worker(root, folder, head, context_sha, index):
    _, identity = worker_context(root, folder, head, context_sha)
    groups = loaded_groups()
    b.require(type(index) is int and 0 <= index < len(groups), "current module index")
    group = groups[index]
    result = execute_current_tests(group["module"], group["test_ids"])
    b.check_test_result(result, group["test_ids"])
    _, after = worker_context(root, folder, head, context_sha)
    b.require(after == identity, "current test worker runtime changed")
    close_worker(folder, f"module-{index:02d}.json", identity, context_sha, dict(index=index, group=group, result=result))


def prepared_context(context):
    """Rebuild the exact qualification input without duplicating runtime in JSON."""
    return dict(context["qualification"], source=context["source"], runtime=context["runtime"])


def verify_test_proofs(folder, records, context, context_sha, hash_file=b.sha256_file):
    groups = loaded_groups()
    b.require(type(records) is list and len(records) == len(groups), "complete current test proof inventory")
    for index, record in enumerate(records):
        b.require(type(record) is dict and set(record) == {"pid", "log", "log_sha256", "proof_sha256"},
                  "exact current module proof descriptor")
        filename = f"module-{index:02d}.json"
        proof = read_worker(folder, filename, record["pid"], context, context_sha, hash_file)
        b.require(proof["payload"]["index"] == index and proof["payload"]["group"] == groups[index],
                  "current test group binding")
        b.check_test_result(proof["payload"]["result"], groups[index]["test_ids"])
        b.require(record["log"] == f"module-{index:02d}.log"
                  and hash_file(folder / record["log"]) == record["log_sha256"]
                  and hash_file(folder / filename) == record["proof_sha256"], "current proof/log bytes")
    return groups


def powershell_worker(root, folder, head, context_sha):
    _, identity = worker_context(root, folder, head, context_sha)
    probe = qualification.native_powershell_probe(root, folder, head)
    qualification.validate_probe_record(probe, head)
    qualification.verify_probe_files(root, probe)
    _, after = worker_context(root, folder, head, context_sha)
    b.require(after == identity, "PowerShell interface worker runtime changed")
    close_worker(folder, "powershell-interface.json", identity, context_sha, dict(probe=probe))


def verify_qualification_candidate(root, folder, candidate, context, context_sha, hash_file=b.sha256_file):
    b.require(type(candidate) is dict and set(candidate) == {
                  "schema", "qualification_id", "execution_revision", "invocation_head", "context_sha256",
                  "tests", "powershell"}
              and candidate["schema"] == "fold-c365-runtime-qualification-candidate-v1"
              and candidate["qualification_id"] == "C365-DIAGNOSTIC-RUNTIME-1"
              and candidate["execution_revision"] == REVISION
              and candidate["invocation_head"] == context["invocation_head"]
              and candidate["context_sha256"] == context_sha, "scoped qualification candidate identity")
    groups = verify_test_proofs(folder, candidate["tests"], context, context_sha, hash_file)
    record = candidate["powershell"]
    b.require(type(record) is dict and set(record) == {"pid", "log", "log_sha256", "proof_sha256"}
              and record["log"] == "powershell-interface.log", "exact PowerShell probe proof descriptor")
    proof = read_worker(folder, "powershell-interface.json", record["pid"], context, context_sha, hash_file)
    b.require(set(proof["payload"]) == {"probe"}
              and hash_file(folder / record["log"]) == record["log_sha256"]
              and hash_file(folder / "powershell-interface.json") == record["proof_sha256"],
              "PowerShell probe process/log proof binding")
    probe = proof["payload"]["probe"]
    qualification.validate_probe_record(probe, context["invocation_head"])
    qualification.verify_probe_files(root, probe, hash_file)
    return groups, probe


def qualification_payload(candidate_sha, context, groups, probe):
    return dict(qualification_id="C365-DIAGNOSTIC-RUNTIME-1", qualification_candidate_sha256=candidate_sha,
                status="VERIFIED_FOR_THIS_ATTEMPT", scope="THIS_ATTEMPT",
                acceptance="PENDING_EXTERNAL_REVIEW", reusable_certificate=False,
                execution_revision=REVISION, runtime_sha256=b.digest(context["runtime"]),
                current_tests=sum(len(g["test_ids"]) for g in groups), current_test_modules=len(groups),
                native_powershell_probe_sha256=b.digest(probe), historical_tests_reexecuted=False,
                historical_test_results_promoted_to_new_runtime=False,
                model_constructions=0, optimizer_constructions=0, backward_calls=0, neural_forwards=0)


def qualification_worker(root, folder, head, context_sha, execution_sha):
    context, identity = worker_context(root, folder, head, context_sha)
    b.require(type(execution_sha) is str and b.HEX64.fullmatch(execution_sha), "qualification candidate digest")
    with shared.locked_cache(root, folder, "c365-qualification-verifier") as cache:
        b.require(cache.sha(folder / "context.json") == context_sha
                  and cache.sha(folder / "qualification-candidate.json") == execution_sha,
                  "leased qualification context/candidate")
        candidate = b.read_json(folder / "qualification-candidate.json")
        b.require(b.digest(candidate) == execution_sha, "canonical qualification candidate")
        with no_neural_work():
            checked = qualification.prepare_context(root, head, registration()["allowed_additions"],
                                                    consumer_pins(root, head), cache.sha)
            b.require(checked == prepared_context(context), "fresh qualification source/runtime/input equality")
            b.require(direct_inputs(root, cache.sha) == context["direct_inputs"],
                      "fresh qualification holds and rereads all eight parent inputs")
            groups, probe = verify_qualification_candidate(root, folder, candidate, context, context_sha, cache.sha)
        b.require(b.native_runtime_identity() == context["runtime"]["identity"], "qualification verifier CPU identity")
        active_guard(root, head)
    # This is a within-attempt readiness proof, not an accepted reusable certificate.
    close_worker(folder, "runtime-qualification.json", identity, context_sha,
                 qualification_payload(execution_sha, context, groups, probe))


def require_runtime_readiness(root, folder, context, context_sha, readiness_sha, hash_file=b.sha256_file):
    b.require(type(readiness_sha) is str and b.HEX64.fullmatch(readiness_sha), "explicit runtime readiness digest")
    path = b.regular_path(folder, "runtime-readiness.json")
    b.require(path.stat().st_size <= science.MAX_PUBLIC_SUMMARY_BYTES and hash_file(path) == readiness_sha,
              "runtime readiness bytes")
    value = b.read_json(path)
    b.require(type(value) is dict and set(value) == {"schema", "qualification_id", "invocation_head", "context_sha256",
                  "candidate_sha256", "verification_pid", "verification_sha256", "verification_log_sha256"}
              and b.digest(value) == readiness_sha and value["schema"] == "fold-c365-runtime-readiness-v1"
              and value["qualification_id"] == "C365-DIAGNOSTIC-RUNTIME-1"
              and value["invocation_head"] == context["invocation_head"] and value["context_sha256"] == context_sha,
              "runtime readiness identity")
    b.require(hash_file(folder / "qualification-candidate.json") == value["candidate_sha256"],
              "readiness candidate bytes")
    candidate = b.read_json(folder / "qualification-candidate.json")
    b.require(b.digest(candidate) == value["candidate_sha256"], "readiness canonical candidate")
    groups, probe = verify_qualification_candidate(root, folder, candidate, context, context_sha, hash_file)
    proof = read_worker(folder, "runtime-qualification.json", value["verification_pid"], context, context_sha, hash_file)
    b.require(hash_file(folder / "runtime-qualification.json") == value["verification_sha256"]
              and hash_file(folder / "runtime-qualification.log") == value["verification_log_sha256"]
              and proof["payload"] == qualification_payload(value["candidate_sha256"], context, groups, probe),
              "fresh complete runtime readiness proof required before science")
    return value


def verify_proofs(root, folder, candidate, context, context_sha, hash_file=b.sha256_file):
    b.require(candidate["schema"] == "fold-c365-candidate-v1" and candidate["context_sha256"] == context_sha
              and candidate["invocation_head"] == context["invocation_head"], "complete candidate/process identity")
    require_runtime_readiness(root, folder, context, context_sha, candidate["runtime_readiness_sha256"], hash_file)
    qualification_candidate = b.read_json(folder / "qualification-candidate.json")
    b.require(candidate["tests"] == qualification_candidate["tests"], "science requires the qualified current proofs")
    verify_test_proofs(folder, candidate["tests"], context, context_sha, hash_file)
    record = candidate["science"]
    proof = read_worker(folder, "science-worker.json", record["pid"], context, context_sha, hash_file)
    b.require(record["log"] == "science-worker.log" and hash_file(folder / record["log"]) == record["log_sha256"]
              and hash_file(folder / "science-worker.json") == record["proof_sha256"]
              and proof["payload"]["receipt_sha256"] == b.digest(proof["payload"]["receipt"]), "science process proof/log binding")
    bind_observed_work(proof["payload"]["observed_work"], proof["payload"]["receipt"]["work"])
    return proof["payload"]["receipt"]


def verify_worker(root, folder, head, context_sha, execution_sha, qualification_sha):
    context, identity = worker_context(root, folder, head, context_sha)
    b.require(type(execution_sha) is str and b.HEX64.fullmatch(execution_sha)
              and b.sha256_file(folder / "execution-candidate.json") == execution_sha, "independent candidate bytes")
    candidate = b.read_json(folder / "execution-candidate.json")
    b.require(b.digest(candidate) == execution_sha, "canonical independent candidate")
    with shared.locked_cache(root, folder, "c365-verifier") as cache:
        b.require(cache.sha(folder / "context.json") == context_sha
                  and cache.sha(folder / "execution-candidate.json") == execution_sha, "leased context/candidate")
        with no_neural_work():
            checked = qualification.prepare_context(root, head, registration()["allowed_additions"],
                                                    consumer_pins(root, head), cache.sha)
        b.require(checked == prepared_context(context), "saved verifier complete source/runtime/input equality")
        b.require(candidate["runtime_readiness_sha256"] == qualification_sha
                  and direct_inputs(root, cache.sha) == context["direct_inputs"], "saved verifier readiness/input binding")
        receipt = verify_proofs(root, folder, candidate, context, context_sha, cache.sha)
        outputs = validate_science_receipt(root, folder, head, receipt, cache.sha)
        b.require(outputs == candidate["science_outputs"], "saved output receipt inventory")
        with diagnostic_scope() as observed:
            summary = evidence_api().verify_outputs(root, folder / "science", head)
        bind_observed_work(observed, summary["work"])
        b.require(summary == receipt["summary"], "independent recomputed summary differs")
        b.require(b.native_runtime_identity() == context["runtime"]["identity"], "saved verifier CPU runtime changed")
        active_guard(root, head)
    # This proof is emitted only after the independent lease cache final reread.
    close_worker(folder, "independent-verification.json", identity, context_sha,
                 dict(execution_sha256=execution_sha, runtime_readiness_sha256=qualification_sha,
                      scientific_summary=summary, observed_work=observed))


def run(root, folder, head):
    root, folder = Path(root).resolve(), folder_contract(root, folder)
    reviewed = active_guard(root, head)
    check_attempt(root, head, folder)
    b.write_new_json(folder / "execution-started.json", dict(invocation_head=head, experiment_id=EXPERIMENT_ID,
                                                           execution_revision=REVISION))
    started = time.monotonic()
    with shared.locked_cache(root, folder, "c365-parent") as cache:
        prepared = qualification.prepare_context(root, head, registration()["allowed_additions"],
                                                 consumer_pins(root, head), cache.sha)
        source, runtime = prepared["source"], prepared["runtime"]
        inputs = direct_inputs(root, cache.sha)
        cache.sha(attempt_path(root, head))
        cache.sha(folder / "execution-started.json")
        context = dict(schema="fold-c365-context-v1", invocation_head=head, reviewed_source_head=reviewed,
                       execution_revision=REVISION, scientific_revision=SCIENCE_REVISION,
                       registration_sha256=REGISTRATION_SHA, source=source, source_pins=b.tree_blobs(root, head),
                       runtime=runtime, direct_inputs=inputs,
                       qualification={k: v for k, v in prepared.items() if k not in {"source", "runtime"}})
        b.write_new_json(folder / "context.json", context)
        context_sha = cache.sha(folder / "context.json")
        emit("c365_context", dict(sha256=context_sha, direct_inputs=inputs, execution_revision=REVISION,
             scientific_revision=SCIENCE_REVISION, runtime_sha256=b.digest(runtime), qualification_id="C365-DIAGNOSTIC-RUNTIME-1",
             historical_tests_reexecuted=False, historical_test_results_promoted_to_new_runtime=False,
             q1_scope="HISTORICAL_EVIDENCE_ONLY"))
        groups = loaded_groups()
        emit("c365_current_test_scope", dict(exclusions=[],
             registered_modules=list(TEST_MODULES), prior_c364_full_suite_reexecuted=False,
             historical_results_promoted_to_current=False))
        candidate = dict(schema="fold-c365-candidate-v1", invocation_head=head, context_sha256=context_sha, tests=[])
        active_guard(root, head)
        emit("c365_phase", dict(phase="native-powershell-interface", qualification_id="C365-DIAGNOSTIC-RUNTIME-1"))
        name = "powershell-interface.log"
        pid = run_worker(root, fresh_command(root, folder, head, "powershell", context_sha), folder / name, name)
        probe_proof = read_worker(folder, "powershell-interface.json", pid, context, context_sha, cache.sha)
        qualification.validate_probe_record(probe_proof["payload"]["probe"], head)
        qualification.verify_probe_files(root, probe_proof["payload"]["probe"], cache.sha)
        powershell_record = dict(pid=pid, log=name, log_sha256=cache.sha(folder / name),
                                 proof_sha256=cache.sha(folder / "powershell-interface.json"))
        for index, group in enumerate(groups):
            active_guard(root, head)
            name = f"module-{index:02d}.log"
            emit("c365_phase", dict(phase="current-tests", module=group["module"], count=len(group["test_ids"])))
            pid = run_worker(root, fresh_command(root, folder, head, "module", context_sha, index=index), folder / name, name)
            proof = read_worker(folder, f"module-{index:02d}.json", pid, context, context_sha, cache.sha)
            b.require(proof["payload"]["index"] == index and proof["payload"]["group"] == group, "current module ordering")
            b.check_test_result(proof["payload"]["result"], group["test_ids"])
            candidate["tests"].append(dict(pid=pid, log=name, log_sha256=cache.sha(folder / name),
                                            proof_sha256=cache.sha(folder / f"module-{index:02d}.json")))
        q_candidate = dict(schema="fold-c365-runtime-qualification-candidate-v1", qualification_id="C365-DIAGNOSTIC-RUNTIME-1",
                           execution_revision=REVISION, invocation_head=head, context_sha256=context_sha,
                           tests=candidate["tests"], powershell=powershell_record)
        verify_qualification_candidate(root, folder, q_candidate, context, context_sha, cache.sha)
        b.write_new_json(folder / "qualification-candidate.json", q_candidate)
        q_candidate_sha = cache.sha(folder / "qualification-candidate.json")
        emit("c365_phase", dict(phase="fresh-runtime-qualification-verifier", qualification_id="C365-DIAGNOSTIC-RUNTIME-1"))
        name = "runtime-qualification.log"
        pid = run_worker(root, fresh_command(root, folder, head, "qualify", context_sha,
                         execution_sha=q_candidate_sha), folder / name, name)
        q_verified = read_worker(folder, "runtime-qualification.json", pid, context, context_sha, cache.sha)
        b.require(q_verified["payload"] == qualification_payload(q_candidate_sha, context, groups,
                  probe_proof["payload"]["probe"]), "complete fresh qualification verifier proof")
        readiness = dict(schema="fold-c365-runtime-readiness-v1", qualification_id="C365-DIAGNOSTIC-RUNTIME-1",
                         invocation_head=head, context_sha256=context_sha, candidate_sha256=q_candidate_sha,
                         verification_pid=pid, verification_sha256=cache.sha(folder / "runtime-qualification.json"),
                         verification_log_sha256=cache.sha(folder / name))
        b.write_new_json(folder / "runtime-readiness.json", readiness)
        readiness_sha = cache.sha(folder / "runtime-readiness.json")
        require_runtime_readiness(root, folder, context, context_sha, readiness_sha, cache.sha)
        candidate["runtime_readiness_sha256"] = readiness_sha
        emit("c365_runtime_readiness_record", dict(record=readiness, sha256=readiness_sha,
             verification=q_verified["payload"], acceptance="PENDING_EXTERNAL_REVIEW", reusable_certificate=False))
        active_guard(root, head)
        emit("c365_phase", dict(phase="science", registered_work=science.expected_work(),
                                 runtime_readiness_sha256=readiness_sha, next="fresh-saved-only-verifier"))
        name = "science-worker.log"
        science_started = time.monotonic()
        pid = run_worker(root, fresh_command(root, folder, head, "science", context_sha,
                         qualification_sha=readiness_sha), folder / name, name)
        science_process_seconds = time.monotonic() - science_started
        proof = read_worker(folder, "science-worker.json", pid, context, context_sha, cache.sha)
        receipt = proof["payload"]["receipt"]
        bind_observed_work(proof["payload"]["observed_work"], receipt["work"])
        candidate["science"] = dict(pid=pid, log=name, log_sha256=cache.sha(folder / name),
                                    proof_sha256=cache.sha(folder / "science-worker.json"))
        candidate["science_outputs"] = validate_science_receipt(root, folder, head, receipt, cache.sha)
        verify_proofs(root, folder, candidate, context, context_sha, cache.sha)
        b.write_new_json(folder / "execution-candidate.json", candidate)
        candidate_sha = cache.sha(folder / "execution-candidate.json")
        name = "independent-verification.log"
        pid = run_worker(root, fresh_command(root, folder, head, "verify", context_sha,
                         execution_sha=candidate_sha, qualification_sha=readiness_sha), folder / name, name)
        verified = read_worker(folder, "independent-verification.json", pid, context, context_sha, cache.sha)
        payload = verified["payload"]
        b.require(payload["execution_sha256"] == candidate_sha and payload["runtime_readiness_sha256"] == readiness_sha
                  and payload["scientific_summary"] == receipt["summary"],
                  "fresh zero-model saved verification")
        bind_observed_work(payload["observed_work"], receipt["work"])
        verification_sha = cache.sha(folder / "independent-verification.json")
        verification_log_sha = cache.sha(folder / name)
        b.require(b.native_runtime_identity() == context["runtime"]["identity"], "parent current CPU runtime changed")
        active_guard(root, head)
        # Parent leases cover qualification, science and verification; exit rereads all bytes.
    active_guard(root, head)
    result = verified["payload"]["scientific_summary"]
    summary = dict(schema="fold-c365-execution-summary-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
                   revision=REVISION, scientific_revision=SCIENCE_REVISION, commit_sha=head,
                   scientific_execution_valid=True, status=result["status"], scientific_result=result,
                   context_sha256=context_sha, registration_sha256=REGISTRATION_SHA,
                   source_tree=source["tree"], candidate_sha256=candidate_sha, verification_sha256=verification_sha,
                   verification_log_sha256=verification_log_sha, direct_inputs=inputs,
                   parent_artifacts_consumed=True, parent_models_loaded=0,
                   parent_model_records_used_for="integrity metadata only", external_dataset_consumed=False,
                   current_tests=sum(len(g["test_ids"]) for g in groups), current_test_modules=len(groups),
                   current_test_exclusions=[], prior_c364_full_suite_reexecuted=False,
                   science_processes=1, saved_verifier_processes=1, runtime_qualification_verifier_processes=1,
                   trained_owners=science.expected_work()["optimizer_constructions"],
                   training_updates=science.expected_work()["optimizer_updates"],
                   science_receipt_sha256=b.digest(receipt), observed_work=proof["payload"]["observed_work"],
                   saved_verifier_observed_work=payload["observed_work"],
                   science_seconds=receipt["science_seconds"], science_process_seconds=science_process_seconds,
                   elapsed_seconds=time.monotonic() - started, gate_f_candidate=False, production_adoption=False,
                   runtime_qualification=dict(qualification_id="C365-DIAGNOSTIC-RUNTIME-1", scope="THIS_ATTEMPT",
                     acceptance="PENDING_EXTERNAL_REVIEW", reusable_certificate=False,
                     prior_q2_qualification_inherited=False,
                     runtime_sha256=b.digest(runtime), readiness_sha256=readiness_sha,
                     candidate_sha256=q_candidate_sha, verification_sha256=readiness["verification_sha256"],
                     verification_log_sha256=readiness["verification_log_sha256"],
                     powershell_probe_sha256=b.digest(probe_proof["payload"]["probe"])),
                   q1_attribution=dict(scope="HISTORICAL_EVIDENCE_ONLY", certificate_sha256=CERTIFICATE_SHA,
                     historical_tests_reexecuted=False, historical_test_results_promoted_to_new_runtime=False))
    b.require(len(b.canonical_bytes(summary)) <= science.MAX_PUBLIC_SUMMARY_BYTES, "bounded public execution summary")
    b.write_new_json(folder / "summary.json", summary)
    emit("c365_science_receipt_record", receipt)
    emit("c365_execution_summary_record", summary)
    emit("c365_execution_summary_sha256", b.sha256_file(folder / "summary.json"))
    emit("scientific_status", summary["status"])
    emit("run_execution_valid", True)
    return summary


def main(argv=None):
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
    parser.add_argument("--qualification-sha256")
    parser.add_argument("--index", type=int)
    args = parser.parse_args(argv)
    root, folder, head = args.root.resolve(), args.folder.absolute(), args.expected_head
    b.require(b.HEX40.fullmatch(head), "exact invocation HEAD")
    if args.mode in ("reserve", "run"):
        b.require(args.context_sha256 is None and args.execution_sha256 is None
                  and args.qualification_sha256 is None and args.index is None,
                  "supervisor mode forbids worker arguments")
    else:
        fresh_command(root, folder, head, args.mode, args.context_sha256,
                      index=args.index, execution_sha=args.execution_sha256,
                      qualification_sha=args.qualification_sha256)
    if args.mode == "reserve":
        reviewed = preflight(root, head, folder)
        emit("c365_attempt", claim_attempt(root, head, folder))
        emit("c365_preflight", dict(status="PASS", reviewed_source_head=reviewed))
    elif args.mode == "run":
        try:
            run(root, folder, head)
        except BaseException:
            traceback.print_exc()
            emit("run_execution_valid", False)
            raise
    elif args.mode == "module":
        module_worker(root, folder, head, args.context_sha256, args.index)
    elif args.mode == "powershell":
        powershell_worker(root, folder, head, args.context_sha256)
    elif args.mode == "qualify":
        qualification_worker(root, folder, head, args.context_sha256, args.execution_sha256)
    elif args.mode == "science":
        science_worker(root, folder, head, args.context_sha256, args.qualification_sha256)
    else:
        verify_worker(root, folder, head, args.context_sha256, args.execution_sha256, args.qualification_sha256)


if __name__ == "__main__":
    main()
