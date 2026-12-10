"""C357 native paired selector comparison using accepted Q1 and C356 evidence.

Only fifteen newly created selectors are trainable. No parent model or scientific
weight input is loaded. Full source/runtime protection and retained-attempt
semantics still apply; historical scientific runs and Q1 are not restarted.
"""
from __future__ import annotations

import argparse
from collections import Counter
import contextlib
import hashlib
import importlib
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
EXPERIMENT_ID = "C357-v5f-command-coverage"
STAGE = "V5-F-COMMAND-COVERAGE"
EXECUTION_REVISION = "C357-R1"
BRANCH = b.BRANCH
BASELINE_HEAD = "ddf81e1d1df34ab71fda7be17e700a4275839ad0"
BASELINE_REVIEWED_HEAD = "1eb7d84f5f0174d318b1c0107aa6d36bdb20043c"
BASELINE_PUBLICATION = "8c1eddf87835877e32febc18376dd4d6f823fea3"
CERTIFICATE_SHA = "c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5"
CERTIFICATE_PATH = "runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json"
SCIENCE_MANIFEST_SHA = "6f15a7107b176373ce47ad4d6da9129b748eaea99767d672db467d866352a08d"
CASES_SHA = "952926831c89ae0f406ea51ac4c88b05015edfde3397cf39ced41c1c48161e78"
REGISTRATION_SHA = "aa9335da7586701f1c4a893d9c14f5ab601498618daeb89e4830431bb92465b3"
C356_ACCEPTANCE_HEAD = "a621c9c8588b2814ebe3c1577542b52d16704636"
C356_EXECUTION_HEAD = "ac08757b5f4c496c0757966060d663b7edc3e2c8"
C356_PUBLICATION_HEAD = "55fd7e0958ebf0e1549af1e7206009e44efe4f94"
C356_SUMMARY_SHA = "73d8a8f601888c5caf5448e0718eaea5e0b4e6dcc5c55abffea7074573355502"
C356_ENVELOPE_SHA = "d34a91e994401b7ee2ec84af30d42ff88ed561b3645e720f0aeeec08e23300ec"
C356_LOG_BLOB = "04b288b312fca830a74de047f9e3068c71bc1029"
C356_METADATA_BLOB = "9c1e88a313143f3067048fd64c1fa36257df936f"
C356_LOG_PATH = "docs/experiment-run-logs/c356/latest.log"
C356_METADATA_PATH = "docs/experiment-run-logs/c356/latest.json"
R0_HEAD = "b6a7ff21b1857d6c857a7fe1e1607b68208411bf"
R0_PUBLICATION = "33211d3f6f9a56bdd8d0a79b174e06e121ee7bcb"
R0_LOG_PATH = "docs/experiment-run-logs/c357/latest.log"
R0_METADATA_PATH = "docs/experiment-run-logs/c357/latest.json"
R0_LOG_BLOB = "222fc732e2f5d44974c697f80b8531f6e9f1691a"
R0_METADATA_BLOB = "5d628bd1415f2d54510eed26f905bd52feeb21d3"
R0_LOG_SHA = "1d08bcde9fd46462a1acb78203912e5e3f7a0a7b102e934b19da0f64ff9f2165"
R0_LOG_BYTES = 46953
R0_ATTEMPT_DIRECTORY = "runs/c357-attempts"
TRAINING_POLICY = "paired-new-command-coverage-selectors-only-v1"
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
    "docs/experiment-ledger-addendum-c354-acceptance.md",
    "fold_lm/v05/factored_command_selector.py",
    "fold_lm/v05_benchmarks/c355_command_data.py",
    "fold_lm/v05_benchmarks/c355_command_evidence.py",
    "fold_lm/v05_benchmarks/model_c355_factored_commands.py",
    "tests_lm/test_v05_c355_factored_command_selector.py",
    "tests_lm/test_v05_c355_command_data.py",
    "tests_lm/test_v05_c355_command_evidence.py",
    "tests_lm/test_v05_c355_factored_commands_science.py",
    "tests_lm/test_v05_c355_execution.py",
    "tools/c355_execution.py", "tools/invoke_c355.ps1",
    "docs/c355-factored-command-selection-preregistration.md", "docs/c355-execution-registration.md",
    "docs/experiment-ledger-addendum-c355-acceptance.md",
    "fold_lm/v05/confirmed_memory_commands.py", "tests_lm/test_v05_confirmed_memory_commands.py",
    "docs/confirmed-memory-commands.md",
    "fold_lm/v05/frame_transfer_selector.py",
    "fold_lm/v05_benchmarks/c356_command_data.py",
    "fold_lm/v05_benchmarks/c356_command_evidence.py",
    "fold_lm/v05_benchmarks/model_c356_command_frame_transfer.py",
    "tests_lm/test_v05_c356_frame_transfer_selector.py",
    "tests_lm/test_v05_c356_command_data.py",
    "tests_lm/test_v05_c356_command_evidence.py",
    "tests_lm/test_v05_c356_command_frame_transfer_science.py",
    "tests_lm/test_v05_c356_execution.py",
    "tools/c356_execution.py", "tools/invoke_c356.ps1",
    "docs/c356-command-frame-transfer-preregistration.md", "docs/c356-execution-registration.md",
    "docs/experiment-ledger-addendum-c356-acceptance.md",
    "fold_lm/v05/coverage_selector.py",
    "fold_lm/v05_benchmarks/c357_command_data.py",
    "fold_lm/v05_benchmarks/c357_command_evidence.py",
    "fold_lm/v05_benchmarks/model_c357_command_coverage.py",
    "tests_lm/test_v05_c357_coverage_selector.py",
    "tests_lm/test_v05_c357_command_data.py",
    "tests_lm/test_v05_c357_command_evidence.py",
    "tests_lm/test_v05_c357_command_coverage_science.py",
    "tests_lm/test_v05_c357_execution.py",
    "tools/c357_execution.py", "tools/invoke_c357.ps1",
    "docs/c357-command-coverage-preregistration.md", "docs/c357-execution-registration.md",
    "docs/experiment-ledger-addendum-c357-execution-recovery.md",
)
ORIGINAL_CONSUMER = tuple(sorted(b.NON_BASELINE_CONSUMER_FILES))
TEST_MODULES = (
    "tests_lm.test_v05_c354_memory_command_selector",
    "tests_lm.test_v05_c355_factored_command_selector",
    "tests_lm.test_v05_c355_command_data",
    "tests_lm.test_v05_c355_command_evidence",
    "tests_lm.test_v05_c355_factored_commands_science",
    "tests_lm.test_v05_c356_frame_transfer_selector",
    "tests_lm.test_v05_c356_command_data",
    "tests_lm.test_v05_c356_command_evidence",
    "tests_lm.test_v05_c356_command_frame_transfer_science",
    "tests_lm.test_v05_c357_coverage_selector",
    "tests_lm.test_v05_c357_command_data",
    "tests_lm.test_v05_c357_command_evidence",
    "tests_lm.test_v05_c357_command_coverage_science",
    "tests_lm.test_v05_c357_execution",
)
RUN_PREFIX = "c357-command-coverage-"
MODES = ("reserve", "run", "module", "science", "verify")
ATTEMPT_DIRECTORY = "runs/c357-r1-attempts"
PHASE_TIMEOUT_SECONDS = 7200
MODULE_TIMEOUT_SECONDS = 1800
MAX_LOCKED_FILES = shared.MAX_LOCKED_FILES


def spec():
    return importlib.import_module("fold_lm.v05_benchmarks.model_c357_command_coverage")


def emit(name, value):
    print(name + " = " + b.canonical_bytes(value).decode("utf-8").rstrip(), flush=True)


def selector_spec():
    return importlib.import_module("fold_lm.v05.coverage_selector")


