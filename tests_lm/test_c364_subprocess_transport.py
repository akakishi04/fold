"""Actual child-process transport regressions, without native qualification.

PowerShell tests require a real pwsh (FOLD_TEST_PWSH or PATH); they never skip a
selected test. The publisher fixture pushes only to a disposable local bare
repository. Passing these tests does not authorize scientific execution.
"""
from __future__ import annotations

import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import c364_subprocess_transport as transport

REPOSITORY = Path(__file__).resolve().parents[1]


class TestSubprocessTransport(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.serial = 0

    def session(self, **kwargs):
        self.serial += 1
        return transport.Transport(self.root, self.root / "runs" / ("transport-" + str(self.serial)), **kwargs)

    def script(self, name, code):
        path = self.root / "tools" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(code, encoding="utf-8")
        return path

    def pwsh(self):
        value = os.environ.get("FOLD_TEST_PWSH") or shutil.which("pwsh") or shutil.which("pwsh.exe")
        self.assertIsNotNone(value, "real PowerShell is required; this test cannot be skipped")
        return str(Path(value).resolve())

    def run_python(self, session, code, **kwargs):
        return session.run([sys.executable, "-I", "-B", "-c", code], **kwargs)

    def test_both_raw_streams_exit_code_and_fresh_verification(self):
        session = self.session()
        result = self.run_python(session, "import os; os.write(1,'日本語\\r\\n'.encode()); "
                                 "os.write(2,'診断\\n'.encode()); raise SystemExit(7)")
        self.assertEqual(result["exit_code"], 7)
        self.assertEqual(result["stdout"], "日本語\r\n")
        self.assertEqual(result["stderr"], "診断\n")
        record = session.close()
        hashed = []

        def held_hash(path):
            hashed.append(Path(path).relative_to(self.root).as_posix())
            return transport.b.sha256_file(path)

        self.assertEqual(transport.verify(self.root, record, held_hash), [result])
        self.assertEqual(len(hashed), 5)
        self.assertEqual(len(set(hashed)), 5)
        self.assertEqual(result["capture"]["arguments"][0], sys.executable)

    def test_capture_is_durable_before_strict_decode_and_no_fallback(self):
        session = self.session()
        written = []
        original = transport._write

        def record_write(path, value):
            if value["schema"] == "fold-c364-subprocess-result-v1":
                capture_path = self.root / value["capture"]["path"]
                self.assertTrue(capture_path.is_file())
                capture = transport.b.read_json(capture_path)
                for stream in ("stdout", "stderr"):
                    self.assertEqual(transport.b.sha256_file(self.root / capture[stream]["path"]),
                                     capture[stream]["sha256"])
            written.append(value["schema"])
            original(path, value)

        with patch.object(transport, "_write", side_effect=record_write), self.assertRaises(transport.TransportError) as caught:
            self.run_python(session, "import os; os.write(1,b'ok\\x81bad'); os.write(2,b'\\xff'); raise SystemExit(9)")
        error = caught.exception
        self.assertEqual((error.status, error.exit_code), ("DECODE_ERROR", 9))
        self.assertIn("stdout:offset=2", str(error))
        self.assertIn("stderr:offset=0", str(error))
        self.assertEqual(written, ["fold-c364-subprocess-capture-v1", "fold-c364-subprocess-result-v1"])
        metadata = transport.b.read_json(self.root / error.metadata["path"])
        capture = transport.b.read_json(self.root / metadata["capture"]["path"])
        self.assertEqual((self.root / capture["stdout"]["path"]).read_bytes(), b"ok\x81bad")
        self.assertEqual((self.root / capture["stderr"]["path"]).read_bytes(), b"\xff")
        record = session.close()
        self.assertFalse(record["complete"])
        with self.assertRaises(ValueError):
            transport.verify(self.root, record)

    def test_timeout_retains_partial_output_and_reaps_process_tree(self):
        session = self.session()
        code = ("import os,subprocess,sys,time; "
                "p=subprocess.Popen([sys.executable,'-I','-c','import time; time.sleep(60)']); "
                "print('descendant='+str(p.pid),flush=True); "
                "os.write(2,b'partial-error\\n'); time.sleep(60)")
        with self.assertRaises(transport.TransportError) as caught:
            self.run_python(session, code, timeout=1)
        self.assertEqual(caught.exception.status, "TIMEOUT")
        metadata = transport.b.read_json(self.root / caught.exception.metadata["path"])
        capture = transport.b.read_json(self.root / metadata["capture"]["path"])
        self.assertTrue(capture["cleanup"]["requested"])
        self.assertEqual(capture["cleanup"]["exit_code"], 0)
        self.assertIsInstance(capture["exit_code"], int)
        self.assertTrue((self.root / capture["stdout"]["path"]).read_bytes().startswith(b"descendant="))
        self.assertEqual((self.root / capture["stderr"]["path"]).read_bytes(), b"partial-error\n")
        self.assertFalse(session.close()["complete"])

    def test_output_budget_preserves_bounded_raw_prefix_and_fails(self):
        session = self.session(max_output_bytes=4096)
        with self.assertRaises(transport.TransportError) as caught:
            self.run_python(session, "import os,time; os.write(1,b'x'*65536); time.sleep(60)")
        self.assertEqual(caught.exception.status, "OUTPUT_LIMIT")
        metadata = transport.b.read_json(self.root / caught.exception.metadata["path"])
        capture = transport.b.read_json(self.root / metadata["capture"]["path"])
        self.assertEqual(sum(capture["stored_bytes"].values()), 4096)
        self.assertTrue(capture["truncated"])
        self.assertGreater(sum(capture["observed_bytes"].values()), 4096)
        self.assertEqual((self.root / capture["stdout"]["path"]).read_bytes(), b"x" * 4096)
        self.assertFalse(session.close()["complete"])

    def test_spawn_failure_has_closed_empty_raw_streams(self):
        session = self.session()
        with self.assertRaises(transport.TransportError) as caught:
            session.run([str(self.root / "nonexistent-executable")])
        self.assertEqual(caught.exception.status, "SPAWN_ERROR")
        metadata = transport.b.read_json(self.root / caught.exception.metadata["path"])
        capture = transport.b.read_json(self.root / metadata["capture"]["path"])
        self.assertIsNone(capture["pid"])
        self.assertEqual(capture["stored_bytes"], {"stdout": 0, "stderr": 0})
        self.assertIsInstance(capture["spawn_error"]["errno"], int)
        self.assertFalse(session.close()["complete"])

    def test_empty_native_argument_and_child_environment_do_not_mutate_parent(self):
        original = dict(os.environ)
        session = self.session()
        env = dict(os.environ, FOLD_TRANSPORT_TEST="child-only", PYTHONIOENCODING="cp932")
        code = ("import json,os,sys; sys.stdout.reconfigure(encoding='utf-8'); "
                "sys.stderr.reconfigure(encoding='utf-8'); "
                "print(json.dumps([sys.argv[1:],sys.flags.ignore_environment,sys.stdout.encoding,"
                "sys.stderr.encoding,os.environ['FOLD_TRANSPORT_TEST']],ensure_ascii=False)); "
                "print('日本語',file=sys.stderr)")
        result = session.run([sys.executable, "-I", "-B", "-c", code, "", "日本語"], env=env)
        self.assertEqual(json.loads(result["stdout"]), [["", "日本語"], 1, "utf-8", "utf-8", "child-only"])
        self.assertEqual(result["stderr"], "日本語\n")
        self.assertEqual(dict(os.environ), original)
        # Exercise the outer native pipeline too: Python -I ignores the legacy
        # environment variable, and Tee receives already decoded PS strings.
        # Force CP932 only inside the transport's private child console.
        pipeline = self.script("scoped-pipeline.ps1", r'''param([string]$Python,[string]$Log)
$outerConsole = [Console]::OutputEncoding
$outerOutput = $OutputEncoding
try {
    [Console]::OutputEncoding = [Text.Encoding]::GetEncoding(932)
    $OutputEncoding = [Text.Encoding]::GetEncoding(932)
    $oldConsole = [Console]::OutputEncoding
    $oldOutput = $OutputEncoding
    try {
        $utf8 = [Text.UTF8Encoding]::new($false, $true)
        [Console]::OutputEncoding = $utf8
        $OutputEncoding = $utf8
        & $Python -I -B -c 'import sys; sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8"); print("日本語 output"); print("日本語 error",file=sys.stderr)' *>&1 | Tee-Object -FilePath $Log
        if ($LASTEXITCODE -ne 0) { throw 'isolated Python failed' }
    }
    finally {
        [Console]::OutputEncoding = $oldConsole
        $OutputEncoding = $oldOutput
    }
    if ([Console]::OutputEncoding.CodePage -ne 932 -or $OutputEncoding.CodePage -ne 932) { throw 'console not restored' }
    Write-Output 'console_restored = 932'
}
finally {
    [Console]::OutputEncoding = $outerConsole
    $OutputEncoding = $outerOutput
}
''')
        log = self.root / "runs" / "pipeline-日本語.log"
        piped = session.powershell(self.pwsh(), pipeline, {"Python": sys.executable, "Log": str(log)}, env=env)
        self.assertEqual(piped["exit_code"], 0, piped["stderr"])
        self.assertIn("console_restored = 932", piped["stdout"])
        decoded = log.read_bytes().decode("utf-8", errors="strict")
        self.assertIn("日本語 output", decoded)
        self.assertIn("日本語 error", decoded)
        self.assertEqual(dict(os.environ), original)
        self.assertEqual(transport.verify(self.root, session.close()), [result, piped])

    def test_raw_mutation_and_unregistered_artifact_are_rejected(self):
        session = self.session()
        result = self.run_python(session, "print('proof')")
        receipt = session.close()
        raw = self.root / result["transport"]["stdout"]["path"]
        original = raw.read_bytes()
        raw.write_bytes(b"forged")
        with self.assertRaises(ValueError):
            transport.verify(self.root, receipt)
        raw.write_bytes(original)
        (session.folder / "unregistered.txt").write_text("unregistered", encoding="utf-8")
        with self.assertRaises(ValueError):
            transport.verify(self.root, receipt)

    def test_closed_or_reused_folder_and_invalid_parameters_are_rejected(self):
        session = self.session()
        with self.assertRaises(FileExistsError):
            transport.Transport(self.root, session.folder)
        with self.assertRaises(ValueError):
            transport.Transport(self.root, self.root / "runs" / ".." / "escaped-transport")
        self.assertFalse((self.root / "escaped-transport").exists())
        with self.assertRaises(ValueError):
            session.run([sys.executable, "x" * transport.MAX_ARGUMENT_BYTES])
        self.assertEqual(list(session.folder.iterdir()), [])
        with self.assertRaises(ValueError):
            transport.powershell_arguments("pwsh", "test.ps1", {"Bad;Key": "value"})
        with self.assertRaises(ValueError):
            transport.powershell_arguments("pwsh", "test.ps1", {"Name": "nul\0value"})
        self.run_python(session, "print('closed')")
        session.close()
        with self.assertRaises(ValueError):
            self.run_python(session, "print('forbidden')")
        with self.assertRaises(ValueError):
            session.close()

    def test_powershell_literal_named_parameters_and_unicode_script_path(self):
        script = self.script("日本語 path.ps1", "param([string]$Plain,[AllowEmptyString()][string]$Empty,[string]$Literal)\n"
                             "@{Plain=$Plain; Empty=$Empty; Literal=$Literal} | ConvertTo-Json -Compress\n")
        parameters = {"Plain": "日本語 two words", "Empty": "", "Literal": 'quote" $value ` literal; text'}
        session = self.session()
        before = dict(os.environ)
        result = session.powershell(self.pwsh(), script, parameters)
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(json.loads(result["stdout"]), parameters)
        self.assertEqual(result["capture"]["protocol"]["parameters"], parameters)
        self.assertEqual(dict(os.environ), before)
        self.assertEqual(transport.verify(self.root, session.close()), [result])

    def test_powershell_preserves_file_exit_semantics_and_plain_error_stream(self):
        session = self.session()
        pwsh = self.pwsh()
        scripts = {
            "normal.ps1": ("Write-Output 'ok'\n", {}, 0),
            "caught.ps1": ("param([string]$Python)\n& $Python -I -c 'raise SystemExit(23)'\n"
                           "if ($LASTEXITCODE -ne 23) { throw 'wrong native exit' }; Write-Output 'handled'\n",
                           {"Python": sys.executable}, 0),
            "explicit.ps1": ("exit 17\n", {}, 17),
            "throw.ps1": ("throw 'retained exception 日本語'\n", {}, 1),
            "parse.ps1": ("if (\n", {}, 1),
        }
        results = []
        for name, (code, parameters, exit_code) in scripts.items():
            with self.subTest(name=name):
                result = session.powershell(pwsh, self.script(name, code), parameters)
                self.assertEqual(result["exit_code"], exit_code)
                self.assertNotIn("#< CLIXML", result["stderr"])
                results.append(result)
        self.assertIn("retained exception 日本語", results[3]["stderr"])
        self.assertEqual(transport.verify(self.root, session.close()), results)

    def test_actual_cp932_failure_and_utf8_bootstrap_recovery(self):
        pwsh = self.pwsh()
        target = self.script("encoding-error.ps1", "throw 'Tracked tree must be clean before publishing the execution log 日本語 …'\n")
        arguments = transport.powershell_arguments(pwsh, target, {})
        bootstrap = base64.b64decode(arguments[-1]).decode("utf-16le")
        legacy = "[Console]::OutputEncoding = [Text.Encoding]::GetEncoding(932)\n"
        old_body = legacy + "& '" + str(target).replace("'", "''") + "'\n"
        # Both deliberate legacy setup and its recovery run inside the same
        # private-console transport used in production, including on Windows.
        old_script = self.script("legacy-wrapper.ps1", old_body)
        failed = self.session()
        with self.assertRaises(transport.TransportError) as caught:
            failed.powershell(pwsh, old_script, {})
        self.assertEqual(caught.exception.status, "DECODE_ERROR")
        metadata = transport.b.read_json(self.root / caught.exception.metadata["path"])
        capture = transport.b.read_json(self.root / metadata["capture"]["path"])
        self.assertIn(b"\x81\x63", (self.root / capture["stderr"]["path"]).read_bytes())
        self.assertFalse(failed.close()["complete"])
        recovered = self.session()
        recovery_script = self.script("recovery-wrapper.ps1", legacy + bootstrap)
        result = recovered.powershell(pwsh, recovery_script, {})
        self.assertEqual(result["exit_code"], 1)
        self.assertIn("Tracked tree must be clean", result["stderr"])
        self.assertIn("日本語", result["stderr"])
        self.assertEqual(transport.verify(self.root, recovered.close()), [result])

    def test_changed_script_and_resealed_wrong_bootstrap_are_rejected(self):
        session = self.session()
        script = self.script("bound.ps1", "Write-Output 'bound'\n")
        result = session.powershell(self.pwsh(), script, {})
        receipt = session.close()
        original = script.read_bytes()
        script.write_bytes(original + b"# changed\n")
        with self.assertRaises(ValueError):
            transport.verify(self.root, receipt)
        script.write_bytes(original)
        capture_path = self.root / result["transport"]["capture"]["path"]
        capture = transport.b.read_json(capture_path)
        capture["arguments"][-1] = base64.b64encode("exit 0".encode("utf-16le")).decode("ascii")
        capture_path.write_bytes(transport.b.canonical_bytes(capture))
        metadata_path = self.root / result["transport"]["metadata"]["path"]
        metadata = transport.b.read_json(metadata_path)
        metadata["capture"] = transport.b.descriptor(self.root, capture_path, "transport-capture")
        metadata_path.write_bytes(transport.b.canonical_bytes(metadata))
        manifest_path = self.root / receipt["manifest"]["path"]
        manifest = transport.b.read_json(manifest_path)
        manifest["commands"][0] = transport.b.descriptor(self.root, metadata_path, "transport-result")
        manifest_path.write_bytes(transport.b.canonical_bytes(manifest))
        altered = copy.deepcopy(receipt)
        altered["manifest"] = transport.b.descriptor(self.root, manifest_path, "transport-manifest")
        with self.assertRaises(ValueError):
            transport.verify(self.root, altered)

    def test_actual_publisher_refusals_and_local_roundtrip(self):
        session = self.session()
        fixture = self.root / "runs" / "publisher fixture 日本語"
        repository = fixture / "checkout"
        remote = fixture / "akakishi04" / "fold.git"
        repository.mkdir(parents=True)
        remote.parent.mkdir(parents=True)
        empty_config = fixture / "empty-git-config"
        empty_config.write_text("", encoding="utf-8")
        environment = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
        environment.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(empty_config), GIT_TERMINAL_PROMPT="0")

        def git(*args, cwd=repository):
            result = subprocess.run(["git", *args], cwd=cwd, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment, timeout=30, check=False)
            self.assertEqual(result.returncode, 0, repr(result.stderr))
            return result.stdout.decode("utf-8").strip()

        git("init", "--bare", str(remote))
        git("init", "-b", "feat/sft-target-loss")
        git("config", "user.name", "Transport Fixture")
        git("config", "user.email", "fixture@invalid.example")
        git("config", "core.autocrlf", "false")
        git("config", "commit.gpgsign", "false")
        git("config", "core.hooksPath", str(fixture / "no-hooks"))
        git("remote", "add", "origin", str(remote))
        target = repository / "tools" / "publish_experiment_log.ps1"
        target.parent.mkdir()
        shutil.copyfile(REPOSITORY / "tools" / "publish_experiment_log.ps1", target)
        (repository / ".gitignore").write_text("runs/\n", encoding="utf-8")
        tracked = repository / "tracked.txt"
        tracked.write_bytes(b"initial\n")
        git("add", "--", ".gitignore", "tracked.txt", "tools/publish_experiment_log.ps1")
        git("commit", "-m", "disposable publisher fixture")
        initial = git("rev-parse", "HEAD")
        log = repository / "runs" / "attempt 日本語.log"
        log.parent.mkdir()
        raw = "retained execution 日本語\r\n".encode("utf-8")
        log.write_bytes(raw)
        parameters = {"ExperimentId": "C364", "LogPath": str(log), "ExecutionHead": initial,
                      "Branch": "feat/sft-target-loss"}
        pwsh = self.pwsh()
        results = []
        stale = session.powershell(pwsh, target, dict(parameters, ExecutionHead="0" * 40), env=environment)
        self.assertNotEqual(stale["exit_code"], 0)
        self.assertIn("Execution HEAD changed", stale["stderr"])
        results.append(stale)
        wrong = session.powershell(pwsh, target, dict(parameters, Branch="wrong-branch"), env=environment)
        self.assertNotEqual(wrong["exit_code"], 0)
        self.assertIn("Unexpected branch", wrong["stderr"])
        results.append(wrong)
        tracked.write_bytes(b"dirty\n")
        dirty = session.powershell(pwsh, target, parameters, env=environment)
        self.assertNotEqual(dirty["exit_code"], 0)
        self.assertIn("Tracked tree must be clean", dirty["stderr"])
        results.append(dirty)
        tracked.write_bytes(b"initial\n")
        good = session.powershell(pwsh, target, parameters, env=environment)
        self.assertEqual(good["exit_code"], 0, good["stderr"])
        self.assertIn("execution_log_publish = PASS", good["stdout"])
        results.append(good)
        destination = repository / "docs" / "experiment-run-logs" / "c364"
        self.assertEqual((destination / "latest.log").read_bytes(), raw)
        metadata = json.loads((destination / "latest.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["execution_head"], initial)
        self.assertEqual(metadata["log_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(metadata["log_bytes"], len(raw))
        self.assertEqual(git("rev-parse", "HEAD^"), initial)
        self.assertEqual(git("rev-parse", "HEAD"), git("rev-parse", "refs/heads/feat/sft-target-loss", cwd=remote))
        changed = git("diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD").splitlines()
        self.assertEqual(changed, ["docs/experiment-run-logs/c364/latest.json", "docs/experiment-run-logs/c364/latest.log"])
        self.assertEqual(transport.verify(self.root, session.close()), results)


if __name__ == "__main__":
    unittest.main()
