"""C362 process/ownership contracts using public text and invented data only.

Native leases and registered corpus work are never run by these fixtures.
The coordinator tests exercise its real proof reader and saved-verifier ordering.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager, redirect_stdout
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import c362_execution as execution

HEAD, CONTEXT_SHA, CANDIDATE_SHA = "1" * 40, "2" * 64, "3" * 64
REPOSITORY = Path(__file__).resolve().parents[1]


def success(ids):
    return dict(tests=len(ids), failures=0, errors=0, skipped=0, expected_failures=0,
                unexpected_successes=0, successful=True, started_ids=list(ids), success_ids=list(ids))


def observed_fixture():
    """Invented completed counters for proof-transport tests, never a measured fit."""
    c = execution.contract
    rows, optimizers = [], []
    for repeat in range(2):
        for seed in c.SEEDS:
            for arm in c.ARMS:
                trained = repeat == 0
                training = c.STEPS if trained else 0
                gemm = 20 if trained and arm == "shared" else 0
                evaluation = (40 if trained else 20) + gemm
                rows.append(dict(index=len(rows), seed=seed, arm=arm, parameters=c.parameter_count(arm),
                                 training_forwards=training, evaluation_forwards=evaluation,
                                 core_calls=2 * (training + evaluation), gemm_native_forwards=gemm))
    for seed in c.SEEDS:
        for arm in c.fit_order(seed):
            owner = next(r["index"] for r in rows if (r["seed"], r["arm"]) == (seed, arm))
            optimizers.append(dict(index=len(optimizers), model_instance=owner, seed=seed, arm=arm, updates=c.STEPS))
    return dict(policy=execution.TRAINING_POLICY, model_instances=rows, optimizers=optimizers,
                optimizer_updates=3072, backward_calls=3072, training_forwards=3072,
                evaluation_forwards=420, core_calls=6984, training_core_calls=6144,
                evaluation_core_calls=840, gemm_native_forwards=60, torch_checkpoint_reads=0,
                torch_checkpoint_writes=0, parent_models_loaded=0)


def work_fixture():
    return dict(model_constructions=12, optimizer_constructions=6, backward_calls=3072,
                optimizer_updates=3072, training_forwards=3072, evaluation_forwards=420,
                neural_forwards=3492, core_calls=6984, parent_models_loaded=0,
                test_neural_evaluations=0, memory_sessions_executed=0)


def write_science_fixture(root, folder):
    c, b = execution.contract, execution.b
    science = folder / "science"
    science.mkdir()
    summary = dict(schema="fold-c362-scientific-summary-v1", experiment_id=execution.EXPERIMENT_ID,
                   revision=execution.REVISION, invocation_head=HEAD, specification_sha256=c.digest(c.specification()),
                   dataset_binding="4" * 64, status="PASS", scientific_execution_valid=True,
                   work=work_fixture(), software_fixture=True)
    for name in execution.science_file_names():
        path = science / name
        path.parent.mkdir(exist_ok=True)
        if name == "summary.json":
            b.write_new_json(path, summary)
        else:
            path.write_bytes(b"invented-only\n")
    rows = [b.descriptor(root, science / name, "invented-output") for name in sorted(execution.science_file_names())]
    receipt = dict(schema="fold-c362-science-receipt-v1", experiment_id=execution.EXPERIMENT_ID,
                   revision=execution.REVISION, invocation_head=HEAD, specification_sha256=c.digest(c.specification()),
                   dataset_binding=summary["dataset_binding"], summary=summary, summary_sha256=b.digest(summary),
                   files=rows, work=work_fixture(), science_seconds=0.01)
    b.write_new_json(science / "receipt.json", receipt)
    return receipt


@contextmanager
def orchestration_fixture(failure=None):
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
        parent = dict(public_parent="invented")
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
                    receipt = write_science_fixture(root, folder)
                    execution.close_worker(folder, "science-worker.json", phase, context_sha,
                        dict(receipt=receipt, receipt_sha256=execution.b.digest(receipt), observed_work=observed_fixture()))
                    if failure == "output":
                        (folder / "science/models.json").write_bytes(b"tamper")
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
            (execution, "accepted_parent", lambda *_: parent), (execution, "consumer_pins", lambda *_: {}),
            (execution, "run_worker", worker), (execution.shared, "locked_cache", locked),
            (execution.b, "load_verified_baseline", lambda *_a, **_k: certificate),
            (execution.b, "source_snapshot", lambda *_a, **_k: source),
            (execution.b, "tree_blobs", lambda *_: {}),
            (execution.b, "runtime_file_inventory", lambda *_: []),
            (execution.b, "native_runtime_identity", lambda: identity),
        ):
            stack.enter_context(patch.object(owner, name, value))
        yield root, folder, events, launched


class C362ExecutionTests(unittest.TestCase):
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
            for mode, index, sha in (("module", -1, None), ("module", 4, None), ("module", True, None),
                                     ("science", 0, None), ("science", None, CANDIDATE_SHA), ("verify", None, None)):
                with self.subTest(mode=mode, index=index), self.assertRaises(ValueError):
                    execution.fresh_command(root, folder, HEAD, mode, CONTEXT_SHA, index=index, execution_sha=sha)
            with patch.object(execution, "run") as run, self.assertRaises(ValueError):
                execution.main(["--root", str(root), "--folder", str(folder), "--expected-head", HEAD,
                                "--mode", "run", "--index", "0"])
            run.assert_not_called()

    def test_accepted_parent_raw_bytes_before_semantics(self):
        log = (REPOSITORY / execution.PARENT_LOG).read_bytes().replace(b"\r\n", b"\n")
        metadata = (REPOSITORY / execution.PARENT_METADATA).read_bytes()
        line = next(s for s in log.decode().splitlines() if s.startswith("c361_execution_summary_record = "))
        summary = json.loads(line.split(" = ", 1)[1])
        inputs = [r for r in summary["direct_inputs"] if r["path"].startswith(execution.PREPARED_DIRECTORY + "/")]
        self.assertEqual(len(inputs), 3)
        tree = {execution.PARENT_LOG: execution.PARENT_LOG_BLOB,
                execution.PARENT_METADATA: execution.PARENT_METADATA_BLOB}
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / execution.PARENT_LOG
            target.parent.mkdir(parents=True)
            (root / execution.PARENT_METADATA).write_bytes(metadata)
            with patch.object(execution, "registration", return_value=dict(direct_inputs=inputs)), \
                 patch.object(execution.b, "tree_blobs", return_value=tree):
                for raw in (log, log.replace(b"\n", b"\r\n")):
                    target.write_bytes(raw)
                    result = execution.accepted_parent(root, HEAD)
                    self.assertFalse(result["raw_parent_artifacts_consumed"])
                    self.assertEqual(result["summary_sha256"], execution.PARENT_SUMMARY_SHA)
                target.write_bytes(b"untrusted arbitrary JSON")
                with patch.object(execution.b, "strict_loads", side_effect=AssertionError("parsed before authentication")), \
                     self.assertRaisesRegex(ValueError, "source byte/blob"):
                    execution.accepted_parent(root, HEAD)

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
            self.assertEqual(launched, [("module", i) for i in range(4)] + [("science", None), ("verify", None)])
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["current_tests"], 4)
            self.assertEqual(result["science_processes"], 1)
            self.assertIn(("held", "receipt.json"), events)
            self.assertLess(events.index(("held", "models.json")), events.index(("verify", None)))
            self.assertLess(events.index("saved-only-verification"), events.index(("lease-close", "c362-verifier")))
            self.assertLess(events.index(("lease-close", "c362-verifier")), events.index(("held", "independent-verification.json")))
            self.assertEqual(events[-1], ("lease-close", "c362-parent"))
            candidate = execution.b.read_json(folder / "execution-candidate.json")
            self.assertEqual(len(candidate["science_outputs"]), 57)

    def test_failed_module_or_output_or_verifier_never_reports_completion(self):
        for failure in ("module", "output", "verify"):
            with self.subTest(failure=failure), orchestration_fixture(failure) as (root, folder, _events, launched), \
                 redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                try:
                    execution.run(root, folder, HEAD)
                finally:
                    self.assertFalse((folder / "summary.json").exists())
                    if failure == "module":
                        self.assertEqual(launched, [("module", 0)])
                    self.assertLessEqual(launched.count(("science", None)), 1)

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

    def test_training_scope_checkpoint_reload_owned_updates_and_foreign_rejection(self):
        import torch
        api = execution.model_api()
        previous_threads = torch.get_num_threads()
        torch.set_num_threads(2)
        try:
            configuration = execution.contract.native_configuration()
            configuration["mid_step"] = 1
            # This synthetic-only midpoint gives the real restore path two
            # updates without executing the registered 256-update prefix.
            # Width, float64 owners and the production guard budgets remain.
            with patch.object(execution.contract, "native_configuration", return_value=configuration), \
                 execution.training_scope() as record:
                config = api.SharedBasisConfig(mid_step=1)
                windows = [dict(id="invented-three-targets", inputs=[257, 97, 98], targets=[97, 98, 99])]
                session = api.TrainingSession(execution.contract.SEEDS[0], windows, arm="shared", config=config)
                optimizer = session.optimizer
                with self.assertRaisesRegex(ValueError, "foreign"):
                    torch.optim.Adam([torch.nn.Parameter(torch.zeros(1, dtype=torch.float64))], lr=0.003, foreach=False)
                session.update()
                checkpoint = json.loads(api.blob(session.checkpoint()))
                model_identity, optimizer_identity = id(session.model), id(optimizer)
                session.restore_checkpoint(checkpoint)
                self.assertEqual((id(session.model), id(session.optimizer)), (model_identity, optimizer_identity))
                self.assertEqual(session.optimizer_record(), checkpoint["optimizer"])
                session.update()
                self.assertEqual((record["training_forwards"], record["backward_calls"], record["optimizer_updates"], record["core_calls"]), (2, 2, 2, 4))
                with self.assertRaisesRegex(ValueError, "budget"):
                    optimizer.step()
                with self.assertRaisesRegex(ValueError, "fixture"):
                    api.CausalByteSharedBasis(execution.contract.SEEDS[0], "shared", api.SharedBasisConfig(fixture=True))
                session.close()
            with self.assertRaises(ValueError):
                execution.validate_training_scope(record)
        finally:
            torch.set_num_threads(previous_threads)

    def test_closed_work_rejects_owner_update_route_and_gemm_budget_changes(self):
        original = observed_fixture()
        execution.bind_observed_work(original, work_fixture())
        for mutate in (
            lambda r: r["optimizers"][0].update(updates=511),
            lambda r: r["model_instances"][0].update(core_calls=0),
            lambda r: r["model_instances"][7].update(gemm_native_forwards=20, evaluation_forwards=40),
            lambda r: r.update(backward_calls=3073),
            lambda r: r["optimizers"].reverse(),
        ):
            changed = copy.deepcopy(original)
            mutate(changed)
            with self.assertRaises(ValueError):
                execution.validate_training_scope(changed)

    def test_science_receipt_rejects_outside_duplicate_and_extra_payloads(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            folder = root / "attempt"
            folder.mkdir()
            receipt = write_science_fixture(root, folder)
            self.assertEqual(len(execution.validate_science_receipt(root, folder, HEAD, receipt)), 57)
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
                execution.run_worker(Path(temporary), [sys.executable, "-I", "-B", "-u", "-c", code], logfile, "invented")
            records = [line for line in console.getvalue().splitlines() if line.startswith("record = ")]
            self.assertEqual(records, ['record = {"value":123}'])
            self.assertIn("c362_heartbeat = ", console.getvalue())
            self.assertEqual(logfile.read_text(), 'record = {"value":123}\n')


if __name__ == "__main__":
    unittest.main()
