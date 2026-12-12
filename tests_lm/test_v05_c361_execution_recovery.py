"""R1 recovery guards using immutable public R0 bytes and invented local state.

No test reads a user's retained attempt, learned weights or corpus. The public
failure comes from its immutable Git publication; changing a later latest.log
must not invalidate this regression suite. Filesystem link metadata is injected
so the refusal checks also run on Windows without symlink creation privileges.
"""
from __future__ import annotations

from contextlib import contextmanager
import copy
import hashlib
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fold_lm.v05_benchmarks import c361_precision_evidence as evidence
from tools import c361_execution as execution


PUBLICATION = "c5b8f9ea0fa8ec009f01af8591be73f56c5a71db"
R0_HEAD = "2da8e70326fab601067cd9a29102fe0db383b13b"
INVENTED_R1_HEAD = "7" * 40
OLD_REGISTRATION = "docs/c361-execution-registration.json"


class C361ExecutionRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Path(__file__).resolve().parents[1]
        cls.tree = execution.b.tree_blobs(cls.repo, PUBLICATION)
        names = (execution.R0_LOG_PATH, execution.R0_METADATA_PATH, OLD_REGISTRATION)
        cls.published = {name: subprocess.check_output(
            ["git", "-C", str(cls.repo), "show", PUBLICATION + ":" + name]) for name in names}
        cls.real_git = execution.b.git

    @contextmanager
    def publication_fixture(self):
        """Real immutable publication bytes; only the checkout location is virtual."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            for name in (execution.R0_LOG_PATH, execution.R0_METADATA_PATH):
                path = root / name; path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(self.published[name])
            tree = dict(self.tree)

            def git_in_real_checkout(_root, *arguments):
                return type(self).real_git(self.repo, *arguments)

            with patch.object(execution.b, "git", side_effect=git_in_real_checkout), \
                 patch.object(execution.b, "tree_blobs", return_value=tree):
                yield root, tree

    @contextmanager
    def retained_fixture(self):
        with self.publication_fixture() as (root, tree):
            folder = root / "runs" / (execution.R0_RUN_PREFIX + "a" * 32)
            folder.mkdir(parents=True)
            marker = root / execution.R0_ATTEMPT_DIRECTORY / (R0_HEAD + ".json")
            marker.parent.mkdir()
            record = dict(schema="fold-c361-attempt-v1", invocation_head=R0_HEAD,
                experiment_id="C361-v5f-frozen-precision-runtime",
                folder=folder.relative_to(root).as_posix(), automatic_retry=False)
            marker.write_bytes(execution.b.canonical_bytes(record))
            log = folder / "execution.log"
            log.write_bytes(self.published[execution.R0_LOG_PATH].replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            context = folder / "context.json"
            context.write_bytes(execution.b.canonical_bytes(dict(schema="invented-retained-context",
                invocation_head=R0_HEAD, software_fixture=True)))
            # The actual native context is not public. Only this digest is
            # substituted; all supplied bytes are hashed by the real verifier.
            with patch.object(execution, "R0_CONTEXT_SHA", execution.b.sha256_file(context)):
                yield root, tree, folder, marker, log, context

    def test_immutable_public_failure_is_authenticated_and_never_a_scientific_result(self):
        with self.publication_fixture() as (root, _tree):
            reads = []

            def observed_hash(path):
                reads.append(Path(path).relative_to(root).as_posix())
                return execution.b.sha256_file(path)

            result = execution.invalid_publication(root, PUBLICATION, observed_hash)
            self.assertEqual(reads, [execution.R0_LOG_PATH, execution.R0_METADATA_PATH])
            self.assertEqual(result, dict(execution_head=R0_HEAD, publication_head=PUBLICATION,
                execution_log_sha256="1ef2de5fea63655bdfd099e6a55e0cbe065d76b5c0a7d93b3e40e844fda18cf3",
                execution_log_bytes=53982,
                context_sha256="88074497788da798275547a183ba77a3eb5affdb7080cf1ffbb4f43182849e86",
                status="INVALID ATTEMPT", scientific_status="NOT JUDGED"))

    def test_public_failure_rejects_missing_modified_blob_and_changed_read(self):
        for change in ("missing-log", "modified-log", "wrong-tree-blob", "changed-hash-read"):
            with self.subTest(change=change), self.publication_fixture() as (root, tree):
                log = root / execution.R0_LOG_PATH
                if change == "missing-log":
                    log.unlink()
                elif change == "modified-log":
                    log.write_bytes(log.read_bytes() + b"extra\n")
                elif change == "wrong-tree-blob":
                    tree[execution.R0_LOG_PATH] = "0" * 40
                hash_file = (lambda _path: "0" * 64) if change == "changed-hash-read" else execution.b.sha256_file
                with self.assertRaises(ValueError):
                    execution.invalid_publication(root, PUBLICATION, hash_file)

    def test_authenticated_publication_still_requires_exact_invalid_failure_semantics(self):
        """Rebind invented changed bytes to isolate semantic checks from hashing."""
        for change in ("valid-flag", "duplicate-invalid-flag", "wrong-exception", "wrong-metadata"):
            with self.subTest(change=change), self.publication_fixture() as (root, tree):
                raw = self.published[execution.R0_LOG_PATH].replace(b"\r\n", b"\n")
                if change == "valid-flag":
                    raw = raw.replace(b"run_execution_valid = false", b"run_execution_valid = true")
                elif change == "duplicate-invalid-flag":
                    raw += b"run_execution_valid = false\n"
                elif change == "wrong-exception":
                    raw = raw.replace(b"AttributeError: module 'torch.backends.cudnn.rnn' has no attribute 'fp32_precision'",
                                      b"RuntimeError: invented different failure")
                native = raw.replace(b"\n", b"\r\n")
                native_sha = hashlib.sha256(native).hexdigest()
                meta = dict(schema="fold-experiment-run-log-v1", experiment_id="C361",
                            execution_head=R0_HEAD, log_sha256=native_sha, log_bytes=len(native))
                if change == "wrong-metadata":
                    meta["experiment_id"] = "C360"
                metadata = execution.b.canonical_bytes(meta)
                (root / execution.R0_LOG_PATH).write_bytes(raw)
                (root / execution.R0_METADATA_PATH).write_bytes(metadata)
                tree[execution.R0_LOG_PATH] = execution.b.git_blob(raw)
                tree[execution.R0_METADATA_PATH] = execution.b.git_blob(metadata)
                with patch.multiple(execution, R0_LOG_BLOB=tree[execution.R0_LOG_PATH],
                        R0_METADATA_BLOB=tree[execution.R0_METADATA_PATH], R0_LOG_SHA=native_sha,
                        R0_LOG_BYTES=len(native)), self.assertRaisesRegex(ValueError, "invalid publication identity"):
                    execution.invalid_publication(root, PUBLICATION)

    def test_retained_attempt_binds_marker_native_log_context_and_preserves_bytes(self):
        with self.retained_fixture() as (root, _tree, _folder, marker, log, context):
            before = {path: path.read_bytes() for path in (marker, log, context)}
            observed = []

            def hash_file(path):
                observed.append(Path(path))
                return execution.b.sha256_file(path)

            result = execution.retained_invalid_attempt(root, PUBLICATION, hash_file)
            self.assertEqual(set(result), {"publication", "marker", "log", "context"})
            self.assertEqual(result["publication"]["status"], "INVALID ATTEMPT")
            for key, path in (("marker", marker), ("log", log), ("context", context)):
                self.assertEqual(result[key], dict(path=path.relative_to(root).as_posix(),
                    role="retained-invalid-r0-" + key, bytes=len(before[path]),
                    sha256=hashlib.sha256(before[path]).hexdigest()))
                self.assertIn(path, observed)
                self.assertEqual(path.read_bytes(), before[path])
            self.assertEqual(result["publication"]["context_sha256"], result["context"]["sha256"])

    def test_retained_attempt_rejects_marker_redirection_and_extra_attempts(self):
        changes = dict(schema="fold-c361-attempt-v2", invocation_head="1" * 40,
            experiment_id="C360", folder="../outside", automatic_retry=True, unknown="extra")
        for key, value in changes.items():
            with self.subTest(key=key), self.retained_fixture() as (root, _tree, _folder, marker, _log, _context):
                record = execution.b.read_json(marker); record[key] = value
                marker.write_bytes(execution.b.canonical_bytes(record))
                with self.assertRaises(ValueError):
                    execution.retained_invalid_attempt(root, PUBLICATION)
        for change in ("extra-attempt", "r1-folder", "other-r0-folder"):
            with self.subTest(change=change), self.retained_fixture() as (root, _tree, _folder, marker, _log, _context):
                if change == "extra-attempt":
                    (marker.parent / ("2" * 40 + ".json")).write_bytes(b"{}")
                else:
                    record = execution.b.read_json(marker)
                    prefix = execution.RUN_PREFIX if change == "r1-folder" else execution.R0_RUN_PREFIX
                    record["folder"] = "runs/" + prefix + "b" * 32
                    marker.write_bytes(execution.b.canonical_bytes(record))
                with self.assertRaises(ValueError):
                    execution.retained_invalid_attempt(root, PUBLICATION)

    def test_retained_attempt_rejects_missing_changed_or_post_measurement_files(self):
        for change in ("missing-marker", "missing-log", "missing-context", "changed-log", "changed-context",
                       "science", "summary.json", "job-00.log", "job-00.json", "job-00"):
            with self.subTest(change=change), self.retained_fixture() as (root, _tree, folder, marker, log, context):
                files = {"marker": marker, "log": log, "context": context}
                if change.startswith("missing-"):
                    files[change.removeprefix("missing-")].unlink()
                elif change.startswith("changed-"):
                    path = files[change.removeprefix("changed-")]
                    raw = path.read_bytes(); path.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
                elif change in ("science", "job-00"):
                    (folder / change).mkdir()
                else:
                    (folder / change).write_bytes(b"invented measurement output")
                with self.assertRaises(ValueError):
                    execution.retained_invalid_attempt(root, PUBLICATION)

    def test_retained_attempt_rejects_links_including_dangling_output_paths(self):
        for name in ("runs", "marker-directory", "marker", "folder", "log", "context", "science", "summary.json"):
            with self.subTest(link=name), self.retained_fixture() as (root, _tree, folder, marker, log, context):
                paths = {"runs": root / "runs", "marker-directory": marker.parent, "marker": marker,
                         "folder": folder, "log": log, "context": context,
                         "science": folder / "science", "summary.json": folder / "summary.json"}
                linked = paths[name]
                real_is_symlink = Path.is_symlink

                def has_link(path):
                    return path == linked or real_is_symlink(path)

                with patch.object(Path, "is_symlink", autospec=True, side_effect=has_link), self.assertRaises(ValueError):
                    execution.retained_invalid_attempt(root, PUBLICATION)

    def test_r1_reservation_is_separate_exclusive_and_preserves_r0(self):
        with patch.multiple(execution, REVISION="C361-R1", RUN_PREFIX=execution.R1_RUN_PREFIX,
                            ATTEMPT_DIRECTORY=execution.R1_ATTEMPT_DIRECTORY, INVALID_PREDECESSOR=PUBLICATION), \
             self.retained_fixture() as (root, _tree, old_folder, old_marker, log, context):
            execution.retained_invalid_attempt(root, PUBLICATION)
            old_bytes = {path: path.read_bytes() for path in (old_marker, log, context)}
            folder = root / "runs" / (execution.RUN_PREFIX + "b" * 32)
            with self.assertRaises(ValueError):
                execution.folder_contract(root, old_folder)
            record = execution.claim_attempt(root, INVENTED_R1_HEAD, folder)
            execution.check_attempt(root, INVENTED_R1_HEAD, folder)
            self.assertEqual(record, dict(schema="fold-c361-attempt-v2", invocation_head=INVENTED_R1_HEAD,
                experiment_id="C361-v5f-frozen-precision-runtime", execution_revision="C361-R1",
                invalid_predecessor=PUBLICATION, folder=folder.relative_to(root).as_posix(), automatic_retry=False))
            self.assertNotEqual(execution.attempt_path(root, INVENTED_R1_HEAD).parent, old_marker.parent)
            for path, raw in old_bytes.items():
                self.assertEqual(path.read_bytes(), raw)
            for head, suffix in ((INVENTED_R1_HEAD, "b"), ("8" * 40, "c")):
                with self.assertRaisesRegex(ValueError, "already used"):
                    execution.claim_attempt(root, head, root / "runs" / (execution.RUN_PREFIX + suffix * 32))
            marker = execution.attempt_path(root, INVENTED_R1_HEAD)
            for key, wrong in (("execution_revision", "C361-R0"), ("invalid_predecessor", "0" * 40)):
                changed = copy.deepcopy(record); changed[key] = wrong
                marker.write_bytes(execution.b.canonical_bytes(changed))
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "binding"):
                    execution.check_attempt(root, INVENTED_R1_HEAD, folder)
            for path, raw in old_bytes.items():
                self.assertEqual(path.read_bytes(), raw)

    def test_preflight_requires_retained_failure_before_a_new_attempt_can_be_reserved(self):
        with self.retained_fixture() as (root, _tree, _old_folder, marker, _log, _context):
            marker.unlink()
            identity = {"software_fixture": True}
            certificate = root / execution.CERTIFICATE_PATH
            certificate.parent.mkdir(parents=True)
            certificate.write_bytes(execution.b.canonical_bytes(dict(runtime=dict(identity=identity))))
            folder = root / "runs" / (execution.RUN_PREFIX + "b" * 32)
            with patch.object(execution, "active_guard", return_value=PUBLICATION), \
                 patch.object(execution.b, "native_runtime_identity", return_value=identity), \
                 patch.object(execution, "sys", SimpleNamespace(executable=str(root / ".venv-py31315/Scripts/python.exe"))), \
                 patch.object(execution, "CERTIFICATE_SHA", execution.b.sha256_file(certificate)), \
                 patch.object(execution.b, "validate_certificate"), \
                 patch.object(execution, "accepted_parent"), patch.object(execution, "direct_inputs"), \
                 patch.object(execution, "retained_recovery_attempts", side_effect=execution.retained_invalid_attempt), \
                 self.assertRaisesRegex(ValueError, "missing protected file"):
                execution.preflight(root, PUBLICATION, folder)
            self.assertFalse(folder.exists())
            self.assertFalse((root / execution.ATTEMPT_DIRECTORY).exists())

    def test_scientific_specification_and_original_registration_remain_exact_r0(self):
        original = execution.b.strict_loads(self.published[OLD_REGISTRATION].decode("utf-8"))
        self.assertEqual(original["revision"], "C361-R0")
        self.assertEqual(original["science"], evidence.specification())
        self.assertEqual(execution.b.digest(original),
                         "d2e0eef4c401be898c5d117a15f6f67ee3416c0e525efa4396f7f34757dcf7cc")
        paths = (OLD_REGISTRATION, "fold_lm/v05_benchmarks/c361_precision_evidence.py",
                 "fold_lm/v05_benchmarks/model_c361_precision_bridge.py")
        for name in paths:
            with self.subTest(path=name):
                actual = (self.repo / name).read_bytes().replace(b"\r\n", b"\n")
                self.assertEqual(execution.b.git_blob(actual), self.tree[name])


if __name__ == "__main__":
    unittest.main()
