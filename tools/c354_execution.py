"""C354 native learned memory-command selection using accepted Q1 and C353.

Only the five new command selectors are trainable. Existing text/memory models,
source, runtime and nine native inputs remain protected. Historical scientific
runs and qualification are not restarted. Every claimed attempt is retained.
"""
from __future__ import annotations

import argparse
import contextlib
import importlib
from pathlib import Path
import re
import sys
import time
import traceback
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verification_baseline as shared
import c352_execution as predecessor

boundary = shared.boundary
b = boundary
EXPERIMENT_ID = "C354-v5f-text-memory-commands"
STAGE = "V5-F-TEXT-MEMORY-COMMANDS"
EXECUTION_REVISION = "C354-R0"
BRANCH = b.BRANCH
BASELINE_HEAD = "ddf81e1d1df34ab71fda7be17e700a4275839ad0"
BASELINE_REVIEWED_HEAD = "1eb7d84f5f0174d318b1c0107aa6d36bdb20043c"
BASELINE_PUBLICATION = "8c1eddf87835877e32febc18376dd4d6f823fea3"
CERTIFICATE_SHA = "c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5"
CERTIFICATE_PATH = "runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json"
SCIENCE_MANIFEST_SHA = "fe23a7e3f5ae7c2e09b47cf4f1c4d8efecd600437d7cba2fc0317f9516d76881"
CASES_SHA = "775a51d933a9a0aa988ad9fbbc882dc9b0b04baeb7bceb5bf4227378c7008ef9"
REGISTRATION_SHA = "62845a3716cabb5e664c1e028e67ef6aab9cda71ca78cd156ecd6cf9d5402d7d"
C353_ACCEPTANCE_HEAD = "37cb99506d2fc306cbf6789154840e407690ae6c"
C353_EXECUTION_HEAD = "2e297b415bfbbd99d297666ab2a0fa6541bcff0b"
C353_PUBLICATION_HEAD = "c84ff1dddd0136efcc8e9b7644f0b86a27e4e6d1"
C353_SUMMARY_SHA = "c93c19682e818e90fd27f79429f132c4c015a6ffaf68cbbae91bbfe122c53405"
C353_ENVELOPE_SHA = "bb431ac5fa8653af0d9816650e2695b1dcd9df97ec5fe7ed0603efb63be55dec"
C353_LOG_BLOB = "49bc58122b4b59cf8bb6306e3e26eb82fe8a3e7d"
C353_METADATA_BLOB = "2dd0f6c7f0a9a6d0e36e91bc05512b3b70d725d1"
C353_LOG_PATH = "docs/experiment-run-logs/c353/latest.log"
C353_METADATA_PATH = "docs/experiment-run-logs/c353/latest.json"
TRAINING_POLICY = "new-command-selector-only-v1"
C350_SUMMARY_PATH = b.HISTORICAL_FOLDER + "/science/summary.json"
C223_SUMMARY_PATH = "runs/c223-v5f-request-freshness-56cfd6d212764ccf98e7789aa964de52/summary.json"
ADDITIONS = (
    "tools/c352_execution.py", "tools/invoke_c352.ps1",
    "tests_lm/test_v05_c352_execution.py", "docs/c352-execution-registration.md",
    "docs/experiment-ledger-addendum-c352-acceptance.md",
    "fold_lm/v05/text_memory_session.py", "tests_lm/test_v05_c353_text_memory_session.py",
    "fold_lm/v05_benchmarks/model_c353_session_resume.py", "tests_lm/test_v05_c353_session_resume.py",
    "tools/c353_execution.py", "tools/invoke_c353.ps1", "tests_lm/test_v05_c353_execution.py",
    "docs/c353-session-resume-preregistration.md", "docs/c353-execution-registration.md",
    "docs/experiment-ledger-addendum-c353-acceptance.md",
    "fold_lm/v05/memory_command_selector.py", "fold_lm/v05/text_memory_commands.py",
    "fold_lm/v05_benchmarks/c354_command_data.py", "fold_lm/v05_benchmarks/c354_command_evidence.py",
    "fold_lm/v05_benchmarks/model_c354_text_memory_commands.py",
    "tests_lm/test_v05_c354_memory_command_selector.py", "tests_lm/test_v05_c354_text_memory_commands.py",
    "tests_lm/test_v05_c354_command_evidence.py", "tests_lm/test_v05_c354_text_memory_commands_science.py",
    "tests_lm/test_v05_c354_execution.py",
    "tools/c354_execution.py", "tools/invoke_c354.ps1",
    "docs/c354-text-memory-commands-preregistration.md", "docs/c354-execution-registration.md",
)
ORIGINAL_CONSUMER = tuple(sorted(b.NON_BASELINE_CONSUMER_FILES))
TEST_MODULES = (
    "tests_lm.test_v05_c352_text_memory_connection",
    "tests_lm.test_v05_c353_text_memory_session",
    "tests_lm.test_v05_c353_session_resume",
    "tests_lm.test_v05_c354_memory_command_selector",
    "tests_lm.test_v05_c354_text_memory_commands",
    "tests_lm.test_v05_c354_command_evidence",
    "tests_lm.test_v05_c354_text_memory_commands_science",
    "tests_lm.test_v05_c354_execution",
)
RUN_PREFIX = "c354-text-memory-commands-"
MODES = ("reserve", "run", "module", "science", "verify")
ATTEMPT_DIRECTORY = "runs/c354-attempts"
PHASE_TIMEOUT_SECONDS = 3600
MODULE_TIMEOUT_SECONDS = 1800
MAX_LOCKED_FILES = shared.MAX_LOCKED_FILES


def spec():
    return importlib.import_module("fold_lm.v05_benchmarks.model_c354_text_memory_commands")


def emit(name, value):
    print(name + " = " + b.canonical_bytes(value).decode("utf-8").rstrip(), flush=True)



def native_spec():
    return predecessor.spec()


def parent_registration():
    return dict(acceptance_head=C353_ACCEPTANCE_HEAD, execution_head=C353_EXECUTION_HEAD,
                publication_head=C353_PUBLICATION_HEAD, summary_sha256=C353_SUMMARY_SHA,
                envelope_sha256=C353_ENVELOPE_SHA, log_path=C353_LOG_PATH,
                log_blob=C353_LOG_BLOB, metadata_path=C353_METADATA_PATH,
                metadata_blob=C353_METADATA_BLOB)


