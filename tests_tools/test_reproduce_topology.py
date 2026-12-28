"""Local launcher checks. Never start the topology measurement here."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import reproduce_topology as runner


class ReproductionTests(unittest.TestCase):
    def test_snapshot_isolated_from_checkout_and_crlf_normalized(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "copy"
            target = Path(temp) / "isolated"
            runner.snapshot(runner.ROOT, root)
            for name in runner.FILES:
                path = root / name
                path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
            runner.snapshot(root, target)
            self.assertEqual(len(runner.FILES), 17)
            self.assertTrue((target / "tools/__init__.py").is_file())
            (root / runner.FILES[-1]).write_bytes(b"# modified\n")
            with self.assertRaisesRegex(ValueError, "differs"):
                runner.snapshot(root, Path(temp) / "changed")

    def test_worker_failure_stops_before_later_stages(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(runner, "ROOT", Path(temp)), \
                patch.object(runner, "snapshot"), patch.dict(runner.os.environ), \
                patch.object(runner.subprocess, "run") as child, patch("builtins.print"):
            child.return_value.returncode = 1
            with self.assertRaisesRegex(SystemExit, "tests stopped"):
                runner.reproduce()
            child.assert_called_once()
            self.assertEqual(child.call_args.args[0][-1], "tests")
            self.assertFalse(list(Path(temp).rglob("review.json")))

    def test_record_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "review.json"
            runner.save(path, {"case": 1})
            with self.assertRaises(FileExistsError):
                runner.save(path, {"case": 2})
            self.assertEqual(json.loads(path.read_bytes()), {"case": 1})

    def test_changed_reference_or_omitted_tasks_abort_validation(self):
        groups = runner.GROUPS
        a = {"summary": {g: {"all": {"unit": {"error": {"log_z": {
            "mean": 0.1, "maximum": 0.2}}}}} for g in groups}}
        b = dict(domain=runner.DOMAIN, post_hoc=True, max_marginal_change=0.,
                 absolute_log_z={g: dict(tasks=360, improved=120, worse=240, tied=0,
                                          fixed_mean=0.1, fixed_max=0.2) for g in groups})
        runner.validate_scale(a, b)
        for key, value in (("tasks", 359), ("worse", 239), ("fixed_mean", 0.05), ("fixed_max", 0.8)):
            with patch.dict(b["absolute_log_z"]["core"], {key: value}):
                with self.assertRaises(ValueError):
                    runner.validate_scale(a, b)
