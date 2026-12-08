"""Native one-time C350 software qualification, separate from scientific runs.

No CLI mode retries a failed stage.  Test modules execute in fresh interpreters;
the exact historical source tree and current shared contracts are separate scopes.
"""
from __future__ import annotations

import argparse
import contextlib
import importlib
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
import unittest

# -I intentionally removes ambient project import paths.  This explicit sibling
# is protected by the invocation source snapshot before any qualification claim.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import verification_boundary as boundary

LOCK_PATH = "tools/c324_locked_hash_r4.py"
LOCK_BLOB = "6459b1f6e4051fbfc54db2894f7abe3a7521df3a"
RECOVERY_PATH = "tools/c330_recovery_r1.py"
RECOVERY_BLOB = "30a986f3e6437fae7fc62bb08f67e1654f28e4d7"
CLEANUP_PATH = "tools/c344_execution.py"
CLEANUP_BLOB = "76c8663caafc97ece440df71e250e546198d425b"
C350_PATH = "tools/c350_execution.py"
C350_BLOB = "f6bd6fa24b0a7f641ae3cdf1982346d1fdcc2660"
C350_SCIENCE_PATH = "fold_lm/v05_benchmarks/model_c350_query_swap_aux.py"
C350_SCIENCE_BLOB = "b4de8f1b0e1a0bfb35da54ecc325ec8229a15ee3"
MAX_LOCKED_FILES = 120000
MODULE_TIMEOUT_SECONDS = 1800
PHASE_TIMEOUT_SECONDS = 3600
ATTEMPT_PREFIX = "runs/verification-attempts/c350-baseline-"
RUN_PREFIX = "runs/verification-c350-baseline-"
EXCLUDED = "tests_lm.test_v05_c204_live_v2_mixed_channel_loop.C204Tests.test_33_active_dispatcher_resolves_current_formal_state"


def emit(name, value):
    print(name + " = " + __import__("json").dumps(value, sort_keys=True, ensure_ascii=True,
                                                   separators=(",", ":"), allow_nan=False), flush=True)


def load_pinned(root, name, oid, alias):
    boundary.require(boundary.git(root, "rev-parse", "HEAD:" + name) == oid, "fixed helper blob: " + name)
    path = boundary.regular_path(root, name)
    boundary.verify_source_bytes(path, oid)
    spec = importlib.util.spec_from_file_location(alias, path)
    boundary.require(spec is not None and spec.loader is not None, "helper import specification")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def select_source(root, folder, scope):
    selected = folder / "historical-source" if scope == "historical" else root
    # No module worker mixes current and historical packages in sys.modules.
    for name in ("fold_lm", "tests_lm", "tests_tools", "fold_reasoning"):
        boundary.require(name not in sys.modules, "source namespace was imported before scope selection: " + name)
    sys.path.insert(0, str(selected))
    return selected


def historical_executor(source):
    boundary.guard_tree(source, boundary.HISTORICAL_HEAD)
    boundary.require(boundary.git(source, "rev-parse", "HEAD^{tree}") == boundary.HISTORICAL_TREE,
                     "historical source tree identity")
    boundary.verify_source_bytes(source / C350_SCIENCE_PATH, C350_SCIENCE_BLOB)
    executor = load_pinned(source, C350_PATH, C350_BLOB, "_verification_c350_execution")
    executor.spec().validate_seal()
    boundary.require(executor.spec().MANIFEST_SHA == boundary.HISTORICAL_MANIFEST_SHA, "historical science seal")
    return executor, executor.helpers(source)


def accepted_parent_contract(primary, envelope):
    boundary.require(primary["schema"] == "fold-c350-trained-v1"
                     and envelope["schema"] == "fold-c350-execution-envelope-v1"
                     and primary["commit_sha"] == envelope["commit_sha"] == boundary.HISTORICAL_HEAD,
                     "accepted C350 schema/source identity")
    boundary.require(primary["status"] == envelope["scientific_status"] == "FAIL"
                     and primary["scientific_execution_valid"] is True
                     and primary["capability_gate_applicable"] is True
                     and primary["gate_f_candidate"] is False and primary["production_adoption"] is False,
                     "C350 negative acceptance must stay negative")
    summary = primary["validation_summary"]
    components = dict(all_candidates_full_pass=False, candidate_full_pass_count=3,
                      nonnegative_counts=dict(mean_ce=dict(passed=114, total=120)),
                      nonnegative_vs_mean_ce=False, strict_interior_vs_mean_ce=False)
    boundary.require(summary["candidate_gate"] is False and type(summary["eligible_seed_count"]) is int
                     and summary["eligible_seed_count"] == 3
                     and boundary.canonical_bytes(summary["gate_components"]) == boundary.canonical_bytes(components),
                     "accepted C350 gates")
    boundary.require(summary["strict_interior_ceiling"] is True
                     and summary["strict_interior_gains"] == {s: dict(answer_gain=0, query_pair_gain=0) for s in ("TRAIN", "HOLDOUT")}
                     and summary["strict_interior_headroom"] == {s: dict(answer_headroom=0, query_pair_headroom=0) for s in ("TRAIN", "HOLDOUT")},
                     "accepted C350 endpoints/ceiling")
    boundary.require(primary["source_blobs"] == envelope["source_blobs"]
                     and len(primary["source_blobs"]) == envelope["source_count"] == 972
                     and boundary.digest(primary["source_blobs"]) == boundary.HISTORICAL_SOURCES_SHA
                     and primary["input_sha256"] == envelope["input_sha256"]
                     and len(primary["input_sha256"]) == envelope["input_count"] == 11219,
                     "accepted historical protection maps")
    boundary.require(primary["manifest_sha256"] == envelope["manifest_sha256"] == boundary.HISTORICAL_MANIFEST_SHA
                     and envelope["scientific_summary_sha256"] == boundary.HISTORICAL_SUMMARY_SHA
                     and envelope["native_preflight_sha256"] == boundary.HISTORICAL_PREFLIGHT_SHA
                     and envelope["saved_semantic_reconstruction"] is True
                     and envelope["ancestor_semantic_reruns"] == 0,
                     "accepted historical completion")


