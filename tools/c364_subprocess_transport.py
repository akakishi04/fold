"""Bounded, lossless subprocess evidence and explicit UTF-8 PowerShell transport.

PowerShell's file encoding is distinct from its redirected console encoding.
Each PowerShell child configures its own isolated console before loading the
unchanged target script. Raw streams and a capture receipt are closed before
strict decoding; a transport failure never becomes a successful probe.
"""
from __future__ import annotations

import base64
import hashlib
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verification_boundary as b

MAX_OUTPUT_BYTES = 1024 * 1024
MAX_SESSION_BYTES = 32 * 1024 * 1024
MAX_CALLS = 256
MAX_METADATA_BYTES = 128 * 1024
MAX_ARGUMENT_BYTES = 64 * 1024
POLICY = "raw-before-strict-utf8-child-console-v1"
BOOTSTRAP = r"""$ErrorActionPreference = 'Stop'
$foldTransportUtf8 = [System.Text.UTF8Encoding]::new($false, $true)
[Console]::OutputEncoding = $foldTransportUtf8
[Console]::InputEncoding = $foldTransportUtf8
$OutputEncoding = $foldTransportUtf8
$PSNativeCommandUseErrorActionPreference = $false
$PSNativeCommandArgumentPassing = 'Standard'
$PSStyle.OutputRendering = 'PlainText'
$global:LASTEXITCODE = 0
$foldTransportRequest = [System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('__REQUEST__')) | ConvertFrom-Json
$foldTransportParameters = @{}
foreach ($foldTransportProperty in $foldTransportRequest.parameters.PSObject.Properties) {
    $foldTransportParameters[$foldTransportProperty.Name] = [string]$foldTransportProperty.Value
}
& $foldTransportRequest.script @foldTransportParameters
$foldTransportSucceeded = $?
$foldTransportNativeExit = $global:LASTEXITCODE
if ($foldTransportSucceeded) { exit 0 }
if ($null -ne $foldTransportNativeExit -and $foldTransportNativeExit -ne 0) { exit $foldTransportNativeExit }
exit 1
"""
BOOTSTRAP_SHA = hashlib.sha256(BOOTSTRAP.encode("utf-8")).hexdigest()


def powershell_arguments(pwsh, script, parameters):
    """Named hashtable splatting preserves empty/quoted values without evaluation."""
    b.require(type(parameters) is dict and all(type(k) is str
              and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", k)
              and type(v) is str and "\0" not in v for k, v in parameters.items()),
              "literal named PowerShell string parameters required")
    request = dict(script=str(Path(script).absolute()), parameters=parameters)
    encoded_request = base64.b64encode(b.canonical_bytes(request)).decode("ascii")
    code = BOOTSTRAP.replace("__REQUEST__", encoded_request)
    encoded = base64.b64encode(code.encode("utf-16le")).decode("ascii")
    arguments = [str(pwsh), "-NoLogo", "-NoProfile", "-NonInteractive",
                 "-OutputFormat", "Text", "-EncodedCommand", encoded]
    b.require(sum(len(x) + 3 for x in arguments) < 30000, "bounded PowerShell command line")
    return arguments


def _descriptor(root, path, role):
    return b.descriptor(root, path, role)


