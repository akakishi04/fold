"""C352 native frozen connection pilot consuming an independently accepted Q1.

The old 7010/80 software evidence is reused explicitly. Only the registered
C352 contracts and the new frozen connection run here; historical science and
qualification are never restarted. Every invocation retains its attempt.
"""
from __future__ import annotations

import argparse
import contextlib
import importlib
import os
from pathlib import Path
import re
import sys
import time
import traceback
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verification_baseline as shared

boundary = shared.boundary
b = boundary
EXPERIMENT_ID = "C352-v5f-text-memory-connection"
STAGE = "V5-F-TEXT-MEMORY-CONNECTION"
EXECUTION_REVISION = "C352-R0"
BRANCH = b.BRANCH
BASELINE_HEAD = "ddf81e1d1df34ab71fda7be17e700a4275839ad0"
BASELINE_REVIEWED_HEAD = "1eb7d84f5f0174d318b1c0107aa6d36bdb20043c"
BASELINE_PUBLICATION = "8c1eddf87835877e32febc18376dd4d6f823fea3"
CERTIFICATE_SHA = "c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5"
CERTIFICATE_PATH = "runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json"
SCIENCE_MANIFEST_SHA = "31d40d49953318289bca73a82b8d426f28754b5dd6e406e2b7222b90e6af3b01"
CASES_SHA = "775a51d933a9a0aa988ad9fbbc882dc9b0b04baeb7bceb5bf4227378c7008ef9"
REGISTRATION_SHA = "93dbc874069112a0153540bc9010e43bb3070b295f4262165ce16eb627e8958a"
C350_SUMMARY_PATH = b.HISTORICAL_FOLDER + "/science/summary.json"
C223_SUMMARY_PATH = "runs/c223-v5f-request-freshness-56cfd6d212764ccf98e7789aa964de52/summary.json"
C219_SUMMARY_SHA = "dbf54bd3cdc5b2fbd82a68a62bcdbaad806b8946b817776d94527a5bdcbaee14"
ADDITIONS = (
    "tools/c352_execution.py", "tools/invoke_c352.ps1",
    "tests_lm/test_v05_c352_execution.py", "docs/c352-execution-registration.md",
)
TEST_MODULES = (
    "tests_lm.test_v05_c352_text_memory_connection", "tests_lm.test_v05_c352_execution",
)
RUN_PREFIX = "c352-text-memory-connection-"
MODES = ("reserve", "run", "module", "science", "verify")
ATTEMPT_DIRECTORY = "runs/c352-attempts"
PHASE_TIMEOUT_SECONDS = 3600
MODULE_TIMEOUT_SECONDS = 1800
MAX_LOCKED_FILES = shared.MAX_LOCKED_FILES


def spec():
    return importlib.import_module("fold_lm.v05_benchmarks.model_c352_text_memory_connection")


def emit(name, value):
    print(name + " = " + b.canonical_bytes(value).decode("utf-8").rstrip(), flush=True)


def registration():
    science = spec()
    return dict(schema="fold-c352-registration-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
                execution_revision=EXECUTION_REVISION, science_manifest_sha256=SCIENCE_MANIFEST_SHA,
                cases_sha256=CASES_SHA,
                baseline=dict(qualification_id=b.QUALIFICATION_ID, invocation_head=BASELINE_HEAD,
                              reviewed_source_head=BASELINE_REVIEWED_HEAD, publication_head=BASELINE_PUBLICATION,
                              certificate_path=CERTIFICATE_PATH, certificate_sha256=CERTIFICATE_SHA),
                allowed_additions=list(ADDITIONS), consumer_own=list(science.OWN),
                current_test_modules=list(TEST_MODULES), historical_tests_reexecuted=False,
                shared_baseline_tests_reexecuted=False, scientific_training_requested=False,
                run_prefix=RUN_PREFIX, work=science.work_inventory(), outputs=list(science.OUTPUTS),
                scientific_criterion=science.manifest()["primary_gate"], gate_f_candidate=False,
                production_adoption=False, direct_scientific_inputs=9,
                execution_outputs=["context.json", "execution-candidate.json", "independent-verification.json",
                                   "summary.json", "execution-envelope.json"],
                phase_timeout_seconds=PHASE_TIMEOUT_SECONDS, module_timeout_seconds=MODULE_TIMEOUT_SECONDS)


def validate_registration():
    science = spec()
    b.require(science.digest(science.manifest()) == SCIENCE_MANIFEST_SHA
              and science.digest(science.cases()) == CASES_SHA, "frozen C352 science manifest/cases changed")
    value = registration()
    b.require(b.digest(value) == REGISTRATION_SHA, "C352 execution registration seal changed")
    return value


def active_guard(root, head):
    validate_registration()
    root = Path(root).resolve()
    b.guard_tree(root, head)
    text = (root / "docs/experiment-ledger-and-handoff.md").read_text(encoding="utf-8")
    sections = re.findall(r"(?ms)^## Formal state\s+(.*?)(?=^## |\Z)", text)
    b.require(len(sections) == 1, "unique Formal state required")
    section = sections[0]
    active = re.findall(r"\bC(\d{3}) ACTIVE\b(?: / ([A-Z ]+))?", section)
    b.require([(number, status.strip()) for number, status in active] == [("352", "NOT YET JUDGED")],
              "C352 uniquely ACTIVE / NOT YET JUDGED required")
    review = re.findall(r"(?m)^c352_post_authoring_review = (\S+)\s*$", section)
    reviewed = re.findall(r"(?m)^c352_reviewed_source_head = ([0-9a-f]{40})\s*$", section)
    b.require(review == ["PASS"] and len(reviewed) == 1, "C352 independent source review has not passed")
    b.review_bridge(root, head, reviewed[0])
    return reviewed[0]