def accepted_session(root, head, hash_file=b.sha256_file):
    """Read immutable tracked acceptance records, not the parent's raw run archive."""
    root = Path(root).resolve()
    tree = b.tree_blobs(root, head)
    for name, oid in ((C353_LOG_PATH, C353_LOG_BLOB), (C353_METADATA_PATH, C353_METADATA_BLOB)):
        b.require(tree.get(name) == oid, "accepted C353 publication blob changed: " + name)
        path = b.regular_path(root, name)
        expected = hash_file(path)
        raw = b.verify_source_bytes(path, oid)
        b.require(__import__("hashlib").sha256(raw).hexdigest() == expected,
                  "accepted C353 publication changed while reading")
    b.git(root, "merge-base", "--is-ancestor", C353_ACCEPTANCE_HEAD, head)
    text = (root / C353_LOG_PATH).read_text(encoding="utf-8")
    def record(label):
        rows = [b.strict_loads(line[len(label) + 3:]) for line in text.splitlines()
                if line.startswith(label + " = ")]
        b.require(len(rows) == 1, "unique accepted C353 record required: " + label)
        return rows[0]
    summary = record("c353_execution_summary_record")
    wrapper = record("c353_execution_envelope")
    b.require(type(wrapper) is dict and set(wrapper) == {"path", "sha256", "record"},
              "accepted C353 envelope wrapper")
    envelope = wrapper["record"]
    b.require(b.digest(summary) == C353_SUMMARY_SHA
              and b.digest(envelope) == wrapper["sha256"] == C353_ENVELOPE_SHA,
              "accepted C353 summary/envelope digest")
    b.require(summary["schema"] == "fold-c353-execution-summary-v1"
              and envelope["schema"] == "fold-c353-execution-envelope-v1"
              and summary["commit_sha"] == envelope["invocation_head"] == C353_EXECUTION_HEAD
              and summary["status"] == envelope["scientific_status"] == "PASS"
              and summary["scientific_execution_valid"] is True
              and envelope["scientific_execution_valid"] is True
              and summary["gate_f_candidate"] is False and summary["production_adoption"] is False,
              "accepted C353 bounded pass identity")
    metadata = b.read_json(root / C353_METADATA_PATH)
    b.require(metadata["schema"] == "fold-experiment-run-log-v1"
              and metadata["experiment_id"] == "C353" and metadata["execution_head"] == C353_EXECUTION_HEAD,
              "accepted C353 publication metadata")
    b.require(record("scientific_status") == "PASS" and record("run_execution_valid") is True,
              "accepted C353 terminal outcome")
    return dict(parent_registration(), scientific_status="PASS", scientific_execution_valid=True,
                parent_science_reexecuted=False, parent_raw_archives_read=False)



def registration():
    science = spec()
    return dict(schema="fold-c354-registration-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
                execution_revision=EXECUTION_REVISION, science_manifest_sha256=SCIENCE_MANIFEST_SHA,
                cases_sha256=CASES_SHA,
                baseline=dict(qualification_id=b.QUALIFICATION_ID, invocation_head=BASELINE_HEAD,
                              reviewed_source_head=BASELINE_REVIEWED_HEAD, publication_head=BASELINE_PUBLICATION,
                              certificate_path=CERTIFICATE_PATH, certificate_sha256=CERTIFICATE_SHA),
                parent_acceptance=parent_registration(), allowed_additions=list(ADDITIONS),
                original_unqualified_consumer=list(ORIGINAL_CONSUMER), scientific_own=list(science.OWN),
                current_test_modules=list(TEST_MODULES), historical_tests_reexecuted=False,
                shared_baseline_tests_reexecuted=False, scientific_training_requested=True,
                training_policy=TRAINING_POLICY, existing_models_trainable=False,
                run_prefix=RUN_PREFIX, work=science.work_inventory(), outputs=list(science.OUTPUTS),
                science_processes=["science"], scientific_criterion=science.manifest()["primary_gate"],
                gate_f_candidate=False, production_adoption=False, direct_scientific_inputs=9,
                execution_outputs=["execution-started.json", "context.json", "science-receipt.json", "science.log",
                                   "execution-candidate.json", "independent-verification.json",
                                   "independent-verification.log", "summary.json", "execution-envelope.json"],
                phase_timeout_seconds=PHASE_TIMEOUT_SECONDS, module_timeout_seconds=MODULE_TIMEOUT_SECONDS)


def validate_registration():
    science = spec()
    b.require(b.digest(science.manifest()) == SCIENCE_MANIFEST_SHA
              and b.digest(science.cases()) == CASES_SHA, "frozen C354 science manifest/cases changed")
    b.require(len(science.OUTPUTS) == len(set(science.OUTPUTS))
              and all(b.safe_relative(name) == name and "/" not in name for name in science.OUTPUTS),
              "registered exclusive C354 output inventory")
    b.require(set(science.OWN) <= set(ADDITIONS), "C354 deciding sources absent from addition pins")
    value = registration()
    b.require(b.digest(value) == REGISTRATION_SHA, "C354 execution registration seal changed")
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
    b.require([(number, status.strip()) for number, status in active] == [("354", "NOT YET JUDGED")],
              "C354 uniquely ACTIVE / NOT YET JUDGED required")
    review = re.findall(r"(?m)^c354_post_authoring_review = (\S+)\s*$", section)
    reviewed = re.findall(r"(?m)^c354_reviewed_source_head = ([0-9a-f]{40})\s*$", section)
    b.require(review == ["PASS"] and len(reviewed) == 1, "C354 independent source review has not passed")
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
    names = ORIGINAL_CONSUMER + ADDITIONS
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








def direct_inputs(root, hash_file=b.sha256_file):
    """Use the unchanged strict resolver for all nine frozen native inputs."""
    return predecessor.direct_inputs(root, hash_file)


def _folder_contract(root, folder):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    b.require(folder.parent == root / "runs" and re.fullmatch(RUN_PREFIX + r"[0-9a-f]{32}", folder.name),
              "registered unique C354 folder required")
    for path in (root / "runs", root / ATTEMPT_DIRECTORY, folder):
        b.require(not path.is_symlink() and not (hasattr(path, "is_junction") and path.is_junction()),
                  "link/junction in C354 attempt path")
    return folder


def attempt_path(root, head):
    b.require(type(head) is str and b.HEX40.fullmatch(head), "invalid attempt HEAD")
    return Path(root).resolve() / ATTEMPT_DIRECTORY / (head + ".json")


