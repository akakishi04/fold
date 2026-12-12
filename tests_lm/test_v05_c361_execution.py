"""C361 orchestration contracts on public records and synthetic workers only.

The published C360 console text is source evidence, not a native checkpoint.
No test opens learned weights/corpus, launches a GPU, or runs a scientific job.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager, redirect_stdout
import copy
import io
import os
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

from tools import c361_execution as execution

HEAD = "1" * 40
CONTEXT_SHA = "2" * 64
EXECUTION_SHA = "3" * 64


def passed_result(ids):
    return dict(tests=len(ids), failures=0, errors=0, skipped=0, expected_failures=0,
                unexpected_successes=0, successful=True, started_ids=list(ids), success_ids=list(ids))


@contextmanager
def orchestration_fixture(fail_phase=None):
    """Run real supervisor/proof logic, replacing only native acquisition/work."""
    with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
        root = Path(temporary).resolve()
        folder = root / "runs" / (execution.RUN_PREFIX + "a" * 32)
        folder.mkdir(parents=True)
        events = []
        groups = [dict(module=f"invented_module_{i}", test_ids=[f"invented_module_{i}.Case.test_ok"])
                  for i in range(2)]
        jobs = [dict(index=i, directory=f"invented-job-{i:02d}", pathway="invented") for i in range(36)]
        identity = dict(environment={"CUBLAS_WORKSPACE_CONFIG": None}, runtime="invented")
        certificate = dict(runtime=dict(identity=identity, inventory=[]))
        def held_hash(path):
            events.append(("held", Path(path).name))
            return execution.b.sha256_file(path)

        cache = SimpleNamespace(sha=held_hash)

        @contextmanager
        def locked(*_args):
            events.append("lease-open")
            try:
                yield cache
            finally:
                events.append("lease-close")

        def prerequisite(*_args, **_kwargs):
            events.append("qualified-prerequisites")
            return certificate

        launched = []

        def worker(_root, command, logfile, _label):
            mode = command[command.index("--mode") + 1]
            index = int(command[command.index("--index") + 1]) if "--index" in command else None
            context_sha = command[command.index("--context-sha256") + 1]
            events.append((mode, index))
            launched.append((mode, index))
            pid = 1000 + len(launched)
            logfile.write_bytes(b"synthetic process log\n")
            if mode == "module":
                result = passed_result(groups[index]["test_ids"])
                if fail_phase == "module":
                    result.update(successful=False, failures=1, success_ids=[])
                filename = f"module-{index:02d}.json"
                payload = dict(index=index, group=groups[index], result=result)
            elif mode == "probe":
                filename = "gpu-probe.json"
                payload = dict(status="FAIL" if fail_phase == "probe" else "PASS", images=[],
                               forwards=21, core_calls=14, model_constructions=9,
                               discovery=dict(forwards=9, core_calls=6, model_constructions=9, deciding=False))
            elif mode == "job":
                if "images-held" not in events:
                    raise AssertionError("measurement before image leases")
                job = jobs[index]
                output = folder / "science" / job["directory"]
                output.mkdir()
                receipt = dict(index=index, software_fixture=True)
                execution.b.write_new_json(output / "receipt.json", receipt)
                (output / "invented-a.bin").write_bytes(b"a")
                (output / "invented-b.bin").write_bytes(b"b")
                filename = f"job-{index:02d}.json"
                payload = dict(index=index, job=job, receipt=receipt,
                               receipt_sha256=execution.b.sha256_file(output / "receipt.json"))
            elif mode == "verify":
                filename = "independent-verification.json"
                candidate_sha = command[command.index("--execution-sha256") + 1]
                if execution.b.sha256_file(folder / "execution-candidate.json") != candidate_sha:
                    raise AssertionError("verifier not bound to actual candidate")
                detail_path = folder / "comparison-details.json"
                execution.b.write_new_json(detail_path, dict(software_fixture=True, comparisons=[]))
                detail = execution.b.descriptor(root, detail_path, "all-comparison-details")
                if fail_phase == "details":
                    detail["sha256"] = "0" * 64
                payload = dict(execution_sha256=candidate_sha,
                               scientific_summary=dict(status="PASS", software_fixture=True,
                                                       comparison_details=detail))
            else:
                raise AssertionError("unknown synthetic phase")
            proof = dict(schema="fold-c361-worker-v1", context_sha256=context_sha,
                         identity=dict(invocation_head=HEAD, pid=pid, parent_pid=999,
                                       cublas_workspace=execution.runtime.WORKSPACE_CONFIG,
                                       base_runtime_sha256=execution.b.digest(
                                           execution.runtime.child_base_identity(identity))),
                         payload=payload)
            execution.b.write_new_json(folder / filename, proof)
            marker = dict(path=filename, sha256=execution.b.digest(proof), record=proof)
            if fail_phase == "wrong-marker":
                marker["sha256"] = "0" * 64
            line = b"c361_worker_record = " + execution.b.canonical_bytes(marker)
            with logfile.open("ab") as output:
                output.write(line)
                if fail_phase == "duplicate-marker":
                    output.write(line)
            return pid

        patches = [
            patch.object(execution, "registration", return_value=dict(allowed_additions=[], max_science_output_bytes=100000)),
            patch.object(execution, "active_guard", return_value="4" * 40),
            patch.object(execution, "check_attempt"),
            patch.object(execution.shared, "locked_cache", side_effect=locked),
            patch.object(execution.b, "load_verified_baseline", side_effect=prerequisite),
            patch.object(execution.b, "source_snapshot", return_value=dict(tree="5" * 40)),
            patch.object(execution.b, "tree_blobs", return_value={"invented.py": "6" * 40}),
            patch.object(execution.b, "native_runtime_identity", return_value=identity),
            patch.object(execution, "consumer_pins", return_value={}),
            patch.object(execution, "direct_inputs", return_value=[]),
            patch.object(execution, "accepted_parent", return_value=dict(software_fixture=True)),
            patch.object(execution, "retained_recovery_attempts", return_value=dict(software_fixture=True)),
            patch.object(execution, "loaded_groups", return_value=groups),
            patch.object(execution, "evidence_api", return_value=SimpleNamespace(jobs=lambda: jobs)),
            patch.object(execution.runtime, "hold_images", side_effect=lambda _rows, _cache: events.append("images-held")),
            patch.object(execution, "run_worker", side_effect=worker),
        ]
        for item in patches:
            stack.enter_context(item)
        stack.enter_context(redirect_stdout(io.StringIO()))
        yield root, folder, events, launched


class C361ExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Path(__file__).resolve().parents[1]
        cls.source_head = execution.b.git(cls.repo, "rev-parse", "HEAD")
        names = ["docs/experiment-run-logs/c360/latest.log", "docs/experiment-run-logs/c360/latest.json"]
        cls.public_blobs = {name: execution.b.git_blob((cls.repo / name).read_bytes().replace(b"\r\n", b"\n"))
                            for name in names}
        lines = (cls.repo / names[0]).read_text(encoding="utf-8").splitlines()
        summaries = [execution.b.strict_loads(line.split(" = ", 1)[1]) for line in lines
                     if line.startswith("c360_execution_summary_record = ")]
        if len(summaries) != 1:
            raise AssertionError("unique immutable published C360 summary required")
        manifest = next(row for row in summaries[0]["direct_inputs"]
                        if row["path"] == "data/c360-wikitext-byte-v1/manifest.json")
        cls.parent_registration = dict(
            parent=dict(publication_blobs=cls.public_blobs,
                        receipt_sha256="71f82d5cedab4f915c83b100d4ea1fdc3d7164f65e2103aaa253e14f096a9d63",
                        summary_sha256="79e11e11ad8b80f5cf80bb448e1134869f77866ab8a93f9ae01c0f04c292b863",
                        execution_head="5b8c7dc9f8aa53e3dabfd86b0c2e53d53e892e1a"),
            direct_inputs=[dict(path=execution.PARENT_FOLDER + "/models.json", bytes=29765470,
                                sha256="f8ffc3d581dff816ea237a7ba49603b827d1ffeb0ab9d96d1153092254870a94"),
                           manifest])

    def test_folder_and_exclusive_attempt_binding_prevent_automatic_retry(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            folder = root / "runs" / (execution.RUN_PREFIX + "a" * 32)
            self.assertEqual(execution.folder_contract(root, folder), folder)
            for bad in (root / folder.name, root / "runs" / (execution.RUN_PREFIX + "A" * 32),
                        root / "runs" / (execution.RUN_PREFIX + "a" * 31)):
                with self.subTest(path=bad), self.assertRaises(ValueError):
                    execution.folder_contract(root, bad)
            reserved = execution.claim_attempt(root, HEAD, folder)
            self.assertFalse(reserved["automatic_retry"])
            execution.check_attempt(root, HEAD, folder)
            with self.assertRaisesRegex(ValueError, "already used"):
                execution.claim_attempt(root, HEAD, folder)
            another = root / "runs" / (execution.RUN_PREFIX + "b" * 32)
            with self.assertRaisesRegex(ValueError, "already used"):
                execution.claim_attempt(root, "7" * 40, another)
            path = execution.attempt_path(root, HEAD)
            changed = execution.b.read_json(path)
            changed["automatic_retry"] = True
            path.write_bytes(execution.b.canonical_bytes(changed))
            with self.assertRaisesRegex(ValueError, "binding"):
                execution.check_attempt(root, HEAD, folder)

    def test_existing_attempt_stops_preflight_before_native_runtime_or_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            folder = root / "runs" / (execution.RUN_PREFIX + "a" * 32)
            (root / execution.ATTEMPT_DIRECTORY).mkdir(parents=True)
            with patch.object(execution, "active_guard", return_value="4" * 40), \
                 patch.object(execution.b, "native_runtime_identity") as identity, \
                 patch.object(execution, "direct_inputs") as inputs:
                with self.assertRaisesRegex(ValueError, "no automatic retry"):
                    execution.preflight(root, HEAD, folder)
                identity.assert_not_called()
                inputs.assert_not_called()
            self.assertFalse(folder.exists())

    def test_fresh_command_round_trips_through_actual_cli_dispatch(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            folder = root / "runs" / (execution.RUN_PREFIX + "a" * 32)
            routes = {"module": "module_worker", "probe": "probe_worker", "job": "job_worker", "verify": "verify_worker"}
            for mode, method in routes.items():
                with self.subTest(mode=mode):
                    index = 3 if mode in ("module", "job") else None
                    candidate = EXECUTION_SHA if mode == "verify" else None
                    command = execution.fresh_command(root, folder, HEAD, mode, CONTEXT_SHA,
                                                       index=index, execution_sha=candidate)
                    self.assertEqual(command[:6], [sys.executable, "-I", "-B", "-X", "faulthandler", "-X"])
                    self.assertIn("pycache_prefix=" + str(folder / "unused-bytecode" / (mode + "-" + str(index))), command)
                    script = str(root / "tools/c361_execution.py")
                    argv = command[command.index(script):]
                    with patch.object(sys, "argv", argv), patch.object(execution, method) as target, \
                         redirect_stdout(io.StringIO()):
                        execution.main()
                    expected = [root, folder, HEAD, CONTEXT_SHA]
                    if mode in ("module", "job"):
                        expected.append(index)
                    elif mode == "verify":
                        expected.append(candidate)
                    target.assert_called_once_with(*expected)

    def test_fresh_command_rejects_bad_modes_indices_and_hash_combinations(self):
        root, folder = Path.cwd(), Path.cwd() / "invented-folder"
        bad = [dict(mode="reserve", index=None), dict(mode="module", index=None),
               dict(mode="module", index=True), dict(mode="job", index=-1),
               dict(mode="probe", index=0), dict(mode="verify", index=None),
               dict(mode="probe", index=None, execution_sha=EXECUTION_SHA),
               dict(mode="verify", index=None, execution_sha="bad")]
        for kwargs in bad:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                execution.fresh_command(root, folder, HEAD, context_sha=CONTEXT_SHA, **kwargs)
        with self.assertRaises(ValueError):
            execution.fresh_command(root, folder, HEAD, "probe", "bad")

    def test_worker_context_binds_source_hash_and_only_declared_environment_delta(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            parent = dict(environment={"CUBLAS_WORKSPACE_CONFIG": None, "OMP_NUM_THREADS": "2"})
            tree = {"invented.py": "4" * 40}
            context = dict(invocation_head=HEAD, registration_sha256=execution.REGISTRATION_SHA,
                           source_pins=tree, runtime=dict(identity=parent))
            execution.b.write_new_json(root / "context.json", context)
            sha = execution.b.sha256_file(root / "context.json")
            child = execution.runtime.child_base_identity(parent)
            with patch.object(execution, "active_guard"), patch.object(execution, "check_attempt"), \
                 patch.object(execution.b, "tree_blobs", return_value=tree), \
                 patch.object(execution.b, "native_runtime_identity", return_value=child) as native:
                actual, proof_identity = execution.worker_context(root, root, HEAD, sha)
                self.assertEqual(actual, context)
                self.assertEqual(proof_identity["base_runtime_sha256"], execution.b.digest(child))
                for bad in (parent, dict(environment={"CUBLAS_WORKSPACE_CONFIG": ":4096:8", "OMP_NUM_THREADS": "9"})):
                    native.return_value = bad
                    with self.subTest(identity=bad), self.assertRaisesRegex(ValueError, "runtime delta"):
                        execution.worker_context(root, root, HEAD, sha)
                with self.assertRaisesRegex(ValueError, "context hash"):
                    execution.worker_context(root, root, HEAD, "0" * 64)
                with patch.object(execution.b, "tree_blobs", return_value={}):
                    with self.assertRaisesRegex(ValueError, "source/context"):
                        execution.worker_context(root, root, HEAD, sha)

    def test_loaded_groups_use_real_loader_and_exact_ids(self):
        name = "c361_invented_test_group"
        module = ModuleType(name)
        case = type("FixtureCase", (unittest.TestCase,),
                    {"__module__": name, "test_first": lambda self: None, "test_second": lambda self: None})
        module.FixtureCase = case
        expected = dict(module=name, test_ids=[name + ".FixtureCase.test_first", name + ".FixtureCase.test_second"])
        with patch.dict(sys.modules, {name: module}), \
             patch.object(execution, "registration", return_value=dict(tests=[expected])) as registration:
            self.assertEqual(execution.loaded_groups(), [expected])
            registration.return_value = dict(tests=[dict(expected, test_ids=expected["test_ids"][:-1])])
            with self.assertRaisesRegex(ValueError, "test IDs"):
                execution.loaded_groups()
            registration.return_value = dict(tests=[dict(module="c361_nonexistent_invented_module", test_ids=["anything"])])
            with self.assertRaisesRegex(ValueError, "actual current-test loader"):
                execution.loaded_groups()

    def test_module_worker_checks_index_before_executing_and_binds_selected_group(self):
        ids = ["invented.Case.test_ok"]
        groups = [dict(module="invented", test_ids=ids)]
        with patch.object(execution, "worker_context", return_value=({}, {"identity": "invented"})), \
             patch.object(execution, "loaded_groups", return_value=groups), \
             patch.object(execution.shared, "execute_tests", return_value=passed_result(ids)) as run, \
             patch.object(execution, "close_worker") as close:
            for index in (None, True, -1, 1):
                with self.subTest(index=index), self.assertRaises(ValueError):
                    execution.module_worker(Path.cwd(), Path.cwd(), HEAD, CONTEXT_SHA, index)
            run.assert_not_called()
            execution.module_worker(Path.cwd(), Path.cwd(), HEAD, CONTEXT_SHA, 0)
            run.assert_called_once_with("invented", ids, historical=False)
            self.assertEqual(close.call_args.args[1], "module-00.json")
            self.assertEqual(close.call_args.args[4]["group"], groups[0])

    def test_accepted_parent_uses_actual_public_c360_records_without_native_files(self):
        with patch.object(execution, "registration", return_value=self.parent_registration):
            result = execution.accepted_parent(self.repo, self.source_head)
        self.assertEqual(result["execution_head"], "5b8c7dc9f8aa53e3dabfd86b0c2e53d53e892e1a")
        self.assertEqual(result["scientific_status"], "ACCEPTED VALID NEGATIVE")
        self.assertFalse(result["reexecuted"])

    def test_accepted_parent_rejects_wrong_receipt_summary_blob_and_direct_input(self):
        for mode in ("receipt", "summary", "execution", "blob", "input-bytes", "input-hash"):
            with self.subTest(mode=mode):
                reg = copy.deepcopy(self.parent_registration)
                if mode in ("receipt", "summary"):
                    reg["parent"][mode + "_sha256"] = "0" * 64
                elif mode == "execution":
                    reg["parent"]["execution_head"] = HEAD
                elif mode == "blob":
                    reg["parent"]["publication_blobs"]["docs/experiment-run-logs/c360/latest.log"] = "0" * 40
                elif mode == "input-bytes":
                    reg["direct_inputs"][0]["bytes"] += 1
                else:
                    reg["direct_inputs"][1]["sha256"] = "0" * 64
                with patch.object(execution, "registration", return_value=reg), self.assertRaises(ValueError):
                    execution.accepted_parent(self.repo, self.source_head)

    def test_run_worker_uses_child_environment_and_never_retries_nonzero_exit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            before = dict(os.environ)
            process = SimpleNamespace(pid=1234, returncode=7, poll=lambda: 7)
            with patch.object(execution, "registration", return_value=dict(worker_timeout_seconds=10)), \
                 patch.object(execution.subprocess, "Popen", return_value=process) as launch, \
                 patch.object(execution.shared, "stop_process_tree") as stop, \
                 redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(ValueError, "no automatic retry"):
                    execution.run_worker(root, ["invented-command"], root / "worker.log", "invented")
                launch.assert_called_once()
                stop.assert_not_called()
                env = launch.call_args.kwargs["env"]
                self.assertEqual(env["CUBLAS_WORKSPACE_CONFIG"], ":4096:8")
                self.assertEqual(env["PYTHONIOENCODING"], "utf-8")
            self.assertEqual(dict(os.environ), before)
            self.assertTrue((root / "worker.log").exists())

    def test_frozen_work_blocks_training_checkpoint_io_and_saved_verifier_models(self):
        import torch

        owners = [(torch, "load"), (torch, "save"), (torch.Tensor, "backward"),
                  (torch.autograd, "backward"), (torch.autograd, "grad"),
                  (torch.optim.Optimizer, "__init__"), (torch.optim.Optimizer, "add_param_group"),
                  (torch.nn.Module, "__init__"), (torch.nn.Module, "__call__")]
        before = [getattr(owner, name) for owner, name in owners]
        with torch.random.fork_rng(devices=[]):
            model = torch.nn.Linear(2, 2, dtype=torch.float64, device="cpu").eval().requires_grad_(False)
        values = torch.ones((1, 2), dtype=torch.float64, device="cpu")
        with execution.frozen_work():
            with torch.inference_mode():
                self.assertEqual(model(values).shape, (1, 2))
            forbidden = [lambda: torch.load("missing-invented-checkpoint"),
                         lambda: torch.save({}, io.BytesIO()), lambda: values.backward(),
                         lambda: torch.autograd.backward(values),
                         lambda: torch.autograd.grad(values, values),
                         lambda: torch.optim.Optimizer([], {}),
                         lambda: torch.optim.Optimizer.add_param_group(None, {})]
            for index, call in enumerate(forbidden):
                with self.subTest(call=index), self.assertRaisesRegex(ValueError, "frozen/saved work"):
                    call()
        with execution.frozen_work(saved_only=True):
            self.assertEqual(execution.b.canonical_bytes(dict(saved_only=True)), b'{"saved_only":true}\n')
            with self.assertRaisesRegex(ValueError, "frozen/saved work"):
                torch.nn.Linear(2, 2, dtype=torch.float64, device="cpu")
            with self.assertRaisesRegex(ValueError, "frozen/saved work"):
                model(values)
        self.assertTrue(all(getattr(owner, name) is original
                            for (owner, name), original in zip(owners, before, strict=True)))

    def test_integrated_run_orders_prerequisites_tests_probe_36_jobs_and_verifier(self):
        with orchestration_fixture() as (root, folder, events, launched):
            result = execution.run(root, folder, HEAD)
            self.assertEqual(launched, [("module", 0), ("module", 1), ("probe", None)]
                             + [("job", index) for index in range(36)] + [("verify", None)])
            self.assertLess(events.index("qualified-prerequisites"), events.index(("module", 0)))
            self.assertLess(events.index(("probe", None)), events.index("images-held"))
            self.assertLess(events.index("images-held"), events.index(("job", 0)))
            self.assertLess(events.index(("verify", None)), events.index("lease-close"))
            self.assertLess(events.index(("held", "comparison-details.json")), events.index("lease-close"))
            candidate = execution.b.read_json(folder / "execution-candidate.json")
            self.assertEqual((len(candidate["tests"]), len(candidate["jobs"]), len(candidate["science_outputs"])),
                             (2, 36, 108))
            self.assertTrue(result["scientific_execution_valid"])
            self.assertEqual(result["training_updates"], 0)
            self.assertFalse(result["q1_reuse"]["gpu_qualification"])
        with orchestration_fixture("details") as (root, folder, _events, _launched):
            with self.assertRaisesRegex(ValueError, "direct input changed"):
                execution.run(root, folder, HEAD)
            self.assertFalse((folder / "summary.json").exists())

    def test_failed_current_test_or_gpu_prerequisite_stops_without_jobs_or_retry(self):
        for failure in ("module", "probe", "duplicate-marker", "wrong-marker"):
            with self.subTest(failure=failure), orchestration_fixture(failure) as (root, folder, _events, launched):
                with self.assertRaises(ValueError):
                    execution.run(root, folder, HEAD)
                self.assertFalse(any(mode in ("job", "verify") for mode, _ in launched))
                if failure != "probe":
                    self.assertEqual(launched, [("module", 0)])
                else:
                    self.assertEqual(launched, [("module", 0), ("module", 1), ("probe", None)])
                self.assertTrue((folder / "execution-started.json").exists())
                before = list(launched)
                with self.assertRaises(FileExistsError):
                    execution.run(root, folder, HEAD)
                self.assertEqual(launched, before)
                self.assertFalse((folder / "summary.json").exists())


if __name__ == "__main__":
    unittest.main()