def accepted_certificate(root, hash_file=b.sha256_file):
    path = b.regular_path(root, CERTIFICATE_PATH)
    b.require(path.stat().st_size <= b.MAX_CERTIFICATE_BYTES, "baseline certificate exceeds budget")
    b.require(hash_file(path) == CERTIFICATE_SHA, "accepted baseline certificate hash mismatch")
    value = b.validate_certificate(b.read_json(path))
    b.require(value["status"] == "QUALIFIED" and value["invocation_head"] == BASELINE_HEAD
              and value["reviewed_source_head"] == BASELINE_REVIEWED_HEAD,
              "accepted baseline identity/status")
    return value


def consumer_pins(root, head):
    tree = b.tree_blobs(root, head)
    names = tuple(spec().OWN) + ADDITIONS
    b.require(len(names) == len(set(names)) and all(name in tree for name in names),
              "committed consumer source inventory")
    return {name: tree[name] for name in names}


def check_source_reuse(root, head, certificate, hash_file=b.sha256_file):
    current = b.source_snapshot(root, head, hash_file)
    frozen = certificate["current_source"]["frozen"]
    b.require(all(current["frozen"].get(name) == row for name, row in frozen.items()),
              "frozen baseline source changed")
    b.require(set(current["frozen"]) - set(frozen) == set(ADDITIONS), "unregistered additive source scope")
    observed = {name: row["blob"] for name, row in current["unqualified_consumer"].items()}
    observed.update({name: current["frozen"][name]["blob"] for name in ADDITIONS})
    b.require(observed == consumer_pins(root, head), "current consumer pins differ")
    return current


def _protected_path(root, name):
    root = Path(root).resolve()
    path = Path(name)
    if not path.is_absolute():
        path = root / path
    b.require(path.absolute().is_relative_to(root), "direct input outside repository")
    return b.regular_path(root, path.absolute().relative_to(root).as_posix())


def _artifact_path(root, summary_path, summary, name):
    rows = [row for row in summary["artifacts"] if row["file"] == name]
    b.require(len(rows) == 1, "unique accepted artifact required: " + name)
    row = rows[0]
    b.require(type(row["serialized_bytes"]) is int and row["serialized_bytes"] > 0
              and type(row["sha256"]) is str and b.HEX64.fullmatch(row["sha256"]),
              "accepted artifact descriptor")
    return _protected_path(root, Path(summary_path).parent / name), row


def direct_inputs(root, hash_file=b.sha256_file):
    """Resolve the nine actually consumed scientific inputs, never cold ancestors."""
    root = Path(root).resolve()
    science = spec()
    primary = b.regular_path(root, C350_SUMMARY_PATH)
    memory = b.regular_path(root, C223_SUMMARY_PATH)
    rows = [b.descriptor(root, primary, "c350-summary", hash_file, expected=science.C350_SUMMARY_SHA),
            b.descriptor(root, memory, "c223-summary", hash_file, expected=science.C223_SUMMARY_SHA)]
    p350, p223 = b.read_json(primary), b.read_json(memory)
    b.require(p350["commit_sha"] == science.C350_EXECUTION
              and p350["schema"] == "fold-c350-trained-v1"
              and p350["status"] == "FAIL" and p350["scientific_execution_valid"] is True,
              "accepted C350 identity/negative status")
    b.require(p223["commit_sha"] == science.C223_EXECUTION and p223["status"] == "PASS",
              "accepted C223 identity/status")
    for name in ("trained-models.pt", "training-traces.json"):
        path, item = _artifact_path(root, primary, p350, name)
        row = b.descriptor(root, path, "c350-" + name, hash_file, expected=item["sha256"])
        b.require(row["bytes"] == item["serialized_bytes"], "accepted C350 artifact size")
        rows.append(row)
    wanted = [("c219-summary", "summary.json", C219_SUMMARY_SHA)]
    wanted.extend((family, name, sha) for family, (name, sha) in science.MEMORY_CHECKPOINTS.items())
    resolved = {}
    for role, basename, expected in wanted:
        matches = [name for name, sha in p223["input_sha256"].items()
                   if name.replace("\\", "/").endswith("/" + basename) and sha == expected]
        b.require(len(matches) == 1, "unique protected memory input: " + role)
        path = _protected_path(root, matches[0])
        resolved[role] = path
        rows.append(b.descriptor(root, path, role, hash_file, expected=expected))
    b.require(resolved["coverage"] == resolved["c219-summary"].parent / "coverage-checkpoints.pt",
              "coverage checkpoint differs from accepted loader path")
    b.require(len(rows) == 9 and len({row["path"] for row in rows}) == 9, "direct scientific input inventory")
    return sorted(rows, key=lambda row: row["path"])


def _folder_contract(root, folder):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    b.require(folder.parent == root / "runs" and re.fullmatch(RUN_PREFIX + r"[0-9a-f]{32}", folder.name),
              "registered unique C352 folder required")
    for path in (root / "runs", root / ATTEMPT_DIRECTORY, folder):
        b.require(not path.is_symlink() and not (hasattr(path, "is_junction") and path.is_junction()),
                  "link/junction in C352 attempt path")
    return folder


def attempt_path(root, head):
    b.require(type(head) is str and b.HEX40.fullmatch(head), "invalid attempt HEAD")
    return Path(root).resolve() / ATTEMPT_DIRECTORY / (head + ".json")


