"""C363 process/ownership contracts using public text and invented data only.

Native leases and registered corpus work are never run by these fixtures.
The coordinator tests exercise its real proof reader and saved-verifier ordering.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager, redirect_stdout
import copy
import io
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import c363_execution as execution

HEAD, CONTEXT_SHA, CANDIDATE_SHA = "1" * 40, "2" * 64, "3" * 64
REPOSITORY = Path(__file__).resolve().parents[1]


def success(ids):
    return dict(tests=len(ids), failures=0, errors=0, skipped=0, expected_failures=0,
                unexpected_successes=0, successful=True, started_ids=list(ids), success_ids=list(ids))


def observed_fixture():
    """Invented closed counters for transport tests; no native corpus work."""
    c = execution.contract
    rows = []
    for stage in c.STAGES:
        for seed in c.SEEDS:
            for arm in c.ARMS:
                sha = execution.b.digest(dict(seed=seed, arm=arm, invented=True))
                rows.append(dict(index=len(rows), stage=stage, seed=seed, arm=arm,
                    parameters=c.parameter_count(arm), parent_state_sha256=sha,
                    restored_state_sha256=sha, after_state_sha256=sha, parent_model_restores=1,
                    evaluation_forwards=18, core_calls=36))
    return dict(policy=execution.FROZEN_POLICY, model_instances=rows, parent_model_restores=12,
                optimizer_constructions=0, optimizer_updates=0, backward_calls=0, training_forwards=0,
                evaluation_forwards=216, neural_forwards=216, core_calls=432, gemm_native_forwards=0,
                torch_checkpoint_reads=0, torch_checkpoint_writes=0, memory_sessions_executed=0)


def work_fixture():
    return execution.contract.native_work()


def write_science_fixture(root, folder, status="PASS"):
    c, b = execution.contract, execution.b
    science = folder / "science"
    science.mkdir()
    summary = dict(schema="fold-c363-scientific-summary-v1", experiment_id=execution.EXPERIMENT_ID,
                   revision=execution.REVISION, invocation_head=HEAD, specification_sha256=c.specification_sha256(),
                   dataset_binding="4" * 64, parent_binding="5" * 64, status=status, scientific_execution_valid=True,
                   work=work_fixture(), software_fixture=True, test_fixture=False, configuration=c.native_configuration())
    for name, role in execution.science_roles().items():
        path = science / name
        path.parent.mkdir(exist_ok=True)
        if name == "summary.json":
            b.write_new_json(path, summary)
        elif role == "logits":
            # Transport test only: native_counts.targets is patched to two.
            path.write_bytes(bytes(c.native_counts()["targets"] * c.VOCAB * 8))
        else:
            path.write_bytes(b"invented-only\n")
    rows = [b.descriptor(root, science / name, role) for name, role in sorted(execution.science_roles().items())]
    receipt = dict(schema="fold-c363-science-receipt-v1", experiment_id=execution.EXPERIMENT_ID,
                   revision=execution.REVISION, invocation_head=HEAD, specification_sha256=c.specification_sha256(),
                   dataset_binding=summary["dataset_binding"], parent_binding=summary["parent_binding"],
                   summary=summary, summary_sha256=b.digest(summary), files=rows,
                   work=work_fixture(), science_seconds=0.01)
    b.write_new_json(science / "receipt.json", receipt)
    return receipt


@contextmanager
def orchestration_fixture(failure=None, status="PASS"):
    with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
        root = Path(temporary).resolve()
        stack.enter_context(patch.object(execution.contract, "native_counts",
                            return_value=dict(execution.contract.native_counts(), targets=2)))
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
                    receipt = write_science_fixture(root, folder, status)
                    execution.close_worker(folder, "science-worker.json", phase, context_sha,
                        dict(receipt=receipt, receipt_sha256=execution.b.digest(receipt), observed_work=observed_fixture()))
                    if failure == "output":
                        (folder / "science/parents.json").write_bytes(b"tamper")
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


class C363ExecutionTests(unittest.TestCase):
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
        tree = {execution.PARENT_LOG: execution.PARENT_LOG_BLOB,
                execution.PARENT_METADATA: execution.PARENT_METADATA_BLOB}
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / execution.PARENT_LOG
            target.parent.mkdir(parents=True)
            (root / execution.PARENT_METADATA).write_bytes(metadata)
            with patch.object(execution.b, "tree_blobs", return_value=tree):
                for raw in (log, log.replace(b"\n", b"\r\n")):
                    target.write_bytes(raw)
                    result = execution.accepted_parent(root, HEAD)
                    self.assertTrue(result["raw_parent_artifacts_consumed"])
                    self.assertEqual(result["parent_final_models_consumed"], 6)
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
            self.assertLess(events.index(("held", "parents.json")), events.index(("verify", None)))
            self.assertLess(events.index("saved-only-verification"), events.index(("lease-close", "c363-verifier")))
            self.assertLess(events.index(("lease-close", "c363-verifier")), events.index(("held", "independent-verification.json")))
            self.assertEqual(events[-1], ("lease-close", "c363-parent"))
            candidate = execution.b.read_json(folder / "execution-candidate.json")
            self.assertEqual(len(candidate["science_outputs"]), 20)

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

    def test_frozen_scope_counts_exact_restore_forward_and_denies_training(self):
        import torch
        api = execution.model_api()
        seed = execution.contract.SEEDS[0]
        source = api.CausalByteSharedBasis(seed, "dense")
        state = api.state_record(source)
        raw = execution.b.canonical_bytes(state)
        parents = {(s, arm): raw for s in execution.contract.SEEDS for arm in execution.contract.ARMS}
        tokens = torch.tensor([[execution.contract.BOS, 97]], dtype=torch.int64)
        previous_threads = torch.get_num_threads()
        torch.set_num_threads(2)
        try:
            with execution.frozen_scope(parents) as observed:
                owner = api.CausalByteSharedBasis(seed, "dense")
                with self.assertRaisesRegex(ValueError, "restored current"):
                    owner(tokens)
                api.restore_state(owner, state)
                with self.assertRaisesRegex(ValueError, "one exact"):
                    api.restore_state(owner, state)
                with self.assertRaisesRegex(ValueError, "outside one"):
                    owner.load_state_dict(source.state_dict())
                with self.assertRaisesRegex(ValueError, "no-grad"):
                    owner(tokens)
                owner.eval()
                with torch.no_grad():
                    logits, _ = owner(tokens)
                self.assertEqual(tuple(logits.shape), (1, 2, execution.contract.VOCAB))
                self.assertEqual(observed["parent_model_restores"], 1)
                self.assertEqual(observed["neural_forwards"], 1)
                self.assertEqual(observed["core_calls"], 2)
                actions = (lambda: torch.optim.Adam(owner.parameters()),
                           lambda: api.TrainingSession(seed, [], arm="dense"),
                           lambda: torch.autograd.grad(torch.ones(1), torch.ones(1)),
                           lambda: torch.ones(1, requires_grad=True).backward(),
                           lambda: torch.save({}, io.BytesIO()), lambda: torch.load(io.BytesIO()),
                           lambda: owner.cuda(), lambda: api.initialize_seed_owners(seed))
                for action in actions:
                    with self.assertRaisesRegex(ValueError, "frozen scope"):
                        action()
                with self.assertRaisesRegex(ValueError, "fixture"):
                    api.CausalByteSharedBasis(seed, "shared", api.SharedBasisConfig(fixture=True))
            self.assertEqual(observed["model_instances"][0]["after_state_sha256"], execution.b.digest(state))
            with self.assertRaises(ValueError):
                execution.validate_frozen_scope(observed)
        finally:
            torch.set_num_threads(previous_threads)

    def test_frozen_scope_detects_state_mutation_even_without_tensor_version_change(self):
        api = execution.model_api()
        seed = execution.contract.SEEDS[0]
        source = api.CausalByteSharedBasis(seed, "dense")
        state = api.state_record(source)
        parents = {(s, arm): execution.b.canonical_bytes(state)
                   for s in execution.contract.SEEDS for arm in execution.contract.ARMS}
        with self.assertRaisesRegex(ValueError, "state changed"):
            with execution.frozen_scope(parents):
                owner = api.CausalByteSharedBasis(seed, "dense")
                api.restore_state(owner, state)
                owner.decoder.bias.data.add_(0.25)

    def test_closed_work_rejects_restore_owner_route_training_and_gemm_changes(self):
        original = observed_fixture()
        execution.bind_observed_work(original, work_fixture())
        for mutate in (
            lambda r: r["model_instances"][0].update(parent_model_restores=2),
            lambda r: r["model_instances"][0].update(core_calls=0),
            lambda r: r["model_instances"][6].update(stage="PRIMARY"),
            lambda r: r["model_instances"][0].update(after_state_sha256="0" * 64),
            lambda r: r.update(backward_calls=1), lambda r: r.update(gemm_native_forwards=1),
            lambda r: r.update(parent_model_restores=True), lambda r: r["model_instances"].reverse(),
        ):
            changed = copy.deepcopy(original)
            mutate(changed)
            with self.assertRaises(ValueError):
                execution.validate_frozen_scope(changed)
        altered = work_fixture()
        altered["optimizer_updates"] = 1
        with self.assertRaises(ValueError):
            execution.bind_observed_work(original, altered)

    def test_science_receipt_rejects_outside_duplicate_and_extra_payloads(self):
        with tempfile.TemporaryDirectory() as temporary, \
             patch.object(execution.contract, "native_counts", return_value=dict(execution.contract.native_counts(), targets=2)):
            root = Path(temporary).resolve()
            folder = root / "attempt"
            folder.mkdir()
            receipt = write_science_fixture(root, folder)
            self.assertEqual(len(execution.validate_science_receipt(root, folder, HEAD, receipt)), 20)
            for change in (lambda r: r["files"][0].update(path="foreign.bin"),
                           lambda r: r["files"].__setitem__(0, r["files"][1])):
                altered = copy.deepcopy(receipt)
                change(altered)
                with self.assertRaises(ValueError):
                    execution.validate_science_receipt(root, folder, HEAD, altered)
            (folder / "science/extra.bin").write_bytes(b"extra")
            with self.assertRaisesRegex(ValueError, "directory"):
                execution.validate_science_receipt(root, folder, HEAD, receipt)

    def test_scientific_fail_is_valid_and_not_retried(self):
        with orchestration_fixture(status="FAIL") as (root, folder, _events, launched), redirect_stdout(io.StringIO()):
            result = execution.run(root, folder, HEAD)
            self.assertEqual(result["status"], "FAIL")
            self.assertTrue(result["scientific_execution_valid"])
            self.assertEqual(result["training_updates"], 0)
            self.assertEqual(launched.count(("science", None)), 1)
            self.assertTrue((folder / "summary.json").exists())

    def test_direct_inputs_reject_unregistered_parent_or_archive_before_read(self):
        rows = execution.expected_direct_inputs()
        self.assertEqual(len(rows), 3)
        for mutate in (lambda r: r[1].update(sha256="0" * 64),
                       lambda r: r[2].update(path="runs/replacement/receipt.json"),
                       lambda r: r.append(dict(r[0]))):
            changed = copy.deepcopy(rows)
            mutate(changed)
            with patch.object(execution, "registration", return_value=dict(direct_inputs=changed)), \
                 patch.object(execution.b, "verify_direct_inputs") as reader, self.assertRaises(ValueError):
                execution.direct_inputs(REPOSITORY)
            reader.assert_not_called()

    def test_active_guard_requires_reviewed_c363_not_prior_execution(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            ledger = root / "docs/experiment-ledger-and-handoff.md"
            ledger.parent.mkdir()
            text = ("## Formal state\nC363 ACTIVE / NOT YET JUDGED\n"
                    "c363_post_authoring_review = PASS\n"
                    "c363_reviewed_source_head = " + HEAD + "\n")
            with patch.object(execution, "registration"), patch.object(execution.b, "guard_tree"), \
                 patch.object(execution, "preserve_source"), patch.object(execution.b, "review_bridge") as bridge:
                ledger.write_text(text)
                self.assertEqual(execution.active_guard(root, HEAD), HEAD)
                bridge.assert_called_once_with(root, HEAD, HEAD)
                for changed in (text.replace("C363 ACTIVE", "C362 ACTIVE"),
                                text.replace("review = PASS", "review = PENDING"),
                                text + "C362 ACTIVE / NOT YET JUDGED\n"):
                    ledger.write_text(changed)
                    with self.assertRaises(ValueError):
                        execution.active_guard(root, HEAD)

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
                    "pycache_prefix=" + str(Path(temporary) / "unused-bytecode"),
                    "-u", "-c", code], logfile, "invented")
            records = [line for line in console.getvalue().splitlines() if line.startswith("record = ")]
            self.assertEqual(records, ['record = {"value":123}'])
            self.assertIn("c363_heartbeat = ", console.getvalue())
            self.assertEqual(logfile.read_text(), 'record = {"value":123}\n')


if __name__ == "__main__":
    unittest.main()
