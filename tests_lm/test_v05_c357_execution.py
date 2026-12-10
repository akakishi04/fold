"""C357 execution contracts using disposable repositories and explicit fixtures.

These tests do not load native scientific checkpoints, run the historical test
suite, publish project logs, or claim a qualified Windows execution.
"""
from __future__ import annotations

import contextlib
import copy
from functools import lru_cache
import io
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import uuid

from tools import c357_execution as runner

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


class C357ExecutionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="fold-c357-execution-")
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
        self.folder = self.root / "runs" / ("c357-command-coverage-" + "1" * 32)


    def git(self, *arguments):
        return b.git(self.root, *arguments)


    def commit(self):
        self.git("add", ".")
        self.git("commit", "-m", "fixture")
        self.head = self.git("rev-parse", "HEAD")


    def handoff(self, *, formal="C357 ACTIVE / INVALID ATTEMPT RECOVERY", review="PASS", extra=""):
        reviewed = self.head
        text = ("# fixture\n## Formal state\n" + formal + "\n"
                + "c357_post_authoring_review = " + review + "\n"
                + "c357_reviewed_source_head = " + reviewed + "\n"
                + "## Operational state\nC350-VERIFICATION-BASELINE-1 QUALIFIED / ACCEPTED\n"
                + "qualification_acceptance = ACCEPTED\n"
                + "accepted_certificate_sha256 = c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5\n"
                + extra)
        (self.root / "docs/experiment-ledger-and-handoff.md").write_text(text, encoding="utf-8")
        self.commit()
        return reviewed


    def recovery_fixture(self):
        # Use public bytes from the immutable failed invocation. The disposable
        # history substitutes only its own publication commit for the ancestry check.
        for name in (runner.R0_LOG_PATH, runner.R0_METADATA_PATH):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(subprocess.check_output([
                "git", "-C", str(ROOT), "show", runner.R0_PUBLICATION + ":" + name]))
        self.commit()
        publication, original = self.head, b.git
        def fixture_git(root, *args):
            if args[:3] == ("merge-base", "--is-ancestor", runner.R0_PUBLICATION):
                args = (*args[:2], publication, *args[3:])
            return original(root, *args)
        self.enterContext(patch.object(b, "git", fixture_git))
        previous = self.root / "runs" / (runner.RUN_PREFIX + "0" * 32)
        previous.mkdir(parents=True)
        log = previous / "execution.log"
        log.write_bytes((self.root / runner.R0_LOG_PATH).read_bytes().replace(b"\n", b"\r\n"))
        marker = self.root / runner.R0_ATTEMPT_DIRECTORY / (runner.R0_HEAD + ".json")
        marker.parent.mkdir()
        b.write_new_json(marker, dict(schema="fold-c357-attempt-v1", experiment_id=runner.EXPERIMENT_ID,
            invocation_head=runner.R0_HEAD, folder=previous.relative_to(self.root).as_posix(),
            certificate_sha256=runner.CERTIFICATE_SHA, automatic_retry=False))
        return marker, log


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


    def parent(self):
        return dict(runner.parent_registration(), scientific_status="FAIL", scientific_execution_valid=True,
                    parent_science_reexecuted=False, parent_raw_archives_read=False)

    def science_summary(self, status="FAIL", *, source_pins=None):
        return dict(schema="fold-c357-command-coverage-summary-v1", experiment_id=runner.EXPERIMENT_ID,
                    stage=runner.STAGE, revision=runner.EXECUTION_REVISION, commit_sha=self.head,
                    source_pins={} if source_pins is None else source_pins, status=status,
                    scientific_execution_valid=True, test_fixture=False,
                    work=runner.spec().work_inventory(), comparative_gate_pass=status == "PASS",
                    gates={}, absolute_readiness=False, paired_comparison={}, metrics={}, artifacts=[],
                    models=dict(initial_state_equal_across_arms=True, inactive_rows_unchanged=True),
                    claims={key: False for key in (
                        "regression_is_fresh_holdout", "automatic_operation_adoption", "memory_integration",
                        "full_session_noop_state_preservation", "gate_f_passed", "c356_verdict_changed",
                        "parent_model_training", "parent_weight_loading", "general_language",
                        "pure_coverage_causal_proof", "superiority_population_significance", "test_fixture_only")})

    def training_receipt(self):
        selector = runner.selector_spec()
        pairs = [(seed, arm) for seed in selector.SEEDS for arm in selector.ARMS]
        instances = [dict(index=index, seed=seed, arm=arm, allocated_parameters=selector.PARAMETERS)
                     for index, (seed, arm) in enumerate(pairs * 3)]
        optimizers = [dict(index=index, selector_instance=index + len(pairs), seed=seed, arm=arm,
                          allocated_parameters=selector.PARAMETERS, updates=selector.STEPS)
                      for index, (seed, arm) in enumerate(pairs)]
        return dict(policy=runner.TRAINING_POLICY, selector_instances=len(instances),
                    instance_inventory=instances, optimizer_constructions=len(optimizers),
                    trained_selectors=len(pairs), optimizer_inventory=optimizers,
                    optimizer_updates=len(pairs) * selector.STEPS, torch_checkpoint_reads=0,
                    torch_checkpoint_writes=0, parent_models_loaded=0, parent_models_trainable=False)

    def candidate_fixture(self, *, context_sha="a" * 64, status="FAIL"):
        plan = runner.build_plan(self.head)
        return dict(schema="fold-c357-execution-candidate-v1", experiment_id=runner.EXPERIMENT_ID,
            stage=runner.STAGE, execution_revision=runner.EXECUTION_REVISION, invocation_head=self.head,
            context_sha256=context_sha, registration_sha256=b.digest(runner.registration()),
            certificate_sha256=runner.CERTIFICATE_SHA, runtime_identity_sha256=b.digest({"fixture": True}),
            accepted_parent=self.parent(), current_tests=dict(plan=plan), science_proof={}, science_summary=self.science_summary(status),
            phase_seconds={}, claims=runner.execution_claims())


    def verifier_receipt(self, candidate):
        return dict(schema="fold-c357-independent-v1", status="PASS", invocation_head=self.head,
            candidate_sha256=b.digest(candidate), context_sha256=candidate["context_sha256"],
            identity=dict(invocation_head=self.head, pid=202, parent_pid=201,
                          runtime_identity_sha256=candidate["runtime_identity_sha256"]),
            model_constructions=0, model_forwards=0, saved_reconstruction=True, seconds=0.01)


    @contextlib.contextmanager
    def execution_fixture(self, *, final_tamper=False, receipt_replaced=False, runtime_drift=False):
        """Run production orchestration with real files and explicit native/process seams.

        This disposable cache models lease ordering and rereads only. It makes no
        assertion about Windows locking or native model execution.
        """
        self.source_fixture()
        self.recovery_fixture()
        certificate_path = self.root / runner.CERTIFICATE_PATH
        certificate_path.parent.mkdir(parents=True, exist_ok=True)
        certificate_path.write_bytes(b.canonical_bytes(accepted_q1_certificate()))
        runner.claim_attempt(self.root, self.head, self.folder)
        # main() prepends its root to sys.path. Resolve real contract modules
        # before that root becomes this deliberately non-importable source fixture.
        actual_plan = runner.build_plan(self.head)
        state = dict(events=[], held=False, hashed={}, independent_finished=False)
        runtime = dict(identity={"fixture": True}, inventory={"files": {}})


        def protected_hash(path):
            self.assertTrue(state["held"], "hash requested outside the parent protection period")
            path = Path(path)
            value = b.sha256_file(path)
            previous = state["hashed"].setdefault(path, value)
            self.assertEqual(previous, value)
            return value

        @contextlib.contextmanager
        def cache(root, folder, label):
            self.assertEqual((root, folder, label), (self.root, self.folder, "c357-execution"))
            state["events"].append("lease-enter")
            state["held"] = True
            try:
                yield types.SimpleNamespace(sha=protected_hash)
                state["events"].append("final-reread")
                if final_tamper:
                    path = self.root / "core.py"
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
            self.assertIn(certificate_path, state["hashed"])
            self.assertEqual(context["direct_inputs"], [])
            self.assertEqual(context_sha, b.digest(context))
            state["events"].append("current-tests")
            plan = copy.deepcopy(actual_plan)
            return dict(schema="fold-c357-test-evidence-v1", plan=plan,
                        tests=len(runner.validate_plan(plan)), modules=len(plan["groups"]),
                        successful=True, proofs=[])

        def science(root, folder, head, context, context_sha):
            self.assertTrue(state["held"])
            self.assertIn("current-tests", state["events"])
            state["events"].append("fresh-science")
            return dict(summary=self.science_summary(), outputs=[],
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
                          model_constructions=0, model_forwards=0, seconds=receipt["seconds"])
            (folder / "independent-verification.log").write_text(
                "c357_independent_verifier = " + b.canonical_bytes(marker).decode("utf-8"), encoding="utf-8")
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

        with patch.object(runner, "active_guard", return_value=self.head), \
             patch.object(runner, "accepted_parent", return_value=self.parent()), \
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


    def test_registration_seals_zero_weight_input_boundary_and_complete_new_additions(self):
        value = runner.validate_registration()
        self.assertEqual(value, runner.registration())
        self.assertEqual(value["baseline"]["certificate_sha256"], b.digest(accepted_q1_certificate()))
        self.assertEqual(value["parent_acceptance"], runner.parent_registration())
        self.assertEqual(value["direct_scientific_inputs"], 0)
        self.assertEqual(value["parent_models_loaded"], 0)
        self.assertEqual(value["memory_sessions_executed"], 0)
        self.assertFalse(value["existing_models_trainable"])
        self.assertFalse(value["historical_tests_reexecuted"])
        self.assertFalse(value["shared_baseline_tests_reexecuted"])
        self.assertEqual(set(value["original_unqualified_consumer"]), b.NON_BASELINE_CONSUMER_FILES)
        self.assertTrue(set(runner.spec().OWN) <= set(runner.ADDITIONS))
        q1_tree = b.tree_blobs(ROOT, runner.BASELINE_HEAD)
        accepted_tree = b.tree_blobs(ROOT, runner.C356_ACCEPTANCE_HEAD)
        earlier = {name for name in accepted_tree if name not in q1_tree and not b.mutable_control(name)}
        new_sources = set(runner.spec().OWN) | {"tools/c357_execution.py", "tools/invoke_c357.ps1",
            "tests_lm/test_v05_c357_execution.py", "docs/c357-command-coverage-preregistration.md",
            "docs/c357-execution-registration.md", "docs/experiment-ledger-addendum-c357-execution-recovery.md"}
        self.assertEqual(set(runner.ADDITIONS), earlier | new_sources)
        self.assertEqual(len(runner.ADDITIONS), len(set(runner.ADDITIONS)))
        selector = runner.selector_spec()
        self.assertEqual(selector.SEEDS, tuple(range(357001, 357006)))
        self.assertEqual(selector.ARMS, ("repeat_a", "repeat_b", "union"))
        owners = len(selector.SEEDS) * len(selector.ARMS)
        work = value["work"]
        self.assertEqual(work["selector_model_constructions"], owners * 3)
        self.assertEqual(work["trained_selector_owners"], owners)
        self.assertEqual(work["training_optimizer_steps"], owners * selector.STEPS)
        self.assertEqual(work["training_row_presentations"], owners * selector.STEPS * 128)
        self.assertEqual(work["training_nonpadding_tokens"], owners * selector.STEPS * 6128)
        self.assertEqual(work["direct_evaluation_rows"], owners * 320)
        self.assertEqual(work["saved_replay_rows"], owners * 320)
        self.assertEqual(work["direct_evaluation_forwards"], owners * 4)
        self.assertEqual(work["saved_replay_forwards"], owners * 4)

    def test_worker_rejects_resealed_missing_extra_or_wrong_source_pin(self):
        self.recovery_fixture()
        self.handoff()
        runner.claim_attempt(self.root, self.head, self.folder)
        pins = b.tree_blobs(self.root, self.head)
        identity = {"fixture": True}
        phase = {"runtime_identity_sha256": b.digest(identity)}
        context = dict(schema="fold-c357-context-v1", invocation_head=self.head,
                       registration=runner.registration(), certificate_sha256=runner.CERTIFICATE_SHA,
                       runtime={"identity": identity}, source=b.source_snapshot(self.root, self.head),
                       accepted_parent=self.parent(), direct_inputs=[], source_pins=pins)
        def worker(value):
            (self.folder / "context.json").write_bytes(b.canonical_bytes(value))
            return runner._worker_context(self.root, self.folder, self.head, b.digest(value))
        with patch.object(runner.shared, "phase_identity", return_value=phase), \
             patch.object(runner, "accepted_parent", return_value=self.parent()):
            self.assertEqual(worker(context), (context, phase))
            missing = pins.copy()
            del missing["core.py"]
            for change in (missing, {**pins, "foreign.py": "0" * 40}, {**pins, "core.py": "0" * 40}):
                with self.assertRaisesRegex(ValueError, "worker complete source pin map differs"):
                    worker(dict(context, source_pins=change))

    def test_no_direct_scientific_weights_or_parent_archive_reads(self):
        with patch.object(b, "regular_path", side_effect=AssertionError("native input opened")), \
             patch.object(b, "sha256_file", side_effect=AssertionError("native input hashed")) as hashed:
            self.assertEqual(runner.direct_inputs(self.root, hashed), [])
        hashed.assert_not_called()
        self.assertFalse((self.root / "runs").exists())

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


    def test_active_guard_uses_unique_current_formal_state_and_reviewed_ancestor(self):
        reviewed = self.handoff(extra="## History\nC351 ACTIVE / NOT YET JUDGED\n")
        self.assertEqual(runner.active_guard(self.root, self.head), reviewed)


    def test_active_guard_rejects_deferred_prepared_or_multiple_active_states(self):
        cases = ("C351 DEFERRED UNEXECUTED\nC357 PREPARED / NOT ACTIVE",
                 "C351 ACTIVE / NOT YET JUDGED",
                 "C357 ACTIVE / NOT YET JUDGED\nC351 ACTIVE / NOT YET JUDGED",
                 "C357 ACTIVE / NOT YET JUDGED\nC351 ACTIVE / UNKNOWN",
                 "C357 ACTIVE / NOT YET JUDGED")
        for formal in cases:
            with self.subTest(formal=formal):
                self.handoff(formal=formal)
                with self.assertRaises(ValueError):
                    runner.active_guard(self.root, self.head)


    def test_active_guard_rejects_pending_review_and_duplicate_formal_section(self):
        for kwargs in (dict(review="PENDING"), dict(extra="## Formal state\nC357 ACTIVE / NOT YET JUDGED\n")):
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


    def test_recovery_preserves_original_marker_and_log_with_separate_exclusive_claim(self):
        marker, log = self.recovery_fixture()
        original = marker.read_bytes(), log.read_bytes()
        with self.assertRaisesRegex(ValueError, "already exists"):
            runner.claim_attempt(self.root, self.head, log.parent)
        receipt = runner.claim_attempt(self.root, self.head, self.folder)
        self.assertEqual(receipt["execution_revision"], "C357-R1")
        self.assertEqual(receipt["retained_r0_marker_sha256"], b.sha256_file(marker))
        self.assertEqual((marker.read_bytes(), log.read_bytes()), original)
        self.assertEqual(runner.check_attempt(self.root, self.head, self.folder), receipt)
        log.write_bytes(log.read_bytes()[:-1] + b"x")
        with self.assertRaisesRegex(ValueError, "R0 local execution log"):
            runner.check_attempt(self.root, self.head, self.folder)

    def test_recovery_demands_pinned_publication_and_native_bytes(self):
        self.recovery_fixture()
        publication = self.root / runner.R0_LOG_PATH
        raw = publication.read_bytes()
        for data in (raw, raw.replace(b"\n", b"\r\n")):
            publication.write_bytes(data)
            runner.retained_invalid_attempt(self.root, self.head)
        publication.write_bytes(raw.replace(b"\n", b"\r\n", 1))
        with self.assertRaisesRegex(ValueError, "source byte/blob mismatch"):
            runner.claim_attempt(self.root, self.head, self.folder)
        publication.write_bytes(raw + b"new attempt\n")
        self.commit()
        with self.assertRaisesRegex(ValueError, "R0 publication blob"):
            runner.claim_attempt(self.root, self.head, self.folder)
        self.assertFalse((self.root / runner.ATTEMPT_DIRECTORY).exists())

    def test_recovery_rejects_relocated_or_unknown_prior_marker(self):
        marker, log = self.recovery_fixture()
        extra = marker.parent / "unknown.json"
        extra.write_bytes(marker.read_bytes())
        with self.assertRaisesRegex(ValueError, "R0 attempt inventory"):
            runner.claim_attempt(self.root, self.head, self.folder)
        extra.unlink()
        record = b.read_json(marker)
        for update in (dict(folder="../elsewhere"), dict(invocation_head=self.head), dict(automatic_retry=True)):
            marker.write_bytes(b.canonical_bytes(dict(record, **update)))
            with self.assertRaises(ValueError):
                runner.claim_attempt(self.root, self.head, self.folder)
        marker.write_bytes(b.canonical_bytes(record))
        log.unlink()
        with self.assertRaisesRegex(ValueError, "missing protected file"):
            runner.claim_attempt(self.root, self.head, self.folder)
        self.assertFalse((self.root / runner.ATTEMPT_DIRECTORY).exists())

    def test_recovery_rejects_unrelated_history_and_partial_r1_claim(self):
        self.recovery_fixture()
        with patch.object(runner, "R0_PUBLICATION", self.head):
            before = self.git("rev-parse", "HEAD^")
            with self.assertRaises(subprocess.CalledProcessError):
                runner.retained_invalid_attempt(self.root, before)
        (self.root / runner.ATTEMPT_DIRECTORY).mkdir()
        with self.assertRaisesRegex(ValueError, "existing C357 R1"):
            runner.claim_attempt(self.root, self.head, self.folder)
        self.assertFalse(self.folder.exists())

    def test_attempt_marker_blocks_repeating_or_relocating_an_attempt(self):
        self.recovery_fixture()
        runner.claim_attempt(self.root, self.head, self.folder)
        runner.check_attempt(self.root, self.head, self.folder)
        marker = self.root / "runs/c357-r1-attempts" / (self.head + ".json")
        before = marker.read_bytes()
        self.assertTrue(self.folder.is_dir())
        self.assertFalse((self.folder / "execution.log").exists())
        another = self.root / "runs" / ("c357-command-coverage-" + "2" * 32)
        with self.assertRaises((ValueError, FileExistsError)):
            runner.claim_attempt(self.root, self.head, another)
        self.assertEqual(marker.read_bytes(), before)
        self.assertFalse(another.exists())
        with self.assertRaises(ValueError):
            runner.check_attempt(self.root, self.head, another)


    def test_existing_attempt_prevents_automatic_retry_after_head_changes(self):
        self.recovery_fixture()
        runner.claim_attempt(self.root, self.head, self.folder)
        (self.root / "docs/experiment-ledger-and-handoff.md").write_text("updated control\n", encoding="utf-8")
        self.commit()
        another = self.root / "runs" / ("c357-command-coverage-" + "3" * 32)
        with self.assertRaises((ValueError, FileExistsError)):
            runner.claim_attempt(self.root, self.head, another)
        self.assertFalse(another.exists())


    def test_reserve_main_does_not_claim_when_preflight_fails(self):
        arguments = ["c357_execution.py", "--root", str(self.root), "--folder", str(self.folder),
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
        self.assertFalse((self.root / runner.ATTEMPT_DIRECTORY).exists())


    def test_actual_reserve_preflight_rejects_changed_qualified_runtime_before_claim(self):
        self.handoff()
        arguments = ["c357_execution.py", "--root", str(self.root), "--folder", str(self.folder),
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
        self.assertFalse((self.root / runner.ATTEMPT_DIRECTORY).exists())


    def test_actual_reserve_preflight_rejects_missing_baseline_ancestry_before_claim(self):
        self.handoff()
        arguments = ["c357_execution.py", "--root", str(self.root), "--folder", str(self.folder),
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
        self.assertFalse((self.root / runner.ATTEMPT_DIRECTORY).exists())


    def test_isolated_real_entry_rejects_stale_head_without_reserving(self):
        folder = ROOT / "runs" / (runner.RUN_PREFIX + uuid.uuid4().hex)
        unused = self.root / "unused-entry-bytecode"
        command = [sys.executable, "-I", "-B", "-X", "pycache_prefix=" + str(unused),
                   str(ROOT / "tools/c357_execution.py"), "--root", str(ROOT), "--folder", str(folder),
                   "--expected-head", "0" * 40, "--mode", "reserve"]
        result = subprocess.run(command, cwd=self.root, capture_output=True, text=True,
                                encoding="utf-8", errors="strict", timeout=90)
        self.assertNotEqual(result.returncode, 0)
        self.assertRegex(result.stderr, "stale invocation HEAD|wrong branch")
        self.assertNotIn("ModuleNotFoundError", result.stderr)
        self.assertNotIn("c357_attempt =", result.stdout)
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
            ("invocation_head", "0" * 40), ("model_forwards", True), ("model_constructions", 1), ("saved_reconstruction", False),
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
            arguments = ["c357_execution.py", "--root", str(self.root), "--folder", str(self.folder),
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
        for name in (runner.C356_LOG_PATH, runner.C356_METADATA_PATH):
            raw = subprocess.check_output(["git", "-C", str(ROOT), "show", runner.C356_PUBLICATION_HEAD + ":" + name])
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.commit()


    def test_accepted_parent_reads_only_the_pinned_tracked_public_records(self):
        self.parent_publication_fixture()
        hashed = []
        def hash_file(path):
            hashed.append(Path(path))
            return b.sha256_file(path)
        with patch.object(runner, "C356_ACCEPTANCE_HEAD", self.head):
            result = runner.accepted_parent(self.root, self.head, hash_file)
            self.assertEqual(result, self.parent())
        self.assertEqual(set(hashed), {self.root / runner.C356_LOG_PATH, self.root / runner.C356_METADATA_PATH})
        self.assertFalse((self.root / "runs").exists())


    def test_accepted_parent_rejects_changed_metadata_blob_before_any_run(self):
        self.parent_publication_fixture()
        path = self.root / runner.C356_METADATA_PATH
        row = b.read_json(path)
        row["execution_head"] = "0" * 40
        path.write_bytes(b.canonical_bytes(row))
        self.commit()
        with patch.object(runner, "C356_ACCEPTANCE_HEAD", self.head), self.assertRaisesRegex(ValueError, "publication blob"):
            runner.accepted_parent(self.root, self.head)
        self.assertFalse(self.folder.exists())


    def test_parent_metadata_accepts_uniform_eol_but_rejects_mixed_bytes_without_repair(self):
        self.parent_publication_fixture()
        path = self.root / runner.C356_METADATA_PATH
        lf = path.read_bytes()
        self.assertTrue(lf.endswith(b"\n") and b"\r" not in lf)
        with patch.object(runner, "C356_ACCEPTANCE_HEAD", self.head):
            for raw in (lf, lf.replace(b"\n", b"\r\n")):
                path.write_bytes(raw)
                self.assertEqual(runner.accepted_parent(self.root, self.head), self.parent())
                self.assertEqual(path.read_bytes(), raw)
            mixed = lf[:-1].replace(b"\n", b"\r\n") + b"\n"
            path.write_bytes(mixed)
            with self.assertRaisesRegex(ValueError, "source byte/blob mismatch"):
                runner.accepted_parent(self.root, self.head)
            self.assertEqual(path.read_bytes(), mixed)


    def test_parent_log_native_bytes_and_metadata_must_agree(self):
        self.parent_publication_fixture()
        path = self.root / runner.C356_LOG_PATH
        lf = path.read_bytes()
        self.assertNotIn(b"\r", lf)
        with patch.object(runner, "C356_ACCEPTANCE_HEAD", self.head):
            for raw in (lf, lf.replace(b"\n", b"\r\n")):
                path.write_bytes(raw)
                self.assertEqual(runner.accepted_parent(self.root, self.head), self.parent())
                self.assertEqual(path.read_bytes(), raw)
            path.write_bytes(lf.replace(b"\n", b"\r\n", 1))
            with self.assertRaisesRegex(ValueError, "source byte/blob mismatch"):
                runner.accepted_parent(self.root, self.head)
        path.write_bytes(lf)
        metadata = self.root / runner.C356_METADATA_PATH
        row = b.read_json(metadata)
        row["log_sha256"] = "0" * 64
        metadata.write_bytes(b.canonical_bytes(row))
        self.commit()
        with patch.object(runner, "C356_ACCEPTANCE_HEAD", self.head), \
             patch.object(runner, "C356_METADATA_BLOB", b.git_blob(metadata.read_bytes())), \
             self.assertRaisesRegex(ValueError, "publication metadata"):
            runner.accepted_parent(self.root, self.head)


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


    def test_current_loader_matches_actual_deciding_dependencies_without_historical_reruns(self):
        modules = (
            "tests_lm.test_v05_c354_memory_command_selector",
            "tests_lm.test_v05_c355_factored_command_selector",
            "tests_lm.test_v05_c355_command_data",
            "tests_lm.test_v05_c355_command_evidence",
            "tests_lm.test_v05_c355_factored_commands_science",
            "tests_lm.test_v05_c356_frame_transfer_selector",
            "tests_lm.test_v05_c356_command_data",
            "tests_lm.test_v05_c356_command_evidence",
            "tests_lm.test_v05_c356_command_frame_transfer_science",
            "tests_lm.test_v05_c357_coverage_selector",
            "tests_lm.test_v05_c357_command_data",
            "tests_lm.test_v05_c357_command_evidence",
            "tests_lm.test_v05_c357_command_coverage_science",
            "tests_lm.test_v05_c357_execution",
        )
        plan = runner.build_plan(self.head)
        observed = runner.validate_plan(plan)
        expected = [test.id() for name in modules
                    for test in runner.shared.flatten(unittest.defaultTestLoader.loadTestsFromName(name))]
        self.assertEqual(tuple(row["module"] for row in plan["groups"]), modules)
        self.assertEqual(observed, expected)
        self.assertEqual(len(observed), len(set(observed)))
        self.assertIn(self.id(), observed)
        self.assertFalse(any("test_verification_" in name or "c350_execution" in name for name in observed))

    def test_resealed_omitted_or_substituted_test_fails_actual_loader_identity(self):
        plan = runner.build_plan(self.head)
        for change in ("omission", "substitution", "reorder"):
            altered = copy.deepcopy(plan)
            last = altered["groups"][-1]["test_ids"]
            if change == "omission":
                last.pop()
            elif change == "substitution":
                last[-1] += "_substituted"
            else:
                last.reverse()
            altered["test_ids_sha256"] = b.digest([tid for row in altered["groups"] for tid in row["test_ids"]])
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "current module loader"):
                runner.validate_plan(altered)


    def test_module_receipt_binds_exact_success_ids_process_and_unique_closed_log_markers(self):
        runtime = {"identity": {"fixture": True}}
        identity = dict(invocation_head=self.head, pid=102, parent_pid=101,
                        runtime_identity_sha256=b.digest(runtime["identity"]))
        group = dict(module=__name__, test_ids=[self.id()])
        plan = dict(invocation_head=self.head)
        result = dict(tests=1, failures=0, errors=0, skipped=0, expected_failures=0,
                      unexpected_successes=0, successful=True, started_ids=[self.id()], success_ids=[self.id()])
        record = dict(schema="fold-c357-module-v1", invocation_head=self.head, context_sha256="c" * 64,
                      plan_sha256="d" * 64, index=0, module=__name__, identity=identity, result=result)
        marker = dict(index=0, module=__name__, tests=1, context_sha256="c" * 64, **identity)
        logfile = self.root / "module.log"
        raw = b"".join(("c357_module_" + label + " = ").encode() + b.canonical_bytes(marker)
                       for label in ("begin", "complete"))
        logfile.write_bytes(raw)
        def verify(value):
            return runner.validate_module_proof(value, group, plan, "d" * 64, 0, 101,
                                                logfile, "c" * 64, runtime)
        self.assertEqual(verify(record), "redirected-child")
        for kind in ("missing-success", "omitted-start", "unexpected-skip", "wrong-parent", "boolean-index"):
            changed = copy.deepcopy(record)
            if kind == "missing-success":
                changed["result"]["success_ids"] = []
            elif kind == "omitted-start":
                changed["result"]["started_ids"] = []
            elif kind == "unexpected-skip":
                changed["result"]["skipped"] = 1
            elif kind == "wrong-parent":
                changed["identity"]["parent_pid"] = 999
            else:
                changed["index"] = False
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                verify(changed)
        logfile.write_bytes(raw + b"c357_module_complete = " + b.canonical_bytes(marker))
        with self.assertRaisesRegex(ValueError, "log marker mismatch"):
            verify(record)

    def test_saved_reconstruction_forbids_models_checkpoint_io_training_and_fixture_override(self):
        import torch
        self.folder.mkdir(parents=True)
        context = dict(invocation_head=self.head, runtime={"identity": {"fixture": True}},
                       accepted_parent=self.parent(), source_pins={"fixture.py": "f" * 40})
        b.write_new_json(self.folder / "context.json", context)
        b.write_new_json(self.folder / "science-receipt.json", {"outputs": []})
        candidate = self.candidate_fixture(context_sha=b.digest(context))
        science = types.SimpleNamespace(**vars(runner.spec()))
        summary = candidate["science_summary"]
        model = torch.nn.Identity()
        original = (torch.nn.Module.__init__, torch.nn.Module.__call__, torch.load,
                    torch.optim.Optimizer.__init__, torch.Tensor.backward, torch.save)
        operations = {
            "saved-only": lambda: copy.deepcopy(summary),
            "model-construction": lambda: torch.nn.Linear(1, 1),
            "model-forward": lambda: model(torch.zeros(1)),
            "checkpoint-read": lambda: torch.load(io.BytesIO()),
            "optimizer": lambda: torch.optim.Adam([torch.nn.Parameter(torch.tensor([1.0]))]),
            "backward": lambda: torch.tensor(1.0, requires_grad=True).backward(),
            "checkpoint-write": lambda: torch.save({}, io.BytesIO()),
        }
        for name, operation in operations.items():
            with self.subTest(operation=name):
                def verify(folder, *, expected_commit_sha, source_pins, allow_test_fixture):
                    self.assertEqual(folder, self.folder / "science")
                    self.assertEqual(expected_commit_sha, self.head)
                    self.assertEqual(source_pins, context["source_pins"])
                    self.assertIs(allow_test_fixture, False)
                    return operation()
                science.verify_output = verify
                with patch.object(runner, "spec", return_value=science), \
                     patch.object(runner, "accepted_parent", return_value=self.parent()), \
                     patch.object(runner, "verify_current_tests"), \
                     patch.object(runner, "validate_science_proof", return_value=summary):
                    if name == "saved-only":
                        self.assertEqual(runner.verify_saved_candidate(
                            self.root, self.folder, self.head, candidate, context), summary)
                    else:
                        with self.assertRaisesRegex(ValueError, "forbid"):
                            runner.verify_saved_candidate(self.root, self.folder, self.head, candidate, context)
                self.assertEqual((torch.nn.Module.__init__, torch.nn.Module.__call__, torch.load,
                                  torch.optim.Optimizer.__init__, torch.Tensor.backward, torch.save), original)

    def tiny_selector_type(self):
        import torch
        class TinySelector(torch.nn.Module):
            def __init__(self, seed, arm):
                super().__init__()
                self.arm = arm
                self.weight = torch.nn.Parameter(torch.tensor([0.25], dtype=torch.float64))
                self.bias = torch.nn.Parameter(torch.tensor([0.0], dtype=torch.float64))
            def forward(self, value):
                return self.weight * value + self.bias
        return TinySelector

    @contextlib.contextmanager
    def tiny_selector_contract(self):
        tiny = self.tiny_selector_type()
        config = types.SimpleNamespace(CommandSelector=tiny, SEEDS=(7654321,), ARMS=("repeat_a",),
                                      PARAMETERS=2, STEPS=2)
        with patch.object(runner, "selector_spec", return_value=config):
            yield tiny, config

    def test_selector_scope_counts_actual_adam_updates_and_restores_every_global_hook(self):
        import torch
        originals = (torch.optim.Optimizer.__init__, torch.optim.Optimizer.add_param_group,
                     torch.optim.Adam.step, torch.load, torch.save)
        with self.tiny_selector_contract() as (tiny, config):
            original_init = tiny.__init__
            with runner.selector_training_scope() as result:
                model = tiny(config.SEEDS[0], config.ARMS[0])
                optimizer = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=0)
                model(torch.tensor([1.0])).sum().backward()
                optimizer.step()
                self.assertNotEqual(model.weight.item(), 0.25)
                self.assertEqual(result["optimizer_updates"], 1)
                self.assertEqual(result["optimizer_inventory"][0]["updates"], 1)
            self.assertIs(tiny.__init__, original_init)
        self.assertEqual((torch.optim.Optimizer.__init__, torch.optim.Optimizer.add_param_group,
                          torch.optim.Adam.step, torch.load, torch.save), originals)
        self.assertEqual(result["selector_instances"], 1)
        self.assertEqual(result["trained_selectors"], 1)

    def test_selector_scope_rejects_preexisting_foreign_frozen_mixed_incomplete_duplicate_parameters(self):
        import torch
        with self.tiny_selector_contract() as (tiny, config):
            preexisting = tiny(config.SEEDS[0], config.ARMS[0])
            foreign = torch.nn.Parameter(torch.tensor([0.5]))
            frozen = torch.nn.Parameter(torch.tensor([0.5]), requires_grad=False)
            for kind in ("preexisting", "foreign", "frozen", "mixed", "subset", "duplicate"):
                with self.subTest(kind=kind), runner.selector_training_scope() as result:
                    first, second = tiny(config.SEEDS[0], "repeat_a"), tiny(config.SEEDS[0], "repeat_a")
                    parameters = {"preexisting": list(preexisting.parameters()), "foreign": [foreign],
                        "frozen": [frozen], "mixed": list(first.parameters()) + list(second.parameters()),
                        "subset": [first.weight], "duplicate": [first.weight, first.weight]}[kind]
                    with self.assertRaisesRegex(ValueError, "selector|parameters"):
                        torch.optim.Adam(parameters, lr=0.01)
                self.assertEqual(result["optimizer_constructions"], 0)

    def test_selector_scope_rejects_other_optimizers_decay_second_owner_and_checkpoint_io(self):
        import torch
        with self.tiny_selector_contract() as (tiny, config), runner.selector_training_scope():
            model = tiny(config.SEEDS[0], "repeat_a")
            with self.assertRaisesRegex(ValueError, "requires Adam"):
                torch.optim.SGD(model.parameters(), lr=0.01)
            with self.assertRaisesRegex(ValueError, "zero weight decay"):
                torch.optim.Adam(model.parameters(), weight_decay=0.01)
            optimizer = torch.optim.Adam([{"params": list(model.parameters())}], lr=0.01)
            with self.assertRaisesRegex(ValueError, "one complete optimizer"):
                torch.optim.Adam(model.parameters(), lr=0.01)
            other = tiny(config.SEEDS[0], "repeat_a")
            with self.assertRaisesRegex(ValueError, "foreign"):
                optimizer.add_param_group({"params": list(other.parameters())})
            for operation in (lambda: torch.load(io.BytesIO()), lambda: torch.save({}, io.BytesIO())):
                with self.assertRaisesRegex(ValueError, "torch.load/save is forbidden"):
                    operation()

    def test_selector_scope_rechecks_parameters_and_decay_at_each_update(self):
        import torch
        for mutation in ("foreign", "subset", "decay"):
            with self.subTest(mutation=mutation), self.tiny_selector_contract() as (tiny, config), \
                 runner.selector_training_scope() as result:
                model = tiny(config.SEEDS[0], "repeat_a")
                optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
                if mutation == "foreign":
                    optimizer.param_groups[0]["params"].append(torch.nn.Parameter(torch.tensor([1.0])))
                elif mutation == "subset":
                    optimizer.param_groups[0]["params"].pop()
                else:
                    optimizer.param_groups[0]["weight_decay"] = 1.0
                with self.assertRaises(ValueError):
                    optimizer.step()
                self.assertEqual(result["optimizer_updates"], 0)

    def test_selector_scope_rejects_updates_beyond_registered_per_owner_budget(self):
        import torch
        with self.tiny_selector_contract() as (tiny, config), runner.selector_training_scope() as result:
            model = tiny(config.SEEDS[0], "repeat_a")
            optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
            for _ in range(config.STEPS):
                optimizer.zero_grad(set_to_none=True)
                model(torch.tensor([1.0])).sum().backward()
                optimizer.step()
            with self.assertRaisesRegex(ValueError, "update budget exceeded"):
                optimizer.step()
            self.assertEqual(result["optimizer_updates"], config.STEPS)

    def test_adam_rejects_initial_and_late_mutations_to_learning_rule(self):
        import torch
        mutations = (("lr", 0.02), ("betas", (0.85, 0.999)), ("eps", 1e-6),
                     ("amsgrad", True), ("maximize", True))
        for field, value in mutations:
            with self.subTest(field=field), self.tiny_selector_contract() as (tiny, config):
                with runner.selector_training_scope() as observed:
                    model = tiny(config.SEEDS[0], config.ARMS[0])
                    with self.assertRaisesRegex(ValueError, "registered Adam settings"):
                        torch.optim.Adam([{"params": model.parameters(), field: value}], lr=0.01)
                    self.assertEqual(observed["optimizer_constructions"], 0)
                with runner.selector_training_scope() as observed:
                    model = tiny(config.SEEDS[0], config.ARMS[0])
                    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
                    optimizer.param_groups[0][field] = value
                    with self.assertRaisesRegex(ValueError, "registered Adam settings"):
                        optimizer.step()
                    self.assertEqual(observed["optimizer_updates"], 0)

    def test_three_arm_scope_counts_all_ordered_toy_owners_and_actual_steps(self):
        import torch
        with self.tiny_selector_contract() as (tiny, config):
            config.SEEDS = (7654321, 7654322)
            config.ARMS = ("repeat_a", "repeat_b", "union")
            owners = [(seed, arm) for seed in config.SEEDS for arm in config.ARMS]
            with runner.selector_training_scope() as observed:
                for stage in ("initial", "training", "reload"):
                    for seed, arm in owners:
                        model = tiny(seed, arm)
                        if stage != "training":
                            continue
                        optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
                        for _ in range(config.STEPS):
                            optimizer.zero_grad(set_to_none=True)
                            model(torch.tensor([1.0])).sum().backward()
                            optimizer.step()
            self.assertEqual(runner.validate_training_scope(observed), self.training_receipt())
            self.assertEqual(observed["optimizer_updates"], len(owners) * config.STEPS)

    def test_training_receipt_rejects_stage_swap_even_with_matching_seed_arm_and_totals(self):
        valid = self.training_receipt()
        owners = len(valid["optimizer_inventory"])
        for wrong_start in (0, 2 * owners):
            changed = copy.deepcopy(valid)
            for step, row in enumerate(changed["optimizer_inventory"]):
                row["selector_instance"] = wrong_start + step
            with self.subTest(start=wrong_start), self.assertRaisesRegex(ValueError, "training instance"):
                runner.validate_training_scope(changed)
        changed = copy.deepcopy(valid)
        first, second = changed["instance_inventory"][:2]
        first["arm"], second["arm"] = second["arm"], first["arm"]
        with self.assertRaisesRegex(ValueError, "instance order"):
            runner.validate_training_scope(changed)

    def test_training_receipt_requires_all_pairs_three_instances_and_exact_updates(self):
        valid = self.training_receipt()
        self.assertEqual(runner.validate_training_scope(valid), valid)
        mutations = (("optimizer_constructions", 14), ("trained_selectors", 14),
                     ("selector_instances", 44), ("optimizer_updates", 5999),
                     ("torch_checkpoint_reads", 1), ("torch_checkpoint_writes", 1),
                     ("parent_models_loaded", 1), ("parent_models_trainable", True),
                     ("optimizer_constructions", True), ("policy", "unrestricted"))
        for field, value in mutations:
            with self.subTest(field=field), self.assertRaises(ValueError):
                runner.validate_training_scope(dict(copy.deepcopy(valid), **{field: value}))
        for field, value in (("updates", 399), ("allocated_parameters", 9322),
                             ("seed", 357006), ("selector_instance", 16)):
            changed = copy.deepcopy(valid)
            changed["optimizer_inventory"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                runner.validate_training_scope(changed)
        changed = copy.deepcopy(valid)
        changed["instance_inventory"][0]["arm"] = "repeat_b"
        with self.assertRaisesRegex(ValueError, "three instances"):
            runner.validate_training_scope(changed)

    def test_scientific_summary_rejects_fixtures_changed_work_identity_or_gate_status(self):
        valid = self.science_summary()
        self.assertEqual(runner.validate_scientific_summary(valid, head=self.head, source_pins={}), valid)
        for key, value in (("work", {}), ("test_fixture", True), ("scientific_execution_valid", False),
                           ("status", "INVALID"), ("comparative_gate_pass", True),
                           ("commit_sha", "0" * 40), ("source_pins", {"foreign.py": "a" * 40})):
            with self.subTest(field=key), self.assertRaises(ValueError):
                runner.validate_scientific_summary(dict(valid, **{key: value}), head=self.head, source_pins={})

    def test_actual_science_worker_passes_full_native_contract_without_parent_load(self):
        science = types.SimpleNamespace(**vars(runner.spec()))
        context = dict(invocation_head=self.head, runtime={"identity": {"fixture": True}}, source={"fixture": True},
                       source_pins={"fixture.py": "f" * 40}, direct_inputs=[], accepted_parent=self.parent())
        identity = dict(invocation_head=self.head, pid=11, parent_pid=10,
                        runtime_identity_sha256=b.digest(context["runtime"]["identity"]))
        scope, events = self.training_receipt(), []
        @contextlib.contextmanager
        def guarded_scope():
            events.append("guard-enter")
            yield scope
            events.append("guard-exit")
        def run(folder, *, commit_sha, source_pins, emit, zero_fit):
            self.assertEqual(events, ["guard-enter"])
            self.assertEqual(commit_sha, self.head)
            self.assertEqual(source_pins, context["source_pins"])
            self.assertIs(zero_fit, False)
            self.assertTrue(callable(emit))
            folder.mkdir(parents=True)
            for name in science.OUTPUTS:
                b.write_new_json(folder / name, {"fixture_output": name})
            events.append("native-dispatch")
            return self.science_summary(source_pins=source_pins)
        science.run = run
        self.folder.mkdir(parents=True)
        with patch.object(runner, "spec", return_value=science), \
             patch.object(runner, "selector_training_scope", guarded_scope), \
             patch.object(runner, "_worker_context", return_value=(context, identity)), \
             patch.object(runner.shared, "phase_identity", return_value=identity), \
             patch.object(b, "source_snapshot", return_value=context["source"]), \
             patch.object(b, "verify_direct_inputs", side_effect=AssertionError("old input reopened")), \
             patch.object(runner, "accepted_parent", return_value=self.parent()), \
             patch.object(runner, "active_guard"), contextlib.redirect_stdout(io.StringIO()):
            runner.science_worker(self.root, self.folder, self.head, "c" * 64)
        self.assertEqual(events, ["guard-enter", "native-dispatch", "guard-exit"])
        receipt = b.read_json(self.folder / "science-receipt.json")
        self.assertEqual(receipt["training_scope"], scope)
        self.assertEqual(receipt["summary"], self.science_summary(source_pins=context["source_pins"]))
        self.assertNotIn("native_load", receipt)

    def test_science_proof_rejects_scope_output_or_log_tampering(self):
        target = self.folder / "science"
        target.mkdir(parents=True)
        for name in runner.spec().OUTPUTS:
            b.write_new_json(target / name, {"fixture_output": name})
        context = dict(invocation_head=self.head, runtime=dict(identity={"fixture": True}), source_pins={})
        identity = dict(invocation_head=self.head, pid=102, parent_pid=101,
                        runtime_identity_sha256=b.digest(context["runtime"]["identity"]))
        record = dict(schema="fold-c357-science-receipt-v1", invocation_head=self.head,
                      context_sha256="c" * 64, registration_sha256=b.digest(runner.registration()),
                      identity=identity, training_scope=self.training_receipt(),
                      outputs=runner.output_inventory(self.root, self.folder, runner.spec().OUTPUTS),
                      summary=self.science_summary(), seconds=0.1)
        receipt, logfile = self.folder / "science-receipt.json", self.folder / "science.log"
        marker = dict(context_sha256="c" * 64, **identity)
        logfile.write_bytes(b"".join(("c357_science_" + label + " = ").encode() + b.canonical_bytes(marker)
                                    for label in ("begin", "complete")))
        def proof():
            receipt.write_bytes(b.canonical_bytes(record))
            return dict(launcher_pid=101, process_relation="redirected-child", exit_code=0,
                        receipt_sha256=b.sha256_file(receipt), log_sha256=b.sha256_file(logfile))
        evidence = proof()
        self.assertEqual(runner.validate_science_proof(self.root, self.folder, record, evidence,
                                                     context, "c" * 64), self.science_summary())
        record["training_scope"]["optimizer_updates"] -= 1
        with self.assertRaisesRegex(ValueError, "training counter"):
            runner.validate_science_proof(self.root, self.folder, record, proof(), context, "c" * 64)
        record["training_scope"] = self.training_receipt()
        evidence = proof()
        (target / runner.spec().OUTPUTS[0]).write_bytes(b'{"tampered":true}\n')
        with self.assertRaisesRegex(ValueError, "output inventory changed"):
            runner.validate_science_proof(self.root, self.folder, record, evidence, context, "c" * 64)
        with logfile.open("ab") as stream:
            stream.write(b"tampered\n")
        with self.assertRaisesRegex(ValueError, "proof bytes changed"):
            runner.validate_science_proof(self.root, self.folder, record, evidence, context, "c" * 64)

    def test_launcher_and_dispatcher_parse_and_skip_before_scientific_log_or_publisher(self):
        pwsh = os.environ.get("FOLD_TEST_PWSH") or shutil.which("pwsh")
        self.assertTrue(pwsh, "PowerShell is required for current launcher contracts")
        paths = [ROOT / "tools/invoke_active_v2.ps1", ROOT / "tools/invoke_c357.ps1",
                 ROOT / "tools/publish_experiment_log.ps1"]
        parse_script = self.root / "parse-fixture.ps1"
        parse_script.write_text(
            "param([Parameter(ValueFromRemainingArguments=$true)][string[]]$Files)\n"
            "$ErrorActionPreference='Stop'\nforeach($path in $Files){\n"
            "$tokens=$null;$errors=$null\n"
            "[System.Management.Automation.Language.Parser]::ParseFile($path,[ref]$tokens,[ref]$errors) | Out-Null\n"
            "if($errors.Count){throw ($errors | Out-String)}\nWrite-Output $path\n}\n", encoding="utf-8")
        parsed = subprocess.run([pwsh, "-NoLogo", "-NoProfile", "-File", str(parse_script),
                                 *map(str, paths)], capture_output=True, text=True, timeout=90)
        self.assertEqual(parsed.returncode, 0, parsed.stdout + parsed.stderr)
        self.assertEqual(parsed.stdout.splitlines(), list(map(str, paths)))
        tool_dir = self.root / "tools"
        tool_dir.mkdir()
        launcher = tool_dir / "invoke_c357.ps1"
        launcher.write_bytes(paths[1].read_bytes())
        result = subprocess.run([pwsh, "-NoLogo", "-NoProfile", "-File", str(launcher),
                                  "-ExpectedHead", "0" * 40], capture_output=True, text=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("invocation_skipped = ", result.stdout)
        self.assertIn("scientific_executed = False", result.stdout)
        self.assertIn("execution_log_publish_attempted = False", result.stdout)
        self.assertFalse((self.root / "runs").exists())


if __name__ == "__main__":
    unittest.main()