def no_prior_attempt(root):
    root = Path(root).resolve()
    publication = root / "docs/experiment-run-logs/c352"
    b.require(not any((publication / name).exists() for name in ("latest.log", "latest.json")),
              "existing C352 publication requires review; no automatic retry")
    b.require(not (root / ATTEMPT_DIRECTORY).exists(), "existing C352 attempt requires review; no automatic retry")


def preflight(root, head, folder):
    root = Path(root).resolve()
    folder = _folder_contract(root, folder)
    reviewed = active_guard(root, head)
    no_prior_attempt(root)
    b.require(not folder.exists(), "C352 output folder already exists")
    identity = b.native_runtime_identity()
    b.require(Path(sys.executable).resolve() == (root / ".venv-py31315/Scripts/python.exe").resolve(),
              "registered project interpreter required")
    certificate = accepted_certificate(root)
    b.require(b.canonical_bytes(identity) == b.canonical_bytes(certificate["runtime"]["identity"]),
              "qualified runtime identity changed before reservation")
    b.git(root, "merge-base", "--is-ancestor", BASELINE_HEAD, head)
    source = check_source_reuse(root, head, certificate)
    inputs = direct_inputs(root)
    return dict(reviewed_source_head=reviewed, runtime_identity_sha256=b.digest(identity),
                source_sha256=b.digest(source), direct_inputs_sha256=b.digest(inputs),
                certificate_sha256=CERTIFICATE_SHA)


def claim_attempt(root, head, folder):
    root = Path(root).resolve()
    folder = _folder_contract(root, folder)
    no_prior_attempt(root)
    b.require(not folder.exists(), "C352 output folder already exists")
    (root / "runs").mkdir(exist_ok=True)
    # The exclusive directory is the durable cross-HEAD claim. Even a crash
    # before its JSON write must block a second invocation.
    (root / ATTEMPT_DIRECTORY).mkdir(exist_ok=False)
    marker = dict(schema="fold-c352-attempt-v1", experiment_id=EXPERIMENT_ID,
                  invocation_head=head, folder=folder.relative_to(root).as_posix(),
                  certificate_sha256=CERTIFICATE_SHA, automatic_retry=False)
    b.write_new_json(attempt_path(root, head), marker)
    folder.mkdir(exist_ok=False)
    return marker


def check_attempt(root, head, folder):
    root = Path(root).resolve()
    folder = _folder_contract(root, folder)
    marker = b.read_json(b.regular_path(root, attempt_path(root, head).relative_to(root).as_posix()))
    expected = dict(schema="fold-c352-attempt-v1", experiment_id=EXPERIMENT_ID,
                    invocation_head=head, folder=folder.relative_to(root).as_posix(),
                    certificate_sha256=CERTIFICATE_SHA, automatic_retry=False)
    b.require(marker == expected and folder.is_dir(), "C352 attempt binding")
    b.require(sorted(path.name for path in (root / ATTEMPT_DIRECTORY).iterdir()) == [head + ".json"],
              "unexpected C352 attempt inventory")
    return marker


def build_plan(head):
    groups = []
    for module in TEST_MODULES:
        tests = list(shared.flatten(unittest.defaultTestLoader.loadTestsFromName(module)))
        b.require(tests and all(type(test).__module__ == module for test in tests), "actual C352 module loader")
        groups.append(dict(module=module, test_ids=[test.id() for test in tests]))
    plan = dict(schema="fold-c352-tests-v1", invocation_head=head,
                registration_sha256=b.digest(registration()), groups=groups,
                test_ids_sha256=b.digest([tid for row in groups for tid in row["test_ids"]]))
    validate_plan(plan)
    return plan


def validate_plan(plan):
    validate_registration()
    b.require(type(plan) is dict and set(plan) == {"schema", "invocation_head", "registration_sha256", "groups", "test_ids_sha256"},
              "C352 test plan fields")
    b.require(plan["schema"] == "fold-c352-tests-v1" and type(plan["invocation_head"]) is str
              and b.HEX40.fullmatch(plan["invocation_head"])
              and plan["registration_sha256"] == b.digest(registration()), "C352 test plan identity")
    b.require([row["module"] for row in plan["groups"]] == list(TEST_MODULES), "registered C352 test modules")
    ids = []
    for row in plan["groups"]:
        b.require(set(row) == {"module", "test_ids"} and type(row["test_ids"]) is list and row["test_ids"]
                  and all(type(tid) is str and tid.startswith(row["module"] + ".") for tid in row["test_ids"]),
                  "C352 test IDs")
        ids.extend(row["test_ids"])
    b.require(len(ids) == len(set(ids)) and b.digest(ids) == plan["test_ids_sha256"], "C352 ordered test identity")
    return ids


def fresh_command(root, folder, head, mode, *, context_sha=None, index=None, plan_sha=None):
    b.require(mode in ("module", "science", "verify"), "fresh C352 worker mode")
    cache = Path(folder) / "unused-bytecode" / (mode + "-" + str(index))
    args = [sys.executable, "-I", "-B", "-X", "faulthandler", "-X", "pycache_prefix=" + str(cache),
            "-u", str(Path(root) / "tools/c352_execution.py"), "--root", str(root), "--folder", str(folder),
            "--expected-head", head, "--mode", mode]
    if context_sha is not None:
        args += ["--context-sha256", context_sha]
    if index is not None:
        b.require(type(index) is int and index >= 0 and type(plan_sha) is str and b.HEX64.fullmatch(plan_sha),
                  "fresh module identity")
        args += ["--module-index", str(index), "--plan-sha256", plan_sha]
    return args


