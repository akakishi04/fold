"""C371 execution boundaries using invented data and disposable Git only.

Tests use mocked preflight inventories and a disjoint science fixture.
"""
from __future__ import annotations

import contextlib
import copy
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
import torch

from tools import c371_execution as e
from tools import c371_runtime_boundary as q

ROOT = Path(__file__).resolve().parents[1]
HEAD, REVIEWED, CONTEXT = "a" * 40, "b" * 40, "c" * 64


def groups():
    return [dict(module=name, test_ids=[t.id() for t in e.shared.flatten(
        unittest.defaultTestLoader.loadTestsFromName(name))]) for name in e.TEST_MODULES]


def registration_fixture():
    return dict(schema="fold-c371-execution-registration-v1", experiment_id=e.EXPERIMENT_ID,
        revision=e.REVISION, scientific_revision=e.SCIENCE_REVISION, stage=e.STAGE,
        qualification_id=q.QUALIFICATION_ID, expected_runtime_sha256=q.EXPECTED_RUNTIME_SHA,
        preflight_revision=q.PREFLIGHT_REVISION, p1_runtime_delta=q.p1_delta(),
        scientific_execution_automatic_retry=False, science=e.science.specification(),
        source_anchor=e.SOURCE_ANCHOR, allowed_additions=list(e.NEW_PATHS),
        qualification_scope="THIS_ATTEMPT", direct_inputs=[], direct_input_bytes=0,
        tests=groups(), current_test_exclusions=[], worker_timeout_seconds=30,
        max_science_output_bytes=e.science.MAX_SCIENCE_BYTES)