def no_prior_attempt(root):
    root = Path(root).resolve()
    publication = root / "docs/experiment-run-logs/c354"
    b.require(not any((publication / name).exists() for name in ("latest.log", "latest.json")),
              "existing C354 publication requires review; no automatic retry")
    b.require(not (root / ATTEMPT_DIRECTORY).exists(), "existing C354 attempt requires review; no automatic retry")


def preflight(root, head, folder):
    root = Path(root).resolve()
    folder = _folder_contract(root, folder)
    reviewed = active_guard(root, head)
    no_prior_attempt(root)
    b.require(not folder.exists(), "C354 output folder already exists")
    identity = b.native_runtime_identity()
    b.require(Path(sys.executable).resolve() == (root / ".venv-py31315/Scripts/python.exe").resolve(),
              "registered project interpreter required")
    certificate = accepted_certificate(root)
    b.require(b.canonical_bytes(identity) == b.canonical_bytes(certificate["runtime"]["identity"]),
              "qualified runtime identity changed before reservation")
    b.git(root, "merge-base", "--is-ancestor", BASELINE_HEAD, head)
    source = check_source_reuse(root, head, certificate)
    inputs = direct_inputs(root)
    session = accepted_session(root, head)
    return dict(reviewed_source_head=reviewed, runtime_identity_sha256=b.digest(identity),
                source_sha256=b.digest(source), direct_inputs_sha256=b.digest(inputs),
                certificate_sha256=CERTIFICATE_SHA, accepted_session_sha256=b.digest(session))


def claim_attempt(root, head, folder):
    root = Path(root).resolve()
    folder = _folder_contract(root, folder)
    no_prior_attempt(root)
    b.require(not folder.exists(), "C354 output folder already exists")
    (root / "runs").mkdir(exist_ok=True)
    # The exclusive directory is the durable cross-HEAD claim. Even a crash
    # before its JSON write must block a second invocation.
    (root / ATTEMPT_DIRECTORY).mkdir(exist_ok=False)
    marker = dict(schema="fold-c354-attempt-v1", experiment_id=EXPERIMENT_ID,
                  invocation_head=head, folder=folder.relative_to(root).as_posix(),
                  certificate_sha256=CERTIFICATE_SHA, automatic_retry=False)
    b.write_new_json(attempt_path(root, head), marker)
    folder.mkdir(exist_ok=False)
    return marker


def check_attempt(root, head, folder):
    root = Path(root).resolve()
    folder = _folder_contract(root, folder)
    marker = b.read_json(b.regular_path(root, attempt_path(root, head).relative_to(root).as_posix()))
    expected = dict(schema="fold-c354-attempt-v1", experiment_id=EXPERIMENT_ID,
                    invocation_head=head, folder=folder.relative_to(root).as_posix(),
                    certificate_sha256=CERTIFICATE_SHA, automatic_retry=False)
    b.require(marker == expected and folder.is_dir(), "C354 attempt binding")
    b.require(sorted(path.name for path in (root / ATTEMPT_DIRECTORY).iterdir()) == [head + ".json"],
              "unexpected C354 attempt inventory")
    return marker


def build_plan(head):
    groups = []
    for module in TEST_MODULES:
        tests = list(shared.flatten(unittest.defaultTestLoader.loadTestsFromName(module)))
        b.require(tests and all(type(test).__module__ == module for test in tests), "actual C354 module loader")
        groups.append(dict(module=module, test_ids=[test.id() for test in tests]))
    plan = dict(schema="fold-c354-tests-v1", invocation_head=head,
                registration_sha256=b.digest(registration()), groups=groups,
                test_ids_sha256=b.digest([tid for row in groups for tid in row["test_ids"]]))
    validate_plan(plan)
    return plan


def validate_plan(plan):
    validate_registration()
    b.require(type(plan) is dict and set(plan) == {"schema", "invocation_head", "registration_sha256", "groups", "test_ids_sha256"},
              "C354 test plan fields")
    b.require(plan["schema"] == "fold-c354-tests-v1" and type(plan["invocation_head"]) is str
              and b.HEX40.fullmatch(plan["invocation_head"])
              and plan["registration_sha256"] == b.digest(registration()), "C354 test plan identity")
    b.require([row["module"] for row in plan["groups"]] == list(TEST_MODULES), "registered C354 test modules")
    ids = []
    for row in plan["groups"]:
        b.require(set(row) == {"module", "test_ids"} and type(row["test_ids"]) is list and row["test_ids"]
                  and all(type(tid) is str and tid.startswith(row["module"] + ".") for tid in row["test_ids"]),
                  "C354 test IDs")
        ids.extend(row["test_ids"])
    b.require(len(ids) == len(set(ids)) and b.digest(ids) == plan["test_ids_sha256"], "C354 ordered test identity")
    return ids


def fresh_command(root, folder, head, mode, *, context_sha=None, index=None, plan_sha=None):
    b.require(mode in ("module", "science", "verify"), "fresh C354 worker mode")
    b.require(type(context_sha) is str and b.HEX64.fullmatch(context_sha), "fresh context identity")
    cache = Path(folder) / "unused-bytecode" / (mode + "-" + str(index))
    args = [sys.executable, "-I", "-B", "-X", "faulthandler", "-X", "pycache_prefix=" + str(cache),
            "-u", str(Path(root) / "tools/c354_execution.py"), "--root", str(root), "--folder", str(folder),
            "--expected-head", head, "--mode", mode]
    args += ["--context-sha256", context_sha]
    if mode == "module":
        b.require(type(index) is int and index >= 0 and type(plan_sha) is str and b.HEX64.fullmatch(plan_sha),
                  "fresh module identity")
        args += ["--module-index", str(index), "--plan-sha256", plan_sha]
    else:
        b.require(index is None and plan_sha is None, "module arguments on non-module worker")
    return args


def _worker_context(root, folder, head, context_sha):
    active_guard(root, head)
    check_attempt(root, head, folder)
    b.require(type(context_sha) is str and b.HEX64.fullmatch(context_sha), "worker context hash required")
    path = Path(folder) / "context.json"
    b.require(b.sha256_file(path) == context_sha, "worker context bytes changed")
    value = b.read_json(path)
    b.require(value["schema"] == "fold-c354-context-v1" and value["invocation_head"] == head
              and value["registration"] == registration() and value["certificate_sha256"] == CERTIFICATE_SHA
              and b.digest(value) == context_sha, "C354 worker context identity")
    identity = shared.phase_identity(head)
    b.require(identity["runtime_identity_sha256"] == b.digest(value["runtime"]["identity"]),
              "worker runtime differs from held parent runtime")
    b.require(b.source_snapshot(root, head) == value["source"], "worker source snapshot differs")
    b.verify_direct_inputs(root, value["direct_inputs"])
    b.require(accepted_session(root, head) == value["accepted_session"], "worker accepted session changed")
    return value, identity