def _worker_context(root, folder, head, context_sha):
    active_guard(root, head)
    check_attempt(root, head, folder)
    b.require(type(context_sha) is str and b.HEX64.fullmatch(context_sha), "worker context hash required")
    path = Path(folder) / "context.json"
    b.require(b.sha256_file(path) == context_sha, "worker context bytes changed")
    value = b.read_json(path)
    b.require(value["schema"] == "fold-c352-context-v1" and value["invocation_head"] == head
              and value["registration"] == registration() and value["certificate_sha256"] == CERTIFICATE_SHA
              and b.digest(value) == context_sha, "C352 worker context identity")
    identity = shared.phase_identity(head)
    b.require(identity["runtime_identity_sha256"] == b.digest(value["runtime"]["identity"]),
              "worker runtime differs from held parent runtime")
    b.require(b.source_snapshot(root, head) == value["source"], "worker source snapshot differs")
    b.verify_direct_inputs(root, value["direct_inputs"])
    return value, identity


def _marker(logfile, name, expected):
    prefix = name + " = "
    rows = [b.strict_loads(line[len(prefix):]) for line in Path(logfile).read_text(encoding="utf-8").splitlines()
            if line.startswith(prefix)]
    b.require(len(rows) == 1 and rows[0] == expected, "C352 log marker mismatch: " + name)


def validate_module_proof(record, group, plan, plan_sha, index, launcher, logfile, context_sha, runtime):
    keys = {"schema", "invocation_head", "context_sha256", "plan_sha256", "index", "module", "identity", "result"}
    b.require(type(record) is dict and set(record) == keys and record["schema"] == "fold-c352-module-v1"
              and record["invocation_head"] == plan["invocation_head"] and record["context_sha256"] == context_sha
              and record["plan_sha256"] == plan_sha and type(record["index"]) is int and record["index"] == index
              and record["module"] == group["module"], "C352 module proof binding")
    relation = shared.check_phase_identity(record["identity"], plan["invocation_head"], runtime, launcher)
    b.check_test_result(record["result"], group["test_ids"])
    marker = dict(index=index, module=group["module"], tests=len(group["test_ids"]),
                  context_sha256=context_sha, **record["identity"])
    _marker(logfile, "c352_module_begin", marker)
    _marker(logfile, "c352_module_complete", marker)
    return relation


def module_worker(root, folder, head, context_sha, index, plan_sha):
    context, identity = _worker_context(root, folder, head, context_sha)
    plan_path = Path(folder) / "current/plan.json"
    b.require(b.sha256_file(plan_path) == plan_sha, "C352 plan bytes changed")
    plan = b.read_json(plan_path)
    validate_plan(plan)
    b.require(b.digest(plan) == plan_sha and plan["invocation_head"] == head
              and type(index) is int and 0 <= index < len(plan["groups"]),
              "C352 module invocation/index")
    group = plan["groups"][index]
    marker = dict(index=index, module=group["module"], tests=len(group["test_ids"]),
                  context_sha256=context_sha, **identity)
    emit("c352_module_begin", marker)
    result = shared.execute_tests(group["module"], group["test_ids"], historical=False)
    b.check_test_result(result, group["test_ids"])
    b.require(b.source_snapshot(root, head) == context["source"], "source changed during C352 contracts")
    b.require(shared.phase_identity(head) == identity, "runtime identity changed during C352 contracts")
    active_guard(root, head)
    record = dict(schema="fold-c352-module-v1", invocation_head=head, context_sha256=context_sha,
                  plan_sha256=plan_sha, index=index, module=group["module"], identity=identity, result=result)
    b.write_new_json(Path(folder) / "current" / f"module-{index:03d}.json", record)
    emit("c352_module_complete", marker)


def execute_current_tests(root, folder, head, context, context_sha):
    target = Path(folder) / "current"
    target.mkdir()
    plan = build_plan(head)
    ids = validate_plan(plan)
    b.write_new_json(target / "plan.json", plan)
    plan_sha = b.sha256_file(target / "plan.json")
    rows, completed = [], 0
    for index, group in enumerate(plan["groups"]):
        active_guard(root, head)
        emit("c352_test_progress", dict(module=group["module"], index=index, completed=completed, total=len(ids)))
        logfile = target / f"module-{index:03d}.log"
        launcher = shared.run_logged(root, fresh_command(root, folder, head, "module", context_sha=context_sha,
                                    index=index, plan_sha=plan_sha), logfile, "C352-contract:" + group["module"],
                                     timeout=MODULE_TIMEOUT_SECONDS)
        record_path = target / f"module-{index:03d}.json"
        record = b.read_json(record_path)
        relation = validate_module_proof(record, group, plan, plan_sha, index, launcher, logfile,
                                         context_sha, context["runtime"])
        receipt_sha = b.sha256_file(record_path)
        b.require(receipt_sha == b.digest(record), "C352 module receipt bytes changed")
        rows.append(dict(index=index, launcher_pid=launcher, pid=record["identity"]["pid"],
                         parent_pid=record["identity"]["parent_pid"], process_relation=relation, exit_code=0,
                         receipt_sha256=receipt_sha, log_sha256=b.sha256_file(logfile)))
        completed += record["result"]["tests"]
    evidence = dict(schema="fold-c352-test-evidence-v1", plan=plan, tests=len(ids), modules=len(rows),
                    successful=True, proofs=rows)
    b.write_new_json(target / "evidence.json", evidence)
    return evidence


