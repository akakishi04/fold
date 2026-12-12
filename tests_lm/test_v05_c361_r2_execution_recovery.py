"""R2 lineage checks: immutable public failures and invented private contexts.

These fixtures never read retained user runs, weights, or corpus. Git reads use
the two immutable publications. Private context hashes and the authenticated
carrier's matching descriptors are replaced only for local-file guard tests.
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


R0_PUBLICATION = "c5b8f9ea0fa8ec009f01af8591be73f56c5a71db"
R1_PUBLICATION = "3d6e0758b52e2c90dcaa16ffd04367ce0615dca4"
R0_HEAD = "2da8e70326fab601067cd9a29102fe0db383b13b"
R1_HEAD = "bcd9dfb94758a8e244bdb08db24f6ac28166733e"
R2_FIXTURE_HEAD = "7" * 40
R0_REGISTRATION = "docs/c361-execution-registration.json"
R1_REGISTRATION = "docs/c361-r1-execution-registration.json"


def native_bytes(raw):
    return raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")


def one_record(raw, key):
    prefix = key.encode("utf-8") + b" = "
    matches = [line[len(prefix):] for line in raw.splitlines() if line.startswith(prefix)]
    if len(matches) != 1:
        raise AssertionError("fixture requires one record: " + key)
    return execution.b.strict_loads(matches[0].decode("utf-8"))


def replace_record(raw, key, change):
    prefix = key.encode("utf-8") + b" = "
    value = one_record(raw, key)
    change(value)
    replaced = prefix + execution.b.canonical_bytes(value).rstrip(b"\n")
    return b"\n".join(replaced if line.startswith(prefix) else line for line in raw.splitlines()) + b"\n"


class C361R2ExecutionRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Path(__file__).resolve().parents[1]
        cls.real_check_output = subprocess.check_output
        cls.r1_tree = execution.b.tree_blobs(cls.repo, R1_PUBLICATION)
        names = (execution.R1_LOG_PATH, execution.R1_METADATA_PATH, R0_REGISTRATION, R1_REGISTRATION)
        cls.r1_bytes = {name: subprocess.check_output(
            ["git", "-C", str(cls.repo), "show", R1_PUBLICATION + ":" + name]) for name in names}
        cls.r0_log = subprocess.check_output(
            ["git", "-C", str(cls.repo), "show", R0_PUBLICATION + ":" + execution.R0_LOG_PATH])
        cls.published_r0 = one_record(cls.r1_bytes[execution.R1_LOG_PATH], "c361_r1_recovery")

    @contextmanager
    def public_fixture(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            for name, raw in self.r1_bytes.items():
                path = root / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)

            def read_git_from_actual_checkout(command, *args, **kwargs):
                command = list(command)
                if command[:2] == ["git", "-C"] and Path(command[2]).resolve() == root:
                    if command[3] not in {"merge-base", "ls-tree", "show"}:
                        raise AssertionError("recovery fixture permits only Git reads")
                    command[2] = str(self.repo)
                return type(self).real_check_output(command, *args, **kwargs)

            with patch.object(execution.subprocess, "check_output", side_effect=read_git_from_actual_checkout):
                yield root

    @contextmanager
    def retained_fixture(self):
        with self.public_fixture() as root:
            published = execution.invalid_r1_publication(root, R1_PUBLICATION)
            r0 = copy.deepcopy(self.published_r0)
            r0_folder = (root / r0["context"]["path"]).parent
            r0_folder.mkdir(parents=True)
            marker0 = root / r0["marker"]["path"]; marker0.parent.mkdir(parents=True)
            marker0.write_bytes(execution.b.canonical_bytes(dict(schema="fold-c361-attempt-v1",
                invocation_head=R0_HEAD, experiment_id="C361-v5f-frozen-precision-runtime",
                folder=r0_folder.relative_to(root).as_posix(), automatic_retry=False)))
            log0 = root / r0["log"]["path"]; log0.write_bytes(native_bytes(self.r0_log))
            context0 = root / r0["context"]["path"]
            context0.write_bytes(execution.b.canonical_bytes(dict(invocation_head=R0_HEAD, invented=True)))
            r0_context_sha = execution.b.sha256_file(context0)
            r0["context"].update(bytes=context0.stat().st_size, sha256=r0_context_sha)
            r0["publication"]["context_sha256"] = r0_context_sha

            r1_folder = root / "runs" / (execution.R1_RUN_PREFIX + "b" * 32)
            r1_folder.mkdir(parents=True)
            marker1 = root / execution.R1_ATTEMPT_DIRECTORY / (R1_HEAD + ".json")
            marker1.parent.mkdir(parents=True)
            marker1.write_bytes(execution.b.canonical_bytes(dict(schema="fold-c361-attempt-v2",
                invocation_head=R1_HEAD, experiment_id="C361-v5f-frozen-precision-runtime",
                execution_revision="C361-R1", invalid_predecessor=R0_PUBLICATION,
                folder=r1_folder.relative_to(root).as_posix(), automatic_retry=False)))
            log1 = r1_folder / "execution.log"; log1.write_bytes(native_bytes(self.r1_bytes[execution.R1_LOG_PATH]))
            context1 = r1_folder / "context.json"
            context1.write_bytes(execution.b.canonical_bytes(dict(invocation_head=R1_HEAD,
                recovery=r0, invented=True)))
            r1_context_sha = execution.b.sha256_file(context1)
            published["retained_r0"] = r0
            published["publication"]["context_sha256"] = r1_context_sha
            files = dict(r0=dict(marker=marker0, log=log0, context=context0),
                         r1=dict(marker=marker1, log=log1, context=context1))
            with patch.multiple(execution, R0_CONTEXT_SHA=r0_context_sha, R1_CONTEXT_SHA=r1_context_sha), \
                 patch.object(execution, "invalid_r1_publication", return_value=published), \
                 patch.object(execution, "invalid_publication", side_effect=AssertionError("R0 must use immutable Git")):
                yield root, files, published

    def test_historical_r0_uses_git_objects_after_latest_has_advanced(self):
        with self.public_fixture() as root:
            with patch.object(execution.b, "regular_path", side_effect=AssertionError("no current-latest read")):
                result = execution.historical_invalid_publication(root, R1_PUBLICATION)
                (root / execution.R1_LOG_PATH).write_bytes(b"later unrelated latest log")
                repeated = execution.historical_invalid_publication(root, R1_PUBLICATION)
            self.assertEqual(result, self.published_r0["publication"])
            self.assertEqual(repeated, result)
            self.assertEqual(result["scientific_status"], "NOT JUDGED")
            with patch.object(execution, "R0_LOG_BLOB", "0" * 40), self.assertRaises(ValueError):
                execution.historical_invalid_publication(root, R1_PUBLICATION)

    def test_actual_r1_publication_binds_invalid_identity_and_retained_r0(self):
        with self.public_fixture() as root:
            reads = []

            def hash_file(path):
                reads.append(Path(path).relative_to(root).as_posix())
                return execution.b.sha256_file(path)

            result = execution.invalid_r1_publication(root, R1_PUBLICATION, hash_file)
            self.assertEqual(reads, [execution.R1_LOG_PATH, execution.R1_METADATA_PATH])
            self.assertEqual(result["publication"], dict(execution_head=R1_HEAD, publication_head=R1_PUBLICATION,
                execution_log_sha256="2fab7f07399b194fa5ffa1c6bea781d57304a4dea6098ad2858579216471d1c0",
                execution_log_bytes=15634,
                context_sha256="a288b646adebea751d468e3d385ce1ce6ed41aa6c6684d31d30b1822db47a8c5",
                status="INVALID ATTEMPT", scientific_status="NOT JUDGED"))
            self.assertEqual(result["retained_r0"], self.published_r0)
            self.assertEqual(result["retained_r0"]["publication"],
                             execution.historical_invalid_publication(root, R1_PUBLICATION))

    def test_r1_publication_rejects_missing_modified_blob_or_hash_evidence(self):
        for change in ("missing", "changed-log", "changed-meta", "wrong-blob", "read-hash"):
            with self.subTest(change=change), self.public_fixture() as root:
                log = root / execution.R1_LOG_PATH
                if change == "missing": log.unlink()
                elif change == "changed-log": log.write_bytes(log.read_bytes() + b"extra\n")
                elif change == "changed-meta": (root / execution.R1_METADATA_PATH).write_bytes(b"{}\n")
                tree = dict(self.r1_tree)
                if change == "wrong-blob": tree[execution.R1_LOG_PATH] = "0" * 40
                hash_file = (lambda _path: "0" * 64) if change == "read-hash" else execution.b.sha256_file
                with patch.object(execution.b, "tree_blobs", return_value=tree), self.assertRaises(ValueError):
                    execution.invalid_r1_publication(root, R1_PUBLICATION, hash_file)

    def test_r1_semantic_failure_checks_survive_rebound_hashes(self):
        changes = ("valid", "duplicate-invalid", "assert-count", "wrong-test", "phase", "context", "exit",
                   "duplicate-recovery", "scientific-result", "metadata")
        group = execution.b.strict_loads(self.r1_bytes[R1_REGISTRATION].decode("utf-8"))["tests"][0]
        for change in changes:
            with self.subTest(change=change), self.public_fixture() as root:
                raw = self.r1_bytes[execution.R1_LOG_PATH].replace(b"\r\n", b"\n")
                if change == "valid": raw = raw.replace(b"run_execution_valid = false", b"run_execution_valid = true")
                elif change == "duplicate-invalid": raw += b"run_execution_valid = false\n"
                elif change == "assert-count": raw = raw.replace(b"    assert not torch.cuda.is_initialized()", b"    pass", 1)
                elif change == "wrong-test": raw = raw.replace(group["test_ids"][0].encode(), b"invented.Wrong.test_id")
                elif change == "phase": raw = replace_record(raw, "c361_phase", lambda value: value.update(count=3))
                elif change == "context": raw = replace_record(raw, "c361_context", lambda value: value.update(sha256="0" * 64))
                elif change == "exit": raw = replace_record(raw, "c361_process_exit", lambda value: value.update(exit_code=0))
                elif change == "duplicate-recovery":
                    raw += b"c361_r1_recovery = " + execution.b.canonical_bytes(self.published_r0)
                elif change == "scientific-result": raw += b'scientific_status = "PASS"\n'
                native = native_bytes(raw); sha = hashlib.sha256(native).hexdigest()
                metadata = dict(schema="fold-experiment-run-log-v1", experiment_id="C361",
                    execution_head=R0_HEAD if change == "metadata" else R1_HEAD, log_sha256=sha, log_bytes=len(native))
                meta = execution.b.canonical_bytes(metadata)
                (root / execution.R1_LOG_PATH).write_bytes(raw); (root / execution.R1_METADATA_PATH).write_bytes(meta)
                tree = dict(self.r1_tree)
                tree[execution.R1_LOG_PATH] = execution.b.git_blob(raw)
                tree[execution.R1_METADATA_PATH] = execution.b.git_blob(meta)
                with patch.multiple(execution, R1_LOG_SHA=sha, R1_LOG_BYTES=len(native),
                        R1_LOG_BLOB=tree[execution.R1_LOG_PATH], R1_METADATA_BLOB=tree[execution.R1_METADATA_PATH]), \
                     patch.object(execution.b, "tree_blobs", return_value=tree), self.assertRaises(ValueError):
                    execution.invalid_r1_publication(root, R1_PUBLICATION)

    def test_both_retained_attempts_use_real_hashes_without_mutation(self):
        with self.retained_fixture() as (root, files, published):
            before = {path: path.read_bytes() for record in files.values() for path in record.values()}
            observed = []

            def hash_file(path):
                observed.append(Path(path))
                return execution.b.sha256_file(path)

            result = execution.retained_recovery_attempts(root, R1_PUBLICATION, hash_file)
            self.assertEqual(set(result), {"r0", "r1"})
            self.assertEqual(result["r0"], published["retained_r0"])
            for revision, record in files.items():
                for key, path in record.items():
                    self.assertEqual(result[revision][key], dict(path=path.relative_to(root).as_posix(),
                        role="retained-invalid-" + revision + "-" + key,
                        bytes=len(before[path]), sha256=hashlib.sha256(before[path]).hexdigest()))
                    self.assertIn(path, observed); self.assertEqual(path.read_bytes(), before[path])
                self.assertEqual(result[revision]["publication"]["status"], "INVALID ATTEMPT")

    def test_retained_integrity_rejects_missing_changed_or_extra_attempt_files(self):
        for revision in ("r0", "r1"):
            for key in ("marker", "log", "context"):
                for mutation in ("missing", "changed"):
                    with self.subTest(revision=revision, key=key, mutation=mutation), self.retained_fixture() as (root, files, _):
                        path = files[revision][key]
                        if mutation == "missing": path.unlink()
                        else:
                            raw = path.read_bytes(); path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
                        with self.assertRaises(ValueError):
                            execution.retained_recovery_attempts(root, R1_PUBLICATION)
        with self.retained_fixture() as (root, files, _):
            (files["r1"]["marker"].parent / ("9" * 40 + ".json")).write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "R1 attempt inventory"):
                execution.retained_recovery_attempts(root, R1_PUBLICATION)

    def test_r1_marker_context_and_published_lineage_must_agree(self):
        changes = dict(schema="fold-c361-attempt-v1", invocation_head=R0_HEAD, execution_revision="C361-R2",
            invalid_predecessor=R1_PUBLICATION, folder="../outside", automatic_retry=True, unknown="extra")
        for key, wrong in changes.items():
            with self.subTest(marker=key), self.retained_fixture() as (root, files, _):
                path = files["r1"]["marker"]; record = execution.b.read_json(path); record[key] = wrong
                path.write_bytes(execution.b.canonical_bytes(record))
                with self.assertRaises(ValueError): execution.retained_recovery_attempts(root, R1_PUBLICATION)
        for key in ("invocation_head", "recovery"):
            with self.subTest(context=key), self.retained_fixture() as (root, files, published):
                path = files["r1"]["context"]; value = execution.b.read_json(path)
                value[key] = R0_HEAD if key == "invocation_head" else {}
                path.write_bytes(execution.b.canonical_bytes(value)); sha = execution.b.sha256_file(path)
                published["publication"]["context_sha256"] = sha
                with patch.object(execution, "R1_CONTEXT_SHA", sha), self.assertRaisesRegex(ValueError, "context/recovery binding"):
                    execution.retained_recovery_attempts(root, R1_PUBLICATION)
        with self.retained_fixture() as (root, _files, published):
            published["retained_r0"]["log"]["bytes"] += 1
            with self.assertRaisesRegex(ValueError, "R0 descriptors changed"):
                execution.retained_recovery_attempts(root, R1_PUBLICATION)
        with self.retained_fixture() as (root, _files, published):
            wrong = dict(published["retained_r0"]["publication"], status="PASS")
            with self.assertRaisesRegex(ValueError, "authenticated R0 publication"):
                execution.retained_invalid_attempt(root, R1_PUBLICATION,
                    lambda _path: self.fail("reject supplied identity before native reads"), publication=wrong)

    def test_r1_links_and_later_gpu_or_science_outputs_are_rejected(self):
        outputs = ("science", "summary.json", "gpu-probe.log", "gpu-probe.json", "module-00.json",
                   "execution-candidate.json", "job-00.log", "module-01.log")
        for name in outputs:
            with self.subTest(output=name), self.retained_fixture() as (root, files, _):
                path = files["r1"]["log"].parent / name
                if name == "science": path.mkdir()
                else: path.write_bytes(b"invented output")
                with self.assertRaisesRegex(ValueError, "first current-test module"):
                    execution.retained_recovery_attempts(root, R1_PUBLICATION)
        for name in ("marker", "marker-directory", "folder", "log", "context", "science", "gpu-probe.log"):
            with self.subTest(link=name), self.retained_fixture() as (root, files, _):
                paths = dict(files["r1"]); folder = paths["log"].parent
                paths.update({"marker-directory": paths["marker"].parent, "folder": folder,
                              "science": folder / "science", "gpu-probe.log": folder / "gpu-probe.log"})
                linked = paths[name]; original = Path.is_symlink
                with patch.object(Path, "is_symlink", autospec=True,
                        side_effect=lambda path: path == linked or original(path)), self.assertRaises(ValueError):
                    execution.retained_recovery_attempts(root, R1_PUBLICATION)

    def test_r2_reservation_preserves_both_attempts_and_binds_latest_predecessor(self):
        with self.retained_fixture() as (root, files, _):
            before = {path: path.read_bytes() for rows in files.values() for path in rows.values()}
            folder = root / "runs" / (execution.RUN_PREFIX + "c" * 32)
            for revision in ("r0", "r1"):
                with self.assertRaises(ValueError): execution.folder_contract(root, files[revision]["log"].parent)
            record = execution.claim_attempt(root, R2_FIXTURE_HEAD, folder)
            execution.check_attempt(root, R2_FIXTURE_HEAD, folder)
            self.assertEqual(record["execution_revision"], "C361-R2")
            self.assertEqual(record["invalid_predecessor"], R1_PUBLICATION)
            self.assertEqual(record["schema"], "fold-c361-attempt-v2")
            self.assertFalse(record["automatic_retry"])
            marker = execution.attempt_path(root, R2_FIXTURE_HEAD)
            self.assertTrue(all(marker.parent != row["marker"].parent for row in files.values()))
            for head, suffix in ((R2_FIXTURE_HEAD, "c"), ("8" * 40, "d")):
                with self.assertRaisesRegex(ValueError, "already used"):
                    execution.claim_attempt(root, head, root / "runs" / (execution.RUN_PREFIX + suffix * 32))
            for key, wrong in (("execution_revision", "C361-R1"), ("invalid_predecessor", R0_PUBLICATION)):
                bad = dict(record); bad[key] = wrong; marker.write_bytes(execution.b.canonical_bytes(bad))
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "binding"):
                    execution.check_attempt(root, R2_FIXTURE_HEAD, folder)
            for path, raw in before.items(): self.assertEqual(path.read_bytes(), raw)

    def test_preflight_missing_r1_state_cannot_create_r2_attempt(self):
        with self.retained_fixture() as (root, files, _):
            identity = {"invented_runtime": True}
            certificate = root / execution.CERTIFICATE_PATH; certificate.parent.mkdir(parents=True)
            certificate.write_bytes(execution.b.canonical_bytes(dict(runtime=dict(identity=identity))))
            folder = root / "runs" / (execution.RUN_PREFIX + "c" * 32)
            with patch.object(execution, "active_guard", return_value=R1_PUBLICATION), \
                 patch.object(execution.b, "native_runtime_identity", return_value=identity), \
                 patch.object(execution, "sys", SimpleNamespace(executable=str(root / ".venv-py31315/Scripts/python.exe"))), \
                 patch.object(execution, "CERTIFICATE_SHA", execution.b.sha256_file(certificate)), \
                 patch.object(execution.b, "validate_certificate"), patch.object(execution, "accepted_parent"), \
                 patch.object(execution, "direct_inputs"):
                self.assertEqual(execution.preflight(root, R1_PUBLICATION, folder), R1_PUBLICATION)
                files["r1"]["context"].unlink()
                with self.assertRaisesRegex(ValueError, "missing protected file"):
                    execution.preflight(root, R1_PUBLICATION, folder)
            self.assertFalse(folder.exists()); self.assertFalse((root / execution.ATTEMPT_DIRECTORY).exists())

    def test_scientific_specification_and_r0_r1_registrations_remain_immutable(self):
        for name, revision in ((R0_REGISTRATION, "C361-R0"), (R1_REGISTRATION, "C361-R1")):
            original = execution.b.strict_loads(self.r1_bytes[name].decode("utf-8"))
            self.assertEqual(original["revision"], revision)
            self.assertEqual(original["science"], evidence.specification())
        paths = (R0_REGISTRATION, R1_REGISTRATION, "fold_lm/v05_benchmarks/c361_precision_evidence.py",
                 "fold_lm/v05_benchmarks/model_c361_precision_bridge.py")
        for name in paths:
            with self.subTest(path=name):
                raw = (self.repo / name).read_bytes().replace(b"\r\n", b"\n")
                self.assertEqual(execution.b.git_blob(raw), self.r1_tree[name])


if __name__ == "__main__":
    unittest.main()