def parent_registration():
    return dict(acceptance_head=C356_ACCEPTANCE_HEAD, execution_head=C356_EXECUTION_HEAD,
                publication_head=C356_PUBLICATION_HEAD, summary_sha256=C356_SUMMARY_SHA,
                envelope_sha256=C356_ENVELOPE_SHA, log_path=C356_LOG_PATH,
                log_blob=C356_LOG_BLOB, metadata_path=C356_METADATA_PATH,
                metadata_blob=C356_METADATA_BLOB)


def accepted_parent(root, head, hash_file=b.sha256_file):
    """Read immutable tracked acceptance records, not the parent's raw run archive."""
    root = Path(root).resolve()
    tree = b.tree_blobs(root, head)
    records = {}
    for name, oid in ((C356_LOG_PATH, C356_LOG_BLOB), (C356_METADATA_PATH, C356_METADATA_BLOB)):
        b.require(tree.get(name) == oid, "accepted C356 publication blob changed: " + name)
        path = b.regular_path(root, name)
        expected = hash_file(path)
        raw = b.verify_source_bytes(path, oid)
        b.require(hashlib.sha256(raw).hexdigest() == expected,
                  "accepted C356 publication changed while reading")
        records[name] = raw
    b.git(root, "merge-base", "--is-ancestor", C356_ACCEPTANCE_HEAD, head)
    # Parse the same verified bytes on both LF and CRLF checkouts. Reconstruct
    # the published native Windows representation only for metadata comparison.
    text = records[C356_LOG_PATH].decode("utf-8")
    native = records[C356_LOG_PATH].replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")

    def record(label):
        rows = [b.strict_loads(line[len(label) + 3:]) for line in text.splitlines()
                if line.startswith(label + " = ")]
        b.require(len(rows) == 1, "unique accepted C356 record required: " + label)
        return rows[0]
    summary = record("c356_execution_summary_record")
    wrapper = record("c356_execution_envelope")
    b.require(type(wrapper) is dict and set(wrapper) == {"path", "sha256", "record"},
              "accepted C356 envelope wrapper")
    envelope = wrapper["record"]
    b.require(b.digest(summary) == C356_SUMMARY_SHA
              and b.digest(envelope) == wrapper["sha256"] == C356_ENVELOPE_SHA,
              "accepted C356 summary/envelope digest")
    b.require(summary["schema"] == "fold-c356-execution-summary-v1"
              and envelope["schema"] == "fold-c356-execution-envelope-v1"
              and summary["commit_sha"] == envelope["invocation_head"] == C356_EXECUTION_HEAD
              and summary["status"] == envelope["scientific_status"] == "FAIL"
              and summary["scientific_execution_valid"] is True
              and envelope["scientific_execution_valid"] is True
              and summary["gate_f_candidate"] is False and summary["production_adoption"] is False,
              "accepted C356 valid negative identity")
    science = summary["validation_summary"]
    b.require(envelope["summary_sha256"] == C356_SUMMARY_SHA
              and science["schema"] == "fold-c356-command-frame-transfer-summary-v1"
              and science["commit_sha"] == C356_EXECUTION_HEAD and science["status"] == "FAIL"
              and science["scientific_execution_valid"] is True and science["test_fixture"] is False
              and science["comparative_gate_pass"] is False and science["absolute_readiness"] is False
              and summary["parent_models_loaded"] == summary["memory_sessions_executed"] == 0,
              "accepted C356 selector-only negative")
    metadata = b.strict_loads(records[C356_METADATA_PATH].decode("utf-8"))
    b.require(metadata["schema"] == "fold-experiment-run-log-v1"
              and metadata["experiment_id"] == "C356" and metadata["execution_head"] == C356_EXECUTION_HEAD
              and metadata["log_bytes"] == len(native) and metadata["log_sha256"] == hashlib.sha256(native).hexdigest(),
              "accepted C356 publication metadata")
    b.require(record("scientific_status") == "FAIL" and record("run_execution_valid") is True,
              "accepted C356 terminal outcome")
    return dict(parent_registration(), scientific_status="FAIL", scientific_execution_valid=True,
                parent_science_reexecuted=False, parent_raw_archives_read=False)


def registration():
    science = spec()
    return dict(schema="fold-c357-registration-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
                execution_revision=EXECUTION_REVISION, science_manifest_sha256=SCIENCE_MANIFEST_SHA,
                cases_sha256=CASES_SHA,
                baseline=dict(qualification_id=b.QUALIFICATION_ID, invocation_head=BASELINE_HEAD,
                              reviewed_source_head=BASELINE_REVIEWED_HEAD, publication_head=BASELINE_PUBLICATION,
                              certificate_path=CERTIFICATE_PATH, certificate_sha256=CERTIFICATE_SHA),
                parent_acceptance=parent_registration(), allowed_additions=list(ADDITIONS),
                recovery=dict(invalid_execution_head=R0_HEAD, invalid_publication=R0_PUBLICATION,
                              log_path=R0_LOG_PATH, log_blob=R0_LOG_BLOB, metadata_path=R0_METADATA_PATH,
                              metadata_blob=R0_METADATA_BLOB, native_log_sha256=R0_LOG_SHA,
                              native_log_bytes=R0_LOG_BYTES, retained_attempt_directory=R0_ATTEMPT_DIRECTORY,
                              attempt_directory=ATTEMPT_DIRECTORY, automatic_retry=False),
                original_unqualified_consumer=list(ORIGINAL_CONSUMER), scientific_own=list(science.OWN),
                current_test_modules=list(TEST_MODULES), historical_tests_reexecuted=False,
                shared_baseline_tests_reexecuted=False, scientific_training_requested=True,
                training_policy=TRAINING_POLICY, existing_models_trainable=False,
                run_prefix=RUN_PREFIX, work=science.work_inventory(), outputs=list(science.OUTPUTS),
                science_processes=["science"], scientific_criterion=science.manifest()["primary_gate"],
                gate_f_candidate=False, production_adoption=False, direct_scientific_inputs=0,
                parent_models_loaded=0, memory_sessions_executed=0,
                execution_outputs=["execution-started.json", "context.json", "science-receipt.json", "science.log",
                                   "execution-candidate.json", "independent-verification.json",
                                   "independent-verification.log", "summary.json", "execution-envelope.json"],
                phase_timeout_seconds=PHASE_TIMEOUT_SECONDS, module_timeout_seconds=MODULE_TIMEOUT_SECONDS)


def validate_registration():
    science = spec()
    b.require(b.digest(science.manifest()) == SCIENCE_MANIFEST_SHA
              and b.digest(science.cases()) == CASES_SHA, "frozen C357 science manifest/cases changed")
    b.require(len(science.OUTPUTS) == len(set(science.OUTPUTS))
              and all(b.safe_relative(name) == name and "/" not in name for name in science.OUTPUTS),
              "registered exclusive C357 output inventory")
    b.require(set(science.OWN) <= set(ADDITIONS), "C357 deciding sources absent from addition pins")
    selector = selector_spec()
    b.require(selector.SEEDS == science.SEEDS == tuple(range(357001, 357006))
              and selector.ARMS == science.ARMS == ("repeat_a", "repeat_b", "union") and selector.BASE_ARM == "flat_aux"
              and selector.STEPS == science.STEPS == 400 and selector.PARAMETERS == 9323,
              "C357 matched training configuration")
    b.require((science.EXPERIMENT_ID, science.STAGE, science.REVISION) ==
              (EXPERIMENT_ID, STAGE, EXECUTION_REVISION), "C357 scientific registration identity")
    value = registration()
    work = value["work"]
    owners = len(selector.SEEDS) * len(selector.ARMS)
    b.require(work["trained_selector_owners"] == work["optimizer_creations"] == owners
              and work["selector_model_constructions"] == owners * 3
              and work["training_optimizer_steps"] == work["training_backward_calls"] ==
                  work["training_forward_calls"] == owners * selector.STEPS
              and work["training_row_presentations"] == owners * selector.STEPS * 128
              and work["training_nonpadding_tokens"] == owners * selector.STEPS * 6128
              and work["direct_evaluation_rows"] == work["saved_replay_rows"] == owners * (128 + 64 + 128)
              and work["direct_evaluation_forwards"] == work["saved_replay_forwards"] == owners * 4,
              "C357 complete three-arm training and evaluation budgets")
    b.require(b.digest(value) == REGISTRATION_SHA, "C357 execution registration seal changed")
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
    b.require([(number, status.strip()) for number, status in active] == [("357", "INVALID ATTEMPT RECOVERY")],
              "C357 uniquely ACTIVE / INVALID ATTEMPT RECOVERY required")
    review = re.findall(r"(?m)^c357_post_authoring_review = (\S+)\s*$", section)
    reviewed = re.findall(r"(?m)^c357_reviewed_source_head = ([0-9a-f]{40})\s*$", section)
    b.require(review == ["PASS"] and len(reviewed) == 1, "C357 independent source review has not passed")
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
    """No scientific weight inputs: Q1 evidence is reused at its certificate cut.

    The unchanged baseline consumer verifies source and runtime currently. Its
    historical native inputs are neither C357 inputs nor reopened ancestors.
    """
    return []