def verify_current_tests(folder, evidence, context, context_sha, hash_file=b.sha256_file):
    plan = evidence["plan"]
    ids = validate_plan(plan)
    target = Path(folder) / "current"
    b.require(b.read_json(target / "plan.json") == plan and b.read_json(target / "evidence.json") == evidence,
              "closed C352 test plan/evidence changed")
    plan_sha = hash_file(target / "plan.json")
    b.require(plan_sha == b.digest(plan) and hash_file(target / "evidence.json") == b.digest(evidence),
              "C352 test plan/evidence bytes changed")
    b.require(evidence["schema"] == "fold-c352-test-evidence-v1"
              and len(evidence["proofs"]) == len(plan["groups"]), "complete C352 test proof inventory")
    successful = []
    for index, (group, proof) in enumerate(zip(plan["groups"], evidence["proofs"], strict=True)):
        receipt_path, logfile = target / f"module-{index:03d}.json", target / f"module-{index:03d}.log"
        b.require(hash_file(receipt_path) == proof["receipt_sha256"] and hash_file(logfile) == proof["log_sha256"],
                  "C352 module proof bytes changed")
        record = b.read_json(receipt_path)
        b.require(b.digest(record) == proof["receipt_sha256"], "C352 module record/hash mismatch")
        relation = validate_module_proof(record, group, plan, plan_sha, index, proof["launcher_pid"], logfile,
                                         context_sha, context["runtime"])
        b.require(type(proof["index"]) is int and proof["index"] == index and type(proof["exit_code"]) is int
                  and proof["exit_code"] == 0 and proof["process_relation"] == relation
                  and proof["pid"] == record["identity"]["pid"] and proof["parent_pid"] == record["identity"]["parent_pid"],
                  "C352 process proof relation")
        successful.extend(record["result"]["success_ids"])
    b.require(successful == ids and type(evidence["tests"]) is int and evidence["tests"] == len(ids)
              and evidence["modules"] == len(plan["groups"]) and evidence["successful"] is True,
              "complete C352 test success sequence")


@contextlib.contextmanager
def no_model_forwards(*, deny_checkpoint_io=False):
    import torch
    from unittest.mock import patch
    def denied(*args, **kwargs):
        raise ValueError("model forward/checkpoint loading is forbidden in this phase")
    with contextlib.ExitStack() as stack:
        stack.enter_context(patch.object(torch.nn.Module, "__call__", denied))
        if deny_checkpoint_io:
            stack.enter_context(patch.object(torch, "load", denied))
        yield


@contextlib.contextmanager
def no_training():
    import torch
    from unittest.mock import patch
    def denied(*args, **kwargs):
        raise ValueError("C352 forbids training, optimizers and checkpoint writes")
    with patch.object(torch.Tensor, "backward", denied), patch.object(torch.autograd, "backward", denied), \
         patch.object(torch.optim.Optimizer, "__init__", denied), patch.object(torch, "save", denied):
        yield


def validate_load_receipt(root, receipt, inputs, source_pins):
    b.require(type(receipt) is dict and receipt["checkpoint_bundle_loads"] == 5
              and receipt["text_bundle_states_validated"] == 10 and receipt["text_states_loaded"] == 5
              and receipt["memory_states_loaded"] == 12 and receipt["model_forwards"] == 0
              and receipt["parent_science_reruns"] == 0
              and receipt["source_closure_sha256"] == spec().digest(source_pins), "native frozen loader receipt")
    actual = {os.path.normcase(str(Path(name).resolve())): sha
              for group in (receipt["parent_summaries"], receipt["artifacts"]) for name, sha in group.items()}
    wanted = {os.path.normcase(str((Path(root) / row["path"]).resolve())): row["sha256"] for row in inputs}
    b.require(len(receipt["parent_summaries"]) == 2 and len(receipt["artifacts"]) == 7
              and len(actual) == 9 and actual == wanted, "loader direct inputs differ from held closure")


def science_worker(root, folder, head, context_sha):
    context, identity = _worker_context(root, folder, head, context_sha)
    science = spec()
    marker = dict(context_sha256=context_sha, **identity)
    emit("c352_science_begin", marker)
    emit("scientific_executed", True)
    started = time.monotonic()
    with no_training():
        with no_model_forwards():
            texts, stacks, loaded = science.load_native_models(Path(root) / C350_SUMMARY_PATH,
                Path(root) / C223_SUMMARY_PATH, root=root, source_pins=context["source_pins"])
        validate_load_receipt(root, loaded, context["direct_inputs"], context["source_pins"])
        # No fixture override reaches the native path: all 120 registered cases.
        bundle = science.evaluate(texts, stacks)
        outputs = science.save_outputs(Path(folder) / "science", bundle)
    b.require(shared.phase_identity(head) == identity, "native science runtime identity changed")
    b.require(b.source_snapshot(root, head) == context["source"], "source changed during C352 science")
    b.verify_direct_inputs(root, context["direct_inputs"])
    active_guard(root, head)
    record = dict(schema="fold-c352-science-receipt-v1", invocation_head=head, context_sha256=context_sha,
                  registration_sha256=b.digest(registration()), identity=identity, native_load=loaded,
                  outputs=outputs, summary=bundle["summary"], seconds=round(time.monotonic() - started, 6))
    b.write_new_json(Path(folder) / "science-receipt.json", record)
    emit("c352_science_complete", marker)
    emit("c352_science_result", dict(scientific_status=bundle["summary"]["scientific_status"],
                                    trajectories=bundle["summary"]["trajectories"], seconds=record["seconds"]))