def _write(path, value):
    raw = b.canonical_bytes(value)
    b.require(len(raw) <= MAX_METADATA_BYTES, "bounded transport metadata")
    with Path(path).open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def _kill_tree(process):
    result = dict(requested=True, method="windows-taskkill" if os.name == "nt" else "posix-session",
                  exit_code=None)
    if os.name == "nt":
        try:
            killed = subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW, check=False)
            result["exit_code"] = killed.returncode
        except (OSError, subprocess.TimeoutExpired):
            result["exit_code"] = -1
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
            result["exit_code"] = 0
        except ProcessLookupError:
            result["exit_code"] = 0
        except OSError:
            result["exit_code"] = -1
    try:
        if process.poll() is None:
            process.kill()
        process.wait(timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        result["exit_code"] = -1
    return result


class TransportError(ValueError):
    """The immutable capture reference is safe to print even for binary output."""

    def __init__(self, metadata, status, exit_code, decoding):
        self.metadata, self.status, self.exit_code = metadata, status, exit_code
        self.decoding = decoding
        failures = ";".join(name + ":offset=" + str(item["start"])
                            + ",bytes=" + item["nearby_hex"]
                            for name, item in decoding.items() if item["status"] == "FAIL")
        super().__init__("C364 subprocess transport " + status + "; exit=" + str(exit_code)
                         + "; retained_metadata=" + metadata["path"]
                         + "; metadata_sha256=" + metadata["sha256"]
                         + ("; decode_failures=" + failures if failures else ""))


class Transport:
    def __init__(self, root, folder, *, max_output_bytes=MAX_OUTPUT_BYTES):
        self.root, self.folder = Path(root).resolve(), Path(folder).absolute()
        b.require(self.folder.is_relative_to(self.root / "runs")
                  and type(max_output_bytes) is int and 0 < max_output_bytes <= MAX_OUTPUT_BYTES,
                  "bounded ignored transport folder required")
        b.safe_relative(self.folder.relative_to(self.root).as_posix())
        for path in (self.folder, *self.folder.parents):
            b.require(not path.is_symlink() and not (hasattr(path, "is_junction") and path.is_junction()),
                      "linked transport path forbidden")
            if path == self.root:
                break
        self.folder.mkdir(parents=True, exist_ok=False)
        self.max_output_bytes = max_output_bytes
        self.records, self.stored_bytes, self.closed = [], 0, False

    def run(self, arguments, *, cwd=None, env=None, timeout=90):
        return self._capture(arguments, cwd=cwd, env=env, timeout=timeout, protocol=None)

    def powershell(self, pwsh, script, parameters, *, cwd=None, env=None, timeout=90):
        script = Path(script).absolute()
        name = script.relative_to(self.root).as_posix()
        script = b.regular_path(self.root, name)
        arguments = powershell_arguments(pwsh, script, parameters)
        protocol = dict(schema="fold-c364-powershell-utf8-v1", executable=str(pwsh),
                        script=str(script), script_sha256=b.sha256_file(script),
                        parameters=dict(parameters), bootstrap_sha256=BOOTSTRAP_SHA,
                        output_format="Text", console_encoding="utf-8", input_encoding="utf-8")
        return self._capture(arguments, cwd=cwd, env=env, timeout=timeout, protocol=protocol)

    def _capture(self, arguments, *, cwd, env, timeout, protocol):
        b.require(not self.closed and len(self.records) < MAX_CALLS, "transport session closed or exhausted")
        b.require(type(arguments) in (list, tuple) and arguments and arguments[0]
                  and all(type(x) is str and "\0" not in x for x in arguments)
                  and type(timeout) in (int, float) and math.isfinite(timeout) and 0 < timeout <= 3600,
                  "bounded literal subprocess command required")
        b.require(len(b.canonical_bytes(arguments)) <= MAX_ARGUMENT_BYTES, "bounded subprocess argument bytes")
        b.require(env is None or (type(env) is dict and all(type(key) is str and type(value) is str
                  and "\0" not in key + value for key, value in env.items())),
                  "explicit subprocess environment mapping")
        directory = Path(cwd).resolve() if cwd is not None else self.root
        b.require(directory.is_dir(), "subprocess working directory exists")
        index = len(self.records)
        prefix = "call-" + format(index, "04d")
        paths = {key: self.folder / (prefix + "." + key + ".bin") for key in ("stdout", "stderr")}
        cap_path, meta_path = self.folder / (prefix + ".capture.json"), self.folder / (prefix + ".json")
        limit = min(self.max_output_bytes, MAX_SESSION_BYTES - self.stored_bytes)
        b.require(limit > 0, "transport session byte budget exhausted")
        lock, limited, frozen = threading.Lock(), threading.Event(), threading.Event()
        observed, stored, reader_errors = dict(stdout=0, stderr=0), dict(stdout=0, stderr=0), []
        cleanup = dict(requested=False, method="none", exit_code=None)
        streams = {name: path.open("xb") for name, path in paths.items()}
        process, threads, outcome, spawn_error = None, [], "EXITED", None
        options = dict(cwd=directory, env=env, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        isolation = "POSIX_SESSION"
        if os.name == "nt":
            if protocol is not None:
                # A private hidden console prevents UTF-8 setup from changing
                # the caller's shared Windows console code page. Unlike a
                # detached/no-console process it provides valid console handles.
                start = subprocess.STARTUPINFO()
                start.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                start.wShowWindow = subprocess.SW_HIDE
                options.update(startupinfo=start, creationflags=subprocess.CREATE_NEW_CONSOLE)
                isolation = "WINDOWS_PRIVATE_HIDDEN_CONSOLE"
            else:
                options.update(creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
                isolation = "WINDOWS_PROCESS_GROUP"
        else:
            options["start_new_session"] = True

        def drain(name, pipe):
            try:
                while True:
                    chunk = pipe.read(16384)
                    if not chunk:
                        break
                    with lock:
                        if frozen.is_set():
                            break
                        observed[name] += len(chunk)
                        available = max(0, limit - sum(stored.values()))
                        part = chunk[:available]
                        streams[name].write(part)
                        stored[name] += len(part)
                        if len(part) != len(chunk):
                            limited.set()
            except BaseException as error:
                with lock:
                    reader_errors.append(type(error).__name__)
                limited.set()
            finally:
                pipe.close()

        started = time.monotonic()
        try:
            try:
                process = subprocess.Popen(arguments, **options)
            except OSError as error:
                outcome, spawn_error = "SPAWN_ERROR", dict(type=type(error).__name__, errno=error.errno)
            if process is not None:
                for name in ("stdout", "stderr"):
                    thread = threading.Thread(target=drain, args=(name, getattr(process, name)), daemon=True)
                    thread.start()
                    threads.append(thread)
                while process.poll() is None or any(t.is_alive() for t in threads):
                    if limited.is_set():
                        outcome = "CAPTURE_ERROR" if reader_errors else "OUTPUT_LIMIT"
                        cleanup = _kill_tree(process)
                        break
                    if time.monotonic() - started >= timeout:
                        outcome = "TIMEOUT"
                        cleanup = _kill_tree(process)
                        break
                    time.sleep(0.01)
                for thread in threads:
                    thread.join(timeout=2)
                if any(t.is_alive() for t in threads):
                    outcome = "CAPTURE_ERROR"
                    reader_errors.append("RetainedPipeHandles")
                if limited.is_set() and outcome == "EXITED":
                    outcome = "CAPTURE_ERROR" if reader_errors else "OUTPUT_LIMIT"
                process.wait(timeout=10)
        except BaseException as error:
            outcome = "CAPTURE_ERROR"
            reader_errors.append(type(error).__name__)
            if process is not None:
                cleanup = _kill_tree(process)
            for thread in threads:
                thread.join(timeout=2)
        finally:
            # A failed tree cleanup must not allow a surviving drain thread to
            # change already published evidence or block capture finalization.
            with lock:
                frozen.set()
                for stream in streams.values():
                    stream.flush()
                    os.fsync(stream.fileno())
                    stream.close()

        self.stored_bytes += sum(stored.values())
        descriptors = {name: _descriptor(self.root, path, "transport-raw-" + name)
                       for name, path in paths.items()}
        capture = dict(schema="fold-c364-subprocess-capture-v1", policy=POLICY, index=index,
                       arguments=list(arguments), cwd=str(directory), protocol=protocol,
                       environment=dict(explicit=env is not None,
                           path_sha256=hashlib.sha256((os.environ if env is None else env).get("PATH", "").encode("utf-8")).hexdigest()),
                       isolation=isolation, pid=None if process is None else process.pid,
                       exit_code=None if process is None else process.returncode,
                       process_outcome=outcome, timeout_seconds=float(timeout), max_output_bytes=limit,
                       observed_bytes=observed, stored_bytes=stored, truncated=observed != stored,
                       cleanup=cleanup, spawn_error=spawn_error, reader_errors=reader_errors,
                       stdout=descriptors["stdout"], stderr=descriptors["stderr"])
        # This immutable raw capture is durable before either decoding attempt.
        _write(cap_path, capture)
        capture_descriptor = _descriptor(self.root, cap_path, "transport-capture")
        text, decoding = {}, {}
        for name, path in paths.items():
            raw = path.read_bytes()
            try:
                text[name] = raw.decode("utf-8", errors="strict")
                decoding[name] = dict(status="PASS")
            except UnicodeDecodeError as error:
                decoding[name] = dict(status="FAIL", start=error.start, end=error.end,
                                      reason=error.reason,
                                      nearby_hex=raw[max(0, error.start - 8):error.end + 8].hex())
        status = outcome if outcome != "EXITED" else (
            "COMPLETED" if all(x["status"] == "PASS" for x in decoding.values()) else "DECODE_ERROR")
        metadata = dict(schema="fold-c364-subprocess-result-v1", index=index,
                        capture=capture_descriptor, status=status, decoding=decoding)
        _write(meta_path, metadata)
        meta_descriptor = _descriptor(self.root, meta_path, "transport-result")
        self.records.append(meta_descriptor)
        reference = dict(index=index, metadata=meta_descriptor, capture=capture_descriptor, **descriptors)
        if status != "COMPLETED":
            raise TransportError(meta_descriptor, status, capture["exit_code"], decoding)
        return dict(pid=process.pid, exit_code=process.returncode,
                    stdout=text["stdout"], stderr=text["stderr"], transport=reference, capture=capture)

    def close(self):
        b.require(not self.closed and self.records, "nonempty exclusive transport close")
        value = dict(schema="fold-c364-transport-manifest-v1", policy=POLICY,
                     folder=self.folder.relative_to(self.root).as_posix(),
                     command_count=len(self.records), commands=self.records,
                     stored_bytes=self.stored_bytes)
        _write(self.folder / "manifest.json", value)
        self.closed = True
        complete = all(b.read_json(self.root / row["path"])["status"] == "COMPLETED" for row in self.records)
        return dict(schema="fold-c364-transport-receipt-v1", policy=POLICY,
                    manifest=_descriptor(self.root, self.folder / "manifest.json", "transport-manifest"),
                    command_count=len(self.records), complete=complete)


def _read(root, descriptor, role, hash_file):
    b.verify_direct_inputs(root, [descriptor], hash_file)
    b.require(descriptor["role"] == role and descriptor["bytes"] <= MAX_METADATA_BYTES,
              "bounded typed transport metadata")
    raw = b.regular_path(root, descriptor["path"]).read_bytes()
    value = b.strict_loads(raw.decode("utf-8"))
    b.require(b.canonical_bytes(value) == raw, "canonical transport metadata")
    return value


def verify(root, record, hash_file=b.sha256_file):
    """Reconstruct every successful result from its complete raw-byte closure."""
    root = Path(root).resolve()
    b.require(type(record) is dict and set(record) == {
              "schema", "policy", "manifest", "command_count", "complete"}
              and record["schema"] == "fold-c364-transport-receipt-v1"
              and record["policy"] == POLICY and record["complete"] is True
              and type(record["command_count"]) is int and 0 < record["command_count"] <= MAX_CALLS,
              "complete scoped transport receipt required")
    manifest = _read(root, record["manifest"], "transport-manifest", hash_file)
    b.require(type(manifest) is dict and set(manifest) == {
              "schema", "policy", "folder", "command_count", "commands", "stored_bytes"}
              and manifest["schema"] == "fold-c364-transport-manifest-v1" and manifest["policy"] == POLICY
              and type(manifest["command_count"]) is int
              and type(manifest["commands"]) is list and len(manifest["commands"]) == record["command_count"]
              == manifest["command_count"], "exact transport manifest")
    folder = Path(b.safe_relative(manifest["folder"]))
    b.require(folder.parts[0] == "runs" and record["manifest"]["path"] == (folder / "manifest.json").as_posix(),
              "ignored transport manifest folder")
    all_paths, results, total = {record["manifest"]["path"]}, [], 0
    for index, metadata_descriptor in enumerate(manifest["commands"]):
        prefix = folder / ("call-" + format(index, "04d"))
        b.require(metadata_descriptor["path"] == prefix.as_posix() + ".json", "ordered transport metadata path")
        metadata = _read(root, metadata_descriptor, "transport-result", hash_file)
        b.require(type(metadata) is dict and set(metadata) == {"schema", "index", "capture", "status", "decoding"}
                  and metadata["schema"] == "fold-c364-subprocess-result-v1" and type(metadata["index"]) is int
                  and metadata["index"] == index and metadata["status"] == "COMPLETED"
                  and metadata["decoding"] == {"stdout": {"status": "PASS"}, "stderr": {"status": "PASS"}}
                  and metadata["capture"]["path"] == prefix.as_posix() + ".capture.json",
                  "completed strict decoding evidence")
        capture = _read(root, metadata["capture"], "transport-capture", hash_file)
        required = {"schema", "policy", "index", "arguments", "cwd", "protocol", "environment", "isolation",
                    "pid", "exit_code", "process_outcome", "timeout_seconds", "max_output_bytes",
                    "observed_bytes", "stored_bytes", "truncated", "cleanup", "spawn_error", "reader_errors",
                    "stdout", "stderr"}
        b.require(type(capture) is dict and set(capture) == required
                  and capture["schema"] == "fold-c364-subprocess-capture-v1" and capture["policy"] == POLICY
                  and type(capture["index"]) is int and capture["index"] == index
                  and type(capture["pid"]) is int and capture["pid"] > 0
                  and type(capture["exit_code"]) is int and capture["process_outcome"] == "EXITED"
                  and capture["spawn_error"] is None and capture["reader_errors"] == []
                  and capture["truncated"] is False and capture["observed_bytes"] == capture["stored_bytes"]
                  and capture["cleanup"] == dict(requested=False, method="none", exit_code=None),
                  "complete exited subprocess evidence")
        arguments = capture["arguments"]
        b.require(type(arguments) is list and arguments and arguments[0]
                  and all(type(x) is str and "\0" not in x for x in arguments)
                  and type(capture["cwd"]) is str and Path(capture["cwd"]).is_absolute()
                  and type(capture["max_output_bytes"]) is int and 0 < capture["max_output_bytes"] <= MAX_OUTPUT_BYTES
                  and type(capture["timeout_seconds"]) in (int, float)
                  and math.isfinite(capture["timeout_seconds"]) and 0 < capture["timeout_seconds"] <= 3600
                  and type(capture["environment"]) is dict and set(capture["environment"]) == {"explicit", "path_sha256"}
                  and type(capture["environment"]["explicit"]) is bool
                  and type(capture["environment"]["path_sha256"]) is str
                  and b.HEX64.fullmatch(capture["environment"]["path_sha256"]), "literal bounded subprocess policy")
        b.require(len(b.canonical_bytes(arguments)) <= MAX_ARGUMENT_BYTES, "bounded verified subprocess arguments")
        protocol = capture["protocol"]
        if protocol is not None:
            b.require(type(protocol) is dict and set(protocol) == {"schema", "executable", "script", "script_sha256",
                      "parameters", "bootstrap_sha256", "output_format", "console_encoding", "input_encoding"}
                      and protocol["schema"] == "fold-c364-powershell-utf8-v1"
                      and protocol["bootstrap_sha256"] == BOOTSTRAP_SHA and protocol["output_format"] == "Text"
                      and protocol["console_encoding"] == protocol["input_encoding"] == "utf-8"
                      and capture["isolation"] in {"POSIX_SESSION", "WINDOWS_PRIVATE_HIDDEN_CONSOLE"},
                      "explicit child-only PowerShell UTF-8 protocol")
            script = Path(protocol["script"])
            name = script.relative_to(root).as_posix()
            b.require(hash_file(b.regular_path(root, name)) == protocol["script_sha256"]
                      and arguments == powershell_arguments(protocol["executable"], script, protocol["parameters"]),
                      "exact PowerShell target bytes and bootstrap arguments")
        else:
            b.require(capture["isolation"] in {"POSIX_SESSION", "WINDOWS_PROCESS_GROUP"}, "native process isolation")
        b.require(all(type(capture[key]) is dict and set(capture[key]) == {"stdout", "stderr"}
                      and all(type(value) is int and value >= 0 for value in capture[key].values())
                      for key in ("observed_bytes", "stored_bytes")), "integer raw-stream accounting")
        b.require(sum(capture["stored_bytes"].values()) <= capture["max_output_bytes"],
                  "bounded complete raw streams before allocation")
        texts = {}
        for name in ("stdout", "stderr"):
            descriptor = capture[name]
            b.require(descriptor["path"] == prefix.as_posix() + "." + name + ".bin"
                      and descriptor["role"] == "transport-raw-" + name
                      and type(capture["stored_bytes"].get(name)) is int
                      and descriptor["bytes"] == capture["stored_bytes"][name], "exact raw stream path and count")
            b.verify_direct_inputs(root, [descriptor], hash_file)
            texts[name] = b.regular_path(root, descriptor["path"]).read_bytes().decode("utf-8", errors="strict")
            total += descriptor["bytes"]
        paths = [metadata_descriptor["path"], metadata["capture"]["path"], capture["stdout"]["path"], capture["stderr"]["path"]]
        b.require(not set(paths) & all_paths and len(set(paths)) == 4, "exclusive per-command raw closure")
        all_paths.update(paths)
        results.append(dict(pid=capture["pid"], exit_code=capture["exit_code"], **texts, capture=capture,
                            transport=dict(index=index, metadata=metadata_descriptor,
                                           capture=metadata["capture"], stdout=capture["stdout"], stderr=capture["stderr"])))
    b.require(type(manifest["stored_bytes"]) is int and manifest["stored_bytes"] == total <= MAX_SESSION_BYTES,
              "complete session byte accounting")
    actual_paths = {(folder / p.name).as_posix() for p in (root / folder).iterdir()}
    b.require(actual_paths == all_paths, "no unregistered or missing transport artifact")
    return results
