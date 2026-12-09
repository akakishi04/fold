"""C353 native session persistence and fresh-process resume using accepted Q1.

The old 7010/80 software evidence is reused explicitly. Only the registered
C353 contracts and the new producer/resume pair run here; historical science and
qualification are never restarted. Every invocation retains its attempt.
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
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verification_baseline as shared
import c352_execution as predecessor

boundary = shared.boundary
b = boundary
EXPERIMENT_ID = "C353-v5f-session-resume"
STAGE = "V5-F-SESSION-RESUME"
EXECUTION_REVISION = "C353-R0"
BRANCH = b.BRANCH
BASELINE_HEAD = "ddf81e1d1df34ab71fda7be17e700a4275839ad0"
BASELINE_REVIEWED_HEAD = "1eb7d84f5f0174d318b1c0107aa6d36bdb20043c"
BASELINE_PUBLICATION = "8c1eddf87835877e32febc18376dd4d6f823fea3"
CERTIFICATE_SHA = "c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5"
CERTIFICATE_PATH = "runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json"
SCIENCE_MANIFEST_SHA = "2c3d3b25f9c504389f9ab0acdbf95bc9e8ccdae2beb4f7f721c861b3a527f35c"
CASES_SHA = "775a51d933a9a0aa988ad9fbbc882dc9b0b04baeb7bceb5bf4227378c7008ef9"
REGISTRATION_SHA = "e0fd53a7dd0d04c9fcea93b9bd1b8b29fe486788ebbcdad642c2507ab7e54b3c"
C352_ACCEPTANCE_HEAD = "63cad2b2e3f9b93ba75e5398ef1686305521b89b"
C352_EXECUTION_HEAD = "e9de96d7eba43ee8057c3c6427b34b82fd4641ce"
C352_PUBLICATION_HEAD = "ee1e83e2df66ee8a2242f0172f85bfe0ae203a75"
C352_SUMMARY_SHA = "b18a0c0002f7105e8dfcc6e90a04c4eef804623bab1922e9f295b421d712ed1c"
C352_ENVELOPE_SHA = "290ab25e45675e157c02ca4670207ffd0c364b61220951e213cde119311ed0eb"
C352_LOG_BLOB = "19f37a16570a5224cdfadb9fa9df3ed1ae24f3d2"
C352_METADATA_BLOB = "571f4bcc0dde0239472a7060799c3ac2995011c6"
C352_LOG_PATH = "docs/experiment-run-logs/c352/latest.log"
C352_METADATA_PATH = "docs/experiment-run-logs/c352/latest.json"
C350_SUMMARY_PATH = b.HISTORICAL_FOLDER + "/science/summary.json"
C223_SUMMARY_PATH = "runs/c223-v5f-request-freshness-56cfd6d212764ccf98e7789aa964de52/summary.json"
ADDITIONS = (
    "tools/c352_execution.py", "tools/invoke_c352.ps1",
    "tests_lm/test_v05_c352_execution.py", "docs/c352-execution-registration.md",
    "docs/experiment-ledger-addendum-c352-acceptance.md",
    "fold_lm/v05/text_memory_session.py",
    "tests_lm/test_v05_c353_text_memory_session.py",
    "fold_lm/v05_benchmarks/model_c353_session_resume.py",
    "tests_lm/test_v05_c353_session_resume.py",
    "tools/c353_execution.py", "tools/invoke_c353.ps1",
    "tests_lm/test_v05_c353_execution.py", "docs/c353-session-resume-preregistration.md",
    "docs/c353-execution-registration.md",
)
TEST_MODULES = (
    "tests_lm.test_v05_c352_text_memory_connection",
    "tests_lm.test_v05_c353_text_memory_session",
    "tests_lm.test_v05_c353_session_resume",
    "tests_lm.test_v05_c353_execution",
)
ORIGINAL_CONSUMER = tuple(sorted(b.NON_BASELINE_CONSUMER_FILES))
RUN_PREFIX = "c353-session-resume-"
MODES = ("reserve", "run", "module", "prepare", "resume", "verify")
ATTEMPT_DIRECTORY = "runs/c353-attempts"
PHASE_TIMEOUT_SECONDS = 3600
MODULE_TIMEOUT_SECONDS = 1800
MAX_LOCKED_FILES = shared.MAX_LOCKED_FILES


def spec():
    return importlib.import_module("fold_lm.v05_benchmarks.model_c353_session_resume")


def native_spec():
    return predecessor.spec()


def emit(name, value):
    print(name + " = " + b.canonical_bytes(value).decode("utf-8").rstrip(), flush=True)


def parent_registration():
    return dict(acceptance_head=C352_ACCEPTANCE_HEAD, execution_head=C352_EXECUTION_HEAD,
                publication_head=C352_PUBLICATION_HEAD, summary_sha256=C352_SUMMARY_SHA,
                envelope_sha256=C352_ENVELOPE_SHA, log_path=C352_LOG_PATH,
                log_blob=C352_LOG_BLOB, metadata_path=C352_METADATA_PATH,
                metadata_blob=C352_METADATA_BLOB)


def accepted_connection(root, head, hash_file=b.sha256_file):
    """Read immutable tracked acceptance records, not the parent's raw run archive."""
    root = Path(root).resolve()
    tree = b.tree_blobs(root, head)
    for name, oid in ((C352_LOG_PATH, C352_LOG_BLOB), (C352_METADATA_PATH, C352_METADATA_BLOB)):
        b.require(tree.get(name) == oid, "accepted C352 publication blob changed: " + name)
        path = b.regular_path(root, name)
        expected = hash_file(path)
        raw = b.verify_source_bytes(path, oid)
        b.require(__import__("hashlib").sha256(raw).hexdigest() == expected,
                  "accepted C352 publication changed while reading")
    b.git(root, "merge-base", "--is-ancestor", C352_ACCEPTANCE_HEAD, head)
    text = (root / C352_LOG_PATH).read_text(encoding="utf-8")
    def record(label):
        rows = [b.strict_loads(line[len(label) + 3:]) for line in text.splitlines()
                if line.startswith(label + " = ")]
        b.require(len(rows) == 1, "unique accepted C352 record required: " + label)
        return rows[0]
    summary = record("c352_execution_summary_record")
    wrapper = record("c352_execution_envelope")
    b.require(type(wrapper) is dict and set(wrapper) == {"path", "sha256", "record"},
              "accepted C352 envelope wrapper")
    envelope = wrapper["record"]
    b.require(b.digest(summary) == C352_SUMMARY_SHA
              and b.digest(envelope) == wrapper["sha256"] == C352_ENVELOPE_SHA,
              "accepted C352 summary/envelope digest")
    b.require(summary["schema"] == "fold-c352-execution-summary-v1"
              and envelope["schema"] == "fold-c352-execution-envelope-v1"
              and summary["commit_sha"] == envelope["invocation_head"] == C352_EXECUTION_HEAD
              and summary["status"] == envelope["scientific_status"] == "PASS"
              and summary["scientific_execution_valid"] is True
              and envelope["scientific_execution_valid"] is True
              and summary["gate_f_candidate"] is False and summary["production_adoption"] is False,
              "accepted C352 bounded pass identity")
    metadata = b.read_json(root / C352_METADATA_PATH)
    b.require(metadata["schema"] == "fold-experiment-run-log-v1"
              and metadata["experiment_id"] == "C352" and metadata["execution_head"] == C352_EXECUTION_HEAD,
              "accepted C352 publication metadata")
    b.require(record("scientific_status") == "PASS" and record("run_execution_valid") is True,
              "accepted C352 terminal outcome")
    return dict(parent_registration(), scientific_status="PASS", scientific_execution_valid=True,
                parent_science_reexecuted=False, parent_raw_archives_read=False)


