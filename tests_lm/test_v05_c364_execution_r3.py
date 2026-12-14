"""R3 exact replacement selection and unchanged pipeline on invented fixtures.

No native runtime collection, native qualification or registered scientific
population is executed here. The real loader and shared test-result tracker
are exercised, including explicit failures/skips that must remain failures.
"""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import copy
import inspect
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import c364_execution_r2 as previous
from tools import c364_execution_r3 as execution
from tests_lm import test_v05_c364_execution_r2 as old_fixtures

REPOSITORY = Path(__file__).resolve().parents[1]
HEAD, CONTEXT_SHA = "1" * 40, "2" * 64
TRANSPORT_MODULE = "tests_lm.test_c364_subprocess_transport"


def current_groups():
    excluded = {row["excluded_test_id"] for row in execution.TEST_REPLACEMENTS}
    return [dict(module=module, test_ids=[test.id() for test in execution.shared.flatten(
            unittest.defaultTestLoader.loadTestsFromName(module)) if test.id() not in excluded])
            for module in execution.TEST_MODULES]


def registration_fixture():
    value = execution.b.read_json(REPOSITORY / "docs/c364-r2-execution-registration.json")
    value.update(schema="fold-c364-r3-execution-registration-v1", revision=execution.REVISION,
                 source_anchor=execution.SOURCE_ANCHOR, allowed_additions=list(execution.NEW_PATHS),
                 tests=current_groups(), current_test_replacements=copy.deepcopy(list(execution.TEST_REPLACEMENTS)),
                 current_test_exclusions=[row["excluded_test_id"] for row in execution.TEST_REPLACEMENTS])
    return value


def invented_selected_suite(outcome="pass"):
    calls = []

    def replaced(self):
        calls.append("excluded")
        raise AssertionError("A superseded fixture must never execute in R3")

    def kept(self):
        calls.append("selected")
        if outcome == "fail":
            self.fail("invented selected failure")
        if outcome == "skip":
            self.skipTest("invented skip must not be accepted")

    methods = {"__module__": TRANSPORT_MODULE, "test_selected": kept}
    for row in execution.TEST_REPLACEMENTS:
        methods[row["excluded_test_id"].rsplit(".", 1)[1]] = replaced
    case = type("TestSubprocessTransport", (unittest.TestCase,), methods)
    tests = list(execution.shared.flatten(unittest.defaultTestLoader.loadTestsFromTestCase(case)))
    return tests, [TRANSPORT_MODULE + ".TestSubprocessTransport.test_selected"], calls


