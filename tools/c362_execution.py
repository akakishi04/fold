"""One reviewed C362 CPU64 pilot: current checks, six fits and saved verification.

The parent C361 public acceptance is provenance only. No C361 learned owner,
raw output or GPU qualification is consumed. Import performs no scientific work.
"""
from __future__ import annotations

import argparse
from collections import Counter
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
from fold_lm.v05_benchmarks import c362_shared_basis_contract as contract

EXPERIMENT_ID, STAGE, REVISION = contract.EXPERIMENT_ID, contract.STAGE, contract.REVISION
SOURCE_ANCHOR = "3944320523d3f7710d22d8438658639e4afce1b5"
REGISTRATION_PATH = "docs/c362-execution-registration.json"
REGISTRATION_SHA = "227a75c01bd73e7812eb977a4ca3a90c8cee65a38893df31f3ece1cc4d232052"
RUN_PREFIX = "c362-shared-basis-byte-pilot-"
ATTEMPT_DIRECTORY = "runs/c362-attempts"
CERTIFICATE_PATH = "runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json"
CERTIFICATE_SHA = "c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5"
PARENT_EXECUTION = "10e520f75809e8247fe29eeaf43a483dfae1fbff"
PARENT_PUBLICATION = "5dc408b1a61682cb31d4c6577502dc4d4b54e6ba"
PARENT_ACCEPTANCE = "142524a07e1b39009f0b3600069a079bcf51a407"
PARENT_LOG = "docs/experiment-run-logs/c361/latest.log"
PARENT_METADATA = "docs/experiment-run-logs/c361/latest.json"
PARENT_LOG_BLOB = "4ce4b448971ac83c410f850504904c4355b8bca3"
PARENT_METADATA_BLOB = "9c3f96b48555f751ab3705f44b594026946c0509"
PARENT_LOG_SHA = "7a4526f9c2d022df3356d4ae9783043b8cd17d3cb06c20f92560d97eb6d08f08"
PARENT_LOG_BYTES = 615476
PARENT_SUMMARY_SHA = "b7d97f8c2c68af14ae995350752c6bef481dc737908d1c70e4144523fb4dd0b3"
PREPARED_DIRECTORY = "data/c360-wikitext-byte-v1"
PREPARED_FILES = ("archive.zip", "documents.json", "manifest.json")
TEST_MODULES = (
    "tests_lm.test_v05_c362_causal_byte_shared_basis",
    "tests_lm.test_v05_c362_shared_basis_science",
    "tests_lm.test_v05_c362_shared_basis_evidence",
    "tests_lm.test_v05_c362_execution",
)
NEW_PATHS = (
    "fold_lm/v05/causal_byte_shared_basis.py",
    "fold_lm/v05_benchmarks/c362_shared_basis_contract.py",
    "fold_lm/v05_benchmarks/model_c362_causal_byte_shared_basis.py",
    "fold_lm/v05_benchmarks/c362_shared_basis_evidence.py",
    *(name.replace(".", "/") + ".py" for name in TEST_MODULES),
    "tools/c362_execution.py", "tools/invoke_c362.ps1",
    "docs/c362-shared-basis-byte-preregistration.md",
    "docs/research-direction-after-c361-to-c362.md",
    "docs/handoff-history/c361-before-c362-shared-basis-pilot.md",
    "docs/c362-execution-registration.md", REGISTRATION_PATH,
)
MODES = ("reserve", "run", "module", "science", "verify")
TRAINING_POLICY = "six-new-two-route-shared-basis-paired-owners-cpu64-v1"
MAX_LOG_BYTES = 16 * 1024 * 1024


def emit(name, value):
    print(name + " = " + b.canonical_bytes(value).decode("utf-8").rstrip(), flush=True)


def model_api():
    return importlib.import_module("fold_lm.v05.causal_byte_shared_basis")


def science_api():
    return importlib.import_module("fold_lm.v05_benchmarks.model_c362_causal_byte_shared_basis")


def evidence_api():
    return importlib.import_module("fold_lm.v05_benchmarks.c362_shared_basis_evidence")


def parent_registration():
    return dict(execution_head=PARENT_EXECUTION, publication_head=PARENT_PUBLICATION,
                acceptance_head=PARENT_ACCEPTANCE, summary_sha256=PARENT_SUMMARY_SHA,
                log_path=PARENT_LOG, log_blob=PARENT_LOG_BLOB, native_log_sha256=PARENT_LOG_SHA,
                native_log_bytes=PARENT_LOG_BYTES, metadata_path=PARENT_METADATA,
                metadata_blob=PARENT_METADATA_BLOB, raw_parent_artifacts_consumed=False)


