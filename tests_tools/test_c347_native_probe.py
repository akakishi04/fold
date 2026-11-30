"""Author-only native-probe fixtures. No FOLD tests, models or science are run."""
from __future__ import annotations

from contextlib import ExitStack
import copy
import ctypes
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

from tools import c347_native_probe as p

HEAD, NONCE = "a" * 40, "b" * 32
ROOT = Path(__file__).resolve().parents[1]


def plan_fixture():
    source = "class C341ScienceTests:\n" + "".join(
        f"    def test_{i:02d}_fixture(self): pass\n" for i in range(1, 33))
    ids = p.target_ids(source)
    groups = [dict(module=f"tests_lm.fixture_{i}", test_ids=[f"tests_lm.fixture_{i}.Tests.test_one"])
              for i in range(245)]
    groups[231] = dict(module=p.MODULE, test_ids=ids)
    for index, count in ((243, 40), (244, 32)):
        groups[index]["test_ids"] = [f"tests_lm.fixture_{index}.Tests.test_{j:02d}" for j in range(count)]
    missing = 6724 - sum(len(g["test_ids"]) for g in groups)
    groups[0]["test_ids"] += [f"tests_lm.fixture_0.Tests.test_extra_{i}" for i in range(missing)]
    full = [t for g in groups for t in g["test_ids"]]
    plan = dict(schema="fold-c347-regression-plan-v1", commit_sha=p.OLD_HEAD,
                manifest_sha256=p.MANIFEST, groups=groups, test_ids_sha256=p.sha(p.blob(full)))
    return source.encode(), plan, full, ids


class WorkerAPI:
    def __init__(self, debugger=(False, True, True)):
        self.debugger_values = iter(debugger)
        self.closed = []
    def open(self, pid): return pid
    def creation_time(self, handle): return 999
    def local_debugger(self): return next(self.debugger_values)
    def close(self, handle): self.closed.append(handle)


class ProbeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "runs").mkdir()
        self.attempt = self.root / "runs" / p.ATTEMPT
        self.attempt.mkdir()
        self.folder = self.root / "runs" / ("c347-native-probe-" + "c" * 32)
        self.folder.mkdir()
        (self.root / "tests_lm").mkdir()
        self.source, self.plan, self.full, self.ids = plan_fixture()
        self.original = p.blob(self.plan)
        (self.attempt / "regression-plan.json").write_bytes(self.original)
        (self.root / "tests_lm/test_v05_c341_saved_length_gate_localization.py").write_bytes(self.source)
        self.stack = self.enterContext(ExitStack())
        self.stack.enter_context(patch.object(p, "PLAN_SHA", p.sha(self.original)))
        self.stack.enter_context(patch.object(p, "FULL_IDS_SHA", p.sha(p.blob(self.full))))
        self.stack.enter_context(patch.object(p, "PARENT_IDS_SHA", p.sha(p.blob(self.full[:-72]))))

    def ready(self):
        return dict(nonce=NONCE, head=HEAD, pid=200, parent_pid=100,
                    creation_time_100ns=999, initial_debugger_present=False)

    def test_plan_rebind_preserves_every_other_field_and_original_bytes(self):
        before = copy.deepcopy(self.plan)
        derived, ids = p.prepare_plan(self.original, HEAD, self.source)
        self.assertEqual(ids, self.ids)
        derived["commit_sha"] = p.OLD_HEAD
        self.assertEqual(derived, before)
        self.assertEqual(self.original, p.blob(before))

    def test_original_plan_tamper_wrong_manifest_and_reordered_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "SHA256"):
            p.prepare_plan(self.original + b" ", HEAD, self.source)
        for mutate in (
            lambda x: x.update(manifest_sha256="0" * 64),
            lambda x: x["groups"][231]["test_ids"].reverse(),
            lambda x: x.update(commit_sha="0" * 40),
            lambda x: x["groups"][0]["test_ids"].append(x["groups"][0]["test_ids"][0]),
        ):
            altered = copy.deepcopy(self.plan)
            mutate(altered)
            raw = p.blob(altered)
            with patch.object(p, "PLAN_SHA", p.sha(raw)), self.assertRaises(ValueError):
                p.prepare_plan(raw, HEAD, self.source)

    def test_duplicate_json_nonfinite_and_resealed_wrong_target_ids_are_rejected(self):
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":Infinity}'):
            with self.assertRaises(ValueError): p.strict_json(raw)
        altered = copy.deepcopy(self.plan)
        altered["groups"][231]["test_ids"][0] += "_wrong"
        full = [t for g in altered["groups"] for t in g["test_ids"]]
        altered["test_ids_sha256"] = p.sha(p.blob(full))
        raw = p.blob(altered)
        with patch.object(p, "PLAN_SHA", p.sha(raw)), patch.object(p, "FULL_IDS_SHA", altered["test_ids_sha256"]), \
                patch.object(p, "PARENT_IDS_SHA", p.sha(p.blob(full[:-72]))), self.assertRaisesRegex(ValueError, "exact32"):
            p.prepare_plan(raw, HEAD, self.source)

    def test_actual_accepted_source_has32_ids_without_import(self):
        source = (ROOT / "tests_lm/test_v05_c341_saved_length_gate_localization.py").read_bytes()
        self.assertEqual(p.source_blob(source.replace(b"\r\n", b"\n")),
                         p.SOURCE_PINS["tests_lm/test_v05_c341_saved_length_gate_localization.py"])
        actual = p.target_ids(source)
        self.assertEqual(len(actual), 32)
        self.assertEqual(actual[27], p.MODULE + ".C341ScienceTests.test_28_reporting_emits_every_failure_in_both_arms")

    def test_guard_checks_expected_head_dirty_tree_and_new_operational_bytes(self):
        (self.root / "docs").mkdir()
        (self.root / "docs/experiment-ledger-and-handoff.md").write_text(
            "## Formal state\nC347 ACTIVE / NOT YET JUDGED\n## Next\n", encoding="utf-8")
        all_paths = [*p.SOURCE_PINS, *p.OPERATIONAL_SOURCES]
        contents = {}
        for name in all_paths:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            data = ("# Fixture " + name + "\n").encode()
            path.write_bytes(data)
            contents[name] = p.source_blob(data)
        def git(root, *args):
            if args == ("branch", "--show-current"): return "feat/sft-target-loss"
            if args == ("rev-parse", "HEAD"): return HEAD
            if args[0] == "status": return ""
            return contents[args[1].split(":", 1)[1]]
        with patch.object(p, "SOURCE_PINS", {name: contents[name] for name in p.SOURCE_PINS}), \
                patch.object(p, "git", side_effect=git):
            recorded = p.guard(self.root, HEAD)
            self.assertEqual(set(recorded), set(all_paths))
            with self.assertRaisesRegex(ValueError, "stale"):
                p.guard(self.root, "d" * 40)
            changed = self.root / p.OPERATIONAL_SOURCES[0]
            changed.write_bytes(changed.read_bytes() + b"# changed\n")
            with self.assertRaisesRegex(ValueError, "source bytes"):
                p.guard(self.root, HEAD)
        with patch.object(p, "git", side_effect=lambda root, *args: "dirty" if args[0] == "status" else git(root, *args)), \
                self.assertRaisesRegex(ValueError, "dirty"):
            p.guard(self.root, HEAD)

    def test_exact_directories_reject_other_attempt_link_and_traversal(self):
        self.assertEqual(p.directory(self.root, self.attempt, p.ATTEMPT), self.attempt)
        for value in (self.root, self.root / "runs" / "..", self.folder):
            with self.assertRaises(ValueError): p.directory(self.root, value, p.ATTEMPT)
        link = self.root / "runs" / ("c347-native-probe-" + "d" * 32)
        link.symlink_to(self.folder, target_is_directory=True)
        with self.assertRaises(ValueError): p.directory(self.root, link, r"c347-native-probe-[0-9a-f]{32}")

    def test_ready_binds_nonce_parent_creation_time_and_real_image(self):
        ready = self.ready()
        self.assertEqual(p.validate_ready(ready, NONCE, HEAD, 100, 999, "/python", "/python", 100), "redirected-child")
        self.assertEqual(p.validate_ready(ready, NONCE, HEAD, 200, 999, "/python", "/python", 100), "direct")
        for kwargs in ({"nonce": "c" * 32}, {"head": "b" * 40}, {"launcher_pid": 9},
                       {"creation_time": 998}, {"image": "/other"}, {"native_parent_pid": 101}):
            args = dict(nonce=NONCE, head=HEAD, launcher_pid=100, creation_time=999,
                        image="/python", base_executable="/python", native_parent_pid=100)
            args.update(kwargs)
            with self.assertRaises(ValueError): p.validate_ready(ready, **args)
        for key, value in (("pid", True), ("pid", 0), ("parent_pid", 200), ("initial_debugger_present", True)):
            altered = dict(ready, **{key: value})
            with self.assertRaises(ValueError): p.ready_locator(altered, NONCE, HEAD, 100)

    def test_go_requires_attached_debugger_and_exact_identity(self):
        ready = self.ready()
        go = {k: ready[k] for k in ("nonce", "head", "pid", "creation_time_100ns")}
        p.validate_go(go, ready, True)
        with self.assertRaises(ValueError): p.validate_go(go, ready, False)
        for key in go:
            changed = dict(go, **{key: "different"})
            with self.assertRaises(ValueError): p.validate_go(changed, ready, True)

    def test_partial_handshake_snapshot_is_pending_but_duplicate_keys_are_fatal(self):
        path = self.folder / "ready.json"
        path.write_text("{}", encoding="utf-8")
        for reason in ("input changed before read", "input changed during read"):
            with patch.object(p, "read_bytes", side_effect=ValueError(reason)):
                self.assertIsNone(p.poll_json(path))
        with patch.object(p, "read_bytes", return_value=b'{"incomplete":'):
            self.assertIsNone(p.poll_json(path))
        with patch.object(p, "read_bytes", return_value=b'{"x":1,"x":2}'), self.assertRaises(ValueError):
            p.poll_json(path)
        with patch.object(p, "read_bytes", side_effect=ValueError("unsafe input file")), self.assertRaises(ValueError):
            p.poll_json(path)

    def test_launcher_handle_is_duplicated_without_reopening_pid(self):
        api = p.WinProcessAPI.__new__(p.WinProcessAPI)
        calls, closed = [], []
        def duplicate(owner, source, target, result, access, inherit, options):
            calls.append((owner, source, target, access, inherit, options))
            result._obj.value = 456
            return True
        api.c = ctypes
        api.w = SimpleNamespace(HANDLE=ctypes.c_void_p)
        api.k = SimpleNamespace(GetCurrentProcess=lambda: 999, DuplicateHandle=duplicate, GetProcessId=lambda h: 500)
        api.checked = lambda value, label: value
        api.close = closed.append
        process = SimpleNamespace(pid=500, _handle=876)
        self.assertEqual(api.adopt_launcher(process), 456)
        self.assertEqual(calls, [(999, 876, 999, 0, False, 2)])
        api.k.GetProcessId = lambda h: 501
        with self.assertRaises(ValueError): api.adopt_launcher(process)
        self.assertEqual(closed, [456])

    def native_api_fixture(self, waits, terminated=False, winerror=5):
        api = p.WinProcessAPI.__new__(p.WinProcessAPI)
        api.c = SimpleNamespace(byref=ctypes.byref, get_last_error=lambda: winerror)
        api.w = SimpleNamespace(DWORD=ctypes.c_uint32)
        def get_exit(handle, result):
            result._obj.value = 0
            return True
        api.k = SimpleNamespace(WaitForSingleObject=Mock(side_effect=waits),
                                TerminateProcess=Mock(return_value=terminated),
                                GetExitCodeProcess=Mock(side_effect=get_exit))
        return api

    def test_raw_exit_query_does_not_wait_for_process_handle_signal(self):
        api = self.native_api_fixture([258])
        self.assertIsNone(api.exit_code(41))
        api.k.GetExitCodeProcess.assert_not_called()
        self.assertEqual(api.raw_exit_code(41), 0)
        api.k.GetExitCodeProcess.assert_called_once()
        self.assertEqual(api.k.WaitForSingleObject.call_count, 1)

    def test_terminate_error5_requires_same_handle_signaled_within_bound(self):
        api = self.native_api_fixture([258, 0])
        result = api.terminate(41)
        self.assertEqual(result["status"], "EXIT_RACE_CONFIRMED")
        self.assertTrue(result["handle_signaled"])
        self.assertFalse(result["termination_succeeded"])
        self.assertEqual([c.args for c in api.k.WaitForSingleObject.call_args_list], [(41, 0), (41, 5000)])
        api.k.TerminateProcess.assert_called_once_with(41, p.STOP_CODE)

    def test_terminate_access_denied_for_still_live_handle_remains_error(self):
        api = self.native_api_fixture([258, 258])
        with self.assertRaises(OSError) as failure:
            api.terminate(41)
        self.assertEqual(failure.exception.errno, 5)
        api = self.native_api_fixture([258], winerror=6)
        with self.assertRaises(OSError) as failure:
            api.terminate(41)
        self.assertEqual(failure.exception.errno, 6)
        self.assertEqual(api.k.WaitForSingleObject.call_count, 1)

    def test_terminate_records_forced_request_and_unconfirmed_termination(self):
        api = self.native_api_fixture([258, 258], terminated=True)
        result = api.terminate(41)
        self.assertTrue(result["termination_succeeded"])
        self.assertFalse(result["handle_signaled"])
        api.k.WaitForSingleObject.assert_called_with(41, 10000)
        api = self.native_api_fixture([0])
        result = api.terminate(41)
        self.assertFalse(result["termination_attempted"])
        api.k.TerminateProcess.assert_not_called()

    def worker_setup(self, go=True):
        p.save_new(self.folder / "probe-start.json", dict(nonce=NONCE, probe_head=HEAD))
        plan_sha = p.save_new(self.folder / "regression-plan.json", dict(self.plan, commit_sha=HEAD))
        if go:
            import os
            p.save_new(self.folder / "worker-go.json", dict(nonce=NONCE, head=HEAD, pid=os.getpid(), creation_time_100ns=999))
        self.stack.enter_context(patch.object(p, "guard", return_value={}))
        self.stack.enter_context(patch.object(p, "runtime_identity", return_value={}))
        self.stack.enter_context(patch.object(sys, "argv", list(sys.argv)))
        self.stack.enter_context(patch.object(sys, "path", list(sys.path)))
        return plan_sha

    def test_worker_calls_original_module_path_once_only_after_go(self):
        digest = self.worker_setup()
        api = WorkerAPI()
        calls = []
        def invoke(path, **kwargs):
            calls.append((path, kwargs, list(sys.argv)))
            self.assertTrue((self.folder / "module-invocation.json").exists())
        p.worker(self.root, self.folder, HEAD, NONCE, digest, api_factory=lambda: api, invoke=invoke)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], str(self.root / "tools/c347_execution.py"))
        self.assertEqual(calls[0][1], {"run_name": "__main__"})
        self.assertEqual(calls[0][2][calls[0][2].index("--mode") + 1], "module")
        self.assertEqual(calls[0][2][calls[0][2].index("--module-index") + 1], "231")
        self.assertEqual(len(api.closed), 1)

    def test_worker_never_invokes_before_attach_or_without_go(self):
        digest = self.worker_setup()
        api, invoke = WorkerAPI((False, False)), Mock()
        with self.assertRaisesRegex(ValueError, "attached"):
            p.worker(self.root, self.folder, HEAD, NONCE, digest, api_factory=lambda: api, invoke=invoke)
        invoke.assert_not_called()
        self.assertFalse((self.folder / "module-invocation.json").exists())
        (self.folder / "worker-ready.json").unlink()
        (self.folder / "worker-go.json").unlink()
        with patch.object(p, "READY_SECONDS", 0), patch.object(p, "ATTACH_SECONDS", 0), \
                self.assertRaisesRegex(ValueError, "timeout"):
            p.worker(self.root, self.folder, HEAD, NONCE, digest, api_factory=WorkerAPI, invoke=invoke)
        invoke.assert_not_called()

    def test_procdump_command_uses_actual_pid_second_chance_and_one_dump(self):
        args = p.proc_command(Path("/probe/bin/procdump64.exe"), 200, Path("/probe/dumps"))
        self.assertEqual(args, ["/probe/bin/procdump64.exe", "-accepteula", "-mm", "-e", "-n", "1", "200", "/probe/dumps"])
        with self.assertRaises(ValueError): p.proc_command("p", True, "out")

    def test_receipt_requires_every_id_process_head_and_allzero_failures(self):
        ready = self.ready()
        value = dict(schema="fold-c330-r1-module-v2", commit_sha=HEAD, plan_sha256="f" * 64,
                     index=231, module=p.MODULE, pid=ready["pid"], parent_pid=ready["parent_pid"],
                     result=dict(tests=32, failures=0, errors=0, skipped=0, expected_failures=0,
                                 unexpected_successes=0, successful=True, started_ids=self.ids, success_ids=self.ids))
        path = self.folder / "receipt.json"
        path.write_bytes(p.blob(value))
        self.assertTrue(p.receipt_check(path, self.ids, HEAD, "f" * 64, ready)["complete"])
        for mutate in (lambda x: x["result"]["success_ids"].pop(),
                       lambda x: x["result"].update(skipped=1),
                       lambda x: x["result"].update(tests=True),
                       lambda x: x.update(pid=100),
                       lambda x: x.update(commit_sha="b" * 40)):
            bad = copy.deepcopy(value)
            mutate(bad)
            path.write_bytes(p.blob(bad))
            self.assertFalse(p.receipt_check(path, self.ids, HEAD, "f" * 64, ready)["complete"])

    def test_classification_never_promotes_monitor_exit_or_partial_dump_to_success(self):
        receipt = {"complete": True}
        good = dict(status="OK", pid_binding="MATCH", exception={"code": p.AV})
        self.assertEqual(p.classify(0, receipt, [], None, True, True), "NON_REPRODUCED")
        self.assertEqual(p.classify(p.AV, {}, [good], None, True, True), "NATIVE_CRASH_CAPTURED")
        self.assertEqual(p.classify(p.AV, {}, [dict(good, status="PARTIAL")], None, True, True), "NATIVE_CRASH_CAPTURED")
        for code, rec, dumps, invoked, covered in (
            (0, {}, [], True, True), (None, receipt, [], True, True),
            (0, receipt, [], False, True), (0, receipt, [], True, False),
            (p.AV, {}, [dict(good, status="PARTIAL", pid_binding="MISSING")], True, True),
            (p.AV, {}, [dict(good, pid_binding="MISMATCH")], True, True),
            (p.AV, {}, [good, good], True, True),
        ):
            self.assertEqual(p.classify(code, rec, dumps, None, invoked, covered), "UNRESOLVED")
        self.assertEqual(p.classify(None, {}, [], "attach timeout", False, False), "TIMEOUT")

    def test_module_markers_separate_missing_from_conflicting_identity(self):
        ready = self.ready()
        marker = dict(index=231, module=p.MODULE, tests=32, pid=200, parent_pid=100)
        def record(markers):
            return dict(status="OK", text="".join(name + " = " + p.blob(value).decode()
                        for name, value in markers))
        self.assertEqual(p.module_markers(record([]), ready)["status"], "INCOMPLETE")
        self.assertEqual(p.module_markers(record([("regression_module_begin", marker)]), ready)["status"], "INCOMPLETE")
        for rows in ([("regression_module_begin", dict(marker, pid=201))],
                     [("regression_module_begin", marker), ("regression_module_begin", marker)]):
            self.assertEqual(p.module_markers(record(rows), ready)["status"], "INVALID")

    def test_cleanup_is_bounded_to_owned_handles_and_graceful_pid_cancel(self):
        api = Mock()
        api.wait_signaled.return_value = False
        api.terminate.return_value = dict(termination_attempted=True, termination_succeeded=True,
                                         handle_signaled=True, status="FORCED_TERMINATION")
        monitor = Mock()
        monitor.pid = 300
        monitor.poll.return_value = None
        monitor.wait.side_effect = [subprocess.TimeoutExpired("owned", 5), subprocess.TimeoutExpired("owned", 5), 0]
        with patch.object(p.subprocess, "run", return_value=Mock(returncode=0)) as cancel:
            notes = p.cleanup(api, [11, 22], monitor, "procdump64.exe", 200, 11, 100)
        self.assertEqual(cancel.call_args.args[0], ["procdump64.exe", "-cancel", "200"])
        self.assertEqual(cancel.call_args.kwargs["timeout"], 5)
        self.assertEqual([c.args[0] for c in api.terminate.call_args_list], [11, 22])
        monitor.kill.assert_called_once()
        cancelled = [item for item in notes if item["action"] == "cancel_owned_monitor"]
        self.assertEqual(cancelled[0]["runtime_pid"], 200)
        forced = [item for item in notes if item["action"] == "terminate_owned_handle"]
        self.assertEqual([(item["role"], item["pid"]) for item in forced], [("runtime", 200), ("launcher", 100)])
        self.assertTrue(all(item["controller_intervention"] for item in forced))

    def controller_fixture(self, mode="normal"):
        outer = self
        processes, handles = {}, {}
        class Clock:
            now = 0.0
            def monotonic(self): return self.now
            def sleep(self, seconds): self.now += seconds
        clock = Clock()
        class Proc:
            def __init__(self, pid):
                self.pid, self.returncode = pid, None
                self.killed = False
            def poll(self):
                api.update()
                return self.returncode
            def wait(self, timeout):
                deadline = clock.now + timeout
                while self.poll() is None:
                    if clock.now + 1e-9 >= deadline:
                        raise subprocess.TimeoutExpired("fixture process", timeout)
                    clock.now = min(deadline, clock.now + .05)
                return self.returncode
            def kill(self):
                self.killed, self.returncode = True, 1
        class API:
            def __init__(self):
                self.debugged = False
                self.terminated = []
                self.closed = []
                self.started_at = None
                self.runtime_exit = None
                self.runtime_exit_at = None
                self.raw_queries = []
                self.monitor_cancelled = False
                self.clock, self.processes = clock, processes
            def update(self):
                if self.started_at is None and (outer.folder / "worker-go.json").exists():
                    self.started_at = clock.now
                    go = p.strict_json((outer.folder / "worker-go.json").read_bytes())
                    p.save_new(outer.folder / "module-invocation.json", dict(**go, invocations=1, module=p.MODULE, tests=32))
                    plan_sha = p.sha((outer.folder / "regression-plan.json").read_bytes())
                    native_crash = mode in ("crash", "dump_tail", "dump_tail_wrong_exit")
                    if not native_crash:
                        p.save_new(outer.folder / "module-231.json", dict(schema="fold-c330-r1-module-v2", commit_sha=HEAD,
                            plan_sha256=plan_sha, index=231, module=p.MODULE, pid=200, parent_pid=100,
                            result=dict(tests=32, failures=0, errors=0, skipped=0, expected_failures=0,
                                        unexpected_successes=0, successful=True, started_ids=outer.ids, success_ids=outer.ids)))
                    else:
                        (outer.folder / "dumps/fixture.dmp").write_bytes(b"parser fixture injected separately")
                    marker = dict(index=231, module=p.MODULE, tests=32, pid=200, parent_pid=100)
                    with (outer.folder / "worker.log").open("ab") as stream:
                        names = ("regression_module_begin",) if native_crash else ("regression_module_begin", "regression_module_complete")
                        for name in names:
                            stream.write(name.encode() + b" = " + p.blob(marker))
                delays = {"normal": .05, "teardown_race": .3, "terminal_nonzero": .3,
                          "terminal_conflict": .3, "crash": .05, "dump_tail": .3,
                          "dump_tail_wrong_exit": .3, "post_cleanup_exit": .3,
                          "monitor_nonzero": .05, "redirector_conflict": .05}
                if self.started_at is not None and mode in delays and self.runtime_exit is None:
                    when = self.started_at + delays[mode]
                    if clock.now + 1e-9 >= when:
                        self.runtime_exit_at = when
                        self.runtime_exit = (p.AV if mode in ("crash", "dump_tail") else
                                             (1 if mode in ("terminal_nonzero", "terminal_conflict") else 0))
                if self.runtime_exit is not None:
                    if 100 in processes and processes[100].returncode is None and clock.now + 1e-9 >= self.runtime_exit_at + .05:
                        processes[100].returncode = 7 if mode == "redirector_conflict" else self.runtime_exit
                    if 300 in processes and processes[300].returncode is None and clock.now + 1e-9 >= self.runtime_exit_at + .1:
                        processes[300].returncode = 7 if mode == "monitor_nonzero" else 0
            def open(self, pid):
                handle = len(handles) + 1
                handles[handle] = pid
                return handle
            def adopt_launcher(self, process): return self.open(process.pid)
            def close(self, handle): self.closed.append(handle)
            def creation_time(self, handle): return 999
            def image(self, handle): return "/python"
            def parent_pid(self, pid): return 100
            def debugger(self, handle):
                self.update()
                if self.started_at is not None and clock.now + 1e-9 >= self.started_at + .05 and mode in (
                        "teardown_race", "terminal_nonzero", "terminal_conflict", "terminal_stall", "terminal_reverts",
                        "live_detach", "dump_tail", "dump_tail_wrong_exit", "post_cleanup_exit", "terminal_reattach_stall"):
                    return mode == "terminal_reattach_stall" and clock.now >= self.started_at + .15
                return self.debugged
            def alive(self, handle):
                self.update()
                pid = handles[handle]
                return self.runtime_exit is None if pid == 200 else processes[pid].returncode is None
            def raw_exit_code(self, handle):
                self.update()
                self.raw_queries.append(clock.now)
                pid = handles[handle]
                if pid != 200:
                    return p.STILL_ACTIVE if processes[pid].returncode is None else processes[pid].returncode
                if self.runtime_exit is not None:
                    return self.runtime_exit
                if self.started_at is not None and clock.now + 1e-9 >= self.started_at + .05:
                    if mode == "terminal_nonzero": return 1
                    if mode in ("teardown_race", "terminal_conflict", "terminal_stall", "terminal_reattach_stall"): return 0
                    if mode == "terminal_reverts" and clock.now < self.started_at + .1: return 0
                return p.STILL_ACTIVE
            def exit_code(self, handle):
                return None if self.alive(handle) else self.raw_exit_code(handle)
            def wait_signaled(self, handle, seconds):
                deadline = clock.now + seconds
                while self.alive(handle):
                    if clock.now + 1e-9 >= deadline:
                        return False
                    clock.now = min(deadline, clock.now + .05)
                return True
            def terminate(self, handle):
                if not self.alive(handle):
                    return dict(termination_attempted=False, termination_succeeded=False,
                                handle_signaled=True, status="ALREADY_EXITED")
                pid = handles[handle]
                self.terminated.append(pid)
                if pid == 200:
                    self.runtime_exit, self.runtime_exit_at = p.STOP_CODE, clock.now
                else:
                    processes[pid].returncode = p.STOP_CODE
                return dict(termination_attempted=True, termination_succeeded=True,
                            handle_signaled=True, status="FORCED_TERMINATION")
        api = API()
        def popen(args, **kwargs):
            if "--worker" in args:
                proc = Proc(100)
                processes[100] = proc
                nonce = args[args.index("--nonce") + 1]
                p.save_new(outer.folder / "worker-ready.json", dict(nonce=nonce, head=HEAD, pid=200,
                    parent_pid=100, creation_time_100ns=999, initial_debugger_present=False))
                return proc
            proc = Proc(300)
            processes[300] = proc
            if mode == "attach_failure":
                proc.returncode = 1
            else:
                api.debugged = True
            return proc
        def cancel(*args, **kwargs):
            api.monitor_cancelled = True
            processes[300].returncode = 0
            return SimpleNamespace(returncode=0)
        api.guard_mock = self.stack.enter_context(patch.object(p, "guard", return_value={}))
        self.stack.enter_context(patch.object(p, "runtime_identity", return_value={"fixture": True}))
        self.stack.enter_context(patch.object(p, "tool_identity", return_value={"fixture": True}))
        self.stack.enter_context(patch.object(p, "WinProcessAPI", return_value=api))
        self.stack.enter_context(patch.object(p.subprocess, "Popen", side_effect=popen))
        self.stack.enter_context(patch.object(p.subprocess, "run", side_effect=cancel))
        self.stack.enter_context(patch.object(p.time, "monotonic", side_effect=clock.monotonic))
        self.stack.enter_context(patch.object(p.time, "sleep", side_effect=clock.sleep))
        self.stack.enter_context(patch.object(sys, "_base_executable", "/python"))
        self.stack.enter_context(patch("sys.stdout", io.StringIO()))
        return api

    def test_controller_end_to_end_fixture_preserves_attempt_and_one_shot_receipt(self):
        before = (self.attempt / "regression-plan.json").read_bytes()
        self.controller_fixture()
        path, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "NON_REPRODUCED")
        self.assertEqual(report["module_child_invocations"], 1)
        self.assertEqual(report["probe_revision"], "C347-NATIVE-PROBE-R2")
        self.assertEqual(p.strict_json((self.folder / "probe-start.json").read_bytes())["probe_revision"],
                         report["probe_revision"])
        self.assertFalse(report["native_diagnosis_complete"])
        self.assertFalse(report["scientific_experiment_executed"])
        self.assertFalse(report["publication_attempted"])
        self.assertEqual(p.strict_json(path.read_bytes()), report)
        self.assertEqual((self.attempt / "regression-plan.json").read_bytes(), before)
        self.assertEqual((self.folder / "original-plan.json").read_bytes(), before)
        with self.assertRaisesRegex(ValueError, "do not reuse"):
            p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")

    def test_controller_attach_failure_reports_without_go_or_module_start(self):
        api = self.controller_fixture("attach_failure")
        path, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertTrue(path.exists())
        self.assertEqual(report["status"], "PREFLIGHT_FAILED")
        self.assertEqual(report["module_child_invocations"], 0)
        self.assertFalse((self.folder / "worker-go.json").exists())
        self.assertEqual(set(api.terminated), {200})
        self.assertFalse(api.processes[100].killed)
        self.assertEqual(report["redirector_exit"], p.STOP_CODE)

    def test_controller_timeout_preserves_report_and_cleans_only_owned_processes(self):
        api = self.controller_fixture("timeout")
        with patch.object(p, "MODULE_SECONDS", 0):
            path, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertTrue(path.exists())
        self.assertEqual(report["status"], "TIMEOUT")
        self.assertEqual(set(api.terminated), {200})
        self.assertFalse(api.processes[100].killed)
        self.assertFalse(report["native_diagnosis_complete"])

    def test_normal_worker_exit_race_is_not_a_false_coverage_failure(self):
        api = self.controller_fixture("teardown_race")
        _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "NON_REPRODUCED")
        self.assertTrue(report["module_markers"]["complete"])
        self.assertEqual(report["worker_terminal_observation"]["decimal"], 0)
        self.assertFalse(report["worker_terminal_observation"]["handle_signaled"])
        self.assertTrue(report["worker_terminal_observation"]["observed_after_monitoring_loss"])
        self.assertEqual(report["monitoring_loss_observation"], dict(
            decimal=0, hexadecimal="0x00000000", pid=200, handle_signaled=False,
            observation_phase="first_monitoring_loss", source="GetExitCodeProcess"))
        self.assertEqual(report["worker_exit"]["decimal"], 0)
        self.assertFalse(report["controller_intervention"])
        self.assertEqual(api.terminated, [])
        self.assertGreaterEqual(len([t for t in api.raw_queries if t < .3]), 4)
        self.assertEqual(report["redirector_exit"], 0)
        self.assertEqual(report["monitor_exit"], 0)

    def test_live_debugger_loss_still_fails_with_complete_test_receipt(self):
        api = self.controller_fixture("live_detach")
        _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertIn("debugger coverage lost", report["error"])
        self.assertTrue(report["module_receipt"]["complete"])
        self.assertFalse(report["debugger_coverage_complete"])
        self.assertNotIn("worker_terminal_observation", report)
        self.assertEqual(report["monitoring_loss_observation"], dict(
            decimal=p.STILL_ACTIVE, hexadecimal="0x00000103", pid=200, handle_signaled=False,
            observation_phase="first_monitoring_loss", source="GetExitCodeProcess"))
        self.assertEqual(report["worker_exit"]["decimal"], p.STOP_CODE)
        self.assertEqual(report["worker_exit"]["observation_phase"], "after_cleanup")
        self.assertTrue(report["worker_exit"]["after_controller_intervention"])
        self.assertEqual(report["redirector_exit"], p.STOP_CODE)
        self.assertFalse(api.processes[100].killed)
        before = [row for row in report["worker_exit_observations"] if row["observation_phase"] == "before_cleanup"]
        self.assertFalse(before[0]["handle_signaled"])
        forced = [row for row in report["cleanup"] if row.get("termination_succeeded")]
        self.assertEqual([(row["role"], row["pid"]) for row in forced], [("runtime", 200)])

    def test_terminal_nonzero_exit_is_preserved_without_success_promotion(self):
        self.controller_fixture("terminal_nonzero")
        _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertEqual(report["worker_terminal_observation"]["decimal"], 1)
        self.assertEqual(report["worker_exit"]["decimal"], 1)
        self.assertEqual(report["redirector_exit"], 1)
        self.assertFalse(report["controller_intervention"])

    def test_terminal_status_must_match_later_signaled_handle_exit(self):
        self.controller_fixture("terminal_conflict")
        _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertIn("disagrees", report["error"])
        self.assertEqual(report["worker_terminal_observation"]["decimal"], 0)
        self.assertEqual(report["worker_exit_after_cleanup"]["decimal"], 1)
        self.assertFalse(report["debugger_coverage_complete"])

    def test_terminal_status_cannot_return_to_still_active(self):
        self.controller_fixture("terminal_reverts")
        _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertIn("terminal worker exit changed", report["error"])
        self.assertFalse(report["debugger_coverage_complete"])

    def test_terminal_shutdown_bound_survives_debugger_reattachment(self):
        api = self.controller_fixture("terminal_reattach_stall")
        _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "TIMEOUT")
        self.assertIn("terminal shutdown timeout", report["error"])
        self.assertLess(api.clock.now, 20)
        self.assertFalse(report["debugger_coverage_complete"])
        self.assertTrue(report["controller_intervention"])

    def test_monitor_nonzero_exit_prevents_complete_probe_classification(self):
        self.controller_fixture("monitor_nonzero")
        _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertEqual(report["monitor_exit"], 7)
        self.assertIn("ProcDump exit", report["error"])

    def test_redirector_exit_contradiction_prevents_complete_probe_classification(self):
        self.controller_fixture("redirector_conflict")
        _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertEqual(report["worker_exit"]["decimal"], 0)
        self.assertEqual(report["redirector_exit"], 7)
        self.assertIn("redirector exit contradicts", report["error"])

    def test_exit_after_cleanup_wait_is_recorded_without_reclassifying_detach(self):
        api = self.controller_fixture("post_cleanup_exit")
        _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertIn("debugger coverage lost", report["error"])
        self.assertEqual(report["worker_exit"]["decimal"], 0)
        self.assertEqual(report["worker_exit"]["observation_phase"], "after_cleanup")
        self.assertFalse(report["worker_exit"]["after_controller_intervention"])
        self.assertFalse(report["controller_intervention"])
        self.assertEqual(api.terminated, [])

    def test_native_capture_fixture_requires_dump_pid_and_exception_binding(self):
        self.controller_fixture("crash")
        parsed = dict(status="PARTIAL", pid_binding="MATCH", exception={"code": p.AV},
                      fault_module_status="UNKNOWN", native_stack_unwound=False)
        with patch("tools.c347_native_dump.parse_minidump", return_value=parsed) as parse:
            _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "NATIVE_CRASH_CAPTURED")
        self.assertEqual(report["worker_exit"]["hexadecimal"], "0xC0000005")
        self.assertEqual(parse.call_args.kwargs, {"expected_pid": 200})
        self.assertEqual(report["module_markers"]["status"], "INCOMPLETE")
        self.assertEqual(report["module_receipt"]["status"], "MISSING")
        self.assertFalse(report["native_diagnosis_complete"])

    def test_dump_tail_requires_matching_av_exit_and_pid_bound_dump(self):
        self.controller_fixture("dump_tail_wrong_exit")
        parsed = dict(status="OK", pid_binding="MATCH", exception={"code": p.AV})
        with patch("tools.c347_native_dump.parse_minidump", return_value=parsed):
            _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertTrue(report["dump_tail_used"])
        self.assertFalse(report["debugger_coverage_complete"])
        self.assertEqual(report["worker_exit"]["decimal"], 0)
        self.assertIn("lacks matching native AV", report["error"])

    def test_captured_dump_tail_preserves_av_and_natural_redirector_exit(self):
        api = self.controller_fixture("dump_tail")
        parsed = dict(status="PARTIAL", pid_binding="MATCH", exception={"code": p.AV})
        with patch("tools.c347_native_dump.parse_minidump", return_value=parsed):
            _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "NATIVE_CRASH_CAPTURED")
        self.assertTrue(report["dump_tail_used"])
        self.assertTrue(report["debugger_coverage_complete"])
        self.assertEqual(report["worker_exit"]["decimal"], p.AV)
        self.assertEqual(report["redirector_exit"], p.AV)
        self.assertFalse(report["controller_intervention"])
        self.assertEqual(api.terminated, [])

    def test_cleanup_failure_cannot_lose_report_or_claim_complete(self):
        api = self.controller_fixture("live_detach")
        api.terminate = Mock(side_effect=OSError("fixture cleanup denied"))
        path, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertTrue(path.exists())
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertTrue(report["finalization_errors"])
        self.assertFalse(report["native_diagnosis_complete"])

    def test_source_and_original_plan_guards_run_even_after_controller_error(self):
        api = self.controller_fixture("live_detach")
        api.guard_mock.side_effect = [{}, ValueError("source changed")]
        cleanup = p.cleanup
        def changed_plan(*args, **kwargs):
            result = cleanup(*args, **kwargs)
            (self.attempt / "regression-plan.json").write_bytes(self.original + b" ")
            return result
        with patch.object(p, "cleanup", side_effect=changed_plan):
            _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertIn("debugger coverage lost", report["error"])
        self.assertEqual(report["source_preservation"]["status"], "INVALID")
        self.assertEqual(report["original_plan_preservation"]["status"], "INVALID")
        self.assertEqual(api.guard_mock.call_count, 2)
        actions = {row["action"] for row in report["finalization_errors"]}
        self.assertTrue({"final_source_guard", "final_original_plan_guard"} <= actions)

    def test_final_source_guard_failure_blocks_otherwise_complete_probe(self):
        api = self.controller_fixture()
        api.guard_mock.side_effect = [{}, ValueError("source changed")]
        _, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertTrue(report["module_receipt"]["complete"])
        self.assertEqual(report["worker_exit"]["decimal"], 0)
        self.assertEqual(report["source_preservation"]["status"], "INVALID")
        self.assertTrue(report["finalization_errors"])

    def test_exit_query_failure_still_serializes_existing_evidence(self):
        api = self.controller_fixture()
        api.exit_code = Mock(side_effect=OSError("fixture exit query failure"))
        path, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        self.assertTrue(path.exists())
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertTrue(report["module_receipt"]["complete"])
        self.assertIn("fixture exit query failure", report["error"])

    def test_prerequisite_failure_still_writes_report_without_subprocess(self):
        with patch.object(p, "guard", return_value={}), patch.object(p, "runtime_identity", side_effect=ValueError("wrong runtime")), \
                patch.object(p.subprocess, "Popen") as launch, patch("sys.stdout", io.StringIO()):
            path, report = p.run_probe(self.root, self.attempt, self.folder, HEAD, self.folder / "bin/procdump64.exe")
        launch.assert_not_called()
        self.assertTrue(path.exists())
        self.assertEqual(report["status"], "PREFLIGHT_FAILED")
        self.assertEqual(report["module_child_invocations"], 0)


if __name__ == "__main__":
    unittest.main()