def preflight(root, head, folder):
    reviewed = boundary.operational_guard(root, head)
    publication = root / "docs/verification-run-logs/c350-baseline"
    boundary.require(not any((publication / name).exists() for name in ("latest.log", "latest.json")),
                     "existing qualification publication must be reviewed; no automatic retry")
    boundary.native_runtime_identity()
    boundary.require(Path(sys.executable).resolve() == (root / ".venv-py31315/Scripts/python.exe").resolve(),
                     "registered project interpreter required")
    boundary.require(boundary.git(root, "rev-parse", boundary.HISTORICAL_HEAD + "^{tree}") == boundary.HISTORICAL_TREE,
                     "accepted C350 source commit missing locally")
    source = boundary.source_snapshot(root, head)
    for path in (LOCK_PATH, RECOVERY_PATH, CLEANUP_PATH, C350_PATH, C350_SCIENCE_PATH,
                 "tools/verification_boundary.py", "tools/verification_baseline.py",
                 "tools/invoke_verification_baseline.ps1", "tools/publish_verification_log.ps1"):
        boundary.require(path in source["frozen"], "required operational source is not committed: " + path)
    for module in boundary.CURRENT_TEST_MODULES:
        boundary.require(module.replace(".", "/") + ".py" in source["frozen"], "current contract module missing")
    boundary.require(not folder.exists() and folder.parent == root / "runs"
                     and folder.name.startswith("verification-c350-baseline-")
                     and __import__("re").fullmatch(r"verification-c350-baseline-[0-9a-f]{32}", folder.name),
                     "fresh unique qualification folder required")
    boundary.require(not attempt_path(root, head).exists(), "previous qualification attempt exists; inspect it, no automatic retry")
    historical = root / boundary.HISTORICAL_FOLDER
    primary_path = boundary.regular_path(root, boundary.HISTORICAL_FOLDER + "/science/summary.json")
    envelope_path = boundary.regular_path(root, boundary.HISTORICAL_FOLDER + "/execution-envelope.json")
    boundary.require(boundary.sha256_file(primary_path) == boundary.HISTORICAL_SUMMARY_SHA
                     and boundary.sha256_file(envelope_path) == boundary.HISTORICAL_ENVELOPE_SHA,
                     "accepted C350 primary/envelope bytes unavailable")
    accepted_parent_contract(boundary.read_json(primary_path), boundary.read_json(envelope_path))
    names = ["validation-receipt.json", "validation.log", "regression-plan.json", "regression-evidence.json", "regression-result.json"]
    names += [f"module-{index:03d}.{suffix}" for index in range(251) for suffix in ("json", "log")]
    names += ["science/" + name for name in boundary.SCIENCE_FILES]
    for name in names:
        boundary.regular_path(root, (historical / name).relative_to(root).as_posix())
    for name in boundary.DATA_FILES:
        boundary.regular_path(root, boundary.DATA_FOLDER + "/" + name)
    emit("qualification_preflight", dict(status="PASS", reviewed_source_head=reviewed,
                                           invocation_head=head, historical_source_head=boundary.HISTORICAL_HEAD))
    return reviewed


def attempt_path(root, head):
    boundary.require(type(head) is str and boundary.HEX40.fullmatch(head), "attempt HEAD")
    return root / (ATTEMPT_PREFIX + head + ".json")


def claim_attempt(root, head, folder):
    """Called only after preflight.  A power loss leaves an exclusive stop marker."""
    root, folder = Path(root).resolve(), Path(folder).absolute()
    boundary.require(folder.parent == root / "runs" and not folder.exists(), "attempt folder is not fresh")
    marker = attempt_path(root, head)
    marker.parent.mkdir(parents=True, exist_ok=True)
    boundary.require(marker.parent.resolve() == marker.parent and not marker.parent.is_symlink()
                     and not (hasattr(marker.parent, "is_junction") and marker.parent.is_junction()), "attempt marker directory link")
    record = dict(schema="fold-verification-attempt-v1", qualification_id=boundary.QUALIFICATION_ID,
                  invocation_head=head, folder=folder.relative_to(root).as_posix(), automatic_retry=False)
    boundary.write_new_json(marker, record)
    folder.mkdir()  # Failure preserves the marker; never delete or retry it here.
    return record


