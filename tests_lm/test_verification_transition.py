"""Behavioral controls for a deferred scientific experiment during operations.

These tests use synthetic handoffs. They do not pin a future mutable ACTIVE number.
"""
from __future__ import annotations

from pathlib import Path
import subprocess
import tempfile
import unittest

from tests_lm.test_verification_publication import powershell


ROOT = Path(__file__).resolve().parents[1]
DEFERRED = """# Synthetic control state
## Formal state
C350 ACCEPTED VALID NEGATIVE.
C351 DEFERRED UNEXECUTED / NOT JUDGED.
C352 PREPARED / NOT ACTIVE.
## Operational state
C350-VERIFICATION-BASELINE-1 READY / NOT YET QUALIFIED
post_authoring_review = PASS
## Historical illustration
C351 ACTIVE / NOT YET JUDGED
"""


class TransitionTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="fold-verification-transition-")
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name)
        self.git("init", "-b", "feat/sft-target-loss")
        self.git("config", "user.name", "FOLD fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.autocrlf", "false")
        (self.repo / "tools").mkdir()
        for name in ("invoke_active.ps1", "invoke_active_v2.ps1", "invoke_c351.ps1"):
            (self.repo / "tools" / name).write_bytes((ROOT / "tools" / name).read_bytes())
        (self.repo / "docs").mkdir()
        (self.repo / "docs/experiment-ledger-and-handoff.md").write_text(DEFERRED, encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-m", "fixture")
        self.head = self.git("rev-parse", "HEAD").strip()

    def git(self, *arguments: str) -> str:
        return subprocess.run(["git", "-C", str(self.repo), *arguments], check=True,
                              capture_output=True, encoding="utf-8").stdout

    def invoke(self, script: str, *, expected_head: str | None = None) -> str:
        result = subprocess.run([
            powershell(), "-NoProfile", "-File", str(self.repo / "tools" / script),
            "-ExpectedHead", expected_head or self.head,
        ], capture_output=True, encoding="utf-8", errors="replace", timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("experiment_executed = False", result.stdout)
        self.assertIn("execution_log_publish_attempted = False", result.stdout)
        self.assertFalse((self.repo / "runs").exists())
        self.assertEqual(self.git("status", "--porcelain"), "")
        return result.stdout

    def test_legacy_dispatcher_does_not_resolve_history_as_active(self) -> None:
        output = self.invoke("invoke_active.ps1")
        self.assertIn("invocation_skipped = ACTIVE_EXPERIMENT_UNRESOLVED", output)

    def test_v2_dispatcher_does_not_resolve_operational_id_as_active(self) -> None:
        output = self.invoke("invoke_active_v2.ps1")
        self.assertIn("invocation_skipped = ACTIVE_EXPERIMENT_UNRESOLVED", output)

    def test_direct_c351_launcher_rejects_deferred_state(self) -> None:
        output = self.invoke("invoke_c351.ps1")
        self.assertIn("invocation_skipped = STALE_EXPERIMENT", output)

    def test_direct_c351_launcher_rejects_old_expected_head(self) -> None:
        output = self.invoke("invoke_c351.ps1", expected_head="0" * 40)
        self.assertIn("invocation_skipped = STALE_EXPECTED_HEAD", output)

    def test_multiple_active_tokens_fail_closed(self) -> None:
        handoff = self.repo / "docs/experiment-ledger-and-handoff.md"
        handoff.write_text(DEFERRED.replace(
            "C351 DEFERRED UNEXECUTED / NOT JUDGED.",
            "C351 ACTIVE / NOT YET JUDGED\nC352 ACTIVE / NOT YET JUDGED"), encoding="utf-8")
        self.git("add", "docs/experiment-ledger-and-handoff.md")
        self.git("commit", "-m", "ambiguous fixture")
        self.head = self.git("rev-parse", "HEAD").strip()
        self.assertIn("ACTIVE_EXPERIMENT_UNRESOLVED", self.invoke("invoke_active_v2.ps1"))


if __name__ == "__main__":
    unittest.main()