class C371ExecutionTests(unittest.TestCase):
    configuration = e.science.fixture_configuration()

    def test_registration_requires_generated_cases_only_and_no_exclusions(self):
        good = registration_fixture()
        for change in (None, lambda v: v["direct_inputs"].append({"path": "runs/old/data"}),
                       lambda v: v.update(direct_input_bytes=1),
                       lambda v: v.update(qualification_scope="INHERITED"),
                       lambda v: v.update(qualification_id="C364-RUNTIME-Q2"),
                       lambda v: v.update(preflight_revision="C371-P1"),
                       lambda v: v["p1_runtime_delta"].update(status="MATCH"),
                       lambda v: v.update(expected_runtime_sha256=q.frozen.EXPECTED_RUNTIME_SHA),
                       lambda v: v.update(current_test_exclusions=["invented.omission"]),
                       lambda v: v["allowed_additions"].pop(),
                       lambda v: v.update(scientific_execution_automatic_retry=True)):
            value = copy.deepcopy(good)
            if change:
                change(value)
            with mock.patch.object(e.b, "read_json", return_value=value), \
                    mock.patch.object(e, "REGISTRATION_SHA", e.b.digest(value)):
                if change:
                    with self.assertRaises(ValueError):
                        e.registration()
                else:
                    self.assertEqual(e.registration(), good)

    def test_actual_loader_rejects_omitted_duplicate_or_reordered_ids(self):
        actual = groups()
        with mock.patch.object(e, "registration", return_value=dict(tests=actual)):
            self.assertEqual(e.loaded_groups(), actual)
        group = actual[0]
        self.assertEqual(len(e.selected_tests(group["module"], group["test_ids"])), len(group["test_ids"]))
        for changed in (group["test_ids"][:-1], group["test_ids"][::-1], group["test_ids"] * 2):
            with self.assertRaises(ValueError):
                e.selected_tests(group["module"], changed)

    def test_active_guard_parses_real_formal_state_and_rejects_old_or_ambiguous_state(self):
        valid = ("# Invented control fixture\n\n## Formal state\n\nC371 ACTIVE / NOT YET JUDGED\n"
                 "c371_execution_revision = C371-R0\nc371_post_authoring_review = PASS\n"
                 "c371_reviewed_source_head = " + REVIEWED + "\n\n## History\nC364 ACTIVE / NOT YET JUDGED\n")
        with tempfile.TemporaryDirectory() as temporary, contextlib.ExitStack() as stack:
            root = Path(temporary)
            (root / "docs").mkdir()
            path = root / "docs/experiment-ledger-and-handoff.md"
            stack.enter_context(mock.patch.object(e, "registration"))
            stack.enter_context(mock.patch.object(e, "preserve_source"))
            guard = stack.enter_context(mock.patch.object(e.b, "guard_tree"))
            bridge = stack.enter_context(mock.patch.object(e.b, "review_bridge"))
            path.write_text(valid, encoding="utf-8")
            self.assertEqual(e.active_guard(root, HEAD), REVIEWED)
            guard.assert_called_with(root, HEAD)
            bridge.assert_called_once_with(root, HEAD, REVIEWED)
            for changed in (valid.replace("C371 ACTIVE", "C365 ACTIVE"),
                    valid.replace("c371_execution_revision = C371-R0", "c371_execution_revision = C365-R0"),
                    valid.replace("c371_post_authoring_review = PASS", "c371_post_authoring_review = PENDING"),
                    valid.replace("## History", "C371 ACTIVE / NOT YET JUDGED\n\n## History"),
                    valid.replace("## History", "## Formal state")):
                path.write_text(changed, encoding="utf-8")
                with self.assertRaises(ValueError):
                    e.active_guard(root, HEAD)

    def test_attempt_is_exclusive_and_failure_marker_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / "runs" / (e.RUN_PREFIX + "1" * 32)
            value = e.claim_attempt(root, HEAD, folder)
            before = e.attempt_path(root, HEAD).read_bytes()
            self.assertEqual(e.check_attempt(root, HEAD, folder), value)
            with self.assertRaises(ValueError):
                e.claim_attempt(root, "f" * 40, root / "runs" / (e.RUN_PREFIX + "2" * 32))
            self.assertEqual(e.attempt_path(root, HEAD).read_bytes(), before)
            with self.assertRaises(ValueError):
                e.folder_contract(root, root / "elsewhere" / folder.name)

    def test_fresh_worker_cli_binds_phase_and_readiness_without_fixture_option(self):
        root, folder = Path("/invented"), Path("/invented/runs/attempt")
        for mode in ("module", "powershell", "qualify", "science", "verify"):
            kwargs = dict(index=0) if mode == "module" else {}
            if mode in ("qualify", "verify"):
                kwargs["execution_sha"] = "d" * 64
            if mode in ("science", "verify"):
                kwargs["qualification_sha"] = "e" * 64
            command = e.fresh_command(root, folder, HEAD, mode, CONTEXT, **kwargs)
            self.assertIn(str(root / "tools/c371_execution.py"), command)
            self.assertEqual(command[command.index("--mode") + 1], mode)
            self.assertIn("-I", command)
            self.assertIn("-B", command)
            self.assertNotIn("--fixture", command)
        for mode, kwargs in (("science", {}), ("verify", dict(execution_sha="d" * 64)),
                             ("module", dict(index=True)), ("powershell", dict(index=0))):
            with self.assertRaises(ValueError):
                e.fresh_command(root, folder, HEAD, mode, CONTEXT, **kwargs)

    def test_real_worker_capture_preserves_unicode_and_retains_failed_attempt(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(e, "registration", return_value={
                "worker_timeout_seconds": 30}), contextlib.redirect_stdout(io.StringIO()):
            root = Path(temporary)
            good = root / "good.log"
            pid = e.run_worker(root, [sys.executable, "-u", "-c",
                "import sys; sys.stdout.reconfigure(encoding='utf-8'); print('日本語')"], good, "invented")
            self.assertGreater(pid, 0)
            self.assertEqual(good.read_bytes().decode("utf-8").splitlines(), ["日本語"])
            failed = root / "failed.log"
            with self.assertRaisesRegex(ValueError, "no automatic retry"):
                e.run_worker(root, [sys.executable, "-u", "-c", "print('preserve'); raise SystemExit(7)"],
                             failed, "invented failure")
            self.assertIn(b"preserve", failed.read_bytes())
            with self.assertRaises(FileExistsError):
                e.run_worker(root, [sys.executable, "-c", "pass"], failed, "forbidden retry")

    def test_saved_worker_requires_unique_console_marker_and_exact_context(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            runtime = dict(identity={"fixture": "invented"})
            context = dict(invocation_head=HEAD, runtime=runtime)
            identity = dict(invocation_head=HEAD, pid=os.getpid() + 10000, parent_pid=os.getpid(),
                            runtime_identity_sha256=e.b.digest(runtime["identity"]))
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                proof = e.close_worker(folder, "module-00.json", identity, CONTEXT, {"fixture": True})
            (folder / "module-00.log").write_text(printed.getvalue(), encoding="utf-8")
            self.assertEqual(e.read_worker(folder, "module-00.json", identity["pid"], context, CONTEXT), proof)
            with self.assertRaises(ValueError):
                e.read_worker(folder, "module-00.json", identity["pid"], context, "d" * 64)
            (folder / "module-00.log").write_text(printed.getvalue() * 2, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unique worker"):
                e.read_worker(folder, "module-00.json", identity["pid"], context, CONTEXT)

    def test_no_neural_guard_rejects_caught_work_and_restores_framework_api(self):
        original = torch.nn.Module.__init__
        with self.assertRaisesRegex(ValueError, "attempted neural work"):
            with e.no_neural_work():
                try:
                    torch.nn.Linear(1, 1)
                except ValueError:
                    pass
        self.assertIs(torch.nn.Module.__init__, original)
        with e.no_neural_work() as observed:
            self.assertEqual(float(np.sum([1.0, 2.0])), 3.0)
        self.assertTrue(all(value == 0 for value in observed.values()))

    def test_science_worker_requires_readiness_before_fresh_data_and_rechecks_identity(self):
        api = e.science_api()
        events = []
        context, identity = {"fixture": True}, {"pid": 101}
        receipt = {"work": e.science.expected_work()}
        marker = "d" * 64

        def worker(*args):
            events.append("context")
            return context, identity

        def generate(root, output, head, *, emit):
            events.append("produce")
            self.assertEqual((output, head, emit), (root / "science", HEAD, e.emit))
            return receipt

        with tempfile.TemporaryDirectory() as temporary, contextlib.ExitStack() as stack:
            root = Path(temporary)
            replace = stack.enter_context
            replace(mock.patch.object(e, "worker_context", side_effect=worker))
            ready = replace(mock.patch.object(e, "require_runtime_readiness", side_effect=ValueError("stale")))
            produce = replace(mock.patch.object(api, "run", side_effect=generate))
            observed = {"work": receipt["work"]}
            replace(mock.patch.object(e, "comparison_scope",
                                      side_effect=lambda: contextlib.nullcontext(observed)))
            bind = replace(mock.patch.object(e, "bind_observed_work",
                                            side_effect=lambda *a: events.append("count")))
            validate = replace(mock.patch.object(e, "validate_science_receipt",
                                                side_effect=lambda *a: events.append("receipt")))
            close = replace(mock.patch.object(e, "close_worker", side_effect=lambda *a: events.append("close")))
            with self.assertRaisesRegex(ValueError, "stale"):
                e.science_worker(root, root, HEAD, CONTEXT, marker)
            ready.assert_called_once_with(root, root, context, CONTEXT, marker)
            produce.assert_not_called()
            close.assert_not_called()
            events.clear()
            ready.side_effect = lambda *a: events.append("ready")
            e.science_worker(root, root, HEAD, CONTEXT, marker)
            self.assertEqual(events, ["context", "ready", "produce", "count", "receipt", "context", "close"])
            bind.assert_called_once_with(observed, receipt["work"])
            validate.assert_called_once_with(root, root, HEAD, receipt)
            self.assertEqual(close.call_args.args[-1]["receipt_sha256"], e.b.digest(receipt))

    def test_real_fixture_producer_and_verifier_observe_distinct_work(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / "runs/invented/science"
            with e.comparison_scope(self.configuration) as observed:
                receipt = e.science_api().run_fixture(root, folder, HEAD)
            e.bind_observed_work(observed, receipt["work"], self.configuration)
            with e.comparison_scope(self.configuration, "verifier") as verified:
                summary = e.evidence_api().verify_fixture_outputs(root, folder, HEAD)
            self.assertEqual(summary, receipt["summary"])
            e.check_route_work(summary, self.configuration)
            for field in ("work", "verifier_work"):
                bad = copy.deepcopy(summary)
                bad[field]["reroute_2"] += 1
                with self.assertRaises(ValueError):
                    e.check_route_work(bad, self.configuration)
            choices = summary["choices"]
            e.check_choice_inventory(choices, self.configuration)
            for invalid in (choices[1:], choices[::-1], choices + choices[:1], None):
                with self.assertRaises(ValueError):
                    e.check_choice_inventory(invalid, self.configuration)
            for name in ("all", "nonconcentrated"):
                bad = copy.deepcopy(choices)
                bad[0][name]["paired"]["neither"] += 1
                with self.assertRaises(ValueError):
                    e.check_choice_inventory(bad, self.configuration)
                bad = copy.deepcopy(choices)
                bad[0][name]["product"]["map_flips"] += 1
                with self.assertRaises(ValueError):
                    e.check_choice_inventory(bad, self.configuration)
            e.bind_observed_work(verified, summary["verifier_work"], self.configuration, "verifier")
            for arm in e.science.ARMS:
                self.assertGreater(observed["work"][arm], verified["work"][arm])
            self.assertGreater(verified["work"]["enumerate"], 0)
            work = observed["work"]
            extra = sum(work[prefix + str(d)] for prefix in ("reroute_", "dual_reroute_")
                        for d in e.science.DEPTHS)
            self.assertEqual(work["tasks"] + extra, work["final_queries"])
            for field in ("work", "verifier_work"):
                bad = copy.deepcopy(summary)
                bad[field]["dual_reroute_4"] += 1
                with self.assertRaises(ValueError):
                    e.check_route_work(bad, self.configuration)
            for name in ("dual_reroutes", "bit_only", "dual_bit_fixed", "dual_bit_introduced"):
                bad = copy.deepcopy(choices)
                bad[0]["nonconcentrated"][name] += 1
                with self.assertRaises(ValueError):
                    e.check_choice_inventory(bad, self.configuration)
            self.assertTrue(all(n == 0 for n in observed["no_neural_work"].values()))
            with self.assertRaises(ValueError):
                e.bind_observed_work(observed, summary["verifier_work"], self.configuration, "verifier")
            with self.assertRaises(ValueError):
                e.validate_science_receipt(root, folder.parent, HEAD, receipt)

    def test_held_measurement_and_replay_charge_every_depth_on_forced_reroutes(self):
        api = e.science_api()
        original = api.data._paired_cases

        def tiny_gap(config, seed, n, wiring):
            self.assertEqual(config, self.configuration)
            families = original(config, seed, n, wiring)
            for cases in families.values():
                for case in cases:
                    case["features"] = np.zeros_like(case["features"])
                    case["outer"] = np.array([0.005] + [0.] * 7)
                    case["features"].setflags(write=False)
                    case["outer"].setflags(write=False)
            return families

        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(api.data, "_paired_cases", tiny_gap):
            root = Path(temporary)
            folder = root / "runs/synthetic/science"
            with e.comparison_scope(self.configuration) as measured:
                receipt = api.run_fixture(root, folder, HEAD)
            with e.comparison_scope(self.configuration, "verifier") as verified:
                summary = e.evidence_api().verify_fixture_outputs(root, folder, HEAD)
            self.assertEqual(summary, receipt["summary"])
            e.check_route_work(summary, self.configuration)
            for observed, phase in ((measured, "producer"), (verified, "verifier")):
                base = e.science.expected_work(self.configuration, phase)
                extras = [base["routed"] // 3] * 3
                self.assertEqual(observed["work"], e.science.expected_work(self.configuration, phase, extras, extras))
                self.assertEqual(observed["work"]["final_queries"], base["tasks"] + base["routed"] + base["dual"])
                self.assertEqual(observed["work"]["local_calls"], base["local_calls"] + 14 * extras[0])
                with self.assertRaises(ValueError):
                    e.bind_observed_work(observed, base, self.configuration, phase)

    def test_observer_rejects_missing_or_extra_query_work_even_if_claims_are_unchanged(self):
        api = e.science_api()
        original = api.finalize
        with self.assertRaisesRegex(ValueError, "actual numerical calls"):
            with e.comparison_scope(self.configuration):
                pass
        self.assertIs(api.finalize, original)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaisesRegex(ValueError, "actual numerical calls"):
                with e.comparison_scope(self.configuration):
                    e.science_api().run_fixture(root, root / "runs/invented/science", HEAD)
                    api.finalize(np.zeros(8), np.zeros(8))
        self.assertIs(api.finalize, original)

    def test_science_worker_will_not_enter_measurement_without_current_readiness(self):
        with mock.patch.object(e, "worker_context", return_value=({}, {})), \
                mock.patch.object(e, "require_runtime_readiness", side_effect=ValueError("no readiness")), \
                mock.patch.object(e, "science_api") as api, mock.patch.object(e, "close_worker") as close:
            with self.assertRaisesRegex(ValueError, "no readiness"):
                e.science_worker(ROOT, ROOT / "runs/invented", HEAD, CONTEXT, "e" * 64)
            api.assert_not_called()
            close.assert_not_called()



class C371PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        (self.root / "runs").mkdir()
        self.folder = self.root / "runs" / (e.RUN_PREFIX + "3" * 32)
        self.expected = dict(identity=dict(path_sha256="1" * 64, windows=["11", "10.0.1", "SP0", ""],
            environment={"OMP_NUM_THREADS": None}, prefix="private-directory", isolated=1),
            inventory=dict(roots={"venv": "private-venv"}, files={"venv/old": [3, "4" * 64]},
                           versions={"git": "old"}))
        self.current = copy.deepcopy(self.expected)
        self.logs = {}
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(mock.patch.object(e.qualification, "reviewed_runtime", return_value=self.expected))
        stack.enter_context(mock.patch.object(e.qualification, "EXPECTED_IDENTITY_SHA",
                                              e.b.digest(self.expected["identity"])))
        stack.enter_context(mock.patch.object(e, "emit", side_effect=self.logs.__setitem__))
        self.collect = stack.enter_context(mock.patch.object(e.b, "runtime_fingerprint", return_value=self.current))

    def check(self, first=None):
        e.check_preflight_runtime(self.root, HEAD, self.folder, {"runtime": self.expected},
                                  self.current["identity"] if first is None else first)

    def test_matching_preflight_is_read_only_and_grants_no_qualification(self):
        self.check()
        self.collect.assert_called_once()
        self.assertFalse(self.logs["c371_preflight_inventory_match"]["qualification_granted"])
        self.assertNotIn("c371_runtime_delta", self.logs)
        self.assertEqual(list(self.folder.parent.iterdir()), [])

    def test_identity_mismatch_discloses_only_policy_fields_and_never_reserves(self):
        observed = self.current["identity"]
        observed.update(path_sha256="2" * 64, prefix="private-changed",
                        environment={"OMP_NUM_THREADS": "private-value"})
        observed["windows"][1] = "10.0.2"
        with self.assertRaisesRegex(ValueError, "before reservation"):
            self.check()
        record = self.logs["c371_runtime_delta"]
        self.assertEqual(record["identity"]["path_sha256"], ["1" * 64, "2" * 64])
        self.assertEqual(record["identity"]["environment"], ["OMP_NUM_THREADS"])
        self.assertEqual(record["identity"]["windows"][1][1], "10.0.2")
        self.assertNotIn("private", str(self.logs))
        self.assertEqual(record["inventory"]["files"], {})
        self.assertEqual(list(self.folder.parent.iterdir()), [])

    def test_file_changes_remain_local_and_cannot_overwrite_a_previous_record(self):
        self.current["inventory"]["files"] = {"venv/private-added": [5, "5" * 64]}
        self.current["inventory"]["versions"]["git"] = "new"
        with self.assertRaisesRegex(ValueError, "before reservation"):
            self.check()
        record = self.logs["c371_runtime_delta"]
        self.assertEqual(record["inventory"]["files"], {"venv": {"added": 1, "removed": 1}})
        self.assertEqual(record["inventory"]["metadata"], ["versions"])
        self.assertNotIn("private", str(self.logs))
        path = self.folder.parent / record["local_detail"]
        self.assertEqual(e.b.sha256_file(path), record["local_sha256"])
        self.assertIn("venv/private-added", e.b.read_json(path)["changes"])
        self.current["inventory"]["files"]["venv/old"] = [3, "6" * 64]
        with self.assertRaisesRegex(ValueError, "before reservation"):
            self.check()
        second = self.logs["c371_runtime_delta"]
        self.assertEqual(second["inventory"]["files"]["venv"]["changed"], 1)
        self.assertEqual(second["local_detail"], "unavailable")
        self.assertEqual(e.b.sha256_file(path), record["local_sha256"])
        self.assertFalse(self.folder.exists())
        self.assertFalse((self.root / e.ATTEMPT_DIRECTORY).exists())

    def test_identity_change_during_scan_and_bool_integer_collision_stop(self):
        first = dict(self.expected["identity"], isolated=True)
        with self.assertRaisesRegex(ValueError, "before reservation"):
            self.check(first)
        self.assertEqual(self.logs["c371_runtime_delta"]["status"], "UNSTABLE")
        self.assertIn("isolated", self.logs["c371_runtime_delta"]["identity"])
        self.assertNotIn("c371_preflight_inventory_match", self.logs)

    def test_collection_failure_keeps_identity_and_omits_raw_error(self):
        self.current["identity"]["path_sha256"] = "3" * 64
        self.collect.side_effect = OSError("private-path")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.check()
        record = self.logs["c371_runtime_delta"]
        self.assertEqual(record["status"], "INCOMPLETE")
        self.assertEqual(record["identity"]["path_sha256"][-1], "3" * 64)
        self.assertNotIn("private", str(self.logs))
        self.assertEqual(list(self.folder.parent.iterdir()), [])
