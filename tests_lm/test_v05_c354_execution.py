"""C354 execution contracts using disposable repositories and explicit fixtures.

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

from tools import c354_execution as runner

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


class C354ExecutionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="fold-c354-execution-")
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
        self.folder = self.root / "runs" / ("c354-text-memory-commands-" + "1" * 32)

    def git(self, *arguments):
        return b.git(self.root, *arguments)

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-m", "fixture")
        self.head = self.git("rev-parse", "HEAD")

    def handoff(self, *, formal="C354 ACTIVE / NOT YET JUDGED", review="PASS", extra=""):
        reviewed = self.head
        text = ("# fixture\n## Formal state\n" + formal + "\n"
                + "c354_post_authoring_review = " + review + "\n"
                + "c354_reviewed_source_head = " + reviewed + "\n"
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

    def session(self):
        return dict(runner.parent_registration(), scientific_status="PASS", scientific_execution_valid=True,
                    parent_science_reexecuted=False, parent_raw_archives_read=False)

    def science_summary(self, status="FAIL"):
        return dict(schema="fold-c354-text-memory-commands-summary-v1", experiment_id=runner.EXPERIMENT_ID,
                    scientific_status=status, new_training_steps=runner.spec().work_inventory()["new_training_steps"],
                    frozen_models_unchanged=True, gate_f_candidate=False, production_adoption=False)

    def training_receipt(self):
        native = runner.native_spec()
        fingerprints = dict(text={str(seed): "a" * 64 for seed in native.TEXT_SEEDS},
                            memory={str(i): {family: "b" * 64 for family in native.MEMORY_FAMILIES}
                                    for i in range(len(native.MEMORY_STACKS))})
        return dict(policy=runner.TRAINING_POLICY, frozen_before=fingerprints,
                    frozen_after=copy.deepcopy(fingerprints), frozen_models_unchanged=True,
                    optimizer_constructions=5, trained_selectors=5, selector_instances=10,
                    torch_checkpoint_writes=0, frozen_models_trainable=False)

    def candidate_fixture(self, *, context_sha="a" * 64, status="FAIL"):
        plan = runner.build_plan(self.head)
        return dict(schema="fold-c354-execution-candidate-v1", experiment_id=runner.EXPERIMENT_ID,
            stage=runner.STAGE, execution_revision=runner.EXECUTION_REVISION, invocation_head=self.head,
            context_sha256=context_sha, registration_sha256=b.digest(runner.registration()),
            certificate_sha256=runner.CERTIFICATE_SHA, runtime_identity_sha256=b.digest({"fixture": True}),
            accepted_session=self.session(), current_tests=dict(plan=plan), science_proof={}, science_summary=self.science_summary(status),
            phase_seconds={}, claims=runner.execution_claims())

    def verifier_receipt(self, candidate):
        return dict(schema="fold-c354-independent-v1", status="PASS", invocation_head=self.head,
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
            self.assertEqual((root, folder, label), (self.root, self.folder, "c354-execution"))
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
            return dict(schema="fold-c354-test-evidence-v1", plan=plan,
                        tests=len(runner.validate_plan(plan)), modules=len(plan["groups"]),
                        successful=True, proofs=[])

        def science(root, folder, head, context, context_sha):
            self.assertTrue(state["held"])
            self.assertIn("current-tests", state["events"])
            state["events"].append("fresh-science")
            return dict(summary=self.science_summary(), outputs=[], native_load={},
                        training_scope=self.training_receipt()), {}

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
                "c354_independent_verifier = " + b.canonical_bytes(marker).decode("utf-8"), encoding="utf-8")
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
             patch.object(runner, "accepted_session", return_value=self.session()), \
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
            "docs/c353-session-resume-preregistration.md", "docs/c353-execution-registration.md",
            "docs/experiment-ledger-addendum-c353-acceptance.md",
            "fold_lm/v05/memory_command_selector.py", "fold_lm/v05/text_memory_commands.py",
            "fold_lm/v05_benchmarks/c354_command_data.py", "fold_lm/v05_benchmarks/c354_command_evidence.py",
            "fold_lm/v05_benchmarks/model_c354_text_memory_commands.py",
            "tests_lm/test_v05_c354_memory_command_selector.py", "tests_lm/test_v05_c354_text_memory_commands.py",
            "tests_lm/test_v05_c354_command_evidence.py", "tests_lm/test_v05_c354_text_memory_commands_science.py",
            "tests_lm/test_v05_c354_execution.py",
            "tools/c354_execution.py", "tools/invoke_c354.ps1",
            "docs/c354-text-memory-commands-preregistration.md", "docs/c354-execution-registration.md"}
        self.assertEqual(set(value["allowed_additions"]), expected_additions)
        self.assertEqual(set(value["original_unqualified_consumer"]), b.NON_BASELINE_CONSUMER_FILES)
        self.assertEqual(value["parent_acceptance"], runner.parent_registration())
        self.assertEqual(value["science_processes"], ["science"])
        self.assertTrue(value["scientific_training_requested"])
        self.assertEqual(value["training_policy"], runner.TRAINING_POLICY)
        self.assertFalse(value["existing_models_trainable"])
        self.assertFalse(value["historical_tests_reexecuted"])
        self.assertFalse(value["shared_baseline_tests_reexecuted"])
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
                    new = self.root.parent / "outside-c354-input" / old.name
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
        cases = ("C351 DEFERRED UNEXECUTED\nC354 PREPARED / NOT ACTIVE",
                 "C351 ACTIVE / NOT YET JUDGED",
                 "C354 ACTIVE / NOT YET JUDGED\nC351 ACTIVE / NOT YET JUDGED",
                 "C354 ACTIVE / NOT YET JUDGED\nC351 ACTIVE / UNKNOWN",
                 "C354 ACTIVE / INVALID ATTEMPT RECOVERY")
        for formal in cases:
            with self.subTest(formal=formal):
                self.handoff(formal=formal)
                with self.assertRaises(ValueError):
                    runner.active_guard(self.root, self.head)

    def test_active_guard_rejects_pending_review_and_duplicate_formal_section(self):
        for kwargs in (dict(review="PENDING"), dict(extra="## Formal state\nC354 ACTIVE / NOT YET JUDGED\n")):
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
        marker = self.root / "runs/c354-attempts" / (self.head + ".json")
        before = marker.read_bytes()
        self.assertTrue(self.folder.is_dir())
        self.assertFalse((self.folder / "execution.log").exists())
        another = self.root / "runs" / ("c354-text-memory-commands-" + "2" * 32)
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
        another = self.root / "runs" / ("c354-text-memory-commands-" + "3" * 32)
        with self.assertRaises((ValueError, FileExistsError)):
            runner.claim_attempt(self.root, self.head, another)
        self.assertFalse(another.exists())

    def test_reserve_main_does_not_claim_when_preflight_fails(self):
        arguments = ["c354_execution.py", "--root", str(self.root), "--folder", str(self.folder),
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
        self.assertFalse((self.root / "runs/c354-attempts").exists())

    def test_actual_reserve_preflight_rejects_changed_qualified_runtime_before_claim(self):
        self.handoff()
        arguments = ["c354_execution.py", "--root", str(self.root), "--folder", str(self.folder),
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
        self.assertFalse((self.root / "runs/c354-attempts").exists())

    def test_actual_reserve_preflight_rejects_missing_baseline_ancestry_before_claim(self):
        self.handoff()
        arguments = ["c354_execution.py", "--root", str(self.root), "--folder", str(self.folder),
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
        self.assertFalse((self.root / "runs/c354-attempts").exists())

    def test_isolated_real_entry_rejects_stale_head_without_reserving(self):
        folder = ROOT / "runs" / (runner.RUN_PREFIX + uuid.uuid4().hex)
        unused = self.root / "unused-entry-bytecode"
        command = [sys.executable, "-I", "-B", "-X", "pycache_prefix=" + str(unused),
                   str(ROOT / "tools/c354_execution.py"), "--root", str(ROOT), "--folder", str(folder),
                   "--expected-head", "0" * 40, "--mode", "reserve"]
        result = subprocess.run(command, cwd=self.root, capture_output=True, text=True,
                                encoding="utf-8", errors="strict", timeout=90)
        self.assertNotEqual(result.returncode, 0)
        self.assertRegex(result.stderr, "stale invocation HEAD|wrong branch")
        self.assertNotIn("ModuleNotFoundError", result.stderr)
        self.assertNotIn("c354_attempt =", result.stdout)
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
        proof = dict(receipt_sha256=b.sha256_file(self.folder / "independent-verification.json"),
                     log_sha256=b.sha256_file(self.folder / "independent-verification.log"))
        self.assertEqual(summary["independent_verifier_proof"], proof)
        self.assertEqual(envelope["independent_verifier_proof"], proof)
        self.assertIn("run_execution_valid = true", output.getvalue())

    def assert_run_refuses_finalization(self, expected, **options):
        output = io.StringIO()
        with self.execution_fixture(**options) as state:
            arguments = ["c354_execution.py", "--root", str(self.root), "--folder", str(self.folder),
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
                       accepted_session=self.session())
        b.write_new_json(self.folder / "context.json", context)
        b.write_new_json(self.folder / "science-receipt.json", {"outputs": []})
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
                     patch.object(runner, "accepted_session", return_value=self.session()), \
                     patch.object(runner, "verify_current_tests"), \
                     patch.object(runner, "validate_science_proof", return_value=summary):
                    if name == "saved-only":
                        self.assertEqual(runner.verify_saved_candidate(
                            self.root, self.folder, self.head, candidate, context), summary)
                    else:
                        with self.assertRaisesRegex(ValueError, "forbid"):
                            runner.verify_saved_candidate(self.root, self.folder, self.head, candidate, context)
                self.assertEqual((torch.nn.Module.__call__, torch.load, torch.Tensor.backward, torch.save), original)

    def test_current_loader_selects_affected_parents_and_new_command_modules(self):
        modules = ("tests_lm.test_v05_c352_text_memory_connection", "tests_lm.test_v05_c353_text_memory_session",
                   "tests_lm.test_v05_c353_session_resume", "tests_lm.test_v05_c354_memory_command_selector",
                   "tests_lm.test_v05_c354_text_memory_commands", "tests_lm.test_v05_c354_command_evidence",
                   "tests_lm.test_v05_c354_text_memory_commands_science",
                   "tests_lm.test_v05_c354_execution")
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
        workers = [("module", i) for i in range(len(runner.TEST_MODULES))] + [("science", None), ("verify", None)]
        prefixes = []
        for mode, index in workers:
            command = runner.fresh_command(self.root, self.folder, self.head, mode, context_sha="c" * 64,
                                           index=index, plan_sha="d" * 64 if index is not None else None)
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

    def test_fresh_command_rejects_missing_context_or_misplaced_module_arguments(self):
        invalid = (("science", {}), ("science", {"context_sha": "bad"}),
                   ("science", {"context_sha": "c" * 64, "index": 0, "plan_sha": "d" * 64}),
                   ("verify", {"context_sha": "c" * 64, "plan_sha": "d" * 64}),
                   ("module", {"context_sha": "c" * 64}),
                   ("module", {"context_sha": "c" * 64, "index": True, "plan_sha": "d" * 64}))
        for mode, kwargs in invalid:
            with self.subTest(mode=mode, kwargs=kwargs), self.assertRaises(ValueError):
                runner.fresh_command(self.root, self.folder, self.head, mode, **kwargs)


    def parent_publication_fixture(self):
        for name in (runner.C353_LOG_PATH, runner.C353_METADATA_PATH):
            raw = subprocess.check_output(["git", "-C", str(ROOT), "show", runner.C353_PUBLICATION_HEAD + ":" + name])
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.commit()

    def test_accepted_session_reads_only_the_pinned_tracked_public_records(self):
        self.parent_publication_fixture()
        hashed = []
        def hash_file(path):
            hashed.append(Path(path))
            return b.sha256_file(path)
        with patch.object(runner, "C353_ACCEPTANCE_HEAD", self.head):
            result = runner.accepted_session(self.root, self.head, hash_file)
            self.assertEqual(result, self.session())
        self.assertEqual(set(hashed), {self.root / runner.C353_LOG_PATH, self.root / runner.C353_METADATA_PATH})
        self.assertFalse((self.root / "runs").exists())

    def test_accepted_parent_rejects_changed_metadata_blob_before_any_run(self):
        self.parent_publication_fixture()
        path = self.root / runner.C353_METADATA_PATH
        row = b.read_json(path)
        row["execution_head"] = "0" * 40
        path.write_bytes(b.canonical_bytes(row))
        self.commit()
        with patch.object(runner, "C353_ACCEPTANCE_HEAD", self.head), self.assertRaisesRegex(ValueError, "publication blob"):
            runner.accepted_session(self.root, self.head)
        self.assertFalse(self.folder.exists())

    def test_parent_metadata_accepts_uniform_eol_but_rejects_mixed_bytes_without_repair(self):
        self.parent_publication_fixture()
        path = self.root / runner.C353_METADATA_PATH
        lf = path.read_bytes()
        self.assertTrue(lf.endswith(b"\n") and b"\r" not in lf)
        with patch.object(runner, "C353_ACCEPTANCE_HEAD", self.head):
            for raw in (lf, lf.replace(b"\n", b"\r\n")):
                path.write_bytes(raw)
                self.assertEqual(runner.accepted_session(self.root, self.head), self.session())
                self.assertEqual(path.read_bytes(), raw)
            mixed = lf[:-1].replace(b"\n", b"\r\n") + b"\n"
            path.write_bytes(mixed)
            with self.assertRaisesRegex(ValueError, "source byte/blob mismatch"):
                runner.accepted_session(self.root, self.head)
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

    def tiny_frozen_models(self):
        import torch
        native = runner.native_spec()
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(404)
            texts = {seed: torch.nn.Linear(1, 1).eval().requires_grad_(False) for seed in native.TEXT_SEEDS}
            stacks = tuple({family: torch.nn.Linear(1, 1).eval().requires_grad_(False)
                            for family in native.MEMORY_FAMILIES} for _ in native.MEMORY_STACKS)
        return texts, stacks

    def tiny_selector_type(self):
        import torch
        class TinySelector(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.weight = torch.nn.Parameter(torch.tensor([0.25]))
                self.bias = torch.nn.Parameter(torch.tensor([0.0]))

            def forward(self, value):
                return self.weight * value + self.bias
        return TinySelector

    def test_selector_scope_allows_new_owned_parameters_and_restores_global_hooks(self):
        import torch
        from fold_lm.v05 import memory_command_selector as selectors
        tiny = self.tiny_selector_type()
        texts, stacks = self.tiny_frozen_models()
        before = runner.native_spec().fingerprints(texts, stacks)
        originals = (torch.optim.Optimizer.__init__, torch.save, selectors.CommandSelector.__init__)
        with patch.object(selectors, "CommandSelector", tiny):
            constructor = tiny.__init__
            with runner.selector_training_scope(texts, stacks) as result:
                model = tiny()
                optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
                model(torch.tensor([1.0])).sum().backward()
                optimizer.step()
                self.assertNotEqual(model.weight.item(), 0.25)
            self.assertIs(tiny.__init__, constructor)
        self.assertEqual((torch.optim.Optimizer.__init__, torch.save, selectors.CommandSelector.__init__), originals)
        self.assertEqual(runner.native_spec().fingerprints(texts, stacks), before)
        self.assertEqual(result["optimizer_constructions"], 1)
        self.assertEqual(result["trained_selectors"], 1)
        self.assertIs(result["frozen_models_unchanged"], True)

    def test_guarded_real_selector_adam_training_uses_only_new_parameters(self):
        from fold_lm.v05 import memory_command_selector as selectors
        texts, stacks = self.tiny_frozen_models()
        commands = ["fixture command " + str(i) for i in range(len(selectors.LABELS))]
        with runner.selector_training_scope(texts, stacks) as result:
            model, trace = selectors.train_selector(commands, list(selectors.LABELS), selectors.SEEDS[0], steps=1)
        self.assertIsInstance(model, selectors.CommandSelector)
        self.assertEqual(trace["steps"], 1)
        self.assertEqual(trace["train_rows"], len(commands))
        self.assertEqual(result["optimizer_constructions"], 1)
        self.assertEqual(result["trained_selectors"], 1)
        self.assertEqual(result["selector_instances"], 1)
        self.assertIs(result["frozen_models_unchanged"], True)

    def test_selector_scope_rejects_preexisting_foreign_frozen_or_mixed_parameters(self):
        import torch
        from fold_lm.v05 import memory_command_selector as selectors
        tiny = self.tiny_selector_type()
        texts, stacks = self.tiny_frozen_models()
        preexisting = tiny()
        foreign = torch.nn.Parameter(torch.tensor([0.5]))
        cases = ("preexisting", "foreign", "frozen", "mixed", "subset", "duplicate")
        with patch.object(selectors, "CommandSelector", tiny):
            for kind in cases:
                with self.subTest(kind=kind), runner.selector_training_scope(texts, stacks) as result:
                    first, second = tiny(), tiny()
                    parameters = {"preexisting": list(preexisting.parameters()), "foreign": [foreign],
                                  "frozen": list(next(iter(texts.values())).parameters()),
                                  "mixed": list(first.parameters()) + list(second.parameters()),
                                  "subset": [first.weight], "duplicate": [first.weight, first.weight]}[kind]
                    with self.assertRaisesRegex(ValueError, "selector|parameters"):
                        torch.optim.SGD(parameters, lr=0.1)
                self.assertEqual(result["optimizer_constructions"], 0)

    def test_selector_scope_rejects_second_optimizer_and_torch_checkpoint_writes(self):
        import torch
        from fold_lm.v05 import memory_command_selector as selectors
        texts, stacks = self.tiny_frozen_models()
        tiny = self.tiny_selector_type()
        with patch.object(selectors, "CommandSelector", tiny), runner.selector_training_scope(texts, stacks):
            model = tiny()
            optimizer = torch.optim.SGD([{"params": list(model.parameters())}], lr=0.1)
            with self.assertRaisesRegex(ValueError, "one complete optimizer"):
                torch.optim.SGD(model.parameters(), lr=0.1)
            other = tiny()
            with self.assertRaisesRegex(ValueError, "foreign or frozen"):
                optimizer.add_param_group({"params": list(other.parameters())})
            with self.assertRaisesRegex(ValueError, "foreign or frozen"):
                optimizer.add_param_group({"params": list(next(iter(texts.values())).parameters())})
            with self.assertRaisesRegex(ValueError, "torch.save is forbidden"):
                torch.save(model.state_dict(), io.BytesIO())

    def test_selector_scope_rejects_frozen_weight_or_training_mode_changes(self):
        import torch
        for kind in ("weight", "training", "requires_grad", "gradient"):
            texts, stacks = self.tiny_frozen_models()
            model = next(iter(texts.values()))
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "frozen|fingerprints"):
                with runner.selector_training_scope(texts, stacks):
                    if kind == "weight":
                        with torch.no_grad():
                            model.weight.add_(1)
                    elif kind == "training":
                        model.train()
                    elif kind == "requires_grad":
                        model.weight.requires_grad_(True)
                    else:
                        model.weight.grad = torch.ones_like(model.weight)

    def test_training_receipt_binds_all_frozen_families_and_five_selector_optimizers(self):
        valid = self.training_receipt()
        self.assertEqual(runner.validate_training_scope(valid), valid)
        mutations = (("optimizer_constructions", 4), ("trained_selectors", 6),
                     ("selector_instances", 4), ("torch_checkpoint_writes", 1),
                     ("frozen_models_trainable", True), ("frozen_models_unchanged", False),
                     ("optimizer_constructions", True), ("policy", "unrestricted"))
        for field, value in mutations:
            changed = copy.deepcopy(valid)
            changed[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                runner.validate_training_scope(changed)
        changed = copy.deepcopy(valid)
        changed["frozen_after"]["text"][str(runner.native_spec().TEXT_SEEDS[0])] = "f" * 64
        with self.assertRaisesRegex(ValueError, "preservation"):
            runner.validate_training_scope(changed)
        changed = copy.deepcopy(valid)
        changed["frozen_before"]["memory"]["0"].pop("writer")
        with self.assertRaisesRegex(ValueError, "families"):
            runner.validate_training_scope(changed)

    def test_scientific_summary_requires_registered_new_training_and_frozen_preservation(self):
        summary = self.science_summary()
        self.assertEqual(runner.validate_scientific_summary(summary), summary)
        for key, value in (("new_training_steps", 0), ("new_training_steps", True),
                           ("frozen_models_unchanged", False), ("gate_f_candidate", True),
                           ("production_adoption", True), ("scientific_status", "INVALID")):
            changed = dict(summary, **{key: value})
            with self.subTest(key=key), self.assertRaises(ValueError):
                runner.validate_scientific_summary(changed)

    def test_actual_science_worker_loads_frozen_models_before_full_command_training_dispatch(self):
        import torch
        from fold_lm.v05 import memory_command_selector as selectors
        texts, stacks = self.tiny_frozen_models()
        tiny = self.tiny_selector_type()
        native = types.SimpleNamespace(**vars(runner.native_spec()))
        science = types.SimpleNamespace(**vars(runner.spec()))
        context = dict(invocation_head=self.head, runtime=dict(identity={"fixture": True}),
                       source={"fixture": True}, source_pins={"fixture.py": "f" * 40},
                       direct_inputs=[{"fixture": True}], accepted_session=self.session())
        identity = dict(invocation_head=self.head, pid=11, parent_pid=10,
                        runtime_identity_sha256=b.digest(context["runtime"]["identity"]))
        events = []
        loaded = {"fixture_native_load": True}
        originals = (torch.nn.Module.__call__, torch.optim.Optimizer.__init__, torch.save)

        def load(primary, memory, *, root, source_pins):
            self.assertEqual((primary, memory, root, source_pins),
                             (self.root / runner.C350_SUMMARY_PATH, self.root / runner.C223_SUMMARY_PATH,
                              self.root, context["source_pins"]))
            self.assertIsNot(torch.nn.Module.__call__, originals[0])
            self.assertIsNot(torch.optim.Optimizer.__init__, originals[1])
            events.append("load-frozen")
            return texts, stacks, loaded

        def run_science(folder, received_texts, received_stacks):
            self.assertEqual(events, ["load-frozen", "check-load"])
            self.assertIs(received_texts, texts)
            self.assertIs(received_stacks, stacks)
            self.assertIs(torch.nn.Module.__call__, originals[0])
            events.append("full-new-science")
            for _ in runner.native_spec().TEXT_SEEDS:
                model = tiny()
                torch.optim.SGD(model.parameters(), lr=0.1)
            for _ in runner.native_spec().TEXT_SEEDS:
                tiny()
            folder.mkdir(parents=True)
            for name in science.OUTPUTS:
                b.write_new_json(folder / name, {"fixture_output": name})
            return dict(summary=self.science_summary(),
                        artifacts=runner.output_inventory(self.root, self.folder, science.OUTPUTS))

        native.load_native_models = load
        science.run_science = run_science
        self.folder.mkdir(parents=True)
        with patch.object(selectors, "CommandSelector", tiny), \
             patch.object(runner, "native_spec", return_value=native), \
             patch.object(runner, "spec", return_value=science), \
             patch.object(runner, "_worker_context", return_value=(context, identity)), \
             patch.object(runner, "validate_load_receipt", side_effect=lambda *args: events.append("check-load")), \
             patch.object(runner.shared, "phase_identity", return_value=identity), \
             patch.object(b, "source_snapshot", return_value=context["source"]), \
             patch.object(b, "verify_direct_inputs") as verify_inputs, \
             patch.object(runner, "accepted_session", return_value=self.session()), \
             patch.object(runner, "active_guard"), contextlib.redirect_stdout(io.StringIO()):
            runner.science_worker(self.root, self.folder, self.head, "c" * 64)
        self.assertEqual(events, ["load-frozen", "check-load", "full-new-science"])
        verify_inputs.assert_called_once_with(self.root, context["direct_inputs"])
        record = b.read_json(self.folder / "science-receipt.json")
        self.assertEqual(record["training_scope"]["optimizer_constructions"], 5)
        self.assertEqual(record["training_scope"]["selector_instances"], 10)
        self.assertEqual(record["native_load"], loaded)
        self.assertEqual(record["summary"], self.science_summary())
        self.assertEqual((torch.nn.Module.__call__, torch.optim.Optimizer.__init__, torch.save), originals)

    def test_science_process_proof_rejects_training_scope_and_output_tampering(self):
        target = self.folder / "science"
        target.mkdir(parents=True)
        for name in runner.spec().OUTPUTS:
            b.write_new_json(target / name, {"fixture_output": name})
        context = dict(invocation_head=self.head, runtime=dict(identity={"fixture": True}),
                       direct_inputs=[], source_pins={})
        identity = dict(invocation_head=self.head, pid=102, parent_pid=101,
                        runtime_identity_sha256=b.digest(context["runtime"]["identity"]))
        record = dict(schema="fold-c354-science-receipt-v1", invocation_head=self.head,
                      context_sha256="c" * 64, registration_sha256=b.digest(runner.registration()),
                      identity=identity, native_load={}, training_scope=self.training_receipt(),
                      outputs=runner.output_inventory(self.root, self.folder, runner.spec().OUTPUTS),
                      summary=self.science_summary(), seconds=0.1)
        receipt, logfile = self.folder / "science-receipt.json", self.folder / "science.log"
        marker = dict(context_sha256="c" * 64, **identity)
        logfile.write_bytes(b"".join(("c354_science_" + label + " = ").encode() + b.canonical_bytes(marker)
                                    for label in ("begin", "complete")))

        def proof():
            receipt.write_bytes(b.canonical_bytes(record))
            return dict(launcher_pid=101, process_relation="redirected-child", exit_code=0,
                        receipt_sha256=b.sha256_file(receipt), log_sha256=b.sha256_file(logfile))

        with patch.object(runner, "validate_load_receipt"):
            evidence = proof()
            self.assertEqual(runner.validate_science_proof(self.root, self.folder, record, evidence,
                                                         context, "c" * 64), self.science_summary())
            record["training_scope"]["trained_selectors"] = 4
            with self.assertRaisesRegex(ValueError, "five new selectors"):
                runner.validate_science_proof(self.root, self.folder, record, proof(), context, "c" * 64)
            record["training_scope"] = self.training_receipt()
            evidence = proof()
            (target / runner.spec().OUTPUTS[0]).write_bytes(b'{"tampered":true}\n')
            with self.assertRaisesRegex(ValueError, "output inventory changed"):
                runner.validate_science_proof(self.root, self.folder, record, evidence, context, "c" * 64)



if __name__ == "__main__":
    unittest.main()
