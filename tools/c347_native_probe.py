"""One supervised C341 module invocation for C347 native diagnosis, never science.

Controller and gated worker use only stdlib before the unchanged module_child.
One successful probe is not a complete regression or scientific validation.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import runpy
import stat
import struct
import subprocess
import sys
import time
import traceback
import uuid

SCHEMA = "fold-c347-native-probe-v1"
PROBE_REVISION = "C347-NATIVE-PROBE-R2"
OLD_HEAD = "add330b861020cb903d63208e4c1f444e82328f1"
ATTEMPT = "c347-saved-loss-transition-e2d5ca1308da480aa6c5c3045d552a6a"
PLAN_SHA = "cc838c93f26d0a14ab95154c722bc2150d20b9bc1ff96589ccf645a3136299d3"
MANIFEST = "8e85821c7d4e69c49cd0695ccb5126a7dbb8b5cc0f5b9ca77f5fb0cd98a0aee3"
FULL_IDS_SHA = "28b5c7fc80732b94cdb32f94f241cc142dff3e9da0dc68fdba26ded270ffef58"
PARENT_IDS_SHA = "39ced3110d4a2d9288390401f53000fc322e4541a17ea47384553e7767425394"
MODULE = "tests_lm.test_v05_c341_saved_length_gate_localization"
SOURCE_PINS = {
    "tools/c347_execution.py": "be4e4220b24e99e55a7c32b289ad85e8cfe278c0",
    "fold_lm/v05_benchmarks/model_c341_saved_length_gate_localization.py": "1af9dadce1b3b2dd6c329397654c8e970f3f5afd",
    "tests_lm/test_v05_c341_saved_length_gate_localization.py": "45c89bf4c66d7f74f87ff2c3c408f3ba08f7bee8",
}
OPERATIONAL_SOURCES = ("tools/c347_native_probe.py", "tools/c347_native_dump.py",
                       "tools/invoke_c347_native_probe.ps1")
PROC_SHA = "22c2a2b09ade73a342a18dab838354385f73fc98e324b9903fd61fff949c5124"
ZIP_SHA = "5fe68e81632f13188930affff20a9a9910170bae654360850d3108cead708a2d"
PROC_URL = "https://download.sysinternals.com/files/Procdump.zip"
READY_SECONDS, ATTACH_SECONDS, MODULE_SECONDS, DUMP_SECONDS = 30, 30, 180, 30
SHUTDOWN_SECONDS = 5
AV, STOP_CODE = 0xC0000005, 0xE0000347
STILL_ACTIVE = 259


def require(condition, message):
    if not condition:
        raise ValueError(message)


def blob(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def strict_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key: " + key)
            result[key] = value
        return result
    def invalid(value):
        raise ValueError("nonfinite JSON: " + value)
    return json.loads(data, object_pairs_hook=pairs, parse_constant=invalid)


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def read_bytes(path, limit):
    info = path.lstat()
    require(not linked(info) and stat.S_ISREG(info.st_mode), "unsafe input file: " + str(path))
    require(info.st_size <= limit, "input size limit: " + str(path))
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        require((info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns) ==
                (opened.st_dev, opened.st_ino, opened.st_size, opened.st_mtime_ns), "input changed before read")
        data = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    require(len(data) <= limit and (opened.st_size, opened.st_mtime_ns) ==
            (after.st_size, after.st_mtime_ns), "input changed during read")
    return data


def save_new(path, value):
    data = blob(value)
    with path.open("xb") as stream:
        stream.write(data)
    return sha(data)


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args],
                                   stderr=subprocess.STDOUT, timeout=15).decode("utf-8").strip()


def source_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def guard(root, head):
    require(isinstance(head, str) and re.fullmatch(r"[0-9a-f]{40}", head), "expected HEAD format")
    require(git(root, "branch", "--show-current") == "feat/sft-target-loss", "wrong branch")
    require(git(root, "rev-parse", "HEAD") == head, "stale ExpectedHead")
    require(not git(root, "status", "--porcelain", "--untracked-files=no"), "dirty tracked tree")
    handoff = read_bytes(root / "docs/experiment-ledger-and-handoff.md", 1 << 20).decode("utf-8")
    formal = re.search(r"(?ms)^## Formal state\s+(.*?)(?=^## |\Z)", handoff)
    require(formal and re.findall(r"C(\d{3}) ACTIVE / (?:NOT YET JUDGED|INVALID ATTEMPT RECOVERY)",
                                formal[1]) == ["347"], "C347 is not uniquely ACTIVE")
    checked = {}
    pins = dict(SOURCE_PINS)
    pins.update({name: git(root, "rev-parse", "HEAD:" + name) for name in OPERATIONAL_SOURCES})
    for name, expected in pins.items():
        require(git(root, "rev-parse", "HEAD:" + name) == expected, "source commit pin: " + name)
        raw = read_bytes(root / name, 1 << 20)
        lf = raw.replace(b"\r\n", b"\n")
        require(source_blob(raw) == expected or
                (raw == lf.replace(b"\n", b"\r\n") and source_blob(lf) == expected), "source bytes: " + name)
        checked[name] = dict(git_blob=expected, bytes=len(raw), sha256=sha(raw))
    return checked


def directory(root, value, pattern):
    path = Path(value)
    if not path.is_absolute():
        path = root / path
    path = Path(os.path.abspath(path))
    require(path.parent == root / "runs" and re.fullmatch(pattern, path.name), "exact direct runs/ directory required")
    for item in (root / "runs", path):
        info = item.lstat()
        require(not linked(info) and stat.S_ISDIR(info.st_mode), "linked or invalid output directory")
    return path


def target_ids(source):
    tree = ast.parse(source)
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "C341ScienceTests"]
    require(len(classes) == 1, "C341 class identity")
    names = sorted(n.name for n in classes[0].body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                   and n.name.startswith("test_"))
    require(len(names) == len(set(names)) == 32, "C341 exact32 AST methods")
    return [MODULE + ".C341ScienceTests." + name for name in names]


def prepare_plan(original, head, source):
    require(sha(original) == PLAN_SHA, "original failed-attempt plan SHA256")
    plan = strict_json(original)
    require(set(plan) == {"schema", "commit_sha", "manifest_sha256", "test_ids_sha256", "groups"}, "plan fields")
    require(plan["schema"] == "fold-c347-regression-plan-v1" and plan["commit_sha"] == OLD_HEAD
            and plan["manifest_sha256"] == MANIFEST, "original plan identity")
    groups = plan["groups"]
    require(isinstance(groups, list) and len(groups) == 245, "plan245 modules")
    ids, modules = [], []
    for group in groups:
        require(isinstance(group, dict) and set(group) == {"module", "test_ids"}, "group fields")
        module, selected = group["module"], group["test_ids"]
        require(isinstance(module, str) and isinstance(selected, list) and selected
                and all(isinstance(t, str) and t.startswith(module + ".") for t in selected), "group IDs")
        modules.append(module)
        ids.extend(selected)
    require(len(set(modules)) == 245 and len(ids) == len(set(ids)) == 6724, "distinct complete plan")
    require(sha(blob(ids)) == plan["test_ids_sha256"] == FULL_IDS_SHA
            and sha(blob(ids[:-72])) == PARENT_IDS_SHA, "full and inherited ordered test IDs")
    expected = target_ids(source)
    require(groups[231] == {"module": MODULE, "test_ids": expected}, "module231 exact32 IDs")
    return dict(plan, commit_sha=head), expected


def runtime_identity(root):
    require(sys.platform == "win32" and struct.calcsize("P") == 8, "Windows64 required")
    require(sys.version_info[:3] == (3, 13, 15), "registered Python3.13.15 required")
    require(Path(sys.prefix).resolve() == (root / ".venv-py31315").resolve(), "registered .venv-py31315 required")
    versions = {name: importlib.metadata.version(name) for name in ("torch", "numpy")}
    require(versions == {"torch": "2.10.0+cu130", "numpy": "2.3.5"}, "registered distribution versions required")
    return dict(python=sys.version, executable=sys.executable, base_executable=sys._base_executable,
                prefix=sys.prefix, distribution_metadata=versions, loaded_module_versions_attested=False,
                pointer_bits=64, fixture_threads=2, environment={key: os.environ.get(key) for key in
                ("PYTHONMALLOC", "PYTHONHASHSEED", "PYTHONPATH", "PYTHONHOME", "OMP_NUM_THREADS", "MKL_NUM_THREADS")})


class WinProcessAPI:
    """Own-process handles remain open until bounded cleanup completes."""
    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self.c, self.w = ctypes, wintypes
        self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        class ProcessEntry(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                        ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG),
                        ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260)]
        self.ProcessEntry = ProcessEntry
        specs = {
            "OpenProcess": ([wintypes.DWORD, wintypes.BOOL, wintypes.DWORD], wintypes.HANDLE),
            "CloseHandle": ([wintypes.HANDLE], wintypes.BOOL),
            "GetProcessId": ([wintypes.HANDLE], wintypes.DWORD),
            "GetProcessTimes": ([wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4, wintypes.BOOL),
            "GetExitCodeProcess": ([wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)], wintypes.BOOL),
            "WaitForSingleObject": ([wintypes.HANDLE, wintypes.DWORD], wintypes.DWORD),
            "CheckRemoteDebuggerPresent": ([wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL)], wintypes.BOOL),
            "IsDebuggerPresent": ([], wintypes.BOOL),
            "TerminateProcess": ([wintypes.HANDLE, wintypes.UINT], wintypes.BOOL),
            "QueryFullProcessImageNameW": ([wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                            ctypes.POINTER(wintypes.DWORD)], wintypes.BOOL),
            "CreateToolhelp32Snapshot": ([wintypes.DWORD, wintypes.DWORD], wintypes.HANDLE),
            "Process32FirstW": ([wintypes.HANDLE, ctypes.POINTER(ProcessEntry)], wintypes.BOOL),
            "Process32NextW": ([wintypes.HANDLE, ctypes.POINTER(ProcessEntry)], wintypes.BOOL),
            "GetCurrentProcess": ([], wintypes.HANDLE),
            "DuplicateHandle": ([wintypes.HANDLE, wintypes.HANDLE, wintypes.HANDLE,
                                 ctypes.POINTER(wintypes.HANDLE), wintypes.DWORD, wintypes.BOOL,
                                 wintypes.DWORD], wintypes.BOOL),
        }
        for name, (args, result) in specs.items():
            fn = getattr(self.k, name)
            fn.argtypes, fn.restype = args, result

    def checked(self, value, operation):
        if not value:
            raise OSError(self.c.get_last_error(), operation)
        return value

    def open(self, pid):
        require(type(pid) is int and pid > 0, "positive process ID")
        handle = self.checked(self.k.OpenProcess(0x1000 | 0x0400 | 0x100000 | 1, False, pid), "OpenProcess")
        if self.k.GetProcessId(handle) != pid:
            self.close(handle)
            raise ValueError("opened process identity")
        return handle

    def adopt_launcher(self, process):
        # Duplicate Popen's original HANDLE, never reopen its potentially exited PID.
        owner = self.k.GetCurrentProcess()
        handle = self.w.HANDLE()
        self.checked(self.k.DuplicateHandle(owner, int(process._handle), owner,
                                           self.c.byref(handle), 0, False, 2), "DuplicateHandle")
        if self.k.GetProcessId(handle.value) != process.pid:
            self.close(handle.value)
            raise ValueError("launcher handle identity")
        return handle.value

    def close(self, handle):
        if handle:
            self.checked(self.k.CloseHandle(handle), "CloseHandle")

    def creation_time(self, handle):
        values = [self.w.FILETIME() for _ in range(4)]
        self.checked(self.k.GetProcessTimes(handle, *(self.c.byref(v) for v in values)), "GetProcessTimes")
        return (values[0].dwHighDateTime << 32) | values[0].dwLowDateTime

    def image(self, handle):
        buffer = self.c.create_unicode_buffer(32768)
        size = self.w.DWORD(len(buffer))
        self.checked(self.k.QueryFullProcessImageNameW(handle, 0, buffer, self.c.byref(size)), "QueryFullProcessImageNameW")
        return buffer.value

    def parent_pid(self, pid):
        snapshot = self.k.CreateToolhelp32Snapshot(2, 0)
        require(snapshot not in (None, self.c.c_void_p(-1).value), "process snapshot failed")
        try:
            entry = self.ProcessEntry()
            entry.dwSize = self.c.sizeof(entry)
            present = self.k.Process32FirstW(snapshot, self.c.byref(entry))
            while present:
                if entry.th32ProcessID == pid:
                    return entry.th32ParentProcessID
                present = self.k.Process32NextW(snapshot, self.c.byref(entry))
            raise ValueError("runtime PID absent from process snapshot")
        finally:
            self.close(snapshot)

    def alive(self, handle):
        value = self.k.WaitForSingleObject(handle, 0)
        require(value in (0, 258), "WaitForSingleObject failed")
        return value == 258

    def exit_code(self, handle):
        if self.alive(handle):
            return None
        return self.raw_exit_code(handle)

    def raw_exit_code(self, handle):
        # EXIT_PROCESS_DEBUG_EVENT can precede signaling of the retained HANDLE.
        # Query termination status independently; it is not proof of completed teardown.
        value = self.w.DWORD()
        self.checked(self.k.GetExitCodeProcess(handle, self.c.byref(value)), "GetExitCodeProcess")
        return value.value

    def wait_signaled(self, handle, seconds):
        require(0 <= seconds <= 10, "bounded owned process wait")
        value = self.k.WaitForSingleObject(handle, int(seconds * 1000))
        require(value in (0, 258), "WaitForSingleObject failed")
        return value == 0

    def debugger(self, handle):
        value = self.w.BOOL()
        self.checked(self.k.CheckRemoteDebuggerPresent(handle, self.c.byref(value)), "CheckRemoteDebuggerPresent")
        return bool(value.value)

    def local_debugger(self):
        return bool(self.k.IsDebuggerPresent())

    def terminate(self, handle):
        if not self.alive(handle):
            return dict(termination_attempted=False, termination_succeeded=False,
                        handle_signaled=True, status="ALREADY_EXITED")
        if self.k.TerminateProcess(handle, STOP_CODE):
            return dict(termination_attempted=True, termination_succeeded=True,
                        handle_signaled=self.wait_signaled(handle, 10), status="FORCED_TERMINATION")
        error = self.c.get_last_error()
        # An exit between the alive check and TerminateProcess yields error 5.
        # Never suppress access denied unless this same retained HANDLE signals.
        if error == 5 and self.wait_signaled(handle, SHUTDOWN_SECONDS):
            return dict(termination_attempted=True, termination_succeeded=False,
                        handle_signaled=True, status="EXIT_RACE_CONFIRMED", winerror=5)
        raise OSError(error, "TerminateProcess")


def ready_locator(ready, nonce, head, launcher_pid):
    require(isinstance(ready, dict), "ready record object")
    require(ready.get("nonce") == nonce and ready.get("head") == head, "ready nonce/HEAD mismatch")
    pid, parent = ready.get("pid"), ready.get("parent_pid")
    require(type(pid) is int and type(parent) is int and pid > 0 and parent > 0 and pid != parent,
            "ready PID values")
    require(launcher_pid in (pid, parent), "unrelated worker PID")
    require(ready.get("initial_debugger_present") is False, "worker already debugged")
    require(type(ready.get("creation_time_100ns")) is int and ready["creation_time_100ns"] > 0,
            "creation time identity")
    return pid


def validate_ready(ready, nonce, head, launcher_pid, creation_time, image, base_executable, native_parent_pid):
    pid = ready_locator(ready, nonce, head, launcher_pid)
    require(ready["parent_pid"] == native_parent_pid, "native parent PID mismatch")
    require(ready.get("creation_time_100ns") == creation_time, "worker creation time mismatch")
    require(os.path.normcase(str(Path(image).resolve())) == os.path.normcase(str(Path(base_executable).resolve())),
            "runtime executable image mismatch")
    return "direct" if launcher_pid == pid else "redirected-child"


def validate_go(go, ready, attached):
    require(attached is True, "debugger must be attached before module invocation")
    require(go == {key: ready[key] for key in ("nonce", "head", "pid", "creation_time_100ns")},
            "go record identity mismatch")


def poll_json(path):
    if not path.exists():
        return None
    try:
        return strict_json(read_bytes(path, 1 << 20))
    except (json.JSONDecodeError, UnicodeDecodeError):
        # The exclusive writer may still be completing its small JSON record.
        return None
    except ValueError as exc:
        if str(exc).startswith(("input changed before read", "input changed during read")):
            return None
        raise


def worker(root, folder, head, nonce, plan_sha, api_factory=WinProcessAPI, invoke=runpy.run_path):
    guard(root, head)
    runtime_identity(root)
    require(re.fullmatch(r"[0-9a-f]{32}", nonce), "worker nonce")
    start = strict_json(read_bytes(folder / "probe-start.json", 1 << 20))
    require(start.get("nonce") == nonce and start.get("probe_head") == head, "worker start identity")
    require(sha(read_bytes(folder / "regression-plan.json", 5 << 20)) == plan_sha, "worker plan bytes")
    api = api_factory()
    own = api.open(os.getpid())
    try:
        require(not api.local_debugger(), "worker starts under unexpected debugger")
        ready = dict(nonce=nonce, head=head, pid=os.getpid(), parent_pid=os.getppid(),
                     creation_time_100ns=api.creation_time(own), initial_debugger_present=False)
        save_new(folder / "worker-ready.json", ready)
        deadline = time.monotonic() + READY_SECONDS + ATTACH_SECONDS
        go = None
        while time.monotonic() < deadline:
            go = poll_json(folder / "worker-go.json")
            if go is not None:
                break
            time.sleep(.05)
        require(go is not None, "worker attach/go timeout; module not invoked")
        validate_go(go, ready, api.local_debugger())
        guard(root, head)
        require(api.local_debugger(), "debugger disappeared before invocation")
        save_new(folder / "module-invocation.json", dict(**go, invocations=1, module=MODULE, tests=32))
        sys.argv = [str(root / "tools/c347_execution.py"), "--root", str(root), "--folder", str(folder),
                    "--expected-head", head, "--mode", "module", "--module-index", "231",
                    "--plan-sha256", plan_sha]
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        invoke(str(root / "tools/c347_execution.py"), run_name="__main__")
    finally:
        api.close(own)


def tool_identity(folder, executable):
    expected = folder / "bin/procdump64.exe"
    require(Path(executable) == expected, "ProcDump must be the exact bootstrap executable")
    info = expected.parent.lstat()
    require(not linked(info) and stat.S_ISDIR(info.st_mode), "unsafe tool directory")
    data = read_bytes(expected, 1 << 20)
    require(len(data) == 743752 and sha(data) == PROC_SHA, "pinned ProcDump executable")
    receipt = strict_json(read_bytes(folder / "tool-receipt.json", 1 << 20))
    require(receipt.get("source_url") == PROC_URL and receipt.get("zip_sha256") == ZIP_SHA
            and receipt.get("executable_sha256") == PROC_SHA and receipt.get("signature_status") == "Valid"
            and receipt.get("eula_acceptance_requested") is True
            and "CN=Microsoft Corporation" in receipt.get("signer_subject", ""), "bootstrap tool attestation")
    return receipt


def proc_command(executable, pid, dumps):
    require(type(pid) is int and pid > 0, "ProcDump runtime PID")
    return [str(executable), "-accepteula", "-mm", "-e", "-n", "1", str(pid), str(dumps)]


def cleanup(api, handles, monitor, executable, runtime_pid, runtime_handle=None, launcher_pid=None):
    """Allow bounded natural exit, then cancel this PID and stop owned processes only."""
    notes = []
    deadline = time.monotonic() + SHUTDOWN_SECONDS
    pending = []
    for handle in handles:
        if not handle:
            continue
        role = "runtime" if handle == runtime_handle else "launcher"
        pid = runtime_pid if role == "runtime" else launcher_pid
        note = dict(action="wait_natural_exit", role=role, pid=pid)
        notes.append(note)
        try:
            settled = api.wait_signaled(handle, max(0, deadline - time.monotonic()))
            note["handle_signaled"] = settled
            if not settled:
                pending.append((handle, role, pid))
        except BaseException as exc:
            note["error"] = str(exc)
            pending.append((handle, role, pid))
    monitor_alive = monitor is not None
    if monitor is not None:
        try:
            monitor_alive = monitor.poll() is None
            if monitor_alive:
                try:
                    monitor.wait(timeout=max(0, deadline - time.monotonic()))
                except subprocess.TimeoutExpired:
                    pass
                monitor_alive = monitor.poll() is None
            notes.append(dict(action="wait_natural_exit", role="monitor", pid=monitor.pid,
                              process_exited=not monitor_alive))
        except BaseException as exc:
            notes.append(dict(action="poll_owned_monitor", role="monitor", pid=monitor.pid, error=str(exc)))
    if monitor_alive and runtime_pid is not None:
        note = dict(action="cancel_owned_monitor", role="monitor", pid=monitor.pid,
                    runtime_pid=runtime_pid, controller_intervention=True)
        notes.append(note)
        try:
            result = subprocess.run([str(executable), "-cancel", str(runtime_pid)],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=5)
            note["exit_code"] = result.returncode
        except BaseException as exc:
            note["error"] = str(exc)
    for handle, role, pid in pending:
        if role == "launcher" and runtime_handle is not None:
            note = dict(action="wait_redirector_after_runtime", role=role, pid=pid)
            notes.append(note)
            try:
                note["handle_signaled"] = api.wait_signaled(handle, SHUTDOWN_SECONDS)
                if note["handle_signaled"]:
                    continue
            except BaseException as exc:
                note["error"] = str(exc)
        note = dict(action="terminate_owned_handle", role=role, pid=pid)
        notes.append(note)
        try:
            outcome = api.terminate(handle)
            note.update(outcome)
            note["controller_intervention"] = outcome["termination_succeeded"]
            if not outcome["handle_signaled"]:
                note["error"] = "owned process cleanup timeout"
        except BaseException as exc:
            # A failed API call may follow a successful termination request.
            note.update(error=str(exc), controller_intervention_possible=True)
    if monitor_alive:
        try:
            monitor.wait(timeout=5)
        except BaseException as exc:
            notes.append(dict(action="wait_owned_monitor", role="monitor", pid=monitor.pid, error=str(exc)))
            note = dict(action="kill_owned_monitor", role="monitor", pid=monitor.pid,
                        controller_intervention=True)
            notes.append(note)
            try:
                monitor.kill()
                monitor.wait(timeout=5)
            except BaseException as inner:
                note["error"] = str(inner)
    return notes


def receipt_check(path, ids, head, plan_sha, ready):
    if not path.exists():
        return dict(status="MISSING", complete=False)
    try:
        value = strict_json(read_bytes(path, 2 << 20))
        result = value["result"]
        require(value["schema"] == "fold-c330-r1-module-v2" and value["commit_sha"] == head
                and value["plan_sha256"] == plan_sha and value["index"] == 231 and value["module"] == MODULE,
                "module receipt identity")
        require(ready and value["pid"] == ready["pid"] and value["parent_pid"] == ready["parent_pid"], "receipt process identity")
        counts = ("tests", "failures", "errors", "skipped", "expected_failures", "unexpected_successes")
        require(all(type(result[k]) is int for k in counts) and result["tests"] == 32
                and all(result[k] == 0 for k in counts[1:]) and result["successful"] is True
                and result["started_ids"] == result["success_ids"] == ids, "complete32 successful IDs")
        return dict(status="OK", complete=True, receipt=value)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        return dict(status="INVALID", complete=False, error=str(exc))


def classify(exit_code, receipt, dumps, error, invoked, coverage_complete):
    if error:
        return "TIMEOUT" if "timeout" in error.lower() else ("UNRESOLVED" if invoked else "PREFLIGHT_FAILED")
    if not coverage_complete or not invoked:
        return "UNRESOLVED"
    if exit_code == 0 and receipt.get("complete") is True and not dumps:
        return "NON_REPRODUCED"
    if exit_code == AV and len(dumps) == 1:
        dump = dumps[0]
        if (dump.get("status") in ("OK", "PARTIAL") and dump.get("pid_binding") == "MATCH"
                and dump.get("exception", {}).get("code") == AV):
            return "NATIVE_CRASH_CAPTURED"
    return "UNRESOLVED"


def module_markers(record, ready):
    if record.get("status") != "OK" or not ready:
        return dict(status="UNAVAILABLE", complete=False)
    found = {"regression_module_begin": [], "regression_module_complete": []}
    try:
        for line in record["text"].splitlines():
            for key in found:
                if line.startswith(key + " = "):
                    found[key].append(strict_json(line.split(" = ", 1)[1]))
        expected = dict(index=231, module=MODULE, tests=32, pid=ready["pid"], parent_pid=ready["parent_pid"])
        require(found["regression_module_begin"] in ([], [expected])
                and found["regression_module_complete"] in ([], [expected]), "module log identity")
        complete = found["regression_module_begin"] == found["regression_module_complete"] == [expected]
        return dict(status="OK" if complete else "INCOMPLETE", complete=complete, records=found)
    except (ValueError, KeyError, TypeError) as exc:
        return dict(status="INVALID", complete=False, error=str(exc))


def log_record(path, limit):
    if not path.exists():
        return dict(status="MISSING")
    try:
        data = read_bytes(path, limit)
        record = dict(status="OK", bytes=len(data), sha256=sha(data))
        try:
            record["text"] = data.decode("utf-8")
        except UnicodeDecodeError:
            import base64
            record.update(status="NON_UTF8", raw_base64=base64.b64encode(data).decode("ascii"))
        return record
    except (ValueError, OSError) as exc:
        return dict(status="UNAVAILABLE", error=str(exc))


def run_probe(root, attempt, folder, head, executable):
    sources = guard(root, head)
    attempt = directory(root, attempt, re.escape(ATTEMPT))
    folder = directory(root, folder, r"c347-native-probe-[0-9a-f]{32}")
    require(folder != attempt, "probe must not reuse failed attempt")
    require({entry.name for entry in folder.iterdir()} <= {"bin", "tool-receipt.json"},
            "probe folder already contains outputs; do not reuse an attempt")
    nonce = uuid.uuid4().hex
    save_new(folder / "probe-start.json", dict(schema=SCHEMA, probe_revision=PROBE_REVISION,
                                             probe_head=head, nonce=nonce))
    report = dict(schema=SCHEMA, probe_revision=PROBE_REVISION, probe_head=head,
                  attempt_head=OLD_HEAD, attempt_directory=str(attempt),
                  output_directory=str(folder), scientific_experiment_executed=False, publication_attempted=False,
                  native_diagnosis_complete=False, automatic_retries=0, module=MODULE, planned_tests=32,
                  scientific_validation_receipt=False, source_files=sources,
                  observer="ProcDump second-chance mini dump; stdlib handshake wrapper")
    api = None
    handles, ready, launch, monitor = [], None, None, None
    runtime_handle, runtime_pid, exit_code, plan_sha = None, None, None, None
    ids, dumps = [], []
    error, coverage_complete = None, False
    terminal_exit, dump_tail_used = None, False
    exit_observations = []
    try:
        report["runtime"] = runtime_identity(root)
        report["tool"] = tool_identity(folder, executable)
        original = read_bytes(attempt / "regression-plan.json", 5 << 20)
        plan, ids = prepare_plan(original, head, read_bytes(root / "tests_lm/test_v05_c341_saved_length_gate_localization.py", 1 << 20))
        with (folder / "original-plan.json").open("xb") as stream:
            stream.write(original)
        plan_sha = save_new(folder / "regression-plan.json", plan)
        report["plan"] = dict(original_sha256=sha(original), original_head=OLD_HEAD,
                              derived_sha256=plan_sha, rebound_field="commit_sha", test_ids=ids)
        (folder / "dumps").mkdir()
        api = WinProcessAPI()
        args = [sys.executable, "-B", "-X", "faulthandler", "-u", str(Path(__file__).resolve()),
                "--worker", "--expected-head", head, "--folder", str(folder), "--nonce", nonce,
                "--plan-sha256", plan_sha]
        report["worker_command"] = args
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        with (folder / "worker.log").open("xb") as worker_log, (folder / "procdump.log").open("xb") as monitor_log:
            launch = subprocess.Popen(args, cwd=root, stdout=worker_log, stderr=subprocess.STDOUT, env=env)
            handles.append(api.adopt_launcher(launch))
            deadline = time.monotonic() + READY_SECONDS
            while time.monotonic() < deadline:
                ready = poll_json(folder / "worker-ready.json")
                if ready is not None:
                    break
                require(launch.poll() is None, "worker exited before ready")
                time.sleep(.05)
            require(ready is not None, "worker ready timeout")
            runtime_pid = ready_locator(ready, nonce, head, launch.pid)
            candidate = api.open(runtime_pid)
            try:
                report["process_relation"] = validate_ready(ready, nonce, head, launch.pid,
                    api.creation_time(candidate), api.image(candidate), sys._base_executable, api.parent_pid(runtime_pid))
            except BaseException:
                api.close(candidate)
                raise
            runtime_handle = candidate
            handles.insert(0, runtime_handle)
            require(not api.debugger(runtime_handle), "unexpected pre-existing debugger")
            report["worker_ready"] = ready
            monitor_args = proc_command(executable, runtime_pid, folder / "dumps")
            report["monitor_command"] = monitor_args
            monitor = subprocess.Popen(monitor_args, cwd=folder, stdout=monitor_log, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + ATTACH_SECONDS
            while time.monotonic() < deadline:
                require(api.alive(runtime_handle) and launch.poll() is None, "worker exited before attach")
                require(monitor.poll() is None, "ProcDump exited before attach")
                if api.debugger(runtime_handle):
                    break
                time.sleep(.05)
            require(api.debugger(runtime_handle) and monitor.poll() is None, "ProcDump attach timeout")
            go = {key: ready[key] for key in ("nonce", "head", "pid", "creation_time_100ns")}
            save_new(folder / "worker-go.json", go)
            deadline, heartbeat = time.monotonic() + MODULE_SECONDS, time.monotonic() + 10
            lost_since = None
            while api.alive(runtime_handle):
                now = time.monotonic()
                require(now < deadline, "one-module timeout")
                try:
                    monitor_lost = monitor.poll() is not None or not api.debugger(runtime_handle)
                except OSError:
                    if not api.alive(runtime_handle):
                        break
                    raise
                if monitor_lost:
                    if not api.alive(runtime_handle):
                        break
                    if lost_since is None:
                        lost_since = now
                    raw_exit = api.raw_exit_code(runtime_handle)
                    if "monitoring_loss_observation" not in report:
                        report["monitoring_loss_observation"] = dict(
                            decimal=raw_exit, hexadecimal=f"0x{raw_exit:08X}", pid=runtime_pid,
                            handle_signaled=False, observation_phase="first_monitoring_loss",
                            source="GetExitCodeProcess")
                    if terminal_exit is not None:
                        require(raw_exit == terminal_exit["decimal"], "terminal worker exit changed during shutdown")
                    elif raw_exit != STILL_ACTIVE:
                        terminal_exit = dict(decimal=raw_exit, hexadecimal=f"0x{raw_exit:08X}", pid=runtime_pid,
                                             handle_signaled=False, observed_after_monitoring_loss=True)
                        report["worker_terminal_observation"] = terminal_exit
                    else:
                        # Only an existing dump permits the earlier second-chance tail.
                        # It must later bind to this PID and a final AV exit; a live,
                        # undebugged worker without a dump still fails immediately.
                        require(bool(list((folder / "dumps").glob("*.dmp"))),
                                "debugger coverage lost before worker exit")
                        dump_tail_used = True
                if lost_since is not None:
                    require(now - lost_since < SHUTDOWN_SECONDS, "worker terminal shutdown timeout")
                if now >= heartbeat:
                    print("native_probe_progress = waiting for the one C341 module", flush=True)
                    heartbeat = now + 10
                time.sleep(.05)
            exit_code = api.exit_code(runtime_handle)
            require(type(exit_code) is int, "signaled worker exit missing")
            if terminal_exit is not None:
                require(exit_code == terminal_exit["decimal"], "terminal worker exit disagrees with signaled HANDLE")
            report["worker_exit"] = dict(decimal=exit_code, hexadecimal=f"0x{exit_code:08X}", pid=runtime_pid,
                                         observation_phase="monitored_completion", after_controller_intervention=False)
            exit_observations.append(dict(report["worker_exit"], handle_signaled=True))
            launch.wait(timeout=10)
            monitor.wait(timeout=DUMP_SECONDS)
            report["redirector_exit"] = launch.returncode
            report["monitor_exit"] = monitor.returncode
            require(type(launch.returncode) is int and launch.returncode & 0xFFFFFFFF == exit_code,
                    "redirector exit contradicts retained worker exit")
            require(type(monitor.returncode) is int and monitor.returncode == 0, "owned ProcDump exit is not zero")
            coverage_complete = True
    except BaseException as exc:
        error = type(exc).__name__ + ": " + str(exc)
        report["error"] = error
        report["controller_traceback"] = traceback.format_exc()
    finally:
        final_errors = []
        def safely(action, call, default=None):
            try:
                return call()
            except BaseException as exc:
                final_errors.append(dict(action=action, error=(type(exc).__name__ + ": " + str(exc))[:4096]))
                return default
        def observe_exit(phase, intervention):
            value = api.exit_code(runtime_handle)
            observation = dict(observation_phase=phase, after_controller_intervention=intervention,
                               handle_signaled=value is not None, pid=runtime_pid)
            if value is not None:
                observation.update(decimal=value, hexadecimal=f"0x{value:08X}")
            exit_observations.append(observation)
            return value
        report["cleanup"] = []
        if api is not None:
            if runtime_handle and exit_code is None:
                exit_code = safely("read_worker_exit", lambda: observe_exit("before_cleanup", False))
                if exit_code is not None:
                    report["worker_exit"] = dict(exit_observations[-1])
            report["cleanup"] = safely("owned_process_cleanup",
                lambda: cleanup(api, handles, monitor, executable, runtime_pid,
                                runtime_handle, launch.pid if launch is not None else None), [])
        if launch is not None:
            def finish_launcher():
                try:
                    launch.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    report["cleanup"].append(dict(action="kill_owned_launcher", role="launcher", pid=launch.pid,
                                                  controller_intervention=True))
                    launch.kill()
                    launch.wait(timeout=5)
            safely("wait_owned_launcher", finish_launcher)
            report["redirector_exit"] = launch.returncode
        intervention = any(item.get("controller_intervention") or item.get("controller_intervention_possible")
                           for item in report["cleanup"])
        report["controller_intervention"] = intervention
        if api is not None:
            if runtime_handle:
                final_exit = safely("read_worker_exit_after_cleanup", lambda: observe_exit("after_cleanup", intervention))
                if final_exit is not None:
                    report["worker_exit_after_cleanup"] = dict(exit_observations[-1])
                    if "worker_exit" not in report:
                        report["worker_exit"] = dict(exit_observations[-1])
                    if exit_code is None:
                        exit_code = final_exit
                    elif exit_code != final_exit:
                        final_errors.append(dict(action="read_worker_exit_after_cleanup", error="retained worker exit changed"))
                else:
                    final_errors.append(dict(action="read_worker_exit_after_cleanup", error="worker termination not confirmed"))
            for handle in handles:
                safely("close_owned_handle", lambda handle=handle: api.close(handle))
        report["worker_exit_observations"] = exit_observations
        if any("error" in item for item in report["cleanup"]):
            final_errors.append(dict(action="owned_process_cleanup", error="cleanup reported an error"))
        if intervention:
            coverage_complete = False
            error = error or "controller intervention prevents successful native probe classification"
        monitor_stopped = True
        if monitor is not None:
            report["monitor_exit"] = monitor.returncode
            monitor_stopped = safely("monitor_final_state", lambda: monitor.poll() is not None, False)
            if not monitor_stopped:
                final_errors.append(dict(action="monitor_final_state", error="monitor still alive; dump not read"))
        dump_paths = safely("enumerate_dumps", lambda: list((folder / "dumps").glob("*.dmp")), [])
        if len(dump_paths) > 1:
            error = error or "multiple dumps violate one-dump scope"
        if dump_paths and monitor_stopped:
            def read_dump(path):
                from tools.c347_native_dump import parse_minidump
                return dict(file=path.name, **parse_minidump(path, expected_pid=runtime_pid))
            for path in dump_paths[:1]:
                dumps.append(safely("read_native_dump", lambda path=path: read_dump(path),
                                    dict(file=path.name, status="UNAVAILABLE")))
        report["dumps"] = dumps
        report["dump_count"] = len(dump_paths)
        report["dump_tail_used"] = dump_tail_used
        if dump_tail_used and not (exit_code == AV and len(dump_paths) == len(dumps) == 1
                and dumps[0].get("status") in ("OK", "PARTIAL") and dumps[0].get("pid_binding") == "MATCH"
                and dumps[0].get("exception", {}).get("code") == AV):
            coverage_complete = False
            error = error or "debugger loss dump tail lacks matching native AV evidence"
        if terminal_exit is not None and exit_code != terminal_exit["decimal"]:
            coverage_complete = False
            error = error or "terminal worker exit disagrees with final retained HANDLE"
        report["module_receipt"] = safely("read_module_receipt",
            lambda: receipt_check(folder / "module-231.json", ids, head, plan_sha, ready), dict(status="UNAVAILABLE", complete=False))
        invocation = safely("read_invocation_marker", lambda: poll_json(folder / "module-invocation.json"))
        invoked = invocation is not None
        if invoked:
            try:
                validate_go({k: invocation[k] for k in ("nonce", "head", "pid", "creation_time_100ns")}, ready, True)
                require(invocation.get("invocations") == 1 and invocation.get("module") == MODULE
                        and invocation.get("tests") == 32, "module invocation marker")
            except (ValueError, KeyError, TypeError) as exc:
                error = error or str(exc)
        report["module_child_invocations"] = int(invoked)
        report["debugger_coverage_complete"] = coverage_complete
        report["files"] = {name: safely("read_log_" + name, lambda name=name: log_record(folder / name, 10 << 20),
                                     dict(status="UNAVAILABLE")) for name in
                           ("worker.log", "procdump.log", "module-231.json")}
        report["module_markers"] = module_markers(report["files"]["worker.log"], ready)
        if report["module_markers"]["status"] == "INVALID":
            error = error or "module log markers contradict probe identity"
        if report["module_receipt"].get("complete") and not report["module_markers"]["complete"]:
            error = error or "complete receipt lacks matching module log markers"
        def final_sources():
            require(guard(root, head) == sources, "probe source bytes changed")
            return dict(status="OK")
        def final_plan():
            digest = sha(read_bytes(attempt / "regression-plan.json", 5 << 20))
            require(digest == PLAN_SHA, "original plan changed")
            return dict(status="OK", sha256=digest)
        report["source_preservation"] = safely("final_source_guard", final_sources, dict(status="INVALID"))
        report["original_plan_preservation"] = safely("final_original_plan_guard", final_plan, dict(status="INVALID"))
        report["finalization_errors"] = final_errors
        if final_errors:
            error = error or "finalization or cleanup incomplete"
        report["status"] = classify(exit_code, report["module_receipt"], dumps, error, invoked, coverage_complete)
        if error:
            report["error"] = error
        report["interpretation"] = "One instrumented module probe only; no repair, full regression, scientific verdict or retry authorization."
        path = folder / "report.json"
        digest = save_new(path, report)
        print("report_path = " + str(path), flush=True)
        print("report_sha256 = " + digest, flush=True)
        print("native_probe_status = " + report["status"], flush=True)
    return path, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--attempt-folder", type=Path)
    parser.add_argument("--procdump", type=Path)
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--nonce")
    parser.add_argument("--plan-sha256")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    if args.worker:
        require(args.attempt_folder is None and args.procdump is None and args.nonce and args.plan_sha256, "worker-only arguments")
        folder = directory(root, args.folder, r"c347-native-probe-[0-9a-f]{32}")
        worker(root, folder, args.expected_head, args.nonce, args.plan_sha256)
    else:
        require(args.attempt_folder is not None and args.procdump is not None
                and args.nonce is None and args.plan_sha256 is None, "controller arguments")
        _, report = run_probe(root, args.attempt_folder, args.folder, args.expected_head, args.procdump)
        return 0 if report["status"] in ("NON_REPRODUCED", "NATIVE_CRASH_CAPTURED") else 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