def registration():
    value = b.read_json(Path(__file__).resolve().parents[1] / REGISTRATION_PATH)
    b.require(b.digest(value) == REGISTRATION_SHA, "C362 registration digest")
    b.require(value["experiment_id"] == EXPERIMENT_ID and value["revision"] == REVISION
              and value["science"] == contract.specification() and value["source_anchor"] == SOURCE_ANCHOR
              and value["parent"] == parent_registration(), "C362 registered science/source/parent")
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
    b.require([(n, s.strip()) for n, s in active] == [("362", "NOT YET JUDGED")],
              "C362 uniquely ACTIVE / NOT YET JUDGED required")
    reviews = re.findall(r"(?m)^c362_post_authoring_review = (\S+)\s*$", sections[0])
    heads = re.findall(r"(?m)^c362_reviewed_source_head = ([0-9a-f]{40})\s*$", sections[0])
    b.require(reviews == ["PASS"] and len(heads) == 1, "C362 independent source review required")
    b.review_bridge(root, head, heads[0])
    return heads[0]


def accepted_parent(root, head, hash_file=b.sha256_file):
    """Authenticate exact public bytes before parsing; no parent raw outputs."""
    tree, payload = b.tree_blobs(root, head), {}
    for name, oid in ((PARENT_LOG, PARENT_LOG_BLOB), (PARENT_METADATA, PARENT_METADATA_BLOB)):
        b.require(tree.get(name) == oid, "accepted C361 publication changed")
        path = b.regular_path(root, name)
        expected = hash_file(path)
        raw = b.verify_source_bytes(path, oid)
        b.require(hashlib.sha256(raw).hexdigest() == expected, "accepted bytes changed while reading")
        payload[name] = raw
    log = payload[PARENT_LOG]
    native = log.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    b.require(len(native) == PARENT_LOG_BYTES and hashlib.sha256(native).hexdigest() == PARENT_LOG_SHA,
              "accepted native C361 log identity")
    lines = log.decode("utf-8").splitlines()
    def one(key):
        rows = [b.strict_loads(s[len(key) + 3:]) for s in lines if s.startswith(key + " = ")]
        b.require(len(rows) == 1, "unique accepted C361 record: " + key)
        return rows[0]
    summary = one("c361_execution_summary_record")
    meta = b.strict_loads(payload[PARENT_METADATA].decode("utf-8"))
    b.require(b.digest(summary) == PARENT_SUMMARY_SHA and summary["commit_sha"] == PARENT_EXECUTION
              and summary["experiment_id"] == "C361-v5f-frozen-precision-runtime"
              and summary["revision"] == "C361-R2" and summary["status"] == "PASS"
              and summary["scientific_execution_valid"] is True
              and summary["current_tests"] == 113 and summary["measurement_processes"] == 36
              and summary["training_updates"] == 0 and summary["gate_f_candidate"] is False
              and summary["production_adoption"] is False and one("run_execution_valid") is True,
              "accepted C361 bounded frozen inference identity")
    b.require(meta["schema"] == "fold-experiment-run-log-v1" and meta["experiment_id"] == "C361"
              and meta["execution_head"] == PARENT_EXECUTION and meta["log_bytes"] == PARENT_LOG_BYTES
              and meta["log_sha256"] == PARENT_LOG_SHA, "accepted C361 publication metadata")
    rows = registration()["direct_inputs"]
    parent_inputs = {row["path"]: row for row in summary["direct_inputs"]}
    b.require(all(row["path"] in parent_inputs and all(row[k] == parent_inputs[row["path"]][k]
                  for k in ("path", "bytes", "sha256")) for row in rows), "inherited prepared corpus bytes")
    return dict(parent_registration(), scientific_status="PASS", scientific_execution_valid=True,
                parent_science_reexecuted=False, gpu_training_qualified=False)


def consumer_pins(root, head):
    tree = b.tree_blobs(root, head)
    names = sorted(set(registration()["allowed_additions"]) | set(b.NON_BASELINE_CONSUMER_FILES))
    b.require(all(name in tree for name in names), "complete explicit consumer pins")
    return {name: tree[name] for name in names}


def direct_inputs(root, hash_file=b.sha256_file):
    rows = registration()["direct_inputs"]
    b.require(len(rows) == 3 and {r["path"] for r in rows}
              == {PREPARED_DIRECTORY + "/" + name for name in PREPARED_FILES}, "only prepared corpus inputs")
    return b.verify_direct_inputs(root, rows, hash_file)


def folder_contract(root, folder):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    b.require(folder.parent == root / "runs" and re.fullmatch(RUN_PREFIX + r"[0-9a-f]{32}", folder.name),
              "registered exclusive C362 folder")
    for path in (root / "runs", root / ATTEMPT_DIRECTORY, folder):
        b.require(not path.is_symlink() and not (hasattr(path, "is_junction") and path.is_junction()),
                  "linked C362 attempt path")
    return folder