def registration():
    science = spec()
    return dict(schema="fold-c353-registration-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
                execution_revision=EXECUTION_REVISION, science_manifest_sha256=SCIENCE_MANIFEST_SHA,
                cases_sha256=CASES_SHA,
                baseline=dict(qualification_id=b.QUALIFICATION_ID, invocation_head=BASELINE_HEAD,
                              reviewed_source_head=BASELINE_REVIEWED_HEAD, publication_head=BASELINE_PUBLICATION,
                              certificate_path=CERTIFICATE_PATH, certificate_sha256=CERTIFICATE_SHA),
                parent_acceptance=parent_registration(),
                allowed_additions=list(ADDITIONS), original_unqualified_consumer=list(ORIGINAL_CONSUMER),
                scientific_own=list(science.OWN),
                current_test_modules=list(TEST_MODULES), historical_tests_reexecuted=False,
                shared_baseline_tests_reexecuted=False, scientific_training_requested=False,
                run_prefix=RUN_PREFIX, work=science.work_inventory(), outputs=list(science.OUTPUTS),
                prepared_outputs=list(science.PREPARED_OUTPUTS), final_outputs=list(science.FINAL_OUTPUTS),
                science_processes=["prepare", "resume"], fresh_worker_tokens=True,
                scientific_criterion=science.manifest()["primary_gate"], gate_f_candidate=False,
                production_adoption=False, direct_scientific_inputs=9,
                execution_outputs=["execution-started.json", "context.json", "prepare-receipt.json", "prepare.log",
                                   "resume-receipt.json", "resume.log", "execution-candidate.json",
                                   "independent-verification.json", "independent-verification.log",
                                   "summary.json", "execution-envelope.json"],
                phase_timeout_seconds=PHASE_TIMEOUT_SECONDS, module_timeout_seconds=MODULE_TIMEOUT_SECONDS)


def validate_registration():
    science = spec()
    b.require(b.digest(science.manifest()) == SCIENCE_MANIFEST_SHA
              and b.digest(science.cases()) == CASES_SHA, "frozen C353 science manifest/cases changed")
    b.require(tuple(science.PREPARED_OUTPUTS) + tuple(science.FINAL_OUTPUTS) == tuple(science.OUTPUTS)
              and len(science.OUTPUTS) == len(set(science.OUTPUTS))
              and all(b.safe_relative(name) == name and "/" not in name for name in science.OUTPUTS),
              "registered exclusive C353 output inventory")
    b.require(set(science.OWN) <= set(ADDITIONS), "C353 science sources absent from addition pins")
    value = registration()
    b.require(b.digest(value) == REGISTRATION_SHA, "C353 execution registration seal changed")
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
    b.require([(number, status.strip()) for number, status in active] == [("353", "NOT YET JUDGED")],
              "C353 uniquely ACTIVE / NOT YET JUDGED required")
    review = re.findall(r"(?m)^c353_post_authoring_review = (\S+)\s*$", section)
    reviewed = re.findall(r"(?m)^c353_reviewed_source_head = ([0-9a-f]{40})\s*$", section)
    b.require(review == ["PASS"] and len(reviewed) == 1, "C353 independent source review has not passed")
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
    """The unchanged loader still consumes exactly the same nine model inputs."""
    return predecessor.direct_inputs(root, hash_file)


def _folder_contract(root, folder):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    b.require(folder.parent == root / "runs" and re.fullmatch(RUN_PREFIX + r"[0-9a-f]{32}", folder.name),
              "registered unique C353 folder required")
    for path in (root / "runs", root / ATTEMPT_DIRECTORY, folder):
        b.require(not path.is_symlink() and not (hasattr(path, "is_junction") and path.is_junction()),
                  "link/junction in C353 attempt path")
    return folder


def attempt_path(root, head):
    b.require(type(head) is str and b.HEX40.fullmatch(head), "invalid attempt HEAD")
    return Path(root).resolve() / ATTEMPT_DIRECTORY / (head + ".json")


def no_prior_attempt(root):
    root = Path(root).resolve()
    publication = root / "docs/experiment-run-logs/c353"
    b.require(not any((publication / name).exists() for name in ("latest.log", "latest.json")),
              "existing C353 publication requires review; no automatic retry")
    b.require(not (root / ATTEMPT_DIRECTORY).exists(), "existing C353 attempt requires review; no automatic retry")


def preflight(root, head, folder):
    root = Path(root).resolve()
    folder = _folder_contract(root, folder)
    reviewed = active_guard(root, head)
    no_prior_attempt(root)
    b.require(not folder.exists(), "C353 output folder already exists")
    identity = b.native_runtime_identity()
    b.require(Path(sys.executable).resolve() == (root / ".venv-py31315/Scripts/python.exe").resolve(),
              "registered project interpreter required")
    certificate = accepted_certificate(root)
    b.require(b.canonical_bytes(identity) == b.canonical_bytes(certificate["runtime"]["identity"]),
              "qualified runtime identity changed before reservation")
    b.git(root, "merge-base", "--is-ancestor", BASELINE_HEAD, head)
    source = check_source_reuse(root, head, certificate)
    connection = accepted_connection(root, head)
    inputs = direct_inputs(root)
    return dict(reviewed_source_head=reviewed, runtime_identity_sha256=b.digest(identity),
                source_sha256=b.digest(source), direct_inputs_sha256=b.digest(inputs),
                certificate_sha256=CERTIFICATE_SHA, accepted_connection_sha256=b.digest(connection))