def _marker(logfile, name, expected):
    prefix = name + " = "
    rows = [b.strict_loads(line[len(prefix):]) for line in Path(logfile).read_text(encoding="utf-8").splitlines()
            if line.startswith(prefix)]
    b.require(len(rows) == 1 and rows[0] == expected, "C354 log marker mismatch: " + name)


def validate_module_proof(record, group, plan, plan_sha, index, launcher, logfile, context_sha, runtime):
    keys = {"schema", "invocation_head", "context_sha256", "plan_sha256", "index", "module", "identity", "result"}
    b.require(type(record) is dict and set(record) == keys and record["schema"] == "fold-c354-module-v1"
              and record["invocation_head"] == plan["invocation_head"] and record["context_sha256"] == context_sha
              and record["plan_sha256"] == plan_sha and type(record["index"]) is int and record["index"] == index
              and record["module"] == group["module"], "C354 module proof binding")
    relation = shared.check_phase_identity(record["identity"], plan["invocation_head"], runtime, launcher)
    b.check_test_result(record["result"], group["test_ids"])
    marker = dict(index=index, module=group["module"], tests=len(group["test_ids"]),
                  context_sha256=context_sha, **record["identity"])
    _marker(logfile, "c354_module_begin", marker)
    _marker(logfile, "c354_module_complete", marker)
    return relation


def module_worker(root, folder, head, context_sha, index, plan_sha):
    context, identity = _worker_context(root, folder, head, context_sha)
    plan_path = Path(folder) / "current/plan.json"
    b.require(b.sha256_file(plan_path) == plan_sha, "C354 plan bytes changed")
    plan = b.read_json(plan_path)
    validate_plan(plan)
    b.require(b.digest(plan) == plan_sha and plan["invocation_head"] == head
              and type(index) is int and 0 <= index < len(plan["groups"]),
              "C354 module invocation/index")
    group = plan["groups"][index]
    marker = dict(index=index, module=group["module"], tests=len(group["test_ids"]),
                  context_sha256=context_sha, **identity)
    emit("c354_module_begin", marker)
    result = shared.execute_tests(group["module"], group["test_ids"], historical=False)
    b.check_test_result(result, group["test_ids"])
    b.require(b.source_snapshot(root, head) == context["source"], "source changed during C354 contracts")
    b.require(shared.phase_identity(head) == identity, "runtime identity changed during C354 contracts")
    active_guard(root, head)
    record = dict(schema="fold-c354-module-v1", invocation_head=head, context_sha256=context_sha,
                  plan_sha256=plan_sha, index=index, module=group["module"], identity=identity, result=result)
    b.write_new_json(Path(folder) / "current" / f"module-{index:03d}.json", record)
    emit("c354_module_complete", marker)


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
        emit("c354_test_progress", dict(module=group["module"], index=index, completed=completed, total=len(ids)))
        logfile = target / f"module-{index:03d}.log"
        launcher = shared.run_logged(root, fresh_command(root, folder, head, "module", context_sha=context_sha,
                                    index=index, plan_sha=plan_sha), logfile, "C354-contract:" + group["module"],
                                     timeout=MODULE_TIMEOUT_SECONDS)
        record_path = target / f"module-{index:03d}.json"
        record = b.read_json(record_path)
        relation = validate_module_proof(record, group, plan, plan_sha, index, launcher, logfile,
                                         context_sha, context["runtime"])
        receipt_sha = b.sha256_file(record_path)
        b.require(receipt_sha == b.digest(record), "C354 module receipt bytes changed")
        rows.append(dict(index=index, launcher_pid=launcher, pid=record["identity"]["pid"],
                         parent_pid=record["identity"]["parent_pid"], process_relation=relation, exit_code=0,
                         receipt_sha256=receipt_sha, log_sha256=b.sha256_file(logfile)))
        completed += record["result"]["tests"]
    evidence = dict(schema="fold-c354-test-evidence-v1", plan=plan, tests=len(ids), modules=len(rows),
                    successful=True, proofs=rows)
    b.write_new_json(target / "evidence.json", evidence)
    return evidence


def verify_current_tests(folder, evidence, context, context_sha, hash_file=b.sha256_file):
    plan = evidence["plan"]
    ids = validate_plan(plan)
    target = Path(folder) / "current"
    b.require(b.read_json(target / "plan.json") == plan and b.read_json(target / "evidence.json") == evidence,
              "closed C354 test plan/evidence changed")
    plan_sha = hash_file(target / "plan.json")
    b.require(plan_sha == b.digest(plan) and hash_file(target / "evidence.json") == b.digest(evidence),
              "C354 test plan/evidence bytes changed")
    b.require(evidence["schema"] == "fold-c354-test-evidence-v1"
              and len(evidence["proofs"]) == len(plan["groups"]), "complete C354 test proof inventory")
    successful = []
    for index, (group, proof) in enumerate(zip(plan["groups"], evidence["proofs"], strict=True)):
        receipt_path, logfile = target / f"module-{index:03d}.json", target / f"module-{index:03d}.log"
        b.require(hash_file(receipt_path) == proof["receipt_sha256"] and hash_file(logfile) == proof["log_sha256"],
                  "C354 module proof bytes changed")
        record = b.read_json(receipt_path)
        b.require(b.digest(record) == proof["receipt_sha256"], "C354 module record/hash mismatch")
        relation = validate_module_proof(record, group, plan, plan_sha, index, proof["launcher_pid"], logfile,
                                         context_sha, context["runtime"])
        b.require(type(proof["index"]) is int and proof["index"] == index and type(proof["exit_code"]) is int
                  and proof["exit_code"] == 0 and proof["process_relation"] == relation
                  and proof["pid"] == record["identity"]["pid"] and proof["parent_pid"] == record["identity"]["parent_pid"],
                  "C354 process proof relation")
        successful.extend(record["result"]["success_ids"])
    b.require(successful == ids and type(evidence["tests"]) is int and evidence["tests"] == len(ids)
              and evidence["modules"] == len(plan["groups"]) and evidence["successful"] is True,
              "complete C354 test success sequence")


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
        raise ValueError("this C354 phase forbids training, optimizers and checkpoint writes")
    with patch.object(torch.Tensor, "backward", denied), patch.object(torch.autograd, "backward", denied), \
         patch.object(torch.optim.Optimizer, "__init__", denied), patch.object(torch, "save", denied):
        yield


