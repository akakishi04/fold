"""One native C360 causal-byte core comparison attempt, with Q1 evidence reuse.

Data preparation precedes the exclusive scientific reservation. New CPU-float64
owners are trained once; the separate verifier reconstructs saved evidence only.
Import does not download data, construct a model, or execute any experiment.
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
import c359_execution as predecessor

b = shared.boundary
boundary = b
EXPERIMENT_ID = "C360-v5f-causal-byte-core-comparison"
STAGE = "V5-F-CAUSAL-BYTE-CORE-COMPARISON"
EXECUTION_REVISION = "C360-R0"
BRANCH = b.BRANCH
BASELINE_HEAD = predecessor.BASELINE_HEAD
BASELINE_REVIEWED_HEAD = predecessor.BASELINE_REVIEWED_HEAD
BASELINE_PUBLICATION = predecessor.BASELINE_PUBLICATION
CERTIFICATE_PATH = predecessor.CERTIFICATE_PATH
CERTIFICATE_SHA = predecessor.CERTIFICATE_SHA
ACCEPTANCE_HEAD = "672a7573b7b3d04bb7deff17beab4c59cf831d85"
PARENT_EXECUTION_HEAD = "cd75b6d27847f46c8f6abf08916a13caedcd9bc1"
PARENT_PUBLICATION_HEAD = "7507e869fa50b6942ebc41077b882b8d6337ff69"
PARENT_SUMMARY_SHA = "2652a134af61c0da407fa0b5b77d6e61539a956884646ec43aef057f3462496c"
PARENT_ENVELOPE_SHA = "c28ec00a8037c7fcf9562610da4a0af191c55792b5287e77d5afa112ddc3fa83"
PARENT_LOG = "docs/experiment-run-logs/c359/latest.log"
PARENT_METADATA = "docs/experiment-run-logs/c359/latest.json"
PARENT_LOG_BLOB = "53998c07623061b9091bc4680cb70ff08bac5683"
PARENT_METADATA_BLOB = "f3eb1c459281a9d81fa3b7bb5d0fc2eea2f4a9b7"
ACCEPTED_NONCONTROL_FILES = 2227
PREPARED_DIRECTORY = "data/c360-wikitext-byte-v1"
PREPARED_FILES = ("archive.zip", "documents.json", "manifest.json")
NEW_PATHS = (
    "fold_lm/v05/causal_byte_core_ablation.py",
    "fold_lm/v05_benchmarks/c360_wikitext_data.py",
    "fold_lm/v05_benchmarks/c360_core_evidence.py",
    "fold_lm/v05_benchmarks/model_c360_causal_byte_core_ablation.py",
    "tests_lm/test_v05_c360_wikitext_data.py",
    "tests_lm/test_v05_c360_causal_byte_core.py",
    "tests_lm/test_v05_c360_causal_byte_science.py",
    "tests_lm/test_v05_c360_core_evidence.py",
    "tests_lm/test_v05_c360_execution.py",
    "tools/prepare_c360_data.py", "tools/c360_execution.py", "tools/invoke_c360.ps1",
    "docs/c360-data-contract.md", "docs/c360-causal-byte-core-preregistration.md",
    "docs/c360-execution-registration.md",
)
ADDITIONS = predecessor.ADDITIONS + (
    "docs/experiment-ledger-addendum-c359-acceptance.md",
    "docs/research-direction-after-c359.md",
) + NEW_PATHS
ORIGINAL_CONSUMER = tuple(sorted(b.NON_BASELINE_CONSUMER_FILES))
TEST_MODULES = (
    "tests_lm.test_v05_c360_wikitext_data",
    "tests_lm.test_v05_c360_causal_byte_core",
    "tests_lm.test_v05_c360_causal_byte_science",
    "tests_lm.test_v05_c360_core_evidence",
    "tests_lm.test_v05_c360_execution",
)
SEEDS = (360001, 360002, 360003)
STEPS = 512
ARMS = ("gru64", "core64", "gru88")
PARAMETERS = {"gru64": 58499, "core64": 91971, "gru88": 93011}
MODEL_CONSTRUCTIONS = 27
TRAINED_OWNERS = 9
TRAINING_UPDATES = 4608
EVALUATION_FORWARDS = 810
CORE_CALLS = 3612
TRAINING_POLICY = "nine-new-causal-byte-paired-arm-owners-only-v1"
RUN_PREFIX = "c360-causal-byte-core-comparison-"
ATTEMPT_DIRECTORY = "runs/c360-attempts"
MODES = ("reserve", "run", "module", "science", "verify")
MODULE_TIMEOUT_SECONDS = 1800
PHASE_TIMEOUT_SECONDS = 7200
MAX_PUBLIC_SUMMARY_BYTES = 1024 * 1024
MAX_SCIENCE_OUTPUT_BYTES = 1536 * 1024 * 1024
REGISTRATION_SHA = "235be4b76b1c86fcf8de2333b46490ba5722ca644a26a4b5271a6ff9a623bfc7"


def emit(name, value):
    print(name + " = " + b.canonical_bytes(value).decode("utf-8").rstrip(), flush=True)


def evidence_spec():
    return importlib.import_module("fold_lm.v05_benchmarks.c360_core_evidence")


def data_spec():
    return importlib.import_module("fold_lm.v05_benchmarks.c360_wikitext_data")


def science_spec():
    return importlib.import_module("fold_lm.v05_benchmarks.model_c360_causal_byte_core_ablation")


def model_spec():
    return importlib.import_module("fold_lm.v05.causal_byte_core_ablation")


def parent_registration():
    return dict(acceptance_head=ACCEPTANCE_HEAD, execution_head=PARENT_EXECUTION_HEAD,
                publication_head=PARENT_PUBLICATION_HEAD, summary_sha256=PARENT_SUMMARY_SHA,
                envelope_sha256=PARENT_ENVELOPE_SHA, log_path=PARENT_LOG,
                log_blob=PARENT_LOG_BLOB, metadata_path=PARENT_METADATA,
                metadata_blob=PARENT_METADATA_BLOB)


def registration():
    return dict(schema="fold-c360-registration-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
        revision=EXECUTION_REVISION, science=evidence_spec().specification(),
        baseline=dict(invocation_head=BASELINE_HEAD, reviewed_source_head=BASELINE_REVIEWED_HEAD,
                      publication_head=BASELINE_PUBLICATION, certificate_path=CERTIFICATE_PATH,
                      certificate_sha256=CERTIFICATE_SHA), parent_acceptance=parent_registration(),
        allowed_additions=list(ADDITIONS), original_unqualified_consumer=list(ORIGINAL_CONSUMER),
        current_test_modules=list(TEST_MODULES), historical_tests_reexecuted=False,
        shared_baseline_tests_reexecuted=False, accepted_noncontrol_files=ACCEPTED_NONCONTROL_FILES,
        prepared_directory=PREPARED_DIRECTORY, prepared_files=list(PREPARED_FILES),
        data_prepare_before_science_reservation=True, run_prefix=RUN_PREFIX,
        attempt_directory=ATTEMPT_DIRECTORY, automatic_retry=False,
        training_policy=TRAINING_POLICY, seeds=list(SEEDS), arms=list(ARMS), steps_per_owner=STEPS,
        model_constructions=MODEL_CONSTRUCTIONS, trained_owners=TRAINED_OWNERS, optimizer_constructions=TRAINED_OWNERS,
        optimizer_updates=TRAINING_UPDATES, backward_calls=TRAINING_UPDATES,
        training_forwards=TRAINING_UPDATES, evaluation_forwards=EVALUATION_FORWARDS,
        core_calls=CORE_CALLS, arm_parameters=PARAMETERS,
        full_science_receipt_publication=True, dtype="torch.float64", device="cpu",
        parent_models_loaded=0, memory_sessions_executed=0, gate_f_candidate=False,
        production_adoption=False, module_timeout_seconds=MODULE_TIMEOUT_SECONDS,
        phase_timeout_seconds=PHASE_TIMEOUT_SECONDS, max_public_summary_bytes=MAX_PUBLIC_SUMMARY_BYTES)


def validate_registration():
    value = registration()
    b.require(len(ADDITIONS) == len(set(ADDITIONS)) and len(NEW_PATHS) == len(set(NEW_PATHS)),
              "duplicate registered source additions")
    b.require(all(b.safe_relative(name) == name for name in ADDITIONS), "registered addition paths")
    b.require(b.HEX64.fullmatch(REGISTRATION_SHA) and b.digest(value) == REGISTRATION_SHA,
              "C360 execution registration seal changed")
    return value


def preserve_accepted_source(root, head):
    b.git(root, "merge-base", "--is-ancestor", ACCEPTANCE_HEAD, head)
    accepted = {p: oid for p, oid in b.tree_blobs(root, ACCEPTANCE_HEAD).items() if not b.mutable_control(p)}
    current = b.tree_blobs(root, head)
    b.require(len(accepted) == ACCEPTED_NONCONTROL_FILES
              and all(current.get(p) == oid for p, oid in accepted.items()),
              "accepted C359 noncontrol source changed")
    return accepted


def accepted_parent(root, head, hash_file=b.sha256_file):
    preserve_accepted_source(root, head)
    tree, records = b.tree_blobs(root, head), {}
    for name, oid in ((PARENT_LOG, PARENT_LOG_BLOB), (PARENT_METADATA, PARENT_METADATA_BLOB)):
        b.require(tree.get(name) == oid, "accepted C359 publication blob changed")
        path = b.regular_path(root, name)
        expected = hash_file(path)
        raw = b.verify_source_bytes(path, oid)
        b.require(hashlib.sha256(raw).hexdigest() == expected, "accepted C359 bytes changed while reading")
        records[name] = raw
    text = records[PARENT_LOG].decode("utf-8")

    def one(label):
        rows = [b.strict_loads(line[len(label) + 3:]) for line in text.splitlines()
                if line.startswith(label + " = ")]
        b.require(len(rows) == 1, "unique accepted C359 record: " + label)
        return rows[0]

    summary, wrapper = one("c359_execution_summary_record"), one("c359_execution_envelope")
    envelope = wrapper["record"]
    b.require(b.digest(summary) == PARENT_SUMMARY_SHA
              and b.digest(envelope) == wrapper["sha256"] == PARENT_ENVELOPE_SHA
              and envelope["summary_sha256"] == PARENT_SUMMARY_SHA, "accepted C359 public digest")
    b.require(summary["commit_sha"] == envelope["invocation_head"] == PARENT_EXECUTION_HEAD
              and summary["status"] == envelope["scientific_status"] == "PASS"
              and summary["scientific_execution_valid"] is True
              and envelope["scientific_execution_valid"] is True
              and summary["gate_f_candidate"] is False and summary["production_adoption"] is False
              and summary["parent_models_loaded"] == summary["memory_sessions_executed"] == 0,
              "accepted C359 remains a bounded language-learning PASS")
    native = records[PARENT_LOG].replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    metadata = b.strict_loads(records[PARENT_METADATA].decode("utf-8"))
    b.require(metadata["schema"] == "fold-experiment-run-log-v1" and metadata["experiment_id"] == "C359"
              and metadata["execution_head"] == PARENT_EXECUTION_HEAD
              and metadata["log_bytes"] == len(native)
              and metadata["log_sha256"] == hashlib.sha256(native).hexdigest()
              and one("scientific_status") == "PASS" and one("run_execution_valid") is True,
              "accepted C359 metadata and terminal status")
    return dict(parent_registration(), scientific_status="PASS", scientific_execution_valid=True,
                parent_science_reexecuted=False, parent_raw_archives_read=False)


def active_guard(root, head):
    validate_registration()
    b.guard_tree(root, head)
    text = (Path(root) / "docs/experiment-ledger-and-handoff.md").read_text(encoding="utf-8")
    sections = re.findall(r"(?ms)^## Formal state\s+(.*?)(?=^## |\Z)", text)
    b.require(len(sections) == 1, "unique Formal state required")
    active = re.findall(r"\bC(\d{3}) ACTIVE\b(?: / ([A-Z ]+))?", sections[0])
    b.require([(n, s.strip()) for n, s in active] == [("360", "NOT YET JUDGED")],
              "C360 uniquely ACTIVE / NOT YET JUDGED required")
    review = re.findall(r"(?m)^c360_post_authoring_review = (\S+)\s*$", sections[0])
    heads = re.findall(r"(?m)^c360_reviewed_source_head = ([0-9a-f]{40})\s*$", sections[0])
    b.require(review == ["PASS"] and len(heads) == 1, "C360 independent source review has not passed")
    b.review_bridge(root, head, heads[0])
    return heads[0]


def accepted_certificate(root, hash_file=b.sha256_file):
    path = b.regular_path(root, CERTIFICATE_PATH)
    b.require(path.stat().st_size <= b.MAX_CERTIFICATE_BYTES and hash_file(path) == CERTIFICATE_SHA,
              "accepted baseline certificate bytes")
    value = b.validate_certificate(b.read_json(path))
    b.require(value["status"] == "QUALIFIED" and value["invocation_head"] == BASELINE_HEAD
              and value["reviewed_source_head"] == BASELINE_REVIEWED_HEAD, "accepted baseline identity")
    return value


def consumer_pins(root, head):
    tree, names = b.tree_blobs(root, head), ORIGINAL_CONSUMER + ADDITIONS
    b.require(len(names) == len(set(names)) and all(name in tree for name in names), "consumer source inventory")
    return {name: tree[name] for name in names}


def check_source_reuse(root, head, certificate, hash_file=b.sha256_file):
    preserve_accepted_source(root, head)
    source = b.source_snapshot(root, head, hash_file)
    frozen = certificate["current_source"]["frozen"]
    b.require(all(source["frozen"].get(p) == row for p, row in frozen.items()), "frozen Q1 source changed")
    b.require(set(source["frozen"]) - set(frozen) == set(ADDITIONS), "unregistered additive source scope")
    pins = {p: row["blob"] for p, row in source["unqualified_consumer"].items()}
    pins.update({p: source["frozen"][p]["blob"] for p in ADDITIONS})
    b.require(pins == consumer_pins(root, head), "consumer source pins differ")
    return source


def direct_inputs(root, hash_file=b.sha256_file):
    root = Path(root).resolve()
    # Acquire hashes/read leases before semantic parsing, including the archive.
    rows = [b.descriptor(root, root / PREPARED_DIRECTORY / name, "c360-prepared-corpus:" + name, hash_file)
            for name in PREPARED_FILES]
    data_spec().load_prepared(root / PREPARED_DIRECTORY, verify=True)
    return b.verify_direct_inputs(root, rows, hash_file)


def folder_contract(root, folder):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    b.require(folder.parent == root / "runs" and re.fullmatch(RUN_PREFIX + r"[0-9a-f]{32}", folder.name),
              "registered unique C360 folder required")
    for path in (root / "runs", root / ATTEMPT_DIRECTORY, folder):
        b.require(not path.is_symlink() and not (hasattr(path, "is_junction") and path.is_junction()),
                  "link/junction in C360 attempt path")
    return folder


def attempt_path(root, head):
    b.require(type(head) is str and b.HEX40.fullmatch(head), "invalid attempt HEAD")
    return Path(root).resolve() / ATTEMPT_DIRECTORY / (head + ".json")


def no_prior_attempt(root):
    b.require(not (Path(root) / ATTEMPT_DIRECTORY).exists(), "existing C360 attempt; review before any retry")


def preflight(root, head, folder):
    root = Path(root).resolve()
    folder = folder_contract(root, folder)
    reviewed = active_guard(root, head)
    no_prior_attempt(root)
    b.require(not folder.exists(), "C360 output folder already exists")
    identity = b.native_runtime_identity()
    b.require(Path(sys.executable).resolve() == (root / ".venv-py31315/Scripts/python.exe").resolve(),
              "registered project interpreter required")
    certificate = accepted_certificate(root)
    b.require(b.canonical_bytes(identity) == b.canonical_bytes(certificate["runtime"]["identity"]),
              "qualified runtime identity changed")
    source = check_source_reuse(root, head, certificate)
    parent = accepted_parent(root, head)
    # A network/cache/preparation failure happens before the durable attempt claim.
    emit("c360_data_prepare", dict(status="START", directory=PREPARED_DIRECTORY, scientific_executed=False))
    data_spec().prepare_data(root / PREPARED_DIRECTORY, allow_download=True)
    inputs = direct_inputs(root)
    active_guard(root, head)
    b.require(b.source_snapshot(root, head) == source, "source changed during data preparation")
    no_prior_attempt(root)
    emit("c360_data_prepare", dict(status="PASS", files=len(inputs), scientific_executed=False))
    return dict(reviewed_source_head=reviewed, runtime_identity_sha256=b.digest(identity),
                source_sha256=b.digest(source), direct_inputs_sha256=b.digest(inputs),
                certificate_sha256=CERTIFICATE_SHA, accepted_parent_sha256=b.digest(parent))


def claim_attempt(root, head, folder):
    root, folder = Path(root).resolve(), folder_contract(root, folder)
    no_prior_attempt(root)
    b.require(not folder.exists(), "C360 output folder already exists")
    (root / ATTEMPT_DIRECTORY).mkdir(parents=True, exist_ok=False)
    marker = dict(schema="fold-c360-attempt-v1", experiment_id=EXPERIMENT_ID, revision=EXECUTION_REVISION,
                  invocation_head=head, folder=folder.relative_to(root).as_posix(),
                  certificate_sha256=CERTIFICATE_SHA, automatic_retry=False)
    b.write_new_json(attempt_path(root, head), marker)
    folder.mkdir(exist_ok=False)
    return marker


def check_attempt(root, head, folder):
    folder = folder_contract(root, folder)
    marker = b.read_json(b.regular_path(root, attempt_path(root, head).relative_to(Path(root).resolve()).as_posix()))
    expected = dict(schema="fold-c360-attempt-v1", experiment_id=EXPERIMENT_ID, revision=EXECUTION_REVISION,
                    invocation_head=head, folder=folder.relative_to(Path(root).resolve()).as_posix(),
                    certificate_sha256=CERTIFICATE_SHA, automatic_retry=False)
    b.require(marker == expected and folder.is_dir(), "C360 reserved attempt binding")
    return marker


def loaded_groups():
    result = []
    for name in TEST_MODULES:
        tests = list(shared.flatten(unittest.defaultTestLoader.loadTestsFromName(name)))
        b.require(tests and all(type(test).__module__ == name for test in tests), "actual C360 module loader")
        result.append(dict(module=name, test_ids=[test.id() for test in tests]))
    return result


def build_plan(head):
    groups = loaded_groups()
    plan = dict(schema="fold-c360-tests-v1", invocation_head=head, registration_sha256=REGISTRATION_SHA,
                groups=groups, test_ids_sha256=b.digest([tid for group in groups for tid in group["test_ids"]]))
    validate_plan(plan)
    return plan


def validate_plan(plan):
    validate_registration()
    b.require(type(plan) is dict and set(plan) == {"schema", "invocation_head", "registration_sha256", "groups", "test_ids_sha256"}
              and plan["schema"] == "fold-c360-tests-v1" and b.HEX40.fullmatch(plan["invocation_head"])
              and plan["registration_sha256"] == REGISTRATION_SHA, "C360 test plan identity")
    b.require(plan["groups"] == loaded_groups() and [g["module"] for g in plan["groups"]] == list(TEST_MODULES),
              "C360 actual module inventory")
    ids = [tid for group in plan["groups"] for tid in group["test_ids"]]
    b.require(ids and len(ids) == len(set(ids)) and b.digest(ids) == plan["test_ids_sha256"], "C360 ordered test identity")
    return ids


def fresh_command(root, folder, head, mode, context_sha, *, index=None, plan_sha=None):
    b.require(mode in ("module", "science", "verify") and b.HEX64.fullmatch(context_sha), "fresh worker identity")
    cache = Path(folder) / "unused-bytecode" / (mode + "-" + str(index))
    args = [sys.executable, "-I", "-B", "-X", "faulthandler", "-X", "pycache_prefix=" + str(cache),
            "-u", str(Path(root) / "tools/c360_execution.py"), "--root", str(root), "--folder", str(folder),
            "--expected-head", head, "--mode", mode, "--context-sha256", context_sha]
    if mode == "module":
        b.require(type(index) is int and index >= 0 and b.HEX64.fullmatch(plan_sha), "fresh module index/hash")
        args += ["--module-index", str(index), "--plan-sha256", plan_sha]
    else:
        b.require(index is None and plan_sha is None, "module arguments on non-module worker")
    return args


def worker_context(root, folder, head, context_sha):
    active_guard(root, head)
    check_attempt(root, head, folder)
    b.require(type(context_sha) is str and b.HEX64.fullmatch(context_sha), "worker context hash")
    path = Path(folder) / "context.json"
    b.require(b.sha256_file(path) == context_sha, "worker context bytes changed")
    value = b.read_json(path)
    b.require(value["schema"] == "fold-c360-context-v1" and value["invocation_head"] == head
              and value["registration"] == registration() and value["certificate_sha256"] == CERTIFICATE_SHA
              and b.digest(value) == context_sha, "C360 worker context binding")
    identity = shared.phase_identity(head)
    b.require(identity["runtime_identity_sha256"] == b.digest(value["runtime"]["identity"])
              and b.source_snapshot(root, head) == value["source"]
              and b.tree_blobs(root, head) == value["source_pins"], "C360 worker source/runtime changed")
    b.require(direct_inputs(root) == value["direct_inputs"]
              and accepted_parent(root, head) == value["accepted_parent"], "C360 worker inputs changed")
    return value, identity


def marker(logfile, name, expected):
    prefix = name + " = "
    rows = [b.strict_loads(s[len(prefix):]) for s in Path(logfile).read_text(encoding="utf-8").splitlines()
            if s.startswith(prefix)]
    b.require(rows == [expected], "C360 unique log marker: " + name)


def module_worker(root, folder, head, context_sha, index, plan_sha):
    context, identity = worker_context(root, folder, head, context_sha)
    path = Path(folder) / "current/plan.json"
    b.require(b.sha256_file(path) == plan_sha, "current plan bytes changed")
    plan = b.read_json(path)
    validate_plan(plan)
    b.require(plan["invocation_head"] == head and b.digest(plan) == plan_sha
              and type(index) is int and 0 <= index < len(plan["groups"]), "module index/plan binding")
    group = plan["groups"][index]
    event = dict(index=index, module=group["module"], context_sha256=context_sha, **identity)
    emit("c360_module_begin", event)
    result = shared.execute_tests(group["module"], group["test_ids"], historical=False)
    b.check_test_result(result, group["test_ids"])
    b.require(b.source_snapshot(root, head) == context["source"] and shared.phase_identity(head) == identity,
              "source/runtime changed during current contracts")
    active_guard(root, head)
    receipt = dict(schema="fold-c360-module-v1", invocation_head=head, context_sha256=context_sha,
                   plan_sha256=plan_sha, index=index, module=group["module"], identity=identity, result=result)
    b.write_new_json(Path(folder) / "current" / f"module-{index:03d}.json", receipt)
    emit("c360_module_complete", event)


def validate_module_proof(record, group, plan, plan_sha, index, launcher, logfile, context_sha, runtime):
    b.require(type(record) is dict and set(record) == {"schema", "invocation_head", "context_sha256", "plan_sha256",
              "index", "module", "identity", "result"} and record["schema"] == "fold-c360-module-v1"
              and record["invocation_head"] == plan["invocation_head"] and record["context_sha256"] == context_sha
              and record["plan_sha256"] == plan_sha and type(record["index"]) is int and record["index"] == index
              and record["module"] == group["module"], "current module proof binding")
    relation = shared.check_phase_identity(record["identity"], plan["invocation_head"], runtime, launcher)
    b.check_test_result(record["result"], group["test_ids"])
    event = dict(index=index, module=group["module"], context_sha256=context_sha, **record["identity"])
    marker(logfile, "c360_module_begin", event)
    marker(logfile, "c360_module_complete", event)
    return relation


def execute_current_tests(root, folder, head, context, context_sha):
    target = Path(folder) / "current"
    target.mkdir()
    plan, proofs = build_plan(head), []
    ids = validate_plan(plan)
    b.write_new_json(target / "plan.json", plan)
    plan_sha = b.sha256_file(target / "plan.json")
    for index, group in enumerate(plan["groups"]):
        active_guard(root, head)
        emit("c360_test_progress", dict(module=group["module"], index=index, modules=len(plan["groups"]), tests=len(ids)))
        logfile = target / f"module-{index:03d}.log"
        launcher = shared.run_logged(root, fresh_command(root, folder, head, "module", context_sha,
                                    index=index, plan_sha=plan_sha), logfile, "C360-contract:" + group["module"],
                                    timeout=MODULE_TIMEOUT_SECONDS)
        path = target / f"module-{index:03d}.json"
        record = b.read_json(path)
        relation = validate_module_proof(record, group, plan, plan_sha, index, launcher, logfile, context_sha, context["runtime"])
        b.require(b.sha256_file(path) == b.digest(record), "current receipt canonical bytes")
        proofs.append(dict(index=index, launcher_pid=launcher, pid=record["identity"]["pid"],
                           parent_pid=record["identity"]["parent_pid"], process_relation=relation, exit_code=0,
                           receipt_sha256=b.sha256_file(path), log_sha256=b.sha256_file(logfile)))
    result = dict(schema="fold-c360-test-evidence-v1", plan=plan, tests=len(ids), modules=len(proofs), successful=True, proofs=proofs)
    b.write_new_json(target / "evidence.json", result)
    return result


def verify_current_tests(folder, evidence, context, context_sha, hash_file=b.sha256_file):
    plan, target = evidence["plan"], Path(folder) / "current"
    ids = validate_plan(plan)
    b.require(plan["invocation_head"] == context["invocation_head"] and b.read_json(target / "plan.json") == plan
              and b.read_json(target / "evidence.json") == evidence, "saved test plan/evidence content")
    plan_sha = hash_file(target / "plan.json")
    b.require(plan_sha == b.digest(plan) and hash_file(target / "evidence.json") == b.digest(evidence)
              and evidence["schema"] == "fold-c360-test-evidence-v1"
              and len(evidence["proofs"]) == len(plan["groups"]), "saved test evidence inventory")
    succeeded = []
    for index, (group, proof) in enumerate(zip(plan["groups"], evidence["proofs"], strict=True)):
        path, logfile = target / f"module-{index:03d}.json", target / f"module-{index:03d}.log"
        b.require(hash_file(path) == proof["receipt_sha256"] and hash_file(logfile) == proof["log_sha256"], "saved test proof bytes")
        record = b.read_json(path)
        b.require(b.digest(record) == proof["receipt_sha256"], "saved module canonical bytes")
        relation = validate_module_proof(record, group, plan, plan_sha, index, proof["launcher_pid"], logfile, context_sha, context["runtime"])
        b.require(type(proof["index"]) is int and proof["index"] == index and type(proof["exit_code"]) is int
                  and proof["exit_code"] == 0 and proof["process_relation"] == relation
                  and proof["pid"] == record["identity"]["pid"] and proof["parent_pid"] == record["identity"]["parent_pid"],
                  "saved module process binding")
        succeeded.extend(record["result"]["success_ids"])
    b.require(succeeded == ids and evidence["tests"] == len(ids) and evidence["modules"] == len(plan["groups"])
              and evidence["successful"] is True, "complete current test successes")


@contextlib.contextmanager
def saved_only():
    import torch
    from unittest.mock import patch
    def denied(*args, **kwargs):
        raise ValueError("C360 saved verifier forbids model work and torch checkpoint I/O")
    with contextlib.ExitStack() as stack:
        for owner, name in ((torch.nn.Module, "__init__"), (torch.nn.Module, "__call__"),
                            (torch, "load"), (torch, "save"), (torch.Tensor, "backward"),
                            (torch.autograd, "backward"), (torch.optim.Optimizer, "__init__")):
            stack.enter_context(patch.object(owner, name, denied))
        yield


@contextlib.contextmanager
def training_scope():
    """Observe native paired-arm owners, effective Adam settings and actual core calls."""
    import torch
    from unittest.mock import patch
    api = model_spec()
    cls, core_cls = api.CausalByteCoreComparison, api.HighPrecisionFixedRoutingCore
    models, parameters, optimizers, optimizer_owners, core_owners = [], {}, [], {}, {}
    result = dict(policy=TRAINING_POLICY, model_instances=[], optimizers=[], optimizer_updates=0,
                  backward_calls=0, training_forwards=0, evaluation_forwards=0, core_calls=0,
                  training_core_calls=0, evaluation_core_calls=0,
                  torch_checkpoint_reads=0, torch_checkpoint_writes=0, parent_models_loaded=0)
    init, forward, core_forward = cls.__init__, cls.forward, core_cls.forward
    optimizer_init, add_group = torch.optim.Optimizer.__init__, torch.optim.Optimizer.add_param_group
    step, backward = torch.optim.Adam.step, torch.autograd.backward

    def register(model, seed, arm, config=None):
        b.require(type(seed) is int and seed in SEEDS and arm in ARMS and len(models) < MODEL_CONSTRUCTIONS,
                  "registered model construction budget")
        b.require(config is None or getattr(config, "fixture", None) is False,
                  "software fixture forbidden in native training scope")
        init(model, seed, arm, config=config)
        owned = tuple(model.parameters())
        b.require(owned and all(p.device.type == "cpu" and p.dtype == torch.float64
                  and bool(torch.isfinite(p).all()) and id(p) not in parameters for p in owned)
                  and sum(p.numel() for p in owned) == PARAMETERS[arm], "new finite CPU-float64 arm parameters")
        owner = len(models)
        models.append(model)
        for p in owned:
            parameters[id(p)] = (p, owner)
        if arm == "core64":
            b.require(type(model.core) is core_cls and id(model.core) not in core_owners,
                      "independent immutable core owner")
            core_owners[id(model.core)] = owner
        result["model_instances"].append(dict(index=owner, seed=seed, arm=arm,
            parameters=sum(p.numel() for p in owned), training_forwards=0, evaluation_forwards=0, core_calls=0))

    def owner_of(items):
        b.require(items and len({id(p) for p in items}) == len(items)
                  and all(id(p) in parameters and parameters[id(p)][0] is p and p.requires_grad
                          and p.device.type == "cpu" and p.dtype == torch.float64 for p in items),
                  "optimizer has foreign or non-float64 parameters")
        owners = {parameters[id(p)][1] for p in items}
        b.require(len(owners) == 1, "optimizer mixes owners")
        owner = next(iter(owners))
        b.require({id(p) for p in items} == {id(p) for p in models[owner].parameters()},
                  "optimizer omits owner parameters")
        return owner

    def settings(group):
        b.require(group["lr"] == 0.003 and group["betas"] == (0.9, 0.999) and group["eps"] == 1e-8
                  and group["weight_decay"] == 0 and group["amsgrad"] is False and group["maximize"] is False
                  and group["foreach"] is False and group["capturable"] is False
                  and group["differentiable"] is False and group["fused"] is None,
                  "registered Adam settings changed")

    def create_optimizer(optimizer, params, defaults):
        b.require(type(optimizer) is torch.optim.Adam and len(optimizers) < TRAINED_OWNERS,
                  "registered Adam owner budget")
        supplied = list(params)
        groups = [dict(g, params=list(g["params"])) for g in supplied] if supplied and isinstance(supplied[0], dict) else None
        items = [p for g in groups for p in g["params"]] if groups is not None else supplied
        owner = owner_of(items)
        seed, arm = result["model_instances"][owner]["seed"], result["model_instances"][owner]["arm"]
        b.require((seed, arm) not in {(r["seed"], r["arm"]) for r in result["optimizers"]},
                  "one optimizer per fitted seed and arm")
        optimizer_owners[id(optimizer)] = (owner, len(optimizers))
        optimizers.append(optimizer)
        optimizer_init(optimizer, groups if groups is not None else supplied, defaults)
        for g in optimizer.param_groups:
            settings(g)
        result["optimizers"].append(dict(index=len(optimizers)-1, model_instance=owner,
                                       seed=seed, arm=arm, updates=0))

    def guarded_add_group(optimizer, group):
        b.require(id(optimizer) in optimizer_owners and type(group) is dict and "params" in group,
                  "unowned Adam parameter group")
        items = list(group["params"])
        owner, _ = optimizer_owners[id(optimizer)]
        b.require(items and all(id(p) in parameters and parameters[id(p)][0] is p and parameters[id(p)][1] == owner for p in items),
                  "foreign parameter group")
        return add_group(optimizer, dict(group, params=items))

    def guarded_step(optimizer, *args, **kwargs):
        b.require(id(optimizer) in optimizer_owners, "unowned Adam step")
        owner, index = optimizer_owners[id(optimizer)]
        b.require(owner_of([p for g in optimizer.param_groups for p in g["params"]]) == owner
                  and result["optimizers"][index]["updates"] < STEPS
                  and result["backward_calls"] == result["optimizer_updates"] + 1,
                  "Adam owner/update/backward budget")
        for g in optimizer.param_groups:
            settings(g)
        value = step(optimizer, *args, **kwargs)
        next_step = result["optimizers"][index]["updates"] + 1
        for p in models[owner].parameters():
            state = optimizer.state[p]
            b.require(int(state["step"].item()) == next_step and bool(torch.isfinite(p).all())
                      and all(state[k].dtype == torch.float64 and state[k].device.type == "cpu"
                              and state[k].shape == p.shape and bool(torch.isfinite(state[k]).all())
                              for k in ("exp_avg", "exp_avg_sq")), "finite Adam continuation state")
        result["optimizers"][index]["updates"] += 1
        result["optimizer_updates"] += 1
        return value

    def counted_core(core, *args, **kwargs):
        b.require(id(core) in core_owners, "unowned core forward")
        owner = core_owners[id(core)]
        model = models[owner]
        b.require(model.arm == "core64" and core is model.core, "registered candidate core identity")
        value = core_forward(core, *args, **kwargs)
        b.require(isinstance(value, torch.Tensor) and value.dtype == torch.float64
                  and value.device.type == "cpu" and bool(torch.isfinite(value).all()), "finite CPU-float64 core output")
        result["core_calls"] += 1
        result["model_instances"][owner]["core_calls"] += 1
        name = "training_core_calls" if torch.is_grad_enabled() and model.training else "evaluation_core_calls"
        result[name] += 1
        return value

    def counted_forward(model, *args, **kwargs):
        owner = next((i for i, m in enumerate(models) if m is model), None)
        b.require(owner is not None, "unowned model forward")
        b.require(args and isinstance(args[0], torch.Tensor) and args[0].dtype == torch.int64 and args[0].device.type == "cpu",
                  "model input must be CPU int64 tokens")
        previous_core = result["model_instances"][owner]["core_calls"]
        value = forward(model, *args, **kwargs)
        logits = value[0]
        b.require(tuple(logits.shape) == (*args[0].shape, 259) and logits.dtype == torch.float64
                  and logits.device.type == "cpu" and bool(torch.isfinite(logits).all()),
                  "model produced non-float64/nonfinite logits")
        b.require(result["model_instances"][owner]["core_calls"] - previous_core
                  == (2 if model.arm == "core64" else 0), "actual per-forward core call count")
        name = "training_forwards" if torch.is_grad_enabled() and model.training else "evaluation_forwards"
        result[name] += 1
        result["model_instances"][owner][name] += 1
        return value

    def counted_backward(*args, **kwargs):
        b.require(result["backward_calls"] < TRAINING_UPDATES, "backward budget exceeded")
        value = backward(*args, **kwargs)
        result["backward_calls"] += 1
        return value

    def denied_checkpoint(*args, **kwargs):
        raise ValueError("C360 uses its registered JSON ABI; torch.load/save is forbidden")

    with patch.object(cls, "__init__", register), patch.object(cls, "forward", counted_forward), \
         patch.object(core_cls, "forward", counted_core), \
         patch.object(torch.optim.Optimizer, "__init__", create_optimizer), \
         patch.object(torch.optim.Optimizer, "add_param_group", guarded_add_group), \
         patch.object(torch.optim.Adam, "step", guarded_step), patch.object(torch.autograd, "backward", counted_backward), \
         patch.object(torch, "load", denied_checkpoint), patch.object(torch, "save", denied_checkpoint):
        yield result


def validate_training_scope(record):
    instances, optimizers = record["model_instances"], record["optimizers"]
    pairs = {(seed, arm) for seed in SEEDS for arm in ARMS}
    b.require(record["policy"] == TRAINING_POLICY and len(instances) == MODEL_CONSTRUCTIONS
              and Counter((row["seed"], row["arm"]) for row in instances) == Counter({p: 3 for p in pairs})
              and len(optimizers) == TRAINED_OWNERS
              and {(row["seed"], row["arm"]) for row in optimizers} == pairs
              and [row["index"] for row in instances] == list(range(MODEL_CONSTRUCTIONS))
              and [row["index"] for row in optimizers] == list(range(TRAINED_OWNERS))
              and all(row["parameters"] == PARAMETERS[row["arm"]] and row["evaluation_forwards"] == 30
                      and row["training_forwards"] in (0, STEPS)
                      and row["core_calls"] == (2 * (row["training_forwards"] + row["evaluation_forwards"])
                                                if row["arm"] == "core64" else 0) for row in instances)
              and all(row["updates"] == STEPS and type(row["model_instance"]) is int
                      and 0 <= row["model_instance"] < MODEL_CONSTRUCTIONS
                      and (instances[row["model_instance"]]["seed"], instances[row["model_instance"]]["arm"])
                          == (row["seed"], row["arm"])
                      and instances[row["model_instance"]]["training_forwards"] == STEPS for row in optimizers)
              and record["optimizer_updates"] == record["backward_calls"] == record["training_forwards"] == TRAINING_UPDATES
              and sum(row["training_forwards"] for row in instances) == TRAINING_UPDATES
              and record["evaluation_forwards"] == sum(row["evaluation_forwards"] for row in instances) == EVALUATION_FORWARDS
              and record["core_calls"] == sum(row["core_calls"] for row in instances) == CORE_CALLS
              and record["training_core_calls"] == 3072 and record["evaluation_core_calls"] == 540
              and record["torch_checkpoint_reads"] == record["torch_checkpoint_writes"] == record["parent_models_loaded"] == 0,
              "actual C360 model/optimizer/training/core work differs")


def validate_scientific_summary(summary, context):
    required = {"schema", "experiment_id", "stage", "revision", "invocation_head", "source_pins_sha256",
                "status", "scientific_execution_valid", "test_fixture", "work", "metrics", "gate", "artifacts"}
    b.require(type(summary) is dict and required <= set(summary)
              and summary["schema"] == "fold-c360-validation-summary-v1" and summary["experiment_id"] == EXPERIMENT_ID
              and summary["stage"] == STAGE and summary["revision"] == EXECUTION_REVISION
              and summary["invocation_head"] == context["invocation_head"]
              and summary["source_pins_sha256"] == b.digest(context["source_pins"])
              and summary["scientific_execution_valid"] is True and summary["test_fixture"] is False
              and summary["status"] in ("PASS", "FAIL"), "native science summary identity")
    b.require(summary["specification_sha256"] == b.digest(evidence_spec().specification())
              and summary["data_manifest_sha256"] == data_spec().EXPECTED_MANIFEST_SHA256
              and summary["gate_f_candidate"] is False and summary["production_adoption"] is False
              and summary["parent_models_loaded"] == summary["memory_sessions_executed"] == 0
              and type(summary["gate"]["passed"]) is bool
              and summary["status"] == ("PASS" if summary["gate"]["passed"] else "FAIL"),
              "native specification/data/status/claim binding")
    b.require(len(b.canonical_bytes(summary)) <= MAX_PUBLIC_SUMMARY_BYTES, "public science summary budget")
    return summary


def output_inventory(root, folder, hash_file=b.sha256_file):
    directory = Path(folder) / "science"
    manifest_path = b.regular_path(root, (directory / "artifacts-manifest.json").relative_to(Path(root).resolve()).as_posix())
    manifest_sha = hash_file(manifest_path)
    inventory = b.read_json(manifest_path)
    b.require(type(inventory) is dict and inventory.get("schema") == "fold-c360-artifacts-v1"
              and type(inventory.get("files")) is list and inventory["files"], "science artifact inventory")
    rows = list(inventory["files"])
    names = [row["path"] for row in rows]
    b.require(len(names) == len(set(names)) and all(b.safe_relative(p) == p and "/" not in p for p in names)
              and not {"artifacts-manifest.json", "validation-summary.json"} & set(names), "science output names")
    for row in rows:
        b.require(set(row) == {"path", "sha256", "bytes"} and type(row["bytes"]) is int and row["bytes"] > 0,
                  "science artifact descriptor")
        path = b.regular_path(root, (directory / row["path"]).relative_to(Path(root).resolve()).as_posix())
        b.require(path.stat().st_size == row["bytes"] and hash_file(path) == row["sha256"], "science output bytes changed")
    rows.append(dict(path="artifacts-manifest.json", sha256=manifest_sha, bytes=manifest_path.stat().st_size))
    path = b.regular_path(root, (directory / "validation-summary.json").relative_to(Path(root).resolve()).as_posix())
    rows.append(dict(path="validation-summary.json", sha256=hash_file(path), bytes=path.stat().st_size))
    b.require({p.name for p in directory.iterdir()} == {row["path"] for row in rows}, "unregistered science output file")
    b.require(sum(row["bytes"] for row in rows) <= MAX_SCIENCE_OUTPUT_BYTES,
              "complete science output byte budget exceeded")
    return rows


def science_worker(root, folder, head, context_sha):
    context, identity = worker_context(root, folder, head, context_sha)
    event = dict(context_sha256=context_sha, **identity)
    emit("c360_science_begin", event)
    emit("scientific_executed", True)
    started = time.monotonic()
    with training_scope() as training:
        summary = science_spec().run(Path(folder) / "science", Path(root) / PREPARED_DIRECTORY,
                    invocation_head=head, source_pins_sha256=b.digest(context["source_pins"]), emit=print)
    validate_training_scope(training)
    validate_scientific_summary(summary, context)
    b.require(training["evaluation_forwards"] + training["training_forwards"] == summary["work"]["model_forwards"]
              and training["core_calls"] == summary["work"]["core_calls"],
              "native observed forwards differ from saved work")
    outputs = output_inventory(root, folder)
    b.require(b.source_snapshot(root, head) == context["source"] and shared.phase_identity(head) == identity
              and direct_inputs(root) == context["direct_inputs"], "science source/runtime/direct inputs changed")
    active_guard(root, head)
    receipt = dict(schema="fold-c360-science-receipt-v1", invocation_head=head, context_sha256=context_sha,
                   registration_sha256=REGISTRATION_SHA, identity=identity, training_scope=training,
                   outputs=outputs, summary=summary, seconds=round(time.monotonic()-started, 6))
    receipt_path = Path(folder) / "science-receipt.json"
    b.write_new_json(receipt_path, receipt)
    emit("c360_science_receipt_closed", dict(bytes=receipt_path.stat().st_size, sha256=b.sha256_file(receipt_path)))
    emit("c360_science_complete", event)
    emit("c360_science_result", dict(scientific_status=summary["status"], optimizer_updates=training["optimizer_updates"]))


def validate_science_proof(root, folder, record, proof, context, context_sha, hash_file=b.sha256_file):
    b.require(record["schema"] == "fold-c360-science-receipt-v1" and record["invocation_head"] == context["invocation_head"]
              and record["context_sha256"] == context_sha and record["registration_sha256"] == REGISTRATION_SHA
              and type(proof["exit_code"]) is int and proof["exit_code"] == 0, "science process proof binding")
    relation = shared.check_phase_identity(record["identity"], context["invocation_head"], context["runtime"], proof["launcher_pid"])
    b.require(proof["process_relation"] == relation
              and hash_file(Path(folder)/"science-receipt.json") == proof["receipt_sha256"] == b.digest(record)
              and hash_file(Path(folder)/"science.log") == proof["log_sha256"], "closed science proof bytes")
    event = dict(context_sha256=context_sha, **record["identity"])
    marker(Path(folder)/"science.log", "c360_science_begin", event)
    marker(Path(folder)/"science.log", "c360_science_complete", event)
    receipt_bytes = len(b.canonical_bytes(record))
    b.require((Path(folder)/"science-receipt.json").stat().st_size == receipt_bytes, "closed science receipt canonical length")
    marker(Path(folder)/"science.log", "c360_science_receipt_closed",
           dict(bytes=receipt_bytes, sha256=b.digest(record)))
    validate_training_scope(record["training_scope"])
    b.require(record["training_scope"]["evaluation_forwards"] + record["training_scope"]["training_forwards"]
              == record["summary"]["work"]["model_forwards"]
              and record["training_scope"]["core_calls"] == record["summary"]["work"]["core_calls"], "saved observed forward work differs")
    b.require(record["outputs"] == output_inventory(root, folder, hash_file), "science artifact inventory changed")
    return validate_scientific_summary(record["summary"], context)


def run_science(root, folder, head, context, context_sha):
    logfile = Path(folder)/"science.log"
    launcher = shared.run_logged(root, fresh_command(root, folder, head, "science", context_sha), logfile,
                                 "C360-causal-byte-training", timeout=PHASE_TIMEOUT_SECONDS)
    path = Path(folder)/"science-receipt.json"
    record = b.read_json(path)
    relation = shared.check_phase_identity(record["identity"], head, context["runtime"], launcher)
    proof = dict(launcher_pid=launcher, process_relation=relation, exit_code=0,
                 receipt_sha256=b.sha256_file(path), log_sha256=b.sha256_file(logfile))
    validate_science_proof(root, folder, record, proof, context, context_sha)
    # The child relay has closed; no heartbeat writer can splice this full JSON line.
    emit("c360_science_receipt_record", record)
    return record, proof


def validate_candidate(value):
    validate_registration()
    b.require(value["schema"] == "fold-c360-execution-candidate-v1" and value["experiment_id"] == EXPERIMENT_ID
              and value["stage"] == STAGE and value["revision"] == EXECUTION_REVISION
              and value["registration_sha256"] == REGISTRATION_SHA and value["certificate_sha256"] == CERTIFICATE_SHA,
              "C360 candidate identity")
    return value


def verify_worker(root, folder, head, context_sha):
    context, identity = worker_context(root, folder, head, context_sha)
    started = time.monotonic()
    with shared.locked_cache(root, folder, "c360-independent") as cache:
        candidate_path = Path(folder)/"execution-candidate.json"
        candidate_sha = cache.sha(candidate_path)
        candidate = validate_candidate(b.read_json(candidate_path))
        b.require(candidate_sha == b.digest(candidate) and candidate["context_sha256"] == context_sha
                  and candidate["invocation_head"] == head and cache.sha(Path(folder)/"context.json") == context_sha,
                  "candidate/context byte binding")
        certificate = b.load_verified_baseline(root, Path(root)/CERTIFICATE_PATH, CERTIFICATE_SHA,
            expected_head=head, allowed_additions=ADDITIONS, consumer_source_pins=consumer_pins(root, head), hash_file=cache.sha)
        source = check_source_reuse(root, head, certificate, cache.sha)
        b.require(source == context["source"] and certificate["runtime"] == context["runtime"]
                  and b.tree_blobs(root, head) == context["source_pins"]
                  and direct_inputs(root, cache.sha) == context["direct_inputs"]
                  and accepted_parent(root, head, cache.sha) == context["accepted_parent"], "independent context closure")
        verify_current_tests(folder, candidate["current_tests"], context, context_sha, cache.sha)
        record = b.read_json(Path(folder)/"science-receipt.json")
        observed = validate_science_proof(root, folder, record, candidate["science_proof"], context, context_sha, cache.sha)
        with saved_only():
            rebuilt = evidence_spec().validate_saved(Path(folder)/"science", Path(root)/PREPARED_DIRECTORY, hash_file=cache.sha)
        validate_scientific_summary(rebuilt, context)
        b.require(rebuilt == observed == candidate["science_summary"], "independent saved science reconstruction differs")
        b.require(shared.phase_identity(head) == identity, "independent verifier runtime changed")
    active_guard(root, head)
    receipt = dict(schema="fold-c360-independent-v1", status="PASS", invocation_head=head,
                   candidate_sha256=candidate_sha, context_sha256=context_sha, identity=identity,
                   model_constructions=0, model_forwards=0, saved_reconstruction=True,
                   seconds=round(time.monotonic()-started, 6))
    b.write_new_json(Path(folder)/"independent-verification.json", receipt)
    emit("c360_independent_verifier", receipt)


def finalize_envelope(candidate, receipt, launcher):
    validate_candidate(candidate)
    b.require(receipt["schema"] == "fold-c360-independent-v1" and receipt["status"] == "PASS"
              and receipt["invocation_head"] == candidate["invocation_head"]
              and receipt["candidate_sha256"] == b.digest(candidate)
              and receipt["context_sha256"] == candidate["context_sha256"]
              and type(receipt["model_constructions"]) is int and receipt["model_constructions"] == 0
              and type(receipt["model_forwards"]) is int and receipt["model_forwards"] == 0
              and receipt["saved_reconstruction"] is True, "independent verifier binding")
    identity = receipt["identity"]
    b.require(identity["invocation_head"] == candidate["invocation_head"]
              and identity["runtime_identity_sha256"] == candidate["runtime_identity_sha256"], "independent verifier runtime")
    relation = b.process_relation(launcher, identity["pid"], identity["parent_pid"])
    return dict(schema="fold-c360-execution-envelope-v1", experiment_id=EXPERIMENT_ID,
                invocation_head=candidate["invocation_head"], revision=EXECUTION_REVISION,
                scientific_status=candidate["science_summary"]["status"], scientific_execution_valid=True,
                candidate_sha256=b.digest(candidate), context_sha256=candidate["context_sha256"],
                registration_sha256=REGISTRATION_SHA, certificate_sha256=CERTIFICATE_SHA,
                runtime_identity_sha256=candidate["runtime_identity_sha256"],
                independent_verification=dict(receipt, launcher_pid=launcher, process_relation=relation),
                gate_f_candidate=False, production_adoption=False)


def run(root, folder, head):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    reviewed = active_guard(root, head)
    check_attempt(root, head, folder)
    b.write_new_json(folder/"execution-started.json", dict(invocation_head=head, experiment_id=EXPERIMENT_ID))
    times = {}
    with shared.locked_cache(root, folder, "c360-execution") as cache:
        started = time.monotonic()
        certificate = b.load_verified_baseline(root, root/CERTIFICATE_PATH, CERTIFICATE_SHA,
            expected_head=head, allowed_additions=ADDITIONS, consumer_source_pins=consumer_pins(root, head), hash_file=cache.sha)
        source = check_source_reuse(root, head, certificate, cache.sha)
        inputs, parent = direct_inputs(root, cache.sha), accepted_parent(root, head, cache.sha)
        context = dict(schema="fold-c360-context-v1", invocation_head=head, reviewed_source_head=reviewed,
                       registration=registration(), certificate_sha256=CERTIFICATE_SHA, source=source,
                       source_pins=b.tree_blobs(root, head), runtime=certificate["runtime"], direct_inputs=inputs, accepted_parent=parent)
        b.write_new_json(folder/"context.json", context)
        context_sha = cache.sha(folder/"context.json")
        times["baseline_source_runtime_and_data"] = round(time.monotonic()-started, 6)
        emit("c360_baseline_reuse", dict(historical_tests=7010, shared_tests=80, tests_reexecuted=False,
             certificate_sha256=CERTIFICATE_SHA, runtime_files=len(certificate["runtime"]["inventory"]["files"]),
             direct_inputs=inputs, accepted_parent=parent))
        started = time.monotonic()
        tests = execute_current_tests(root, folder, head, context, context_sha)
        times["current_contracts"] = round(time.monotonic()-started, 6)
        started = time.monotonic()
        science, proof = run_science(root, folder, head, context, context_sha)
        times["science"] = round(time.monotonic()-started, 6)
        candidate = dict(schema="fold-c360-execution-candidate-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
            revision=EXECUTION_REVISION, invocation_head=head, context_sha256=context_sha,
            registration_sha256=REGISTRATION_SHA, certificate_sha256=CERTIFICATE_SHA,
            runtime_identity_sha256=b.digest(context["runtime"]["identity"]), accepted_parent=parent,
            current_tests=tests, science_proof=proof, science_summary=science["summary"], phase_seconds=times)
        validate_candidate(candidate)
        b.write_new_json(folder/"execution-candidate.json", candidate)
        candidate_sha = cache.sha(folder/"execution-candidate.json")
        b.require(candidate_sha == b.digest(candidate), "candidate canonical bytes")
        launcher = shared.run_logged(root, fresh_command(root, folder, head, "verify", context_sha),
                    folder/"independent-verification.log", "C360-independent-verifier", timeout=PHASE_TIMEOUT_SECONDS)
        receipt = b.read_json(folder/"independent-verification.json")
        shared.check_phase_identity(receipt["identity"], head, context["runtime"], launcher)
        b.require(cache.sha(folder/"independent-verification.json") == b.digest(receipt), "independent receipt canonical bytes")
        marker(folder/"independent-verification.log", "c360_independent_verifier", receipt)
        verifier_proof = dict(receipt_sha256=cache.sha(folder/"independent-verification.json"),
                              log_sha256=cache.sha(folder/"independent-verification.log"))
        verify_current_tests(folder, tests, context, context_sha, cache.sha)
        validate_science_proof(root, folder, science, proof, context, context_sha, cache.sha)
        b.require(shared.phase_identity(head)["runtime_identity_sha256"] == candidate["runtime_identity_sha256"],
                  "parent runtime identity changed")
        final = finalize_envelope(candidate, receipt, launcher)
        final["independent_verifier_proof"] = verifier_proof
        # The final uncached reread happens on cache exit before valid artifacts.
    active_guard(root, head)
    summary = dict(schema="fold-c360-execution-summary-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
        commit_sha=head, status=science["summary"]["status"], scientific_execution_valid=True,
        validation_summary=science["summary"], artifacts=science["outputs"],
        registration_sha256=REGISTRATION_SHA, baseline_certificate_sha256=CERTIFICATE_SHA,
        reused_evidence=dict(historical_tests=7010, shared_tests=80, reexecuted=False, accepted_parent=parent),
        current_tests=tests, direct_inputs=inputs, source=dict(head=head, tree=source["tree"],
            frozen_sha256=source["frozen_sha256"], controls_sha256=source["controls_sha256"],
            unqualified_consumer_sha256=source["unqualified_consumer_sha256"]), context_sha256=context_sha,
        candidate_sha256=candidate_sha, phase_seconds=times, training_scope=science["training_scope"],
        science_process_proof=proof, independent_verifier_proof=verifier_proof,
        parent_models_loaded=0, memory_sessions_executed=0, gate_f_candidate=False, production_adoption=False)
    b.require(len(b.canonical_bytes(summary)) <= MAX_PUBLIC_SUMMARY_BYTES, "public execution summary budget")
    b.write_new_json(folder/"summary.json", summary)
    final["summary_sha256"] = b.sha256_file(folder/"summary.json")
    b.write_new_json(folder/"execution-envelope.json", final)
    emit("c360_execution_summary_record", summary)
    emit("c360_execution_envelope", dict(path=str(folder/"execution-envelope.json"),
                                          sha256=b.sha256_file(folder/"execution-envelope.json"), record=final))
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
        claimed = claim_attempt(root, head, folder)
        emit("c360_preflight", dict(status="PASS", **checked))
        emit("c360_attempt", claimed)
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