def claim_attempt(root, head, folder):
    root = Path(root).resolve()
    folder = _folder_contract(root, folder)
    no_prior_attempt(root)
    b.require(not folder.exists(), "C353 output folder already exists")
    (root / "runs").mkdir(exist_ok=True)
    # The exclusive directory is the durable cross-HEAD claim. Even a crash
    # before its JSON write must block a second invocation.
    (root / ATTEMPT_DIRECTORY).mkdir(exist_ok=False)
    marker = dict(schema="fold-c353-attempt-v1", experiment_id=EXPERIMENT_ID,
                  invocation_head=head, folder=folder.relative_to(root).as_posix(),
                  certificate_sha256=CERTIFICATE_SHA, automatic_retry=False)
    b.write_new_json(attempt_path(root, head), marker)
    folder.mkdir(exist_ok=False)
    return marker


def check_attempt(root, head, folder):
    root = Path(root).resolve()
    folder = _folder_contract(root, folder)
    marker = b.read_json(b.regular_path(root, attempt_path(root, head).relative_to(root).as_posix()))
    expected = dict(schema="fold-c353-attempt-v1", experiment_id=EXPERIMENT_ID,
                    invocation_head=head, folder=folder.relative_to(root).as_posix(),
                    certificate_sha256=CERTIFICATE_SHA, automatic_retry=False)
    b.require(marker == expected and folder.is_dir(), "C353 attempt binding")
    b.require(sorted(path.name for path in (root / ATTEMPT_DIRECTORY).iterdir()) == [head + ".json"],
              "unexpected C353 attempt inventory")
    return marker


def build_plan(head):
    groups = []
    for module in TEST_MODULES:
        tests = list(shared.flatten(unittest.defaultTestLoader.loadTestsFromName(module)))
        b.require(tests and all(type(test).__module__ == module for test in tests), "actual C353 module loader")
        groups.append(dict(module=module, test_ids=[test.id() for test in tests]))
    plan = dict(schema="fold-c353-tests-v1", invocation_head=head,
                registration_sha256=b.digest(registration()), groups=groups,
                test_ids_sha256=b.digest([tid for row in groups for tid in row["test_ids"]]))
    validate_plan(plan)
    return plan


def validate_plan(plan):
    validate_registration()
    b.require(type(plan) is dict and set(plan) == {"schema", "invocation_head", "registration_sha256", "groups", "test_ids_sha256"},
              "C353 test plan fields")
    b.require(plan["schema"] == "fold-c353-tests-v1" and type(plan["invocation_head"]) is str
              and b.HEX40.fullmatch(plan["invocation_head"])
              and plan["registration_sha256"] == b.digest(registration()), "C353 test plan identity")
    b.require([row["module"] for row in plan["groups"]] == list(TEST_MODULES), "registered C353 test modules")
    ids = []
    for row in plan["groups"]:
        b.require(set(row) == {"module", "test_ids"} and type(row["test_ids"]) is list and row["test_ids"]
                  and all(type(tid) is str and tid.startswith(row["module"] + ".") for tid in row["test_ids"]),
                  "C353 test IDs")
        ids.extend(row["test_ids"])
    b.require(len(ids) == len(set(ids)) and b.digest(ids) == plan["test_ids_sha256"], "C353 ordered test identity")
    return ids


def fresh_command(root, folder, head, mode, *, context_sha=None, index=None, plan_sha=None, prepare_sha=None, worker_token=None):
    b.require(mode in ("module", "prepare", "resume", "verify"), "fresh C353 worker mode")
    cache = Path(folder) / "unused-bytecode" / (mode + "-" + str(index))
    args = [sys.executable, "-I", "-B", "-X", "faulthandler", "-X", "pycache_prefix=" + str(cache),
            "-u", str(Path(root) / "tools/c353_execution.py"), "--root", str(root), "--folder", str(folder),
            "--expected-head", head, "--mode", mode]
    if context_sha is not None:
        b.require(type(context_sha) is str and b.HEX64.fullmatch(context_sha), "fresh context identity")
        args += ["--context-sha256", context_sha]
    if mode == "module":
        b.require(type(index) is int and index >= 0 and type(plan_sha) is str and b.HEX64.fullmatch(plan_sha),
                  "fresh module identity")
        args += ["--module-index", str(index), "--plan-sha256", plan_sha]
    else:
        b.require(index is None and plan_sha is None, "module arguments on non-module worker")
    if mode in ("prepare", "resume"):
        b.require(type(worker_token) is str and re.fullmatch(r"[0-9a-f]{32}", worker_token), "fresh science worker token")
        args += ["--worker-token", worker_token]
    else:
        b.require(worker_token is None, "science token on another worker")
    if mode == "resume":
        b.require(type(prepare_sha) is str and b.HEX64.fullmatch(prepare_sha), "producer receipt identity required")
        args += ["--prepare-sha256", prepare_sha]
    else:
        b.require(prepare_sha is None, "producer receipt identity on non-resume worker")
    return args


def _worker_context(root, folder, head, context_sha):
    active_guard(root, head)
    check_attempt(root, head, folder)
    b.require(type(context_sha) is str and b.HEX64.fullmatch(context_sha), "worker context hash required")
    path = Path(folder) / "context.json"
    b.require(b.sha256_file(path) == context_sha, "worker context bytes changed")
    value = b.read_json(path)
    b.require(value["schema"] == "fold-c353-context-v1" and value["invocation_head"] == head
              and value["registration"] == registration() and value["certificate_sha256"] == CERTIFICATE_SHA
              and b.digest(value) == context_sha, "C353 worker context identity")
    identity = shared.phase_identity(head)
    b.require(identity["runtime_identity_sha256"] == b.digest(value["runtime"]["identity"]),
              "worker runtime differs from held parent runtime")
    b.require(b.source_snapshot(root, head) == value["source"], "worker source snapshot differs")
    b.verify_direct_inputs(root, value["direct_inputs"])
    b.require(accepted_connection(root, head) == value["accepted_connection"], "worker accepted parent evidence changed")
    return value, identity


