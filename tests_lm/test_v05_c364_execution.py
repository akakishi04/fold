"""C364 process/ownership contracts using invented data only.

Native leases and the registered experiment are never run by these fixtures.
The coordinator tests exercise its real proof reader and saved-verifier ordering.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager, redirect_stderr, redirect_stdout
import copy
import io
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import c364_execution as execution

HEAD, CONTEXT_SHA, CANDIDATE_SHA = "1" * 40, "2" * 64, "3" * 64
REPOSITORY = Path(__file__).resolve().parents[1]


def success(ids):
    return dict(tests=len(ids), failures=0, errors=0, skipped=0, expected_failures=0,
                unexpected_successes=0, successful=True, started_ids=list(ids), success_ids=list(ids))


def observed_fixture():
    """Invented completed counters for proof transport; never measured learning."""
    plan = execution.contract.owner_plan()
    rows = [dict(index=index, **row) for index, row in enumerate(plan)]
    trained = [index for index, row in enumerate(plan) if row["optimizer_updates"] > 0]
    optimizers = [dict(index=index, model_instance=owner, updates=plan[owner]["optimizer_updates"])
                  for index, owner in enumerate(trained)]
    return dict(policy=execution.TRAINING_POLICY, model_instances=rows, optimizers=optimizers,
                **execution.contract.expected_work(), torch_checkpoint_reads=0, torch_checkpoint_writes=0)


def work_fixture():
    return execution.contract.expected_work()


def write_science_fixture(root, folder, status="PASS"):
    c, b = execution.contract, execution.b
    science = folder / "science"
    science.mkdir()
    summary = dict(schema="fold-c364-scientific-summary-v1", experiment_id=execution.EXPERIMENT_ID,
                   revision=execution.REVISION, invocation_head=HEAD, specification_sha256=c.digest(c.specification()),
                   dataset_binding="4" * 64, status=status, scientific_execution_valid=True,
                   work=work_fixture(), software_fixture=True)
    for name in execution.science_file_names():
        path = science / name
        path.parent.mkdir(exist_ok=True)
        if name == "summary.json":
            b.write_new_json(path, summary)
        else:
            path.write_bytes(b"invented-only\n")
    rows = [b.descriptor(root, science / name, "invented-output") for name in sorted(execution.science_file_names())]
    receipt = dict(schema="fold-c364-science-receipt-v1", experiment_id=execution.EXPERIMENT_ID,
                   revision=execution.REVISION, invocation_head=HEAD, specification_sha256=c.digest(c.specification()),
                   dataset_binding=summary["dataset_binding"], summary=summary, summary_sha256=b.digest(summary),
                   files=rows, work=work_fixture(), science_seconds=0.01)
    b.write_new_json(science / "receipt.json", receipt)
    return receipt


@contextmanager
def orchestration_fixture(failure=None, status="PASS"):
    with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
        root = Path(temporary).resolve()
        folder = root / "runs" / (execution.RUN_PREFIX + "a" * 32)
        certificate_path = root / execution.CERTIFICATE_PATH
        certificate_path.parent.mkdir(parents=True)
        certificate_path.write_bytes(b"invented-certificate")
        stack.enter_context(patch.object(execution, "CERTIFICATE_SHA", execution.b.sha256_file(certificate_path)))
        execution.claim_attempt(root, HEAD, folder)
        events, launched = [], []
        groups = [dict(module=name, test_ids=[name + ".Invented.test_ok"]) for name in execution.TEST_MODULES]
        identity, source = dict(runtime="invented-cpu"), dict(tree="f" * 40)
        certificate = dict(runtime=dict(identity=identity, inventory=[]))
        reg = dict(allowed_additions=[], worker_timeout_seconds=10)

        def held(path):
            events.append(("held", Path(path).name))
            return execution.b.sha256_file(path)

        @contextmanager
        def locked(_root, _folder, phase):
            events.append(("lease-open", phase))
            try:
                yield SimpleNamespace(sha=held)
            finally:
                events.append(("lease-close", phase))
                if failure == "final-reread" and phase == "c364-parent":
                    raise ValueError("invented final reread failure")

        def worker(_root, command, logfile, label):
            mode = command[command.index("--mode") + 1]
            index = int(command[command.index("--index") + 1]) if "--index" in command else None
            context_sha = command[command.index("--context-sha256") + 1]
            launched.append((mode, index))
            events.append((mode, index))
            pid = 1000 + len(launched)
            phase = dict(invocation_head=HEAD, pid=pid, parent_pid=77,
                         runtime_identity_sha256=execution.b.digest(identity))
            with logfile.open("w", encoding="utf-8") as stream, redirect_stdout(stream):
                if mode == "module":
                    result = success(groups[index]["test_ids"])
                    if failure == "module":
                        result.update(failures=1, successful=False, success_ids=[])
                    execution.close_worker(folder, f"module-{index:02d}.json", phase, context_sha,
                                           dict(index=index, group=groups[index], result=result))
                elif mode == "science":
                    receipt = write_science_fixture(root, folder, status=status)
                    execution.close_worker(folder, "science-worker.json", phase, context_sha,
                        dict(receipt=receipt, receipt_sha256=execution.b.digest(receipt), observed_work=observed_fixture()))
                    if failure == "output":
                        (folder / "science/summary.json").write_bytes(b"tamper")
                elif mode == "verify":
                    if failure == "verify":
                        raise ValueError("invented saved verifier failure")
                    expected = execution.b.read_json(folder / "science/summary.json")
                    def verify(*args):
                        events.append("saved-only-verification")
                        return expected
                    with patch.object(execution.shared, "phase_identity", return_value=phase), \
                         patch.object(execution, "evidence_api", return_value=SimpleNamespace(verify_outputs=verify)):
                        execution.verify_worker(root, folder, HEAD, context_sha,
                            command[command.index("--execution-sha256") + 1])
                else:
                    raise AssertionError("unexpected synthetic mode")
            return pid

        for owner, name, value in (
            (execution, "registration", lambda: reg), (execution, "active_guard", lambda *_: HEAD),
            (execution, "loaded_groups", lambda: groups), (execution, "direct_inputs", lambda *_: []),
            (execution, "consumer_pins", lambda *_: {}),
            (execution, "run_worker", worker), (execution.shared, "locked_cache", locked),
            (execution.b, "load_verified_baseline", lambda *_a, **_k: certificate),
            (execution.b, "source_snapshot", lambda *_a, **_k: source),
            (execution.b, "tree_blobs", lambda *_: {}),
            (execution.b, "runtime_file_inventory", lambda *_: []),
            (execution.b, "native_runtime_identity", lambda: identity),
        ):
            stack.enter_context(patch.object(owner, name, value))
        yield root, folder, events, launched


class C364ExecutionTests(unittest.TestCase):
    def test_registration_checks_digest_science_identity_and_exact_module_inventory(self):
        value = dict(schema="fold-c364-execution-registration-v1", experiment_id=execution.EXPERIMENT_ID,
                     revision=execution.REVISION, stage=execution.STAGE, scientific_execution_automatic_retry=False,
                     science=execution.contract.specification(), source_anchor=execution.SOURCE_ANCHOR,
                     direct_inputs=[], allowed_additions=list(execution.NEW_PATHS),
                     tests=[dict(module=name, test_ids=[name + ".Invented.test_ok"])
                            for name in execution.TEST_MODULES], worker_timeout_seconds=3600,
                     max_science_output_bytes=execution.contract.MAX_SCIENCE_BYTES)
        with patch.object(execution.b, "read_json", return_value=value), \
             patch.object(execution, "REGISTRATION_SHA", execution.b.digest(value)):
            self.assertEqual(execution.registration(), value)
        with patch.object(execution.b, "read_json", return_value=value), \
             patch.object(execution, "REGISTRATION_SHA", "f" * 64), self.assertRaisesRegex(ValueError, "digest"):
            execution.registration()
        for mutate in (
            lambda row: row.update(source_anchor="0" * 40),
            lambda row: row.update(stage="WRONG"),
            lambda row: row.update(scientific_execution_automatic_retry=0),
            lambda row: row.update(science={}),
            lambda row: row.update(worker_timeout_seconds=True),
            lambda row: row["tests"].reverse(),
            lambda row: row["allowed_additions"].append(row["allowed_additions"][0]),
            lambda row: row["allowed_additions"].remove("tools/c364_execution.py"),
        ):
            changed = copy.deepcopy(value)
            mutate(changed)
            with patch.object(execution.b, "read_json", return_value=changed), \
                 patch.object(execution, "REGISTRATION_SHA", execution.b.digest(changed)), self.assertRaises(ValueError):
                execution.registration()

    def test_actual_loader_ids_and_registration_order(self):
        rows = []
        for name in execution.TEST_MODULES:
            tests = list(execution.shared.flatten(unittest.defaultTestLoader.loadTestsFromName(name)))
            self.assertTrue(tests)
            self.assertTrue(all(type(test).__module__ == name for test in tests))
            rows.append(dict(module=name, test_ids=[test.id() for test in tests]))
        with patch.object(execution, "registration", return_value=dict(tests=rows)):
            self.assertEqual(execution.loaded_groups(), rows)
        changed = copy.deepcopy(rows)
        changed[0]["test_ids"] = changed[0]["test_ids"][:-1]
        with patch.object(execution, "registration", return_value=dict(tests=changed)), self.assertRaises(ValueError):
            execution.loaded_groups()

    def test_direct_inputs_reject_parent_weights_or_archives_before_read(self):
        with patch.object(execution, "registration", return_value=dict(direct_inputs=[])):
            self.assertEqual(execution.direct_inputs(REPOSITORY), [])
        for value in ([dict(path="runs/parent/models.json", bytes=1, sha256="0" * 64, role="parent")],
                      [dict(path="data/archive.zip", bytes=1, sha256="0" * 64, role="archive")], (), None):
            with self.subTest(value=value), patch.object(execution, "registration", return_value=dict(direct_inputs=value)), \
                 patch.object(execution.b, "verify_direct_inputs") as reader, self.assertRaises(ValueError):
                execution.direct_inputs(REPOSITORY)
            reader.assert_not_called()

    def test_active_guard_requires_unique_reviewed_c364_on_synthetic_control(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            ledger = root / "docs/experiment-ledger-and-handoff.md"
            ledger.parent.mkdir()
            text = ("## Formal state\nC364 ACTIVE / NOT YET JUDGED\n"
                    "c364_post_authoring_review = PASS\n"
                    "c364_reviewed_source_head = " + HEAD + "\n")
            with patch.object(execution, "registration"), patch.object(execution.b, "guard_tree"), \
                 patch.object(execution, "preserve_source"), patch.object(execution.b, "review_bridge") as bridge:
                ledger.write_text(text, encoding="utf-8")
                self.assertEqual(execution.active_guard(root, HEAD), HEAD)
                bridge.assert_called_once_with(root, HEAD, HEAD)
                for changed in (text.replace("C364 ACTIVE", "C363 ACTIVE"),
                                text.replace("review = PASS", "review = PENDING"),
                                text + "C363 ACTIVE / NOT YET JUDGED\n",
                                text + "c364_post_authoring_review = PASS\n",
                                text + "## Formal state\nNo ACTIVE\n"):
                    with self.subTest(changed=changed):
                        ledger.write_text(changed, encoding="utf-8")
                        with self.assertRaises(ValueError):
                            execution.active_guard(root, HEAD)

    def test_source_preservation_and_consumer_pins_cover_exact_additions(self):
        old = {"old_science.py": "a" * 40, "docs/experiment-ledger-and-handoff.md": "b" * 40}
        current = dict(old, **{"new_science.py": "c" * 40})
        current["docs/experiment-ledger-and-handoff.md"] = "d" * 40
        with patch.object(execution.b, "git") as git, \
             patch.object(execution.b, "tree_blobs", side_effect=[old, current]):
            execution.preserve_source(REPOSITORY, HEAD)
        git.assert_called_once_with(REPOSITORY, "merge-base", "--is-ancestor", execution.SOURCE_ANCHOR, HEAD)
        for bad in ({k: v for k, v in current.items() if k != "old_science.py"},
                    dict(current, old_science="ignored", **{"old_science.py": "e" * 40})):
            with patch.object(execution.b, "git"), patch.object(execution.b, "tree_blobs", side_effect=[old, bad]), \
                 self.assertRaisesRegex(ValueError, "accepted source"):
                execution.preserve_source(REPOSITORY, HEAD)
        names = set(execution.b.NON_BASELINE_CONSUMER_FILES) | {"new_science.py"}
        pins = {name: "f" * 40 for name in names}
        with patch.object(execution, "registration", return_value=dict(allowed_additions=["new_science.py"])), \
             patch.object(execution.b, "tree_blobs", return_value=pins):
            self.assertEqual(execution.consumer_pins(REPOSITORY, HEAD), pins)
            pins.pop("new_science.py")
            with self.assertRaisesRegex(ValueError, "complete explicit consumer"):
                execution.consumer_pins(REPOSITORY, HEAD)

    def test_native_preflight_has_no_author_runtime_or_partial_qualification_fallback(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            folder = root / "runs" / (execution.RUN_PREFIX + "a" * 32)
            with patch.object(execution, "active_guard", return_value=HEAD), \
                 patch.object(execution.b, "native_runtime_identity", side_effect=ValueError("native runtime required")), \
                 patch.object(execution.b, "validate_certificate") as certificate, self.assertRaises(ValueError):
                execution.preflight(root, HEAD, folder)
            certificate.assert_not_called()
            with patch.object(execution, "active_guard", return_value=HEAD), \
                 patch.object(execution.b, "native_runtime_identity", return_value={}), \
                 patch.object(execution.b, "regular_path") as certificate_path, self.assertRaisesRegex(ValueError, "interpreter"):
                execution.preflight(root, HEAD, folder)
            certificate_path.assert_not_called()
            self.assertFalse(folder.exists())
            self.assertFalse((root / execution.ATTEMPT_DIRECTORY).exists())

    def test_cli_dispatch_and_argument_separation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            folder = root / "runs" / (execution.RUN_PREFIX + "a" * 32)
            for index in range(len(execution.TEST_MODULES)):
                command = execution.fresh_command(root, folder, HEAD, "module", CONTEXT_SHA, index=index)
                with patch.object(execution, "module_worker") as worker:
                    execution.main(command[command.index("--root"):])
                    worker.assert_called_once_with(root, folder, HEAD, CONTEXT_SHA, index)
            for mode, target, extra in (("science", "science_worker", {}),
                                        ("verify", "verify_worker", dict(execution_sha=CANDIDATE_SHA))):
                command = execution.fresh_command(root, folder, HEAD, mode, CONTEXT_SHA, **extra)
                with patch.object(execution, target) as worker:
                    execution.main(command[command.index("--root"):])
                    self.assertEqual(worker.call_count, 1)
            for mode, index, sha in (("module", -1, None), ("module", len(execution.TEST_MODULES), None), ("module", True, None),
                                     ("science", 0, None), ("science", None, CANDIDATE_SHA), ("verify", None, None)):
                with self.subTest(mode=mode, index=index), self.assertRaises(ValueError):
                    execution.fresh_command(root, folder, HEAD, mode, CONTEXT_SHA, index=index, execution_sha=sha)
            with patch.object(execution, "run") as run, self.assertRaises(ValueError):
                execution.main(["--root", str(root), "--folder", str(folder), "--expected-head", HEAD,
                                "--mode", "run", "--index", "0"])
            run.assert_not_called()

    def test_exclusive_attempt_and_preflight_failure_are_terminal(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            folder = root / "runs" / (execution.RUN_PREFIX + "a" * 32)
            marker = execution.claim_attempt(root, HEAD, folder)
            self.assertEqual(execution.check_attempt(root, HEAD, folder), marker)
            with self.assertRaises(ValueError):
                execution.claim_attempt(root, HEAD, root / "runs" / (execution.RUN_PREFIX + "b" * 32))
            with patch.object(execution, "preflight", side_effect=ValueError("preflight stop")), \
                 patch.object(execution, "claim_attempt") as reserve, self.assertRaisesRegex(ValueError, "preflight stop"):
                execution.main(["--root", str(root), "--folder", str(folder), "--expected-head", HEAD, "--mode", "reserve"])
            reserve.assert_not_called()
            changed = dict(marker, invocation_head="f" * 40)
            execution.attempt_path(root, HEAD).write_bytes(execution.b.canonical_bytes(changed))
            with self.assertRaises(ValueError):
                execution.check_attempt(root, HEAD, folder)

    def test_complete_pipeline_uses_fresh_saved_verifier_and_held_outputs(self):
        with orchestration_fixture() as (root, folder, events, launched), redirect_stdout(io.StringIO()):
            result = execution.run(root, folder, HEAD)
            self.assertEqual(launched, [("module", i) for i in range(len(execution.TEST_MODULES))] + [("science", None), ("verify", None)])
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["current_tests"], len(execution.TEST_MODULES))
            self.assertEqual(result["science_processes"], 1)
            self.assertGreaterEqual(result["science_process_seconds"], 0)
            self.assertGreaterEqual(result["elapsed_seconds"], result["science_process_seconds"])
            self.assertIn(("held", "receipt.json"), events)
            self.assertLess(events.index(("held", "summary.json")), events.index(("verify", None)))
            self.assertLess(events.index("saved-only-verification"), events.index(("lease-close", "c364-verifier")))
            self.assertLess(events.index(("lease-close", "c364-verifier")), events.index(("held", "independent-verification.json")))
            self.assertEqual(events[-1], ("lease-close", "c364-parent"))
            candidate = execution.b.read_json(folder / "execution-candidate.json")
            self.assertEqual(len(candidate["science_outputs"]), len(execution.science_file_names()) + 1)

    def test_failed_module_or_output_or_verifier_never_reports_completion(self):
        for failure in ("module", "output", "verify", "final-reread"):
            with self.subTest(failure=failure), orchestration_fixture(failure) as (root, folder, _events, launched), \
                 redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                try:
                    execution.run(root, folder, HEAD)
                finally:
                    self.assertFalse((folder / "summary.json").exists())
                    if failure == "module":
                        self.assertEqual(launched, [("module", 0)])
                    self.assertLessEqual(launched.count(("science", None)), 1)

    def test_cli_execution_failure_emits_invalid_without_scientific_verdict(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            folder = root / "runs" / (execution.RUN_PREFIX + "a" * 32)
            console = io.StringIO()
            with patch.object(execution, "run", side_effect=ValueError("invented failed final reread")), \
                 redirect_stdout(console), redirect_stderr(io.StringIO()), self.assertRaises(ValueError):
                execution.main(["--root", str(root), "--folder", str(folder), "--expected-head", HEAD,
                                "--mode", "run"])
            self.assertEqual(console.getvalue().splitlines(), ["run_execution_valid = false"])
            self.assertFalse((folder / "summary.json").exists())

    def test_scientific_gate_miss_is_complete_valid_negative_without_retry(self):
        with orchestration_fixture(status="FAIL") as (root, folder, _events, launched), redirect_stdout(io.StringIO()):
            result = execution.run(root, folder, HEAD)
            self.assertEqual(result["status"], "FAIL")
            self.assertTrue(result["scientific_execution_valid"])
            self.assertEqual(result["training_updates"], execution.contract.expected_work()["optimizer_updates"])
            self.assertEqual(launched.count(("science", None)), 1)
            self.assertEqual(launched.count(("verify", None)), 1)
            self.assertEqual(result["direct_inputs"], [])
            self.assertFalse(result["parent_weights_consumed"])
            self.assertTrue((folder / "summary.json").exists())

    def test_worker_proof_pid_context_and_unique_log_marker(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            runtime = dict(identity=dict(cpu="invented"))
            identity = dict(invocation_head=HEAD, pid=101, parent_pid=77,
                            runtime_identity_sha256=execution.b.digest(runtime["identity"]))
            context = dict(invocation_head=HEAD, runtime=runtime)
            with (folder / "one.log").open("w", encoding="utf-8") as stream, redirect_stdout(stream):
                execution.close_worker(folder, "one.json", identity, CONTEXT_SHA, dict(invented=True))
            self.assertEqual(execution.read_worker(folder, "one.json", 101, context, CONTEXT_SHA)["identity"], identity)
            with self.assertRaises(ValueError):
                execution.read_worker(folder, "one.json", 999, context, CONTEXT_SHA)
            with self.assertRaises(ValueError):
                execution.read_worker(folder, "one.json", 101, context, "a" * 64)
            raw = (folder / "one.log").read_bytes()
            (folder / "one.log").write_bytes(raw + raw)
            with self.assertRaisesRegex(ValueError, "unique worker"):
                execution.read_worker(folder, "one.json", 101, context, CONTEXT_SHA)

    def test_saved_only_denies_neural_and_training_apis_and_restores_them(self):
        import torch
        module = torch.nn.Linear(1, 1)
        tensor = torch.ones(1, requires_grad=True)
        original = torch.nn.Module.__call__
        actions = (lambda: torch.nn.Linear(1, 1), lambda: module(tensor), lambda: tensor.backward(),
                   lambda: torch.autograd.backward(tensor), lambda: torch.autograd.grad(tensor, tensor),
                   lambda: torch.save({}, io.BytesIO()), lambda: torch.load(io.BytesIO()),
                   lambda: torch.optim.Adam(module.parameters()))
        with execution.saved_only():
            for action in actions:
                with self.assertRaisesRegex(ValueError, "saved verifier"):
                    action()
        self.assertIs(torch.nn.Module.__call__, original)
        self.assertEqual(tuple(module(tensor).shape), (1,))

    def test_real_owned_training_calls_and_foreign_fixture_budget_rejection(self):
        import torch
        cls = execution.model_api().BoundaryOperator
        plan = [dict(execution.contract.owner_plan()[0], training_forwards=2,
                     evaluation_forwards=1, optimizer_updates=2)]
        expected = dict(model_constructions=1, optimizer_constructions=1, backward_calls=2,
                        optimizer_updates=2, training_forwards=2, evaluation_forwards=1,
                        neural_forwards=3, parent_models_loaded=0)
        original_threads = torch.get_num_threads()
        original_deterministic = torch.are_deterministic_algorithms_enabled()
        torch.set_num_threads(2)
        torch.use_deterministic_algorithms(True)
        try:
            with patch.object(execution.contract, "owner_plan", return_value=plan), \
                 patch.object(execution.contract, "expected_work", return_value=expected), \
                 patch.object(execution, "science_api", return_value=SimpleNamespace(model_class=lambda: cls)):
                with execution.training_scope() as record:
                    args = [plan[0][key] for key in ("seed", "arm", "motif")]
                    with self.assertRaisesRegex(ValueError, "fixture"):
                        cls(*args, configuration={"fixture": True})
                    model = cls(*args)
                    with self.assertRaisesRegex(ValueError, "foreign"):
                        torch.optim.Adam([torch.nn.Parameter(torch.zeros(1, dtype=torch.float64))],
                                         lr=execution.contract.LR, foreach=False)
                    optimizer = torch.optim.Adam(model.parameters(), lr=execution.contract.LR, foreach=False)
                    with self.assertRaisesRegex(ValueError, "interface"):
                        model(torch.ones((2, 34), dtype=torch.float32))
                    for _ in range(2):
                        model.train()
                        optimizer.zero_grad(set_to_none=True)
                        loss = model(torch.ones((2, 34), dtype=torch.float64)).square().mean()
                        with self.assertRaisesRegex(ValueError, "backward sequence"):
                            loss.backward(create_graph=True)
                        with self.assertRaisesRegex(ValueError, "backward sequence"):
                            loss.backward(retain_graph=True)
                        with self.assertRaisesRegex(ValueError, "backward sequence"):
                            torch.autograd.backward(loss, None, False, True)
                        loss.backward()
                        optimizer.step()
                    with self.assertRaisesRegex(ValueError, "budget"):
                        optimizer.step()
                    with self.assertRaisesRegex(ValueError, "checkpoints"):
                        torch.save({}, io.BytesIO())
                    model.eval()
                    with torch.no_grad():
                        model(torch.zeros((2, 34), dtype=torch.float64))
                    with torch.no_grad(), self.assertRaisesRegex(ValueError, "budget"):
                        model(torch.zeros((2, 34), dtype=torch.float64))
                execution.bind_observed_work(record, expected)
                self.assertEqual(record["optimizers"], [dict(index=0, model_instance=0, updates=2)])
                self.assertEqual(record["model_instances"][0]["parameters"], plan[0]["parameters"])
        finally:
            torch.set_num_threads(original_threads)
            torch.use_deterministic_algorithms(original_deterministic)

    def test_closed_work_rejects_owner_order_parameter_counter_and_boolean_changes(self):
        original = observed_fixture()
        execution.bind_observed_work(original, work_fixture())
        for mutate in (
            lambda record: record["optimizers"][0].update(updates=0),
            lambda record: record["model_instances"][0].update(parameters=1),
            lambda record: record["model_instances"][0].update(training_forwards=0),
            lambda record: record["model_instances"].reverse(),
            lambda record: record.update(backward_calls=0),
            lambda record: record.update(parent_models_loaded=True),
            lambda record: record.update(torch_checkpoint_reads=False),
            lambda record: record.update(unregistered_counter=0),
        ):
            changed = copy.deepcopy(original)
            mutate(changed)
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                execution.validate_training_scope(changed)
        changed_work = work_fixture()
        changed_work["optimizer_updates"] += 1
        with self.assertRaises(ValueError):
            execution.bind_observed_work(original, changed_work)

    def test_science_receipt_rejects_outside_duplicate_and_extra_payloads(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            folder = root / "attempt"
            folder.mkdir()
            receipt = write_science_fixture(root, folder)
            self.assertEqual(len(execution.validate_science_receipt(root, folder, HEAD, receipt)), len(execution.science_file_names()) + 1)
            for change in (lambda r: r["files"][0].update(path="foreign.bin"),
                           lambda r: r["files"].__setitem__(0, r["files"][1])):
                altered = copy.deepcopy(receipt)
                change(altered)
                with self.assertRaises(ValueError):
                    execution.validate_science_receipt(root, folder, HEAD, altered)
            (folder / "science/extra.bin").write_bytes(b"extra")
            with self.assertRaisesRegex(ValueError, "directory"):
                execution.validate_science_receipt(root, folder, HEAD, receipt)

    def test_partial_stdout_json_cannot_be_split_by_heartbeat(self):
        code = "import sys,time;sys.stdout.write('record = {\\\"value\\\":');sys.stdout.flush();time.sleep(.25);print('123}')"
        with tempfile.TemporaryDirectory() as temporary:
            logfile = Path(temporary) / "child.log"
            console = io.StringIO()
            # Force heartbeat time to advance without a long blocking child.
            real_clock = execution.time.monotonic
            ticks = iter(range(0, 1000, 11))
            def clock():
                return real_clock() + next(ticks)
            with patch.object(execution, "registration", return_value=dict(worker_timeout_seconds=1000)), \
                 patch.object(execution.time, "monotonic", side_effect=clock), redirect_stdout(console):
                execution.run_worker(Path(temporary), [sys.executable, "-I", "-B", "-X",
                    "pycache_prefix=" + str(Path(temporary) / "unused-bytecode"), "-u", "-c", code], logfile, "invented")
            records = [line for line in console.getvalue().splitlines() if line.startswith("record = ")]
            self.assertEqual(records, ['record = {"value":123}'])
            self.assertIn("c364_heartbeat = ", console.getvalue())
            self.assertEqual(logfile.read_text(), 'record = {"value":123}\n')


if __name__ == "__main__":
    unittest.main()
