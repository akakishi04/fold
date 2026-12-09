"""C352 execution contracts using disposable repositories and explicit fixtures.

These tests do not load native scientific checkpoints, run the historical test
suite, publish project logs, or claim a qualified Windows execution.
"""
from __future__ import annotations

import contextlib
import copy
from functools import lru_cache
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import uuid

from tools import c352_execution as runner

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


class C352ExecutionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="fold-c352-execution-")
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
        self.folder = self.root / "runs" / ("c352-text-memory-connection-" + "1" * 32)

    def git(self, *arguments):
        return b.git(self.root, *arguments)

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-m", "fixture")
        self.head = self.git("rev-parse", "HEAD")

    def handoff(self, *, formal="C352 ACTIVE / NOT YET JUDGED", review="PASS", extra=""):
        reviewed = self.head
        text = ("# fixture\n## Formal state\n" + formal + "\n"
                + "c352_post_authoring_review = " + review + "\n"
                + "c352_reviewed_source_head = " + reviewed + "\n"
                + "## Operational state\nC350-VERIFICATION-BASELINE-1 QUALIFIED / ACCEPTED\n"
                + "qualification_acceptance = ACCEPTED\n"
                + "accepted_certificate_sha256 = c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5\n"
                + extra)
        (self.root / "docs/experiment-ledger-and-handoff.md").write_text(text, encoding="utf-8")
        self.commit()
        return reviewed

    def source_fixture(self):
        for name in runner.spec().OWN:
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
        real = runner.spec()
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
        with patch.object(runner, "spec", return_value=fixture["science"]), \
             patch.object(runner, "C219_SUMMARY_SHA", fixture["c219_sha"]):
            yield

    def rewrite_parent(self, fixture, which):
        path = fixture["primary" if which == "p350" else "memory"]
        path.write_bytes(b.canonical_bytes(fixture[which]))
        setattr(fixture["science"], "C350_SUMMARY_SHA" if which == "p350" else "C223_SUMMARY_SHA", b.sha256_file(path))

    def science_summary(self, status="FAIL"):
        return dict(schema="fold-c352-connection-summary-v1", experiment_id=runner.EXPERIMENT_ID,
                    scientific_status=status, new_training_steps=0, gate_f_candidate=False,
                    trajectories=runner.spec().work_inventory()["trajectories"])

    def candidate_fixture(self, *, context_sha="a" * 64, status="FAIL"):
        plan = runner.build_plan(self.head)
        return dict(schema="fold-c352-execution-candidate-v1", experiment_id=runner.EXPERIMENT_ID,
            stage=runner.STAGE, execution_revision=runner.EXECUTION_REVISION, invocation_head=self.head,
            context_sha256=context_sha, registration_sha256=b.digest(runner.registration()),
            certificate_sha256=runner.CERTIFICATE_SHA, runtime_identity_sha256=b.digest({"fixture": True}),
            current_tests=dict(plan=plan), science_proof={}, science_summary=self.science_summary(status),
            phase_seconds={}, claims=dict(historical_7010_reexecuted=False, shared_80_reexecuted=False,
                accepted_scientific_runs_reexecuted=False, new_training=False, baseline_evidence_reused=True,
                current_c352_contracts_executed=True, frozen_connection_executed=True,
                saved_verifier_model_forwards=0, gate_f_candidate=False, production_adoption=False))

    def verifier_receipt(self, candidate):
        return dict(schema="fold-c352-independent-v1", status="PASS", invocation_head=self.head,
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
            self.assertEqual((root, folder, label), (self.root, self.folder, "c352-execution"))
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
            self.assertEqual(set(kwargs["consumer_source_pins"]), set(runner.ADDITIONS) | set(runner.spec().OWN))
            self.assertEqual(runner.accepted_certificate(root, kwargs["hash_file"]), accepted_q1_certificate())
            state["events"].append("baseline")
            return {"runtime": runtime}

        def current_tests(root, folder, head, context, context_sha):
            self.assertTrue(state["held"])
            self.assertTrue(expected_inputs | {certificate_path} <= set(state["hashed"]))
            self.assertEqual(context_sha, b.digest(context))
            state["events"].append("current-tests")
            plan = runner.build_plan(head)
            return dict(schema="fold-c352-test-evidence-v1", plan=plan,
                        tests=len(runner.validate_plan(plan)), modules=len(plan["groups"]),
                        successful=True, proofs=[])

        def science(root, folder, head, context, context_sha):
            self.assertTrue(state["held"])
            self.assertIn("current-tests", state["events"])
            state["events"].append("fresh-science")
            return dict(summary=self.science_summary(), outputs=[], native_load={}), {}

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
                "c352_independent_verifier = " + b.canonical_bytes(marker).decode("utf-8"), encoding="utf-8")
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

    def test_registration_pins_the_accepted_certificate_and_only_seven_consumer_sources(self):
        value = runner.registration()
        self.assertEqual(runner.validate_registration(), value)
        self.assertEqual(b.digest(value), "93dbc874069112a0153540bc9010e43bb3070b295f4262165ce16eb627e8958a")
        self.assertEqual(value["baseline"], dict(
            qualification_id="C350-VERIFICATION-BASELINE-1",
            invocation_head="ddf81e1d1df34ab71fda7be17e700a4275839ad0",
            reviewed_source_head="1eb7d84f5f0174d318b1c0107aa6d36bdb20043c",
            publication_head="8c1eddf87835877e32febc18376dd4d6f823fea3",
            certificate_path="runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json",
            certificate_sha256="c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5"))
        self.assertEqual(set(value["allowed_additions"]), {
            "tools/c352_execution.py", "tools/invoke_c352.ps1", "tests_lm/test_v05_c352_execution.py",
            "docs/c352-execution-registration.md"})
        self.assertEqual(set(value["consumer_own"]), b.NON_BASELINE_CONSUMER_FILES)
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
        expected_names = set(runner.spec().OWN) | set(runner.ADDITIONS)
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
                    new = self.root.parent / "outside-c352-input" / old.name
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
        cases = ("C351 DEFERRED UNEXECUTED\nC352 PREPARED / NOT ACTIVE",
                 "C351 ACTIVE / NOT YET JUDGED",
                 "C352 ACTIVE / NOT YET JUDGED\nC351 ACTIVE / NOT YET JUDGED",
                 "C352 ACTIVE / NOT YET JUDGED\nC351 ACTIVE / UNKNOWN",
                 "C352 ACTIVE / INVALID ATTEMPT RECOVERY")
        for formal in cases:
            with self.subTest(formal=formal):
                self.handoff(formal=formal)
                with self.assertRaises(ValueError):
                    runner.active_guard(self.root, self.head)

    def test_active_guard_rejects_pending_review_and_duplicate_formal_section(self):
        for kwargs in (dict(review="PENDING"), dict(extra="## Formal state\nC352 ACTIVE / NOT YET JUDGED\n")):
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
        marker = self.root / "runs/c352-attempts" / (self.head + ".json")
        before = marker.read_bytes()
        self.assertTrue(self.folder.is_dir())
        self.assertFalse((self.folder / "execution.log").exists())
        another = self.root / "runs" / ("c352-text-memory-connection-" + "2" * 32)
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
        another = self.root / "runs" / ("c352-text-memory-connection-" + "3" * 32)
        with self.assertRaises((ValueError, FileExistsError)):
            runner.claim_attempt(self.root, self.head, another)
        self.assertFalse(another.exists())

    def test_reserve_main_does_not_claim_when_preflight_fails(self):
        arguments = ["c352_execution.py", "--root", str(self.root), "--folder", str(self.folder),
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
        self.assertFalse((self.root / "runs/c352-attempts").exists())

    def test_actual_reserve_preflight_rejects_changed_qualified_runtime_before_claim(self):
        self.handoff()
        arguments = ["c352_execution.py", "--root", str(self.root), "--folder", str(self.folder),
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
        self.assertFalse((self.root / "runs/c352-attempts").exists())

    def test_actual_reserve_preflight_rejects_missing_baseline_ancestry_before_claim(self):
        self.handoff()
        arguments = ["c352_execution.py", "--root", str(self.root), "--folder", str(self.folder),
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
        self.assertFalse((self.root / "runs/c352-attempts").exists())

    def test_isolated_real_entry_rejects_stale_head_without_reserving(self):
        folder = ROOT / "runs" / (runner.RUN_PREFIX + uuid.uuid4().hex)
        unused = self.root / "unused-entry-bytecode"
        command = [sys.executable, "-I", "-B", "-X", "pycache_prefix=" + str(unused),
                   str(ROOT / "tools/c352_execution.py"), "--root", str(ROOT), "--folder", str(folder),
                   "--expected-head", "0" * 40, "--mode", "reserve"]
        result = subprocess.run(command, cwd=self.root, capture_output=True, text=True,
                                encoding="utf-8", errors="strict", timeout=90)
        self.assertNotEqual(result.returncode, 0)
        self.assertRegex(result.stderr, "stale invocation HEAD|wrong branch")
        self.assertNotIn("ModuleNotFoundError", result.stderr)
        self.assertNotIn("c352_attempt =", result.stdout)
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
            arguments = ["c352_execution.py", "--root", str(self.root), "--folder", str(self.folder),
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
        context = dict(invocation_head=self.head, runtime={"identity": {"fixture": True}})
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
                     patch.object(runner, "verify_current_tests"), \
                     patch.object(runner, "validate_science_proof", return_value=summary):
                    if name == "saved-only":
                        self.assertEqual(runner.verify_saved_candidate(
                            self.root, self.folder, self.head, candidate, context), summary)
                    else:
                        with self.assertRaisesRegex(ValueError, "forbid"):
                            runner.verify_saved_candidate(self.root, self.folder, self.head, candidate, context)
                self.assertEqual((torch.nn.Module.__call__, torch.load, torch.Tensor.backward, torch.save), original)

    def test_actual_loader_selects_only_c352_science_and_executor_contracts(self):
        modules = ("tests_lm.test_v05_c352_text_memory_connection", "tests_lm.test_v05_c352_execution")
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
        workers = [("module", 0), ("module", 1), ("science", None), ("verify", None)]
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


if __name__ == "__main__":
    unittest.main()
