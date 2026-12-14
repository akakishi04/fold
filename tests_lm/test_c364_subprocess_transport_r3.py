"""Two explicit C364-R3 replacements for R2's Windows fixture defects.

The production transport and publisher remain unchanged. These real-process
fixtures preserve native/LF/CRLF bytes and exercise the actual publisher with
its required forward-slash origin. They grant no native qualification or
scientific result and do not inherit/discover any of the old test methods.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools import c364_subprocess_transport as transport

REPOSITORY = Path(__file__).resolve().parents[1]


class TestSubprocessTransportR3(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def pwsh(self):
        value = os.environ.get("FOLD_TEST_PWSH") or shutil.which("pwsh") or shutil.which("pwsh.exe")
        self.assertIsNotNone(value, "real PowerShell is required; this test cannot be skipped")
        return str(Path(value).resolve())

    def test_empty_native_argument_and_child_environment_do_not_mutate_parent(self):
        original = dict(os.environ)
        session = transport.Transport(self.root, self.root / "runs" / "native-arguments")
        environment = dict(os.environ, FOLD_TRANSPORT_TEST="child-only", PYTHONIOENCODING="cp932")
        results = []
        # Exercise the platform's normal print behavior and both explicit wire
        # line endings on every author/native host. No captured byte is changed.
        for newline, expected_ending in ((None, os.linesep), ("\n", "\n"), ("\r\n", "\r\n")):
            with self.subTest(newline=newline):
                code = ("import json,os,sys; "
                        f"sys.stdout.reconfigure(encoding='utf-8',errors='strict',newline={newline!r}); "
                        f"sys.stderr.reconfigure(encoding='utf-8',errors='strict',newline={newline!r}); "
                        "print(json.dumps([sys.argv[1:],sys.flags.ignore_environment,sys.stdout.encoding,"
                        "sys.stderr.encoding,os.environ['FOLD_TRANSPORT_TEST']],ensure_ascii=False)); "
                        "print('日本語',file=sys.stderr)")
                result = session.run([sys.executable, "-I", "-B", "-c", code, "", "日本語"], env=environment)
                payload = [["", "日本語"], 1, "utf-8", "utf-8", "child-only"]
                stdout = json.dumps(payload, ensure_ascii=False) + expected_ending
                stderr = "日本語" + expected_ending
                self.assertEqual(result["exit_code"], 0)
                self.assertEqual(result["stdout"], stdout)
                self.assertEqual(result["stderr"], stderr)
                self.assertEqual(json.loads(result["stdout"]), payload)
                for name, value in (("stdout", stdout), ("stderr", stderr)):
                    raw_path = self.root / result["transport"][name]["path"]
                    self.assertEqual(raw_path.read_bytes(), value.encode("utf-8"))
                self.assertEqual(dict(os.environ), original)
                results.append(result)

        # Keep the original outer Python -> PowerShell -> Tee behavior. Legacy
        # code-page changes are confined to this transport's private console.
        pipeline = self.root / "tools" / "scoped-pipeline.ps1"
        pipeline.parent.mkdir(parents=True)
        pipeline.write_text(r'''param([string]$Python,[string]$Log)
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
''', encoding="utf-8")
        log = self.root / "runs" / "pipeline-日本語.log"
        piped = session.powershell(self.pwsh(), pipeline,
                                   {"Python": sys.executable, "Log": str(log)}, env=environment)
        self.assertEqual(piped["exit_code"], 0, piped["stderr"])
        self.assertIn("console_restored = 932", piped["stdout"])
        decoded = log.read_bytes().decode("utf-8", errors="strict")
        self.assertIn("日本語 output", decoded)
        self.assertIn("日本語 error", decoded)
        self.assertEqual(dict(os.environ), original)
        results.append(piped)
        self.assertEqual(transport.verify(self.root, session.close()), results)

    def test_actual_publisher_refusals_and_local_roundtrip(self):
        session = transport.Transport(self.root, self.root / "runs" / "publisher-transport")
        fixture = self.root / "runs" / "publisher fixture 日本語"
        repository = fixture / "checkout"
        remote = fixture / "akakishi04" / "fold.git"
        repository.mkdir(parents=True)
        remote.parent.mkdir(parents=True)
        # The unchanged publisher requires this canonical origin suffix.
        # A PureWindowsPath keeps the regression observable on a POSIX author
        # host too; native path separators must not leak into the Git URL.
        windows = PureWindowsPath(r"C:\Users\fixture\publisher 日本語\akakishi04\fold.git")
        self.assertNotRegex(str(windows), r"[:/]akakishi04/fold(?:\.git)?$")
        self.assertEqual(windows.as_posix(), "C:/Users/fixture/publisher 日本語/akakishi04/fold.git")
        self.assertRegex(windows.as_posix(), r"[:/]akakishi04/fold(?:\.git)?$")
        origin = remote.as_posix()
        self.assertNotIn("\\", origin)
        self.assertRegex(origin, r"[:/]akakishi04/fold(?:\.git)?$")
        empty_config = fixture / "empty-git-config"
        empty_config.write_text("", encoding="utf-8")
        environment = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
        environment.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(empty_config), GIT_TERMINAL_PROMPT="0")

        def git(*args, cwd=repository):
            result = subprocess.run(["git", *args], cwd=cwd, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    env=environment, timeout=30, check=False)
            self.assertEqual(result.returncode, 0, repr(result.stderr))
            return result.stdout.decode("utf-8", errors="strict").strip()

        git("init", "--bare", str(remote))
        git("init", "-b", "feat/sft-target-loss")
        git("config", "user.name", "Transport Fixture")
        git("config", "user.email", "fixture@invalid.example")
        git("config", "core.autocrlf", "false")
        git("config", "commit.gpgsign", "false")
        git("config", "core.hooksPath", str(fixture / "no-hooks"))
        git("remote", "add", "origin", origin)
        self.assertEqual(git("remote", "get-url", "origin"), origin)
        target = repository / "tools" / "publish_experiment_log.ps1"
        target.parent.mkdir()
        source = REPOSITORY / "tools" / "publish_experiment_log.ps1"
        shutil.copyfile(source, target)
        self.assertEqual(target.read_bytes(), source.read_bytes())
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
        for rejected in results[:3]:
            self.assertNotIn("execution_log_publish = PASS", rejected["stdout"] + rejected["stderr"])
        self.assertEqual(transport.verify(self.root, session.close()), results)


if __name__ == "__main__":
    unittest.main()