def _marker(logfile, name, expected):
    prefix = name + " = "
    rows = [b.strict_loads(line[len(prefix):]) for line in Path(logfile).read_text(encoding="utf-8").splitlines()
            if line.startswith(prefix)]
    b.require(len(rows) == 1 and rows[0] == expected, "C353 log marker mismatch: " + name)


def validate_module_proof(record, group, plan, plan_sha, index, launcher, logfile, context_sha, runtime):
    keys = {"schema", "invocation_head", "context_sha256", "plan_sha256", "index", "module", "identity", "result"}
    b.require(type(record) is dict and set(record) == keys and record["schema"] == "fold-c353-module-v1"
              and record["invocation_head"] == plan["invocation_head"] and record["context_sha256"] == context_sha
              and record["plan_sha256"] == plan_sha and type(record["index"]) is int and record["index"] == index
              and record["module"] == group["module"], "C353 module proof binding")
    relation = shared.check_phase_identity(record["identity"], plan["invocation_head"], runtime, launcher)
    b.check_test_result(record["result"], group["test_ids"])
    marker = dict(index=index, module=group["module"], tests=len(group["test_ids"]),
                  context_sha256=context_sha, **record["identity"])
    _marker(logfile, "c353_module_begin", marker)
    _marker(logfile, "c353_module_complete", marker)
    return relation


def module_worker(root, folder, head, context_sha, index, plan_sha):
    context, identity = _worker_context(root, folder, head, context_sha)
    plan_path = Path(folder) / "current/plan.json"
    b.require(b.sha256_file(plan_path) == plan_sha, "C353 plan bytes changed")
    plan = b.read_json(plan_path)
    validate_plan(plan)
    b.require(b.digest(plan) == plan_sha and plan["invocation_head"] == head
              and type(index) is int and 0 <= index < len(plan["groups"]),
              "C353 module invocation/index")
    group = plan["groups"][index]
    marker = dict(index=index, module=group["module"], tests=len(group["test_ids"]),
                  context_sha256=context_sha, **identity)
    emit("c353_module_begin", marker)
    result = shared.execute_tests(group["module"], group["test_ids"], historical=False)
    b.check_test_result(result, group["test_ids"])
    b.require(b.source_snapshot(root, head) == context["source"], "source changed during C353 contracts")
    b.require(shared.phase_identity(head) == identity, "runtime identity changed during C353 contracts")
    active_guard(root, head)
    record = dict(schema="fold-c353-module-v1", invocation_head=head, context_sha256=context_sha,
                  plan_sha256=plan_sha, index=index, module=group["module"], identity=identity, result=result)
    b.write_new_json(Path(folder) / "current" / f"module-{index:03d}.json", record)
    emit("c353_module_complete", marker)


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
        emit("c353_test_progress", dict(module=group["module"], index=index, completed=completed, total=len(ids)))
        logfile = target / f"module-{index:03d}.log"
        launcher = shared.run_logged(root, fresh_command(root, folder, head, "module", context_sha=context_sha,
                                    index=index, plan_sha=plan_sha), logfile, "C353-contract:" + group["module"],
                                     timeout=MODULE_TIMEOUT_SECONDS)
        record_path = target / f"module-{index:03d}.json"
        record = b.read_json(record_path)
        relation = validate_module_proof(record, group, plan, plan_sha, index, launcher, logfile,
                                         context_sha, context["runtime"])
        receipt_sha = b.sha256_file(record_path)
        b.require(receipt_sha == b.digest(record), "C353 module receipt bytes changed")
        rows.append(dict(index=index, launcher_pid=launcher, pid=record["identity"]["pid"],
                         parent_pid=record["identity"]["parent_pid"], process_relation=relation, exit_code=0,
                         receipt_sha256=receipt_sha, log_sha256=b.sha256_file(logfile)))
        completed += record["result"]["tests"]
    evidence = dict(schema="fold-c353-test-evidence-v1", plan=plan, tests=len(ids), modules=len(rows),
                    successful=True, proofs=rows)
    b.write_new_json(target / "evidence.json", evidence)
    return evidence


def verify_current_tests(folder, evidence, context, context_sha, hash_file=b.sha256_file):
    plan = evidence["plan"]
    ids = validate_plan(plan)
    target = Path(folder) / "current"
    b.require(b.read_json(target / "plan.json") == plan and b.read_json(target / "evidence.json") == evidence,
              "closed C353 test plan/evidence changed")
    plan_sha = hash_file(target / "plan.json")
    b.require(plan_sha == b.digest(plan) and hash_file(target / "evidence.json") == b.digest(evidence),
              "C353 test plan/evidence bytes changed")
    b.require(evidence["schema"] == "fold-c353-test-evidence-v1"
              and len(evidence["proofs"]) == len(plan["groups"]), "complete C353 test proof inventory")
    successful = []
    for index, (group, proof) in enumerate(zip(plan["groups"], evidence["proofs"], strict=True)):
        receipt_path, logfile = target / f"module-{index:03d}.json", target / f"module-{index:03d}.log"
        b.require(hash_file(receipt_path) == proof["receipt_sha256"] and hash_file(logfile) == proof["log_sha256"],
                  "C353 module proof bytes changed")
        record = b.read_json(receipt_path)
        b.require(b.digest(record) == proof["receipt_sha256"], "C353 module record/hash mismatch")
        relation = validate_module_proof(record, group, plan, plan_sha, index, proof["launcher_pid"], logfile,
                                         context_sha, context["runtime"])
        b.require(type(proof["index"]) is int and proof["index"] == index and type(proof["exit_code"]) is int
                  and proof["exit_code"] == 0 and proof["process_relation"] == relation
                  and proof["pid"] == record["identity"]["pid"] and proof["parent_pid"] == record["identity"]["parent_pid"],
                  "C353 process proof relation")
        successful.extend(record["result"]["success_ids"])
    b.require(successful == ids and type(evidence["tests"]) is int and evidence["tests"] == len(ids)
              and evidence["modules"] == len(plan["groups"]) and evidence["successful"] is True,
              "complete C353 test success sequence")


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
        raise ValueError("C353 forbids training, optimizers and checkpoint writes")
    with patch.object(torch.Tensor, "backward", denied), patch.object(torch.autograd, "backward", denied), \
         patch.object(torch.optim.Optimizer, "__init__", denied), patch.object(torch, "save", denied):
        yield


def validate_load_receipt(root, receipt, inputs, source_pins):
    return predecessor.validate_load_receipt(root, receipt, inputs, source_pins)