def _folder_contract(root, folder):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    b.require(folder.parent == root / "runs" and re.fullmatch(RUN_PREFIX + r"[0-9a-f]{32}", folder.name),
              "registered unique C357 folder required")
    for path in (root / "runs", root / ATTEMPT_DIRECTORY, folder):
        b.require(not path.is_symlink() and not (hasattr(path, "is_junction") and path.is_junction()),
                  "link/junction in C357 attempt path")
    return folder


def attempt_path(root, head):
    b.require(type(head) is str and b.HEX40.fullmatch(head), "invalid attempt HEAD")
    return Path(root).resolve() / ATTEMPT_DIRECTORY / (head + ".json")


def retained_invalid_attempt(root, head, hash_file=b.sha256_file):
    """Bind only the reviewed R0 failure. Never load its training or evaluation data."""
    root = Path(root).resolve()
    b.git(root, "merge-base", "--is-ancestor", R0_PUBLICATION, head)
    tree = b.tree_blobs(root, head)
    records = {}
    for name, oid in ((R0_LOG_PATH, R0_LOG_BLOB), (R0_METADATA_PATH, R0_METADATA_BLOB)):
        b.require(tree.get(name) == oid, "C357 R0 publication blob changed: " + name)
        path = b.regular_path(root, name)
        expected = hash_file(path)
        raw = b.verify_source_bytes(path, oid)
        b.require(hashlib.sha256(raw).hexdigest() == expected, "C357 R0 publication changed while reading")
        records[name] = raw
    native = records[R0_LOG_PATH].replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    metadata = b.strict_loads(records[R0_METADATA_PATH].decode("utf-8"))
    b.require(metadata == dict(schema="fold-experiment-run-log-v1", experiment_id="C357",
                               execution_head=R0_HEAD, log_sha256=R0_LOG_SHA, log_bytes=R0_LOG_BYTES)
              and len(native) == R0_LOG_BYTES and hashlib.sha256(native).hexdigest() == R0_LOG_SHA
              and native.splitlines().count(b"run_execution_valid = false") == 1
              and b"ValueError: inconsistent repeated text evidence" in native.splitlines(),
              "C357 R0 invalid publication identity")
    name = R0_HEAD + ".json"
    marker = b.regular_path(root, R0_ATTEMPT_DIRECTORY + "/" + name)
    b.require([p.name for p in marker.parent.iterdir()] == [name], "unexpected C357 R0 attempt inventory")
    marker_sha = hash_file(marker)
    record = b.read_json(marker)
    relative = b.safe_relative(record["folder"])
    _folder_contract(root, root / relative)
    expected = dict(schema="fold-c357-attempt-v1", experiment_id=EXPERIMENT_ID, invocation_head=R0_HEAD,
                    folder=relative, certificate_sha256=CERTIFICATE_SHA, automatic_retry=False)
    b.require(record == expected and marker_sha == b.digest(expected), "C357 R0 marker binding")
    log = b.regular_path(root, relative + "/execution.log")
    b.require(log.stat().st_size == R0_LOG_BYTES and hash_file(log) == R0_LOG_SHA,
              "C357 R0 local execution log changed")
    return marker_sha


def no_prior_attempt(root):
    b.require(not (Path(root) / ATTEMPT_DIRECTORY).exists(),
              "existing C357 R1 attempt requires review; no automatic retry")


def preflight(root, head, folder):
    root = Path(root).resolve()
    folder = _folder_contract(root, folder)
    reviewed = active_guard(root, head)
    no_prior_attempt(root)
    b.require(not folder.exists(), "C357 output folder already exists")
    identity = b.native_runtime_identity()
    b.require(Path(sys.executable).resolve() == (root / ".venv-py31315/Scripts/python.exe").resolve(),
              "registered project interpreter required")
    certificate = accepted_certificate(root)
    b.require(b.canonical_bytes(identity) == b.canonical_bytes(certificate["runtime"]["identity"]),
              "qualified runtime identity changed before reservation")
    b.git(root, "merge-base", "--is-ancestor", BASELINE_HEAD, head)
    source = check_source_reuse(root, head, certificate)
    inputs = direct_inputs(root)
    session = accepted_parent(root, head)
    retained = retained_invalid_attempt(root, head)
    return dict(reviewed_source_head=reviewed, retained_r0_marker_sha256=retained,
                runtime_identity_sha256=b.digest(identity),
                source_sha256=b.digest(source), direct_inputs_sha256=b.digest(inputs),
                certificate_sha256=CERTIFICATE_SHA, accepted_parent_sha256=b.digest(session))


def claim_attempt(root, head, folder):
    root = Path(root).resolve()
    folder = _folder_contract(root, folder)
    no_prior_attempt(root)
    b.require(not folder.exists(), "C357 output folder already exists")
    retained = retained_invalid_attempt(root, head)
    # The exclusive directory is the durable cross-HEAD claim. Even a crash
    # before its JSON write must block a second invocation.
    (root / ATTEMPT_DIRECTORY).mkdir(exist_ok=False)
    marker = dict(schema="fold-c357-attempt-v2", experiment_id=EXPERIMENT_ID,
                  execution_revision=EXECUTION_REVISION, retained_r0_marker_sha256=retained,
                  invocation_head=head, folder=folder.relative_to(root).as_posix(),
                  certificate_sha256=CERTIFICATE_SHA, automatic_retry=False)
    b.write_new_json(attempt_path(root, head), marker)
    folder.mkdir(exist_ok=False)
    return marker


def check_attempt(root, head, folder):
    root = Path(root).resolve()
    folder = _folder_contract(root, folder)
    marker = b.read_json(b.regular_path(root, attempt_path(root, head).relative_to(root).as_posix()))
    expected = dict(schema="fold-c357-attempt-v2", experiment_id=EXPERIMENT_ID,
                    execution_revision=EXECUTION_REVISION, retained_r0_marker_sha256=retained_invalid_attempt(root, head),
                    invocation_head=head, folder=folder.relative_to(root).as_posix(),
                    certificate_sha256=CERTIFICATE_SHA, automatic_retry=False)
    b.require(marker == expected and folder.is_dir(), "C357 attempt binding")
    b.require(sorted(path.name for path in (root / ATTEMPT_DIRECTORY).iterdir()) == [head + ".json"],
              "unexpected C357 attempt inventory")
    return marker


def loaded_groups():
    groups = []
    for module in TEST_MODULES:
        tests = list(shared.flatten(unittest.defaultTestLoader.loadTestsFromName(module)))
        b.require(tests and all(type(test).__module__ == module for test in tests), "actual C357 module loader")
        groups.append(dict(module=module, test_ids=[test.id() for test in tests]))
    return groups


def build_plan(head):
    groups = loaded_groups()
    plan = dict(schema="fold-c357-tests-v1", invocation_head=head,
                registration_sha256=b.digest(registration()), groups=groups,
                test_ids_sha256=b.digest([tid for row in groups for tid in row["test_ids"]]))
    validate_plan(plan)
    return plan


