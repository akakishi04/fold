"""C364-R3: scoped runtime qualification followed by unchanged C364 science.

Two explicitly registered Windows-portability fixtures replace their frozen
R2 counterparts; neither old failure is converted to PASS. The real
PowerShell interface runs before bulk checks; all selected current contracts
and fresh qualification still complete before bounded learning and evaluation.
The experiment consumes no parent weights, raw outputs, or external dataset.
Import performs no scientific work.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib
import inspect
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
import c364_runtime_qualification_r3 as qualification
from fold_lm.v05_benchmarks import c364_local_operator_contract as contract

EXPERIMENT_ID, STAGE, SCIENCE_REVISION = contract.EXPERIMENT_ID, contract.STAGE, contract.REVISION
REVISION = "C364-R3"
SOURCE_ANCHOR = "2b2d335761d9d6f8f24f3abc9819cf88b82937f4"
REGISTRATION_PATH = "docs/c364-r3-execution-registration.json"
REGISTRATION_SHA = "f3ebf43b89d1c99e81227dce908728a31676226252557709f2419a4d43789874"
RUN_PREFIX = "c364-r3-local-operator-consolidation-"
ATTEMPT_DIRECTORY = "runs/c364-r3-attempts"
CERTIFICATE_PATH = "runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json"
CERTIFICATE_SHA = "c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5"
TEST_MODULES = (
    "tests_lm.test_c364_subprocess_transport_r3",
    "tests_lm.test_verification_boundary",
    "tests_lm.test_verification_baseline",
    "tests_lm.test_verification_publication",
    "tests_lm.test_verification_transition",
    "tests_lm.test_v05_c364_factor_graph",
    "tests_lm.test_v05_c364_operator_data",
    "tests_lm.test_v05_c364_local_operator_model",
    "tests_lm.test_v05_c364_local_operator_science",
    "tests_lm.test_v05_c364_local_operator_evidence",
    "tests_lm.test_v05_c364_execution",
    "tests_lm.test_c364_runtime_qualification",
    "tests_lm.test_v05_c364_execution_r1",
    "tests_lm.test_c364_subprocess_transport",
    "tests_lm.test_c364_runtime_qualification_r2",
    "tests_lm.test_v05_c364_execution_r2",
    "tests_lm.test_v05_c364_execution_r3",
)
NEW_PATHS = (
    "tools/c364_execution_r3.py", "tests_lm/test_v05_c364_execution_r3.py",
    "tools/c364_runtime_qualification_r3.py", "tests_lm/test_c364_subprocess_transport_r3.py",
    "tools/c364_runtime_probe_r2.ps1",
    "tools/invoke_c364_r3.ps1", "tools/invoke_active_v5.ps1",
    "docs/c364-r3-execution-registration.md", REGISTRATION_PATH,
)

TEST_REPLACEMENTS = (
    dict(excluded_test_id="tests_lm.test_c364_subprocess_transport.TestSubprocessTransport.test_actual_publisher_refusals_and_local_roundtrip",
         replacement_test_id="tests_lm.test_c364_subprocess_transport_r3.TestSubprocessTransportR3.test_actual_publisher_refusals_and_local_roundtrip",
         reason="WINDOWS_LOCAL_REMOTE_PATH_SEPARATOR"),
    dict(excluded_test_id="tests_lm.test_c364_subprocess_transport.TestSubprocessTransport.test_empty_native_argument_and_child_environment_do_not_mutate_parent",
         replacement_test_id="tests_lm.test_c364_subprocess_transport_r3.TestSubprocessTransportR3.test_empty_native_argument_and_child_environment_do_not_mutate_parent",
         reason="NATIVE_STDERR_NEWLINE"),
)

MODES = ("reserve", "run", "module", "powershell", "qualify", "science", "verify")
TRAINING_POLICY = "bounded-new-local-operator-owners-cpu64-v1"
MAX_LOG_BYTES = 16 * 1024 * 1024


def emit(name, value):
    print(name + " = " + b.canonical_bytes(value).decode("utf-8").rstrip(), flush=True)


def model_api():
    return importlib.import_module("fold_lm.v05.local_operator_consolidation")


def science_api():
    return importlib.import_module("fold_lm.v05_benchmarks.c364_local_operator_experiment")


def evidence_api():
    return importlib.import_module("fold_lm.v05_benchmarks.c364_local_operator_evidence")


def registration():
    value = b.read_json(Path(__file__).resolve().parents[1] / REGISTRATION_PATH)
    b.require(b.digest(value) == REGISTRATION_SHA, "C364 registration digest")
    b.require(value["schema"] == "fold-c364-r3-execution-registration-v1"
              and value["experiment_id"] == EXPERIMENT_ID and value["revision"] == REVISION
              and value["scientific_revision"] == SCIENCE_REVISION
              and value["qualification_id"] == "C364-RUNTIME-Q2"
              and value["expected_runtime_sha256"] == "ce908901714ed8626a178eaf65f8b58b519ea29b2d54070671d126551cf01416"
              and value["stage"] == STAGE and value["scientific_execution_automatic_retry"] is False
              and value["science"] == contract.specification() and value["source_anchor"] == SOURCE_ANCHOR
              and value["direct_inputs"] == [], "C364 registered science/source/input boundary")
    additions = value["allowed_additions"]
    b.require(type(additions) is list and len(additions) == len(set(additions))
              and all(b.safe_relative(p) == p for p in additions)
              and set(NEW_PATHS) <= set(additions), "explicit additive source inventory")
    b.require([g["module"] for g in value["tests"]] == list(TEST_MODULES)
              and type(value["worker_timeout_seconds"]) is int and value["worker_timeout_seconds"] > 0
              and value["max_science_output_bytes"] == contract.MAX_SCIENCE_BYTES,
              "registered current modules and bounded workers")
    b.require(value.get("current_test_exclusions") == [row["excluded_test_id"] for row in TEST_REPLACEMENTS]
              and value.get("current_test_replacements") == list(TEST_REPLACEMENTS),
              "only the two explicit Windows-portability replacements are registered")
    return value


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
    b.require([(n, s.strip()) for n, s in active] == [("364", "NOT YET JUDGED")],
              "C364 uniquely ACTIVE / NOT YET JUDGED required")
    revisions = re.findall(r"(?m)^c364_execution_revision = (\S+)\s*$", sections[0])
    b.require(revisions == [REVISION], "unique C364-R3 execution revision required")
    reviews = re.findall(r"(?m)^c364_r3_post_authoring_review = (\S+)\s*$", sections[0])
    heads = re.findall(r"(?m)^c364_r3_reviewed_source_head = ([0-9a-f]{40})\s*$", sections[0])
    b.require(reviews == ["PASS"] and len(heads) == 1, "C364 independent source review required")
    b.review_bridge(root, head, heads[0])
    return heads[0]


def consumer_pins(root, head):
    tree = b.tree_blobs(root, head)
    names = sorted(set(registration()["allowed_additions"]) | set(b.NON_BASELINE_CONSUMER_FILES))
    b.require(all(name in tree for name in names), "complete explicit consumer pins")
    return {name: tree[name] for name in names}


def direct_inputs(root, hash_file=b.sha256_file):
    rows = registration()["direct_inputs"]
    b.require(type(rows) is list and not rows, "C364 consumes no parent artifact or external archive")
    # The frozen shared verifier requires a nonempty descriptor list. C364 has
    # no external data input; newly generated output closures use it below.
    return []


def folder_contract(root, folder):
    root, folder = Path(root).resolve(), Path(folder).absolute()
    b.require(folder.parent == root / "runs" and re.fullmatch(RUN_PREFIX + r"[0-9a-f]{32}", folder.name),
              "registered exclusive C364 folder")
    for path in (root / "runs", root / ATTEMPT_DIRECTORY, folder):
        b.require(not path.is_symlink() and not (hasattr(path, "is_junction") and path.is_junction()),
                  "linked C364 attempt path")
    return folder


def attempt_path(root, head):
    b.require(type(head) is str and b.HEX40.fullmatch(head), "attempt HEAD")
    return Path(root).resolve() / ATTEMPT_DIRECTORY / (head + ".json")


def preflight(root, head, folder):
    root = Path(root).resolve()
    folder = folder_contract(root, folder)
    reviewed = active_guard(root, head)
    b.require(not folder.exists() and not (root / ATTEMPT_DIRECTORY).exists(), "C364 attempt exists; no automatic retry")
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
    return dict(schema="fold-c364-r3-attempt-v1", invocation_head=head, experiment_id=EXPERIMENT_ID,
                revision=REVISION, folder=folder.relative_to(Path(root).resolve()).as_posix(),
                registration_sha256=REGISTRATION_SHA, automatic_retry=False)


def claim_attempt(root, head, folder):
    root, folder = Path(root).resolve(), folder_contract(root, folder)
    path = attempt_path(root, head)
    b.require(not (root / ATTEMPT_DIRECTORY).exists() and not folder.exists(), "exclusive C364 attempt already used")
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


def selected_tests(module, expected_ids):
    """Keep every loaded case except the two exact preregistered predecessors."""
    b.require(type(module) is str and module in TEST_MODULES, "registered current module")
    loaded = list(shared.flatten(unittest.defaultTestLoader.loadTestsFromName(module)))
    ids = [test.id() for test in loaded]
    excluded = {row["excluded_test_id"] for row in TEST_REPLACEMENTS
                if row["excluded_test_id"].startswith(module + ".")}
    b.require(loaded and all(type(test).__module__ == module for test in loaded)
              and len(ids) == len(set(ids)) and excluded <= set(ids),
              "complete actual loader including each replaced predecessor exactly once")
    selected = [test for test in loaded if test.id() not in excluded]
    b.require(type(expected_ids) is list and selected
              and [test.id() for test in selected] == expected_ids,
              "registered selected IDs changed; unregistered omission forbidden")
    return selected


def loaded_groups():
    expected = registration()["tests"]
    b.require([row["module"] for row in expected] == list(TEST_MODULES), "complete ordered current module inventory")
    result = []
    for group in expected:
        tests = selected_tests(group["module"], group["test_ids"])
        row = dict(module=group["module"], test_ids=[test.id() for test in tests])
        b.require(row == group, "exact registered current group fields")
        result.append(row)
    ids = [tid for group in result for tid in group["test_ids"]]
    b.require(len(ids) == len(set(ids))
              and all(row["excluded_test_id"] not in ids and row["replacement_test_id"] in ids
                      for row in TEST_REPLACEMENTS),
              "unique current IDs and complete explicit portability replacements")
    return result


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
               "-u", str(Path(root) / "tools/c364_execution_r3.py"), "--root", str(root), "--folder", str(folder),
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
                    b.require(now - started <= timeout, "C364 worker timeout")
                    if process.poll() is not None:
                        pending += live.read()
                        b.require(live.tell() <= MAX_LOG_BYTES, "bounded completed worker log")
                        if pending:
                            print(pending.decode("utf-8", errors="backslashreplace"), end="" if pending.endswith(b"\n") else "\n", flush=True)
                        break
                    if now >= heartbeat:
                        emit("c364_heartbeat", dict(phase=label, seconds=round(now - started, 3)))
                        heartbeat = now + 10
                    time.sleep(.1)
        except BaseException:
            shared.stop_process_tree(process)
            raise
    emit("c364_process_exit", dict(phase=label, launcher_pid=process.pid, exit_code=process.returncode,
                                    seconds=round(time.monotonic() - started, 6)))
    b.require(process.returncode == 0, "C364 worker failed; retain attempt; no automatic retry: " + label)
    return process.pid


def worker_context(root, folder, head, sha):
    active_guard(root, head)
    check_attempt(root, head, folder)
    b.require(type(sha) is str and b.HEX64.fullmatch(sha) and b.sha256_file(folder / "context.json") == sha,
              "worker context hash")
    context = b.read_json(folder / "context.json")
    b.require(b.digest(context) == sha and context["schema"] == "fold-c364-r3-context-v1"
              and context["invocation_head"] == head and context["registration_sha256"] == REGISTRATION_SHA
              and context["execution_revision"] == REVISION and context["scientific_revision"] == SCIENCE_REVISION
              and context["source_pins"] == b.tree_blobs(root, head)
              and b.source_snapshot(root, head) == context["source"], "worker source/context identity")
    identity = shared.phase_identity(head)
    b.require(identity["runtime_identity_sha256"] == b.digest(context["runtime"]["identity"])
              and direct_inputs(root) == context["direct_inputs"], "worker runtime/input identity")
    return context, identity


def close_worker(folder, filename, identity, context_sha, payload):
    proof = dict(schema="fold-c364-r3-worker-v1", identity=identity, context_sha256=context_sha, payload=payload)
    b.require(len(b.canonical_bytes(proof)) <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded worker proof")
    path = folder / filename
    b.write_new_json(path, proof)
    emit("c364_worker_record", dict(path=filename, sha256=b.sha256_file(path), record=proof))
    return proof


def read_worker(folder, filename, launcher_pid, context, context_sha, hash_file=b.sha256_file):
    path = b.regular_path(folder, filename)
    b.require(path.stat().st_size <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded saved worker proof")
    expected = hash_file(path)
    proof = b.read_json(path)
    b.require(set(proof) == {"schema", "identity", "context_sha256", "payload"}
              and expected == b.digest(proof) and proof["schema"] == "fold-c364-r3-worker-v1"
              and proof["context_sha256"] == context_sha, "closed worker canonical proof")
    shared.check_phase_identity(proof["identity"], context["invocation_head"], context["runtime"], launcher_pid)
    log = b.regular_path(folder, str(Path(filename).with_suffix(".log")))
    b.require(log.stat().st_size <= MAX_LOG_BYTES, "bounded saved worker console")
    before = hash_file(log)
    raw = log.read_bytes()
    b.require(hashlib.sha256(raw).hexdigest() == before, "worker console changed while reading")
    prefix = "c364_worker_record = "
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
        raise ValueError("C364 saved verifier forbids neural/training/checkpoint work")
    targets = ((torch.nn.Module, "__init__"), (torch.nn.Module, "__call__"),
               (torch, "load"), (torch, "save"), (torch.Tensor, "backward"),
               (torch.autograd, "backward"), (torch.autograd, "grad"),
               (torch.optim.Optimizer, "__init__"), (torch.optim.Optimizer, "add_param_group"))
    with contextlib.ExitStack() as stack:
        for owner, name in targets:
            stack.enter_context(patch.object(owner, name, denied))
        yield


def owner_plan():
    """The immutable plan is the budget, never an observed scientific result."""
    plan = contract.owner_plan()
    fields = {"seed", "arm", "motif", "role", "parameters", "training_forwards",
              "evaluation_forwards", "optimizer_updates"}
    b.require(type(plan) is list and plan and all(type(row) is dict and set(row) == fields for row in plan),
              "registered exact owner plan")
    for row in plan:
        b.require(type(row["seed"]) is int and row["seed"] >= 0
                  and row["arm"] in contract.ARMS and row["role"] in ("TRAINED", "REPLAY")
                  and type(row["motif"]) is str and row["motif"]
                  and all(type(row[key]) is int and row[key] >= 0 for key in
                          ("parameters", "training_forwards", "evaluation_forwards", "optimizer_updates"))
                  and row["parameters"] > 0 and row["training_forwards"] == row["optimizer_updates"]
                  and (row["optimizer_updates"] > 0) == (row["role"] == "TRAINED"),
                  "registered bounded owner work")
    identities = [(row["seed"], row["arm"], row["motif"], row["role"]) for row in plan]
    b.require(len(set(identities)) == len(identities), "unique registered owner identities")
    return plan


@contextlib.contextmanager
def training_scope():
    """Observe actual finite CPU64 owners and one forward/backward/Adam sequence.

    All neural forwards count, including initial, replay, warmup and timing work.
    Optimizers cannot mix or omit owner parameters, or train replay owners.
    """
    import torch
    from unittest.mock import patch
    cls = science_api().model_class()
    plan = owner_plan()
    model_list, parameters, optimizer_list, optimizer_owners = [], {}, [], {}
    active = []
    record = dict(policy=TRAINING_POLICY, model_instances=[], optimizers=[],
                  model_constructions=0, optimizer_constructions=0,
                  backward_calls=0, optimizer_updates=0, training_forwards=0,
                  evaluation_forwards=0, neural_forwards=0, parent_models_loaded=0,
                  torch_checkpoint_reads=0, torch_checkpoint_writes=0)
    init, forward = cls.__init__, cls.forward
    optimizer_init, add_group = torch.optim.Optimizer.__init__, torch.optim.Optimizer.add_param_group
    step, backward = torch.optim.Adam.step, torch.autograd.backward
    backward_signature = inspect.signature(backward)

    def runtime():
        b.require(torch.get_num_threads() == 2 and torch.are_deterministic_algorithms_enabled(),
                  "registered deterministic two-thread CPU runtime")

    def register(model, seed, arm, motif, role="TRAINED", configuration=None):
        runtime()
        index = len(model_list)
        b.require(type(model) is cls and index < len(plan), "registered model construction budget")
        expected = plan[index]
        b.require(type(seed) is int and (seed, arm, motif, role)
                  == tuple(expected[key] for key in ("seed", "arm", "motif", "role")),
                  "registered model identity and construction order")
        b.require(configuration is None or (type(configuration) is dict and set(configuration) == {"fixture"}
                                           and configuration["fixture"] is False),
                  "native training scope rejects fixture or alternate configuration")
        init(model, seed, arm, motif, role=role, configuration=configuration)
        owned = tuple(model.parameters())
        b.require(owned and all(p.device.type == "cpu" and p.dtype == torch.float64
                  and p.requires_grad and bool(torch.isfinite(p).all()) and id(p) not in parameters for p in owned)
                  and sum(p.numel() for p in owned) == expected["parameters"],
                  "fresh finite CPU64 complete owner parameters")
        pointers = {p.data_ptr() for previous in model_list for p in previous.parameters()}
        b.require(len({p.data_ptr() for p in owned}) == len(owned)
                  and all(p.data_ptr() not in pointers for p in owned), "independent storage across owners")
        b.require(all(getattr(model, key) == expected[key] for key in ("seed", "arm", "motif", "role")),
                  "constructed model identity")
        model_list.append(model)
        parameters.update({id(p): (p, index) for p in owned})
        record["model_instances"].append(dict(index=index, seed=seed, arm=arm, motif=motif, role=role,
            parameters=sum(p.numel() for p in owned), training_forwards=0, evaluation_forwards=0,
            optimizer_updates=0))
        record["model_constructions"] += 1

    def owner_of(items):
        b.require(items and len({id(p) for p in items}) == len(items)
                  and all(id(p) in parameters and parameters[id(p)][0] is p and p.requires_grad
                          and p.device.type == "cpu" and p.dtype == torch.float64 for p in items),
                  "optimizer has foreign or non-float64 parameters")
        owners = {parameters[id(p)][1] for p in items}
        b.require(len(owners) == 1, "optimizer mixes owners")
        index = next(iter(owners))
        b.require({id(p) for p in items} == {id(p) for p in model_list[index].parameters()},
                  "optimizer omits owner parameters")
        return index

    def settings(group):
        expected = dict(lr=contract.LR, betas=(0.9, 0.999), eps=1e-8, weight_decay=0,
                        amsgrad=False, maximize=False, foreach=False, capturable=False,
                        differentiable=False, fused=None)
        b.require(all(group.get(key) == value for key, value in expected.items()), "registered Adam settings changed")

    def create_optimizer(optimizer, params, defaults):
        b.require(type(optimizer) is torch.optim.Adam, "only registered Adam optimizer")
        supplied = list(params)
        groups = [dict(group, params=list(group["params"])) for group in supplied] \
            if supplied and isinstance(supplied[0], dict) else None
        items = [p for group in groups for p in group["params"]] if groups is not None else supplied
        owner = owner_of(items)
        b.require(plan[owner]["optimizer_updates"] > 0
                  and owner not in {row["model_instance"] for row in record["optimizers"]},
                  "one Adam per trained owner; replay owners cannot train")
        expected_order = [index for index, row in enumerate(plan) if row["optimizer_updates"] > 0]
        b.require(len(optimizer_list) < len(expected_order)
                  and owner == expected_order[len(optimizer_list)], "registered optimizer order")
        optimizer_owners[id(optimizer)] = (owner, len(optimizer_list))
        optimizer_list.append(optimizer)
        optimizer_init(optimizer, groups if groups is not None else supplied, defaults)
        b.require(len(optimizer.param_groups) == 1, "one complete Adam parameter group")
        settings(optimizer.param_groups[0])
        record["optimizers"].append(dict(index=len(optimizer_list) - 1, model_instance=owner, updates=0))
        record["optimizer_constructions"] += 1

    def guarded_add_group(optimizer, group):
        b.require(id(optimizer) in optimizer_owners and type(group) is dict and "params" in group,
                  "unowned Adam parameter group")
        items = list(group["params"])
        owner, _ = optimizer_owners[id(optimizer)]
        b.require(owner_of(items) == owner and not optimizer.param_groups, "single complete owned Adam group")
        return add_group(optimizer, dict(group, params=items))

    def guarded_step(optimizer, *args, **kwargs):
        runtime()
        b.require(not args and not kwargs and id(optimizer) in optimizer_owners,
                  "unowned Adam step or alternate closure")
        owner, index = optimizer_owners[id(optimizer)]
        observed, fitted = record["model_instances"][owner], record["optimizers"][index]
        b.require(len(optimizer.param_groups) == 1
                  and owner_of([p for group in optimizer.param_groups for p in group["params"]]) == owner
                  and fitted["updates"] < plan[owner]["optimizer_updates"]
                  and observed["training_forwards"] == fitted["updates"] + 1
                  and record["backward_calls"] == record["optimizer_updates"] + 1,
                  "owned Adam forward/backward/update budget")
        settings(optimizer.param_groups[0])
        b.require(all(p.grad is not None and bool(torch.isfinite(p.grad).all())
                      for p in model_list[owner].parameters()), "finite gradients for complete owner")
        value = step(optimizer)
        next_step = fitted["updates"] + 1
        for p in model_list[owner].parameters():
            state = optimizer.state[p]
            b.require(int(state["step"].item()) == next_step and bool(torch.isfinite(p).all())
                      and all(state[key].dtype == torch.float64 and state[key].device.type == "cpu"
                              and state[key].shape == p.shape and bool(torch.isfinite(state[key]).all())
                              for key in ("exp_avg", "exp_avg_sq")), "finite owned Adam continuation state")
        fitted["updates"] += 1
        observed["optimizer_updates"] += 1
        record["optimizer_updates"] += 1
        return value

    def counted_forward(model, *args, **kwargs):
        runtime()
        owner = next((index for index, instance in enumerate(model_list) if instance is model), None)
        b.require(owner is not None and not active, "registered nonnested local operator forward")
        b.require(len(args) == 1 and not kwargs and isinstance(args[0], torch.Tensor)
                  and args[0].device.type == "cpu" and args[0].dtype == torch.float64
                  and args[0].ndim == 2 and args[0].shape[0] > 0 and args[0].shape[1] == 34
                  and bool(torch.isfinite(args[0]).all()), "finite CPU64 local operator interface")
        expected, observed = plan[owner], record["model_instances"][owner]
        b.require(all(getattr(model, key) == expected[key] for key in ("seed", "arm", "motif", "role")),
                  "unchanged model identity")
        training = torch.is_grad_enabled() and model.training
        b.require(training or (not torch.is_grad_enabled() and not model.training),
                  "explicit train or no-grad evaluation")
        key = "training_forwards" if training else "evaluation_forwards"
        b.require(observed[key] < expected[key], "registered per-owner forward budget")
        if training:
            owned_optimizers = [row for row in record["optimizers"] if row["model_instance"] == owner]
            b.require(len(owned_optimizers) == 1 and owned_optimizers[0]["updates"] == observed[key]
                      and record["training_forwards"] == record["backward_calls"] == record["optimizer_updates"],
                      "one owned forward/backward/update sequence")
        active.append(owner)
        try:
            value = forward(model, *args)
        finally:
            active.pop()
        b.require(isinstance(value, torch.Tensor) and value.dtype == torch.float64 and value.device.type == "cpu"
                  and tuple(value.shape) == (args[0].shape[0], 8) and bool(torch.isfinite(value).all()),
                  "finite CPU64 unnormalized boundary logfactor")
        record[key] += 1
        observed[key] += 1
        record["neural_forwards"] += 1
        return value

    def counted_backward(*args, **kwargs):
        arguments = backward_signature.bind(*args, **kwargs)
        arguments.apply_defaults()
        b.require(record["training_forwards"] == record["backward_calls"] + 1
                  and record["backward_calls"] == record["optimizer_updates"]
                  and arguments.arguments["create_graph"] is False
                  and (arguments.arguments["retain_graph"] is None
                       or arguments.arguments["retain_graph"] is False), "registered backward sequence/budget")
        value = backward(*args, **kwargs)
        record["backward_calls"] += 1
        return value

    def denied(*args, **kwargs):
        raise ValueError("C364 forbids Torch checkpoints and alternate gradient work")

    with contextlib.ExitStack() as stack:
        for obj, name, replacement in (
            (cls, "__init__", register), (cls, "forward", counted_forward),
            (torch.optim.Optimizer, "__init__", create_optimizer),
            (torch.optim.Optimizer, "add_param_group", guarded_add_group),
            (torch.optim.Adam, "step", guarded_step), (torch.autograd, "backward", counted_backward),
            (torch.autograd, "grad", denied), (torch, "load", denied), (torch, "save", denied),
        ):
            stack.enter_context(patch.object(obj, name, replacement))
        yield record


def validate_training_scope(record):
    plan = owner_plan()
    work = contract.expected_work()
    b.require(type(record) is dict and record.get("policy") == TRAINING_POLICY
              and set(record) == set(work) | {"policy", "model_instances", "optimizers",
                                             "torch_checkpoint_reads", "torch_checkpoint_writes"},
              "exact observed work schema")
    b.require(all(type(record[key]) is int and record[key] == expected for key, expected in work.items())
              and type(record["torch_checkpoint_reads"]) is int and record["torch_checkpoint_reads"] == 0
              and type(record["torch_checkpoint_writes"]) is int and record["torch_checkpoint_writes"] == 0,
              "closed observed work budget")
    rows = record["model_instances"]
    expected_rows = [dict(index=index, **row) for index, row in enumerate(plan)]
    b.require(rows == expected_rows and all(type(row[key]) is int for row in rows for key in
              ("index", "seed", "parameters", "training_forwards", "evaluation_forwards", "optimizer_updates")),
              "exact observed model identities and per-owner work")
    trained = [index for index, row in enumerate(plan) if row["optimizer_updates"] > 0]
    optimizers = [dict(index=index, model_instance=owner, updates=plan[owner]["optimizer_updates"])
                  for index, owner in enumerate(trained)]
    b.require(record["optimizers"] == optimizers and all(type(row[key]) is int
              for row in record["optimizers"] for key in ("index", "model_instance", "updates")),
              "exact observed owned optimizer work")
    b.require(record["model_constructions"] == len(rows)
              and record["optimizer_constructions"] == len(optimizers)
              and record["training_forwards"] == record["backward_calls"] == record["optimizer_updates"]
              and record["neural_forwards"] == record["training_forwards"] + record["evaluation_forwards"]
              and all(sum(row[key] for row in rows) == record[key]
                      for key in ("training_forwards", "evaluation_forwards", "optimizer_updates")),
              "independently observed aggregate work")


def science_file_names():
    names = contract.science_file_names()
    b.require(type(names) in (list, tuple, set, frozenset)
              and len(names) == len(set(names)) and "receipt.json" not in names
              and all(b.safe_relative(name) == name for name in names), "registered science file inventory")
    return set(names)


def validate_science_receipt(root, folder, head, receipt, hash_file=b.sha256_file):
    expected = {"schema", "experiment_id", "revision", "invocation_head", "specification_sha256",
                "dataset_binding", "summary", "summary_sha256", "files", "work", "science_seconds"}
    b.require(type(receipt) is dict and set(receipt) == expected
              and receipt["schema"] == "fold-c364-science-receipt-v1" and receipt["experiment_id"] == EXPERIMENT_ID
              and receipt["revision"] == SCIENCE_REVISION and receipt["invocation_head"] == head
              and receipt["specification_sha256"] == contract.digest(contract.specification())
              and type(receipt["dataset_binding"]) is str and b.HEX64.fullmatch(receipt["dataset_binding"])
              and type(receipt["science_seconds"]) in (int, float) and math.isfinite(receipt["science_seconds"])
              and receipt["science_seconds"] >= 0, "bounded native science receipt identity")
    summary = receipt["summary"]
    b.require(summary["schema"] == "fold-c364-scientific-summary-v1" and summary["experiment_id"] == EXPERIMENT_ID
              and summary["revision"] == SCIENCE_REVISION and summary["invocation_head"] == head
              and summary["specification_sha256"] == receipt["specification_sha256"]
              and summary["dataset_binding"] == receipt["dataset_binding"]
              and summary["status"] in ("PASS", "FAIL") and summary["scientific_execution_valid"] is True
              and b.digest(summary) == receipt["summary_sha256"] and summary["work"] == receipt["work"],
              "science summary/work binding")
    science = Path(folder) / "science"
    prefix = science.relative_to(Path(root)).as_posix() + "/"
    rows = receipt["files"]
    b.require(type(rows) is list and len(rows) == len(science_file_names()) and {r["path"] for r in rows}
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
    return rows + [b.descriptor(root, path, "c364-science-receipt", hash_file)]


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


def bind_observed_work(observed, work):
    validate_training_scope(observed)
    b.require(work == contract.expected_work(), "producer work differs from registered work")
    expected = {key: observed[key] for key in contract.expected_work()}
    b.require(work == expected, "producer work differs from independently observed calls")


def science_worker(root, folder, head, context_sha, qualification_sha):
    context, identity = worker_context(root, folder, head, context_sha)
    require_runtime_readiness(root, folder, context, context_sha, qualification_sha)
    with training_scope() as observed:
        receipt = science_api().run(root, folder / "science", head)
    bind_observed_work(observed, receipt["work"])
    validate_science_receipt(root, folder, head, receipt)
    _, after = worker_context(root, folder, head, context_sha)
    b.require(after == identity, "science worker runtime changed")
    close_worker(folder, "science-worker.json", identity, context_sha,
                 dict(receipt=receipt, receipt_sha256=b.digest(receipt), observed_work=observed))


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
              and candidate["schema"] == "fold-c364-runtime-qualification-candidate-v1"
              and candidate["qualification_id"] == "C364-RUNTIME-Q2"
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
    return dict(qualification_id="C364-RUNTIME-Q2", qualification_candidate_sha256=candidate_sha,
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
    with shared.locked_cache(root, folder, "c364-r3-qualification-verifier") as cache:
        b.require(cache.sha(folder / "context.json") == context_sha
                  and cache.sha(folder / "qualification-candidate.json") == execution_sha,
                  "leased qualification context/candidate")
        candidate = b.read_json(folder / "qualification-candidate.json")
        b.require(b.digest(candidate) == execution_sha, "canonical qualification candidate")
        with saved_only():
            checked = qualification.prepare_context(root, head, registration()["allowed_additions"],
                                                    consumer_pins(root, head), cache.sha)
            b.require(checked == prepared_context(context), "fresh qualification source/runtime/input equality")
            groups, probe = verify_qualification_candidate(root, folder, candidate, context, context_sha, cache.sha)
        b.require(b.native_runtime_identity() == context["runtime"]["identity"], "qualification verifier CPU identity")
        active_guard(root, head)
    # This is a within-attempt readiness proof, not an accepted reusable certificate.
    close_worker(folder, "runtime-qualification.json", identity, context_sha,
                 qualification_payload(execution_sha, context, groups, probe))


def require_runtime_readiness(root, folder, context, context_sha, readiness_sha, hash_file=b.sha256_file):
    b.require(type(readiness_sha) is str and b.HEX64.fullmatch(readiness_sha), "explicit runtime readiness digest")
    path = b.regular_path(folder, "runtime-readiness.json")
    b.require(path.stat().st_size <= contract.MAX_PUBLIC_SUMMARY_BYTES and hash_file(path) == readiness_sha,
              "runtime readiness bytes")
    value = b.read_json(path)
    b.require(type(value) is dict and set(value) == {"schema", "qualification_id", "invocation_head", "context_sha256",
                  "candidate_sha256", "verification_pid", "verification_sha256", "verification_log_sha256"}
              and b.digest(value) == readiness_sha and value["schema"] == "fold-c364-runtime-readiness-v1"
              and value["qualification_id"] == "C364-RUNTIME-Q2"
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
    b.require(candidate["schema"] == "fold-c364-r3-candidate-v1" and candidate["context_sha256"] == context_sha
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
    with shared.locked_cache(root, folder, "c364-r3-verifier") as cache:
        b.require(cache.sha(folder / "context.json") == context_sha
                  and cache.sha(folder / "execution-candidate.json") == execution_sha, "leased context/candidate")
        with saved_only():
            checked = qualification.prepare_context(root, head, registration()["allowed_additions"],
                                                    consumer_pins(root, head), cache.sha)
        b.require(checked == prepared_context(context), "saved verifier complete source/runtime/input equality")
        b.require(candidate["runtime_readiness_sha256"] == qualification_sha
                  and direct_inputs(root, cache.sha) == context["direct_inputs"], "saved verifier readiness/input binding")
        receipt = verify_proofs(root, folder, candidate, context, context_sha, cache.sha)
        outputs = validate_science_receipt(root, folder, head, receipt, cache.sha)
        b.require(outputs == candidate["science_outputs"], "saved output receipt inventory")
        with saved_only():
            summary = evidence_api().verify_outputs(root, folder / "science", head)
        b.require(summary == receipt["summary"], "independent recomputed summary differs")
        b.require(b.native_runtime_identity() == context["runtime"]["identity"], "saved verifier CPU runtime changed")
        active_guard(root, head)
    # This proof is emitted only after the independent lease cache final reread.
    close_worker(folder, "independent-verification.json", identity, context_sha,
                 dict(execution_sha256=execution_sha, runtime_readiness_sha256=qualification_sha, scientific_summary=summary,
                      model_constructions=0, optimizer_constructions=0, backward_calls=0, neural_forwards=0))


def run(root, folder, head):
    root, folder = Path(root).resolve(), folder_contract(root, folder)
    reviewed = active_guard(root, head)
    check_attempt(root, head, folder)
    b.write_new_json(folder / "execution-started.json", dict(invocation_head=head, experiment_id=EXPERIMENT_ID,
                                                           execution_revision=REVISION))
    started = time.monotonic()
    with shared.locked_cache(root, folder, "c364-r3-parent") as cache:
        prepared = qualification.prepare_context(root, head, registration()["allowed_additions"],
                                                 consumer_pins(root, head), cache.sha)
        source, runtime = prepared["source"], prepared["runtime"]
        inputs = direct_inputs(root, cache.sha)
        cache.sha(attempt_path(root, head))
        cache.sha(folder / "execution-started.json")
        context = dict(schema="fold-c364-r3-context-v1", invocation_head=head, reviewed_source_head=reviewed,
                       execution_revision=REVISION, scientific_revision=SCIENCE_REVISION,
                       registration_sha256=REGISTRATION_SHA, source=source, source_pins=b.tree_blobs(root, head),
                       runtime=runtime, direct_inputs=inputs,
                       qualification={k: v for k, v in prepared.items() if k not in {"source", "runtime"}})
        b.write_new_json(folder / "context.json", context)
        context_sha = cache.sha(folder / "context.json")
        emit("c364_context", dict(sha256=context_sha, direct_inputs=inputs, execution_revision=REVISION,
             scientific_revision=SCIENCE_REVISION, runtime_sha256=b.digest(runtime), qualification_id="C364-RUNTIME-Q2",
             historical_tests_reexecuted=False, historical_test_results_promoted_to_new_runtime=False,
             q1_scope="HISTORICAL_EVIDENCE_ONLY"))
        groups = loaded_groups()
        emit("c364_test_replacements", dict(
            exclusions=[row["excluded_test_id"] for row in TEST_REPLACEMENTS],
            replacements=list(TEST_REPLACEMENTS), excluded_tests_reexecuted=False,
            failed_predecessor_results_preserved=True))
        candidate = dict(schema="fold-c364-r3-candidate-v1", invocation_head=head, context_sha256=context_sha, tests=[])
        active_guard(root, head)
        emit("c364_phase", dict(phase="native-powershell-interface", qualification_id="C364-RUNTIME-Q2"))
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
            emit("c364_phase", dict(phase="current-tests", module=group["module"], count=len(group["test_ids"])))
            pid = run_worker(root, fresh_command(root, folder, head, "module", context_sha, index=index), folder / name, name)
            proof = read_worker(folder, f"module-{index:02d}.json", pid, context, context_sha, cache.sha)
            b.require(proof["payload"]["index"] == index and proof["payload"]["group"] == group, "current module ordering")
            b.check_test_result(proof["payload"]["result"], group["test_ids"])
            candidate["tests"].append(dict(pid=pid, log=name, log_sha256=cache.sha(folder / name),
                                            proof_sha256=cache.sha(folder / f"module-{index:02d}.json")))
        q_candidate = dict(schema="fold-c364-runtime-qualification-candidate-v1", qualification_id="C364-RUNTIME-Q2",
                           execution_revision=REVISION, invocation_head=head, context_sha256=context_sha,
                           tests=candidate["tests"], powershell=powershell_record)
        verify_qualification_candidate(root, folder, q_candidate, context, context_sha, cache.sha)
        b.write_new_json(folder / "qualification-candidate.json", q_candidate)
        q_candidate_sha = cache.sha(folder / "qualification-candidate.json")
        emit("c364_phase", dict(phase="fresh-runtime-qualification-verifier", qualification_id="C364-RUNTIME-Q2"))
        name = "runtime-qualification.log"
        pid = run_worker(root, fresh_command(root, folder, head, "qualify", context_sha,
                         execution_sha=q_candidate_sha), folder / name, name)
        q_verified = read_worker(folder, "runtime-qualification.json", pid, context, context_sha, cache.sha)
        b.require(q_verified["payload"] == qualification_payload(q_candidate_sha, context, groups,
                  probe_proof["payload"]["probe"]), "complete fresh qualification verifier proof")
        readiness = dict(schema="fold-c364-runtime-readiness-v1", qualification_id="C364-RUNTIME-Q2",
                         invocation_head=head, context_sha256=context_sha, candidate_sha256=q_candidate_sha,
                         verification_pid=pid, verification_sha256=cache.sha(folder / "runtime-qualification.json"),
                         verification_log_sha256=cache.sha(folder / name))
        b.write_new_json(folder / "runtime-readiness.json", readiness)
        readiness_sha = cache.sha(folder / "runtime-readiness.json")
        require_runtime_readiness(root, folder, context, context_sha, readiness_sha, cache.sha)
        candidate["runtime_readiness_sha256"] = readiness_sha
        emit("c364_runtime_readiness_record", dict(record=readiness, sha256=readiness_sha,
             verification=q_verified["payload"], acceptance="PENDING_EXTERNAL_REVIEW", reusable_certificate=False))
        active_guard(root, head)
        emit("c364_phase", dict(phase="science", registered_work=contract.expected_work(),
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
                  and payload["scientific_summary"] == receipt["summary"]
                  and all(type(payload[k]) is int and payload[k] == 0 for k in
                          ("model_constructions", "optimizer_constructions", "backward_calls", "neural_forwards")),
                  "fresh zero-model saved verification")
        verification_sha = cache.sha(folder / "independent-verification.json")
        verification_log_sha = cache.sha(folder / name)
        b.require(b.native_runtime_identity() == context["runtime"]["identity"], "parent current CPU runtime changed")
        active_guard(root, head)
        # Parent leases cover qualification, science and verification; exit rereads all bytes.
    active_guard(root, head)
    result = verified["payload"]["scientific_summary"]
    summary = dict(schema="fold-c364-r3-execution-summary-v1", experiment_id=EXPERIMENT_ID, stage=STAGE,
                   revision=REVISION, scientific_revision=SCIENCE_REVISION, commit_sha=head,
                   scientific_execution_valid=True, status=result["status"], scientific_result=result,
                   context_sha256=context_sha, registration_sha256=REGISTRATION_SHA,
                   source_tree=source["tree"], candidate_sha256=candidate_sha, verification_sha256=verification_sha,
                   verification_log_sha256=verification_log_sha, direct_inputs=inputs,
                   parent_weights_consumed=False, external_dataset_consumed=False,
                   current_tests=sum(len(g["test_ids"]) for g in groups), current_test_modules=len(groups),
                   current_test_exclusions=[row["excluded_test_id"] for row in TEST_REPLACEMENTS],
                   current_test_replacements=list(TEST_REPLACEMENTS), excluded_tests_reexecuted=False,
                   science_processes=1, saved_verifier_processes=1, runtime_qualification_verifier_processes=1,
                   trained_owners=contract.expected_work()["optimizer_constructions"],
                   training_updates=contract.expected_work()["optimizer_updates"],
                   science_receipt_sha256=b.digest(receipt), observed_work=proof["payload"]["observed_work"],
                   science_seconds=receipt["science_seconds"], science_process_seconds=science_process_seconds,
                   elapsed_seconds=time.monotonic() - started, gate_f_candidate=False, production_adoption=False,
                   runtime_qualification=dict(qualification_id="C364-RUNTIME-Q2", scope="THIS_ATTEMPT",
                     acceptance="PENDING_EXTERNAL_REVIEW", reusable_certificate=False,
                     runtime_sha256=b.digest(runtime), readiness_sha256=readiness_sha,
                     candidate_sha256=q_candidate_sha, verification_sha256=readiness["verification_sha256"],
                     verification_log_sha256=readiness["verification_log_sha256"],
                     powershell_probe_sha256=b.digest(probe_proof["payload"]["probe"])),
                   q1_attribution=dict(scope="HISTORICAL_EVIDENCE_ONLY", certificate_sha256=CERTIFICATE_SHA,
                     historical_tests_reexecuted=False, historical_test_results_promoted_to_new_runtime=False))
    b.require(len(b.canonical_bytes(summary)) <= contract.MAX_PUBLIC_SUMMARY_BYTES, "bounded public execution summary")
    b.write_new_json(folder / "summary.json", summary)
    emit("c364_science_receipt_record", receipt)
    emit("c364_execution_summary_record", summary)
    emit("c364_execution_summary_sha256", b.sha256_file(folder / "summary.json"))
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
        emit("c364_attempt", claim_attempt(root, head, folder))
        emit("c364_preflight", dict(status="PASS", reviewed_source_head=reviewed))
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