def validate_scientific_summary(summary):
    b.require(type(summary) is dict and summary["schema"] == "fold-c353-session-resume-summary-v1"
              and summary["experiment_id"] == EXPERIMENT_ID and summary["scientific_status"] in ("PASS", "FAIL")
              and type(summary["new_training_steps"]) is int and summary["new_training_steps"] == 0
              and summary["gate_f_candidate"] is False and summary["production_adoption"] is False,
              "C353 scientific summary identity")
    for key in ("sessions", "restore_cases"):
        b.require(type(summary[key]) is int and summary[key] == spec().work_inventory()[key],
                  "complete C353 scientific count: " + key)
    b.canonical_bytes(summary)
    return summary


def output_inventory(root, folder, names, hash_file=b.sha256_file):
    names = tuple(names)
    b.require(len(names) == len(set(names)), "duplicate C353 output name")
    rows = []
    for name in names:
        b.require(b.safe_relative(name) == name and "/" not in name, "C353 output basename")
        relative = (Path(folder) / "science" / name).relative_to(Path(root).resolve()).as_posix()
        path = b.regular_path(root, relative)
        row = dict(file=name, sha256=hash_file(path), serialized_bytes=path.stat().st_size)
        b.require(row["serialized_bytes"] > 0, "empty C353 output")
        rows.append(row)
    return rows


def validate_phase_record(root, folder, record, phase, context, context_sha, prepare_sha, hash_file=b.sha256_file):
    b.require(type(record) is dict and set(record) == {"schema", "phase", "invocation_head", "context_sha256",
              "registration_sha256", "identity", "native_load", "outputs", "result", "seconds", "prepare_receipt_sha256", "worker_token"}
              and record["schema"] == "fold-c353-science-receipt-v1" and record["phase"] == phase
              and phase in ("prepare", "resume") and record["invocation_head"] == context["invocation_head"]
              and record["context_sha256"] == context_sha and record["registration_sha256"] == b.digest(registration()),
              "C353 phase receipt identity")
    b.require(type(record["worker_token"]) is str and re.fullmatch(r"[0-9a-f]{32}", record["worker_token"]),
              "C353 science worker token")
    identity = record["identity"]
    b.require(type(identity) is dict and set(identity) == {"invocation_head", "pid", "parent_pid", "runtime_identity_sha256"}
              and identity["invocation_head"] == context["invocation_head"]
              and identity["runtime_identity_sha256"] == b.digest(context["runtime"]["identity"])
              and type(identity["pid"]) is int and identity["pid"] > 0
              and type(identity["parent_pid"]) is int and identity["parent_pid"] > 0, "C353 phase runtime identity")
    b.require(type(record["seconds"]) in (int, float) and record["seconds"] >= 0
              and record["prepare_receipt_sha256"] == prepare_sha, "C353 phase timing/producer binding")
    if phase == "prepare":
        b.require(prepare_sha is None, "producer has no earlier producer receipt")
        names = spec().PREPARED_OUTPUTS
    else:
        b.require(type(prepare_sha) is str and b.HEX64.fullmatch(prepare_sha), "resume requires producer receipt")
        names = spec().OUTPUTS
    validate_load_receipt(root, record["native_load"], context["direct_inputs"], context["source_pins"])
    b.require(record["outputs"] == output_inventory(root, folder, names, hash_file), "C353 phase output bytes changed")
    result = record["result"]
    b.require(type(result) is dict and result["phase"] == phase and result["artifacts"] == record["outputs"],
              "C353 phase result/output binding")
    for key in ("sessions", "restore_cases"):
        b.require(type(result[key]) is int and result[key] == spec().work_inventory()[key],
                  "complete C353 phase count: " + key)
    b.require(type(result["summary"]) is dict, "bounded C353 phase summary")
    if phase == "resume":
        validate_scientific_summary(result["summary"])
    b.require(len(b.canonical_bytes(record)) < 6 * 1024 * 1024, "bounded C353 phase receipt")
    return result


def read_prepared(root, folder, context, context_sha, prepare_sha, hash_file=b.sha256_file):
    b.require(type(prepare_sha) is str and b.HEX64.fullmatch(prepare_sha), "closed producer receipt SHA required")
    path = b.regular_path(root, (Path(folder) / "prepare-receipt.json").relative_to(Path(root).resolve()).as_posix())
    b.require(hash_file(path) == prepare_sha, "producer receipt bytes changed before resume")
    record = b.read_json(path)
    b.require(b.digest(record) == prepare_sha, "producer receipt canonical digest")
    validate_phase_record(root, folder, record, "prepare", context, context_sha, None, hash_file)
    return record


def science_worker(root, folder, head, context_sha, phase, prepare_sha=None, worker_token=None):
    context, identity = _worker_context(root, folder, head, context_sha)
    b.require(phase in ("prepare", "resume") and type(worker_token) is str
              and re.fullmatch(r"[0-9a-f]{32}", worker_token), "C353 science worker phase/token")
    if phase == "resume":
        prepared = read_prepared(root, folder, context, context_sha, prepare_sha)
        b.require(worker_token != prepared["worker_token"], "resume must use a fresh worker token")
    else:
        b.require(prepare_sha is None, "producer cannot receive another producer receipt")
    science = spec()
    marker = dict(context_sha256=context_sha, phase=phase, prepare_receipt_sha256=prepare_sha, worker_token=worker_token, **identity)
    emit("c353_" + phase + "_begin", marker)
    emit("scientific_executed", True)
    started = time.monotonic()
    with no_training():
        with no_model_forwards():
            texts, stacks, loaded = native_spec().load_native_models(Path(root) / C350_SUMMARY_PATH,
                Path(root) / C223_SUMMARY_PATH, root=root, source_pins=context["source_pins"])
        validate_load_receipt(root, loaded, context["direct_inputs"], context["source_pins"])
        # Native entry never supplies a reduced fixture or inherited live objects.
        if phase == "prepare":
            result = science.prepare(Path(folder) / "science", texts, stacks)
            names = science.PREPARED_OUTPUTS
        else:
            result = science.resume(Path(folder) / "science", texts, stacks)
            names = science.OUTPUTS
        outputs = output_inventory(root, folder, names)
    b.require(shared.phase_identity(head) == identity, "native science runtime identity changed")
    b.require(b.source_snapshot(root, head) == context["source"], "source changed during C353 science")
    b.verify_direct_inputs(root, context["direct_inputs"])
    b.require(accepted_connection(root, head) == context["accepted_connection"], "accepted connection changed")
    active_guard(root, head)
    record = dict(schema="fold-c353-science-receipt-v1", phase=phase, invocation_head=head, context_sha256=context_sha,
                  registration_sha256=b.digest(registration()), identity=identity, native_load=loaded,
                  outputs=outputs, result=result, seconds=round(time.monotonic() - started, 6),
                  prepare_receipt_sha256=prepare_sha, worker_token=worker_token)
    validate_phase_record(root, folder, record, phase, context, context_sha, prepare_sha)
    if phase == "resume":
        read_prepared(root, folder, context, context_sha, prepare_sha)
    b.write_new_json(Path(folder) / (phase + "-receipt.json"), record)
    emit("c353_" + phase + "_complete", marker)
    emit("c353_science_result", dict(phase=phase, sessions=result["sessions"], restore_cases=result["restore_cases"],
        scientific_status=result["summary"].get("scientific_status"), seconds=record["seconds"]))