def _frozen_contract(texts, stacks):
    models = tuple(texts.values()) + tuple(model for stack in stacks for model in stack.values())
    for model in models:
        b.require(not model.training and all(not p.requires_grad and p.grad is None for p in model.parameters()),
                  "existing text/memory models must remain frozen in evaluation mode")
    return native_spec().fingerprints(texts, stacks)


@contextlib.contextmanager
def selector_training_scope(texts, stacks):
    """Permit optimizers only over parameters owned by newly created selectors.

    Strong object references prevent recycled object IDs from acquiring ownership.
    The selector and optimizer patches are restored before any saved-only phase.
    Frozen models are read-only inputs; all new state is serialized as canonical JSON.
    """
    import torch
    from unittest.mock import patch
    from fold_lm.v05.memory_command_selector import CommandSelector
    before = _frozen_contract(texts, stacks)
    frozen = {id(p): p for model in tuple(texts.values()) + tuple(m for s in stacks for m in s.values())
              for p in model.parameters()}
    owned_models, owned, owners, trained = [], {}, {}, set()
    optimizers, optimizer_owners = [], {}
    result = dict(policy=TRAINING_POLICY, frozen_before=before, frozen_after=None,
                  frozen_models_unchanged=False, optimizer_constructions=0,
                  trained_selectors=0, selector_instances=0,
                  torch_checkpoint_writes=0, frozen_models_trainable=False)
    original_selector_init = CommandSelector.__init__
    original_optimizer_init = torch.optim.Optimizer.__init__
    original_add_group = torch.optim.Optimizer.add_param_group

    def register_selector(model, *args, **kwargs):
        original_selector_init(model, *args, **kwargs)
        parameters = tuple(model.parameters())
        b.require(parameters and all(id(p) not in frozen and id(p) not in owned for p in parameters),
                  "new selector parameter ownership")
        owner = len(owned_models)
        owned_models.append(model)
        for parameter in parameters:
            owned[id(parameter)] = parameter
            owners[id(parameter)] = owner
        result["selector_instances"] = len(owned_models)

    def guarded_optimizer(optimizer, params, defaults):
        items = list(params)
        groups = []
        flat = []
        if items and isinstance(items[0], dict):
            for item in items:
                b.require(type(item) is dict and "params" in item, "selector optimizer parameter group")
                group = dict(item, params=list(item["params"]))
                groups.append(group)
                flat.extend(group["params"])
            forwarded = groups
        else:
            flat = items
            forwarded = items
        b.require(flat and len({id(p) for p in flat}) == len(flat)
                  and all(id(p) in owned and owned[id(p)] is p and p.requires_grad for p in flat),
                  "optimizer contains non-selector or frozen parameters")
        owner_ids = {owners[id(p)] for p in flat}
        b.require(len(owner_ids) == 1, "optimizer mixes command selectors")
        owner = next(iter(owner_ids))
        b.require(owner not in trained and {id(p) for p in flat}
                  == {id(p) for p in owned_models[owner].parameters()},
                  "one complete optimizer per command selector")
        optimizer_owners[id(optimizer)] = owner
        optimizers.append(optimizer)
        original_optimizer_init(optimizer, forwarded, defaults)
        trained.add(owner)
        result["optimizer_constructions"] += 1
        result["trained_selectors"] = len(trained)

    def guarded_add_group(optimizer, param_group):
        b.require(id(optimizer) in optimizer_owners and type(param_group) is dict
                  and "params" in param_group, "unowned selector optimizer group")
        parameters = list(param_group["params"])
        owner = optimizer_owners[id(optimizer)]
        b.require(parameters and all(id(p) in owned and owned[id(p)] is p
                                    and owners[id(p)] == owner for p in parameters),
                  "optimizer group contains foreign or frozen parameters")
        return original_add_group(optimizer, dict(param_group, params=parameters))

    def deny_checkpoint_write(*args, **kwargs):
        raise ValueError("C354 selector state must use registered canonical JSON; torch.save is forbidden")

    with patch.object(CommandSelector, "__init__", register_selector), \
         patch.object(torch.optim.Optimizer, "__init__", guarded_optimizer), \
         patch.object(torch.optim.Optimizer, "add_param_group", guarded_add_group), \
         patch.object(torch, "save", deny_checkpoint_write):
        yield result
    after = _frozen_contract(texts, stacks)
    b.require(before == after, "frozen text/memory model fingerprints changed during selector training")
    result["frozen_after"] = after
    result["frozen_models_unchanged"] = True


def validate_training_scope(record):
    keys = {"policy", "frozen_before", "frozen_after", "frozen_models_unchanged", "optimizer_constructions",
            "trained_selectors", "selector_instances", "torch_checkpoint_writes", "frozen_models_trainable"}
    b.require(type(record) is dict and set(record) == keys and record["policy"] == TRAINING_POLICY,
              "C354 training scope fields")
    fingerprints = record["frozen_before"]
    native = native_spec()
    b.require(type(fingerprints) is dict and set(fingerprints) == {"text", "memory"}
              and set(fingerprints["text"]) == {str(seed) for seed in native.TEXT_SEEDS}
              and set(fingerprints["memory"]) == {str(i) for i in range(len(native.MEMORY_STACKS))},
              "complete C354 frozen model fingerprint inventory")
    hashes = list(fingerprints["text"].values())
    for row in fingerprints["memory"].values():
        b.require(type(row) is dict and set(row) == set(native.MEMORY_FAMILIES), "frozen memory families")
        hashes.extend(row.values())
    b.require(all(type(value) is str and b.HEX64.fullmatch(value) for value in hashes)
              and record["frozen_after"] == fingerprints and record["frozen_models_unchanged"] is True
              and record["frozen_models_trainable"] is False, "C354 frozen model preservation")
    expected = len(native.TEXT_SEEDS)
    b.require(type(record["optimizer_constructions"]) is int and record["optimizer_constructions"] == expected
              and type(record["trained_selectors"]) is int and record["trained_selectors"] == expected
              and type(record["selector_instances"]) is int and record["selector_instances"] >= expected
              and type(record["torch_checkpoint_writes"]) is int and record["torch_checkpoint_writes"] == 0,
              "C354 only five new selectors are trained")
    b.canonical_bytes(record)
    return record


