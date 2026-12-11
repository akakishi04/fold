"""C359 software-only model/continuation checks on invented byte windows."""
from __future__ import annotations

import copy
import json
import unittest
from unittest import mock

import torch

from fold_lm.v05 import causal_byte_baseline as m


def fixture_config(**changes):
    return m.CausalByteConfig(**(dict(width=4, window=8, batch_size=2,
        steps=6, mid_step=3, fixture=True) | changes))


def toy_windows():
    texts = (b"xyxy", b"qpq", b"zxxzz", b"ok")
    result = []
    for index, raw in enumerate(texts):
        tokens = [m.BOS, *raw, m.EOS]
        result.append(dict(id=f"toy-{index}", doc_id=f"toy-doc-{index}", offset=0,
                           inputs=tokens[:-1], targets=tokens[1:]))
    return result


class BaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.threads = torch.get_num_threads()
        torch.set_num_threads(2)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.threads)

    def setUp(self):
        self.config = fixture_config()

    def model(self, seed=11):
        return m.CausalByteBaseline(seed, self.config)

    def session(self, seed=11):
        return m.TrainingSession(seed, toy_windows(), config=self.config,
                                 identities={"data": "toy-only", "source": "toy-source"})

    def test_native_shape_count_and_dtype(self):
        model = m.CausalByteBaseline(m.SEEDS[0])
        self.assertEqual(sum(p.numel() for p in model.parameters()), 58499)
        self.assertEqual(len(list(model.parameters())), 9)
        self.assertTrue(all(p.dtype == torch.float64 and p.device.type == "cpu"
                            for p in model.parameters()))
        self.assertFalse(any("core" in n for n, _ in model.named_parameters()))

    def test_native_overrides_and_unregistered_seed_are_rejected(self):
        for values in ({"width": 4}, {"steps": 6, "mid_step": 3}, {"learning_rate": .01},
                       {"fixture": 1}, {"width": True}, {"learning_rate": float("nan")}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                m.CausalByteConfig(**values)
        with self.assertRaises(ValueError):
            m.CausalByteBaseline(11)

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
        a = m.sample_indices(359001, 1, 1009)
        self.assertEqual(a, m.sample_indices(359001, 1, 1009))
        self.assertNotEqual(a, m.sample_indices(359001, 2, 1009))
        self.assertNotEqual(a, m.sample_indices(359002, 1, 1009))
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
            self.assertEqual(len(session.optimizer_record()["states"]), 9)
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


if __name__ == "__main__":
    unittest.main()
