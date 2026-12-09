"""C353 execution contracts using disposable repositories and explicit fixtures.

These tests do not load native scientific checkpoints, run the historical test
suite, publish project logs, or claim a qualified Windows execution.
"""
from __future__ import annotations

import contextlib
import copy
from functools import lru_cache
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import uuid

from tools import c353_execution as runner

b = runner.b
ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def accepted_q1_certificate():
    """Use immutable public bytes, never mutable latest evidence or native files."""
    text = subprocess.check_output([
        "git", "-C", str(ROOT), "show",
        "8c1eddf87835877e32febc18376dd4d6f823fea3:docs/verification-run-logs/c350-baseline/latest.log",
    ]).decode("utf-8")
    lines = [line.split(" = ", 1)[1] for line in text.splitlines()
             if line.startswith("qualification_certificate_record = ")]
    if len(lines) != 1:
        raise ValueError("immutable Q1 certificate record is not unique")
    return b.strict_loads(lines[0])


class C353ExecutionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="fold-c353-execution-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.git("init", "-b", b.BRANCH)
        self.git("config", "user.name", "FOLD fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "commit.gpgsign", "false")
        (self.root / ".gitignore").write_text("runs/\n__pycache__/\n", encoding="utf-8")
        (self.root / "core.py").write_text("VALUE = 1\n", encoding="utf-8")
        (self.root / "docs").mkdir()
        (self.root / "docs/experiment-ledger-and-handoff.md").write_text("# fixture\n", encoding="utf-8")
        self.commit()
        self.folder = self.root / "runs" / ("c353-session-resume-" + "1" * 32)

    def git(self, *arguments):
        return b.git(self.root, *arguments)

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-m", "fixture")
        self.head = self.git("rev-parse", "HEAD")

    def handoff(self, *, formal="C353 ACTIVE / NOT YET JUDGED", review="PASS", extra=""):
        reviewed = self.head
        text = ("# fixture\n## Formal state\n" + formal + "\n"
                + "c353_post_authoring_review = " + review + "\n"
                + "c353_reviewed_source_head = " + reviewed + "\n"
                + "## Operational state\nC350-VERIFICATION-BASELINE-1 QUALIFIED / ACCEPTED\n"
                + "qualification_acceptance = ACCEPTED\n"
                + "accepted_certificate_sha256 = c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5\n"
                + extra)
        (self.root / "docs/experiment-ledger-and-handoff.md").write_text(text, encoding="utf-8")
        self.commit()
        return reviewed

    def source_fixture(self):
        for name in runner.ORIGINAL_CONSUMER:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("fixture source\n", encoding="utf-8")
        self.commit()
        certificate = {"current_source": b.source_snapshot(self.root, self.head)}
        for name in runner.ADDITIONS:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("fixture addition\n", encoding="utf-8")
        self.commit()
        return certificate

    def direct_fixture(self):
        real = runner.native_spec()
        primary = self.root / runner.C350_SUMMARY_PATH
        memory = self.root / runner.C223_SUMMARY_PATH
        for path in (primary, memory):
            path.parent.mkdir(parents=True, exist_ok=True)
        artifacts = []
        for name in ("trained-models.pt", "training-traces.json"):
            path = primary.parent / name
            path.write_bytes((name + " fixture\n").encode("utf-8"))
            artifacts.append(dict(file=name, sha256=b.sha256_file(path), serialized_bytes=path.stat().st_size))
        checkpoints, protected, paths = {}, {}, {}
        for family, (name, _) in real.MEMORY_CHECKPOINTS.items():
            path = self.root / "runs/fixture-memory" / family / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((family + " fixture\n").encode("utf-8"))
            digest = b.sha256_file(path)
            checkpoints[family] = (name, digest)
            protected[str(path)] = digest
            paths[family] = path
        c219 = paths["coverage"].parent / "summary.json"
        c219.write_bytes(b.canonical_bytes({"kind": "coverage fixture"}))
        protected[str(c219)] = b.sha256_file(c219)
        p350 = dict(commit_sha=real.C350_EXECUTION, schema="fold-c350-trained-v1", status="FAIL",
                    scientific_execution_valid=True, artifacts=artifacts)
        p223 = dict(commit_sha=real.C223_EXECUTION, status="PASS", input_sha256=protected)
        primary.write_bytes(b.canonical_bytes(p350))
        memory.write_bytes(b.canonical_bytes(p223))
        science = types.SimpleNamespace(**vars(real))
        science.C350_SUMMARY_SHA = b.sha256_file(primary)
        science.C223_SUMMARY_SHA = b.sha256_file(memory)
        science.MEMORY_CHECKPOINTS = checkpoints
        return dict(science=science, primary=primary, memory=memory, p350=p350, p223=p223,
                    c219=c219, paths=paths, c219_sha=b.sha256_file(c219))

    @contextlib.contextmanager
    def direct_contract(self, fixture):
        with patch.object(runner.predecessor, "spec", return_value=fixture["science"]), \
             patch.object(runner.predecessor, "C219_SUMMARY_SHA", fixture["c219_sha"]):
            yield

    def rewrite_parent(self, fixture, which):
        path = fixture["primary" if which == "p350" else "memory"]
        path.write_bytes(b.canonical_bytes(fixture[which]))
        setattr(fixture["science"], "C350_SUMMARY_SHA" if which == "p350" else "C223_SUMMARY_SHA", b.sha256_file(path))

    def connection(self):
        return dict(runner.parent_registration(), scientific_status="PASS", scientific_execution_valid=True,
                    parent_science_reexecuted=False, parent_raw_archives_read=False)

    def science_summary(self, status="FAIL"):
        return dict(schema="fold-c353-session-resume-summary-v1", experiment_id=runner.EXPERIMENT_ID,
                    scientific_status=status, new_training_steps=0, gate_f_candidate=False, production_adoption=False,
                    sessions=runner.spec().work_inventory()["sessions"], restore_cases=runner.spec().work_inventory()["restore_cases"])

    def candidate_fixture(self, *, context_sha="a" * 64, status="FAIL"):
        plan = runner.build_plan(self.head)
        return dict(schema="fold-c353-execution-candidate-v1", experiment_id=runner.EXPERIMENT_ID,
            stage=runner.STAGE, execution_revision=runner.EXECUTION_REVISION, invocation_head=self.head,
            context_sha256=context_sha, registration_sha256=b.digest(runner.registration()),
            certificate_sha256=runner.CERTIFICATE_SHA, runtime_identity_sha256=b.digest({"fixture": True}),
            accepted_connection=self.connection(), current_tests=dict(plan=plan), science_proof={}, science_summary=self.science_summary(status),
            phase_seconds={}, claims=runner.execution_claims())

    def verifier_receipt(self, candidate):
        return dict(schema="fold-c353-independent-v1", status="PASS", invocation_head=self.head,
            candidate_sha256=b.digest(candidate), context_sha256=candidate["context_sha256"],
            identity=dict(invocation_head=self.head, pid=202, parent_pid=201,
                          runtime_identity_sha256=candidate["runtime_identity_sha256"]),
            model_forwards=0, saved_reconstruction=True, seconds=0.01)

    @contextlib.contextmanager
    def execution_fixture(self, *, final_tamper=False, receipt_replaced=False, runtime_drift=False):
        """Run production orchestration with real files and explicit native/process seams.

        This disposable cache models lease ordering and rereads only. It makes no
        assertion about Windows locking or native model execution.
        """
        self.source_fixture()
        inputs = self.direct_fixture()
        certificate_path = self.root / runner.CERTIFICATE_PATH
        certificate_path.parent.mkdir(parents=True, exist_ok=True)
        certificate_path.write_bytes(b.canonical_bytes(accepted_q1_certificate()))
        runner.claim_attempt(self.root, self.head, self.folder)
        # main() prepends its root to sys.path. Resolve real contract modules
        # before that root becomes this deliberately non-importable source fixture.
        actual_plan = runner.build_plan(self.head)
        state = dict(events=[], held=False, hashed={}, independent_finished=False)
        runtime = dict(identity={"fixture": True}, inventory={"files": {}})
        expected_inputs = {inputs["primary"], inputs["memory"], inputs["c219"], *inputs["paths"].values(),
                           inputs["primary"].parent / "trained-models.pt",
                           inputs["primary"].parent / "training-traces.json"}

        def protected_hash(path):
            self.assertTrue(state["held"], "hash requested outside the parent protection period")
            path = Path(path)
            value = b.sha256_file(path)
            previous = state["hashed"].setdefault(path, value)
            self.assertEqual(previous, value)
            return value

        @contextlib.contextmanager
        def cache(root, folder, label):
            self.assertEqual((root, folder, label), (self.root, self.folder, "c353-execution"))
            state["events"].append("lease-enter")
            state["held"] = True
            try:
                yield types.SimpleNamespace(sha=protected_hash)
                state["events"].append("final-reread")
                if final_tamper:
                    path = inputs["paths"]["writer"]
                    raw = path.read_bytes()
                    path.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
                for path, expected in state["hashed"].items():
                    b.require(b.sha256_file(path) == expected, "fixture final protected reread failed")
            finally:
                state["held"] = False
                state["events"].append("lease-exit")

        def load_baseline(root, path, expected_sha, **kwargs):
            self.assertTrue(state["held"])
            self.assertEqual((root, path, expected_sha), (self.root, certificate_path, runner.CERTIFICATE_SHA))
            self.assertEqual(kwargs["expected_head"], self.head)
            self.assertEqual(tuple(kwargs["allowed_additions"]), runner.ADDITIONS)
            self.assertEqual(set(kwargs["consumer_source_pins"]), set(runner.ADDITIONS) | set(runner.ORIGINAL_CONSUMER))
            self.assertEqual(runner.accepted_certificate(root, kwargs["hash_file"]), accepted_q1_certificate())
            state["events"].append("baseline")
            return {"runtime": runtime}

        def current_tests(root, folder, head, context, context_sha):
            self.assertTrue(state["held"])
            self.assertTrue(expected_inputs | {certificate_path} <= set(state["hashed"]))
            self.assertEqual(context_sha, b.digest(context))
            state["events"].append("current-tests")
            plan = copy.deepcopy(actual_plan)
            return dict(schema="fold-c353-test-evidence-v1", plan=plan,
                        tests=len(runner.validate_plan(plan)), modules=len(plan["groups"]),
                        successful=True, proofs=[])

        def science(root, folder, head, context, context_sha, hash_file):
            self.assertTrue(state["held"])
            self.assertIn("current-tests", state["events"])
            state["events"].append("fresh-science")
            return {"prepare": dict(native_load={}),
                    "resume": dict(result=dict(summary=self.science_summary()), outputs=[], native_load={})}, {}

        def saved(root, folder, head, context_sha):
            self.assertTrue(state["held"])
            self.assertIn("fresh-science", state["events"])
            candidate = b.read_json(folder / "execution-candidate.json")
            self.assertEqual(candidate["context_sha256"], context_sha)
            self.assertIn(folder / "execution-candidate.json", state["hashed"])
            receipt = self.verifier_receipt(candidate)
            on_disk = copy.deepcopy(receipt)
            if receipt_replaced:
                on_disk["seconds"] += 1
            b.write_new_json(folder / "independent-verification.json", on_disk)
            marker = dict(status="PASS", candidate_sha256=receipt["candidate_sha256"],
                          model_forwards=0, seconds=receipt["seconds"])
            (folder / "independent-verification.log").write_text(
                "c353_independent_verifier = " + b.canonical_bytes(marker).decode("utf-8"), encoding="utf-8")
            state["events"].append("saved-verifier")
            state["independent_finished"] = True
            return receipt, 201

        def verify_tests(*args):
            self.assertTrue(state["held"])
            self.assertIn("saved-verifier", state["events"])
            state["events"].append("test-proof-reread")

        def verify_science(*args):
            self.assertTrue(state["held"])
            state["events"].append("science-proof-reread")
            return self.science_summary()

        def identity(head):
            digest = b.digest(runtime["identity"])
            if runtime_drift and state["independent_finished"]:
                digest = "0" * 64
            return dict(invocation_head=head, pid=101, parent_pid=100, runtime_identity_sha256=digest)

        original_write = b.write_new_json
        def write(path, value):
            if Path(path).name in ("summary.json", "execution-envelope.json"):
                self.assertFalse(state["held"], "final result written before protected reread")
                self.assertIn("final-reread", state["events"])
                state["events"].append(Path(path).name)
            return original_write(path, value)

        with self.direct_contract(inputs), \
             patch.object(runner, "active_guard", return_value=self.head), \
             patch.object(runner, "accepted_connection", return_value=self.connection()), \
             patch.object(runner.shared, "locked_cache", cache), \
             patch.object(runner.shared, "phase_identity", identity), \
             patch.object(b, "load_verified_baseline", load_baseline), \
             patch.object(b, "write_new_json", write), \
             patch.object(runner, "execute_current_tests", current_tests), \
             patch.object(runner, "run_science", science), \
             patch.object(runner, "run_saved_verifier", saved), \
             patch.object(runner, "verify_current_tests", verify_tests), \
             patch.object(runner, "validate_science_proof", verify_science):
            yield state

    def test_registration_pins_the_accepted_baseline_parent_and_complete_additions(self):
        value = runner.registration()
        self.assertEqual(runner.validate_registration(), value)
        self.assertEqual(b.digest(value), runner.REGISTRATION_SHA)
        self.assertEqual(value["baseline"], dict(
            qualification_id="C350-VERIFICATION-BASELINE-1",
            invocation_head="ddf81e1d1df34ab71fda7be17e700a4275839ad0",
            reviewed_source_head="1eb7d84f5f0174d318b1c0107aa6d36bdb20043c",
            publication_head="8c1eddf87835877e32febc18376dd4d6f823fea3",
            certificate_path="runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json",
            certificate_sha256="c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5"))
        expected_additions = {
            "tools/c352_execution.py", "tools/invoke_c352.ps1", "tests_lm/test_v05_c352_execution.py",
            "docs/c352-execution-registration.md", "docs/experiment-ledger-addendum-c352-acceptance.md",
            "fold_lm/v05/text_memory_session.py", "tests_lm/test_v05_c353_text_memory_session.py",
            "fold_lm/v05_benchmarks/model_c353_session_resume.py", "tests_lm/test_v05_c353_session_resume.py",
            "tools/c353_execution.py", "tools/invoke_c353.ps1", "tests_lm/test_v05_c353_execution.py",
            "docs/c353-session-resume-preregistration.md", "docs/c353-execution-registration.md"}
        self.assertEqual(set(value["allowed_additions"]), expected_additions)
        self.assertEqual(set(value["original_unqualified_consumer"]), b.NON_BASELINE_CONSUMER_FILES)
        self.assertEqual(value["parent_acceptance"], runner.parent_registration())
        self.assertEqual(value["science_processes"], ["prepare", "resume"])
        self.assertEqual(value["prepared_outputs"] + value["final_outputs"], value["outputs"])
        self.assertFalse(value["historical_tests_reexecuted"])
        self.assertFalse(value["shared_baseline_tests_reexecuted"])
        self.assertFalse(value["scientific_training_requested"])
        self.assertFalse(value["gate_f_candidate"])

    def test_accepted_certificate_reads_exact_immutable_public_record_and_rejects_tamper(self):
        path = self.root / runner.CERTIFICATE_PATH
        path.parent.mkdir(parents=True)
        raw = b.canonical_bytes(accepted_q1_certificate())
        self.assertEqual(b.digest(accepted_q1_certificate()), runner.CERTIFICATE_SHA)
        path.write_bytes(raw)
        self.assertEqual(runner.accepted_certificate(self.root), accepted_q1_certificate())
        altered = bytearray(raw)
        altered[len(altered) // 2] ^= 1
        path.write_bytes(altered)
        with self.assertRaisesRegex(ValueError, "certificate hash"):
            runner.accepted_certificate(self.root)
        path.unlink()
        with self.assertRaisesRegex(ValueError, "missing protected file"):
            runner.accepted_certificate(self.root)

    def test_certificate_budget_is_checked_before_hashing_large_input(self):
        path = self.root / runner.CERTIFICATE_PATH
        path.parent.mkdir(parents=True)
        path.write_bytes(b" " * (b.MAX_CERTIFICATE_BYTES + 1))
        with patch.object(b, "sha256_file") as hash_file, self.assertRaisesRegex(ValueError, "budget"):
            runner.accepted_certificate(self.root, hash_file=hash_file)
        hash_file.assert_not_called()

    def test_current_consumer_additions_preserve_the_qualified_baseline(self):
        certificate = self.source_fixture()
        current = runner.check_source_reuse(self.root, self.head, certificate)
        observed = runner.consumer_pins(self.root, self.head)
        expected_names = set(runner.ORIGINAL_CONSUMER) | set(runner.ADDITIONS)
        self.assertEqual(set(observed), expected_names)
        self.assertEqual(observed, {name: self.git("rev-parse", "HEAD:" + name) for name in expected_names})
        for name, row in certificate["current_source"]["frozen"].items():
            self.assertEqual(current["frozen"][name], row)
        (self.root / "core.py").write_text("VALUE = 2\n", encoding="utf-8")
        self.commit()
        with self.assertRaisesRegex(ValueError, "frozen baseline source changed"):
            runner.check_source_reuse(self.root, self.head, certificate)

    def test_unknown_addition_and_missing_registered_consumer_fail_source_reuse(self):
        certificate = self.source_fixture()
        unknown = self.root / "surprise.py"
        unknown.write_text("VALUE = 3\n", encoding="utf-8")
        self.commit()
        with self.assertRaisesRegex(ValueError, "unregistered additive source"):
            runner.check_source_reuse(self.root, self.head, certificate)
        unknown.unlink()
        (self.root / runner.ADDITIONS[0]).unlink()
        self.commit()
        with self.assertRaisesRegex(ValueError, "committed consumer source inventory"):
            runner.consumer_pins(self.root, self.head)

    def test_direct_input_resolver_hashes_exactly_nine_consumed_science_files(self):
        fixture = self.direct_fixture()
        hashed = []
        def hash_file(path):
            hashed.append(Path(path))
            return b.sha256_file(path)
        with self.direct_contract(fixture):
            rows = runner.direct_inputs(self.root, hash_file)
        expected = {fixture["primary"], fixture["memory"], fixture["c219"], *fixture["paths"].values(),
                    fixture["primary"].parent / "trained-models.pt", fixture["primary"].parent / "training-traces.json"}
        self.assertEqual(set(hashed), expected)
        self.assertEqual(len(hashed), len(expected))
        self.assertEqual({self.root / row["path"] for row in rows}, expected)
        self.assertEqual(rows, sorted(rows, key=lambda row: row["path"]))
        self.assertEqual(len(rows), len({row["path"] for row in rows}))
        self.assertNotIn("evaluations.pt", {Path(row["path"]).name for row in rows})

    def test_direct_inputs_reject_missing_or_same_size_tampered_checkpoint(self):
        for mutation in ("missing", "tampered"):
            with self.subTest(mutation=mutation):
                fixture = self.direct_fixture()
                path = fixture["paths"]["writer"]
                if mutation == "missing":
                    path.unlink()
                else:
                    raw = path.read_bytes()
                    path.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
                with self.direct_contract(fixture), self.assertRaises(ValueError):
                    runner.direct_inputs(self.root)

    def test_direct_inputs_reject_duplicate_parent_artifacts_and_ambiguous_memory_paths(self):
        for mutation in ("artifact", "protected_memory"):
            with self.subTest(mutation=mutation):
                fixture = self.direct_fixture()
                if mutation == "artifact":
                    fixture["p350"]["artifacts"].append(copy.deepcopy(fixture["p350"]["artifacts"][0]))
                    self.rewrite_parent(fixture, "p350")
                else:
                    fixture["p223"]["input_sha256"][str(self.root / "runs/duplicate/writer-checkpoints.pt")] = \
                        fixture["science"].MEMORY_CHECKPOINTS["writer"][1]
                    self.rewrite_parent(fixture, "p223")
                with self.direct_contract(fixture), self.assertRaisesRegex(ValueError, "unique"):
                    runner.direct_inputs(self.root)

    def test_direct_inputs_reject_outside_repository_and_mismatched_coverage_loader_path(self):
        for mutation in ("outside", "coverage_loader"):
            with self.subTest(mutation=mutation):
                fixture = self.direct_fixture()
                family = "writer" if mutation == "outside" else "coverage"
                old = fixture["paths"][family]
                digest = fixture["p223"]["input_sha256"].pop(str(old))
                if mutation == "outside":
                    new = self.root.parent / "outside-c353-input" / old.name
                else:
                    new = self.root / "runs/alternate-coverage" / old.name
                    new.parent.mkdir(parents=True, exist_ok=True)
                    new.write_bytes(old.read_bytes())
                fixture["p223"]["input_sha256"][str(new)] = digest
                self.rewrite_parent(fixture, "p223")
                with self.direct_contract(fixture), self.assertRaises(ValueError):
                    runner.direct_inputs(self.root)

    def test_active_guard_uses_unique_current_formal_state_and_reviewed_ancestor(self):
        reviewed = self.handoff(extra="## History\nC351 ACTIVE / NOT YET JUDGED\n")
        self.assertEqual(runner.active_guard(self.root, self.head), reviewed)

    def test_active_guard_rejects_deferred_prepared_or_multiple_active_states(self):
        cases = ("C351 DEFERRED UNEXECUTED\nC353 PREPARED / NOT ACTIVE",
                 "C351 ACTIVE / NOT YET JUDGED",
                 "C353 ACTIVE / NOT YET JUDGED\nC351 ACTIVE / NOT YET JUDGED",
                 "C353 ACTIVE / NOT YET JUDGED\nC351 ACTIVE / UNKNOWN",
                 "C353 ACTIVE / INVALID ATTEMPT RECOVERY")
        for formal in cases:
            with self.subTest(formal=formal):
                self.handoff(formal=formal)
                with self.assertRaises(ValueError):
                    runner.active_guard(self.root, self.head)

    def test_active_guard_rejects_pending_review_and_duplicate_formal_section(self):
        for kwargs in (dict(review="PENDING"), dict(extra="## Formal state\nC353 ACTIVE / NOT YET JUDGED\n")):
            with self.subTest(kwargs=kwargs):
                self.handoff(**kwargs)
                with self.assertRaises(ValueError):
                    runner.active_guard(self.root, self.head)

    def test_review_bridge_rejects_committed_code_changes_after_review(self):
        self.handoff()
        (self.root / "core.py").write_text("VALUE = 2\n", encoding="utf-8")
        self.commit()
        with self.assertRaisesRegex(ValueError, "source changed"):
            runner.active_guard(self.root, self.head)

    def test_active_guard_rejects_stale_head_wrong_branch_and_dirty_tracked_source(self):
        self.handoff()
        with self.assertRaises(ValueError):
            runner.active_guard(self.root, "0" * 40)
        self.git("checkout", "-b", "fixture-wrong-branch")
        with self.assertRaises(ValueError):
            runner.active_guard(self.root, self.head)
        self.git("checkout", b.BRANCH)
        (self.root / "core.py").write_text("VALUE = 2\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            runner.active_guard(self.root, self.head)

    def test_attempt_marker_blocks_repeating_or_relocating_an_attempt(self):
        runner.claim_attempt(self.root, self.head, self.folder)
        runner.check_attempt(self.root, self.head, self.folder)
        marker = self.root / "runs/c353-attempts" / (self.head + ".json")
        before = marker.read_bytes()
        self.assertTrue(self.folder.is_dir())
        self.assertFalse((self.folder / "execution.log").exists())
        another = self.root / "runs" / ("c353-session-resume-" + "2" * 32)
        with self.assertRaises((ValueError, FileExistsError)):
            runner.claim_attempt(self.root, self.head, another)
        self.assertEqual(marker.read_bytes(), before)
        self.assertFalse(another.exists())
        with self.assertRaises(ValueError):
            runner.check_attempt(self.root, self.head, another)

    def test_existing_attempt_prevents_automatic_retry_after_head_changes(self):
        runner.claim_attempt(self.root, self.head, self.folder)
        (self.root / "docs/experiment-ledger-and-handoff.md").write_text("updated control\n", encoding="utf-8")
        self.commit()
        another = self.root / "runs" / ("c353-session-resume-" + "3" * 32)
        with self.assertRaises((ValueError, FileExistsError)):
            runner.claim_attempt(self.root, self.head, another)
        self.assertFalse(another.exists())

    def test_reserve_main_does_not_claim_when_preflight_fails(self):
        arguments = ["c353_execution.py", "--root", str(self.root), "--folder", str(self.folder),
                     "--expected-head", self.head, "--mode", "reserve"]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), \
             patch.object(sys, "argv", arguments), patch.object(sys, "path", list(sys.path)), \
             patch.object(runner, "preflight", side_effect=ValueError("fixture preflight failed")) as preflight, \
             patch.object(runner, "claim_attempt") as claim, \
             self.assertRaisesRegex(ValueError, "fixture preflight failed"):
            runner.main()
        preflight.assert_called_once_with(self.root.resolve(), self.head, self.folder.resolve())
        claim.assert_not_called()
        self.assertFalse(self.folder.exists())
        self.assertFalse((self.root / "runs/c353-attempts").exists())

    def test_actual_reserve_preflight_rejects_changed_qualified_runtime_before_claim(self):
        self.handoff()
        arguments = ["c353_execution.py", "--root", str(self.root), "--folder", str(self.folder),
                     "--expected-head", self.head, "--mode", "reserve"]
        certificate = {"runtime": {"identity": {"qualified": "old"}}}
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), \
             patch.object(sys, "argv", arguments), patch.object(sys, "path", list(sys.path)), \
             patch.object(sys, "executable", str(self.root / ".venv-py31315/Scripts/python.exe")), \
             patch.object(b, "native_runtime_identity", return_value={"qualified": "changed"}), \
             patch.object(runner, "accepted_certificate", return_value=certificate), \
             patch.object(runner, "check_source_reuse") as source, \
             patch.object(runner, "claim_attempt") as claim, \
             self.assertRaisesRegex(ValueError, "runtime identity changed before reservation"):
            runner.main()
        claim.assert_not_called()
        source.assert_not_called()
        self.assertFalse((self.root / "runs/c353-attempts").exists())

    def test_actual_reserve_preflight_rejects_missing_baseline_ancestry_before_claim(self):
        self.handoff()
        arguments = ["c353_execution.py", "--root", str(self.root), "--folder", str(self.folder),
                     "--expected-head", self.head, "--mode", "reserve"]
        identity = {"qualified": "fixture"}
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), \
             patch.object(sys, "argv", arguments), patch.object(sys, "path", list(sys.path)), \
             patch.object(sys, "executable", str(self.root / ".venv-py31315/Scripts/python.exe")), \
             patch.object(b, "native_runtime_identity", return_value=identity), \
             patch.object(runner, "accepted_certificate", return_value={"runtime": {"identity": identity}}), \
             patch.object(runner, "check_source_reuse") as source, \
             patch.object(runner, "claim_attempt") as claim, \
             self.assertRaises((ValueError, subprocess.CalledProcessError)):
            runner.main()
        claim.assert_not_called()
        source.assert_not_called()
        self.assertFalse((self.root / "runs/c353-attempts").exists())

    def test_isolated_real_entry_rejects_stale_head_without_reserving(self):
        folder = ROOT / "runs" / (runner.RUN_PREFIX + uuid.uuid4().hex)
        unused = self.root / "unused-entry-bytecode"
        command = [sys.executable, "-I", "-B", "-X", "pycache_prefix=" + str(unused),
                   str(ROOT / "tools/c353_execution.py"), "--root", str(ROOT), "--folder", str(folder),
                   "--expected-head", "0" * 40, "--mode", "reserve"]
        result = subprocess.run(command, cwd=self.root, capture_output=True, text=True,
                                encoding="utf-8", errors="strict", timeout=90)
        self.assertNotEqual(result.returncode, 0)
        self.assertRegex(result.stderr, "stale invocation HEAD|wrong branch")
        self.assertNotIn("ModuleNotFoundError", result.stderr)
        self.assertNotIn("c353_attempt =", result.stdout)
        self.assertFalse(folder.exists())
        self.assertFalse(unused.exists())

    def test_scientific_negative_stays_valid_after_correct_independent_binding(self):
        candidate = self.candidate_fixture(status="FAIL")
        envelope = runner.finalize_envelope(candidate, self.verifier_receipt(candidate), 201)
        self.assertEqual(envelope["scientific_status"], "FAIL")
        self.assertIs(envelope["scientific_execution_valid"], True)
        self.assertEqual(envelope["candidate_sha256"], b.digest(candidate))
        self.assertEqual(envelope["independent_verification"]["process_relation"], "redirected-child")
        self.assertIs(envelope["gate_f_candidate"], False)
        self.assertIs(envelope["production_adoption"], False)

    def test_finalizer_rejects_wrong_candidate_context_runtime_and_process_receipts(self):
        candidate = self.candidate_fixture()
        mutations = (
            ("status", "FAIL"), ("candidate_sha256", "0" * 64), ("context_sha256", "0" * 64),
            ("invocation_head", "0" * 40), ("model_forwards", True), ("saved_reconstruction", False),
            ("identity.invocation_head", "0" * 40), ("identity.runtime_identity_sha256", "0" * 64),
            ("identity.parent_pid", 999),
        )
        for name, value in mutations:
            with self.subTest(field=name):
                receipt = self.verifier_receipt(candidate)
                if name.startswith("identity."):
                    receipt["identity"][name.split(".", 1)[1]] = value
                else:
                    receipt[name] = value
                with self.assertRaises(ValueError):
                    runner.finalize_envelope(candidate, receipt, 201)

    def test_actual_run_protects_inputs_before_work_and_rereads_before_valid_negative(self):
        output = io.StringIO()
        with self.execution_fixture() as state, contextlib.redirect_stdout(output):
            summary = runner.run(self.root, self.folder, self.head)
        self.assertEqual(state["events"], ["lease-enter", "baseline", "current-tests", "fresh-science",
            "saved-verifier", "test-proof-reread", "science-proof-reread", "final-reread", "lease-exit",
            "summary.json", "execution-envelope.json"])
        self.assertEqual(summary["status"], "FAIL")
        self.assertIs(summary["scientific_execution_valid"], True)
        envelope = b.read_json(self.folder / "execution-envelope.json")
        self.assertEqual(envelope["summary_sha256"], b.sha256_file(self.folder / "summary.json"))
        self.assertIn("run_execution_valid = true", output.getvalue())

    def assert_run_refuses_finalization(self, expected, **options):
        output = io.StringIO()
        with self.execution_fixture(**options) as state:
            arguments = ["c353_execution.py", "--root", str(self.root), "--folder", str(self.folder),
                         "--expected-head", self.head, "--mode", "run"]
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()), \
                 patch.object(sys, "argv", arguments), patch.object(sys, "path", list(sys.path)), \
                 self.assertRaisesRegex(ValueError, expected):
                runner.main()
        self.assertFalse(state["held"])
        self.assertEqual(state["events"].count("fresh-science"), 1)
        self.assertEqual(state["events"].count("saved-verifier"), 1)
        self.assertTrue((self.folder / "execution-candidate.json").exists())
        self.assertTrue(runner.attempt_path(self.root, self.head).exists())
        self.assertFalse((self.folder / "summary.json").exists())
        self.assertFalse((self.folder / "execution-envelope.json").exists())
        self.assertIn("run_execution_valid = false", output.getvalue())
        self.assertNotIn("run_execution_valid = true", output.getvalue())

    def test_actual_main_with_final_protected_reread_failure_never_emits_valid_result(self):
        self.assert_run_refuses_finalization("final protected reread failed", final_tamper=True)

    def test_actual_run_rejects_closed_independent_receipt_replaced_after_read(self):
        self.assert_run_refuses_finalization("receipt|binding|changed", receipt_replaced=True)

    def test_actual_run_rejects_parent_runtime_drift_before_finalization(self):
        self.assert_run_refuses_finalization("runtime", runtime_drift=True)

    def test_saved_reconstruction_blocks_model_forwards_checkpoint_loading_and_training(self):
        import torch
        self.folder.mkdir(parents=True)
        context = dict(invocation_head=self.head, runtime={"identity": {"fixture": True}},
                       accepted_connection=self.connection())
        b.write_new_json(self.folder / "context.json", context)
        for phase in ("prepare", "resume"):
            b.write_new_json(self.folder / (phase + "-receipt.json"), {"outputs": []})
        candidate = self.candidate_fixture(context_sha=b.digest(context))
        science = types.SimpleNamespace(**vars(runner.spec()))
        summary = candidate["science_summary"]
        original = (torch.nn.Module.__call__, torch.load, torch.Tensor.backward, torch.save)
        operations = {
            "saved-only": lambda: copy.deepcopy(summary),
            "model-forward": lambda: torch.nn.Identity()(torch.zeros(1)),
            "checkpoint-read": lambda: torch.load(io.BytesIO()),
            "backward": lambda: torch.tensor(1.0, requires_grad=True).backward(),
            "checkpoint-write": lambda: torch.save({}, io.BytesIO()),
        }
        for name, operation in operations.items():
            with self.subTest(operation=name):
                science.verify_outputs = lambda *args, operation=operation: operation()
                with patch.object(runner, "spec", return_value=science), \
                     patch.object(runner, "accepted_connection", return_value=self.connection()), \
                     patch.object(runner, "verify_current_tests"), \
                     patch.object(runner, "validate_science_proof", return_value=summary):
                    if name == "saved-only":
                        self.assertEqual(runner.verify_saved_candidate(
                            self.root, self.folder, self.head, candidate, context), summary)
                    else:
                        with self.assertRaisesRegex(ValueError, "forbid"):
                            runner.verify_saved_candidate(self.root, self.folder, self.head, candidate, context)
                self.assertEqual((torch.nn.Module.__call__, torch.load, torch.Tensor.backward, torch.save), original)

    def test_current_loader_selects_affected_parent_and_three_consumer_modules(self):
        modules = ("tests_lm.test_v05_c352_text_memory_connection", "tests_lm.test_v05_c353_text_memory_session",
                   "tests_lm.test_v05_c353_session_resume", "tests_lm.test_v05_c353_execution")
        plan = runner.build_plan(self.head)
        observed = runner.validate_plan(plan)
        expected = [test.id() for name in modules
                    for test in runner.shared.flatten(unittest.defaultTestLoader.loadTestsFromName(name))]
        self.assertEqual(tuple(row["module"] for row in plan["groups"]), modules)
        self.assertEqual(observed, expected)
        self.assertEqual(len(observed), len(set(observed)))
        self.assertIn(self.id(), observed)
        self.assertFalse(any("test_verification_" in name or "c350_execution" in name for name in observed))

    def test_fresh_worker_command_has_isolation_and_distinct_unused_cache_paths(self):
        workers = [("module", 0), ("module", 1), ("module", 2), ("module", 3),
                   ("prepare", None), ("resume", None), ("verify", None)]
        prefixes = []
        for mode, index in workers:
            command = runner.fresh_command(self.root, self.folder, self.head, mode, context_sha="c" * 64,
                                           index=index, plan_sha="d" * 64 if index is not None else None,
                                           prepare_sha="e" * 64 if mode == "resume" else None,
                                           worker_token="f" * 32 if mode in ("prepare", "resume") else None)
            self.assertEqual(command[0], sys.executable)
            self.assertIn("-I", command)
            self.assertIn("-B", command)
            self.assertIn("faulthandler", command)
            self.assertEqual(command[command.index("--mode") + 1], mode)
            self.assertEqual(command[command.index("--context-sha256") + 1], "c" * 64)
            if index is not None:
                self.assertEqual(command[command.index("--module-index") + 1], str(index))
                self.assertEqual(command[command.index("--plan-sha256") + 1], "d" * 64)
            else:
                self.assertNotIn("--module-index", command)
                self.assertNotIn("--plan-sha256", command)
            prefix = next(value.split("=", 1)[1] for value in command if value.startswith("pycache_prefix="))
            prefixes.append(prefix)
            self.assertFalse(Path(prefix).exists())
        self.assertEqual(len(prefixes), len(set(prefixes)))


    def parent_publication_fixture(self):
        for name in (runner.C352_LOG_PATH, runner.C352_METADATA_PATH):
            raw = subprocess.check_output(["git", "-C", str(ROOT), "show", runner.C352_PUBLICATION_HEAD + ":" + name])
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.commit()

    def test_accepted_connection_reads_only_the_pinned_tracked_public_records(self):
        self.parent_publication_fixture()
        hashed = []
        def hash_file(path):
            hashed.append(Path(path))
            return b.sha256_file(path)
        with patch.object(runner, "C352_ACCEPTANCE_HEAD", self.head):
            result = runner.accepted_connection(self.root, self.head, hash_file)
            self.assertEqual(result, self.connection())
        self.assertEqual(set(hashed), {self.root / runner.C352_LOG_PATH, self.root / runner.C352_METADATA_PATH})
        self.assertFalse((self.root / "runs").exists())

    def test_accepted_parent_rejects_changed_metadata_blob_before_any_run(self):
        self.parent_publication_fixture()
        path = self.root / runner.C352_METADATA_PATH
        row = b.read_json(path)
        row["execution_head"] = "0" * 40
        path.write_bytes(b.canonical_bytes(row))
        self.commit()
        with patch.object(runner, "C352_ACCEPTANCE_HEAD", self.head), self.assertRaisesRegex(ValueError, "publication blob"):
            runner.accepted_connection(self.root, self.head)
        self.assertFalse(self.folder.exists())

    def test_parent_metadata_accepts_uniform_eol_but_rejects_mixed_bytes_without_repair(self):
        self.parent_publication_fixture()
        path = self.root / runner.C352_METADATA_PATH
        lf = path.read_bytes()
        self.assertTrue(lf.endswith(b"\n") and b"\r" not in lf)
        with patch.object(runner, "C352_ACCEPTANCE_HEAD", self.head):
            for raw in (lf, lf.replace(b"\n", b"\r\n")):
                path.write_bytes(raw)
                self.assertEqual(runner.accepted_connection(self.root, self.head), self.connection())
                self.assertEqual(path.read_bytes(), raw)
            mixed = lf[:-1].replace(b"\n", b"\r\n") + b"\n"
            path.write_bytes(mixed)
            with self.assertRaisesRegex(ValueError, "source byte/blob mismatch"):
                runner.accepted_connection(self.root, self.head)
            self.assertEqual(path.read_bytes(), mixed)

    def test_source_snapshot_after_real_torch_import_with_cwd_at_prospective_root(self):
        import torch
        self.assertTrue(torch.__version__)
        certificate = self.source_fixture()
        original = Path.cwd()
        try:
            os.chdir(self.root)
            current = runner.check_source_reuse(self.root, self.head, certificate)
        finally:
            os.chdir(original)
        self.assertEqual(set(current["unqualified_consumer"]), set(runner.ORIGINAL_CONSUMER))
        self.assertEqual(set(current["frozen"]) - set(certificate["current_source"]["frozen"]), set(runner.ADDITIONS))

    def phase_context(self):
        return dict(invocation_head=self.head, runtime=dict(identity={"fixture": True}, inventory={"files": {}}),
                    direct_inputs=[], source_pins={}, source={"fixture": True}, accepted_connection=self.connection())

    def write_phase(self, phase, context, context_sha, token, prepare_sha=None, *, pid=None):
        target = self.folder / "science"
        target.mkdir(parents=True, exist_ok=True)
        names = runner.spec().PREPARED_OUTPUTS if phase == "prepare" else runner.spec().FINAL_OUTPUTS
        for name in names:
            b.write_new_json(target / name, {"fixture_output": name})
        inventory = runner.output_inventory(self.root, self.folder,
            runner.spec().PREPARED_OUTPUTS if phase == "prepare" else runner.spec().OUTPUTS)
        launcher = 401 if phase == "prepare" else 501
        identity = dict(invocation_head=self.head, pid=pid or launcher + 1, parent_pid=launcher,
                        runtime_identity_sha256=b.digest(context["runtime"]["identity"]))
        result = dict(phase=phase, artifacts=inventory, sessions=runner.spec().work_inventory()["sessions"],
                      restore_cases=runner.spec().work_inventory()["restore_cases"],
                      summary={"prepared": True} if phase == "prepare" else self.science_summary())
        record = dict(schema="fold-c353-science-receipt-v1", phase=phase, invocation_head=self.head,
            context_sha256=context_sha, registration_sha256=b.digest(runner.registration()), identity=identity,
            native_load={"fixture": True}, outputs=inventory, result=result, seconds=0.01,
            prepare_receipt_sha256=prepare_sha, worker_token=token)
        proof = self.rewrite_phase(record, launcher)
        return record, proof

    def rewrite_phase(self, record, launcher):
        phase = record["phase"]
        receipt = self.folder / (phase + "-receipt.json")
        receipt.write_bytes(b.canonical_bytes(record))
        marker = dict(context_sha256=record["context_sha256"], phase=phase,
                      prepare_receipt_sha256=record["prepare_receipt_sha256"],
                      worker_token=record["worker_token"], **record["identity"])
        logfile = self.folder / (phase + ".log")
        logfile.write_text("".join("c353_" + phase + "_" + stage + " = " + b.canonical_bytes(marker).decode()
                                 for stage in ("begin", "complete")), encoding="utf-8")
        return dict(launcher_pid=launcher, process_relation="redirected-child", exit_code=0,
                    receipt_sha256=b.sha256_file(receipt), log_sha256=b.sha256_file(logfile),
                    worker_token=record["worker_token"])

    def phase_pair(self):
        context = self.phase_context()
        context_sha = b.digest(context)
        p, pp = self.write_phase("prepare", context, context_sha, "a" * 32)
        r, rp = self.write_phase("resume", context, context_sha, "b" * 32, pp["receipt_sha256"])
        return context, context_sha, {"prepare": p, "resume": r}, {"prepare": pp, "resume": rp}

    def test_phase_pair_binds_complete_outputs_processes_and_consumer_input_digest(self):
        context, context_sha, records, proofs = self.phase_pair()
        with patch.object(runner, "validate_load_receipt"):
            self.assertEqual(runner.validate_science_proof(self.root, self.folder, records, proofs,
                                                         context, context_sha), self.science_summary())
        self.assertEqual(records["resume"]["prepare_receipt_sha256"], proofs["prepare"]["receipt_sha256"])
        self.assertEqual(records["resume"]["outputs"][:len(runner.spec().PREPARED_OUTPUTS)], records["prepare"]["outputs"])

    def test_phase_pair_rejects_wrong_input_digest_count_launch_token_and_missing_phase(self):
        context, context_sha, records, proofs = self.phase_pair()
        mutations = {
            "producer-link": lambda r, p: r["resume"].update(prepare_receipt_sha256="0" * 64),
            "count": lambda r, p: r["resume"]["result"].update(restore_cases=1),
            "token": lambda r, p: p["resume"].update(worker_token="0" * 32),
            "missing": lambda r, p: r.pop("prepare"),
        }
        for label, mutate in mutations.items():
            with self.subTest(label=label):
                altered_records, altered_proofs = copy.deepcopy(records), copy.deepcopy(proofs)
                mutate(altered_records, altered_proofs)
                with patch.object(runner, "validate_load_receipt"), self.assertRaises(ValueError):
                    runner.validate_science_proof(self.root, self.folder, altered_records, altered_proofs, context, context_sha)

    def test_recycled_os_pid_is_allowed_with_distinct_parent_bound_worker_tokens(self):
        context, context_sha, records, proofs = self.phase_pair()
        records["resume"]["identity"]["pid"] = records["prepare"]["identity"]["pid"]
        proofs["resume"] = self.rewrite_phase(records["resume"], proofs["resume"]["launcher_pid"])
        with patch.object(runner, "validate_load_receipt"):
            self.assertEqual(runner.validate_science_proof(self.root, self.folder, records, proofs, context, context_sha),
                             self.science_summary())
        records["resume"]["worker_token"] = records["prepare"]["worker_token"]
        proofs["resume"] = self.rewrite_phase(records["resume"], proofs["resume"]["launcher_pid"])
        with patch.object(runner, "validate_load_receipt"), self.assertRaisesRegex(ValueError, "invocations must be distinct"):
            runner.validate_science_proof(self.root, self.folder, records, proofs, context, context_sha)

    def test_producer_output_tamper_stops_resume_before_native_model_loading(self):
        context = self.phase_context()
        context_sha = b.digest(context)
        prepared, proof = self.write_phase("prepare", context, context_sha, "a" * 32)
        path = self.folder / "science" / runner.spec().PREPARED_OUTPUTS[0]
        path.write_bytes(path.read_bytes() + b" ")
        identity = dict(prepared["identity"], pid=502, parent_pid=501)
        native = types.SimpleNamespace(load_native_models=unittest.mock.Mock())
        with patch.object(runner, "_worker_context", return_value=(context, identity)), \
             patch.object(runner, "native_spec", return_value=native), \
             patch.object(runner, "validate_load_receipt"), self.assertRaisesRegex(ValueError, "output bytes changed"):
            runner.science_worker(self.root, self.folder, self.head, context_sha, "resume",
                                  proof["receipt_sha256"], "b" * 32)
        native.load_native_models.assert_not_called()
        self.assertFalse((self.folder / "resume-receipt.json").exists())

    def test_actual_run_science_leases_producer_outputs_and_proofs_before_consumer_launch(self):
        context = self.phase_context()
        context_sha = b.digest(context)
        held, calls, launched_tokens = {}, [], []
        def hash_file(path):
            path = Path(path)
            value = b.sha256_file(path)
            old = held.setdefault(path, value)
            b.require(old == value, "fixture held bytes changed")
            return value
        def launch(root, command, logfile, label, *, timeout):
            self.assertEqual(root, self.root)
            phase = command[command.index("--mode") + 1]
            token = command[command.index("--worker-token") + 1]
            self.assertNotIn(token, launched_tokens)
            launched_tokens.append(token)
            if phase == "resume":
                required = {self.folder / "science" / name for name in runner.spec().PREPARED_OUTPUTS}
                required |= {self.folder / "prepare-receipt.json", self.folder / "prepare.log"}
                self.assertTrue(required <= set(held))
                prepare_sha = command[command.index("--prepare-sha256") + 1]
                self.assertEqual(prepare_sha, held[self.folder / "prepare-receipt.json"])
            else:
                self.assertNotIn("--prepare-sha256", command)
                prepare_sha = None
            record, proof = self.write_phase(phase, context, context_sha, token, prepare_sha)
            calls.append(phase)
            return proof["launcher_pid"]
        with patch.object(runner.shared, "run_logged", launch), patch.object(runner, "validate_load_receipt"):
            records, proofs = runner.run_science(self.root, self.folder, self.head, context, context_sha, hash_file)
        self.assertEqual(calls, ["prepare", "resume"])
        self.assertEqual(records["resume"]["result"]["summary"], self.science_summary())
        self.assertEqual(proofs["resume"]["worker_token"], launched_tokens[1])
        self.assertTrue({self.folder / "science" / name for name in runner.spec().OUTPUTS} <= set(held))

    def test_resume_command_requires_producer_digest_and_rejects_misplaced_worker_arguments(self):
        with self.assertRaisesRegex(ValueError, "producer receipt"):
            runner.fresh_command(self.root, self.folder, self.head, "resume", worker_token="a" * 32)
        with self.assertRaisesRegex(ValueError, "science token"):
            runner.fresh_command(self.root, self.folder, self.head, "verify", worker_token="a" * 32)
        with self.assertRaisesRegex(ValueError, "module arguments"):
            runner.fresh_command(self.root, self.folder, self.head, "prepare", index=0, worker_token="a" * 32)


    def test_actual_worker_dispatch_restores_native_models_then_calls_full_prepare_or_resume(self):
        self.folder.mkdir(parents=True)
        context = self.phase_context()
        context_sha = b.digest(context)
        science = types.SimpleNamespace(**vars(runner.spec()))
        texts, stacks = {"fixture-text": object()}, (object(),)
        events = []
        def load(*args, **kwargs):
            self.assertEqual(args, (self.root / runner.C350_SUMMARY_PATH, self.root / runner.C223_SUMMARY_PATH))
            self.assertEqual(kwargs, dict(root=self.root, source_pins=context["source_pins"]))
            events.append("restore-native-models")
            return texts, stacks, {"fixture": True}
        def execute(phase, folder, observed_texts, observed_stacks, **kwargs):
            self.assertEqual(kwargs, {}, "native worker must not pass a reduced fixture")
            self.assertEqual(events[-1], "restore-native-models")
            self.assertIs(observed_texts, texts)
            self.assertIs(observed_stacks, stacks)
            folder.mkdir(parents=True, exist_ok=True)
            names = science.PREPARED_OUTPUTS if phase == "prepare" else science.FINAL_OUTPUTS
            for name in names:
                b.write_new_json(folder / name, {"fixture_output": name})
            artifacts = runner.output_inventory(self.root, self.folder,
                science.PREPARED_OUTPUTS if phase == "prepare" else science.OUTPUTS)
            events.append(phase)
            return dict(phase=phase, sessions=science.work_inventory()["sessions"],
                        restore_cases=science.work_inventory()["restore_cases"], artifacts=artifacts,
                        summary={"prepared": True} if phase == "prepare" else self.science_summary())
        science.prepare = lambda *args, **kwargs: execute("prepare", *args, **kwargs)
        science.resume = lambda *args, **kwargs: execute("resume", *args, **kwargs)
        for phase, token, pid in (("prepare", "a" * 32, 402), ("resume", "b" * 32, 502)):
            prepare_sha = b.sha256_file(self.folder / "prepare-receipt.json") if phase == "resume" else None
            identity = dict(invocation_head=self.head, pid=pid, parent_pid=pid - 1,
                            runtime_identity_sha256=b.digest(context["runtime"]["identity"]))
            with patch.object(runner, "spec", return_value=science), \
                 patch.object(runner, "native_spec", return_value=types.SimpleNamespace(load_native_models=load)), \
                 patch.object(runner, "_worker_context", return_value=(context, identity)), \
                 patch.object(runner, "validate_load_receipt"), \
                 patch.object(runner.shared, "phase_identity", return_value=identity), \
                 patch.object(b, "source_snapshot", return_value=context["source"]), \
                 patch.object(b, "verify_direct_inputs"), \
                 patch.object(runner, "accepted_connection", return_value=self.connection()), \
                 patch.object(runner, "active_guard", return_value=self.head), \
                 contextlib.redirect_stdout(io.StringIO()):
                runner.science_worker(self.root, self.folder, self.head, context_sha, phase, prepare_sha, token)
            row = b.read_json(self.folder / (phase + "-receipt.json"))
            self.assertEqual(row["worker_token"], token)
            self.assertEqual(row["prepare_receipt_sha256"], prepare_sha)
        self.assertEqual(events, ["restore-native-models", "prepare", "restore-native-models", "resume"])


if __name__ == "__main__":
    unittest.main()