def validate_scientific_summary(summary):
    b.require(type(summary) is dict and summary["schema"] == "fold-c354-text-memory-commands-summary-v1"
              and summary["experiment_id"] == EXPERIMENT_ID and summary["scientific_status"] in ("PASS", "FAIL")
              and type(summary["new_training_steps"]) is int
              and summary["new_training_steps"] == spec().work_inventory()["new_training_steps"]
              and summary["new_training_steps"] > 0 and summary["frozen_models_unchanged"] is True
              and summary["gate_f_candidate"] is False and summary["production_adoption"] is False,
              "C354 scientific summary identity/training boundary")
    b.canonical_bytes(summary)
    return summary


def execution_claims():
    return dict(historical_7010_reexecuted=False, shared_80_reexecuted=False,
        accepted_scientific_runs_reexecuted=False, new_command_selector_training=True,
        existing_model_training=False, training_policy=TRAINING_POLICY, baseline_evidence_reused=True,
        accepted_session_evidence_reused=True, current_c354_contracts_executed=True,
        learned_command_dispatch_executed=True, saved_verifier_model_forwards=0,
        gate_f_candidate=False, production_adoption=False)


def validate_load_receipt(root, receipt, inputs, source_pins):
    return predecessor.validate_load_receipt(root, receipt, inputs, source_pins)



def output_inventory(root, folder, names, hash_file=b.sha256_file):
    names = tuple(names)
    b.require(len(names) == len(set(names)), "duplicate C354 output name")
    rows = []
    for name in names:
        b.require(b.safe_relative(name) == name and "/" not in name, "C354 output basename")
        relative = (Path(folder) / "science" / name).relative_to(Path(root).resolve()).as_posix()
        path = b.regular_path(root, relative)
        row = dict(file=name, sha256=hash_file(path), serialized_bytes=path.stat().st_size)
        b.require(row["serialized_bytes"] > 0, "empty C354 output")
        rows.append(row)
    return rows



def science_worker(root, folder, head, context_sha):
    context, identity = _worker_context(root, folder, head, context_sha)
    science = spec()
    marker = dict(context_sha256=context_sha, **identity)
    emit("c354_science_begin", marker)
    emit("scientific_executed", True)
    started = time.monotonic()
    with no_training(), no_model_forwards():
        texts, stacks, loaded = native_spec().load_native_models(Path(root) / C350_SUMMARY_PATH,
            Path(root) / C223_SUMMARY_PATH, root=root, source_pins=context["source_pins"])
    validate_load_receipt(root, loaded, context["direct_inputs"], context["source_pins"])
    with selector_training_scope(texts, stacks) as training:
        # Native execution always uses the registered full workload, no fixture overrides.
        result = science.run_science(Path(folder) / "science", texts, stacks)
        b.require(type(result) is dict and set(result) == {"summary", "artifacts"}, "C354 science result fields")
        summary = validate_scientific_summary(result["summary"])
        outputs = output_inventory(root, folder, science.OUTPUTS)
        b.require(result["artifacts"] == outputs, "C354 science reported output descriptors differ")
    validate_training_scope(training)
    b.require(shared.phase_identity(head) == identity, "native science runtime identity changed")
    b.require(b.source_snapshot(root, head) == context["source"], "source changed during C354 science")
    b.verify_direct_inputs(root, context["direct_inputs"])
    b.require(accepted_session(root, head) == context["accepted_session"], "accepted session changed")
    active_guard(root, head)
    record = dict(schema="fold-c354-science-receipt-v1", invocation_head=head, context_sha256=context_sha,
                  registration_sha256=b.digest(registration()), identity=identity, native_load=loaded,
                  training_scope=training, outputs=outputs, summary=summary,
                  seconds=round(time.monotonic() - started, 6))
    b.write_new_json(Path(folder) / "science-receipt.json", record)
    emit("c354_science_complete", marker)
    emit("c354_science_result", dict(scientific_status=summary["scientific_status"],
                                    new_training_steps=summary["new_training_steps"], seconds=record["seconds"]))


def validate_science_proof(root, folder, record, evidence, context, context_sha, hash_file=b.sha256_file):
    b.require(type(record) is dict and set(record) == {"schema", "invocation_head", "context_sha256",
              "registration_sha256", "identity", "native_load", "training_scope", "outputs", "summary", "seconds"}
              and record["schema"] == "fold-c354-science-receipt-v1"
              and record["invocation_head"] == context["invocation_head"]
              and record["context_sha256"] == context_sha
              and record["registration_sha256"] == b.digest(registration()), "C354 science receipt identity")
    b.require(type(evidence) is dict and set(evidence) == {"launcher_pid", "process_relation", "exit_code",
              "receipt_sha256", "log_sha256"}, "C354 science process proof fields")
    relation = shared.check_phase_identity(record["identity"], context["invocation_head"],
                                           context["runtime"], evidence["launcher_pid"])
    b.require(evidence["process_relation"] == relation and evidence["exit_code"] == 0
              and type(evidence["exit_code"]) is int, "C354 science process proof")
    receipt_path, logfile = Path(folder) / "science-receipt.json", Path(folder) / "science.log"
    b.require(hash_file(receipt_path) == evidence["receipt_sha256"] == b.digest(record)
              and hash_file(logfile) == evidence["log_sha256"], "C354 science proof bytes changed")
    marker = dict(context_sha256=context_sha, **record["identity"])
    _marker(logfile, "c354_science_begin", marker)
    _marker(logfile, "c354_science_complete", marker)
    validate_load_receipt(root, record["native_load"], context["direct_inputs"], context["source_pins"])
    validate_training_scope(record["training_scope"])
    b.require(record["outputs"] == output_inventory(root, folder, spec().OUTPUTS, hash_file),
              "C354 science output inventory changed")
    b.require(type(record["seconds"]) in (int, float) and record["seconds"] >= 0, "C354 science timing")
    return validate_scientific_summary(record["summary"])


