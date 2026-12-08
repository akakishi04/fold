"""Exercise the unchanged operational publisher against disposable local Git.

The PowerShell fixture reports controlled canonical URLs for only the two Git
remote-identity queries; every other Git command uses a real local bare remote.
No test contacts GitHub, publishes project evidence, or runs a scientific worker.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PUBLISHER = ROOT / "tools/publish_verification_log.ps1"
HISTORICAL_HEAD = "5ace50aa451bca94f37e4b6438285b66c8b591a6"
QUALIFICATION_ID = "C350-VERIFICATION-BASELINE-1"
PREFIX = "docs/verification-run-logs/c350-baseline"
CANONICAL_ORIGIN = "https://github.com/akakishi04/fold.git"


def powershell() -> str:
    executable = os.environ.get("FOLD_TEST_PWSH") or shutil.which("pwsh") or shutil.which("pwsh.exe")
    if not executable:
        raise RuntimeError("PowerShell Core is required; set FOLD_TEST_PWSH for author checks")
    return executable


class PublicationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="fold-verification-publication-")
        self.addCleanup(self.temporary.cleanup)
        base = Path(self.temporary.name)
        self.repo = base / "work"
        self.repo.mkdir()
        self.remote = base / "akakishi04/fold.git"
        self.remote.parent.mkdir()
        self.wrapper = base / "fixture-transport.ps1"
        self.wrapper.write_text(r'''param(
    [string]$Publisher, [string]$LogPath, [string]$InvocationHead,
    [string]$FetchOrigin, [string]$PushOrigin
)
$ErrorActionPreference = 'Stop'
$global:FoldFixtureGit = (Get-Command git -CommandType Application | Select-Object -First 1).Source
$global:FoldFixtureFetch = $FetchOrigin
$global:FoldFixturePush = $PushOrigin
function global:git {
    if (($args -join ' ') -ceq 'remote get-url --all origin') {
        Write-Output $global:FoldFixtureFetch
        $global:LASTEXITCODE = 0
    }
    elseif (($args -join ' ') -ceq 'remote get-url --push --all origin') {
        Write-Output $global:FoldFixturePush
        $global:LASTEXITCODE = 0
    }
    else {
        & $global:FoldFixtureGit @args
        $global:LASTEXITCODE = $LASTEXITCODE
    }
}
& $Publisher -LogPath $LogPath -InvocationHead $InvocationHead
''', encoding="utf-8")
        subprocess.run(["git", "init", "--bare", str(self.remote)], check=True, capture_output=True)
        self.git("init", "-b", "feat/sft-target-loss")
        self.git("config", "user.name", "FOLD fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "commit.gpgsign", "false")
        self.git("remote", "add", "origin", self.remote.as_posix())
        (self.repo / "tools").mkdir()
        shutil.copyfile(PUBLISHER, self.repo / "tools" / PUBLISHER.name)
        (self.repo / ".gitignore").write_text("runs/\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-m", "fixture")
        self.head = self.git("rev-parse", "HEAD").strip()
        (self.repo / "runs/qualification").mkdir(parents=True)
        self.log = self.repo / "runs/qualification/qualification.log"

    def git(self, *arguments: str) -> str:
        return subprocess.run(["git", "-C", str(self.repo), *arguments], check=True,
                              capture_output=True, encoding="utf-8").stdout

    def log_bytes(self, status: str = "PASS", *, newline: str = "\n") -> bytes:
        lines = [
            f"qualification_id = {QUALIFICATION_ID}",
            f"qualification_invocation_head = {self.head}",
            f"historical_source_head = {HISTORICAL_HEAD}",
            "scientific_training_requested = False",
            "regression_progress = fixture only",
        ]
        if status != "INCOMPLETE":
            lines += [f'qualification_status = "{status}"',
                      "qualification_execution_valid = " + ("true" if status == "PASS" else "false")]
        return (newline.join(lines) + newline).encode("utf-8")

    def publish(self, *, log: Path | None = None, head: str | None = None,
                fetch_origin: str = CANONICAL_ORIGIN,
                push_origin: str = CANONICAL_ORIGIN) -> subprocess.CompletedProcess[str]:
        return subprocess.run([
            powershell(), "-NoProfile", "-File", str(self.wrapper),
            "-Publisher", str(self.repo / "tools" / PUBLISHER.name),
            "-LogPath", str(log or self.log), "-InvocationHead", head or self.head,
            "-FetchOrigin", fetch_origin, "-PushOrigin", push_origin,
        ], capture_output=True, encoding="utf-8", errors="replace", timeout=45)

    def assert_rejected_without_publication(self, result: subprocess.CompletedProcess[str], reason: str) -> None:
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(reason, result.stdout + result.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD").strip(), self.head)
        self.assertFalse((self.repo / PREFIX / "latest.log").exists())
        self.assertFalse((self.repo / PREFIX / "latest.json").exists())

    def test_pass_publishes_only_text_evidence_and_keeps_acceptance_pending(self) -> None:
        original = self.log_bytes(newline="\r\n")
        self.log.write_bytes(original)
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        metadata = json.loads((self.repo / PREFIX / "latest.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["schema"], "fold-verification-run-log-v1")
        self.assertEqual(metadata["invocation_head"], self.head)
        self.assertEqual(metadata["historical_source_head"], HISTORICAL_HEAD)
        self.assertEqual(metadata["log_sha256"], hashlib.sha256(original).hexdigest())
        self.assertEqual(metadata["log_bytes"], len(original))
        normalized = original.replace(b"\r\n", b"\n")
        self.assertEqual(metadata["normalized_lf_log_sha256"], hashlib.sha256(normalized).hexdigest())
        self.assertEqual(metadata["normalized_lf_log_bytes"], len(normalized))
        self.assertEqual(metadata["reported_status"], "PASS")
        self.assertTrue(metadata["reported_execution_valid"])
        self.assertEqual(metadata["acceptance_status"], "NOT_YET_REVIEWED")
        self.assertFalse(metadata["scientific_training_requested"])
        self.assertEqual((self.repo / PREFIX / "latest.log").read_bytes(), original)
        self.assertEqual(self.git("rev-parse", "HEAD^").strip(), self.head)
        self.assertEqual(set(self.git("diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD").splitlines()),
                         {f"{PREFIX}/latest.log", f"{PREFIX}/latest.json"})
        remote_head = subprocess.run(["git", "--git-dir", str(self.remote), "rev-parse", "refs/heads/feat/sft-target-loss"],
                                     check=True, capture_output=True, encoding="utf-8").stdout.strip()
        self.assertEqual(remote_head, self.git("rev-parse", "HEAD").strip())

    def test_failure_is_publishable_without_becoming_qualified(self) -> None:
        self.log.write_bytes(self.log_bytes("FAIL"))
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        metadata = json.loads((self.repo / PREFIX / "latest.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["reported_status"], "FAIL")
        self.assertFalse(metadata["reported_execution_valid"])

    def test_interrupted_attempt_is_published_as_incomplete(self) -> None:
        self.log.write_bytes(self.log_bytes("INCOMPLETE"))
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        metadata = json.loads((self.repo / PREFIX / "latest.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["reported_status"], "INCOMPLETE")
        self.assertFalse(metadata["reported_execution_valid"])

    def test_stale_head_cannot_publish(self) -> None:
        self.log.write_bytes(self.log_bytes())
        self.assert_rejected_without_publication(self.publish(head="0" * 40), "Invocation HEAD changed")

    def test_log_from_another_execution_cannot_publish(self) -> None:
        self.log.write_bytes(self.log_bytes().replace(self.head.encode(), b"0" * 40))
        self.assert_rejected_without_publication(self.publish(), "Verification log identity mismatch")

    def test_dirty_tracked_tree_cannot_publish(self) -> None:
        self.log.write_bytes(self.log_bytes())
        with (self.repo / ".gitignore").open("a", encoding="utf-8") as stream:
            stream.write("other/\n")
        self.assert_rejected_without_publication(self.publish(), "Tracked tree must be clean")

    def test_non_utf8_cannot_publish(self) -> None:
        self.log.write_bytes(self.log_bytes() + b"\xff")
        self.assert_rejected_without_publication(self.publish(), "GetString")

    def test_log_outside_runs_cannot_publish(self) -> None:
        outside = self.repo.parent / "outside.log"
        outside.write_bytes(self.log_bytes())
        self.assert_rejected_without_publication(self.publish(log=outside), "Only a log under")

    def test_conflicting_training_declarations_cannot_publish(self) -> None:
        self.log.write_bytes(self.log_bytes() + b"scientific_training_requested = True\n")
        self.assert_rejected_without_publication(self.publish(), "incompatible scientific training declaration")

    def assert_incomplete_after(self, declaration: bytes) -> None:
        self.log.write_bytes(self.log_bytes() + declaration)
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        metadata = json.loads((self.repo / PREFIX / "latest.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["reported_status"], "INCOMPLETE")
        self.assertFalse(metadata["reported_execution_valid"])

    def test_ambiguous_terminal_status_is_not_pass(self) -> None:
        self.assert_incomplete_after(b'qualification_status = "FAIL"\n')

    def test_unknown_terminal_status_is_not_ignored(self) -> None:
        self.assert_incomplete_after(b'qualification_status = "INVALID"\n')

    def test_conflicting_capitalized_validity_is_not_ignored(self) -> None:
        self.assert_incomplete_after(b'qualification_execution_valid = False\n')

    def test_malformed_validity_is_not_ignored(self) -> None:
        self.assert_incomplete_after(b'qualification_execution_valid = falsex\n')

    def test_empty_identity_declaration_is_not_ignored(self) -> None:
        self.log.write_bytes(self.log_bytes() + b'qualification_id = \n')
        self.assert_rejected_without_publication(self.publish(), "Verification log identity mismatch")

    def test_destination_link_is_rejected_before_any_external_write(self) -> None:
        outside = self.repo.parent / "outside-destination"
        outside.mkdir()
        link = self.repo / PREFIX
        link.parent.mkdir(parents=True)
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(outside)],
                           check=True, capture_output=True)
            self.addCleanup(link.rmdir)
        else:
            link.symlink_to(outside, target_is_directory=True)
            self.addCleanup(link.unlink)
        self.log.write_bytes(self.log_bytes())
        self.assert_rejected_without_publication(self.publish(), "publication directory must not contain a link")
        self.assertEqual(list(outside.iterdir()), [])

    def test_wrong_fetch_host_with_matching_repository_suffix_is_rejected(self) -> None:
        self.log.write_bytes(self.log_bytes())
        self.assert_rejected_without_publication(
            self.publish(fetch_origin="https://example.invalid/akakishi04/fold.git"),
            "Unexpected repository fetch origin")

    def test_different_effective_push_destination_is_rejected(self) -> None:
        self.log.write_bytes(self.log_bytes())
        self.assert_rejected_without_publication(
            self.publish(push_origin="https://github.com/akakishi04/other.git"),
            "Unexpected repository push origin")


if __name__ == "__main__":
    unittest.main()