def attempt_path(root, head):
    b.require(type(head) is str and b.HEX40.fullmatch(head), "attempt HEAD")
    return Path(root).resolve() / ATTEMPT_DIRECTORY / (head + ".json")


def preflight(root, head, folder):
    root = Path(root).resolve()
    folder = folder_contract(root, folder)
    reviewed = active_guard(root, head)
    b.require(not folder.exists() and not (root / ATTEMPT_DIRECTORY).exists(), "C362 attempt exists; no automatic retry")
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
    return dict(schema="fold-c362-attempt-v1", invocation_head=head, experiment_id=EXPERIMENT_ID,
                revision=REVISION, folder=folder.relative_to(Path(root).resolve()).as_posix(),
                registration_sha256=REGISTRATION_SHA, automatic_retry=False)


def claim_attempt(root, head, folder):
    root, folder = Path(root).resolve(), folder_contract(root, folder)
    path = attempt_path(root, head)
    b.require(not (root / ATTEMPT_DIRECTORY).exists() and not folder.exists(), "exclusive C362 attempt already used")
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
               "-u", str(Path(root) / "tools/c362_execution.py"), "--root", str(root), "--folder", str(folder),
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
                    b.require(now - started <= timeout, "C362 worker timeout")
                    if process.poll() is not None:
                        pending += live.read()
                        b.require(live.tell() <= MAX_LOG_BYTES, "bounded completed worker log")
                        if pending:
                            print(pending.decode("utf-8", errors="backslashreplace"), end="" if pending.endswith(b"\n") else "\n", flush=True)
                        break
                    if now >= heartbeat:
                        emit("c362_heartbeat", dict(phase=label, seconds=round(now - started, 3)))
                        heartbeat = now + 10
                    time.sleep(.1)
        except BaseException:
            shared.stop_process_tree(process)
            raise
    emit("c362_process_exit", dict(phase=label, launcher_pid=process.pid, exit_code=process.returncode,
                                    seconds=round(time.monotonic() - started, 6)))
    b.require(process.returncode == 0, "C362 worker failed; retain attempt; no automatic retry: " + label)
    return process.pid


def worker_context(root, folder, head, sha):
    active_guard(root, head)
    check_attempt(root, head, folder)
    b.require(type(sha) is str and b.HEX64.fullmatch(sha) and b.sha256_file(folder / "context.json") == sha,
              "worker context hash")
    context = b.read_json(folder / "context.json")
    b.require(b.digest(context) == sha and context["schema"] == "fold-c362-context-v1"
              and context["invocation_head"] == head and context["registration_sha256"] == REGISTRATION_SHA
              and context["source_pins"] == b.tree_blobs(root, head)
              and b.source_snapshot(root, head) == context["source"], "worker source/context identity")
    identity = shared.phase_identity(head)
    b.require(identity["runtime_identity_sha256"] == b.digest(context["runtime"]["identity"])
              and direct_inputs(root) == context["direct_inputs"]
              and accepted_parent(root, head) == context["accepted_parent"], "worker runtime/input/parent identity")
    return context, identity