def run_science(root, folder, head, context, context_sha):
    logfile = Path(folder) / "science.log"
    launcher = shared.run_logged(root, fresh_command(root, folder, head, "science", context_sha=context_sha),
                                 logfile, "C354-train-and-evaluate-commands", timeout=PHASE_TIMEOUT_SECONDS)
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
        "registration_sha256", "certificate_sha256", "runtime_identity_sha256", "accepted_session",
        "current_tests", "science_proof", "science_summary", "phase_seconds", "claims"}, "C354 candidate fields")
    b.require(candidate["schema"] == "fold-c354-execution-candidate-v1"
              and candidate["experiment_id"] == EXPERIMENT_ID and candidate["stage"] == STAGE
              and candidate["execution_revision"] == EXECUTION_REVISION
              and type(candidate["invocation_head"]) is str and b.HEX40.fullmatch(candidate["invocation_head"])
              and type(candidate["context_sha256"]) is str and b.HEX64.fullmatch(candidate["context_sha256"])
              and type(candidate["runtime_identity_sha256"]) is str and b.HEX64.fullmatch(candidate["runtime_identity_sha256"])
              and candidate["registration_sha256"] == b.digest(registration())
              and candidate["certificate_sha256"] == CERTIFICATE_SHA, "C354 candidate identity")
    b.require(candidate["claims"] == execution_claims(), "C354 claim boundary")
    expected_parent = dict(parent_registration(), scientific_status="PASS", scientific_execution_valid=True,
                           parent_science_reexecuted=False, parent_raw_archives_read=False)
    b.require(candidate["accepted_session"] == expected_parent, "C354 accepted parent evidence binding")
    validate_scientific_summary(candidate["science_summary"])
    validate_plan(candidate["current_tests"]["plan"])
    b.require(candidate["current_tests"]["plan"]["invocation_head"] == candidate["invocation_head"], "current test invocation")
    b.require(type(candidate["phase_seconds"]) is dict
              and all(type(value) in (int, float) and value >= 0 for value in candidate["phase_seconds"].values()),
              "C354 nonnegative phase times")
    b.canonical_bytes(candidate)
    return candidate


def verify_saved_candidate(root, folder, head, candidate, context, hash_file=b.sha256_file):
    validate_candidate(candidate)
    context_sha = candidate["context_sha256"]
    b.require(candidate["invocation_head"] == head and context["invocation_head"] == head
              and hash_file(Path(folder) / "context.json") == context_sha == b.digest(context), "candidate/context binding")
    b.require(candidate["runtime_identity_sha256"] == b.digest(context["runtime"]["identity"]), "candidate runtime binding")
    b.require(candidate["accepted_session"] == context["accepted_session"]
              == accepted_session(root, head, hash_file), "current accepted parent evidence changed")
    b.require(build_plan(head) == candidate["current_tests"]["plan"], "current actual loader changed")
    verify_current_tests(folder, candidate["current_tests"], context, context_sha, hash_file)
    record = b.read_json(Path(folder) / "science-receipt.json")
    summary = validate_science_proof(root, folder, record, candidate["science_proof"], context, context_sha, hash_file)
    with no_model_forwards(deny_checkpoint_io=True), no_training():
        replay = spec().verify_outputs(Path(folder) / "science", record["outputs"])
    b.require(replay == summary == candidate["science_summary"], "fresh saved C354 reconstruction differs")
    return replay


def verify_worker(root, folder, head, context_sha):
    context, identity = _worker_context(root, folder, head, context_sha)
    candidate_path = Path(folder) / "execution-candidate.json"
    started = time.monotonic()
    with shared.locked_cache(root, folder, "c354-independent") as cache:
        candidate_sha = cache.sha(candidate_path)
        candidate = validate_candidate(b.read_json(candidate_path))
        b.require(candidate_sha == b.digest(candidate) and candidate["context_sha256"] == context_sha, "sealed C354 candidate")
        certificate = b.load_verified_baseline(root, Path(root) / CERTIFICATE_PATH, CERTIFICATE_SHA,
            expected_head=head, allowed_additions=ADDITIONS, consumer_source_pins=consumer_pins(root, head), hash_file=cache.sha)
        source = b.source_snapshot(root, head, cache.sha)
        b.require(source == context["source"] and certificate["runtime"] == context["runtime"], "independent C354 source/runtime")
        b.require(b.tree_blobs(root, head) == context["source_pins"]
                  and direct_inputs(root, cache.sha) == context["direct_inputs"], "independent direct source/input closure")
        verify_saved_candidate(root, folder, head, candidate, context, cache.sha)
        b.require(shared.phase_identity(head) == identity, "independent verifier runtime changed")
    active_guard(root, head)
    receipt = dict(schema="fold-c354-independent-v1", status="PASS", invocation_head=head,
                   candidate_sha256=candidate_sha, context_sha256=context_sha, identity=identity,
                   model_forwards=0, saved_reconstruction=True, seconds=round(time.monotonic() - started, 6))
    b.write_new_json(Path(folder) / "independent-verification.json", receipt)
    emit("c354_independent_verifier", dict(status="PASS", candidate_sha256=candidate_sha,
                                         model_forwards=0, seconds=receipt["seconds"]))


def finalize_envelope(candidate, receipt, launcher):
    """Bind a completed verifier; writing final artifacts occurs after lease exit."""
    validate_candidate(candidate)
    b.require(type(receipt) is dict and set(receipt) == {"schema", "status", "invocation_head", "candidate_sha256",
              "context_sha256", "identity", "model_forwards", "saved_reconstruction", "seconds"}
              and receipt["schema"] == "fold-c354-independent-v1" and receipt["status"] == "PASS"
              and receipt["invocation_head"] == candidate["invocation_head"]
              and receipt["candidate_sha256"] == b.digest(candidate)
              and receipt["context_sha256"] == candidate["context_sha256"]
              and type(receipt["model_forwards"]) is int and receipt["model_forwards"] == 0
              and receipt["saved_reconstruction"] is True, "independent C354 verifier binding")
    identity = receipt["identity"]
    b.require(type(identity) is dict and set(identity) == {"invocation_head", "pid", "parent_pid", "runtime_identity_sha256"}
              and identity["invocation_head"] == candidate["invocation_head"]
              and identity["runtime_identity_sha256"] == candidate["runtime_identity_sha256"], "independent C354 invocation/runtime")
    relation = b.process_relation(launcher, identity["pid"], identity["parent_pid"])
    return dict(schema="fold-c354-execution-envelope-v1", experiment_id=EXPERIMENT_ID,
                invocation_head=candidate["invocation_head"], execution_revision=EXECUTION_REVISION,
                scientific_status=candidate["science_summary"]["scientific_status"], scientific_execution_valid=True,
                registration_sha256=candidate["registration_sha256"], certificate_sha256=CERTIFICATE_SHA,
                candidate_sha256=b.digest(candidate), context_sha256=candidate["context_sha256"],
                runtime_identity_sha256=candidate["runtime_identity_sha256"],
                independent_verification=dict(receipt, launcher_pid=launcher, process_relation=relation),
                gate_f_candidate=False, production_adoption=False)