def check_attempt(root, head, folder):
    record = boundary.read_json(attempt_path(root, head))
    expected = dict(schema="fold-verification-attempt-v1", qualification_id=boundary.QUALIFICATION_ID,
                    invocation_head=head, folder=folder.relative_to(root).as_posix(), automatic_retry=False)
    boundary.require(record == expected and folder.is_dir(), "qualification attempt binding")


def create_historical_source(root, folder):
    destination = folder / "historical-source"
    boundary.require(not destination.exists(), "historical snapshot already exists")
    subprocess.run(["git", "-c", "core.autocrlf=false", "clone", "--no-checkout", "--shared",
                    "--no-hardlinks", str(root), str(destination)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    boundary.git(destination, "config", "core.autocrlf", "false")
    boundary.git(destination, "config", "core.hooksPath", str(folder / "disabled-hooks"))
    # A no-checkout clone already has the source repository's current branch.
    # Reset only this newly created disposable clone's branch to accepted C350.
    boundary.git(destination, "checkout", "-B", boundary.BRANCH, boundary.HISTORICAL_HEAD)
    boundary.guard_tree(destination, boundary.HISTORICAL_HEAD)
    return destination


@contextlib.contextmanager
def locked_cache(root, folder, phase):
    locks = load_pinned(root, LOCK_PATH, LOCK_BLOB, "_verification_locks")
    api = locks.WinAPI()
    probe_dir = folder / ("lock-probe-" + phase)
    probe_dir.mkdir()
    emit("native_lock_probe", dict(phase=phase, result=locks.lock_probe(api, probe_dir)))
    with locks.LockedHashes(boundary.sha256_file, lambda path: locks.ReadLease(path, api),
                            progress=lambda row: emit("verification_hash_progress", dict(stage=phase, **row)),
                            max_files=MAX_LOCKED_FILES) as cache:
        yield cache
        inventory = cache.recheck()
        emit("verification_hash_completed", dict(stage=phase, files=len(inventory), stats=cache.stats))


def fresh_command(root, folder, head, mode, *, scope="current", index=None, plan_sha=None):
    # Each mode/index uses a distinct, never-written bytecode directory.  -I also
    # excludes user site/PYTHONPATH and -B prevents creating a new cache.
    cache = folder / "unused-bytecode" / (mode + "-" + scope + "-" + str(index))
    args = [sys.executable, "-I", "-B", "-X", "faulthandler", "-X", "pycache_prefix=" + str(cache),
            "-u", str(root / "tools/verification_baseline.py"), "--root", str(root), "--folder", str(folder),
            "--expected-head", head, "--mode", mode, "--scope", scope]
    if index is not None:
        args += ["--module-index", str(index), "--plan-sha256", plan_sha]
    return args


def stop_process_tree(process):
    if process.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, check=False)
    else:
        process.kill()
    process.wait(timeout=30)


def run_logged(root, arguments, logfile, phase, *, timeout=PHASE_TIMEOUT_SECONDS):
    start, heartbeat = time.monotonic(), time.monotonic() + 10
    with logfile.open("xb") as output:
        process = subprocess.Popen(arguments, cwd=root, stdout=output, stderr=subprocess.STDOUT,
                                   env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        try:
            with logfile.open("r", encoding="utf-8", errors="backslashreplace") as live:
                while process.poll() is None:
                    text = live.read()
                    if text:
                        sys.stdout.write(text)
                        sys.stdout.flush()
                    now = time.monotonic()
                    boundary.require(now - start <= timeout, "qualification worker timeout: " + phase)
                    if now >= heartbeat:
                        emit("qualification_heartbeat", dict(phase=phase, elapsed_seconds=round(now - start, 3)))
                        heartbeat = now + 10
                    time.sleep(.1)
                text = live.read()
                if text:
                    sys.stdout.write(text)
                    sys.stdout.flush()
        except BaseException:
            stop_process_tree(process)
            raise
    emit("qualification_process_exit", dict(phase=phase, launcher_pid=process.pid, exit_code=process.returncode,
                                             seconds=round(time.monotonic() - start, 3)))
    boundary.require(process.returncode == 0, "qualification " + phase + " failed; preserve attempt; no automatic retry")
    return process.pid


def phase_identity(head):
    return dict(invocation_head=head, pid=os.getpid(), parent_pid=os.getppid(),
                runtime_identity_sha256=boundary.digest(boundary.native_runtime_identity()))


def check_phase_identity(record, head, runtime, launcher):
    boundary.require(type(record) is dict and set(record) == {"invocation_head", "pid", "parent_pid", "runtime_identity_sha256"}
                     and record["invocation_head"] == head
                     and record["runtime_identity_sha256"] == boundary.digest(runtime["identity"]), "phase runtime/HEAD identity")
    return boundary.process_relation(launcher, record["pid"], record["parent_pid"])


def flatten(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from flatten(test)
        else:
            yield test


def assert_no_unqualified_imports(root):
    loaded = set()
    for module in tuple(sys.modules.values()):
        name = getattr(module, "__file__", None)
        if name:
            path = Path(name).resolve()
            if path.is_relative_to(root):
                relative = path.relative_to(root).as_posix()
                if relative in boundary.NON_BASELINE_CONSUMER_FILES:
                    loaded.add(relative)
    boundary.require(not loaded, "current qualification imported unqualified consumer code: " + repr(sorted(loaded)))


def make_current_plan(head):
    groups = []
    for module in boundary.CURRENT_TEST_MODULES:
        tests = list(flatten(unittest.defaultTestLoader.loadTestsFromName(module)))
        boundary.require(tests and all(type(test).__module__ == module for test in tests), "current actual loader identity")
        groups.append(dict(module=module, test_ids=[test.id() for test in tests]))
    value = dict(schema="fold-verification-plan-v1", scope="current", source_head=head, invocation_head=head,
                 test_ids_sha256=boundary.digest([tid for group in groups for tid in group["test_ids"]]), groups=groups)
    boundary.validate_plan(value)
    return value


def plan_worker(root, folder, head, scope):
    boundary.guard_tree(root, head)
    boundary.native_runtime_identity()
    source = select_source(root, folder, scope)
    if scope == "historical":
        executor, helpers = historical_executor(source)
        old = executor.build_plan(source, boundary.HISTORICAL_HEAD, helpers)
        value = dict(schema="fold-verification-plan-v1", scope=scope, source_head=boundary.HISTORICAL_HEAD,
                     invocation_head=head, test_ids_sha256=old["test_ids_sha256"], groups=old["groups"])
        boundary.validate_plan(value, historical=True)
    else:
        value = make_current_plan(head)
        assert_no_unqualified_imports(root)
    boundary.write_new_json(folder / scope / "plan.json", value)
    emit("qualification_plan", dict(scope=scope, tests=sum(len(group["test_ids"]) for group in value["groups"]),
                                     modules=len(value["groups"]), test_ids_sha256=value["test_ids_sha256"]))


class TrackingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started_ids, self.success_ids = [], []

    def startTest(self, test):
        self.started_ids.append(test.id())
        super().startTest(test)

    def addSuccess(self, test):
        self.success_ids.append(test.id())
        super().addSuccess(test)


def execute_tests(module, expected_ids, *, historical):
    loaded = list(flatten(unittest.defaultTestLoader.loadTestsFromName(module)))
    selected = [test for test in loaded if not historical or test.id() != EXCLUDED]
    boundary.require([test.id() for test in selected] == expected_ids
                     and all(type(test).__module__ == module for test in selected), "actual module loader differs from plan")
    result = unittest.TextTestRunner(verbosity=1, resultclass=TrackingResult).run(unittest.TestSuite(selected))
    return dict(tests=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped),
                expected_failures=len(result.expectedFailures), unexpected_successes=len(result.unexpectedSuccesses),
                successful=result.wasSuccessful(), started_ids=result.started_ids, success_ids=result.success_ids)


def module_worker(root, folder, head, scope, index, plan_sha):
    boundary.guard_tree(root, head)
    source = select_source(root, folder, scope)
    plan_path = folder / scope / "plan.json"
    boundary.require(boundary.sha256_file(plan_path) == plan_sha, "planned module SHA mismatch")
    plan = boundary.read_json(plan_path)
    boundary.validate_plan(plan, historical=scope == "historical")
    boundary.require(plan["invocation_head"] == head and type(index) is int and 0 <= index < len(plan["groups"]), "module invocation/index")
    group = plan["groups"][index]
    identity = phase_identity(head)
    marker = dict(scope=scope, index=index, module=group["module"], tests=len(group["test_ids"]), **identity)
    emit("qualification_module_begin", marker)
    if scope == "historical":
        boundary.guard_tree(source, boundary.HISTORICAL_HEAD)
        cleanup = load_pinned(source, CLEANUP_PATH, CLEANUP_BLOB, "_verification_cleanup")
        with cleanup.timeout_monitor_boundary(source, group["module"]):
            result = execute_tests(group["module"], group["test_ids"], historical=True)
        boundary.guard_tree(source, boundary.HISTORICAL_HEAD)
    else:
        result = execute_tests(group["module"], group["test_ids"], historical=False)
        assert_no_unqualified_imports(root)
    boundary.check_test_result(result, group["test_ids"])
    boundary.guard_tree(root, head)
    record = dict(schema="fold-verification-module-v1", scope=scope, source_head=plan["source_head"],
                  plan_sha256=plan_sha, index=index, module=group["module"], identity=identity, result=result)
    boundary.write_new_json(folder / scope / f"module-{index:03d}.json", record)
    emit("qualification_module_complete", marker)


def validate_module_proof(record, group, plan, plan_sha, index, launcher, logfile, runtime):
    expected_keys = {"schema", "scope", "source_head", "plan_sha256", "index", "module", "identity", "result"}
    boundary.require(type(record) is dict and set(record) == expected_keys
                     and record["schema"] == "fold-verification-module-v1"
                     and record["scope"] == plan["scope"] and record["source_head"] == plan["source_head"]
                     and record["plan_sha256"] == plan_sha and type(record["index"]) is int and record["index"] == index
                     and record["module"] == group["module"], "module receipt binding")
    relation = check_phase_identity(record["identity"], plan["invocation_head"], runtime, launcher)
    boundary.check_test_result(record["result"], group["test_ids"])
    marker = dict(scope=plan["scope"], index=index, module=group["module"], tests=len(group["test_ids"]), **record["identity"])
    text = logfile.read_text(encoding="utf-8")
    for name in ("qualification_module_begin", "qualification_module_complete"):
        rows = [boundary.strict_loads(line[len(name) + 3:]) for line in text.splitlines() if line.startswith(name + " = ")]
        boundary.require(len(rows) == 1 and boundary.canonical_bytes(rows[0]) == boundary.canonical_bytes(marker),
                         "module log marker/identity mismatch: " + name)
    return relation


def execute_scope(root, folder, head, scope, runtime):
    phase = folder / scope
    phase.mkdir()
    run_logged(root, fresh_command(root, folder, head, "plan", scope=scope), phase / "plan.log", scope + "-plan")
    plan = boundary.read_json(phase / "plan.json")
    ids = boundary.validate_plan(plan, historical=scope == "historical")
    plan_sha = boundary.sha256_file(phase / "plan.json")
    rows, completed = [], 0
    for index, group in enumerate(plan["groups"]):
        boundary.guard_tree(root, head)
        emit("qualification_regression_progress", dict(scope=scope, index=index, module=group["module"],
                                                        completed_tests=completed, total_tests=len(ids)))
        log = phase / f"module-{index:03d}.log"
        launcher = run_logged(root, fresh_command(root, folder, head, "module", scope=scope, index=index, plan_sha=plan_sha),
                              log, scope + ":" + group["module"], timeout=MODULE_TIMEOUT_SECONDS)
        path = phase / f"module-{index:03d}.json"
        record = boundary.read_json(path)
        relation = validate_module_proof(record, group, plan, plan_sha, index, launcher, log, runtime)
        rows.append(dict(index=index, launcher_pid=launcher, pid=record["identity"]["pid"],
                         parent_pid=record["identity"]["parent_pid"], relation=relation, exit_code=0,
                         receipt_sha256=boundary.sha256_file(path), log_sha256=boundary.sha256_file(log)))
        completed += record["result"]["tests"]
    result = dict(plan=plan, tests=len(ids), modules=len(rows), successful=True, proofs=rows)
    boundary.write_new_json(phase / "evidence.json", result)
    return result


def verify_scope(folder, run, runtime, hash_file):
    plan = run["plan"]
    ids = boundary.validate_plan(plan, historical=plan["scope"] == "historical")
    phase = folder / plan["scope"]
    actual_plan = boundary.read_json(phase / "plan.json")
    boundary.require(boundary.canonical_bytes(plan) == boundary.canonical_bytes(actual_plan)
                     and boundary.canonical_bytes(boundary.read_json(phase / "evidence.json")) == boundary.canonical_bytes(run),
                     "closed scope plan/evidence changed")
    plan_sha = hash_file(phase / "plan.json")
    hash_file(phase / "evidence.json")
    boundary.require(len(run["proofs"]) == len(plan["groups"]), "complete module proof inventory")
    successful = []
    for index, (group, row) in enumerate(zip(plan["groups"], run["proofs"], strict=True)):
        path, log = phase / f"module-{index:03d}.json", phase / f"module-{index:03d}.log"
        boundary.require(hash_file(path) == row["receipt_sha256"] and hash_file(log) == row["log_sha256"], "module proof bytes changed")
        record = boundary.read_json(path)
        relation = validate_module_proof(record, group, plan, plan_sha, index, row["launcher_pid"], log, runtime)
        boundary.require(row["index"] == index and type(row["index"]) is int and row["relation"] == relation
                         and row["exit_code"] == 0 and type(row["exit_code"]) is int
                         and row["pid"] == record["identity"]["pid"] and row["parent_pid"] == record["identity"]["parent_pid"],
                         "executed process proof mismatch")
        successful.extend(record["result"]["success_ids"])
    boundary.require(successful == ids and run["tests"] == len(ids)
                     and run["modules"] == len(plan["groups"]) and run["successful"] is True, "complete success sequence")


def inspect_historical_evidence(root, source, folder, head, hash_file):
    old = root / boundary.HISTORICAL_FOLDER
    out, data = old / "science", root / boundary.DATA_FOLDER
    direct = [boundary.descriptor(root, out / "summary.json", "historical-primary", hash_file, boundary.HISTORICAL_SUMMARY_SHA),
              boundary.descriptor(root, old / "execution-envelope.json", "historical-envelope", hash_file, boundary.HISTORICAL_ENVELOPE_SHA)]
    primary = boundary.read_json(out / "summary.json")
    envelope = boundary.read_json(old / "execution-envelope.json")
    accepted_parent_contract(primary, envelope)
    executor, helpers = historical_executor(source)
    tree = boundary.tree_blobs(source, boundary.HISTORICAL_HEAD)
    boundary.require(all(tree.get(name) == oid for name, oid in primary["source_blobs"].items()), "historical source map is not in frozen tree")
    runtime = {key: primary["runtime"][key] for key in ("python", "torch", "numpy", "device", "precision", "threads")}
    boundary.require(runtime == dict(python="3.13.15", torch="2.10.0+cu130", numpy="2.3.5", device="cpu", precision="float64", threads=2),
                     "historical registered runtime identity")
    receipt, binding, closure = executor.verify_validation(source, old, boundary.HISTORICAL_HEAD, helpers,
                                                          primary["source_blobs"], primary["input_sha256"], runtime, hash_file)
    boundary.require(binding == envelope["validation_binding"] and binding["receipt_sha256"] == boundary.HISTORICAL_VALIDATION_SHA
                     and binding["closure_sha256"] == boundary.HISTORICAL_CLOSURE_SHA
                     and binding["retained_files"] == len(closure) == 507
                     and boundary.digest(receipt["native_preflight"]) == boundary.HISTORICAL_PREFLIGHT_SHA
                     and receipt["regression_isolation"] == envelope["regression_isolation"], "accepted closed proof binding")
    for path, wanted in sorted(closure.items()):
        direct.append(boundary.descriptor(root, path, "historical-closed-software-proof", hash_file, wanted))
    artifacts = primary["artifacts"]
    boundary.require(len(artifacts) == len(boundary.SCIENCE_FILES)
                     and {row["file"] for row in artifacts} == set(boundary.SCIENCE_FILES), "immediate science output inventory")
    for row in artifacts:
        direct.append(boundary.descriptor(root, out / row["file"], "immediate-c350-science", hash_file, row["sha256"]))
        boundary.require((out / row["file"]).stat().st_size == row["serialized_bytes"], "science output size")
    for name in boundary.DATA_FILES:
        path = boundary.regular_path(root, boundary.DATA_FOLDER + "/" + name)
        key = os.path.normcase(str(path.resolve(strict=True)))
        boundary.require(key in primary["input_sha256"], "canonical data is not a protected accepted C350 input")
        direct.append(boundary.descriptor(root, path, "canonical-data", hash_file, primary["input_sha256"][key]))
    boundary.require(len(direct) == 518 and len({row["path"] for row in direct}) == 518, "direct 515+3 input closure")
    spec = executor.spec()
    base = spec.previous().source().base()
    cx = base.context()
    with cx[-1].guarded.no_neural():
        saved = spec.semantic_recheck(out, data, cx, boundary.read_json)
        boundary.require(boundary.canonical_bytes(saved) == boundary.canonical_bytes(primary["validation_summary"]),
                         "immediate saved C350 semantics changed")
    historical = dict(execution_head=boundary.HISTORICAL_HEAD, publication_head=boundary.HISTORICAL_PUBLICATION,
                      acceptance_head=boundary.HISTORICAL_ACCEPTANCE, summary_sha256=boundary.HISTORICAL_SUMMARY_SHA,
                      envelope_sha256=boundary.HISTORICAL_ENVELOPE_SHA, test_ids_sha256=boundary.HISTORICAL_IDS_SHA,
                      source_pins_sha256=boundary.HISTORICAL_SOURCES_SHA, validation_closure_sha256=boundary.HISTORICAL_CLOSURE_SHA,
                      tests=7010, modules=251, scientific_status="FAIL", registered_runtime=runtime,
                      archived_input_count=11219, archived_input_map_sha256=boundary.digest(primary["input_sha256"]),
                      raw_ancestral_payloads_rehashed=False)
    return dict(historical_evidence=historical, direct_inputs=sorted(direct, key=lambda row: row["path"]),
                saved_semantics=dict(matched_accepted_summary=True, summary_sha256=boundary.digest(saved),
                                     no_neural=True, ancestor_semantic_reruns=0), identity=phase_identity(head))


def history_worker(root, folder, head, *, verifier=False):
    boundary.guard_tree(root, head)
    boundary.native_runtime_identity()
    source = select_source(root, folder, "historical")
    phase = "verify-history" if verifier else "history"
    with locked_cache(root, folder, phase) as cache:
        result = inspect_historical_evidence(root, source, folder, head, cache.sha)
    boundary.guard_tree(root, head)
    boundary.write_new_json(folder / (phase + ".json"), result)


def probes_worker(root, folder, head):
    boundary.guard_tree(root, head)
    boundary.native_runtime_identity()
    source = select_source(root, folder, "historical")
    cleanup = load_pinned(source, CLEANUP_PATH, CLEANUP_BLOB, "_verification_native_cleanup")
    recovery = load_pinned(source, RECOVERY_PATH, RECOVERY_BLOB, "_verification_native_recovery")
    value = cleanup.timeout_cleanup_preflight(source, boundary.HISTORICAL_HEAD, recovery)
    boundary.write_new_json(folder / "native-probes.json", dict(timeout_cleanup=value, identity=phase_identity(head)))


def verify_candidate(root, folder, head):
    boundary.operational_guard(root, head)
    source = select_source(root, folder, "current")
    candidate_path = folder / "certificate-candidate.json"
    candidate = boundary.validate_certificate(boundary.read_json(candidate_path))
    boundary.require(candidate["status"] == "CANDIDATE" and candidate["invocation_head"] == head, "candidate identity")
    started = time.monotonic()
    with locked_cache(root, folder, "independent") as cache:
        candidate_sha = cache.sha(candidate_path)
        boundary.require(candidate_sha == boundary.digest(candidate), "candidate JSON/byte binding")
        current = boundary.source_snapshot(root, head, cache.sha)
        historical = boundary.source_snapshot(folder / "historical-source", boundary.HISTORICAL_HEAD,
                                               cache.sha, separate_controls=False)
        boundary.require(current == candidate["current_source"] and historical == candidate["historical_source"],
                         "independent source inventory mismatch")
        runtime = boundary.runtime_fingerprint(cache.sha)
        boundary.require(runtime == candidate["runtime"], "independent runtime inventory mismatch")
        boundary.verify_direct_inputs(root, candidate["direct_inputs"], cache.sha)
        for scope in ("historical", "current"):
            verify_scope(folder, candidate["executed"][scope], runtime, cache.sha)
        boundary.require(make_current_plan(head) == candidate["executed"]["current"]["plan"], "independent current loader changed")
        assert_no_unqualified_imports(root)
        native_probes = boundary.read_json(folder / "native-probes.json")
        cache.sha(folder / "native-probes.json")
        boundary.require(native_probes == candidate["native_probes"], "closed native probes changed")
        cleanup = load_pinned(source, CLEANUP_PATH, CLEANUP_BLOB, "_verification_final_cleanup")
        cleanup.check_timeout_preflight(native_probes["timeout_cleanup"], boundary.HISTORICAL_HEAD)
        launcher = run_logged(root, fresh_command(root, folder, head, "verify-history"), folder / "verify-history.log", "independent-saved-history")
        reread = boundary.read_json(folder / "verify-history.json")
        check_phase_identity(reread["identity"], head, runtime, launcher)
        for key in ("historical_evidence", "direct_inputs", "saved_semantics"):
            boundary.require(reread[key] == candidate[key], "independent saved history mismatch: " + key)
    boundary.operational_guard(root, head)
    result = dict(schema="fold-verification-independent-v1", status="PASS", invocation_head=head,
                  candidate_sha256=candidate_sha, pid=os.getpid(), parent_pid=os.getppid(),
                  seconds=round(time.monotonic() - started, 6))
    boundary.write_new_json(folder / "independent-verification.json", result)
    emit("independent_verifier", dict(status="PASS", candidate_sha256=candidate_sha, seconds=result["seconds"]))


def complete_certificate(candidate, receipt, launcher):
    boundary.validate_certificate(candidate)
    boundary.require(candidate["status"] == "CANDIDATE" and type(receipt) is dict
                     and set(receipt) == {"schema", "status", "invocation_head", "candidate_sha256", "pid", "parent_pid", "seconds"}
                     and receipt["schema"] == "fold-verification-independent-v1"
                     and receipt["candidate_sha256"] == boundary.digest(candidate)
                     and receipt["status"] == "PASS" and receipt["invocation_head"] == candidate["invocation_head"],
                     "independent verifier binding")
    bound = dict(receipt, launcher_pid=launcher,
                 process_relation=boundary.process_relation(launcher, receipt["pid"], receipt["parent_pid"]))
    final = dict(candidate, status="QUALIFIED", verification=bound)
    boundary.validate_certificate(final)
    return final


def qualify(root, folder, head):
    boundary.operational_guard(root, head)
    check_attempt(root, head, folder)
    boundary.write_new_json(folder / "qualification-started.json", dict(invocation_head=head, qualification_id=boundary.QUALIFICATION_ID))
    phase_seconds = {}
    start = time.monotonic()
    clone = create_historical_source(root, folder)
    phase_seconds["historical_source_clone"] = round(time.monotonic() - start, 6)
    with locked_cache(root, folder, "qualification") as cache:
        start = time.monotonic()
        current = boundary.source_snapshot(root, head, cache.sha)
        historical = boundary.source_snapshot(clone, boundary.HISTORICAL_HEAD, cache.sha, separate_controls=False)
        phase_seconds["source_protection"] = round(time.monotonic() - start, 6)
        start = time.monotonic()
        runtime = boundary.runtime_fingerprint(cache.sha)
        phase_seconds["runtime_fingerprint"] = round(time.monotonic() - start, 6)
        emit("qualified_runtime_inventory", dict(files=len(runtime["inventory"]["files"]),
              payload_bytes=sum(row[0] for row in runtime["inventory"]["files"].values()),
              metadata_bytes=len(boundary.canonical_bytes(runtime)), seconds=phase_seconds["runtime_fingerprint"]))
        launcher = run_logged(root, fresh_command(root, folder, head, "probes"), folder / "native-probes.log", "native-cleanup-probes")
        probes = boundary.read_json(folder / "native-probes.json")
        check_phase_identity(probes["identity"], head, runtime, launcher)
        start = time.monotonic()
        launcher = run_logged(root, fresh_command(root, folder, head, "history"), folder / "history.log", "accepted-history-and-saved-semantics")
        history = boundary.read_json(folder / "history.json")
        check_phase_identity(history["identity"], head, runtime, launcher)
        boundary.verify_direct_inputs(root, history["direct_inputs"], cache.sha)
        phase_seconds["historical_evidence_and_direct_inputs"] = round(time.monotonic() - start, 6)
        executed = {}
        for scope in ("historical", "current"):
            start = time.monotonic()
            executed[scope] = execute_scope(root, folder, head, scope, runtime)
            phase_seconds[scope + "_software_tests"] = round(time.monotonic() - start, 6)
        candidate = dict(schema=boundary.SCHEMA, qualification_id=boundary.QUALIFICATION_ID, policy=boundary.POLICY,
            status="CANDIDATE", invocation_head=head, reviewed_source_head=boundary.operational_guard(root, head),
            historical_source=historical, current_source=current, runtime=runtime,
            direct_inputs=history["direct_inputs"], historical_evidence=history["historical_evidence"],
            executed=executed, saved_semantics=history["saved_semantics"], native_probes=probes,
            claims=dict(c350_training_rerun=False, c351_executed=False, all_ancestor_payloads_rehashed=False,
                        historical_runtime_binary_identity_inferred=False, new_full_historical_software_qualification=True,
                        current_shared_contracts_executed=True, unqualified_consumer_tests_executed=False,
                        independent_verifier_required=True),
            phase_seconds=phase_seconds, verification=None)
        boundary.validate_certificate(candidate)
        boundary.write_new_json(folder / "certificate-candidate.json", candidate)
        candidate_sha = cache.sha(folder / "certificate-candidate.json")
        launcher = run_logged(root, fresh_command(root, folder, head, "verify"), folder / "independent-verification.log", "independent-verifier")
        receipt = boundary.read_json(folder / "independent-verification.json")
        boundary.require(candidate_sha == boundary.digest(candidate), "closed candidate bytes changed")
        final = complete_certificate(candidate, receipt, launcher)
        # The context performs final uncached rereads and closes all leases.
        # Nothing is labelled QUALIFIED on disk until those checks succeed.
    boundary.operational_guard(root, head)
    certificate_path = folder / "qualification-certificate.json"
    boundary.write_new_json(certificate_path, final)
    emit("qualification_certificate_record", final)
    emit("qualification_certificate", dict(path=str(certificate_path), sha256=boundary.sha256_file(certificate_path)))
    emit("qualification_status", "PASS")
    emit("qualification_execution_valid", True)


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="strict")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--mode", choices=("preflight", "reserve", "qualify", "plan", "module", "history", "verify-history", "probes", "verify"), required=True)
    parser.add_argument("--scope", choices=("historical", "current"), default="current")
    parser.add_argument("--module-index", type=int)
    parser.add_argument("--plan-sha256")
    args = parser.parse_args()
    root, folder, head = args.root.resolve(), args.folder.absolute(), args.expected_head
    if args.mode in {"preflight", "reserve"}:
        preflight(root, head, folder)
        if args.mode == "reserve":
            emit("qualification_attempt", claim_attempt(root, head, folder))
        return
    check_attempt(root, head, folder)
    if args.mode == "qualify":
        try:
            qualify(root, folder, head)
        except BaseException:
            traceback.print_exc()
            emit("qualification_status", "FAIL")
            emit("qualification_execution_valid", False)
            raise
    elif args.mode == "plan":
        plan_worker(root, folder, head, args.scope)
    elif args.mode == "module":
        module_worker(root, folder, head, args.scope, args.module_index, args.plan_sha256)
    elif args.mode in {"history", "verify-history"}:
        history_worker(root, folder, head, verifier=args.mode == "verify-history")
    elif args.mode == "probes":
        probes_worker(root, folder, head)
    else:
        verify_candidate(root, folder, head)


if __name__ == "__main__":
    main()
