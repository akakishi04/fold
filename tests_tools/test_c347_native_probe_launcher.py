"""Author-only fixtures for the C347 native probe bootstrap; never run FOLD tests."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile


ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "tools/invoke_c347_native_probe.ps1"

FIXTURE_SCRIPT = r'''
param($Launcher, $Fixture, $Folder)
. $Launcher
$fixtureData = Get-Content -LiteralPath $Fixture -Raw -Encoding UTF8 | ConvertFrom-Json -AsHashtable
$script:C347Fixture = $fixtureData
$script:C347Downloads = 0
$script:C347Signatures = 0
$download = {
    param($Uri, $Target)
    $script:C347Downloads++
    if ($script:C347Fixture.download_error) { throw 'Fixture download failed' }
    Copy-Item -LiteralPath $script:C347Fixture.archive -Destination $Target -ErrorAction Stop
}
$signature = {
    param($Path)
    $script:C347Signatures++
    return [pscustomobject]@{
        Status = $script:C347Fixture.signature_status
        SignerCertificate = [pscustomobject]@{
            Subject = $script:C347Fixture.signer
            Thumbprint = '0123456789012345678901234567890123456789'
        }
    }
}
try {
    $executable = Install-C347ProbeTool -Folder $Folder -Configuration $fixtureData.configuration -Download $download -ReadSignature $signature
    $receipt = Get-Content -LiteralPath (Join-Path $Folder 'tool-receipt.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    [ordered]@{status='OK'; executable=$executable; downloads=$script:C347Downloads; signatures=$script:C347Signatures; receipt=$receipt} | ConvertTo-Json -Depth 10 -Compress
} catch {
    [ordered]@{status='ERROR'; error=$_.Exception.Message; downloads=$script:C347Downloads; signatures=$script:C347Signatures} | ConvertTo-Json -Compress
    exit 2
}
'''


class NativeProbeLauncherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pwsh = os.environ.get("C347_NATIVE_PROBE_PWSH") or shutil.which("pwsh")
        if not cls.pwsh:
            raise unittest.SkipTest("Actual PowerShell is required for bootstrap fixtures")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="c347 native launcher ")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.folder = self.base / "output"
        self.folder.mkdir()
        self.exe = b"explicit synthetic executable; never invoked\0" * 20
        self.eula = b"Explicit fixture license text.\n"

    def fixture(self, *, entries=None, mutate=None, signature="Valid", signer="CN=Microsoft Corporation, O=Microsoft Corporation", download_error=False):
        archive = self.base / "fixture archive.zip"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(archive, "w") as z:
                for name, data in entries or [("procdump64.exe", self.exe), ("Eula.txt", self.eula)]:
                    z.writestr(name, data)
        data = archive.read_bytes()
        config = dict(Url="https://fixture.invalid/not-fetched", ZipSha256=hashlib.sha256(data).hexdigest(),
                      ZipBytes=len(data), ExeSha256=hashlib.sha256(self.exe).hexdigest(), ExeBytes=len(self.exe),
                      EulaSha256=hashlib.sha256(self.eula).hexdigest(), EulaBytes=len(self.eula))
        if mutate:
            mutate(config)
        fixture = self.base / "fixture.json"
        fixture.write_text(json.dumps(dict(archive=str(archive), configuration=config, signature_status=signature,
                                          signer=signer, download_error=download_error)), encoding="utf-8")
        script = self.base / "fixture.ps1"
        script.write_text(FIXTURE_SCRIPT, encoding="utf-8")
        run = subprocess.run([self.pwsh, "-NoLogo", "-NoProfile", "-File", str(script), str(LAUNCHER), str(fixture), str(self.folder)],
                             capture_output=True, encoding="utf-8", timeout=20)
        self.assertIn(run.returncode, (0, 2), run.stdout + run.stderr)
        return run.returncode, json.loads(run.stdout.strip())

    def test_01_actual_powershell_ast(self):
        script = self.base / "parse.ps1"
        script.write_text(r'''param($Source)
$tokens=$null;$errors=$null
[System.Management.Automation.Language.Parser]::ParseFile($Source,[ref]$tokens,[ref]$errors) | Out-Null
if($errors.Count){$errors | ForEach-Object {$_.Message};exit 1}
Write-Output 'PARSE_OK'
''', encoding="utf-8")
        p = subprocess.run([self.pwsh, "-NoLogo", "-NoProfile", "-File", str(script), str(LAUNCHER)],
                           capture_output=True, text=True, timeout=20)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("PARSE_OK", p.stdout)

    def test_02_exact_files_hashes_signature_and_receipt(self):
        code, result = self.fixture()
        self.assertEqual(code, 0, result)
        self.assertEqual((result["downloads"], result["signatures"]), (1, 1))
        self.assertEqual((self.folder / "bin/procdump64.exe").read_bytes(), self.exe)
        self.assertEqual((self.folder / "bin/Eula.txt").read_bytes(), self.eula)
        self.assertEqual(result["receipt"]["executable_sha256"], hashlib.sha256(self.exe).hexdigest())
        self.assertEqual(result["receipt"]["signature_status"], "Valid")
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ["bin", "tool-receipt.json"])

    def test_03_bad_archive_stops_before_signature(self):
        code, result = self.fixture(mutate=lambda c: c.update(ZipSha256="0" * 64))
        self.assertEqual(code, 2)
        self.assertEqual(result["signatures"], 0)
        self.assertFalse((self.folder / "bin/procdump64.exe").exists())
        self.assertFalse((self.folder / "tool-receipt.json").exists())

    def test_04_duplicate_exact_entry_is_rejected(self):
        code, result = self.fixture(entries=[("procdump64.exe", self.exe), ("procdump64.exe", self.exe), ("Eula.txt", self.eula)])
        self.assertEqual(code, 2)
        self.assertIn("one exact archive entry", result["error"])
        self.assertEqual(result["signatures"], 0)

    def test_05_path_substitution_cannot_escape_folder(self):
        code, result = self.fixture(entries=[("../procdump64.exe", self.exe), ("Eula.txt", self.eula)])
        self.assertEqual(code, 2)
        self.assertIn("one exact archive entry", result["error"])
        self.assertFalse((self.folder / "procdump64.exe").exists())
        self.assertFalse((self.base / "procdump64.exe").exists())

    def test_06_executable_hash_mismatch_is_rejected(self):
        code, result = self.fixture(mutate=lambda c: c.update(ExeSha256="0" * 64))
        self.assertEqual(code, 2)
        self.assertEqual(result["signatures"], 0)

    def test_07_bad_signature_or_non_microsoft_signer_is_rejected(self):
        for index, (status, signer) in enumerate((("NotSigned", "CN=Microsoft Corporation"), ("Valid", "CN=Other Corporation"))):
            with self.subTest(status=status, signer=signer):
                self.folder = self.base / f"signature{index}"
                self.folder.mkdir()
                code, result = self.fixture(signature=status, signer=signer)
                self.assertEqual(code, 2)
                self.assertEqual(result["signatures"], 1)
                self.assertIn("valid Microsoft", result["error"])
                self.assertFalse((self.folder / "tool-receipt.json").exists())

    def test_08_existing_bin_is_not_overwritten(self):
        (self.folder / "bin").mkdir()
        original = self.folder / "bin/procdump64.exe"
        original.write_bytes(b"preserve")
        code, result = self.fixture()
        self.assertEqual(code, 2)
        self.assertEqual(result["downloads"], 0)
        self.assertEqual(original.read_bytes(), b"preserve")

    def test_09_download_failure_has_no_retry_or_receipt(self):
        code, result = self.fixture(download_error=True)
        self.assertEqual(code, 2)
        self.assertEqual(result["downloads"], 1)
        self.assertEqual(result["signatures"], 0)
        self.assertFalse((self.folder / "tool-receipt.json").exists())

    def test_10_symlink_output_is_rejected(self):
        target = self.folder
        self.folder = self.base / "linked-output"
        try:
            self.folder.symlink_to(target, target_is_directory=True)
        except OSError as exc:
            self.skipTest(str(exc))
        code, result = self.fixture()
        self.assertEqual(code, 2)
        self.assertEqual(result["downloads"], 0)
        self.assertFalse((target / "bin").exists())

    def test_11_repository_identity_guards_with_actual_git(self):
        repository = self.base / "repository"
        repository.mkdir()
        def git(*args):
            return subprocess.check_output(["git", "-C", str(repository), *args], stderr=subprocess.STDOUT, text=True).strip()
        git("init", "-b", "feat/sft-target-loss")
        handoff = repository / "docs/experiment-ledger-and-handoff.md"
        handoff.parent.mkdir()
        handoff.write_text("## Formal state\n\nC347 ACTIVE / NOT YET JUDGED\n\n## History\n", encoding="utf-8")
        git("add", "docs/experiment-ledger-and-handoff.md")
        git("-c", "user.name=FOLD fixture", "-c", "user.email=fixture@example.invalid", "commit", "-m", "Fixture")
        head = git("rev-parse", "HEAD")
        script = self.base / "guard.ps1"
        script.write_text(r'''param($Launcher,$Root,$Head)
. $Launcher
try {Assert-C347ProbeRepository -Root $Root -Head $Head;Write-Output 'GUARD_OK'}
catch {Write-Output $_.Exception.Message;exit 2}
''', encoding="utf-8")
        def check(expected, message, selected_head=head):
            run = subprocess.run([self.pwsh, "-NoLogo", "-NoProfile", "-File", str(script), str(LAUNCHER), str(repository), selected_head],
                                 capture_output=True, text=True, timeout=20)
            self.assertEqual(run.returncode, expected, run.stdout + run.stderr)
            self.assertIn(message, run.stdout)
        check(0, "GUARD_OK")
        check(2, "ExpectedHead mismatch", "0" * 40)
        handoff.write_text(handoff.read_text(encoding="utf-8") + "changed\n", encoding="utf-8")
        check(2, "clean tracked tree")
        handoff.write_text("## Formal state\n\nC348 ACTIVE / NOT YET JUDGED\n\n## History\n", encoding="utf-8")
        git("add", "docs/experiment-ledger-and-handoff.md")
        git("-c", "user.name=FOLD fixture", "-c", "user.email=fixture@example.invalid", "commit", "-m", "Other active fixture")
        check(2, "unique ACTIVE", git("rev-parse", "HEAD"))
        git("branch", "-m", "main")
        check(2, "branch or ExpectedHead mismatch", git("rev-parse", "HEAD"))

    def test_12_python_preflight_failure_retains_report_and_numeric_exit(self):
        script = self.base / "fallback.ps1"
        script.write_text(r'''param($Launcher,$Root,$Folder,$Python)
. $Launcher
$code=Invoke-C347PreparedNativeProbe -Root $Root -Head ('a'*40) -Attempt 'unused' -Folder $Folder -Python $Python
if($code -isnot [int] -or $code -ne 2){throw 'Non-numeric or wrong exit code'}
$report=Get-Content -LiteralPath (Join-Path $Folder 'report.json') -Raw -Encoding UTF8 | ConvertFrom-Json
if($report.status -cne 'PREFLIGHT_FAILED' -or $report.controller_invoked -or $report.test_execution_status -cne 'NOT_STARTED'){throw 'Wrong fallback report'}
if(Test-Path -LiteralPath (Join-Path $Folder 'bin')){throw 'Download began after failed Python preflight'}
Write-Output 'FALLBACK_OK'
''', encoding="utf-8")
        # The nonexistent source paths also force a compile failure if an author
        # happens to use precisely Python3.13.15. No FOLD source is executed.
        for index, executable in enumerate((self.base / "missing-python", Path(sys.executable).resolve())):
            with self.subTest(executable=str(executable)):
                folder = self.base / f"fallback-{index}"
                folder.mkdir()
                p = subprocess.run([self.pwsh, "-NoLogo", "-NoProfile", "-File", str(script), str(LAUNCHER),
                                    str(self.base), str(folder), str(executable)], capture_output=True, text=True, timeout=20)
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertIn("FALLBACK_OK", p.stdout)
                self.assertIn("report_path = ", p.stdout)
                report = json.loads((folder / "report.json").read_bytes())
                self.assertFalse(report["scientific_experiment_executed"])
                self.assertFalse(report["publication_attempted"])


if __name__ == "__main__":
    unittest.main()
