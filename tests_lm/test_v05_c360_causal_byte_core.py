"""C360 software-only model/continuation checks on invented byte windows."""
from __future__ import annotations

import copy
import json
import unittest
from unittest import mock

import torch

from fold_lm.v05 import causal_byte_core_ablation as m


def fixture_config(**changes):
    return m.CausalCoreConfig(**(dict(width=4, wide_width=6, window=8, batch_size=2,
        steps=6, mid_step=3, fixture=True) | changes))


def toy_windows():
    texts = (b"xyxy", b"qpq", b"zxxzz", b"ok")
    result = []
    for index, raw in enumerate(texts):
        tokens = [m.BOS, *raw, m.EOS]
        result.append(dict(id=f"toy-{index}", doc_id=f"toy-doc-{index}", offset=0,
                           inputs=tokens[:-1], targets=tokens[1:]))
    return result


class CoreComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.threads = torch.get_num_threads()
        cls.dtype = torch.get_default_dtype()
        torch.set_default_dtype(torch.float32)
        torch.set_num_threads(2)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.threads)
        torch.set_default_dtype(cls.dtype)

    def setUp(self):
        self.config = fixture_config()

    def model(self, seed=11):
        return m.CausalByteCoreComparison(seed, "core64", self.config)

    def session(self, seed=11):
        return m.TrainingSession(seed, toy_windows(), arm="core64", config=self.config,
                                 identities={"data": "toy-only", "source": "toy-source"})

    def test_native_shape_count_and_dtype(self):
        for arm, count, tensors in (("gru64", 58499, 9), ("core64", 91971, 22), ("gru88", 93011, 9)):
            with self.subTest(arm=arm):
                model = m.CausalByteCoreComparison(m.SEEDS[0], arm)
                self.assertEqual(sum(p.numel() for p in model.parameters()), count)
                self.assertEqual(len(list(model.parameters())), tensors)
                self.assertEqual({n: list(p.shape) for n, p in model.named_parameters()}, m.shape_registry(arm))
                self.assertTrue(all(p.dtype == torch.float64 and p.device.type == "cpu"
                                    for p in model.parameters()))
                self.assertEqual(hasattr(model, "core"), arm == "core64")
        self.assertEqual(torch.get_default_dtype(), torch.float32)

    def test_native_overrides_and_unregistered_seed_are_rejected(self):
        for values in ({"width": 4}, {"wide_width": 89}, {"internal_steps": 1},
                       {"steps": 6, "mid_step": 3}, {"learning_rate": .01},
                       {"fixture": 1}, {"width": True}, {"learning_rate": float("nan")}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                m.CausalCoreConfig(**values)
        with self.assertRaises(ValueError):
            m.CausalByteCoreComparison(11, "core64")

    def test_initialization_reproducible_without_changing_global_rng(self):
        before = torch.get_rng_state().clone()
        left, right, different = self.model(), self.model(), self.model(12)
        self.assertTrue(torch.equal(before, torch.get_rng_state()))
        self.assertEqual(m.state_record(left), m.state_record(right))
        self.assertNotEqual(m.digest(m.state_record(left)), m.digest(m.state_record(different)))
        self.assertFalse({p.data_ptr() for p in left.parameters()} &
                         {p.data_ptr() for p in right.parameters()})

    def test_suffix_cannot_change_prefix_logits(self):
        model = self.model().eval()
        a = torch.tensor([[m.BOS, 10, 11, 12, 13]], dtype=torch.int64)
        b = a.clone(); b[:, 3:] = torch.tensor([[75, 76]])
        with torch.inference_mode():
            first, _ = model(a); second, _ = model(b)
        torch.testing.assert_close(first[:, :3], second[:, :3], rtol=0, atol=0)

    def test_split_forward_matches_whole_forward(self):
        model = self.model().eval()
        tokens = torch.tensor([[m.BOS, 22, 23, 24, 25, 26, 27]], dtype=torch.int64)
        with torch.inference_mode():
            whole, final = model(tokens)
            state, outputs = None, []
            for part in (tokens[:, :2], tokens[:, 2:3], tokens[:, 3:]):
                logits, state = model(part, state)
                outputs.append(logits)
        torch.testing.assert_close(whole, torch.cat(outputs, 1), rtol=0, atol=1e-12)
        torch.testing.assert_close(final, state, rtol=0, atol=1e-12)

    def test_right_padding_does_not_advance_continuation_state(self):
        model = self.model().eval()
        short = torch.tensor([[m.BOS, 31]], dtype=torch.int64)
        padded = torch.tensor([[m.BOS, 31, m.PAD, m.PAD]], dtype=torch.int64)
        with torch.inference_mode():
            a, ha = model(short); b, hb = model(padded)
            ca, _ = model(torch.tensor([[42]], dtype=torch.int64), ha)
            cb, _ = model(torch.tensor([[42]], dtype=torch.int64), hb)
        # Different matrix batch shapes can change double reduction rounding.
        torch.testing.assert_close(a, b[:, :2], rtol=0, atol=1e-12)
        torch.testing.assert_close(ha, hb, rtol=0, atol=1e-12)
        torch.testing.assert_close(ca, cb, rtol=0, atol=1e-12)

    def test_new_document_reset_does_not_use_previous_hidden(self):
        model = self.model().eval()
        tokens = torch.tensor([[m.BOS, 21]], dtype=torch.int64)
        with torch.inference_mode():
            first, state = model(tokens)
            fresh, _ = model(tokens)
            carried, _ = model(tokens, state)
        torch.testing.assert_close(first, fresh, rtol=0, atol=0)
        self.assertFalse(torch.equal(first, carried))

    def test_bad_inputs_and_hidden_are_rejected(self):
        model = self.model()
        cases = [torch.tensor([[m.PAD]]), torch.tensor([[1, m.PAD, 2]]),
                 torch.tensor([[-1]]), torch.tensor([[m.VOCAB]]),
                 torch.zeros((1, 1), dtype=torch.float64), torch.zeros((1, 9), dtype=torch.int64)]
        for tokens in cases:
            with self.subTest(tokens=tokens.tolist()), self.assertRaises(ValueError):
                model(tokens)
        with self.assertRaises(ValueError):
            model(torch.tensor([[1]]), torch.zeros((1, 1, 4), dtype=torch.float32))

    def test_json_model_state_round_trip_and_tamper_rejection(self):
        source, target = self.model(), self.model(12)
        record = json.loads(m.blob(m.state_record(source)))
        m.restore_state(target, record)
        self.assertEqual(record, m.state_record(target))
        bad = copy.deepcopy(record); bad["decoder.bias"]["values"][0] = float("nan")
        with self.assertRaises(ValueError):
            m.restore_state(target, bad)
        bad = copy.deepcopy(record); bad["decoder.bias"]["shape"] = [1]
        with self.assertRaises(ValueError):
            m.restore_state(target, bad)

    def test_packing_exact_valid_targets_and_eos(self):
        rows = toy_windows()
        x, y = m.pack_windows(rows, self.config)
        for row, xx, yy in zip(rows, x, y, strict=True):
            n = len(row["targets"])
            self.assertEqual(xx[:n].tolist(), row["inputs"])
            self.assertEqual(yy[:n].tolist(), row["targets"])
            self.assertTrue(bool((xx[n:] == m.PAD).all()))
            self.assertTrue(bool((yy[n:] == m.IGNORE).all()))
        self.assertEqual(int((y == m.EOS).sum()), len(rows))
        self.assertEqual(int((y != m.IGNORE).sum()), sum(len(r["targets"]) for r in rows))

    def test_packing_refuses_noncausal_or_reserved_targets(self):
        for key, value in (("targets", [m.BOS, 120, 121, 120, m.EOS]),
                           ("targets", [0, 120, 121, 120, m.EOS]),
                           ("inputs", [m.BOS, 120, m.PAD, 120, 121])):
            rows = copy.deepcopy(toy_windows()); rows[0][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                m.pack_windows(rows, self.config)

    def test_counter_schedule_is_repeatable_and_within_bounds(self):
        a = m.sample_indices(360001, 1, 1009)
        self.assertEqual(a, m.sample_indices(360001, 1, 1009))
        self.assertNotEqual(a, m.sample_indices(360001, 2, 1009))
        self.assertNotEqual(a, m.sample_indices(360002, 1, 1009))
        self.assertEqual(len(a), 8)
        self.assertTrue(all(0 <= n < 1009 for n in a))
        self.assertEqual(m.sample_indices(11, 1, 1, 2), [0, 0])
        with self.assertRaises(ValueError):
            m.sample_indices(11, 0, 4)

    def test_update_counts_gradients_and_pad_embedding(self):
        session = self.session()
        try:
            before = m.digest(m.state_record(session.model))
            loss = session.update()
            self.assertTrue(loss > 0)
            self.assertEqual(session.completed_step, 1)
            self.assertEqual(session.measured_work["optimizer_steps"], 1)
            self.assertEqual(session.measured_work["forwards"], 1)
            self.assertEqual(session.measured_work["backwards"], 1)
            self.assertNotEqual(before, m.digest(m.state_record(session.model)))
            self.assertTrue(all(p.grad is None for p in session.model.parameters()))
            self.assertTrue(bool((session.model.embedding.weight[m.PAD] == 0).all()))
            self.assertEqual(len(session.optimizer_record()["states"]), 22)
            self.assertEqual(session.measured_work["core_calls"], 2)
        finally:
            session.close()

    def test_fresh_object_resume_next_update_equals_uninterrupted(self):
        uninterrupted, resumed = self.session(), self.session()
        try:
            for _ in range(self.config.mid_step):
                uninterrupted.update()
            saved = json.loads(m.blob(uninterrupted.checkpoint()))
            resumed.restore_checkpoint(saved)
            self.assertEqual(uninterrupted.optimizer_record(), resumed.optimizer_record())
            self.assertEqual(uninterrupted.next_indices(), resumed.next_indices())
            uninterrupted.update(); resumed.update()
            self.assertEqual(m.state_record(uninterrupted.model), m.state_record(resumed.model))
            self.assertEqual(uninterrupted.optimizer_record(), resumed.optimizer_record())
            self.assertEqual(uninterrupted.history, resumed.history)
        finally:
            uninterrupted.close(); resumed.close()

    def test_same_object_resume_keeps_model_and_optimizer_owners(self):
        session = self.session()
        try:
            for _ in range(self.config.mid_step):
                session.update()
            owners = (id(session.model), id(session.optimizer))
            checkpoint = json.loads(m.blob(session.checkpoint()))
            session.restore_checkpoint(checkpoint)
            self.assertEqual(owners, (id(session.model), id(session.optimizer)))
            while session.completed_step < self.config.steps:
                session.update()
            self.assertEqual(session.measured_work["optimizer_steps"], self.config.steps)
            with self.assertRaises(ValueError):
                session.update()
        finally:
            session.close()

    def test_checkpoint_rejects_identity_schedule_and_optimizer_tampering(self):
        session = self.session()
        try:
            for _ in range(self.config.mid_step):
                session.update()
            saved = session.checkpoint()
            changes = [lambda c: c["identities"].update(data="different"),
                       lambda c: c.update(training_windows_sha256="0" * 64),
                       lambda c: c.update(next_batch_window_ids=["wrong"] * 2),
                       lambda c: c["optimizer"]["hyperparameters"].update(lr=1.0),
                       lambda c: c["history"]["target_counts"].__setitem__(0, 1000)]
            for change in changes:
                bad = copy.deepcopy(saved); change(bad)
                with self.assertRaises(ValueError):
                    session.restore_checkpoint(bad)
        finally:
            session.close()

    def test_effective_optimizer_change_fails_before_update(self):
        session = self.session()
        try:
            session.optimizer.param_groups[0]["lr"] = .5
            with self.assertRaises(ValueError):
                session.update()
            self.assertEqual(session.completed_step, 0)
        finally:
            session.close()

    def test_external_step_guard_does_not_double_count_profile_notifications(self):
        # Warm-up makes Adam.step a PyTorch profiler/post-hook wrapper before
        # an external owner guard wraps it, matching a reused test process.
        warm = self.session()
        warm.update(); warm.close()
        original = torch.optim.Adam.step
        observed = []
        def guarded(optimizer, *args, **kwargs):
            result = original(optimizer, *args, **kwargs)
            observed.append(1)
            return result
        with mock.patch.object(torch.optim.Adam, "step", new=guarded):
            session = self.session()
            try:
                session.update()
                self.assertEqual(session.measured_work["optimizer_steps"], 1)
                session.restore_checkpoint(json.loads(m.blob(session.checkpoint())))
                session.update()
                self.assertEqual(session.measured_work["optimizer_steps"], 2)
                self.assertEqual(len(observed), 2)
                self.assertTrue(all(float(state["step"]) == 2
                                    for state in session.optimizer.state.values()))
            finally:
                session.close()

    def test_evaluation_exports_only_ordered_valid_target_logits(self):
        model = self.model()
        before = m.state_record(model)
        batches = list(m.evaluate_windows(model, toy_windows(), batch_size=2))
        labels = torch.cat([entry[1] for entry in batches]).tolist()
        self.assertEqual(labels, [v for row in toy_windows() for v in row["targets"]])
        self.assertEqual(sum(len(entry[0]) for entry in batches), len(labels))
        self.assertTrue(all(entry[0].shape[1] == m.VOCAB for entry in batches))
        self.assertEqual(before, m.state_record(model))
        self.assertTrue(model.training)

    def test_explicit_common_initial_copy_and_independent_storage(self):
        original = m.CausalByteCoreComparison.__init__
        def distinct_candidate(owner, seed, arm, config=None):
            original(owner, seed, arm, config)
            if arm == "core64":
                with torch.no_grad():
                    owner.decoder.weight.add_(0.125)
                    owner.decoder.bias.sub_(0.25)
        with mock.patch.object(m.CausalByteCoreComparison, "__init__", new=distinct_candidate):
            owners, pairing = m.initialize_seed_owners(11, self.config)
        base, candidate, wide = (owners[a] for a in m.ARMS)
        base_state, core_state = m.state_record(base), m.state_record(candidate)
        self.assertEqual(pairing, dict(seed=11, common_names=sorted(m.shape_registry("gru64", self.config)),
            equal=True, independent_storage=True))
        self.assertTrue(all(base_state[n] == core_state[n] for n in pairing["common_names"]))
        pointers = [p.data_ptr() for model in owners.values() for p in model.parameters()]
        self.assertEqual(len(pointers), len(set(pointers)))
        self.assertNotEqual(tuple(wide.embedding.weight.shape), tuple(base.embedding.weight.shape))
        with torch.no_grad():
            base.decoder.bias.add_(1.0)
        self.assertFalse(torch.equal(base.decoder.bias, candidate.decoder.bias))

    def test_seed_fit_order_is_registered_rotation(self):
        self.assertEqual([m.fit_order(seed) for seed in m.SEEDS], [
            ("gru64", "core64", "gru88"), ("core64", "gru88", "gru64"),
            ("gru88", "gru64", "core64")])
        with self.assertRaises(ValueError):
            m.fit_order(11)

    def test_actual_core_calls_are_position_local_two_step_route_zero(self):
        model = self.model()
        captured = []
        def before(module, args, kwargs):
            working, context = args
            captured.append((working.detach().clone(), context.detach().clone(), kwargs["route_index"]))
        handle = model.core.register_forward_pre_hook(before, with_kwargs=True)
        try:
            tokens = torch.tensor([[m.BOS, 10, 11], [m.BOS, 20, 21]], dtype=torch.int64)
            model(tokens); model(tokens)
        finally:
            handle.remove()
        self.assertEqual(model.core_calls, len(captured))
        self.assertEqual(model.core_calls, 4)
        self.assertTrue(all(tuple(w.shape) == (6, 1, 4) and route == 0 for w, _, route in captured))
        self.assertTrue(bool((captured[0][0] == 0).all()))
        self.assertTrue(bool((captured[2][0] == 0).all()))
        self.assertTrue(torch.equal(captured[0][1], captured[1][1]))
        self.assertTrue(torch.equal(captured[2][1], captured[3][1]))
        self.assertFalse(torch.equal(captured[0][0], captured[1][0]))
        self.assertEqual(len(model.core.module_set), 1)

    def test_control_forwards_allocate_and_call_no_core(self):
        with mock.patch.object(m.HighPrecisionFixedRoutingCore, "forward",
                               side_effect=AssertionError("control called core")):
            for arm in ("gru64", "gru88"):
                model = m.CausalByteCoreComparison(11, arm, self.config)
                model(torch.tensor([[m.BOS, 10]], dtype=torch.int64))
                self.assertEqual(model.core_calls, 0)
                self.assertFalse(hasattr(model, "core"))

    def test_other_batch_rows_cannot_change_target_row(self):
        model = self.model().eval()
        first = torch.tensor([[m.BOS, 5, 6], [m.BOS, 7, 8]], dtype=torch.int64)
        second = first.clone(); second[1, 1:] = torch.tensor([99, 100])
        with torch.inference_mode():
            left, _ = model(first); right, _ = model(second)
        torch.testing.assert_close(left[0], right[0], rtol=0, atol=0)

    def test_each_allocated_parameter_tensor_receives_a_real_gradient(self):
        model = self.model()
        tokens, targets = m.pack_windows(toy_windows(), self.config)
        logits, _ = model(tokens)
        loss = torch.nn.functional.cross_entropy(logits.flatten(0, 1), targets.flatten(), ignore_index=m.IGNORE)
        loss.backward()
        for name, parameter in model.named_parameters():
            with self.subTest(parameter=name):
                self.assertIsNotNone(parameter.grad)
                self.assertTrue(bool(torch.isfinite(parameter.grad).all()))
                self.assertGreater(float(parameter.grad.abs().sum()), 0.0)

    def test_every_arm_fresh_resume_matches_next_update(self):
        for arm in m.ARMS:
            with self.subTest(arm=arm):
                original = m.TrainingSession(11, toy_windows(), arm=arm, config=self.config)
                fresh = m.TrainingSession(11, toy_windows(), arm=arm, config=self.config)
                try:
                    for _ in range(self.config.mid_step):
                        original.update()
                    fresh.restore_checkpoint(json.loads(m.blob(original.checkpoint())))
                    original.update(); fresh.update()
                    self.assertEqual(m.state_record(original.model), m.state_record(fresh.model))
                    self.assertEqual(original.optimizer_record(), fresh.optimizer_record())
                    self.assertEqual(original.measured_work, fresh.measured_work)
                    self.assertEqual(fresh.model.forward_calls, 1)
                    self.assertEqual(fresh.model.core_calls, 2 if arm == "core64" else 0)
                finally:
                    original.close(); fresh.close()

    def test_foreign_optimizer_parameters_are_rejected_before_forward(self):
        session = self.session()
        foreign = self.model(12)
        try:
            session.optimizer.param_groups[0]["params"] = list(foreign.parameters())
            with self.assertRaisesRegex(ValueError, "owns exactly"):
                session.update()
            self.assertEqual(session.model.forward_calls, 0)
        finally:
            session.close()

    def test_cross_arm_checkpoint_is_rejected_even_with_shared_base_shapes(self):
        candidate = self.session()
        base = m.TrainingSession(11, toy_windows(), arm="gru64", config=self.config)
        try:
            candidate.update()
            with self.assertRaisesRegex(ValueError, "binding"):
                base.restore_checkpoint(candidate.checkpoint())
            self.assertEqual(base.completed_step, 0)
        finally:
            candidate.close(); base.close()

    def test_parameter_resource_counts_include_core_and_adam_counters(self):
        for arm in m.ARMS:
            session = m.TrainingSession(11, toy_windows(), arm=arm, config=self.config)
            try:
                session.update()
                record = session.resources()
                count = sum(p.numel() for p in session.model.parameters())
                tensors = len(list(session.model.parameters()))
                self.assertEqual(record["parameter_count"], count)
                self.assertEqual(record["parameter_tensor_count"], tensors)
                self.assertEqual(record["parameter_logical_bytes"], count * 8)
                self.assertEqual(record["optimizer_state_logical_bytes"], count * 16 + tensors * 4)
                self.assertEqual(record["core_calls"], 2 if arm == "core64" else 0)
                self.assertIn("excludes construction/checkpoint IO/evaluation", record["timing_scope"])
            finally:
                session.close()



if __name__ == "__main__":
    unittest.main()