def validate_science_proof(root, folder, record, evidence, context, context_sha, hash_file=b.sha256_file):
    b.require(record["schema"] == "fold-c352-science-receipt-v1"
              and record["invocation_head"] == context["invocation_head"]
              and record["context_sha256"] == context_sha
              and record["registration_sha256"] == b.digest(registration()), "C352 science receipt identity")
    relation = shared.check_phase_identity(record["identity"], context["invocation_head"],
                                           context["runtime"], evidence["launcher_pid"])
    b.require(evidence["process_relation"] == relation and evidence["exit_code"] == 0
              and type(evidence["exit_code"]) is int, "C352 science process proof")
    receipt_path, logfile = Path(folder) / "science-receipt.json", Path(folder) / "science.log"
    b.require(hash_file(receipt_path) == evidence["receipt_sha256"] == b.digest(record)
              and hash_file(logfile) == evidence["log_sha256"],
              "C352 science proof bytes changed")
    marker = dict(context_sha256=context_sha, **record["identity"])
    _marker(logfile, "c352_science_begin", marker)
    _marker(logfile, "c352_science_complete", marker)
    validate_load_receipt(root, record["native_load"], context["direct_inputs"], context["source_pins"])
    outputs = record["outputs"]
    b.require([row["file"] for row in outputs] == list(spec().OUTPUTS), "C352 science output inventory")
    for row in outputs:
        b.require(set(row) == {"file", "sha256", "serialized_bytes"}
                  and type(row["serialized_bytes"]) is int and row["serialized_bytes"] > 0
                  and type(row["sha256"]) is str and b.HEX64.fullmatch(row["sha256"]), "C352 output descriptor")
        path = Path(folder) / "science" / row["file"]
        b.require(hash_file(path) == row["sha256"] and path.stat().st_size == row["serialized_bytes"], "C352 output bytes changed")
    return record["summary"]


def run_science(root, folder, head, context, context_sha):
    logfile = Path(folder) / "science.log"
    launcher = shared.run_logged(root, fresh_command(root, folder, head, "science", context_sha=context_sha),
                                 logfile, "C352-frozen-connection", timeout=PHASE_TIMEOUT_SECONDS)
    record_path = Path(folder) / "science-receipt.json"
    record = b.read_json(record_path)
    relation = shared.check_phase_identity(record["identity"], head, context["runtime"], launcher)
    evidence = dict(launcher_pid=launcher, process_relation=relation, exit_code=0,
                    receipt_sha256=b.sha256_file(record_path), log_sha256=b.sha256_file(logfile))
    validate_science_proof(root, folder, record, evidence, context, context_sha)
    return record, evidence


def validate_candidate(candidate):
    validate_registration()
    b.require(type(candidate) is dict and set(candidate) == {
        "schema", "experiment_id", "stage", "execution_revision", "invocation_head", "context_sha256",
        "registration_sha256", "certificate_sha256", "runtime_identity_sha256", "current_tests", "science_proof", "science_summary",
        "phase_seconds", "claims"}, "C352 candidate fields")
    b.require(candidate["schema"] == "fold-c352-execution-candidate-v1"
              and candidate["experiment_id"] == EXPERIMENT_ID and candidate["stage"] == STAGE
              and candidate["execution_revision"] == EXECUTION_REVISION
              and type(candidate["invocation_head"]) is str and b.HEX40.fullmatch(candidate["invocation_head"])
              and type(candidate["context_sha256"]) is str and b.HEX64.fullmatch(candidate["context_sha256"])
              and type(candidate["runtime_identity_sha256"]) is str and b.HEX64.fullmatch(candidate["runtime_identity_sha256"])
              and candidate["registration_sha256"] == b.digest(registration())
              and candidate["certificate_sha256"] == CERTIFICATE_SHA, "C352 candidate identity")
    b.require(candidate["claims"] == dict(historical_7010_reexecuted=False, shared_80_reexecuted=False,
        accepted_scientific_runs_reexecuted=False, new_training=False, baseline_evidence_reused=True,
        current_c352_contracts_executed=True, frozen_connection_executed=True,
        saved_verifier_model_forwards=0, gate_f_candidate=False, production_adoption=False), "C352 claim boundary")
    summary = candidate["science_summary"]
    b.require(summary["schema"] == "fold-c352-connection-summary-v1" and summary["experiment_id"] == EXPERIMENT_ID
              and summary["scientific_status"] in ("PASS", "FAIL")
              and summary["new_training_steps"] == 0 and summary["gate_f_candidate"] is False
              and summary["trajectories"] == spec().work_inventory()["trajectories"], "C352 scientific summary identity")
    validate_plan(candidate["current_tests"]["plan"])
    b.require(candidate["current_tests"]["plan"]["invocation_head"] == candidate["invocation_head"], "current test invocation")
    return candidate


def verify_saved_candidate(root, folder, head, candidate, context, hash_file=b.sha256_file):
    validate_candidate(candidate)
    context_sha = candidate["context_sha256"]
    b.require(candidate["invocation_head"] == head and context["invocation_head"] == head
              and hash_file(Path(folder) / "context.json") == context_sha == b.digest(context), "candidate/context binding")
    b.require(candidate["runtime_identity_sha256"] == b.digest(context["runtime"]["identity"]), "candidate runtime binding")
    b.require(build_plan(head) == candidate["current_tests"]["plan"], "current actual loader changed")
    verify_current_tests(folder, candidate["current_tests"], context, context_sha, hash_file)
    record = b.read_json(Path(folder) / "science-receipt.json")
    summary = validate_science_proof(root, folder, record, candidate["science_proof"], context, context_sha, hash_file)
    with no_model_forwards(deny_checkpoint_io=True), no_training():
        replay = spec().verify_outputs(Path(folder) / "science", record["outputs"])
    b.require(replay == summary == candidate["science_summary"], "fresh saved C352 reconstruction differs")
    return replay