def close_worker(folder, filename, identity, context_sha, payload):
    proof = dict(schema="fold-c362-worker-v1", identity=identity, context_sha256=context_sha, payload=payload)
    b.require(len(b.canonical_bytes(proof)) <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded worker proof")
    path = folder / filename
    b.write_new_json(path, proof)
    emit("c362_worker_record", dict(path=filename, sha256=b.sha256_file(path), record=proof))
    return proof


def read_worker(folder, filename, launcher_pid, context, context_sha, hash_file=b.sha256_file):
    path = b.regular_path(folder, filename)
    b.require(path.stat().st_size <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded saved worker proof")
    expected = hash_file(path)
    proof = b.read_json(path)
    b.require(set(proof) == {"schema", "identity", "context_sha256", "payload"}
              and expected == b.digest(proof) and proof["schema"] == "fold-c362-worker-v1"
              and proof["context_sha256"] == context_sha, "closed worker canonical proof")
    shared.check_phase_identity(proof["identity"], context["invocation_head"], context["runtime"], launcher_pid)
    log = b.regular_path(folder, str(Path(filename).with_suffix(".log")))
    b.require(log.stat().st_size <= MAX_LOG_BYTES, "bounded saved worker console")
    before = hash_file(log)
    raw = log.read_bytes()
    b.require(hashlib.sha256(raw).hexdigest() == before, "worker console changed while reading")
    prefix = "c362_worker_record = "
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
        raise ValueError("C362 saved verifier forbids neural/training/checkpoint work")
    targets = ((torch.nn.Module, "__init__"), (torch.nn.Module, "__call__"),
               (torch, "load"), (torch, "save"), (torch.Tensor, "backward"),
               (torch.autograd, "backward"), (torch.autograd, "grad"),
               (torch.optim.Optimizer, "__init__"), (torch.optim.Optimizer, "add_param_group"))
    with contextlib.ExitStack() as stack:
        for owner, name in targets:
            stack.enter_context(patch.object(owner, name, denied))
        yield


@contextlib.contextmanager
def training_scope():
    """Count registered owners, CPU64 forwards, owned Adam updates and route calls."""
    import torch
    from unittest.mock import patch
    api, spec = model_api(), contract.specification()
    cls = api.CausalByteSharedBasis
    core_classes = {"dense": api.HighPrecisionFixedRoutingCore, "shared": api.SharedBasisFixedRoutingCore}
    models, parameters, cores, optimizers, optimizer_owners = [], {}, {}, [], {}
    active = []
    record = dict(policy=TRAINING_POLICY, model_instances=[], optimizers=[], optimizer_updates=0,
                  backward_calls=0, training_forwards=0, evaluation_forwards=0, core_calls=0,
                  training_core_calls=0, evaluation_core_calls=0, gemm_native_forwards=0,
                  torch_checkpoint_reads=0, torch_checkpoint_writes=0, parent_models_loaded=0)
    init, forward = cls.__init__, cls.forward
    core_forwards = {arm: kind.forward for arm, kind in core_classes.items()}
    optimizer_init, add_group = torch.optim.Optimizer.__init__, torch.optim.Optimizer.add_param_group
    step, backward = torch.optim.Adam.step, torch.autograd.backward

    def register(model, seed, arm, config=None):
        b.require(type(model) is cls and type(seed) is int and seed in contract.SEEDS and arm in contract.ARMS
                  and len(models) < spec["model_constructions"], "registered model construction budget")
        b.require(config is None or getattr(config, "fixture", None) is False, "native scope rejects fixture configuration")
        b.require(sum((r["seed"], r["arm"]) == (seed, arm) for r in record["model_instances"]) < 2,
                  "one trained and one replay owner per seed/arm")
        init(model, seed, arm, config=config)
        api.validate_model(model)
        owned = tuple(model.parameters())
        b.require(owned and all(p.device.type == "cpu" and p.dtype == torch.float64
                  and bool(torch.isfinite(p).all()) and id(p) not in parameters for p in owned)
                  and sum(p.numel() for p in owned) == contract.parameter_count(arm), "fresh finite CPU64 arm parameters")
        pointers = {p.data_ptr() for previous in models for p in previous.parameters()}
        b.require(all(p.data_ptr() not in pointers for p in owned), "independent storage across owners")
        b.require(type(model.core) is core_classes[arm] and id(model.core) not in cores, "registered core owner")
        owner = len(models)
        models.append(model)
        parameters.update({id(p): (p, owner) for p in owned})
        cores[id(model.core)] = owner
        record["model_instances"].append(dict(index=owner, seed=seed, arm=arm,
            parameters=sum(p.numel() for p in owned), training_forwards=0, evaluation_forwards=0,
            core_calls=0, gemm_native_forwards=0))

    def owner_of(items):
        b.require(items and len({id(p) for p in items}) == len(items)
                  and all(id(p) in parameters and parameters[id(p)][0] is p and p.requires_grad
                          and p.device.type == "cpu" and p.dtype == torch.float64 for p in items),
                  "optimizer has foreign or non-float64 parameters")
        owners = {parameters[id(p)][1] for p in items}
        b.require(len(owners) == 1, "optimizer mixes owners")
        owner = next(iter(owners))
        b.require({id(p) for p in items} == {id(p) for p in models[owner].parameters()}, "optimizer omits owner parameters")
        return owner

    def settings(group):
        expected = dict(lr=contract.LR, betas=(0.9, 0.999), eps=1e-8, weight_decay=0,
                        amsgrad=False, maximize=False, foreach=False, capturable=False,
                        differentiable=False, fused=None)
        b.require(all(group.get(k) == value for k, value in expected.items()), "registered Adam settings changed")

    def create_optimizer(optimizer, params, defaults):
        b.require(type(optimizer) is torch.optim.Adam and len(optimizers) < spec["optimizer_constructions"],
                  "registered Adam construction budget")
        supplied = list(params)
        groups = [dict(g, params=list(g["params"])) for g in supplied] if supplied and isinstance(supplied[0], dict) else None
        items = [p for g in groups for p in g["params"]] if groups is not None else supplied
        owner = owner_of(items)
        row = record["model_instances"][owner]
        pair = (row["seed"], row["arm"])
        b.require(pair not in {(r["seed"], r["arm"]) for r in record["optimizers"]}
                  and owner == next(r["index"] for r in record["model_instances"]
                                    if (r["seed"], r["arm"]) == pair), "one Adam on first owner per seed/arm")
        optimizer_owners[id(optimizer)] = (owner, len(optimizers))
        optimizers.append(optimizer)
        optimizer_init(optimizer, groups if groups is not None else supplied, defaults)
        b.require(len(optimizer.param_groups) == 1, "one complete Adam parameter group")
        settings(optimizer.param_groups[0])
        record["optimizers"].append(dict(index=len(optimizers)-1, model_instance=owner,
                                         seed=row["seed"], arm=row["arm"], updates=0))

    def guarded_add_group(optimizer, group):
        b.require(id(optimizer) in optimizer_owners and type(group) is dict and "params" in group,
                  "unowned Adam parameter group")
        items = list(group["params"])
        owner, _ = optimizer_owners[id(optimizer)]
        b.require(owner_of(items) == owner and not optimizer.param_groups, "single owned complete Adam group")
        return add_group(optimizer, dict(group, params=items))

    def guarded_step(optimizer, *args, **kwargs):
        b.require(not args and not kwargs, "Adam closure/alternate update forbidden")
        b.require(id(optimizer) in optimizer_owners, "unowned Adam step")
        owner, index = optimizer_owners[id(optimizer)]
        fitted, observed = record["optimizers"][index], record["model_instances"][owner]
        b.require(len(optimizer.param_groups) == 1
                  and owner_of([p for g in optimizer.param_groups for p in g["params"]]) == owner
                  and fitted["updates"] < contract.STEPS
                  and observed["training_forwards"] == fitted["updates"] + 1
                  and record["backward_calls"] == record["optimizer_updates"] + 1,
                  "Adam owner/update/backward budget")
        settings(optimizer.param_groups[0])
        b.require(all(p.grad is not None and bool(torch.isfinite(p.grad).all()) for p in models[owner].parameters()),
                  "finite gradients for complete owner")
        value = step(optimizer)
        next_step = fitted["updates"] + 1
        for p in models[owner].parameters():
            state = optimizer.state[p]
            b.require(int(state["step"].item()) == next_step and bool(torch.isfinite(p).all())
                      and all(state[k].dtype == torch.float64 and state[k].device.type == "cpu"
                              and state[k].shape == p.shape and bool(torch.isfinite(state[k]).all())
                              for k in ("exp_avg", "exp_avg_sq")), "finite owned Adam continuation state")
        fitted["updates"] += 1
        record["optimizer_updates"] += 1
        return value

    def counted_core(core, *args, **kwargs):
        b.require(id(core) in cores and active and cores[id(core)] == active[-1]["owner"], "unowned/outside model core call")
        owner = cores[id(core)]
        model, frame = models[owner], active[-1]
        b.require(kwargs == {"route_index": contract.ROUTES[len(frame["routes"])]} if len(frame["routes"]) < 2 else False,
                  "exact route zero then route one")
        b.require(len(args) == 2 and all(isinstance(x, torch.Tensor) and x.dtype == torch.float64
                  and x.device.type == "cpu" for x in args), "CPU64 core inputs")
        value = core_forwards[model.arm](core, *args, **kwargs)
        b.require(isinstance(value, torch.Tensor) and value.dtype == torch.float64
                  and value.device.type == "cpu" and bool(torch.isfinite(value).all()), "finite CPU64 core output")
        frame["routes"].append(kwargs["route_index"])
        record["core_calls"] += 1
        record["model_instances"][owner]["core_calls"] += 1
        record["training_core_calls" if frame["training"] else "evaluation_core_calls"] += 1
        return value

    def counted_forward(model, *args, **kwargs):
        owner = next((i for i, m in enumerate(models) if m is model), None)
        b.require(owner is not None and not active, "registered nonnested model forward")
        b.require(args and isinstance(args[0], torch.Tensor) and args[0].dtype == torch.int64
                  and args[0].device.type == "cpu" and len(args) <= 2
                  and (len(args) == 1 or args[1] is None) and set(kwargs) <= {"hidden"}
                  and kwargs.get("hidden") is None, "CPU token batch with fresh hidden state per window")
        row = record["model_instances"][owner]
        training = torch.is_grad_enabled() and model.training
        b.require(training or (not torch.is_grad_enabled() and not model.training), "explicit train or no-grad evaluation")
        if training:
            matches = [r for r in record["optimizers"] if r["model_instance"] == owner]
            b.require(len(matches) == 1 and matches[0]["updates"] == row["training_forwards"] < contract.STEPS
                      and record["training_forwards"] == record["backward_calls"] == record["optimizer_updates"],
                      "one owned forward/backward/update sequence")
        else:
            b.require(record["evaluation_forwards"] < 420 and row["evaluation_forwards"] < 60,
                      "registered evaluation forward budget")
        gemm = model.arm == "shared" and model.core.execution_mode == "gemm_native"
        b.require(not training or not gemm, "materialized training only")
        if gemm:
            completed = [r for r in record["optimizers"] if r["model_instance"] == owner]
            b.require(len(completed) == 1 and completed[0]["updates"] == contract.STEPS,
                      "GEMM crosscheck on completed trained shared owner only")
        b.require(not gemm or record["gemm_native_forwards"] < spec["gemm_native_forwards"], "bounded GEMM crosscheck")
        frame = dict(owner=owner, training=training, routes=[])
        active.append(frame)
        try:
            value = forward(model, *args, **kwargs)
        finally:
            active.pop()
        b.require(frame["routes"] == list(contract.ROUTES), "actual two-route calls per forward")
        b.require(type(value) is tuple and len(value) == 2 and tuple(value[0].shape) == (*args[0].shape, contract.VOCAB)
                  and all(isinstance(x, torch.Tensor) and x.dtype == torch.float64 and x.device.type == "cpu"
                          and bool(torch.isfinite(x).all()) for x in value), "finite CPU64 logits and hidden state")
        key = "training_forwards" if training else "evaluation_forwards"
        record[key] += 1
        row[key] += 1
        if gemm:
            record["gemm_native_forwards"] += 1
            row["gemm_native_forwards"] += 1
        return value

    def counted_backward(*args, **kwargs):
        b.require(record["backward_calls"] < spec["optimizer_updates"]
                  and record["training_forwards"] == record["backward_calls"] + 1
                  and record["backward_calls"] == record["optimizer_updates"], "registered backward sequence/budget")
        value = backward(*args, **kwargs)
        record["backward_calls"] += 1
        return value

    def denied(*args, **kwargs):
        raise ValueError("C362 forbids Torch checkpoints and alternate gradient work")

    with contextlib.ExitStack() as stack:
        for obj, name, replacement in (
            (cls, "__init__", register), (cls, "forward", counted_forward),
            (torch.optim.Optimizer, "__init__", create_optimizer),
            (torch.optim.Optimizer, "add_param_group", guarded_add_group),
            (torch.optim.Adam, "step", guarded_step), (torch.autograd, "backward", counted_backward),
            (torch.autograd, "grad", denied), (torch, "load", denied), (torch, "save", denied),
        ):
            stack.enter_context(patch.object(obj, name, replacement))
        for kind in core_classes.values():
            stack.enter_context(patch.object(kind, "forward", counted_core))
        yield record


def validate_training_scope(record):
    spec = contract.specification()
    instances, optimizers = record["model_instances"], record["optimizers"]
    pairs = {(seed, arm) for seed in contract.SEEDS for arm in contract.ARMS}
    b.require(record["policy"] == TRAINING_POLICY and len(instances) == spec["model_constructions"]
              and Counter((r["seed"], r["arm"]) for r in instances) == Counter({p: 2 for p in pairs})
              and len(optimizers) == spec["optimizer_constructions"]
              and [(r["seed"], r["arm"]) for r in optimizers]
                  == [(seed, arm) for seed in contract.SEEDS for arm in contract.fit_order(seed)]
              and [r["index"] for r in instances] == list(range(12))
              and [r["index"] for r in optimizers] == list(range(6)), "actual model/optimizer identities")
    trained = {r["model_instance"] for r in optimizers}
    b.require(len(trained) == 6 and all(type(i) is int and 0 <= i < len(instances) for i in trained), "six independent fits")
    for r in instances:
        b.require(r["parameters"] == contract.parameter_count(r["arm"])
                  and r["training_forwards"] == (contract.STEPS if r["index"] in trained else 0)
                  and r["evaluation_forwards"] - r["gemm_native_forwards"] == (40 if r["index"] in trained else 20)
                  and r["gemm_native_forwards"] == (20 if r["index"] in trained and r["arm"] == "shared" else 0)
                  and r["core_calls"] == 2 * (r["training_forwards"] + r["evaluation_forwards"]), "per-owner measured work")
    for r in optimizers:
        owner = instances[r["model_instance"]]
        b.require(r["updates"] == contract.STEPS and (r["seed"], r["arm"]) == (owner["seed"], owner["arm"]), "owned fit completion")
    b.require(record["optimizer_updates"] == record["backward_calls"] == record["training_forwards"] == spec["optimizer_updates"]
              and record["evaluation_forwards"] == 420 and record["core_calls"] == spec["core_calls"]
              and record["training_core_calls"] == 2 * spec["optimizer_updates"]
              and record["evaluation_core_calls"] == 840 and record["gemm_native_forwards"] == 60
              and all(sum(r[key] for r in instances) == record[key]
                      for key in ("training_forwards", "evaluation_forwards", "core_calls", "gemm_native_forwards"))
              and record["torch_checkpoint_reads"] == record["torch_checkpoint_writes"] == record["parent_models_loaded"] == 0,
              "closed C362 observed work budget")


def science_file_names():
    names = {"models.json", "initialization.json", "fits.json", "evaluations.json", "dataset.json", "work.json",
             "artifact-manifest.json", "summary.json"}
    for seed in contract.SEEDS:
        for arm in contract.ARMS:
            names.add(f"checkpoints/{seed}-{arm}.json")
            for stage in ("initial", "final", "replay") + (("gemm_native",) if arm == "shared" else ()):
                for split in contract.SPLITS:
                    names.add(f"logits/{seed}-{arm}-{stage}-{split.lower()}.f64")
    return names


def validate_science_receipt(root, folder, head, receipt, hash_file=b.sha256_file):
    expected = {"schema", "experiment_id", "revision", "invocation_head", "specification_sha256",
                "dataset_binding", "summary", "summary_sha256", "files", "work", "science_seconds"}
    b.require(type(receipt) is dict and set(receipt) == expected
              and receipt["schema"] == "fold-c362-science-receipt-v1" and receipt["experiment_id"] == EXPERIMENT_ID
              and receipt["revision"] == REVISION and receipt["invocation_head"] == head
              and receipt["specification_sha256"] == contract.digest(contract.specification())
              and type(receipt["dataset_binding"]) is str and b.HEX64.fullmatch(receipt["dataset_binding"])
              and type(receipt["science_seconds"]) in (int, float) and math.isfinite(receipt["science_seconds"])
              and receipt["science_seconds"] >= 0, "bounded native science receipt identity")
    summary = receipt["summary"]
    b.require(summary["schema"] == "fold-c362-scientific-summary-v1" and summary["experiment_id"] == EXPERIMENT_ID
              and summary["revision"] == REVISION and summary["invocation_head"] == head
              and summary["specification_sha256"] == receipt["specification_sha256"]
              and summary["dataset_binding"] == receipt["dataset_binding"]
              and summary["status"] in ("PASS", "FAIL") and summary["scientific_execution_valid"] is True
              and b.digest(summary) == receipt["summary_sha256"] and summary["work"] == receipt["work"],
              "science summary/work binding")
    science = Path(folder) / "science"
    prefix = science.relative_to(Path(root)).as_posix() + "/"
    rows = receipt["files"]
    b.require(type(rows) is list and len(rows) == 56 and {r["path"] for r in rows}
              == {prefix + name for name in science_file_names()}, "exact science output paths")
    b.verify_direct_inputs(root, rows, hash_file)
    path = b.regular_path(root, prefix + "receipt.json")
    b.require(path.stat().st_size <= contract.MAX_PUBLIC_SUMMARY_BYTES
              and hash_file(path) == b.digest(receipt) and b.read_json(path) == receipt, "canonical saved science receipt")
    b.require(hash_file(science / "summary.json") == receipt["summary_sha256"], "saved scientific summary bytes")
    actual = {p.relative_to(science).as_posix() for p in science.rglob("*") if p.is_file() or p.is_symlink()}
    b.require(actual == science_file_names() | {"receipt.json"}
              and sum(r["bytes"] for r in rows) + path.stat().st_size <= contract.MAX_SCIENCE_BYTES,
              "complete bounded science directory")
    return rows + [b.descriptor(root, path, "c362-science-receipt", hash_file)]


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
    validate_training_scope(observed)
    expected = dict(model_constructions=len(observed["model_instances"]), optimizer_constructions=len(observed["optimizers"]),
                    backward_calls=observed["backward_calls"], optimizer_updates=observed["optimizer_updates"],
                    training_forwards=observed["training_forwards"], evaluation_forwards=observed["evaluation_forwards"],
                    neural_forwards=observed["training_forwards"] + observed["evaluation_forwards"],
                    core_calls=observed["core_calls"], parent_models_loaded=0, test_neural_evaluations=0,
                    memory_sessions_executed=0)
    b.require(work == expected, "producer work differs from independently observed calls")


def science_worker(root, folder, head, context_sha):
    _, identity = worker_context(root, folder, head, context_sha)
    with training_scope() as observed:
        receipt = science_api().run(root, folder / "science", head)
    bind_observed_work(observed, receipt["work"])
    validate_science_receipt(root, folder, head, receipt)
    _, after = worker_context(root, folder, head, context_sha)
    b.require(after == identity, "science worker runtime changed")
    close_worker(folder, "science-worker.json", identity, context_sha,
                 dict(receipt=receipt, receipt_sha256=b.digest(receipt), observed_work=observed))


def verify_proofs(folder, candidate, context, context_sha, hash_file=b.sha256_file):
    groups = loaded_groups()
    b.require(candidate["schema"] == "fold-c362-candidate-v1" and candidate["context_sha256"] == context_sha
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
    with shared.locked_cache(root, folder, "c362-verifier") as cache:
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
    with shared.locked_cache(root, folder, "c362-parent") as cache:
        certificate = b.load_verified_baseline(root, root / CERTIFICATE_PATH, CERTIFICATE_SHA,
            expected_head=head, allowed_additions=registration()["allowed_additions"],
            consumer_source_pins=consumer_pins(root, head), hash_file=cache.sha)
        source = b.source_snapshot(root, head, cache.sha)
        inputs, parent = direct_inputs(root, cache.sha), accepted_parent(root, head, cache.sha)
        cache.sha(attempt_path(root, head))
        cache.sha(folder / "execution-started.json")
        context = dict(schema="fold-c362-context-v1", invocation_head=head, reviewed_source_head=reviewed,
                       registration_sha256=REGISTRATION_SHA, source=source, source_pins=b.tree_blobs(root, head),
                       runtime=certificate["runtime"], direct_inputs=inputs, accepted_parent=parent)
        b.write_new_json(folder / "context.json", context)
        context_sha = cache.sha(folder / "context.json")
        emit("c362_context", dict(sha256=context_sha, parent=parent, direct_inputs=inputs,
             historical_tests_reused=7010, shared_tests_reused=80, historical_tests_reexecuted=False))
        groups = loaded_groups()
        candidate = dict(schema="fold-c362-candidate-v1", invocation_head=head, context_sha256=context_sha, tests=[])
        for index, group in enumerate(groups):
            active_guard(root, head)
            name = f"module-{index:02d}.log"
            emit("c362_phase", dict(phase="current-tests", module=group["module"], count=len(group["test_ids"])))
            pid = run_worker(root, fresh_command(root, folder, head, "module", context_sha, index=index), folder / name, name)
            proof = read_worker(folder, f"module-{index:02d}.json", pid, context, context_sha, cache.sha)
            b.require(proof["payload"]["index"] == index and proof["payload"]["group"] == group, "current module ordering")
            b.check_test_result(proof["payload"]["result"], group["test_ids"])
            candidate["tests"].append(dict(pid=pid, log=name, log_sha256=cache.sha(folder / name),
                                            proof_sha256=cache.sha(folder / f"module-{index:02d}.json")))
        active_guard(root, head)
        emit("c362_phase", dict(phase="science", trained_owners=6, updates_per_owner=contract.STEPS,
                                 next="fresh-saved-only-verifier"))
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
    summary = dict(schema="fold-c362-execution-summary-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
                   revision=REVISION, commit_sha=head, scientific_execution_valid=True, status=result["status"],
                   scientific_result=result, context_sha256=context_sha, registration_sha256=REGISTRATION_SHA,
                   source_tree=source["tree"], candidate_sha256=candidate_sha, verification_sha256=verification_sha,
                   verification_log_sha256=verification_log_sha, direct_inputs=inputs, accepted_parent=parent,
                   current_tests=sum(len(g["test_ids"]) for g in groups), current_test_modules=len(groups),
                   science_processes=1, saved_verifier_processes=1, trained_owners=6, training_updates=3072,
                   science_receipt_sha256=b.digest(receipt), observed_work=proof["payload"]["observed_work"],
                   science_seconds=receipt["science_seconds"], elapsed_seconds=time.monotonic() - started,
                   gate_f_candidate=False, production_adoption=False,
                   q1_reuse=dict(historical_tests=7010, shared_tests=80, rerun=False, gpu_training=False))
    b.require(len(b.canonical_bytes(summary)) <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded public execution summary")
    b.write_new_json(folder / "summary.json", summary)
    emit("c362_science_receipt_record", receipt)
    emit("c362_execution_summary_record", summary)
    emit("c362_execution_summary_sha256", b.sha256_file(folder / "summary.json"))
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
        emit("c362_attempt", claim_attempt(root, head, folder))
        emit("c362_preflight", dict(status="PASS", reviewed_source_head=reviewed))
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