def validate_phase_proof(root, folder, record, proof, phase, context, context_sha, prepare_sha, hash_file=b.sha256_file):
    validate_phase_record(root, folder, record, phase, context, context_sha, prepare_sha, hash_file)
    b.require(type(proof) is dict and set(proof) == {"launcher_pid", "process_relation", "exit_code", "receipt_sha256", "log_sha256", "worker_token"},
              "C353 phase process proof fields")
    b.require(proof["worker_token"] == record["worker_token"], "C353 worker token differs from launch proof")
    relation = shared.check_phase_identity(record["identity"], context["invocation_head"],
                                          context["runtime"], proof["launcher_pid"])
    b.require(proof["process_relation"] == relation and type(proof["exit_code"]) is int and proof["exit_code"] == 0,
              "C353 science process proof")
    receipt_path, logfile = Path(folder) / (phase + "-receipt.json"), Path(folder) / (phase + ".log")
    b.require(hash_file(receipt_path) == proof["receipt_sha256"] == b.digest(record)
              and hash_file(logfile) == proof["log_sha256"], "C353 science proof bytes changed")
    marker = dict(context_sha256=context_sha, phase=phase, prepare_receipt_sha256=prepare_sha,
                  worker_token=record["worker_token"], **record["identity"])
    _marker(logfile, "c353_" + phase + "_begin", marker)
    _marker(logfile, "c353_" + phase + "_complete", marker)
    return record["result"]


def validate_science_proof(root, folder, records, proofs, context, context_sha, hash_file=b.sha256_file):
    b.require(type(records) is dict and set(records) == {"prepare", "resume"}
              and type(proofs) is dict and set(proofs) == {"prepare", "resume"}, "two complete C353 science processes")
    prepare_sha = proofs["prepare"]["receipt_sha256"]
    validate_phase_proof(root, folder, records["prepare"], proofs["prepare"], "prepare", context, context_sha, None, hash_file)
    final = validate_phase_proof(root, folder, records["resume"], proofs["resume"], "resume", context, context_sha, prepare_sha, hash_file)
    # Windows may recycle a PID after a process exits; launcher-bound tokens
    # distinguish the two completed fresh invocations without rejecting PID reuse.
    b.require(records["prepare"]["worker_token"] != records["resume"]["worker_token"],
              "producer and resume worker invocations must be distinct")
    b.require(records["resume"]["outputs"][:len(spec().PREPARED_OUTPUTS)] == records["prepare"]["outputs"],
              "resume rewrote or reordered prepared outputs")
    return final["summary"]


def run_science(root, folder, head, context, context_sha, hash_file=b.sha256_file):
    records, proofs = {}, {}
    for phase in ("prepare", "resume"):
        prepare_sha = proofs["prepare"]["receipt_sha256"] if phase == "resume" else None
        if phase == "resume":
            # Parent leases producer artifacts and receipt before starting consumer.
            read_prepared(root, folder, context, context_sha, prepare_sha, hash_file)
        worker_token = uuid.uuid4().hex
        logfile = Path(folder) / (phase + ".log")
        launcher = shared.run_logged(root, fresh_command(root, folder, head, phase,
            context_sha=context_sha, prepare_sha=prepare_sha, worker_token=worker_token), logfile,
            "C353-session-" + phase, timeout=PHASE_TIMEOUT_SECONDS)
        record_path = Path(folder) / (phase + "-receipt.json")
        record = b.read_json(record_path)
        relation = shared.check_phase_identity(record["identity"], head, context["runtime"], launcher)
        proof = dict(launcher_pid=launcher, process_relation=relation, exit_code=0,
                     receipt_sha256=hash_file(record_path), log_sha256=hash_file(logfile), worker_token=worker_token)
        validate_phase_proof(root, folder, record, proof, phase, context, context_sha, prepare_sha, hash_file)
        records[phase], proofs[phase] = record, proof
    validate_science_proof(root, folder, records, proofs, context, context_sha, hash_file)
    return records, proofs


def execution_claims():
    return dict(historical_7010_reexecuted=False, shared_80_reexecuted=False,
        accepted_scientific_runs_reexecuted=False, new_training=False, baseline_evidence_reused=True,
        accepted_connection_evidence_reused=True, current_c353_contracts_executed=True,
        session_resume_executed=True, producer_and_resume_fresh_processes=True,
        saved_verifier_model_forwards=0, gate_f_candidate=False, production_adoption=False)