def verify_worker(root, folder, head, context_sha):
    context, identity = _worker_context(root, folder, head, context_sha)
    candidate_path = Path(folder) / "execution-candidate.json"
    started = time.monotonic()
    with shared.locked_cache(root, folder, "c352-independent") as cache:
        candidate_sha = cache.sha(candidate_path)
        candidate = validate_candidate(b.read_json(candidate_path))
        b.require(candidate_sha == b.digest(candidate) and candidate["context_sha256"] == context_sha, "sealed C352 candidate")
        certificate = b.load_verified_baseline(root, Path(root) / CERTIFICATE_PATH, CERTIFICATE_SHA,
            expected_head=head, allowed_additions=ADDITIONS, consumer_source_pins=consumer_pins(root, head), hash_file=cache.sha)
        source = b.source_snapshot(root, head, cache.sha)
        b.require(source == context["source"] and certificate["runtime"] == context["runtime"], "independent C352 source/runtime")
        b.require(b.tree_blobs(root, head) == context["source_pins"]
                  and direct_inputs(root, cache.sha) == context["direct_inputs"], "independent direct source/input closure")
        verify_saved_candidate(root, folder, head, candidate, context, cache.sha)
        b.require(shared.phase_identity(head) == identity, "independent verifier runtime changed")
    active_guard(root, head)
    receipt = dict(schema="fold-c352-independent-v1", status="PASS", invocation_head=head,
                   candidate_sha256=candidate_sha, context_sha256=context_sha, identity=identity,
                   model_forwards=0, saved_reconstruction=True, seconds=round(time.monotonic() - started, 6))
    b.write_new_json(Path(folder) / "independent-verification.json", receipt)
    emit("c352_independent_verifier", dict(status="PASS", candidate_sha256=candidate_sha,
                                         model_forwards=0, seconds=receipt["seconds"]))


def finalize_envelope(candidate, receipt, launcher):
    """Bind a completed verifier; writing final artifacts occurs after lease exit."""
    validate_candidate(candidate)
    b.require(type(receipt) is dict and set(receipt) == {"schema", "status", "invocation_head", "candidate_sha256",
              "context_sha256", "identity", "model_forwards", "saved_reconstruction", "seconds"}
              and receipt["schema"] == "fold-c352-independent-v1" and receipt["status"] == "PASS"
              and receipt["invocation_head"] == candidate["invocation_head"]
              and receipt["candidate_sha256"] == b.digest(candidate)
              and receipt["context_sha256"] == candidate["context_sha256"]
              and type(receipt["model_forwards"]) is int and receipt["model_forwards"] == 0
              and receipt["saved_reconstruction"] is True, "independent C352 verifier binding")
    identity = receipt["identity"]
    b.require(type(identity) is dict and set(identity) == {"invocation_head", "pid", "parent_pid", "runtime_identity_sha256"}
              and identity["invocation_head"] == candidate["invocation_head"]
              and identity["runtime_identity_sha256"] == candidate["runtime_identity_sha256"], "independent C352 invocation/runtime")
    relation = b.process_relation(launcher, identity["pid"], identity["parent_pid"])
    return dict(schema="fold-c352-execution-envelope-v1", experiment_id=EXPERIMENT_ID,
                invocation_head=candidate["invocation_head"], execution_revision=EXECUTION_REVISION,
                scientific_status=candidate["science_summary"]["scientific_status"], scientific_execution_valid=True,
                registration_sha256=candidate["registration_sha256"], certificate_sha256=CERTIFICATE_SHA,
                candidate_sha256=b.digest(candidate), context_sha256=candidate["context_sha256"],
                runtime_identity_sha256=candidate["runtime_identity_sha256"],
                independent_verification=dict(receipt, launcher_pid=launcher, process_relation=relation),
                gate_f_candidate=False, production_adoption=False)


def run_saved_verifier(root, folder, head, context_sha):
    launcher = shared.run_logged(root, fresh_command(root, folder, head, "verify", context_sha=context_sha),
                                 Path(folder) / "independent-verification.log", "C352-independent-verifier",
                                 timeout=PHASE_TIMEOUT_SECONDS)
    return b.read_json(Path(folder) / "independent-verification.json"), launcher


def check_parent_runtime(head, runtime):
    identity = shared.phase_identity(head)
    b.require(identity["runtime_identity_sha256"] == b.digest(runtime["identity"]),
              "C352 parent runtime identity changed")
    return identity