def validate_plan(plan):
    validate_registration()
    b.require(type(plan) is dict and set(plan) == {"schema", "invocation_head", "registration_sha256", "groups", "test_ids_sha256"},
              "C357 test plan fields")
    b.require(plan["schema"] == "fold-c357-tests-v1" and type(plan["invocation_head"]) is str
              and b.HEX40.fullmatch(plan["invocation_head"])
              and plan["registration_sha256"] == b.digest(registration()), "C357 test plan identity")
    b.require([row["module"] for row in plan["groups"]] == list(TEST_MODULES), "registered C357 test modules")
    ids = []
    for row in plan["groups"]:
        b.require(set(row) == {"module", "test_ids"} and type(row["test_ids"]) is list and row["test_ids"]
                  and all(type(tid) is str and tid.startswith(row["module"] + ".") for tid in row["test_ids"]),
                  "C357 test IDs")
        ids.extend(row["test_ids"])
    b.require(len(ids) == len(set(ids)) and b.digest(ids) == plan["test_ids_sha256"], "C357 ordered test identity")
    b.require(plan["groups"] == loaded_groups(), "C357 test IDs differ from current module loader")
    return ids


def fresh_command(root, folder, head, mode, *, context_sha=None, index=None, plan_sha=None):
    b.require(mode in ("module", "science", "verify"), "fresh C357 worker mode")
    b.require(type(context_sha) is str and b.HEX64.fullmatch(context_sha), "fresh context identity")
    cache = Path(folder) / "unused-bytecode" / (mode + "-" + str(index))
    args = [sys.executable, "-I", "-B", "-X", "faulthandler", "-X", "pycache_prefix=" + str(cache),
            "-u", str(Path(root) / "tools/c357_execution.py"), "--root", str(root), "--folder", str(folder),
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
    b.require(value["schema"] == "fold-c357-context-v1" and value["invocation_head"] == head
              and value["registration"] == registration() and value["certificate_sha256"] == CERTIFICATE_SHA
              and b.digest(value) == context_sha, "C357 worker context identity")
    identity = shared.phase_identity(head)
    b.require(identity["runtime_identity_sha256"] == b.digest(value["runtime"]["identity"]),
              "worker runtime differs from held parent runtime")
    b.require(b.source_snapshot(root, head) == value["source"], "worker source snapshot differs")
    b.require(value["source_pins"] == b.tree_blobs(root, head), "worker complete source pin map differs")
    b.require(value["direct_inputs"] == [], "C357 cannot consume scientific weight inputs")
    b.require(accepted_parent(root, head) == value["accepted_parent"], "worker accepted parent changed")
    return value, identity


def _marker(logfile, name, expected):
    prefix = name + " = "
    rows = [b.strict_loads(line[len(prefix):]) for line in Path(logfile).read_text(encoding="utf-8").splitlines()
            if line.startswith(prefix)]
    b.require(len(rows) == 1 and rows[0] == expected, "C357 log marker mismatch: " + name)


def validate_module_proof(record, group, plan, plan_sha, index, launcher, logfile, context_sha, runtime):
    keys = {"schema", "invocation_head", "context_sha256", "plan_sha256", "index", "module", "identity", "result"}
    b.require(type(record) is dict and set(record) == keys and record["schema"] == "fold-c357-module-v1"
              and record["invocation_head"] == plan["invocation_head"] and record["context_sha256"] == context_sha
              and record["plan_sha256"] == plan_sha and type(record["index"]) is int and record["index"] == index
              and record["module"] == group["module"], "C357 module proof binding")
    relation = shared.check_phase_identity(record["identity"], plan["invocation_head"], runtime, launcher)
    b.check_test_result(record["result"], group["test_ids"])
    marker = dict(index=index, module=group["module"], tests=len(group["test_ids"]),
                  context_sha256=context_sha, **record["identity"])
    _marker(logfile, "c357_module_begin", marker)
    _marker(logfile, "c357_module_complete", marker)
    return relation


def module_worker(root, folder, head, context_sha, index, plan_sha):
    context, identity = _worker_context(root, folder, head, context_sha)
    plan_path = Path(folder) / "current/plan.json"
    b.require(b.sha256_file(plan_path) == plan_sha, "C357 plan bytes changed")
    plan = b.read_json(plan_path)
    validate_plan(plan)
    b.require(b.digest(plan) == plan_sha and plan["invocation_head"] == head
              and type(index) is int and 0 <= index < len(plan["groups"]),
              "C357 module invocation/index")
    group = plan["groups"][index]
    marker = dict(index=index, module=group["module"], tests=len(group["test_ids"]),
                  context_sha256=context_sha, **identity)
    emit("c357_module_begin", marker)
    result = shared.execute_tests(group["module"], group["test_ids"], historical=False)
    b.check_test_result(result, group["test_ids"])
    b.require(b.source_snapshot(root, head) == context["source"], "source changed during C357 contracts")
    b.require(shared.phase_identity(head) == identity, "runtime identity changed during C357 contracts")
    active_guard(root, head)
    record = dict(schema="fold-c357-module-v1", invocation_head=head, context_sha256=context_sha,
                  plan_sha256=plan_sha, index=index, module=group["module"], identity=identity, result=result)
    b.write_new_json(Path(folder) / "current" / f"module-{index:03d}.json", record)
    emit("c357_module_complete", marker)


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
        emit("c357_test_progress", dict(module=group["module"], index=index, completed=completed, total=len(ids)))
        logfile = target / f"module-{index:03d}.log"
        launcher = shared.run_logged(root, fresh_command(root, folder, head, "module", context_sha=context_sha,
                                    index=index, plan_sha=plan_sha), logfile, "C357-contract:" + group["module"],
                                     timeout=MODULE_TIMEOUT_SECONDS)
        record_path = target / f"module-{index:03d}.json"
        record = b.read_json(record_path)
        relation = validate_module_proof(record, group, plan, plan_sha, index, launcher, logfile,
                                         context_sha, context["runtime"])
        receipt_sha = b.sha256_file(record_path)
        b.require(receipt_sha == b.digest(record), "C357 module receipt bytes changed")
        rows.append(dict(index=index, launcher_pid=launcher, pid=record["identity"]["pid"],
                         parent_pid=record["identity"]["parent_pid"], process_relation=relation, exit_code=0,
                         receipt_sha256=receipt_sha, log_sha256=b.sha256_file(logfile)))
        completed += record["result"]["tests"]
    evidence = dict(schema="fold-c357-test-evidence-v1", plan=plan, tests=len(ids), modules=len(rows),
                    successful=True, proofs=rows)
    b.write_new_json(target / "evidence.json", evidence)
    return evidence


def verify_current_tests(folder, evidence, context, context_sha, hash_file=b.sha256_file):
    plan = evidence["plan"]
    ids = validate_plan(plan)
    target = Path(folder) / "current"
    b.require(b.read_json(target / "plan.json") == plan and b.read_json(target / "evidence.json") == evidence,
              "closed C357 test plan/evidence changed")
    plan_sha = hash_file(target / "plan.json")
    b.require(plan_sha == b.digest(plan) and hash_file(target / "evidence.json") == b.digest(evidence),
              "C357 test plan/evidence bytes changed")
    b.require(evidence["schema"] == "fold-c357-test-evidence-v1"
              and len(evidence["proofs"]) == len(plan["groups"]), "complete C357 test proof inventory")
    successful = []
    for index, (group, proof) in enumerate(zip(plan["groups"], evidence["proofs"], strict=True)):
        receipt_path, logfile = target / f"module-{index:03d}.json", target / f"module-{index:03d}.log"
        b.require(hash_file(receipt_path) == proof["receipt_sha256"] and hash_file(logfile) == proof["log_sha256"],
                  "C357 module proof bytes changed")
        record = b.read_json(receipt_path)
        b.require(b.digest(record) == proof["receipt_sha256"], "C357 module record/hash mismatch")
        relation = validate_module_proof(record, group, plan, plan_sha, index, proof["launcher_pid"], logfile,
                                         context_sha, context["runtime"])
        b.require(type(proof["index"]) is int and proof["index"] == index and type(proof["exit_code"]) is int
                  and proof["exit_code"] == 0 and proof["process_relation"] == relation
                  and proof["pid"] == record["identity"]["pid"] and proof["parent_pid"] == record["identity"]["parent_pid"],
                  "C357 process proof relation")
        successful.extend(record["result"]["success_ids"])
    b.require(successful == ids and type(evidence["tests"]) is int and evidence["tests"] == len(ids)
              and evidence["modules"] == len(plan["groups"]) and evidence["successful"] is True,
              "complete C357 test success sequence")


@contextlib.contextmanager
def saved_only():
    """Saved verification performs no model construction, forward, or training."""
    import torch
    from unittest.mock import patch
    def denied(*args, **kwargs):
        raise ValueError("C357 saved-only verification forbids model work and checkpoint I/O")
    with contextlib.ExitStack() as stack:
        for owner, name in ((torch.nn.Module, "__init__"), (torch.nn.Module, "__call__"),
                            (torch, "load"), (torch, "save"), (torch.Tensor, "backward"),
                            (torch.autograd, "backward"), (torch.optim.Optimizer, "__init__")):
            stack.enter_context(patch.object(owner, name, denied))
        yield


@contextlib.contextmanager
def selector_training_scope():
    """Guard complete fresh-selector ownership and count actual Adam updates.

    Strong references prevent object-ID reuse. Every update rechecks its exact
    owner and parameter inventory, including post-construction group edits.
    """
    import torch
    from unittest.mock import patch
    selectors = selector_spec()
    cls = selectors.CommandSelector
    owned_models, owned, owners, trained = [], {}, {}, set()
    optimizers, optimizer_owners = [], {}
    result = dict(policy=TRAINING_POLICY, selector_instances=0, instance_inventory=[],
                  optimizer_constructions=0, trained_selectors=0, optimizer_inventory=[],
                  optimizer_updates=0, torch_checkpoint_reads=0, torch_checkpoint_writes=0,
                  parent_models_loaded=0, parent_models_trainable=False)
    original_selector_init = cls.__init__
    original_optimizer_init = torch.optim.Optimizer.__init__
    original_add_group = torch.optim.Optimizer.add_param_group
    original_step = torch.optim.Adam.step

    def register_selector(model, seed, arm):
        b.require(type(seed) is int and seed in selectors.SEEDS and arm in selectors.ARMS,
                  "registered selector seed/arm required in native science")
        original_selector_init(model, seed, arm)
        parameters = tuple(model.parameters())
        b.require(parameters and all(id(p) not in owned for p in parameters)
                  and len({id(p) for p in parameters}) == len(parameters)
                  and sum(p.numel() for p in parameters) == selectors.PARAMETERS,
                  "new selector parameter ownership/allocation")
        owner = len(owned_models)
        owned_models.append(model)
        for parameter in parameters:
            owned[id(parameter)] = parameter
            owners[id(parameter)] = owner
        result["instance_inventory"].append(dict(index=owner, seed=seed, arm=arm,
                                                  allocated_parameters=selectors.PARAMETERS))
        result["selector_instances"] = len(owned_models)

    def complete_owner(parameters):
        b.require(parameters and len({id(p) for p in parameters}) == len(parameters)
                  and all(id(p) in owned and owned[id(p)] is p and p.requires_grad for p in parameters),
                  "optimizer contains non-selector, duplicate or frozen parameters")
        owner_ids = {owners[id(p)] for p in parameters}
        b.require(len(owner_ids) == 1, "optimizer mixes command selectors")
        owner = next(iter(owner_ids))
        b.require({id(p) for p in parameters} == {id(p) for p in owned_models[owner].parameters()},
                  "one complete optimizer per command selector")
        return owner

    def adam_settings(group):
        # Check the effective group again at each update, even after direct edits.
        b.require(group["lr"] == 0.01 and group["betas"] == (0.9, 0.999)
                  and group["eps"] == 1e-8 and group["weight_decay"] == 0
                  and group["amsgrad"] is False and group["maximize"] is False,
                  "C357 registered Adam settings changed")

    def guarded_optimizer(optimizer, params, defaults):
        b.require(type(optimizer) is torch.optim.Adam and defaults.get("weight_decay") == 0,
                  "C357 requires Adam with zero weight decay")
        items = list(params)
        if items and isinstance(items[0], dict):
            b.require(all(type(item) is dict and "params" in item for item in items),
                      "selector optimizer parameter group")
            forwarded = [dict(item, params=list(item["params"])) for item in items]
            flat = [p for group in forwarded for p in group["params"]]
        else:
            flat = forwarded = items
        owner = complete_owner(flat)
        b.require(owner not in trained, "one complete optimizer per command selector")
        optimizer_owners[id(optimizer)] = (owner, len(optimizers))
        optimizers.append(optimizer)
        original_optimizer_init(optimizer, forwarded, defaults)
        for group in optimizer.param_groups:
            adam_settings(group)
        trained.add(owner)
        item = result["instance_inventory"][owner]
        result["optimizer_inventory"].append(dict(index=len(optimizers) - 1,
            selector_instance=owner, seed=item["seed"], arm=item["arm"],
            allocated_parameters=item["allocated_parameters"], updates=0))
        result["optimizer_constructions"] = len(optimizers)
        result["trained_selectors"] = len(trained)

    def guarded_add_group(optimizer, param_group):
        b.require(id(optimizer) in optimizer_owners and type(param_group) is dict
                  and "params" in param_group, "unowned selector optimizer group")
        parameters = list(param_group["params"])
        owner, _ = optimizer_owners[id(optimizer)]
        b.require(parameters and all(id(p) in owned and owned[id(p)] is p
                                    and owners[id(p)] == owner for p in parameters),
                  "optimizer group contains foreign parameters")
        b.require(param_group.get("weight_decay", optimizer.defaults["weight_decay"]) == 0,
                  "C357 requires zero weight decay")
        return original_add_group(optimizer, dict(param_group, params=parameters))

    def guarded_step(optimizer, *args, **kwargs):
        b.require(id(optimizer) in optimizer_owners, "unowned Adam update")
        owner, index = optimizer_owners[id(optimizer)]
        parameters = [p for group in optimizer.param_groups for p in group["params"]]
        b.require(complete_owner(parameters) == owner
                  and all(group["weight_decay"] == 0 for group in optimizer.param_groups),
                  "Adam ownership or weight decay changed after construction")
        for group in optimizer.param_groups:
            adam_settings(group)
        b.require(result["optimizer_inventory"][index]["updates"] < selectors.STEPS,
                  "registered per-selector update budget exceeded")
        returned = original_step(optimizer, *args, **kwargs)
        result["optimizer_inventory"][index]["updates"] += 1
        result["optimizer_updates"] += 1
        return returned

    def deny_checkpoint_io(*args, **kwargs):
        raise ValueError("C357 uses fresh selectors and canonical JSON; torch.load/save is forbidden")

    with patch.object(cls, "__init__", register_selector), \
         patch.object(torch.optim.Optimizer, "__init__", guarded_optimizer), \
         patch.object(torch.optim.Optimizer, "add_param_group", guarded_add_group), \
         patch.object(torch.optim.Adam, "step", guarded_step), \
         patch.object(torch, "load", deny_checkpoint_io), patch.object(torch, "save", deny_checkpoint_io):
        yield result


def validate_training_scope(record):
    selectors = selector_spec()
    keys = {"policy", "selector_instances", "instance_inventory", "optimizer_constructions",
            "trained_selectors", "optimizer_inventory", "optimizer_updates", "torch_checkpoint_reads",
            "torch_checkpoint_writes", "parent_models_loaded", "parent_models_trainable"}
    b.require(type(record) is dict and set(record) == keys and record["policy"] == TRAINING_POLICY,
              "C357 training scope fields")
    pairs = {(seed, arm) for seed in selectors.SEEDS for arm in selectors.ARMS}
    expected = len(pairs)
    for key, value in (("selector_instances", 3 * expected), ("optimizer_constructions", expected),
                       ("trained_selectors", expected), ("optimizer_updates", expected * selectors.STEPS),
                       ("torch_checkpoint_reads", 0), ("torch_checkpoint_writes", 0), ("parent_models_loaded", 0)):
        b.require(type(record[key]) is int and record[key] == value, "C357 training counter: " + key)
    b.require(record["parent_models_trainable"] is False, "C357 cannot train parent models")
    instances, optimizers = record["instance_inventory"], record["optimizer_inventory"]
    b.require(type(instances) is list and len(instances) == 3 * expected
              and type(optimizers) is list and len(optimizers) == expected, "C357 complete ownership inventory")
    observed = []
    for index, row in enumerate(instances):
        b.require(type(row) is dict and set(row) == {"index", "seed", "arm", "allocated_parameters"}
                  and type(row["index"]) is int and row["index"] == index
                  and type(row["seed"]) is int and (row["seed"], row["arm"]) in pairs
                  and type(row["allocated_parameters"]) is int
                  and row["allocated_parameters"] == selectors.PARAMETERS, "C357 selector instance identity")
        observed.append((row["seed"], row["arm"]))
    b.require(Counter(observed) == Counter({pair: 3 for pair in pairs}), "C357 three instances per paired seed/arm")
    ordered = [(seed, arm) for seed in selectors.SEEDS for arm in selectors.ARMS]
    b.require(observed == ordered * 3, "C357 initial, training and reload instance order")
    trained, observed = set(), []
    for index, row in enumerate(optimizers):
        b.require(type(row) is dict and set(row) == {"index", "selector_instance", "seed", "arm",
                  "allocated_parameters", "updates"} and type(row["index"]) is int and row["index"] == index
                  and type(row["selector_instance"]) is int and 0 <= row["selector_instance"] < len(instances)
                  and row["selector_instance"] not in trained and type(row["updates"]) is int
                  and row["updates"] == selectors.STEPS, "C357 single complete Adam owner/update inventory")
        b.require(row["selector_instance"] == expected + index,
                  "C357 Adam must own the training instance in registered order")
        owner = instances[row["selector_instance"]]
        b.require(all(type(row[key]) is type(owner[key]) and row[key] == owner[key]
                      for key in ("seed", "arm", "allocated_parameters")), "C357 Adam owner identity")
        trained.add(row["selector_instance"])
        observed.append((row["seed"], row["arm"]))
    b.require(set(observed) == pairs, "C357 one trained owner per seed/arm")
    b.canonical_bytes(record)
    return record


def validate_scientific_summary(summary, *, head=None, source_pins=None):
    keys = {"schema", "experiment_id", "stage", "revision", "commit_sha", "source_pins", "test_fixture",
            "status", "scientific_execution_valid", "gates", "comparative_gate_pass", "absolute_readiness",
            "paired_comparison", "metrics", "work", "models", "artifacts", "claims"}
    b.require(type(summary) is dict and set(summary) == keys
              and summary.get("schema") == "fold-c357-command-coverage-summary-v1"
              and summary.get("experiment_id") == EXPERIMENT_ID and summary.get("stage") == STAGE
              and summary.get("revision") == EXECUTION_REVISION and summary.get("status") in ("PASS", "FAIL")
              and summary.get("scientific_execution_valid") is True and summary.get("test_fixture") is False
              and type(summary.get("commit_sha")) is str and b.HEX40.fullmatch(summary["commit_sha"])
              and b.canonical_bytes(summary.get("work")) == b.canonical_bytes(spec().work_inventory()),
              "C357 native scientific summary identity/work")
    if head is not None:
        b.require(summary["commit_sha"] == head, "C357 scientific summary HEAD")
    if source_pins is not None:
        b.require(summary["source_pins"] == source_pins, "C357 scientific source pin binding")
    b.require(type(summary.get("comparative_gate_pass")) is bool
              and summary["status"] == ("PASS" if summary["comparative_gate_pass"] else "FAIL"),
              "C357 fixed comparative gate/status")
    flags = ("regression_is_fresh_holdout", "automatic_operation_adoption", "memory_integration",
             "full_session_noop_state_preservation", "gate_f_passed", "c356_verdict_changed",
             "parent_model_training", "parent_weight_loading", "general_language",
             "pure_coverage_causal_proof", "superiority_population_significance", "test_fixture_only")
    b.require(type(summary["claims"]) is dict and all(summary["claims"].get(key) is False for key in flags),
              "C357 bounded selector-only claims")
    b.require(type(summary["models"]) is dict and summary["models"].get("initial_state_equal_across_arms") is True
              and summary["models"].get("inactive_rows_unchanged") is True,
              "C357 paired initial states and inactive rows")
    b.canonical_bytes(summary)
    return summary


def execution_claims():
    return dict(historical_7010_reexecuted=False, shared_80_reexecuted=False,
        accepted_scientific_runs_reexecuted=False, new_command_selector_training=True,
        existing_model_training=False, parent_models_loaded=0, direct_scientific_inputs=0,
        memory_sessions_executed=0, training_policy=TRAINING_POLICY, baseline_evidence_reused=True,
        accepted_parent_evidence_reused=True, current_c357_contracts_executed=True,
        paired_selector_comparison_executed=True, saved_verifier_model_constructions=0,
        saved_verifier_model_forwards=0, gate_f_candidate=False, production_adoption=False)


def output_inventory(root, folder, names, hash_file=b.sha256_file):
    names = tuple(names)
    b.require(len(names) == len(set(names)), "duplicate C357 output name")
    rows = []
    for name in names:
        b.require(b.safe_relative(name) == name and "/" not in name, "C357 output basename")
        relative = (Path(folder) / "science" / name).relative_to(Path(root).resolve()).as_posix()
        path = b.regular_path(root, relative)
        row = dict(file=name, sha256=hash_file(path), serialized_bytes=path.stat().st_size)
        b.require(row["serialized_bytes"] > 0, "empty C357 output")
        rows.append(row)
    return rows


def science_worker(root, folder, head, context_sha):
    context, identity = _worker_context(root, folder, head, context_sha)
    science = spec()
    marker = dict(context_sha256=context_sha, **identity)
    emit("c357_science_begin", marker)
    emit("scientific_executed", True)
    started = time.monotonic()
    with selector_training_scope() as training:
        # Native execution cannot opt into a zero-fit fixture or shorten training.
        summary = science.run(Path(folder) / "science", commit_sha=head,
                              source_pins=context["source_pins"], emit=print, zero_fit=False)
        validate_scientific_summary(summary, head=head, source_pins=context["source_pins"])
        outputs = output_inventory(root, folder, science.OUTPUTS)
    validate_training_scope(training)
    b.require(shared.phase_identity(head) == identity, "native science runtime identity changed")
    b.require(b.source_snapshot(root, head) == context["source"], "source changed during C357 science")
    b.require(context["direct_inputs"] == [], "C357 cannot consume scientific weight inputs")
    b.require(accepted_parent(root, head) == context["accepted_parent"], "accepted parent changed")
    active_guard(root, head)
    record = dict(schema="fold-c357-science-receipt-v1", invocation_head=head, context_sha256=context_sha,
                  registration_sha256=b.digest(registration()), identity=identity,
                  training_scope=training, outputs=outputs, summary=summary,
                  seconds=round(time.monotonic() - started, 6))
    b.write_new_json(Path(folder) / "science-receipt.json", record)
    emit("c357_science_complete", marker)
    emit("c357_science_result", dict(scientific_status=summary["status"],
                                    optimizer_updates=training["optimizer_updates"], seconds=record["seconds"]))


def validate_science_proof(root, folder, record, evidence, context, context_sha, hash_file=b.sha256_file):
    b.require(type(record) is dict and set(record) == {"schema", "invocation_head", "context_sha256",
              "registration_sha256", "identity", "training_scope", "outputs", "summary", "seconds"}
              and record["schema"] == "fold-c357-science-receipt-v1"
              and record["invocation_head"] == context["invocation_head"]
              and record["context_sha256"] == context_sha
              and record["registration_sha256"] == b.digest(registration()), "C357 science receipt identity")
    b.require(type(evidence) is dict and set(evidence) == {"launcher_pid", "process_relation", "exit_code",
              "receipt_sha256", "log_sha256"}, "C357 science process proof fields")
    relation = shared.check_phase_identity(record["identity"], context["invocation_head"],
                                           context["runtime"], evidence["launcher_pid"])
    b.require(evidence["process_relation"] == relation and evidence["exit_code"] == 0
              and type(evidence["exit_code"]) is int, "C357 science process proof")
    receipt_path, logfile = Path(folder) / "science-receipt.json", Path(folder) / "science.log"
    b.require(hash_file(receipt_path) == evidence["receipt_sha256"] == b.digest(record)
              and hash_file(logfile) == evidence["log_sha256"], "C357 science proof bytes changed")
    marker = dict(context_sha256=context_sha, **record["identity"])
    _marker(logfile, "c357_science_begin", marker)
    _marker(logfile, "c357_science_complete", marker)
    validate_training_scope(record["training_scope"])
    b.require(record["outputs"] == output_inventory(root, folder, spec().OUTPUTS, hash_file),
              "C357 science output inventory changed")
    b.require(type(record["seconds"]) in (int, float) and record["seconds"] >= 0, "C357 science timing")
    return validate_scientific_summary(record["summary"], head=context["invocation_head"], source_pins=context["source_pins"])


def run_science(root, folder, head, context, context_sha):
    logfile = Path(folder) / "science.log"
    launcher = shared.run_logged(root, fresh_command(root, folder, head, "science", context_sha=context_sha),
                                 logfile, "C357-train-and-compare-selectors", timeout=PHASE_TIMEOUT_SECONDS)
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
        "registration_sha256", "certificate_sha256", "runtime_identity_sha256", "accepted_parent",
        "current_tests", "science_proof", "science_summary", "phase_seconds", "claims"}, "C357 candidate fields")
    b.require(candidate["schema"] == "fold-c357-execution-candidate-v1"
              and candidate["experiment_id"] == EXPERIMENT_ID and candidate["stage"] == STAGE
              and candidate["execution_revision"] == EXECUTION_REVISION
              and type(candidate["invocation_head"]) is str and b.HEX40.fullmatch(candidate["invocation_head"])
              and type(candidate["context_sha256"]) is str and b.HEX64.fullmatch(candidate["context_sha256"])
              and type(candidate["runtime_identity_sha256"]) is str and b.HEX64.fullmatch(candidate["runtime_identity_sha256"])
              and candidate["registration_sha256"] == b.digest(registration())
              and candidate["certificate_sha256"] == CERTIFICATE_SHA, "C357 candidate identity")
    b.require(candidate["claims"] == execution_claims(), "C357 claim boundary")
    expected_parent = dict(parent_registration(), scientific_status="FAIL", scientific_execution_valid=True,
                           parent_science_reexecuted=False, parent_raw_archives_read=False)
    b.require(candidate["accepted_parent"] == expected_parent, "C357 accepted parent evidence binding")
    validate_scientific_summary(candidate["science_summary"], head=candidate["invocation_head"])
    validate_plan(candidate["current_tests"]["plan"])
    b.require(candidate["current_tests"]["plan"]["invocation_head"] == candidate["invocation_head"], "current test invocation")
    b.require(type(candidate["phase_seconds"]) is dict
              and all(type(value) in (int, float) and value >= 0 for value in candidate["phase_seconds"].values()),
              "C357 nonnegative phase times")
    b.canonical_bytes(candidate)
    return candidate