def validate_candidate(candidate):
    validate_registration()
    b.require(type(candidate) is dict and set(candidate) == {
        "schema", "experiment_id", "stage", "execution_revision", "invocation_head", "context_sha256",
        "registration_sha256", "certificate_sha256", "runtime_identity_sha256", "accepted_connection",
        "current_tests", "science_proof", "science_summary", "phase_seconds", "claims"}, "C353 candidate fields")
    b.require(candidate["schema"] == "fold-c353-execution-candidate-v1"
              and candidate["experiment_id"] == EXPERIMENT_ID and candidate["stage"] == STAGE
              and candidate["execution_revision"] == EXECUTION_REVISION
              and type(candidate["invocation_head"]) is str and b.HEX40.fullmatch(candidate["invocation_head"])
              and type(candidate["context_sha256"]) is str and b.HEX64.fullmatch(candidate["context_sha256"])
              and type(candidate["runtime_identity_sha256"]) is str and b.HEX64.fullmatch(candidate["runtime_identity_sha256"])
              and candidate["registration_sha256"] == b.digest(registration())
              and candidate["certificate_sha256"] == CERTIFICATE_SHA, "C353 candidate identity")
    b.require(candidate["claims"] == execution_claims(), "C353 claim boundary")
    expected_parent = dict(parent_registration(), scientific_status="PASS", scientific_execution_valid=True,
                           parent_science_reexecuted=False, parent_raw_archives_read=False)
    b.require(candidate["accepted_connection"] == expected_parent, "C353 accepted parent evidence binding")
    validate_scientific_summary(candidate["science_summary"])
    validate_plan(candidate["current_tests"]["plan"])
    b.require(candidate["current_tests"]["plan"]["invocation_head"] == candidate["invocation_head"], "current test invocation")
    b.require(type(candidate["phase_seconds"]) is dict
              and all(type(value) in (int, float) and value >= 0 for value in candidate["phase_seconds"].values()),
              "C353 nonnegative phase times")
    b.canonical_bytes(candidate)
    return candidate


def verify_saved_candidate(root, folder, head, candidate, context, hash_file=b.sha256_file):
    validate_candidate(candidate)
    context_sha = candidate["context_sha256"]
    b.require(candidate["invocation_head"] == head and context["invocation_head"] == head
              and hash_file(Path(folder) / "context.json") == context_sha == b.digest(context), "candidate/context binding")
    b.require(candidate["runtime_identity_sha256"] == b.digest(context["runtime"]["identity"]), "candidate runtime binding")
    b.require(candidate["accepted_connection"] == context["accepted_connection"]
              == accepted_connection(root, head, hash_file), "current accepted parent evidence changed")
    b.require(build_plan(head) == candidate["current_tests"]["plan"], "current actual loader changed")
    verify_current_tests(folder, candidate["current_tests"], context, context_sha, hash_file)
    records = {phase: b.read_json(Path(folder) / (phase + "-receipt.json")) for phase in ("prepare", "resume")}
    summary = validate_science_proof(root, folder, records, candidate["science_proof"], context, context_sha, hash_file)
    with no_model_forwards(deny_checkpoint_io=True), no_training():
        replay = spec().verify_outputs(Path(folder) / "science", records["resume"]["outputs"])
    b.require(replay == summary == candidate["science_summary"], "fresh saved C353 reconstruction differs")
    return replay


def verify_worker(root, folder, head, context_sha):
    context, identity = _worker_context(root, folder, head, context_sha)
    candidate_path = Path(folder) / "execution-candidate.json"
    started = time.monotonic()
    with shared.locked_cache(root, folder, "c353-independent") as cache:
        candidate_sha = cache.sha(candidate_path)
        candidate = validate_candidate(b.read_json(candidate_path))
        b.require(candidate_sha == b.digest(candidate) and candidate["context_sha256"] == context_sha, "sealed C353 candidate")
        certificate = b.load_verified_baseline(root, Path(root) / CERTIFICATE_PATH, CERTIFICATE_SHA,
            expected_head=head, allowed_additions=ADDITIONS, consumer_source_pins=consumer_pins(root, head), hash_file=cache.sha)
        source = b.source_snapshot(root, head, cache.sha)
        b.require(source == context["source"] and certificate["runtime"] == context["runtime"], "independent C353 source/runtime")
        b.require(b.tree_blobs(root, head) == context["source_pins"]
                  and direct_inputs(root, cache.sha) == context["direct_inputs"], "independent direct source/input closure")
        verify_saved_candidate(root, folder, head, candidate, context, cache.sha)
        b.require(shared.phase_identity(head) == identity, "independent verifier runtime changed")
    active_guard(root, head)
    receipt = dict(schema="fold-c353-independent-v1", status="PASS", invocation_head=head,
                   candidate_sha256=candidate_sha, context_sha256=context_sha, identity=identity,
                   model_forwards=0, saved_reconstruction=True, seconds=round(time.monotonic() - started, 6))
    b.write_new_json(Path(folder) / "independent-verification.json", receipt)
    emit("c353_independent_verifier", dict(status="PASS", candidate_sha256=candidate_sha,
                                         model_forwards=0, seconds=receipt["seconds"]))


def finalize_envelope(candidate, receipt, launcher):
    """Bind a completed verifier; writing final artifacts occurs after lease exit."""
    validate_candidate(candidate)
    b.require(type(receipt) is dict and set(receipt) == {"schema", "status", "invocation_head", "candidate_sha256",
              "context_sha256", "identity", "model_forwards", "saved_reconstruction", "seconds"}
              and receipt["schema"] == "fold-c353-independent-v1" and receipt["status"] == "PASS"
              and receipt["invocation_head"] == candidate["invocation_head"]
              and receipt["candidate_sha256"] == b.digest(candidate)
              and receipt["context_sha256"] == candidate["context_sha256"]
              and type(receipt["model_forwards"]) is int and receipt["model_forwards"] == 0
              and receipt["saved_reconstruction"] is True, "independent C353 verifier binding")
    identity = receipt["identity"]
    b.require(type(identity) is dict and set(identity) == {"invocation_head", "pid", "parent_pid", "runtime_identity_sha256"}
              and identity["invocation_head"] == candidate["invocation_head"]
              and identity["runtime_identity_sha256"] == candidate["runtime_identity_sha256"], "independent C353 invocation/runtime")
    relation = b.process_relation(launcher, identity["pid"], identity["parent_pid"])
    return dict(schema="fold-c353-execution-envelope-v1", experiment_id=EXPERIMENT_ID,
                invocation_head=candidate["invocation_head"], execution_revision=EXECUTION_REVISION,
                scientific_status=candidate["science_summary"]["scientific_status"], scientific_execution_valid=True,
                registration_sha256=candidate["registration_sha256"], certificate_sha256=CERTIFICATE_SHA,
                candidate_sha256=b.digest(candidate), context_sha256=candidate["context_sha256"],
                runtime_identity_sha256=candidate["runtime_identity_sha256"],
                independent_verification=dict(receipt, launcher_pid=launcher, process_relation=relation),
                gate_f_candidate=False, production_adoption=False)


def run_saved_verifier(root, folder, head, context_sha):
    launcher = shared.run_logged(root, fresh_command(root, folder, head, "verify", context_sha=context_sha),
                                 Path(folder) / "independent-verification.log", "C353-independent-verifier",
                                 timeout=PHASE_TIMEOUT_SECONDS)
    return b.read_json(Path(folder) / "independent-verification.json"), launcher