def run(root, folder, head):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    reviewed = active_guard(root, head)
    check_attempt(root, head, folder)
    b.write_new_json(folder / "execution-started.json", dict(invocation_head=head, experiment_id=EXPERIMENT_ID))
    phase_seconds = {}
    with shared.locked_cache(root, folder, "c352-execution") as cache:
        started = time.monotonic()
        certificate = b.load_verified_baseline(root, root / CERTIFICATE_PATH, CERTIFICATE_SHA,
            expected_head=head, allowed_additions=ADDITIONS, consumer_source_pins=consumer_pins(root, head), hash_file=cache.sha)
        source = b.source_snapshot(root, head, cache.sha)
        inputs = direct_inputs(root, cache.sha)
        context = dict(schema="fold-c352-context-v1", invocation_head=head, reviewed_source_head=reviewed,
                       registration=registration(), certificate_sha256=CERTIFICATE_SHA, source=source,
                       source_pins=b.tree_blobs(root, head), runtime=certificate["runtime"], direct_inputs=inputs)
        b.write_new_json(folder / "context.json", context)
        context_sha = cache.sha(folder / "context.json")
        phase_seconds["baseline_runtime_and_direct_protection"] = round(time.monotonic() - started, 6)
        emit("c352_baseline_reuse", dict(certificate_sha256=CERTIFICATE_SHA, historical_tests=7010,
             current_shared_tests=80, tests_reexecuted=False, current_source_files=sum(len(source[k]) for k in
             ("frozen", "controls", "unqualified_consumer")), direct_scientific_inputs=len(inputs),
             runtime_files=len(certificate["runtime"]["inventory"]["files"])))
        started = time.monotonic()
        current_tests = execute_current_tests(root, folder, head, context, context_sha)
        check_parent_runtime(head, context["runtime"])
        phase_seconds["current_c352_contracts"] = round(time.monotonic() - started, 6)
        started = time.monotonic()
        science, proof = run_science(root, folder, head, context, context_sha)
        phase_seconds["frozen_connection"] = round(time.monotonic() - started, 6)
        candidate = dict(schema="fold-c352-execution-candidate-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
            execution_revision=EXECUTION_REVISION, invocation_head=head, context_sha256=context_sha,
            registration_sha256=b.digest(registration()), certificate_sha256=CERTIFICATE_SHA,
            runtime_identity_sha256=b.digest(context["runtime"]["identity"]),
            current_tests=current_tests, science_proof=proof, science_summary=science["summary"],
            phase_seconds=phase_seconds,
            claims=dict(historical_7010_reexecuted=False, shared_80_reexecuted=False,
                accepted_scientific_runs_reexecuted=False, new_training=False, baseline_evidence_reused=True,
                current_c352_contracts_executed=True, frozen_connection_executed=True,
                saved_verifier_model_forwards=0, gate_f_candidate=False, production_adoption=False))
        validate_candidate(candidate)
        b.write_new_json(folder / "execution-candidate.json", candidate)
        candidate_sha = cache.sha(folder / "execution-candidate.json")
        b.require(candidate_sha == b.digest(candidate), "C352 candidate byte binding")
        # Parent retains all deciding leases while the separate verifier repeats
        # its full source/runtime/input checks and saved-only reconstruction.
        receipt, launcher = run_saved_verifier(root, folder, head, context_sha)
        shared.check_phase_identity(receipt["identity"], head, context["runtime"], launcher)
        b.require(cache.sha(folder / "independent-verification.json") == b.digest(receipt),
                  "independent verifier receipt bytes changed")
        cache.sha(folder / "independent-verification.log")
        _marker(folder / "independent-verification.log", "c352_independent_verifier",
                {key: receipt[key] for key in ("status", "candidate_sha256", "model_forwards", "seconds")})
        verify_current_tests(folder, current_tests, context, context_sha, cache.sha)
        validate_science_proof(root, folder, science, proof, context, context_sha, cache.sha)
        check_parent_runtime(head, context["runtime"])
        final = finalize_envelope(candidate, receipt, launcher)
        # locked_cache rechecks every leased file with an uncached independent
        # reference read on exit. A failure leaves no valid final envelope.
    active_guard(root, head)
    summary = dict(schema="fold-c352-execution-summary-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
        commit_sha=head, scientific_execution_valid=True, status=science["summary"]["scientific_status"],
        validation_summary=science["summary"], artifacts=science["outputs"],
        registration_sha256=b.digest(registration()), baseline_certificate_sha256=CERTIFICATE_SHA,
        reused_evidence=dict(historical_tests=7010, historical_modules=251, shared_tests=80,
                             baseline_invocation_head=BASELINE_HEAD, reexecuted=False),
        current_tests=current_tests, direct_inputs=inputs,
        source=dict(head=head, tree=source["tree"], frozen_sha256=source["frozen_sha256"],
                    controls_sha256=source["controls_sha256"], unqualified_consumer_sha256=source["unqualified_consumer_sha256"]),
        context_sha256=context_sha, candidate_sha256=candidate_sha, phase_seconds=phase_seconds,
        native_load=science["native_load"], gate_f_candidate=False, production_adoption=False)
    b.require(len(b.canonical_bytes(summary)) < 6 * 1024 * 1024, "bounded C352 public summary")
    b.write_new_json(folder / "summary.json", summary)
    final["summary_sha256"] = b.sha256_file(folder / "summary.json")
    b.write_new_json(folder / "execution-envelope.json", final)
    emit("c352_execution_summary_record", summary)
    emit("c352_execution_envelope", dict(path=str(folder / "execution-envelope.json"),
                                        sha256=b.sha256_file(folder / "execution-envelope.json"), record=final))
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
    parser.add_argument("--module-index", type=int)
    parser.add_argument("--plan-sha256")
    args = parser.parse_args()
    root, folder, head = args.root.resolve(), args.folder.absolute(), args.expected_head
    sys.path.insert(0, str(root))
    if args.mode == "reserve":
        checked = preflight(root, head, folder)
        marker = claim_attempt(root, head, folder)
        emit("c352_preflight", dict(status="PASS", **checked))
        emit("c352_attempt", marker)
        return
    check_attempt(root, head, folder)
    if args.mode == "run":
        try:
            run(root, folder, head)
        except BaseException:
            traceback.print_exc()
            emit("run_execution_valid", False)
            raise
    elif args.mode == "module":
        module_worker(root, folder, head, args.context_sha256, args.module_index, args.plan_sha256)
    elif args.mode == "science":
        science_worker(root, folder, head, args.context_sha256)
    else:
        verify_worker(root, folder, head, args.context_sha256)


if __name__ == "__main__":
    main()
