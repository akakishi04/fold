"""Software contracts for evidence reuse; these fixtures are not native receipts."""
from __future__ import annotations

import contextlib
import copy
from functools import lru_cache
import importlib.machinery
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from tools import verification_baseline as runner

b = runner.boundary
ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def actual_historical_plan():
    from tools import c350_execution
    original = c350_execution.build_plan(ROOT, b.HISTORICAL_HEAD, c350_execution.helpers(ROOT))
    return dict(schema="fold-verification-plan-v1", scope="historical", source_head=b.HISTORICAL_HEAD,
                invocation_head="a" * 40, test_ids_sha256=original["test_ids_sha256"], groups=original["groups"])


def snapshot_fixture(head, frozen, *, historical=False, controls=None, consumer=None):
    controls, consumer = controls or {}, consumer or {}
    return dict(head=head, tree=b.HISTORICAL_TREE if historical else "c" * 40,
                frozen=frozen, controls=controls, unqualified_consumer=consumer,
                frozen_sha256=b.digest(frozen), controls_sha256=b.digest(controls),
                unqualified_consumer_sha256=b.digest(consumer))


def certificate_fixture():
    """Structurally valid metadata only; no caller may mistake it for native QA."""
    head = "a" * 40
    historic_plan = copy.deepcopy(actual_historical_plan())
    current_groups = [dict(module=module, test_ids=[module + ".Fixture.test_case"]) for module in b.CURRENT_TEST_MODULES]
    current_plan = dict(schema="fold-verification-plan-v1", scope="current", source_head=head, invocation_head=head,
                        test_ids_sha256=b.digest([tid for row in current_groups for tid in row["test_ids"]]), groups=current_groups)
    def executed(plan):
        rows = [dict(index=i, launcher_pid=1000 + i, pid=1000 + i, parent_pid=500,
                     relation="direct", exit_code=0, receipt_sha256="1" * 64, log_sha256="2" * 64)
                for i in range(len(plan["groups"]))]
        return dict(plan=plan, tests=sum(len(row["test_ids"]) for row in plan["groups"]),
                    modules=len(rows), successful=True, proofs=rows)
    frozen = {"core.py": dict(blob="b" * 40, sha256="c" * 64, bytes=1)}
    files = {"fixture/runtime.dll": [1, "d" * 64]}
    value = dict(schema=b.SCHEMA, qualification_id=b.QUALIFICATION_ID, policy=b.POLICY,
        status="CANDIDATE", invocation_head=head, reviewed_source_head=head,
        historical_source=snapshot_fixture(b.HISTORICAL_HEAD, frozen, historical=True),
        current_source=snapshot_fixture(head, frozen),
        runtime=dict(schema="fold-verification-runtime-v1", identity={"fixture": True},
                     inventory=dict(files=files, files_sha256=b.digest(files)), scope="software fixture only"),
        direct_inputs=[dict(path=f"runs/fixture/file-{i}.json", sha256="e" * 64, bytes=1, role="software-fixture") for i in range(518)],
        historical_evidence=dict(execution_head=b.HISTORICAL_HEAD, publication_head=b.HISTORICAL_PUBLICATION,
            acceptance_head=b.HISTORICAL_ACCEPTANCE, summary_sha256=b.HISTORICAL_SUMMARY_SHA,
            envelope_sha256=b.HISTORICAL_ENVELOPE_SHA, test_ids_sha256=b.HISTORICAL_IDS_SHA,
            source_pins_sha256=b.HISTORICAL_SOURCES_SHA, validation_closure_sha256=b.HISTORICAL_CLOSURE_SHA,
            tests=7010, modules=251, scientific_status="FAIL"),
        executed=dict(historical=executed(historic_plan), current=executed(current_plan)),
        saved_semantics=dict(matched_accepted_summary=True, summary_sha256="3" * 64, no_neural=True, ancestor_semantic_reruns=0),
        native_probes={"fixture": True},
        claims=dict(c350_training_rerun=False, c351_executed=False, all_ancestor_payloads_rehashed=False,
            historical_runtime_binary_identity_inferred=False, new_full_historical_software_qualification=True,
            current_shared_contracts_executed=True, unqualified_consumer_tests_executed=False,
            independent_verifier_required=True), phase_seconds={"fixture": 0.0}, verification=None)
    return value