def check_parent_runtime(head, runtime):
    identity = shared.phase_identity(head)
    b.require(identity["runtime_identity_sha256"] == b.digest(runtime["identity"]),
              "C353 parent runtime identity changed")
    return identity


def run(root, folder, head):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    reviewed = active_guard(root, head)
    check_attempt(root, head, folder)
    b.write_new_json(folder / "execution-started.json", dict(invocation_head=head, experiment_id=EXPERIMENT_ID))
    phase_seconds = {}
    with shared.locked_cache(root, folder, "c353-execution") as cache:
        started = time.monotonic()
        certificate = b.load_verified_baseline(root, root / CERTIFICATE_PATH, CERTIFICATE_SHA,
            expected_head=head, allowed_additions=ADDITIONS, consumer_source_pins=consumer_pins(root, head), hash_file=cache.sha)
        source = b.source_snapshot(root, head, cache.sha)
        inputs = direct_inputs(root, cache.sha)
        connection = accepted_connection(root, head, cache.sha)
        context = dict(schema="fold-c353-context-v1", invocation_head=head, reviewed_source_head=reviewed,
                       registration=registration(), certificate_sha256=CERTIFICATE_SHA, source=source,
                       source_pins=b.tree_blobs(root, head), runtime=certificate["runtime"], direct_inputs=inputs,
                       accepted_connection=connection)
        b.write_new_json(folder / "context.json", context)
        context_sha = cache.sha(folder / "context.json")
        phase_seconds["baseline_runtime_and_direct_protection"] = round(time.monotonic() - started, 6)
        emit("c353_baseline_reuse", dict(certificate_sha256=CERTIFICATE_SHA, historical_tests=7010,
             current_shared_tests=80, tests_reexecuted=False, accepted_connection=connection,
             current_source_files=sum(len(source[k]) for k in ("frozen", "controls", "unqualified_consumer")),
             direct_scientific_inputs=len(inputs), runtime_files=len(certificate["runtime"]["inventory"]["files"])))
        started = time.monotonic()
        current_tests = execute_current_tests(root, folder, head, context, context_sha)
        check_parent_runtime(head, context["runtime"])
        phase_seconds["current_c353_contracts"] = round(time.monotonic() - started, 6)
        started = time.monotonic()
        science, proof = run_science(root, folder, head, context, context_sha, cache.sha)
        phase_seconds["producer_and_fresh_resume"] = round(time.monotonic() - started, 6)
        scientific_summary = validate_scientific_summary(science["resume"]["result"]["summary"])
        candidate = dict(schema="fold-c353-execution-candidate-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
            execution_revision=EXECUTION_REVISION, invocation_head=head, context_sha256=context_sha,
            registration_sha256=b.digest(registration()), certificate_sha256=CERTIFICATE_SHA,
            runtime_identity_sha256=b.digest(context["runtime"]["identity"]), accepted_connection=connection,
            current_tests=current_tests, science_proof=proof, science_summary=scientific_summary,
            phase_seconds=phase_seconds, claims=execution_claims())
        validate_candidate(candidate)
        b.write_new_json(folder / "execution-candidate.json", candidate)
        candidate_sha = cache.sha(folder / "execution-candidate.json")
        b.require(candidate_sha == b.digest(candidate), "C353 candidate byte binding")
        receipt, launcher = run_saved_verifier(root, folder, head, context_sha)
        shared.check_phase_identity(receipt["identity"], head, context["runtime"], launcher)
        b.require(cache.sha(folder / "independent-verification.json") == b.digest(receipt),
                  "independent verifier receipt bytes changed")
        cache.sha(folder / "independent-verification.log")
        _marker(folder / "independent-verification.log", "c353_independent_verifier",
                {key: receipt[key] for key in ("status", "candidate_sha256", "model_forwards", "seconds")})
        verify_current_tests(folder, current_tests, context, context_sha, cache.sha)
        validate_science_proof(root, folder, science, proof, context, context_sha, cache.sha)
        check_parent_runtime(head, context["runtime"])
        final = finalize_envelope(candidate, receipt, launcher)
    active_guard(root, head)
    summary = dict(schema="fold-c353-execution-summary-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
        commit_sha=head, scientific_execution_valid=True, status=scientific_summary["scientific_status"],
        validation_summary=scientific_summary, artifacts=science["resume"]["outputs"],
        registration_sha256=b.digest(registration()), baseline_certificate_sha256=CERTIFICATE_SHA,
        reused_evidence=dict(historical_tests=7010, historical_modules=251, shared_tests=80,
                             baseline_invocation_head=BASELINE_HEAD, reexecuted=False, accepted_connection=connection),
        current_tests=current_tests, direct_inputs=inputs,
        source=dict(head=head, tree=source["tree"], frozen_sha256=source["frozen_sha256"],
                    controls_sha256=source["controls_sha256"], unqualified_consumer_sha256=source["unqualified_consumer_sha256"]),
        context_sha256=context_sha, candidate_sha256=candidate_sha, phase_seconds=phase_seconds,
        native_load={phase: science[phase]["native_load"] for phase in ("prepare", "resume")},
        science_process_proofs=proof, gate_f_candidate=False, production_adoption=False)
    b.require(len(b.canonical_bytes(summary)) < 6 * 1024 * 1024, "bounded C353 public summary")
    b.write_new_json(folder / "summary.json", summary)
    final["summary_sha256"] = b.sha256_file(folder / "summary.json")
    b.write_new_json(folder / "execution-envelope.json", final)
    emit("c353_execution_summary_record", summary)
    emit("c353_execution_envelope", dict(path=str(folder / "execution-envelope.json"),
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
    parser.add_argument("--prepare-sha256")
    parser.add_argument("--worker-token")
    args = parser.parse_args()
    root, folder, head = args.root.resolve(), args.folder.absolute(), args.expected_head
    sys.path.insert(0, str(root))
    if args.mode == "reserve":
        checked = preflight(root, head, folder)
        marker = claim_attempt(root, head, folder)
        emit("c353_preflight", dict(status="PASS", **checked))
        emit("c353_attempt", marker)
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
    elif args.mode in ("prepare", "resume"):
        science_worker(root, folder, head, args.context_sha256, args.mode, args.prepare_sha256, args.worker_token)
    else:
        verify_worker(root, folder, head, args.context_sha256)


if __name__ == "__main__":
    main()
