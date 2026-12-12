"""C362 owner/training contracts using invented byte sequences only."""
from __future__ import annotations

import copy
from dataclasses import asdict
import json
import math
import unittest
from unittest import mock

import torch

from fold_lm.v05 import causal_byte_shared_basis as m
from fold_lm.v05_benchmarks import c362_shared_basis_contract as c


def fixture_config(**changes):
    return m.SharedBasisConfig(**(dict(width=4, window=8, batch_size=2, steps=6,
                                      mid_step=3, rank=2, fixture=True) | changes))


def toy_windows():
    rows = []
    for index, raw in enumerate((b"xyxy", b"qpq", b"zxxzz", b"ok")):
        tokens = [m.BOS, *raw, m.EOS]
        rows.append(dict(id=f"invented-{index}", doc_id=f"invented-doc-{index}", offset=0,
                         inputs=tokens[:-1], targets=tokens[1:]))
    return rows


class SharedBasisByteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.threads = torch.get_num_threads()
        cls.dtype = torch.get_default_dtype()
        torch.set_num_threads(2)
        torch.set_default_dtype(torch.float32)

    @classmethod
    def tearDownClass(cls):
        torch.set_default_dtype(cls.dtype)
        torch.set_num_threads(cls.threads)

    def setUp(self):
        self.config = fixture_config()

    def model(self, arm="shared", seed=11):
        return m.CausalByteSharedBasis(seed, arm, self.config)

    def session(self, arm="shared", seed=11, **kwargs):
        return m.TrainingSession(seed, toy_windows(), arm=arm, config=self.config,
                                 identities={"source": "invented-source", "data": "invented-only"}, **kwargs)

    def at_midpoint(self, arm="shared"):
        session = self.session(arm)
        for _ in range(self.config.mid_step):
            session.update()
        self.addCleanup(session.close)
        return session

    def test_native_allocations_and_configuration_match_pure_contract(self):
        self.assertEqual(asdict(m.SharedBasisConfig()), c.native_configuration())
        self.assertIs(m.sample_indices, c.sample_indices)
        self.assertIs(m.fit_order, c.fit_order)
        for arm, expected_count, tensor_count in (("dense", 108675, 28), ("shared", 96899, 26)):
            with self.subTest(arm=arm):
                model = m.CausalByteSharedBasis(c.SEEDS[0], arm)
                self.assertEqual(sum(p.numel() for p in model.parameters()), expected_count)
                self.assertEqual(c.parameter_count(arm), expected_count)
                self.assertEqual(len(list(model.parameters())), tensor_count)
                self.assertEqual({name: list(value.shape) for name, value in model.state_dict().items()},
                                 c.shape_registry(arm))
                self.assertTrue(all(p.dtype == torch.float64 and p.device.type == "cpu"
                                    for p in model.parameters()))
                self.assertEqual((model.forward_calls, model.core_calls), (0, 0))
                self.assertFalse(list(model.buffers()))

    def test_native_and_fixture_boundaries_are_explicit(self):
        for changes in ({"width": 4}, {"steps": 6, "mid_step": 3}, {"rank": 4},
                        {"modules": 1}, {"internal_steps": 1}, {"fixture": 1},
                        {"width": True}, {"learning_rate": float("nan")}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                m.SharedBasisConfig(**changes)
        for changes in ({"rank": 5}, {"modules": 1}, {"steps": 513}, {"mid_step": 6}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                fixture_config(**changes)
        for seed, arm, config in ((11, "shared", None), (True, "shared", self.config),
                                  (11, "other", self.config), (11, "shared", {})):
            with self.subTest(seed=seed, arm=arm), self.assertRaises(ValueError):
                m.CausalByteSharedBasis(seed, arm, config)

    def test_construction_is_reproducible_and_preserves_global_rng(self):
        before = torch.get_rng_state().clone()
        for arm in m.ARMS:
            left, right, other = self.model(arm), self.model(arm), self.model(arm, 12)
            self.assertEqual(m.state_record(left), m.state_record(right))
            self.assertNotEqual(m.digest(m.state_record(left)), m.digest(m.state_record(other)))
            self.assertFalse({p.data_ptr() for p in left.parameters()} &
                             {p.data_ptr() for p in right.parameters()})
        self.assertTrue(torch.equal(before, torch.get_rng_state()))

    def test_paired_initial_functions_and_storage_are_equal_and_independent(self):
        owners, record = m.initialize_seed_owners(11, self.config)
        self.assertEqual(record["materialized_routes"], list(c.ROUTES))
        self.assertTrue(record["equal"] and record["independent_storage"])
        self.assertEqual(record["source_conversion_dtype"], "float32")
        self.assertEqual(record["effective_weight_dtype"], "float64")
        pointers = [p.data_ptr() for owner in owners.values() for p in owner.parameters()]
        self.assertEqual(len(pointers), len(set(pointers)))
        self.assertTrue(all(owner.forward_calls == owner.core_calls == 0 for owner in owners.values()))
        dense, shared = owners["dense"], owners["shared"]
        tokens, _ = m.pack_windows(toy_windows(), self.config)
        hidden = torch.arange(16, dtype=torch.float64).reshape(1, 4, 4) / 31
        with torch.inference_mode():
            for state in (None, hidden):
                first, ha = dense(tokens, state)
                second, hb = shared(tokens, state)
                torch.testing.assert_close(first, second, rtol=0, atol=c.REPLAY_TOLERANCE)
                torch.testing.assert_close(ha, hb, rtol=0, atol=0)
        with torch.no_grad():
            dense.decoder.bias.add_(1)
        self.assertFalse(torch.equal(dense.decoder.bias, shared.decoder.bias))

    def test_pairing_copies_common_layers_and_each_routed_component_explicitly(self):
        original = m.CausalByteSharedBasis.__init__
        def distinct_shared(owner, seed, arm, config=None):
            original(owner, seed, arm, config)
            if arm == "shared":
                with torch.no_grad():
                    owner.decoder.weight.add_(0.125)
                    owner.core.shared.up.bias.add_(0.25)
                    owner.core.gate_logits.add_(0.1)
                    owner.core.norms[1].bias.add_(0.3)
                    owner.core.up_biases[0].add_(0.2)
                    owner.core.down_biases[1].sub_(0.4)
        with mock.patch.object(m.CausalByteSharedBasis, "__init__", new=distinct_shared):
            owners, record = m.initialize_seed_owners(11, self.config)
        dense, shared = owners["dense"], owners["shared"]
        left, right = dict(dense.named_parameters()), dict(shared.named_parameters())
        self.assertTrue(all(torch.equal(left[name], right[name]) for name in record["common_names"]))
        for route in c.ROUTES:
            up, down = shared.core.materialized_role_weights(route)
            target = dense.core.module_set[route]
            torch.testing.assert_close(target.up.weight, up, rtol=0, atol=0)
            torch.testing.assert_close(target.down.weight, down, rtol=0, atol=0)
            torch.testing.assert_close(target.norm.bias, shared.core.norms[route].bias, rtol=0, atol=0)
            torch.testing.assert_close(target.up.bias, shared.core.up_biases[route], rtol=0, atol=0)
            torch.testing.assert_close(target.down.bias, shared.core.down_biases[route], rtol=0, atol=0)
        tokens, _ = m.pack_windows(toy_windows(), self.config)
        torch.testing.assert_close(dense(tokens)[0], shared(tokens)[0], rtol=0, atol=c.REPLAY_TOLERANCE)

    def test_future_suffix_and_other_rows_cannot_change_observed_logits(self):
        first = torch.tensor([[m.BOS, 10, 11, 12, 13], [m.BOS, 20, 21, 22, 23]])
        second = first.clone()
        second[0, 3:] = torch.tensor([90, 91])
        second[1, 1:] = torch.tensor([70, 71, 72, 73])
        for arm in m.ARMS:
            with self.subTest(arm=arm), torch.inference_mode():
                model = self.model(arm).eval()
                left, _ = model(first)
                right, _ = model(second)
                torch.testing.assert_close(left[0, :3], right[0, :3], rtol=0, atol=0)

    def test_chunking_and_right_padding_preserve_causal_continuation(self):
        tokens = torch.tensor([[m.BOS, 22, 23, 24, 25, 26, 27]])
        for arm in m.ARMS:
            with self.subTest(arm=arm), torch.inference_mode():
                model = self.model(arm).eval()
                whole, end = model(tokens)
                state, outputs = None, []
                for part in (tokens[:, :2], tokens[:, 2:3], tokens[:, 3:]):
                    logits, state = model(part, state)
                    outputs.append(logits)
                torch.testing.assert_close(whole, torch.cat(outputs, 1), rtol=0, atol=c.REPLAY_TOLERANCE)
                torch.testing.assert_close(end, state, rtol=0, atol=c.REPLAY_TOLERANCE)
                short = tokens[:, :2]
                padded = torch.tensor([[m.BOS, 22, m.PAD, m.PAD]])
                a, ha = model(short)
                b, hb = model(padded)
                torch.testing.assert_close(a, b[:, :2], rtol=0, atol=c.REPLAY_TOLERANCE)
                # Different padded matrix shapes can change double reduction
                # rounding even though PAD transitions are excluded from state.
                torch.testing.assert_close(ha, hb, rtol=0, atol=c.REPLAY_TOLERANCE)
                torch.testing.assert_close(model(tokens[:, 2:3], ha)[0], model(tokens[:, 2:3], hb)[0],
                                           rtol=0, atol=c.REPLAY_TOLERANCE)

    def test_document_reset_has_no_hidden_core_carry(self):
        tokens = torch.tensor([[m.BOS, 21]])
        for arm in m.ARMS:
            with self.subTest(arm=arm), torch.inference_mode():
                model = self.model(arm).eval()
                first, state = model(tokens)
                fresh, _ = model(tokens)
                carried, _ = model(tokens, state)
                torch.testing.assert_close(first, fresh, rtol=0, atol=0)
                self.assertFalse(torch.equal(first, carried))

    def test_wrong_token_layout_dtype_and_hidden_are_rejected(self):
        cases = [torch.tensor([[m.PAD]]), torch.tensor([[1, m.PAD, 2]]), torch.tensor([[-1]]),
                 torch.tensor([[m.VOCAB]]), torch.zeros((1, 1), dtype=torch.float64),
                 torch.zeros((1, 9), dtype=torch.int64), torch.zeros((0, 2), dtype=torch.int64)]
        for arm in m.ARMS:
            model = self.model(arm)
            for index, tokens in enumerate(cases):
                with self.subTest(arm=arm, case=index), self.assertRaises(ValueError):
                    model(tokens)
            for hidden in (torch.zeros((1, 1, 4), dtype=torch.float32),
                           torch.full((1, 1, 4), float("nan"), dtype=torch.float64),
                           torch.zeros((2, 1, 4), dtype=torch.float64)):
                with self.assertRaises(ValueError):
                    model(torch.tensor([[1]]), hidden)
            self.assertEqual((model.forward_calls, model.core_calls), (0, 0))

    def test_pack_windows_preserves_eos_targets_and_rejects_noncausal_rows(self):
        rows = toy_windows()
        inputs, targets = m.pack_windows(rows, self.config)
        for row, x, y in zip(rows, inputs, targets, strict=True):
            length = len(row["inputs"])
            self.assertEqual(x[:length].tolist(), row["inputs"])
            self.assertEqual(y[:length].tolist(), row["targets"])
            self.assertTrue(bool((x[length:] == m.PAD).all()))
            self.assertTrue(bool((y[length:] == m.IGNORE).all()))
        self.assertEqual(int((targets == m.EOS).sum()), len(rows))
        self.assertEqual(int((targets != m.IGNORE).sum()), sum(len(row["targets"]) for row in rows))
        changes = [("targets", 0, m.BOS), ("targets", 0, 0), ("inputs", 2, m.PAD),
                   ("inputs", 0, True), ("targets", 2, m.EOS)]
        for key, index, value in changes:
            bad = copy.deepcopy(rows)
            bad[0][key][index] = value
            with self.subTest(key=key, index=index, value=value), self.assertRaises(ValueError):
                m.pack_windows(bad, self.config)

    def test_routes_zero_then_one_are_both_called_with_position_local_state(self):
        tokens = torch.tensor([[m.BOS, 10, 11], [m.BOS, 20, 21]])
        for arm in m.ARMS:
            model, captured = self.model(arm), []
            def before(module, args, kwargs):
                working, context = args
                captured.append((working.detach().clone(), context.detach().clone(), kwargs["route_index"]))
            handle = model.core.register_forward_pre_hook(before, with_kwargs=True)
            try:
                model(tokens)
                model(tokens)
            finally:
                handle.remove()
            self.assertEqual([route for _, _, route in captured], [0, 1, 0, 1])
            self.assertEqual((model.forward_calls, model.core_calls), (2, 4))
            self.assertTrue(all(tuple(working.shape) == (6, 1, 4) for working, _, _ in captured))
            self.assertTrue(bool((captured[0][0] == 0).all()) and bool((captured[2][0] == 0).all()))
            self.assertTrue(torch.equal(captured[0][1], captured[1][1]))
            self.assertFalse(torch.equal(captured[0][0], captured[1][0]))

    def test_every_parameter_and_both_routed_coefficients_receive_gradients(self):
        for arm in m.ARMS:
            model = self.model(arm)
            inputs, targets = m.pack_windows(toy_windows(), self.config)
            logits, _ = model(inputs)
            torch.nn.functional.cross_entropy(logits.flatten(0, 1), targets.flatten(),
                                               ignore_index=m.IGNORE).backward()
            for name, parameter in model.named_parameters():
                with self.subTest(arm=arm, parameter=name):
                    self.assertIsNotNone(parameter.grad)
                    self.assertTrue(bool(torch.isfinite(parameter.grad).all()))
                    self.assertGreater(float(parameter.grad.abs().sum()), 0.0)
            if arm == "shared":
                for coefficient in (model.core.up_coeff, model.core.down_coeff):
                    self.assertTrue(all(float(coefficient.grad[route].abs().sum()) > 0 for route in c.ROUTES))

    def test_update_records_actual_counts_and_clears_gradients(self):
        for arm in m.ARMS:
            session = self.session(arm)
            try:
                before = m.digest(m.state_record(session.model))
                loss = session.update()
                self.assertTrue(math.isfinite(loss) and loss > 0)
                self.assertEqual(session.completed_step, 1)
                self.assertEqual(session.measured_work["optimizer_steps"], 1)
                self.assertEqual(session.measured_work["forwards"], 1)
                self.assertEqual(session.measured_work["backwards"], 1)
                self.assertEqual(session.measured_work["core_calls"], 2)
                self.assertEqual(session.measured_work["rows"], self.config.batch_size)
                self.assertNotEqual(before, m.digest(m.state_record(session.model)))
                self.assertTrue(all(p.grad is None for p in session.model.parameters()))
                self.assertTrue(bool((session.model.embedding.weight[m.PAD] == 0).all()))
                self.assertTrue(all(state["step"] == 1 for state in session.optimizer_record()["states"].values()))
            finally:
                session.close()

    def test_checkpoint_resume_next_update_matches_uninterrupted_for_both_arms(self):
        for arm in m.ARMS:
            original, resumed = self.at_midpoint(arm), self.session(arm)
            try:
                saved = json.loads(m.blob(original.checkpoint()))
                resumed.restore_checkpoint(saved)
                self.assertEqual(original.optimizer_record(), resumed.optimizer_record())
                self.assertEqual(original.next_indices(), resumed.next_indices())
                original.update()
                resumed.update()
                self.assertEqual(m.state_record(original.model), m.state_record(resumed.model))
                self.assertEqual(original.optimizer_record(), resumed.optimizer_record())
                self.assertEqual(original.history, resumed.history)
                self.assertEqual(original.measured_work, resumed.measured_work)
                self.assertEqual((resumed.model.forward_calls, resumed.model.core_calls), (1, 2))
            finally:
                resumed.close()

    def test_midpoint_reload_reuses_owner_optimizer_and_enforces_fixed_budget(self):
        for arm in m.ARMS:
            session = self.session(arm)
            try:
                with self.assertRaises(ValueError):
                    session.checkpoint()
                for _ in range(self.config.mid_step):
                    session.update()
                identities = id(session.model), id(session.optimizer)
                calls = session.model.forward_calls, session.model.core_calls
                session.restore_checkpoint(json.loads(m.blob(session.checkpoint())))
                self.assertEqual(identities, (id(session.model), id(session.optimizer)))
                self.assertEqual(calls, (session.model.forward_calls, session.model.core_calls))
                while session.completed_step < self.config.steps:
                    session.update()
                with self.assertRaises(ValueError):
                    session.update()
                with self.assertRaises(ValueError):
                    session.checkpoint()
                self.assertEqual(session.measured_work["optimizer_steps"], self.config.steps)
                self.assertEqual(session.measured_work["core_calls"], 2 * self.config.steps)
            finally:
                session.close()
            with self.assertRaises(ValueError):
                session.update()

    def test_checkpoint_corruption_is_rejected_before_owner_mutation(self):
        session = self.at_midpoint()
        saved = session.checkpoint()
        name = next(iter(saved["optimizer"]["states"]))
        changes = [lambda x: x.update(schema="fold-c360-checkpoint-v1"),
                   lambda x: x.update(test_fixture=False), lambda x: x.update(arm="dense"),
                   lambda x: x["configuration"].update(width=4.0),
                   lambda x: x["identities"].update(data="different"),
                   lambda x: x.update(training_windows_sha256="0" * 64),
                   lambda x: x.update(completed_step=2),
                   lambda x: x.update(next_batch_window_ids=["wrong"] * 2),
                   lambda x: x["model"]["decoder.bias"]["values"].__setitem__(0, 123),
                   lambda x: x["optimizer"]["hyperparameters"].update(lr=1.0),
                   lambda x: x["optimizer"]["states"][name].update(step=2),
                   lambda x: x["optimizer"]["states"][name]["exp_avg_sq"]["values"].__setitem__(0, -1),
                   lambda x: x["history"]["target_counts"].__setitem__(0, 1000),
                   lambda x: x["history"]["losses"].__setitem__(0, float("nan")),
                   lambda x: x["measured_work"].update(core_calls=0),
                   lambda x: x["torch_rng"].update(shape=[1])]
        before_model, before_optimizer = m.state_record(session.model), session.optimizer_record()
        before_rng = torch.get_rng_state().clone()
        for index, change in enumerate(changes):
            bad = copy.deepcopy(saved)
            change(bad)
            with self.subTest(case=index), self.assertRaises(ValueError):
                session.restore_checkpoint(bad)
            self.assertEqual(m.state_record(session.model), before_model)
            self.assertEqual(session.optimizer_record(), before_optimizer)
            self.assertTrue(torch.equal(before_rng, torch.get_rng_state()))

    def test_model_json_reload_is_lossless_and_rejects_shape_finite_and_pad_changes(self):
        for arm in m.ARMS:
            source, target = self.model(arm), self.model(arm, 12)
            record = json.loads(m.blob(m.state_record(source)))
            m.restore_state(target, record)
            self.assertEqual(m.state_record(target), record)
            changes = [lambda x: x["decoder.bias"]["values"].__setitem__(0, float("nan")),
                       lambda x: x["decoder.bias"].update(shape=[1]),
                       lambda x: x["embedding.weight"]["values"].__setitem__(m.PAD * self.config.width, 1),
                       lambda x: x.pop("core.gate_logits")]
            for index, change in enumerate(changes):
                bad = copy.deepcopy(record)
                change(bad)
                with self.subTest(arm=arm, case=index), self.assertRaises(ValueError):
                    m.restore_state(target, bad)
                self.assertEqual(m.state_record(target), record)

    def test_optimizer_policy_and_foreign_ownership_fail_before_any_forward(self):
        for mutation in (lambda session: session.optimizer.param_groups[0].update(lr=0.5),
                         lambda session: session.optimizer.param_groups[0].update(params=list(self.model().parameters()))):
            session = self.session()
            try:
                mutation(session)
                with self.assertRaises(ValueError):
                    session.update()
                self.assertEqual((session.completed_step, session.model.forward_calls), (0, 0))
            finally:
                session.close()

    def test_training_rejects_gemm_mode_before_forward(self):
        session = self.session()
        try:
            session.model.core.set_execution_mode("gemm_native")
            session.model.eval()
            with self.assertRaisesRegex(ValueError, "materialized"):
                session.update()
            session.model.train()
            with self.assertRaisesRegex(ValueError, "materialized"):
                session.model(torch.tensor([[m.BOS, 12]]))
            self.assertEqual((session.completed_step, session.model.forward_calls, session.model.core_calls), (0, 0, 0))
        finally:
            session.close()

    def test_final_gemm_evaluation_preserves_parameters_labels_and_materialized_values(self):
        session = self.session()
        try:
            for _ in range(self.config.steps):
                session.update()
            model = session.model
            before = m.state_record(model)
            materialized = list(m.evaluate_windows(model, toy_windows()))
            model.core.set_execution_mode("gemm_native")
            deployed = list(m.evaluate_windows(model, toy_windows()))
            self.assertEqual(before, m.state_record(model))
            for left, right in zip(materialized, deployed, strict=True):
                torch.testing.assert_close(left[0], right[0], rtol=0, atol=c.GEMM_TOLERANCE)
                self.assertTrue(torch.equal(left[1], right[1]))
                self.assertEqual(left[2], right[2])
            self.assertEqual(session.measured_work["optimizer_steps"], self.config.steps)
        finally:
            session.close()

    def test_evaluation_exports_only_valid_ordered_targets_and_restores_training_mode(self):
        for arm in m.ARMS:
            model = self.model(arm)
            before = m.state_record(model)
            batches = list(m.evaluate_windows(model, toy_windows()))
            labels = torch.cat([entry[1] for entry in batches]).tolist()
            self.assertEqual(labels, [value for row in toy_windows() for value in row["targets"]])
            self.assertTrue(all(entry[0].shape[1] == c.VOCAB and not entry[0].requires_grad for entry in batches))
            self.assertEqual(before, m.state_record(model))
            self.assertTrue(model.training)
            partial = m.evaluate_windows(model, toy_windows())
            next(partial)
            self.assertFalse(model.training)
            partial.close()
            self.assertTrue(model.training)

    def test_resources_count_backbone_core_and_adam_scalar_storage(self):
        for arm in m.ARMS:
            session = self.session(arm)
            try:
                self.assertEqual(session.resources()["optimizer_state_logical_bytes"], 0)
                session.update()
                record = session.resources()
                count = c.parameter_count(arm, asdict(self.config))
                tensors = len(c.shape_registry(arm, asdict(self.config)))
                self.assertEqual(record["parameter_count"], count)
                self.assertEqual(record["parameter_tensor_count"], tensors)
                self.assertEqual(record["parameter_logical_bytes"], count * 8)
                self.assertEqual(record["optimizer_state_logical_bytes"], count * 16 + tensors * 4)
                self.assertEqual(record["optimizer_state_tensor_count"], tensors * 3)
                self.assertEqual(record["core_calls"], 2)
                self.assertGreaterEqual(record["training_seconds"], 0)
                self.assertIn("excludes construction/checkpoint IO/evaluation", record["timing_scope"])
            finally:
                session.close()

    def test_external_adam_wrapper_does_not_double_count_actual_updates(self):
        warm = self.session()
        warm.update()
        warm.close()
        original, observed = torch.optim.Adam.step, []
        def guarded(optimizer, *args, **kwargs):
            result = original(optimizer, *args, **kwargs)
            observed.append(1)
            return result
        with mock.patch.object(torch.optim.Adam, "step", new=guarded):
            session = self.session()
            try:
                for _ in range(self.config.mid_step):
                    session.update()
                session.restore_checkpoint(json.loads(m.blob(session.checkpoint())))
                session.update()
                expected = self.config.mid_step + 1
                self.assertEqual(session.measured_work["optimizer_steps"], expected)
                self.assertEqual(len(observed), expected)
                self.assertTrue(all(float(state["step"]) == expected for state in session.optimizer.state.values()))
            finally:
                session.close()

    def test_training_records_are_owned_and_cross_arm_checkpoint_is_rejected(self):
        rows = toy_windows()
        session = m.TrainingSession(11, rows, arm="shared", config=self.config)
        dense = m.TrainingSession(11, toy_windows(), arm="dense", config=self.config)
        try:
            binding = session.window_binding
            rows[0]["targets"][0] = 5
            self.assertEqual(m.digest(session.windows), binding)
            for _ in range(self.config.mid_step):
                session.update()
            with self.assertRaisesRegex(ValueError, "binding"):
                dense.restore_checkpoint(session.checkpoint())
            self.assertEqual(dense.completed_step, 0)
        finally:
            session.close()
            dense.close()
        rows = toy_windows()
        rows.append(copy.deepcopy(rows[0]))
        with self.assertRaisesRegex(ValueError, "unique"):
            m.TrainingSession(11, rows, arm="shared", config=self.config)


if __name__ == "__main__":
    unittest.main()