def verify_saved_candidate(root, folder, head, candidate, context, hash_file=b.sha256_file):
    validate_candidate(candidate)
    context_sha = candidate["context_sha256"]
    b.require(candidate["invocation_head"] == head and context["invocation_head"] == head
              and hash_file(Path(folder) / "context.json") == context_sha == b.digest(context), "candidate/context binding")
    b.require(candidate["runtime_identity_sha256"] == b.digest(context["runtime"]["identity"]), "candidate runtime binding")
    b.require(candidate["accepted_parent"] == context["accepted_parent"]
              == accepted_parent(root, head, hash_file), "current accepted parent evidence changed")
    b.require(build_plan(head) == candidate["current_tests"]["plan"], "current actual loader changed")
    verify_current_tests(folder, candidate["current_tests"], context, context_sha, hash_file)
    record = b.read_json(Path(folder) / "science-receipt.json")
    summary = validate_science_proof(root, folder, record, candidate["science_proof"], context, context_sha, hash_file)
    with saved_only():
        replay = spec().verify_output(Path(folder) / "science", expected_commit_sha=head,
                                      source_pins=context["source_pins"], allow_test_fixture=False)
    b.require(replay == summary == candidate["science_summary"], "fresh saved C357 reconstruction differs")
    return replay


def verify_worker(root, folder, head, context_sha):
    context, identity = _worker_context(root, folder, head, context_sha)
    candidate_path = Path(folder) / "execution-candidate.json"
    started = time.monotonic()
    with shared.locked_cache(root, folder, "c357-independent") as cache:
        candidate_sha = cache.sha(candidate_path)
        candidate = validate_candidate(b.read_json(candidate_path))
        b.require(candidate_sha == b.digest(candidate) and candidate["context_sha256"] == context_sha, "sealed C357 candidate")
        certificate = b.load_verified_baseline(root, Path(root) / CERTIFICATE_PATH, CERTIFICATE_SHA,
            expected_head=head, allowed_additions=ADDITIONS, consumer_source_pins=consumer_pins(root, head), hash_file=cache.sha)
        source = b.source_snapshot(root, head, cache.sha)
        b.require(source == context["source"] and certificate["runtime"] == context["runtime"], "independent C357 source/runtime")
        b.require(b.tree_blobs(root, head) == context["source_pins"]
                  and context["direct_inputs"] == direct_inputs(root, cache.sha) == [], "independent direct source/input closure")
        verify_saved_candidate(root, folder, head, candidate, context, cache.sha)
        b.require(shared.phase_identity(head) == identity, "independent verifier runtime changed")
    active_guard(root, head)
    receipt = dict(schema="fold-c357-independent-v1", status="PASS", invocation_head=head,
                   candidate_sha256=candidate_sha, context_sha256=context_sha, identity=identity,
                   model_constructions=0, model_forwards=0, saved_reconstruction=True,
                   seconds=round(time.monotonic() - started, 6))
    b.write_new_json(Path(folder) / "independent-verification.json", receipt)
    emit("c357_independent_verifier", dict(status="PASS", candidate_sha256=candidate_sha,
                                         model_constructions=0, model_forwards=0, seconds=receipt["seconds"]))