class C364R3ExecutionTests(unittest.TestCase):
    def test_registration_requires_exact_two_replacements_and_unchanged_science(self):
        value = registration_fixture()
        with patch.object(execution.b, "read_json", return_value=value), \
             patch.object(execution, "REGISTRATION_SHA", execution.b.digest(value)):
            self.assertEqual(execution.registration(), value)
        self.assertEqual(value["science"], previous.contract.specification())
        self.assertEqual(execution.SCIENCE_REVISION, "C364-R0")
        for alter in (
            lambda row: row.update(revision="C364-R2"),
            lambda row: row.update(source_anchor=previous.SOURCE_ANCHOR),
            lambda row: row.update(science={}),
            lambda row: row.update(current_test_exclusions=[]),
            lambda row: row["current_test_exclusions"].append(TRANSPORT_MODULE + ".Unknown.test_omitted"),
            lambda row: row["current_test_replacements"].pop(),
            lambda row: row["current_test_replacements"][0].update(replacement_test_id="unregistered.test"),
            lambda row: row["current_test_replacements"][0].update(reason="unknown"),
        ):
            altered = copy.deepcopy(value)
            alter(altered)
            with patch.object(execution.b, "read_json", return_value=altered), \
                 patch.object(execution, "REGISTRATION_SHA", execution.b.digest(altered)), self.assertRaises(ValueError):
                execution.registration()

    def test_actual_loader_preserves_all_other_ids_and_requires_replacements(self):
        groups = current_groups()
        self.assertEqual(execution.TEST_MODULES[0], "tests_lm.test_c364_subprocess_transport_r3")
        self.assertEqual(execution.TEST_MODULES[1:1 + len(previous.TEST_MODULES)], previous.TEST_MODULES)
        previous_ids = {test.id() for name in previous.TEST_MODULES for test in execution.shared.flatten(
                        unittest.defaultTestLoader.loadTestsFromName(name))}
        selected_ids = {tid for group in groups for tid in group["test_ids"]}
        excluded = {row["excluded_test_id"] for row in execution.TEST_REPLACEMENTS}
        replacement = {row["replacement_test_id"] for row in execution.TEST_REPLACEMENTS}
        self.assertEqual(previous_ids - selected_ids, excluded)
        self.assertTrue(replacement <= selected_ids)
        with patch.object(execution, "registration", return_value=dict(tests=groups)):
            self.assertEqual(execution.loaded_groups(), groups)
        for change in (
            lambda rows: rows[0]["test_ids"].pop(),
            lambda rows: next(row for row in rows if row["module"] == "tests_lm.test_c364_subprocess_transport_r3")["test_ids"].pop(),
            lambda rows: next(row for row in rows if row["module"] == TRANSPORT_MODULE)["test_ids"].append(next(iter(excluded))),
            lambda rows: rows.reverse(),
        ):
            altered = copy.deepcopy(groups)
            change(altered)
            with patch.object(execution, "registration", return_value=dict(tests=altered)), self.assertRaises(ValueError):
                execution.loaded_groups()

    def test_selected_loader_rejects_missing_duplicate_foreign_or_omitted_cases(self):
        tests, expected, _ = invented_selected_suite()
        for loaded, ids in ((tests[:-1], expected), (tests + [tests[0]], expected), (tests, []),
                            (tests, expected + [tests[0].id()])):
            with patch.object(unittest.defaultTestLoader, "loadTestsFromName", return_value=unittest.TestSuite(loaded)), \
                 self.assertRaises(ValueError):
                execution.selected_tests(TRANSPORT_MODULE, ids)
        foreign = unittest.FunctionTestCase(lambda: None)
        with patch.object(unittest.defaultTestLoader, "loadTestsFromName", return_value=unittest.TestSuite(tests + [foreign])), \
             self.assertRaises(ValueError):
            execution.selected_tests(TRANSPORT_MODULE, expected)
        # Specifically removing either registered predecessor is rejected even
        # though the selected passing case and its expected ID remain present.
        for predecessor in execution.TEST_REPLACEMENTS:
            kept = [test for test in tests if test.id() != predecessor["excluded_test_id"]]
            with patch.object(unittest.defaultTestLoader, "loadTestsFromName", return_value=unittest.TestSuite(kept)), \
                 self.assertRaises(ValueError):
                execution.selected_tests(TRANSPORT_MODULE, expected)

    def test_module_worker_tracks_selected_success_and_rejects_failure_or_skip(self):
        for outcome in ("pass", "fail", "skip"):
            tests, expected, calls = invented_selected_suite(outcome)
            groups = [dict(module=TRANSPORT_MODULE, test_ids=expected)]
            with patch.object(unittest.defaultTestLoader, "loadTestsFromName", return_value=unittest.TestSuite(tests)), \
                 patch.object(execution, "loaded_groups", return_value=groups), \
                 patch.object(execution, "worker_context", return_value=({}, {"invented": True})), \
                 patch.object(execution, "close_worker") as close, redirect_stderr(io.StringIO()):
                if outcome == "pass":
                    execution.module_worker(REPOSITORY, REPOSITORY / "runs/invented", HEAD, CONTEXT_SHA, 0)
                    close.assert_called_once()
                    result = close.call_args.args[-1]["result"]
                    execution.b.check_test_result(result, expected)
                    self.assertEqual(result["started_ids"], expected)
                    self.assertEqual(result["success_ids"], expected)
                    self.assertEqual(result["tests"], len(expected))
                else:
                    with self.assertRaises(ValueError):
                        execution.module_worker(REPOSITORY, REPOSITORY / "runs/invented", HEAD, CONTEXT_SHA, 0)
                    close.assert_not_called()
            self.assertEqual(calls, ["selected"])

    def test_complete_pipeline_keeps_probe_first_and_science_after_closed_readiness(self):
        with patch.object(old_fixtures, "execution", execution), old_fixtures.orchestration_fixture() as (root, folder, events, launched), \
             redirect_stdout(io.StringIO()) as console:
            result = execution.run(root, folder, HEAD)
            self.assertEqual(launched, [("powershell", None)]
                             + [("module", index) for index in range(len(execution.TEST_MODULES))]
                             + [("qualify", None), ("science", None), ("verify", None)])
            self.assertEqual(result["revision"], "C364-R3")
            self.assertEqual(result["scientific_revision"], "C364-R0")
            self.assertEqual(result["current_test_replacements"], list(execution.TEST_REPLACEMENTS))
            self.assertEqual(result["current_test_exclusions"], [row["excluded_test_id"] for row in execution.TEST_REPLACEMENTS])
            self.assertFalse(result["excluded_tests_reexecuted"])
            lines = [line.split(" = ", 1)[1] for line in console.getvalue().splitlines()
                     if line.startswith("c364_test_replacements = ")]
            self.assertEqual(len(lines), 1)
            public = execution.b.strict_loads(lines[0])
            self.assertEqual(public["replacements"], result["current_test_replacements"])
            self.assertFalse(public["excluded_tests_reexecuted"])
            self.assertTrue(public["failed_predecessor_results_preserved"])
            self.assertFalse(result["runtime_qualification"]["reusable_certificate"])
            self.assertEqual(result["runtime_qualification"]["acceptance"], "PENDING_EXTERNAL_REVIEW")
            self.assertLess(events.index(("lease-close", "c364-r3-qualification-verifier")), events.index(("science", None)))
            self.assertLess(events.index("saved-only-verification"), events.index(("lease-close", "c364-r3-verifier")))
            self.assertEqual(events[-1], ("lease-close", "c364-r3-parent"))
        for failure in ("probe", "module", "qualify", "qualification-proof"):
            with patch.object(old_fixtures, "execution", execution), \
                 old_fixtures.orchestration_fixture(failure) as (root, folder, _events, launched), \
                 redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                try:
                    execution.run(root, folder, HEAD)
                finally:
                    self.assertNotIn(("science", None), launched)
                    self.assertFalse((folder / "summary.json").exists())

    def test_active_guard_requires_r3_review_and_exact_bridge(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            ledger = root / "docs/experiment-ledger-and-handoff.md"
            ledger.parent.mkdir()
            control = ("## Formal state\nC364 ACTIVE / NOT YET JUDGED\n"
                       "c364_execution_revision = C364-R3\nc364_r3_post_authoring_review = PASS\n"
                       "c364_r3_reviewed_source_head = " + HEAD + "\n")
            with patch.object(execution, "registration"), patch.object(execution.b, "guard_tree"), \
                 patch.object(execution, "preserve_source"), patch.object(execution.b, "review_bridge") as bridge:
                ledger.write_text(control, encoding="utf-8")
                self.assertEqual(execution.active_guard(root, HEAD), HEAD)
                bridge.assert_called_once_with(root, HEAD, HEAD)
                for changed in (control.replace("C364-R3", "C364-R2"), control.replace("review = PASS", "review = PENDING"),
                                control + "c364_execution_revision = C364-R3\n"):
                    ledger.write_text(changed, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        execution.active_guard(root, HEAD)

    def test_r3_reservation_preserves_all_previous_attempts_and_forbids_reuse(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            originals = []
            for revision in ("", "-r1", "-r2"):
                old = root / ("runs/c364" + revision + "-attempts/old.json")
                old.parent.mkdir(parents=True)
                old.write_bytes(("preserve" + revision).encode())
                originals.append((old, old.read_bytes()))
            folder = root / "runs" / (execution.RUN_PREFIX + "a" * 32)
            marker = execution.claim_attempt(root, HEAD, folder)
            self.assertEqual(marker["revision"], "C364-R3")
            self.assertEqual(execution.check_attempt(root, HEAD, folder), marker)
            with self.assertRaises(ValueError):
                execution.claim_attempt(root, "f" * 40, root / "runs" / (execution.RUN_PREFIX + "b" * 32))
            for old, raw in originals:
                self.assertEqual(old.read_bytes(), raw)
            command = execution.fresh_command(root, folder, HEAD, "module", CONTEXT_SHA, index=0)
            self.assertIn(str(root / "tools/c364_execution_r3.py"), command)
            self.assertNotIn(str(root / "tools/c364_execution_r2.py"), command)

    def test_scientific_helpers_and_readiness_remain_byte_identical_to_r2(self):
        for name in ("model_api", "science_api", "evidence_api", "saved_only", "owner_plan", "training_scope",
                     "validate_training_scope", "science_file_names", "validate_science_receipt",
                     "bind_observed_work", "science_worker", "require_runtime_readiness"):
            with self.subTest(function=name):
                self.assertEqual(inspect.getsource(getattr(execution, name)), inspect.getsource(getattr(previous, name)))
        self.assertEqual(execution.contract.expected_work(), previous.contract.expected_work())


if __name__ == "__main__":
    unittest.main()
