"""One frozen C363 CPU64 TEST evaluation and independent saved verification.

Consume the accepted C362 FINAL six, once in PRIMARY and once in fresh REPLAY
owners. Import performs no scientific work. No optimizer or training is allowed.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib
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
from fold_lm.v05_benchmarks import c363_frozen_contract as contract

EXPERIMENT_ID, STAGE, REVISION = contract.EXPERIMENT_ID, contract.STAGE, contract.REVISION
SOURCE_ANCHOR = contract.SOURCE_ANCHOR
REGISTRATION_PATH = "docs/c363-execution-registration.json"
REGISTRATION_SHA = "dbfee247ab60c41d487f4d3bfbef9882a831f3538a9a5aa193d882cd2ec7a9a8"
RUN_PREFIX = "c363-frozen-shared-basis-test-"
ATTEMPT_DIRECTORY = "runs/c363-attempts"
CERTIFICATE_PATH = "runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json"
CERTIFICATE_SHA = "c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5"
PARENT_EXECUTION = contract.PARENT_EXECUTION_HEAD
PARENT_PUBLICATION = contract.PARENT_PUBLICATION_HEAD
PARENT_ACCEPTANCE = contract.PARENT_ACCEPTANCE_HEAD
PARENT_LOG = "docs/experiment-run-logs/c362/latest.log"
PARENT_METADATA = "docs/experiment-run-logs/c362/latest.json"
PARENT_LOG_BLOB = "94e0926a89c4e76674ab8de7d8452a1cf1147ca0"
PARENT_METADATA_BLOB = "0efff5700d7dc3376d71022bbf2b4108d908b231"
PARENT_LOG_SHA = "f05537d121a7a3ae1a48c79915fcc17f10e9f08ecd7331b943c6f0085f20daeb"
PARENT_LOG_BYTES = 681901
PARENT_SUMMARY_SHA = "f2ceef9d0f0cbca31c501ddcaeb49d24f19973824b441dd9932b8aebca88380e"
TEST_MODULES = (
    "tests_lm.test_v05_c363_frozen_inputs",
    "tests_lm.test_v05_c363_frozen_science",
    "tests_lm.test_v05_c363_frozen_evidence",
    "tests_lm.test_v05_c363_execution",
)
NEW_PATHS = (
    "fold_lm/v05_benchmarks/c363_frozen_contract.py",
    "fold_lm/v05_benchmarks/c363_frozen_inputs.py",
    "fold_lm/v05_benchmarks/model_c363_frozen_shared_basis_test.py",
    "fold_lm/v05_benchmarks/c363_frozen_evidence.py",
    *(name.replace(".", "/") + ".py" for name in TEST_MODULES),
    "tools/c363_execution.py", "tools/invoke_c363.ps1", REGISTRATION_PATH,
)
MODES = ("reserve", "run", "module", "science", "verify")
FROZEN_POLICY = "six-accepted-final-owners-primary-replay-cpu64-materialized-v1"
MAX_LOG_BYTES = 16 * 1024 * 1024


def emit(name, value):
    print(name + " = " + b.canonical_bytes(value).decode("utf-8").rstrip(), flush=True)


def model_api():
    return importlib.import_module("fold_lm.v05.causal_byte_shared_basis")


def science_api():
    return importlib.import_module("fold_lm.v05_benchmarks.model_c363_frozen_shared_basis_test")


def evidence_api():
    return importlib.import_module("fold_lm.v05_benchmarks.c363_frozen_evidence")


def input_api():
    return importlib.import_module("fold_lm.v05_benchmarks.c363_frozen_inputs")


def parent_registration():
    return dict(execution_head=PARENT_EXECUTION, publication_head=PARENT_PUBLICATION,
                acceptance_head=PARENT_ACCEPTANCE, summary_sha256=PARENT_SUMMARY_SHA,
                log_path=PARENT_LOG, log_blob=PARENT_LOG_BLOB, native_log_sha256=PARENT_LOG_SHA,
                native_log_bytes=PARENT_LOG_BYTES, metadata_path=PARENT_METADATA,
                metadata_blob=PARENT_METADATA_BLOB, raw_parent_artifacts_consumed=True,
                parent_final_models_consumed=6, parent_receipt_sha256=contract.PARENT_RECEIPT_SHA256,
                parent_scientific_summary_sha256=contract.PARENT_SUMMARY_SHA256)


def expected_direct_inputs():
    return [dict(path=contract.ARCHIVE_PATH, bytes=contract.ARCHIVE_BYTES,
                 sha256=contract.ARCHIVE_SHA256, role="c363-fixed-archive"),
            dict(path=contract.PARENT_MODELS_PATH, bytes=contract.PARENT_MODELS_BYTES,
                 sha256=contract.PARENT_MODELS_SHA256, role="c363-parent-models"),
            dict(path=contract.PARENT_RECEIPT_PATH, bytes=contract.PARENT_RECEIPT_BYTES,
                 sha256=contract.PARENT_RECEIPT_SHA256, role="c363-parent-receipt")]


def registration():
    value = b.read_json(Path(__file__).resolve().parents[1] / REGISTRATION_PATH)
    b.require(b.digest(value) == REGISTRATION_SHA, "C363 registration digest")
    b.require(value["schema"] == "fold-c363-execution-registration-v1" and value["experiment_id"] == EXPERIMENT_ID
              and value["stage"] == STAGE and value["revision"] == REVISION
              and value["science"] == contract.specification() and value["source_anchor"] == SOURCE_ANCHOR
              and value["parent"] == parent_registration() and value["direct_inputs"] == expected_direct_inputs(),
              "C363 registered science/source/parent/input")
    additions = value["allowed_additions"]
    b.require(type(additions) is list and len(additions) == len(set(additions))
              and all(b.safe_relative(p) == p for p in additions)
              and set(NEW_PATHS) <= set(additions), "explicit additive source inventory")
    b.require([g["module"] for g in value["tests"]] == list(TEST_MODULES)
              and type(value["worker_timeout_seconds"]) is int and value["worker_timeout_seconds"] > 0
              and value["max_science_output_bytes"] == contract.MAX_SCIENCE_BYTES,
              "registered current modules and bounded workers")
    return value


def preserve_source(root, head):
    b.git(root, "merge-base", "--is-ancestor", SOURCE_ANCHOR, head)
    b.git(root, "merge-base", "--is-ancestor", PARENT_ACCEPTANCE, head)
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
    b.require([(n, s.strip()) for n, s in active] == [("363", "NOT YET JUDGED")],
              "C363 uniquely ACTIVE / NOT YET JUDGED required")
    reviews = re.findall(r"(?m)^c363_post_authoring_review = (\S+)\s*$", sections[0])
    heads = re.findall(r"(?m)^c363_reviewed_source_head = ([0-9a-f]{40})\s*$", sections[0])
    b.require(reviews == ["PASS"] and len(heads) == 1, "C363 independent source review required")
    b.review_bridge(root, head, heads[0])
    return heads[0]


def accepted_parent(root, head, hash_file=b.sha256_file):
    """Authenticate accepted public bytes before interpreting FINAL provenance."""
    tree, payload = b.tree_blobs(root, head), {}
    for name, oid in ((PARENT_LOG, PARENT_LOG_BLOB), (PARENT_METADATA, PARENT_METADATA_BLOB)):
        b.require(tree.get(name) == oid, "accepted C362 publication changed")
        path = b.regular_path(root, name)
        expected = hash_file(path)
        raw = b.verify_source_bytes(path, oid)
        b.require(hashlib.sha256(raw).hexdigest() == expected, "accepted bytes changed while reading")
        payload[name] = raw
    log = payload[PARENT_LOG]
    native = log.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    b.require(len(native) == PARENT_LOG_BYTES and hashlib.sha256(native).hexdigest() == PARENT_LOG_SHA,
              "accepted native C362 log identity")
    lines = log.decode("utf-8").splitlines()
    def one(key):
        rows = [b.strict_loads(s[len(key) + 3:]) for s in lines if s.startswith(key + " = ")]
        b.require(len(rows) == 1, "unique accepted C362 record: " + key)
        return rows[0]
    summary = one("c362_execution_summary_record")
    receipt = one("c362_science_receipt_record")
    meta = b.strict_loads(payload[PARENT_METADATA].decode("utf-8"))
    b.require(b.digest(summary) == PARENT_SUMMARY_SHA
              and one("c362_execution_summary_sha256") == PARENT_SUMMARY_SHA
              and summary["commit_sha"] == PARENT_EXECUTION
              and summary["experiment_id"] == "C362-v5f-shared-basis-byte-pilot"
              and summary["revision"] == "C362-R0" and summary["status"] == "PASS"
              and summary["scientific_execution_valid"] is True and summary["current_tests"] == 56
              and summary["trained_owners"] == 6 and summary["training_updates"] == 3072
              and summary["gate_f_candidate"] is False and summary["production_adoption"] is False
              and one("scientific_status") == "PASS" and one("run_execution_valid") is True,
              "accepted C362 completed pilot identity")
    b.require(b.digest(receipt) == contract.PARENT_RECEIPT_SHA256
              and len(b.canonical_bytes(receipt)) == contract.PARENT_RECEIPT_BYTES
              and summary["science_receipt_sha256"] == contract.PARENT_RECEIPT_SHA256
              and receipt["summary_sha256"] == contract.PARENT_SUMMARY_SHA256
              and b.digest(receipt["summary"]) == contract.PARENT_SUMMARY_SHA256
              and receipt["summary"] == summary["scientific_result"], "accepted C362 receipt/result binding")
    b.require(meta["schema"] == "fold-experiment-run-log-v1" and meta["experiment_id"] == "C362"
              and meta["execution_head"] == PARENT_EXECUTION and meta["log_bytes"] == PARENT_LOG_BYTES
              and meta["log_sha256"] == PARENT_LOG_SHA, "accepted C362 publication metadata")
    archive = [r for r in summary["direct_inputs"] if r["path"] == contract.ARCHIVE_PATH]
    models = [r for r in receipt["files"] if r["path"] == contract.PARENT_MODELS_PATH]
    b.require(len(archive) == len(models) == 1
              and all(archive[0][k] == expected_direct_inputs()[0][k] for k in ("path", "bytes", "sha256"))
              and all(models[0][k] == expected_direct_inputs()[1][k] for k in ("path", "bytes", "sha256")),
              "exact C362 FINAL model and original archive provenance")
    return dict(parent_registration(), scientific_status="PASS", scientific_execution_valid=True,
                parent_science_reexecuted=False, gpu_training_qualified=False)


def consumer_pins(root, head):
    tree = b.tree_blobs(root, head)
    names = sorted(set(registration()["allowed_additions"]) | set(b.NON_BASELINE_CONSUMER_FILES))
    b.require(all(name in tree for name in names), "complete explicit consumer pins")
    return {name: tree[name] for name in names}


def direct_inputs(root, hash_file=b.sha256_file):
    rows = registration()["direct_inputs"]
    b.require(rows == expected_direct_inputs(), "only original archive and accepted C362 models/receipt inputs")
    return b.verify_direct_inputs(root, rows, hash_file)


def folder_contract(root, folder):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    b.require(folder.parent == root / "runs" and re.fullmatch(RUN_PREFIX + r"[0-9a-f]{32}", folder.name),
              "registered exclusive C363 folder")
    for path in (root / "runs", root / ATTEMPT_DIRECTORY, folder):
        b.require(not path.is_symlink() and not (hasattr(path, "is_junction") and path.is_junction()),
                  "linked C363 attempt path")
    return folder


def attempt_path(root, head):
    b.require(type(head) is str and b.HEX40.fullmatch(head), "attempt HEAD")
    return Path(root).resolve() / ATTEMPT_DIRECTORY / (head + ".json")


def preflight(root, head, folder):
    root = Path(root).resolve()
    folder = folder_contract(root, folder)
    reviewed = active_guard(root, head)
    b.require(not folder.exists() and not (root / ATTEMPT_DIRECTORY).exists(), "C363 attempt exists; no automatic retry")
    identity = b.native_runtime_identity()
    b.require(Path(sys.executable).resolve() == (root / ".venv-py31315/Scripts/python.exe").resolve(),
              "registered native interpreter required")
    path = b.regular_path(root, CERTIFICATE_PATH)
    b.require(path.stat().st_size <= b.MAX_CERTIFICATE_BYTES and b.sha256_file(path) == CERTIFICATE_SHA,
              "accepted certificate bytes")
    certificate = b.validate_certificate(b.read_json(path))
    b.require(identity == certificate["runtime"]["identity"], "unchanged Q1 CPU runtime required")
    accepted_parent(root, head)
    direct_inputs(root)
    # No download or reconstructed checkpoint; the deciding parent cache later
    # repeats these checks while holding source, runtime and input read leases.
    return reviewed


def attempt_record(root, head, folder):
    return dict(schema="fold-c363-attempt-v1", invocation_head=head, experiment_id=EXPERIMENT_ID,
                revision=REVISION, folder=folder.relative_to(Path(root).resolve()).as_posix(),
                registration_sha256=REGISTRATION_SHA, automatic_retry=False)


def claim_attempt(root, head, folder):
    root, folder = Path(root).resolve(), folder_contract(root, folder)
    path = attempt_path(root, head)
    b.require(not (root / ATTEMPT_DIRECTORY).exists() and not folder.exists(), "exclusive C363 attempt already used")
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


def loaded_groups():
    result = []
    for expected in registration()["tests"]:
        module = expected["module"]
        tests = list(shared.flatten(unittest.defaultTestLoader.loadTestsFromName(module)))
        b.require(tests and all(type(t).__module__ == module for t in tests), "actual current test loader")
        row = dict(module=module, test_ids=[t.id() for t in tests])
        b.require(row == expected, "registered current test IDs changed")
        result.append(row)
    ids = [tid for group in result for tid in group["test_ids"]]
    b.require(len(ids) == len(set(ids)), "unique current test IDs")
    return result


def fresh_command(root, folder, head, mode, context_sha, *, index=None, execution_sha=None):
    b.require(mode in ("module", "science", "verify") and type(context_sha) is str
              and b.HEX64.fullmatch(context_sha) and type(head) is str and b.HEX40.fullmatch(head), "fresh worker identity")
    b.require((type(index) is int and 0 <= index < len(TEST_MODULES)) if mode == "module" else index is None,
              "current module index only")
    b.require((type(execution_sha) is str and b.HEX64.fullmatch(execution_sha))
              if mode == "verify" else execution_sha is None, "saved verification candidate hash")
    command = [sys.executable, "-I", "-B", "-X", "faulthandler", "-X",
               "pycache_prefix=" + str(Path(folder) / "unused-bytecode" / (mode + "-" + str(index))),
               "-u", str(Path(root) / "tools/c363_execution.py"), "--root", str(root), "--folder", str(folder),
               "--expected-head", head, "--mode", mode, "--context-sha256", context_sha]
    if index is not None:
        command += ["--index", str(index)]
    if execution_sha is not None:
        command += ["--execution-sha256", execution_sha]
    return command


def run_worker(root, command, logfile, label):
    """One child; only complete lines reach the publisher beside heartbeats."""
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
                    b.require(now - started <= timeout, "C363 worker timeout")
                    if process.poll() is not None:
                        pending += live.read()
                        b.require(live.tell() <= MAX_LOG_BYTES, "bounded completed worker log")
                        if pending:
                            print(pending.decode("utf-8", errors="backslashreplace"), end="" if pending.endswith(b"\n") else "\n", flush=True)
                        break
                    if now >= heartbeat:
                        emit("c363_heartbeat", dict(phase=label, seconds=round(now - started, 3)))
                        heartbeat = now + 10
                    time.sleep(.1)
        except BaseException:
            shared.stop_process_tree(process)
            raise
    emit("c363_process_exit", dict(phase=label, launcher_pid=process.pid, exit_code=process.returncode,
                                    seconds=round(time.monotonic() - started, 6)))
    b.require(process.returncode == 0, "C363 worker failed; retain attempt; no automatic retry: " + label)
    return process.pid


def worker_context(root, folder, head, sha):
    active_guard(root, head)
    check_attempt(root, head, folder)
    b.require(type(sha) is str and b.HEX64.fullmatch(sha) and b.sha256_file(folder / "context.json") == sha,
              "worker context hash")
    context = b.read_json(folder / "context.json")
    b.require(b.digest(context) == sha and context["schema"] == "fold-c363-context-v1"
              and context["invocation_head"] == head and context["registration_sha256"] == REGISTRATION_SHA
              and context["source_pins"] == b.tree_blobs(root, head)
              and b.source_snapshot(root, head) == context["source"], "worker source/context identity")
    identity = shared.phase_identity(head)
    b.require(identity["runtime_identity_sha256"] == b.digest(context["runtime"]["identity"])
              and direct_inputs(root) == context["direct_inputs"]
              and accepted_parent(root, head) == context["accepted_parent"], "worker runtime/input/parent identity")
    return context, identity


def close_worker(folder, filename, identity, context_sha, payload):
    proof = dict(schema="fold-c363-worker-v1", identity=identity, context_sha256=context_sha, payload=payload)
    b.require(len(b.canonical_bytes(proof)) <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded worker proof")
    path = folder / filename
    b.write_new_json(path, proof)
    emit("c363_worker_record", dict(path=filename, sha256=b.sha256_file(path), record=proof))
    return proof


def read_worker(folder, filename, launcher_pid, context, context_sha, hash_file=b.sha256_file):
    path = b.regular_path(folder, filename)
    b.require(path.stat().st_size <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded saved worker proof")
    expected = hash_file(path)
    proof = b.read_json(path)
    b.require(set(proof) == {"schema", "identity", "context_sha256", "payload"}
              and expected == b.digest(proof) and proof["schema"] == "fold-c363-worker-v1"
              and proof["context_sha256"] == context_sha, "closed worker canonical proof")
    shared.check_phase_identity(proof["identity"], context["invocation_head"], context["runtime"], launcher_pid)
    log = b.regular_path(folder, str(Path(filename).with_suffix(".log")))
    b.require(log.stat().st_size <= MAX_LOG_BYTES, "bounded saved worker console")
    before = hash_file(log)
    raw = log.read_bytes()
    b.require(hashlib.sha256(raw).hexdigest() == before, "worker console changed while reading")
    prefix = "c363_worker_record = "
    markers = [b.strict_loads(line[len(prefix):]) for line in raw.decode("utf-8").splitlines()
               if line.startswith(prefix)]
    b.require(markers == [dict(path=filename, sha256=expected, record=proof)], "unique worker console/proof binding")
    return proof


@contextlib.contextmanager
def saved_only():
    """Saved verifier cannot construct/call a model, train, or use Torch checkpoints."""
    import torch
    from unittest.mock import patch
    def denied(*args, **kwargs):
        raise ValueError("C363 saved verifier forbids neural/training/checkpoint work")
    targets = ((torch.nn.Module, "__init__"), (torch.nn.Module, "__call__"),
               (torch.nn.Module, "load_state_dict"),
               (torch, "load"), (torch, "save"), (torch.Tensor, "backward"),
               (torch.autograd, "backward"), (torch.autograd, "grad"),
               (torch.optim.Optimizer, "__init__"), (torch.optim.Optimizer, "add_param_group"))
    with contextlib.ExitStack() as stack:
        for owner, name in targets:
            stack.enter_context(patch.object(owner, name, denied))
        yield


@contextlib.contextmanager
def frozen_scope(parent_states):
    """Observe only twelve fresh CPU64 owners restored from accepted FINAL bytes."""
    import torch
    from unittest.mock import patch
    from fold_lm.v05.text_memory_session import TextMemorySession
    api = model_api()
    cls = api.CausalByteSharedBasis
    pairs = [(seed, arm) for seed in contract.SEEDS for arm in contract.ARMS]
    order = [(stage, seed, arm) for stage in contract.STAGES for seed, arm in pairs]
    b.require(type(parent_states) is dict and set(parent_states) == set(pairs)
              and all(type(raw) is bytes and raw and b.canonical_bytes(b.strict_loads(raw.decode("utf-8"))) == raw
                      for raw in parent_states.values()), "six canonical accepted parent states")
    parent_hashes = {pair: hashlib.sha256(raw).hexdigest() for pair, raw in parent_states.items()}
    core_classes = {"dense": api.HighPrecisionFixedRoutingCore, "shared": api.SharedBasisFixedRoutingCore}
    models, cores, active, versions, restoring = [], {}, [], {}, []
    record = dict(policy=FROZEN_POLICY, model_instances=[], parent_model_restores=0,
                  optimizer_constructions=0, optimizer_updates=0, backward_calls=0,
                  training_forwards=0, evaluation_forwards=0, neural_forwards=0,
                  core_calls=0, gemm_native_forwards=0, torch_checkpoint_reads=0,
                  torch_checkpoint_writes=0, memory_sessions_executed=0)
    init, forward, restore, load_state = cls.__init__, cls.forward, api.restore_state, cls.load_state_dict
    core_forwards = {arm: kind.forward for arm, kind in core_classes.items()}
    batches = contract.native_counts()["batches"]

    def register(model, seed, arm, config=None):
        index = len(models)
        b.require(type(model) is cls and index < len(order) and type(seed) is int
                  and (seed, arm) == order[index][1:], "registered PRIMARY then REPLAY owner construction")
        b.require(config is None or getattr(config, "fixture", None) is False,
                  "native scope rejects fixture configuration")
        b.require(not models or record["model_instances"][-1]["evaluation_forwards"] == batches,
                  "finish each owner before constructing the next")
        init(model, seed, arm, config=config)
        api.validate_model(model)
        owned = tuple(model.parameters())
        b.require(owned and all(p.device.type == "cpu" and p.dtype == torch.float64
                  and bool(torch.isfinite(p).all()) for p in owned)
                  and sum(p.numel() for p in owned) == contract.parameter_count(arm),
                  "fresh finite CPU64 arm parameters")
        pointers = {p.data_ptr() for previous in models for p in previous.parameters()}
        b.require(all(p.data_ptr() not in pointers for p in owned), "independent storage across all owners")
        b.require(type(model.core) is core_classes[arm] and id(model.core) not in cores, "registered core owner")
        models.append(model)
        cores[id(model.core)] = index
        record["model_instances"].append(dict(index=index, stage=order[index][0], seed=seed, arm=arm,
            parameters=sum(p.numel() for p in owned), parent_state_sha256=parent_hashes[(seed, arm)],
            restored_state_sha256=None, after_state_sha256=None, parent_model_restores=0,
            evaluation_forwards=0, core_calls=0))

    def owner_of(model):
        owner = next((i for i, m in enumerate(models) if m is model), None)
        b.require(owner is not None, "unregistered frozen owner")
        return owner

    def unchanged(model, owner):
        b.require(tuple(p._version for p in model.parameters()) == versions[owner]
                  and all(p.device.type == "cpu" and p.dtype == torch.float64
                          and p.grad is None for p in model.parameters()), "frozen parent parameters changed")

    def guarded_load_state(model, *args, **kwargs):
        b.require(restoring == [owner_of(model)], "state reload outside one accepted parent restore")
        return load_state(model, *args, **kwargs)

    def restore_parent(model, state):
        owner = owner_of(model)
        row = record["model_instances"][owner]
        b.require(not restoring and row["parent_model_restores"] == row["evaluation_forwards"] == 0
                  and b.digest(state) == row["parent_state_sha256"], "one exact accepted FINAL parent restore")
        restoring.append(owner)
        try:
            restore(model, state)
        finally:
            restoring.pop()
        restored_sha = b.digest(api.state_record(model))
        b.require(restored_sha == row["parent_state_sha256"], "lossless accepted parent restore")
        row["restored_state_sha256"] = restored_sha
        row["parent_model_restores"] = 1
        record["parent_model_restores"] += 1
        versions[owner] = tuple(p._version for p in model.parameters())

    def counted_core(core, *args, **kwargs):
        b.require(id(core) in cores and active and cores[id(core)] == active[-1]["owner"],
                  "unowned/outside model core call")
        owner, frame = cores[id(core)], active[-1]
        b.require(len(frame["routes"]) < len(contract.ROUTES)
                  and kwargs == {"route_index": contract.ROUTES[len(frame["routes"])]},
                  "exact route zero then route one")
        b.require(len(args) == 2 and all(isinstance(x, torch.Tensor) and x.dtype == torch.float64
                  and x.device.type == "cpu" for x in args), "CPU64 core inputs")
        value = core_forwards[models[owner].arm](core, *args, **kwargs)
        b.require(isinstance(value, torch.Tensor) and value.dtype == torch.float64
                  and value.device.type == "cpu" and bool(torch.isfinite(value).all()), "finite CPU64 core output")
        frame["routes"].append(kwargs["route_index"])
        record["core_calls"] += 1
        record["model_instances"][owner]["core_calls"] += 1
        return value

    def counted_forward(model, *args, **kwargs):
        owner = owner_of(model)
        row = record["model_instances"][owner]
        b.require(not active and row["parent_model_restores"] == 1
                  and owner == len(models) - 1, "restored current owner only; nonnested evaluation")
        b.require(args and isinstance(args[0], torch.Tensor) and args[0].dtype == torch.int64
                  and args[0].device.type == "cpu" and len(args) <= 2
                  and (len(args) == 1 or args[1] is None) and set(kwargs) <= {"hidden"}
                  and kwargs.get("hidden") is None, "CPU token batch with fresh hidden per window")
        b.require(not torch.is_grad_enabled() and not model.training, "frozen no-grad evaluation only")
        b.require(model.arm != "shared" or model.core.execution_mode == "materialized",
                  "GEMM forbidden; frozen materialized arithmetic only")
        b.require(row["evaluation_forwards"] < batches
                  and record["evaluation_forwards"] < contract.native_work()["neural_forwards"],
                  "registered frozen evaluation forward budget")
        unchanged(model, owner)
        frame = dict(owner=owner, routes=[])
        active.append(frame)
        try:
            value = forward(model, *args, **kwargs)
        finally:
            active.pop()
        unchanged(model, owner)
        b.require(frame["routes"] == list(contract.ROUTES), "actual two-route calls per forward")
        b.require(type(value) is tuple and len(value) == 2 and tuple(value[0].shape) == (*args[0].shape, contract.VOCAB)
                  and all(isinstance(x, torch.Tensor) and x.dtype == torch.float64 and x.device.type == "cpu"
                          and bool(torch.isfinite(x).all()) for x in value), "finite CPU64 logits and hidden state")
        row["evaluation_forwards"] += 1
        record["evaluation_forwards"] += 1
        record["neural_forwards"] += 1
        return value

    def denied(*args, **kwargs):
        raise ValueError("C363 frozen scope forbids training, optimizer, gradient, GPU, memory and Torch checkpoint work")

    with contextlib.ExitStack() as stack:
        for obj, name, replacement in (
            (cls, "__init__", register), (cls, "forward", counted_forward),
            (cls, "load_state_dict", guarded_load_state), (api, "restore_state", restore_parent),
            (api.TrainingSession, "__init__", denied), (api, "initialize_seed_owners", denied),
            (torch.optim.Optimizer, "__init__", denied), (torch.optim.Optimizer, "add_param_group", denied),
            (torch.optim.Adam, "step", denied), (torch.Tensor, "backward", denied),
            (torch.autograd, "backward", denied), (torch.autograd, "grad", denied),
            (torch, "load", denied), (torch, "save", denied),
            (torch.nn.Module, "cuda", denied), (torch.Tensor, "cuda", denied),
            (torch.cuda, "init", denied), (torch.cuda, "_lazy_init", denied),
            (TextMemorySession, "__init__", denied),
        ):
            stack.enter_context(patch.object(obj, name, replacement))
        for kind in core_classes.values():
            stack.enter_context(patch.object(kind, "forward", counted_core))
        try:
            yield record
        finally:
            for owner, model in enumerate(models):
                row = record["model_instances"][owner]
                if row["parent_model_restores"]:
                    unchanged(model, owner)
                    row["after_state_sha256"] = b.digest(api.state_record(model))
                    b.require(row["after_state_sha256"] == row["parent_state_sha256"],
                              "frozen parent state changed after evaluation")


def validate_frozen_scope(record):
    expected_fields = {"policy", "model_instances", "parent_model_restores", "optimizer_constructions",
                       "optimizer_updates", "backward_calls", "training_forwards", "evaluation_forwards",
                       "neural_forwards", "core_calls", "gemm_native_forwards", "torch_checkpoint_reads",
                       "torch_checkpoint_writes", "memory_sessions_executed"}
    row_fields = {"index", "stage", "seed", "arm", "parameters", "parent_state_sha256",
                  "restored_state_sha256", "after_state_sha256", "parent_model_restores",
                  "evaluation_forwards", "core_calls"}
    b.require(type(record) is dict and set(record) == expected_fields and record["policy"] == FROZEN_POLICY,
              "closed frozen observation fields")
    b.require(all(type(record[k]) is int and record[k] >= 0 for k in expected_fields - {"policy", "model_instances"}),
              "integer frozen counters")
    instances = record["model_instances"]
    order = [(stage, seed, arm) for stage in contract.STAGES for seed in contract.SEEDS for arm in contract.ARMS]
    b.require(type(instances) is list and len(instances) == len(order), "twelve PRIMARY and REPLAY owners")
    seen = {}
    for index, (row, identity) in enumerate(zip(instances, order)):
        b.require(type(row) is dict and set(row) == row_fields and type(row["index"]) is int
                  and row["index"] == index and type(row["seed"]) is int
                  and (row["stage"], row["seed"], row["arm"]) == identity, "registered frozen owner order")
        b.require(all(type(row[k]) is int for k in ("parameters", "parent_model_restores", "evaluation_forwards", "core_calls"))
                  and row["parameters"] == contract.parameter_count(row["arm"])
                  and row["parent_model_restores"] == 1
                  and row["evaluation_forwards"] == contract.native_counts()["batches"]
                  and row["core_calls"] == 2 * row["evaluation_forwards"], "per-owner frozen work")
        sha = row["parent_state_sha256"]
        b.require(type(sha) is str and b.HEX64.fullmatch(sha)
                  and sha == row["restored_state_sha256"] == row["after_state_sha256"], "unchanged FINAL state per owner")
        pair = (row["seed"], row["arm"])
        if pair in seen:
            b.require(seen[pair] == sha, "PRIMARY and REPLAY use the same FINAL state")
        seen[pair] = sha
    expected = contract.native_work()
    b.require(record["parent_model_restores"] == expected["parent_model_restores"]
              and record["evaluation_forwards"] == record["neural_forwards"] == expected["neural_forwards"]
              and record["core_calls"] == expected["core_calls"]
              and all(sum(row[key] for row in instances) == record[key]
                      for key in ("parent_model_restores", "evaluation_forwards", "core_calls"))
              and all(record[k] == 0 for k in ("optimizer_constructions", "optimizer_updates", "backward_calls",
                    "training_forwards", "gemm_native_forwards", "torch_checkpoint_reads", "torch_checkpoint_writes",
                    "memory_sessions_executed")), "closed C363 frozen work budget")


def science_roles():
    roles = {name + ".json": name for name in ("parents", "dataset", "owners", "evaluations", "work", "summary")}
    roles["artifact-manifest.json"] = "artifact_manifest"
    for seed in contract.SEEDS:
        for arm in contract.ARMS:
            for stage in contract.STAGES:
                roles[f"logits/{seed}-{arm}-{stage.lower()}-test.f64"] = "logits"
    return roles


def science_file_names():
    return set(science_roles())


def validate_science_receipt(root, folder, head, receipt, hash_file=b.sha256_file):
    expected = {"schema", "experiment_id", "revision", "invocation_head", "specification_sha256",
                "dataset_binding", "parent_binding", "summary", "summary_sha256", "files", "work", "science_seconds"}
    b.require(type(receipt) is dict and set(receipt) == expected
              and receipt["schema"] == "fold-c363-science-receipt-v1" and receipt["experiment_id"] == EXPERIMENT_ID
              and receipt["revision"] == REVISION and receipt["invocation_head"] == head
              and receipt["specification_sha256"] == contract.specification_sha256()
              and all(type(receipt[k]) is str and b.HEX64.fullmatch(receipt[k])
                      for k in ("dataset_binding", "parent_binding"))
              and type(receipt["science_seconds"]) in (int, float) and math.isfinite(receipt["science_seconds"])
              and receipt["science_seconds"] >= 0
              and len(b.canonical_bytes(receipt)) <= contract.MAX_PUBLIC_SUMMARY_BYTES,
              "bounded native science receipt identity")
    summary = receipt["summary"]
    b.require(type(summary) is dict and summary["schema"] == "fold-c363-scientific-summary-v1"
              and summary["experiment_id"] == EXPERIMENT_ID and summary["revision"] == REVISION
              and summary["invocation_head"] == head and summary["test_fixture"] is False
              and summary["configuration"] == contract.native_configuration()
              and summary["specification_sha256"] == receipt["specification_sha256"]
              and summary["dataset_binding"] == receipt["dataset_binding"]
              and summary["parent_binding"] == receipt["parent_binding"]
              and summary["status"] in ("PASS", "FAIL") and summary["scientific_execution_valid"] is True
              and b.digest(summary) == receipt["summary_sha256"] and summary["work"] == receipt["work"]
              and receipt["work"] == contract.native_work()
              and all(type(v) is int for v in receipt["work"].values()), "science summary/work binding")
    science = Path(folder) / "science"
    prefix = science.relative_to(Path(root)).as_posix() + "/"
    rows, roles = receipt["files"], science_roles()
    b.require(type(rows) is list and len(rows) == 19
              and all(type(r) is dict and set(r) == {"path", "bytes", "sha256", "role"} for r in rows)
              and {r["path"] for r in rows} == {prefix + name for name in roles}, "exact science output paths")
    b.require(all(type(r["bytes"]) is int and r["bytes"] >= 0
                  and r["role"] == roles[r["path"][len(prefix):]] for r in rows)
              and sum(r["bytes"] for r in rows) + len(b.canonical_bytes(receipt)) <= contract.MAX_SCIENCE_BYTES,
              "bounded scientific payload descriptors")
    b.require(all(r["bytes"] == contract.native_counts()["targets"] * contract.VOCAB * 8
                  if r["role"] == "logits" else r["bytes"] <= contract.MAX_PUBLIC_SUMMARY_BYTES for r in rows),
              "exact raw-logit and bounded public payload sizes")
    b.verify_direct_inputs(root, rows, hash_file)
    path = b.regular_path(root, prefix + "receipt.json")
    b.require(path.stat().st_size <= contract.MAX_PUBLIC_SUMMARY_BYTES
              and hash_file(path) == b.digest(receipt) and b.read_json(path) == receipt, "canonical saved science receipt")
    b.require(hash_file(science / "summary.json") == receipt["summary_sha256"], "saved scientific summary bytes")
    entries = list(science.rglob("*"))
    b.require(all(not p.is_symlink() and not (hasattr(p, "is_junction") and p.is_junction()) for p in entries),
              "linked scientific output")
    actual = {p.relative_to(science).as_posix() for p in entries if p.is_file()}
    directories = {p.relative_to(science).as_posix() for p in entries if p.is_dir()}
    b.require(actual == science_file_names() | {"receipt.json"} and directories == {"logits"}
              and sum(r["bytes"] for r in rows) + path.stat().st_size <= contract.MAX_SCIENCE_BYTES,
              "complete bounded science directory")
    return rows + [b.descriptor(root, path, "c363-science-receipt", hash_file)]


def module_worker(root, folder, head, context_sha, index):
    _, identity = worker_context(root, folder, head, context_sha)
    groups = loaded_groups()
    b.require(type(index) is int and 0 <= index < len(groups), "current module index")
    group = groups[index]
    result = shared.execute_tests(group["module"], group["test_ids"], historical=False)
    b.check_test_result(result, group["test_ids"])
    _, after = worker_context(root, folder, head, context_sha)
    b.require(after == identity, "current test worker runtime changed")
    close_worker(folder, f"module-{index:02d}.json", identity, context_sha, dict(index=index, group=group, result=result))


def bind_observed_work(observed, work):
    validate_frozen_scope(observed)
    expected = dict(model_constructions=len(observed["model_instances"]),
                    parent_model_restores=observed["parent_model_restores"],
                    unique_parent_models=len({(r["seed"], r["arm"]) for r in observed["model_instances"]}),
                    optimizer_constructions=observed["optimizer_constructions"],
                    backward_calls=observed["backward_calls"], optimizer_updates=observed["optimizer_updates"],
                    training_forwards=observed["training_forwards"], evaluation_forwards=observed["evaluation_forwards"],
                    neural_forwards=observed["neural_forwards"], core_calls=observed["core_calls"],
                    memory_sessions_executed=observed["memory_sessions_executed"])
    b.require(work == expected and type(work) is dict and all(type(v) is int for v in work.values()),
              "producer work differs from independently observed frozen calls")


def science_worker(root, folder, head, context_sha):
    _, identity = worker_context(root, folder, head, context_sha)
    parent = input_api().load_parent(root)
    with frozen_scope(parent["states"]) as observed:
        receipt = science_api().run(root, folder / "science", head)
    b.require(receipt["parent_binding"] == parent["binding"], "observed accepted parent binding")
    bind_observed_work(observed, receipt["work"])
    validate_science_receipt(root, folder, head, receipt)
    _, after = worker_context(root, folder, head, context_sha)
    b.require(after == identity, "science worker runtime changed")
    close_worker(folder, "science-worker.json", identity, context_sha,
                 dict(receipt=receipt, receipt_sha256=b.digest(receipt), observed_work=observed))


def verify_proofs(folder, candidate, context, context_sha, hash_file=b.sha256_file):
    groups = loaded_groups()
    b.require(candidate["schema"] == "fold-c363-candidate-v1" and candidate["context_sha256"] == context_sha
              and candidate["invocation_head"] == context["invocation_head"]
              and len(candidate["tests"]) == len(groups), "complete candidate/process inventory")
    for index, record in enumerate(candidate["tests"]):
        filename = f"module-{index:02d}.json"
        proof = read_worker(folder, filename, record["pid"], context, context_sha, hash_file)
        b.require(proof["payload"]["index"] == index and proof["payload"]["group"] == groups[index], "current test group binding")
        b.check_test_result(proof["payload"]["result"], groups[index]["test_ids"])
        b.require(record["log"] == f"module-{index:02d}.log"
                  and hash_file(folder / record["log"]) == record["log_sha256"]
                  and hash_file(folder / filename) == record["proof_sha256"], "current proof/log bytes")
    record = candidate["science"]
    proof = read_worker(folder, "science-worker.json", record["pid"], context, context_sha, hash_file)
    b.require(record["log"] == "science-worker.log" and hash_file(folder / record["log"]) == record["log_sha256"]
              and hash_file(folder / "science-worker.json") == record["proof_sha256"]
              and proof["payload"]["receipt_sha256"] == b.digest(proof["payload"]["receipt"]), "science process proof/log binding")
    bind_observed_work(proof["payload"]["observed_work"], proof["payload"]["receipt"]["work"])
    return proof["payload"]["receipt"]


def verify_worker(root, folder, head, context_sha, execution_sha):
    context, identity = worker_context(root, folder, head, context_sha)
    b.require(type(execution_sha) is str and b.HEX64.fullmatch(execution_sha)
              and b.sha256_file(folder / "execution-candidate.json") == execution_sha, "independent candidate bytes")
    candidate = b.read_json(folder / "execution-candidate.json")
    b.require(b.digest(candidate) == execution_sha, "canonical independent candidate")
    with shared.locked_cache(root, folder, "c363-verifier") as cache:
        b.require(cache.sha(folder / "context.json") == context_sha
                  and cache.sha(folder / "execution-candidate.json") == execution_sha, "leased context/candidate")
        b.require(b.source_snapshot(root, head, cache.sha) == context["source"]
                  and b.runtime_file_inventory(cache.sha) == context["runtime"]["inventory"], "verifier source/runtime bytes")
        b.require(cache.sha(root / CERTIFICATE_PATH) == CERTIFICATE_SHA
                  and direct_inputs(root, cache.sha) == context["direct_inputs"]
                  and accepted_parent(root, head, cache.sha) == context["accepted_parent"], "verifier baseline/input/parent bytes")
        receipt = verify_proofs(folder, candidate, context, context_sha, cache.sha)
        outputs = validate_science_receipt(root, folder, head, receipt, cache.sha)
        b.require(outputs == candidate["science_outputs"], "saved output receipt inventory")
        with saved_only():
            summary = evidence_api().verify_outputs(root, folder / "science", head)
        b.require(summary == receipt["summary"], "independent recomputed summary differs")
        b.require(b.native_runtime_identity() == context["runtime"]["identity"], "saved verifier CPU runtime changed")
        active_guard(root, head)
    # This proof is emitted only after the independent lease cache final reread.
    close_worker(folder, "independent-verification.json", identity, context_sha,
                 dict(execution_sha256=execution_sha, scientific_summary=summary,
                      model_constructions=0, optimizer_constructions=0, backward_calls=0, neural_forwards=0))


def run(root, folder, head):
    root, folder = Path(root).resolve(), folder_contract(root, folder)
    reviewed = active_guard(root, head)
    check_attempt(root, head, folder)
    b.write_new_json(folder / "execution-started.json", dict(invocation_head=head, experiment_id=EXPERIMENT_ID))
    started = time.monotonic()
    with shared.locked_cache(root, folder, "c363-parent") as cache:
        certificate = b.load_verified_baseline(root, root / CERTIFICATE_PATH, CERTIFICATE_SHA,
            expected_head=head, allowed_additions=registration()["allowed_additions"],
            consumer_source_pins=consumer_pins(root, head), hash_file=cache.sha)
        source = b.source_snapshot(root, head, cache.sha)
        inputs, parent = direct_inputs(root, cache.sha), accepted_parent(root, head, cache.sha)
        cache.sha(attempt_path(root, head))
        cache.sha(folder / "execution-started.json")
        context = dict(schema="fold-c363-context-v1", invocation_head=head, reviewed_source_head=reviewed,
                       registration_sha256=REGISTRATION_SHA, source=source, source_pins=b.tree_blobs(root, head),
                       runtime=certificate["runtime"], direct_inputs=inputs, accepted_parent=parent)
        b.write_new_json(folder / "context.json", context)
        context_sha = cache.sha(folder / "context.json")
        emit("c363_context", dict(sha256=context_sha, parent=parent, direct_inputs=inputs,
             historical_tests_reused=7010, shared_tests_reused=80, historical_tests_reexecuted=False))
        groups = loaded_groups()
        candidate = dict(schema="fold-c363-candidate-v1", invocation_head=head, context_sha256=context_sha, tests=[])
        for index, group in enumerate(groups):
            active_guard(root, head)
            name = f"module-{index:02d}.log"
            emit("c363_phase", dict(phase="current-tests", module=group["module"], count=len(group["test_ids"])))
            pid = run_worker(root, fresh_command(root, folder, head, "module", context_sha, index=index), folder / name, name)
            proof = read_worker(folder, f"module-{index:02d}.json", pid, context, context_sha, cache.sha)
            b.require(proof["payload"]["index"] == index and proof["payload"]["group"] == group, "current module ordering")
            b.check_test_result(proof["payload"]["result"], group["test_ids"])
            candidate["tests"].append(dict(pid=pid, log=name, log_sha256=cache.sha(folder / name),
                                            proof_sha256=cache.sha(folder / f"module-{index:02d}.json")))
        active_guard(root, head)
        emit("c363_phase", dict(phase="science", parent_final_models=6, parent_model_restores=12,
                                 neural_forwards=216, training_updates=0, next="fresh-saved-only-verifier"))
        name = "science-worker.log"
        pid = run_worker(root, fresh_command(root, folder, head, "science", context_sha), folder / name, name)
        proof = read_worker(folder, "science-worker.json", pid, context, context_sha, cache.sha)
        receipt = proof["payload"]["receipt"]
        bind_observed_work(proof["payload"]["observed_work"], receipt["work"])
        candidate["science"] = dict(pid=pid, log=name, log_sha256=cache.sha(folder / name),
                                    proof_sha256=cache.sha(folder / "science-worker.json"))
        candidate["science_outputs"] = validate_science_receipt(root, folder, head, receipt, cache.sha)
        verify_proofs(folder, candidate, context, context_sha, cache.sha)
        b.write_new_json(folder / "execution-candidate.json", candidate)
        candidate_sha = cache.sha(folder / "execution-candidate.json")
        name = "independent-verification.log"
        pid = run_worker(root, fresh_command(root, folder, head, "verify", context_sha, execution_sha=candidate_sha), folder / name, name)
        verified = read_worker(folder, "independent-verification.json", pid, context, context_sha, cache.sha)
        payload = verified["payload"]
        b.require(payload["execution_sha256"] == candidate_sha and payload["scientific_summary"] == receipt["summary"]
                  and all(type(payload[k]) is int and payload[k] == 0 for k in
                          ("model_constructions", "optimizer_constructions", "backward_calls", "neural_forwards")),
                  "fresh zero-model saved verification")
        verification_sha = cache.sha(folder / "independent-verification.json")
        verification_log_sha = cache.sha(folder / name)
        b.require(b.native_runtime_identity() == context["runtime"]["identity"], "parent Q1 CPU runtime changed")
        active_guard(root, head)
        # Exit independently rereads every held source/runtime/input/output/proof.
    active_guard(root, head)
    result = verified["payload"]["scientific_summary"]
    summary = dict(schema="fold-c363-execution-summary-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
                   revision=REVISION, commit_sha=head, scientific_execution_valid=True, status=result["status"],
                   scientific_result=result, context_sha256=context_sha, registration_sha256=REGISTRATION_SHA,
                   source_tree=source["tree"], candidate_sha256=candidate_sha, verification_sha256=verification_sha,
                   verification_log_sha256=verification_log_sha, direct_inputs=inputs, accepted_parent=parent,
                   current_tests=sum(len(g["test_ids"]) for g in groups), current_test_modules=len(groups),
                   science_processes=1, saved_verifier_processes=1, trained_owners=0, training_updates=0,
                   parent_final_models=6, parent_model_restores=12, neural_forwards=216, core_calls=432,
                   test_articles=28, arithmetic="materialized", evaluation_dtype="float64", evaluation_device="cpu",
                   science_receipt_sha256=b.digest(receipt), observed_work=proof["payload"]["observed_work"],
                   science_seconds=receipt["science_seconds"], elapsed_seconds=time.monotonic() - started,
                   gate_f_candidate=False, production_adoption=False,
                   q1_reuse=dict(historical_tests=7010, shared_tests=80, rerun=False, gpu_training=False))
    b.require(len(b.canonical_bytes(summary)) <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded public execution summary")
    b.write_new_json(folder / "summary.json", summary)
    emit("c363_science_receipt_record", receipt)
    emit("c363_execution_summary_record", summary)
    emit("c363_execution_summary_sha256", b.sha256_file(folder / "summary.json"))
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
    parser.add_argument("--index", type=int)
    args = parser.parse_args(argv)
    root, folder, head = args.root.resolve(), args.folder.absolute(), args.expected_head
    b.require(b.HEX40.fullmatch(head), "exact invocation HEAD")
    if args.mode in ("reserve", "run"):
        b.require(args.context_sha256 is None and args.execution_sha256 is None and args.index is None,
                  "supervisor mode forbids worker arguments")
    else:
        fresh_command(root, folder, head, args.mode, args.context_sha256,
                      index=args.index, execution_sha=args.execution_sha256)
    if args.mode == "reserve":
        reviewed = preflight(root, head, folder)
        emit("c363_attempt", claim_attempt(root, head, folder))
        emit("c363_preflight", dict(status="PASS", reviewed_source_head=reviewed))
    elif args.mode == "run":
        try:
            run(root, folder, head)
        except BaseException:
            traceback.print_exc()
            emit("run_execution_valid", False)
            raise
    elif args.mode == "module":
        module_worker(root, folder, head, args.context_sha256, args.index)
    elif args.mode == "science":
        science_worker(root, folder, head, args.context_sha256)
    else:
        verify_worker(root, folder, head, args.context_sha256, args.execution_sha256)


if __name__ == "__main__":
    main()