def qualified_fixture(candidate):
    receipt = dict(schema="fold-verification-independent-v1", status="PASS", invocation_head=candidate["invocation_head"],
                   candidate_sha256=b.digest(candidate), launcher_pid=5000, pid=5001, parent_pid=5000,
                   process_relation="redirected-child", seconds=0.01)
    return dict(candidate, status="QUALIFIED", verification=receipt)


class RepositoryFixture(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="fold-verification-boundary-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.git("init", "-b", b.BRANCH)
        self.git("config", "user.name", "FOLD fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.autocrlf", "false")
        (self.root / "core.py").write_text("VALUE = 1\n", encoding="utf-8")
        (self.root / ".gitignore").write_text("runs/\n__pycache__/\n", encoding="utf-8")
        (self.root / "docs").mkdir()
        (self.root / "docs/experiment-ledger-and-handoff.md").write_text("# fixture\n", encoding="utf-8")
        self.commit()

    def git(self, *args):
        return b.git(self.root, *args)

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-m", "fixture")
        self.head = self.git("rev-parse", "HEAD")

    def handoff(self, body, *, history=""):
        text = ("# fixture\n## Formal state\n" + body + "\n## Operational state\n"
                + b.QUALIFICATION_ID + " READY / NOT YET QUALIFIED\npost_authoring_review = PASS\n"
                + "reviewed_source_head = " + self.head + "\n" + history)
        (self.root / "docs/experiment-ledger-and-handoff.md").write_text(text, encoding="utf-8")
        self.commit()


class BoundaryTests(RepositoryFixture):
    def test_strict_json_rejects_duplicate_keys_and_nonfinite_numbers(self):
        for text in ('{"a":1,"a":2}', '{"a":NaN}', '{"a":Infinity}', '{"a":-Infinity}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                b.strict_loads(text)

    def test_canonical_digest_is_utf8_and_order_stable(self):
        self.assertEqual(b.digest({"b": 2, "a": "日本語"}), b.digest({"a": "日本語", "b": 2}))
        self.assertTrue(b.canonical_bytes({"a": "日本語"}).endswith(b"\n"))
        with self.assertRaises(ValueError):
            b.canonical_bytes({"bad": float("nan")})

    def test_safe_paths_reject_traversal_absolute_and_windows_aliases(self):
        for name in ("../x", "a/../x", "/x", "C:/x", "a\\x", "a//x", "./x", "x\0"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                b.safe_relative(name)

    def test_source_snapshot_covers_test_fixture_and_control_separately(self):
        (self.root / "tests_lm").mkdir()
        (self.root / "tests_lm/test_old.py").write_text("VALUE = 2\n", encoding="utf-8")
        (self.root / "fixture.json").write_text('{"a":1}\n', encoding="utf-8")
        self.commit()
        value = b.source_snapshot(self.root, self.head)
        self.assertIn("tests_lm/test_old.py", value["frozen"])
        self.assertIn("fixture.json", value["frozen"])
        self.assertIn("docs/experiment-ledger-and-handoff.md", value["controls"])
        self.assertEqual(value["frozen_sha256"], b.digest(value["frozen"]))

    def test_explicit_unqualified_consumer_is_protected_but_not_reusable(self):
        name = "fold_lm/v05_benchmarks/model_c352_text_memory_connection.py"
        path = self.root / name
        path.parent.mkdir(parents=True)
        path.write_text("VALUE = 3\n", encoding="utf-8")
        self.commit()
        value = b.source_snapshot(self.root, self.head)
        self.assertEqual(set(value["unqualified_consumer"]), {name})
        self.assertNotIn(name, value["frozen"])
        self.assertIn(name, b.source_snapshot(self.root, self.head, separate_controls=False)["frozen"])

    def test_source_bytes_accept_uniform_crlf_but_reject_same_size_tamper(self):
        path = self.root / "core.py"
        oid = self.git("rev-parse", "HEAD:core.py")
        path.write_bytes(b"VALUE = 1\r\n")
        self.assertEqual(b.verify_source_bytes(path, oid), path.read_bytes())
        path.write_bytes(b"VALUE = 2\r\n")
        with self.assertRaisesRegex(ValueError, "source byte/blob"):
            b.verify_source_bytes(path, oid)

    def test_untracked_import_source_cannot_hide_behind_clean_tracked_tree(self):
        (self.root / "surprise.py").write_text("VALUE = 1\n", encoding="utf-8")
        b.guard_tree(self.root, self.head)
        with self.assertRaisesRegex(ValueError, "untracked executable"):
            b.source_snapshot(self.root, self.head)

    def test_source_snapshot_after_real_torch_import_uses_file_backed_origins(self):
        # The native preflight imports Torch before taking its source snapshot,
        # with cwd equal to the repository root. Its synthetic namespaces must
        # not turn inherited display labels into local source paths.
        import torch
        with contextlib.chdir(self.root):
            self.assertEqual(b.module_file_origins(torch.ops), ())
            self.assertEqual(b.module_file_origins(torch.classes), ())
            value = b.source_snapshot(self.root, self.head)
        self.assertIn("core.py", value["frozen"])

    def test_synthetic_module_metadata_never_invokes_dynamic_attributes(self):
        queried = []

        class DynamicNamespace(types.ModuleType):
            def __getattr__(self, name):
                queried.append(name)
                return "fabricated_namespace.py"

        class InheritedNamespace(DynamicNamespace):
            __file__ = "inherited_namespace.py"

        for namespace_type in (DynamicNamespace, InheritedNamespace):
            name = "_fold_synthetic_origin_" + namespace_type.__name__
            module = namespace_type(name)
            with self.subTest(kind=namespace_type.__name__), contextlib.chdir(self.root), \
                 patch.dict(sys.modules, {name: module}):
                self.assertEqual(b.module_file_origins(module), ())
                self.assertIn("core.py", b.source_snapshot(self.root, self.head)["frozen"])
        self.assertEqual(queried, [])

    def test_loaded_ignored_module_file_is_rejected_even_if_relative_or_missing(self):
        (self.root / "runs").mkdir()
        for exists in (False, True):
            for relative in (False, True):
                name = "_fold_ignored_origin_" + str(exists) + "_" + str(relative)
                path = self.root / "runs" / (name + ".py")
                if exists:
                    path.write_text("VALUE = 7\n", encoding="utf-8")
                module = types.ModuleType(name)
                module.__file__ = str(path.relative_to(self.root) if relative else path)
                b.guard_tree(self.root, self.head)
                with self.subTest(exists=exists, relative=relative), contextlib.chdir(self.root), \
                     patch.dict(sys.modules, {name: module}), \
                     self.assertRaisesRegex(ValueError, "loaded repository module outside tracked source protection"):
                    b.source_snapshot(self.root, self.head)

    def test_loaded_module_spec_cannot_hide_untracked_or_conflicting_origins(self):
        tracked = self.root / "core.py"
        untracked = self.root / "runs/spec_source.py"
        cases = (
            ("spec_only", None, "runs/spec_source.py"),
            ("file_tracked_spec_untracked", str(tracked), str(untracked)),
            ("file_untracked_spec_tracked", "runs/spec_source.py", str(tracked)),
        )
        for label, own_file, spec_origin in cases:
            name = "_fold_conflicting_origin_" + label
            module = types.ModuleType(name)
            if own_file is not None:
                module.__file__ = own_file
            spec = importlib.machinery.ModuleSpec(name, loader=None, origin=spec_origin)
            spec.has_location = True
            module.__spec__ = spec
            with self.subTest(case=label), contextlib.chdir(self.root), \
                 patch.dict(sys.modules, {name: module}), \
                 self.assertRaisesRegex(ValueError, "loaded repository module outside tracked source protection"):
                b.source_snapshot(self.root, self.head)

    def test_loaded_tracked_module_file_and_spec_origins_are_accepted(self):
        tracked = self.root / "core.py"
        for kind in ("file", "spec", "both"):
            name = "_fold_tracked_origin_" + kind
            module = types.ModuleType(name)
            if kind in ("file", "both"):
                module.__file__ = str(tracked)
            if kind in ("spec", "both"):
                spec = importlib.machinery.ModuleSpec(name, loader=None, origin="core.py")
                spec.has_location = True
                module.__spec__ = spec
            with self.subTest(kind=kind), contextlib.chdir(self.root), \
                 patch.dict(sys.modules, {name: module}):
                self.assertEqual(b.module_file_origins(module), (tracked,))
                self.assertIn("core.py", b.source_snapshot(self.root, self.head)["frozen"])

    def test_ignored_old_bytecode_does_not_enter_source_inventory(self):
        cache = self.root / "__pycache__"
        cache.mkdir()
        (cache / "core.cpython-313.pyc").write_bytes(b"stale")
        value = b.source_snapshot(self.root, self.head)
        self.assertFalse(any("__pycache__" in name for name in value["frozen"]))

    def test_review_bridge_allows_control_only_commit_and_rejects_code_change(self):
        reviewed = self.head
        (self.root / "docs/experiment-ledger-and-handoff.md").write_text("new control\n", encoding="utf-8")
        self.commit()
        b.review_bridge(self.root, self.head, reviewed)
        (self.root / "core.py").write_text("VALUE = 2\n", encoding="utf-8")
        self.commit()
        with self.assertRaisesRegex(ValueError, "source changed"):
            b.review_bridge(self.root, self.head, reviewed)

    def test_operational_guard_ignores_historical_active_illustration(self):
        self.handoff("C351 DEFERRED UNEXECUTED", history="## History\nC351 ACTIVE / NOT YET JUDGED\n")
        self.assertTrue(b.HEX40.fullmatch(b.operational_guard(self.root, self.head)))

    def test_operational_guard_rejects_active_inside_formal_state(self):
        self.handoff("C351 ACTIVE / NOT YET JUDGED")
        with self.assertRaisesRegex(ValueError, "experiment is ACTIVE"):
            b.operational_guard(self.root, self.head)

    def test_operational_guard_rejects_duplicate_formal_and_pending_review(self):
        self.handoff("no active experiment", history="## Formal state\nno active experiment\n")
        with self.assertRaisesRegex(ValueError, "unique Formal"):
            b.operational_guard(self.root, self.head)
        self.handoff("no active experiment")
        path = self.root / "docs/experiment-ledger-and-handoff.md"
        path.write_text(path.read_text(encoding="utf-8").replace("post_authoring_review = PASS", "post_authoring_review = PENDING"), encoding="utf-8")
        self.commit()
        with self.assertRaisesRegex(ValueError, "has not passed"):
            b.operational_guard(self.root, self.head)

    def test_direct_input_hash_detects_same_size_same_timestamp_tamper(self):
        path = self.root / "fixture.json"
        path.write_bytes(b'{"a":1}\n')
        record = b.descriptor(self.root, path, "fixture")
        stat = path.stat()
        path.write_bytes(b'{"a":2}\n')
        os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        with self.assertRaisesRegex(ValueError, "direct input changed"):
            b.verify_direct_inputs(self.root, [record])

    def test_direct_input_duplicate_boolean_size_and_link_fail_closed(self):
        path = self.root / "fixture.json"
        path.write_bytes(b"x")
        row = b.descriptor(self.root, path, "fixture")
        for rows in ([row, row], [dict(row, bytes=True)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                b.verify_direct_inputs(self.root, rows)
        # Mocking the platform-independent path predicate tests the production
        # rejection even on Windows accounts without symlink creation privileges.
        with patch.object(Path, "is_symlink", return_value=True), self.assertRaisesRegex(ValueError, "link/junction"):
            b.verify_direct_inputs(self.root, [row])

    def test_actual_historical_loader_matches_the_accepted_7010_ids(self):
        ids = b.validate_plan(actual_historical_plan(), historical=True)
        self.assertEqual(len(ids), 7010)
        self.assertEqual(b.digest(ids), b.HISTORICAL_IDS_SHA)

    def test_plan_duplicate_and_changed_historical_identity_are_rejected(self):
        plan = copy.deepcopy(actual_historical_plan())
        plan["groups"][0]["test_ids"].append(plan["groups"][0]["test_ids"][0])
        with self.assertRaisesRegex(ValueError, "duplicate or unsealed"):
            b.validate_plan(plan, historical=True)
        plan = copy.deepcopy(actual_historical_plan())
        plan["source_head"] = "b" * 40
        with self.assertRaisesRegex(ValueError, "historical 7010"):
            b.validate_plan(plan, historical=True)

    def test_current_plan_cannot_omit_publication_or_transition_contracts(self):
        value = certificate_fixture()["executed"]["current"]["plan"]
        value["groups"].pop()
        value["test_ids_sha256"] = b.digest([tid for group in value["groups"] for tid in group["test_ids"]])
        with self.assertRaisesRegex(ValueError, "current contract module inventory"):
            b.validate_plan(value)

    def test_module_result_rejects_skip_partial_setup_and_boolean_counters(self):
        good = dict(tests=1, failures=0, errors=0, skipped=0, expected_failures=0,
                    unexpected_successes=0, successful=True, started_ids=["m.T.test"], success_ids=["m.T.test"])
        b.check_test_result(good, ["m.T.test"])
        for change in ({"skipped": 1}, {"success_ids": []}, {"started_ids": []}, {"tests": True}, {"errors": 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                b.check_test_result(dict(good, **change), ["m.T.test"])

    def test_redirector_identity_accepts_one_hop_only(self):
        self.assertEqual(b.process_relation(1, 1, 2), "direct")
        self.assertEqual(b.process_relation(1, 2, 1), "redirected-child")
        for values in ((1, 2, 3), (1, 1, 1), (True, 2, 1), (0, 2, 3)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                b.process_relation(*values)

    def test_candidate_and_qualified_certificates_keep_execution_scopes_separate(self):
        candidate = certificate_fixture()
        b.validate_certificate(candidate)
        qualified = qualified_fixture(candidate)
        b.validate_certificate(qualified)
        self.assertNotEqual(qualified["executed"]["historical"]["plan"]["source_head"], qualified["invocation_head"])
        self.assertEqual(qualified["executed"]["current"]["plan"]["source_head"], qualified["invocation_head"])

    def test_certificate_rejects_historical_pass_relabelling_or_c351_execution_claim(self):
        for field, key, value in (("historical_evidence", "scientific_status", "PASS"),
                                  ("claims", "c351_executed", True),
                                  ("claims", "historical_runtime_binary_identity_inferred", True),
                                  ("claims", "unqualified_consumer_tests_executed", True)):
            candidate = certificate_fixture()
            candidate[field][key] = value
            with self.subTest(field=field, key=key), self.assertRaises(ValueError):
                b.validate_certificate(candidate)

    def test_final_certificate_rejects_stale_independent_verifier_binding(self):
        final = qualified_fixture(certificate_fixture())
        final["phase_seconds"]["changed"] = 1.0
        with self.assertRaisesRegex(ValueError, "candidate binding"):
            b.validate_certificate(final)

    def test_consumer_requires_explicit_certificate_hash_before_reuse(self):
        file = self.root / "certificate.json"
        b.write_new_json(file, qualified_fixture(certificate_fixture()))
        with self.assertRaisesRegex(ValueError, "certificate hash mismatch"):
            b.load_verified_baseline(self.root, file, "0" * 64, expected_head=self.head)

    def test_runtime_inventory_seal_detects_installed_byte_change(self):
        candidate = certificate_fixture()
        candidate["runtime"]["inventory"]["files"]["fixture/runtime.dll"][1] = "f" * 64
        with self.assertRaisesRegex(ValueError, "runtime file inventory seal"):
            b.validate_certificate(candidate)

    def test_native_identity_has_no_author_platform_fallback(self):
        with patch.object(b.os, "name", "posix"), self.assertRaisesRegex(ValueError, "native Windows"):
            b.native_runtime_identity()

    def test_runtime_fingerprints_sourceless_bytecode_but_not_source_backed_cache(self):
        source = self.root / "library.py"
        source.write_text("VALUE=1\n", encoding="utf-8")
        cache = self.root / "__pycache__/library.cpython-313.pyc"
        cache.parent.mkdir()
        cache.write_bytes(b"fixture cache")
        self.assertFalse(b.include_runtime_file(cache))
        legacy = self.root / "library.pyc"
        legacy.write_bytes(b"fixture cache")
        self.assertFalse(b.include_runtime_file(legacy))
        source.unlink()
        self.assertTrue(b.include_runtime_file(cache))
        self.assertTrue(b.include_runtime_file(legacy))
        self.assertTrue(b.include_runtime_file(self.root / "native.dll"))

    def test_runtime_inventory_rejects_linked_subdirectories_skipped_by_walk(self):
        base, prefix = self.root / "python-base", self.root / "venv"
        git_root, powershell = self.root / "git", self.root / "powershell"
        linked = prefix / "Lib/site-packages/linked_package"
        excluded = base / "Lib/site-packages"
        git_exec = git_root / "mingw64/libexec/git-core"
        for folder in (base / "DLLs", excluded, linked, prefix / "Scripts", powershell,
                       git_root / "cmd", git_root / "mingw64/bin", git_root / "usr/bin", git_exec):
            folder.mkdir(parents=True, exist_ok=True)
        python, pwsh, git = prefix / "Scripts/python.exe", powershell / "pwsh.exe", git_root / "cmd/git.exe"
        for path in (python, pwsh, git, prefix / "pyvenv.cfg", linked / "__init__.py"):
            path.write_bytes(b"fixture")
        walk = os.walk
        def walk_without_link_targets(root, *, followlinks):
            for directory, dirs, files in walk(root, followlinks=followlinks):
                yield directory, dirs, files
                # A portable link fixture: os.walk reports the directory name
                # but does not traverse its target when followlinks is false.
                if Path(directory) == linked.parent:
                    dirs[:] = [name for name in dirs if name != linked.name]
        for kind in ("symlink", "junction"):
            with self.subTest(kind=kind), patch.object(b.sys, "base_prefix", str(base)), \
                 patch.object(b.sys, "prefix", str(prefix)), patch.object(b.sys, "executable", str(python)), \
                 patch.dict(b.os.environ, {"FOLD_TEST_PWSH": str(pwsh)}), \
                 patch.object(b.shutil, "which", return_value=str(git)), \
                 patch.object(b.subprocess, "check_output", return_value=str(git_exec)), \
                 patch.object(b.os, "walk", side_effect=walk_without_link_targets), \
                 patch.object(Path, "is_symlink", new=lambda path: kind == "symlink" and path in {linked, excluded}), \
                 patch.object(Path, "is_junction", new=lambda path: kind == "junction" and path in {linked, excluded}, create=True), \
                 self.assertRaisesRegex(ValueError, "runtime subdirectory link/junction") as raised:
                b.runtime_file_inventory(lambda path: "a" * 64)
            # The intentionally excluded base stdlib/site-packages directory
            # stays excluded; the selected venv package is the rejected path.
            self.assertIn(str(linked), str(raised.exception))


if __name__ == "__main__":
    unittest.main()