def run_saved_verifier(root, folder, head, context_sha):
    launcher = shared.run_logged(root, fresh_command(root, folder, head, "verify", context_sha=context_sha),
                                 Path(folder) / "independent-verification.log", "C354-independent-verifier",
                                 timeout=PHASE_TIMEOUT_SECONDS)
    return b.read_json(Path(folder) / "independent-verification.json"), launcher


def check_parent_runtime(head, runtime):
    identity = shared.phase_identity(head)
    b.require(identity["runtime_identity_sha256"] == b.digest(runtime["identity"]),
              "C354 parent runtime identity changed")
    return identity


def run(root, folder, head):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    reviewed = active_guard(root, head)
    check_attempt(root, head, folder)
    b.write_new_json(folder / "execution-started.json", dict(invocation_head=head, experiment_id=EXPERIMENT_ID))
    phase_seconds = {}
    with shared.locked_cache(root, folder, "c354-execution") as cache:
        started = time.monotonic()
        certificate = b.load_verified_baseline(root, root / CERTIFICATE_PATH, CERTIFICATE_SHA,
            expected_head=head, allowed_additions=ADDITIONS, consumer_source_pins=consumer_pins(root, head), hash_file=cache.sha)
        source = b.source_snapshot(root, head, cache.sha)
        inputs = direct_inputs(root, cache.sha)
        session = accepted_session(root, head, cache.sha)
        context = dict(schema="fold-c354-context-v1", invocation_head=head, reviewed_source_head=reviewed,
                       registration=registration(), certificate_sha256=CERTIFICATE_SHA, source=source,
                       source_pins=b.tree_blobs(root, head), runtime=certificate["runtime"], direct_inputs=inputs,
                       accepted_session=session)
        b.write_new_json(folder / "context.json", context)
        context_sha = cache.sha(folder / "context.json")
        phase_seconds["baseline_runtime_and_direct_protection"] = round(time.monotonic() - started, 6)
        emit("c354_baseline_reuse", dict(certificate_sha256=CERTIFICATE_SHA, historical_tests=7010,
             current_shared_tests=80, tests_reexecuted=False, accepted_session=session, current_source_files=sum(len(source[k]) for k in
             ("frozen", "controls", "unqualified_consumer")), direct_scientific_inputs=len(inputs),
             runtime_files=len(certificate["runtime"]["inventory"]["files"])))
        started = time.monotonic()
        current_tests = execute_current_tests(root, folder, head, context, context_sha)
        check_parent_runtime(head, context["runtime"])
        phase_seconds["current_c354_contracts"] = round(time.monotonic() - started, 6)
        started = time.monotonic()
        science, proof = run_science(root, folder, head, context, context_sha)
        phase_seconds["command_selector_training_and_evaluation"] = round(time.monotonic() - started, 6)
        candidate = dict(schema="fold-c354-execution-candidate-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
            execution_revision=EXECUTION_REVISION, invocation_head=head, context_sha256=context_sha,
            registration_sha256=b.digest(registration()), certificate_sha256=CERTIFICATE_SHA,
            runtime_identity_sha256=b.digest(context["runtime"]["identity"]), accepted_session=session,
            current_tests=current_tests, science_proof=proof, science_summary=science["summary"],
            phase_seconds=phase_seconds,
            claims=execution_claims())
        validate_candidate(candidate)
        b.write_new_json(folder / "execution-candidate.json", candidate)
        candidate_sha = cache.sha(folder / "execution-candidate.json")
        b.require(candidate_sha == b.digest(candidate), "C354 candidate byte binding")
        # Parent retains all deciding leases while the separate verifier repeats
        # its full source/runtime/input checks and saved-only reconstruction.
        receipt, launcher = run_saved_verifier(root, folder, head, context_sha)
        shared.check_phase_identity(receipt["identity"], head, context["runtime"], launcher)
        b.require(cache.sha(folder / "independent-verification.json") == b.digest(receipt),
                  "independent verifier receipt bytes changed")
        verifier_proof = dict(receipt_sha256=cache.sha(folder / "independent-verification.json"),
                              log_sha256=cache.sha(folder / "independent-verification.log"))
        _marker(folder / "independent-verification.log", "c354_independent_verifier",
                {key: receipt[key] for key in ("status", "candidate_sha256", "model_forwards", "seconds")})
        verify_current_tests(folder, current_tests, context, context_sha, cache.sha)
        validate_science_proof(root, folder, science, proof, context, context_sha, cache.sha)
        check_parent_runtime(head, context["runtime"])
        final = finalize_envelope(candidate, receipt, launcher)
        final["independent_verifier_proof"] = verifier_proof
        # locked_cache rechecks every leased file with an uncached independent
        # reference read on exit. A failure leaves no valid final envelope.
    active_guard(root, head)
    summary = dict(schema="fold-c354-execution-summary-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
        commit_sha=head, scientific_execution_valid=True, status=science["summary"]["scientific_status"],
        validation_summary=science["summary"], artifacts=science["outputs"],
        registration_sha256=b.digest(registration()), baseline_certificate_sha256=CERTIFICATE_SHA,
        reused_evidence=dict(historical_tests=7010, historical_modules=251, shared_tests=80,
                             baseline_invocation_head=BASELINE_HEAD, reexecuted=False, accepted_session=session),
        current_tests=current_tests, direct_inputs=inputs,
        source=dict(head=head, tree=source["tree"], frozen_sha256=source["frozen_sha256"],
                    controls_sha256=source["controls_sha256"], unqualified_consumer_sha256=source["unqualified_consumer_sha256"]),
        context_sha256=context_sha, candidate_sha256=candidate_sha, phase_seconds=phase_seconds,
        native_load=science["native_load"], training_scope=science["training_scope"],
        science_process_proof=proof, independent_verifier_proof=verifier_proof,
        gate_f_candidate=False, production_adoption=False)
    b.require(len(b.canonical_bytes(summary)) < 6 * 1024 * 1024, "bounded C354 public summary")
    b.write_new_json(folder / "summary.json", summary)
    final["summary_sha256"] = b.sha256_file(folder / "summary.json")
    b.write_new_json(folder / "execution-envelope.json", final)
    emit("c354_execution_summary_record", summary)
    emit("c354_execution_envelope", dict(path=str(folder / "execution-envelope.json"),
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
        emit("c354_preflight", dict(status="PASS", **checked))
        emit("c354_attempt", marker)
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