def finalize_envelope(candidate, receipt, launcher):
    """Bind a completed verifier; writing final artifacts occurs after lease exit."""
    validate_candidate(candidate)
    b.require(type(receipt) is dict and set(receipt) == {"schema", "status", "invocation_head", "candidate_sha256",
              "context_sha256", "identity", "model_constructions", "model_forwards", "saved_reconstruction", "seconds"}
              and receipt["schema"] == "fold-c357-independent-v1" and receipt["status"] == "PASS"
              and receipt["invocation_head"] == candidate["invocation_head"]
              and receipt["candidate_sha256"] == b.digest(candidate)
              and receipt["context_sha256"] == candidate["context_sha256"]
              and type(receipt["model_constructions"]) is int and receipt["model_constructions"] == 0
              and type(receipt["model_forwards"]) is int and receipt["model_forwards"] == 0
              and receipt["saved_reconstruction"] is True, "independent C357 verifier binding")
    identity = receipt["identity"]
    b.require(type(identity) is dict and set(identity) == {"invocation_head", "pid", "parent_pid", "runtime_identity_sha256"}
              and identity["invocation_head"] == candidate["invocation_head"]
              and identity["runtime_identity_sha256"] == candidate["runtime_identity_sha256"], "independent C357 invocation/runtime")
    relation = b.process_relation(launcher, identity["pid"], identity["parent_pid"])
    return dict(schema="fold-c357-execution-envelope-v1", experiment_id=EXPERIMENT_ID,
                invocation_head=candidate["invocation_head"], execution_revision=EXECUTION_REVISION,
                scientific_status=candidate["science_summary"]["status"], scientific_execution_valid=True,
                registration_sha256=candidate["registration_sha256"], certificate_sha256=CERTIFICATE_SHA,
                candidate_sha256=b.digest(candidate), context_sha256=candidate["context_sha256"],
                runtime_identity_sha256=candidate["runtime_identity_sha256"],
                independent_verification=dict(receipt, launcher_pid=launcher, process_relation=relation),
                gate_f_candidate=False, production_adoption=False)


def run_saved_verifier(root, folder, head, context_sha):
    launcher = shared.run_logged(root, fresh_command(root, folder, head, "verify", context_sha=context_sha),
                                 Path(folder) / "independent-verification.log", "C357-independent-verifier",
                                 timeout=PHASE_TIMEOUT_SECONDS)
    return b.read_json(Path(folder) / "independent-verification.json"), launcher


def check_parent_runtime(head, runtime):
    identity = shared.phase_identity(head)
    b.require(identity["runtime_identity_sha256"] == b.digest(runtime["identity"]),
              "C357 parent runtime identity changed")
    return identity


def run(root, folder, head):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    reviewed = active_guard(root, head)
    marker = check_attempt(root, head, folder)
    b.write_new_json(folder / "execution-started.json", dict(invocation_head=head, experiment_id=EXPERIMENT_ID))
    phase_seconds = {}
    with shared.locked_cache(root, folder, "c357-execution") as cache:
        started = time.monotonic()
        b.require(retained_invalid_attempt(root, head, cache.sha) == marker["retained_r0_marker_sha256"],
                  "C357 R0 marker changed after reservation")
        emit("c357_r1_recovery", dict(registration()["recovery"], retained_r0_marker_sha256=marker["retained_r0_marker_sha256"]))
        certificate = b.load_verified_baseline(root, root / CERTIFICATE_PATH, CERTIFICATE_SHA,
            expected_head=head, allowed_additions=ADDITIONS, consumer_source_pins=consumer_pins(root, head), hash_file=cache.sha)
        source = b.source_snapshot(root, head, cache.sha)
        inputs = direct_inputs(root, cache.sha)
        session = accepted_parent(root, head, cache.sha)
        context = dict(schema="fold-c357-context-v1", invocation_head=head, reviewed_source_head=reviewed,
                       registration=registration(), certificate_sha256=CERTIFICATE_SHA, source=source,
                       source_pins=b.tree_blobs(root, head), runtime=certificate["runtime"], direct_inputs=inputs,
                       accepted_parent=session)
        b.write_new_json(folder / "context.json", context)
        context_sha = cache.sha(folder / "context.json")
        phase_seconds["baseline_runtime_and_direct_protection"] = round(time.monotonic() - started, 6)
        emit("c357_baseline_reuse", dict(certificate_sha256=CERTIFICATE_SHA, historical_tests=7010,
             current_shared_tests=80, tests_reexecuted=False, accepted_parent=session, current_source_files=sum(len(source[k]) for k in
             ("frozen", "controls", "unqualified_consumer")), direct_scientific_inputs=len(inputs),
             runtime_files=len(certificate["runtime"]["inventory"]["files"])))
        started = time.monotonic()
        current_tests = execute_current_tests(root, folder, head, context, context_sha)
        check_parent_runtime(head, context["runtime"])
        phase_seconds["current_c357_contracts"] = round(time.monotonic() - started, 6)
        started = time.monotonic()
        science, proof = run_science(root, folder, head, context, context_sha)
        phase_seconds["paired_selector_training_and_evaluation"] = round(time.monotonic() - started, 6)
        candidate = dict(schema="fold-c357-execution-candidate-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
            execution_revision=EXECUTION_REVISION, invocation_head=head, context_sha256=context_sha,
            registration_sha256=b.digest(registration()), certificate_sha256=CERTIFICATE_SHA,
            runtime_identity_sha256=b.digest(context["runtime"]["identity"]), accepted_parent=session,
            current_tests=current_tests, science_proof=proof, science_summary=science["summary"],
            phase_seconds=phase_seconds,
            claims=execution_claims())
        validate_candidate(candidate)
        b.write_new_json(folder / "execution-candidate.json", candidate)
        candidate_sha = cache.sha(folder / "execution-candidate.json")
        b.require(candidate_sha == b.digest(candidate), "C357 candidate byte binding")
        # Parent retains all deciding leases while the separate verifier repeats
        # its full source/runtime/input checks and saved-only reconstruction.
        receipt, launcher = run_saved_verifier(root, folder, head, context_sha)
        shared.check_phase_identity(receipt["identity"], head, context["runtime"], launcher)
        b.require(cache.sha(folder / "independent-verification.json") == b.digest(receipt),
                  "independent verifier receipt bytes changed")
        verifier_proof = dict(receipt_sha256=cache.sha(folder / "independent-verification.json"),
                              log_sha256=cache.sha(folder / "independent-verification.log"))
        _marker(folder / "independent-verification.log", "c357_independent_verifier",
                {key: receipt[key] for key in ("status", "candidate_sha256", "model_constructions",
                                               "model_forwards", "seconds")})
        verify_current_tests(folder, current_tests, context, context_sha, cache.sha)
        validate_science_proof(root, folder, science, proof, context, context_sha, cache.sha)
        check_parent_runtime(head, context["runtime"])
        final = finalize_envelope(candidate, receipt, launcher)
        final["independent_verifier_proof"] = verifier_proof
        # locked_cache rechecks every leased file with an uncached independent
        # reference read on exit. A failure leaves no valid final envelope.
    active_guard(root, head)
    summary = dict(schema="fold-c357-execution-summary-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
        commit_sha=head, scientific_execution_valid=True, status=science["summary"]["status"],
        validation_summary=science["summary"], artifacts=science["outputs"],
        registration_sha256=b.digest(registration()), baseline_certificate_sha256=CERTIFICATE_SHA,
        reused_evidence=dict(historical_tests=7010, historical_modules=251, shared_tests=80,
                             baseline_invocation_head=BASELINE_HEAD, reexecuted=False, accepted_parent=session),
        current_tests=current_tests, direct_inputs=inputs,
        source=dict(head=head, tree=source["tree"], frozen_sha256=source["frozen_sha256"],
                    controls_sha256=source["controls_sha256"], unqualified_consumer_sha256=source["unqualified_consumer_sha256"]),
        context_sha256=context_sha, candidate_sha256=candidate_sha, phase_seconds=phase_seconds,
        training_scope=science["training_scope"], parent_models_loaded=0, memory_sessions_executed=0,
        science_process_proof=proof, independent_verifier_proof=verifier_proof,
        gate_f_candidate=False, production_adoption=False)
    b.require(len(b.canonical_bytes(summary)) < 6 * 1024 * 1024, "bounded C357 public summary")
    b.write_new_json(folder / "summary.json", summary)
    final["summary_sha256"] = b.sha256_file(folder / "summary.json")
    b.write_new_json(folder / "execution-envelope.json", final)
    emit("c357_execution_summary_record", summary)
    emit("c357_execution_envelope", dict(path=str(folder / "execution-envelope.json"),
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
        emit("c357_preflight", dict(status="PASS", **checked))
        emit("c357_attempt", marker)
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
