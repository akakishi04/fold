"""C364 neural-owner checks on invented fixtures, with no registered data."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import unittest
from unittest import mock

import torch

from fold_lm.v05 import local_operator_consolidation as m


class C364LocalOperatorModelTests(unittest.TestCase):
    def owner(self, arm="tied", seed=1729, role="TRAINED"):
        return m.BoundaryOperator(seed, arm, next(iter(m.MOTIFS)), role,
                                  configuration={"fixture": True})

    def features(self, count=4):
        # These are software fixtures, independent of every scientific split.
        return torch.linspace(-0.45, 0.65, count * m.FEATURE_DIM,
                              dtype=torch.float64).reshape(count, m.FEATURE_DIM)

    @staticmethod
    def digest(record):
        return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":"),
                                          allow_nan=False).encode("utf-8")).hexdigest()

    def test_exact_equal_counts_and_distinct_widths_and_weight_sharing(self):
        for arm, width in (("tied", 82), ("dedicated", 41)):
            with self.subTest(arm=arm):
                owner = self.owner(arm)
                m.validate_model(owner)
                self.assertEqual(owner.width, width)
                self.assertEqual(m.parameter_count(arm), 10423)
                self.assertEqual(sum(parameter.numel() for parameter in owner.parameters()), 10423)
                self.assertEqual({name: list(value.shape) for name, value in owner.named_parameters()},
                                 m.shape_registry(arm))
                calls = []
                stages = [owner.recurrent] if arm == "tied" else list(owner.stages)
                hooks = [stage.register_forward_hook(
                    lambda module, inputs, output: calls.append(id(module))) for stage in stages]
                try:
                    owner(self.features())
                finally:
                    for hook in hooks:
                        hook.remove()
                self.assertEqual(len(calls), 5)
                self.assertEqual(len(set(calls)), 1 if arm == "tied" else 5)
                # A zero hidden transformation preserves the SiLU input via
                # the residual path. Constant unit transformations then add
                # exactly five increments of 0.2 * SiLU(1), independently of
                # their shared or distinct storage.
                with torch.no_grad():
                    owner.input.weight.zero_()
                    owner.input.bias.fill_(-1.0)
                    for stage in stages:
                        stage.weight.zero_()
                        stage.bias.zero_()
                    owner.head.weight.zero_()
                    owner.head.bias.zero_()
                    owner.head.weight[8, 0] = 1.0
                fixture = self.features()
                incoming_scale = torch.logsumexp(fixture[:, m.INCOMING_SLICE], dim=1)
                expected = -1.0 / (1.0 + math.e)
                actual = torch.logsumexp(owner(fixture), dim=1) - incoming_scale - m.SCALE_BASELINE
                torch.testing.assert_close(actual, torch.full_like(actual, expected), rtol=0, atol=2e-15)
                with torch.no_grad():
                    for stage in stages:
                        stage.bias.fill_(1.0)
                expected += 1.0 / (1.0 + math.exp(-1.0))
                actual = torch.logsumexp(owner(fixture), dim=1) - incoming_scale - m.SCALE_BASELINE
                torch.testing.assert_close(actual, torch.full_like(actual, expected), rtol=0, atol=2e-15)

    def test_output_is_finite_complete_positive_and_has_a_normalized_shape(self):
        for arm in m.ARMS:
            with self.subTest(arm=arm):
                features = self.features()
                original = features.clone()
                output = self.owner(arm)(features)
                self.assertEqual(tuple(output.shape), (4, 8))
                self.assertEqual(output.dtype, torch.float64)
                self.assertEqual(output.device.type, "cpu")
                self.assertTrue(bool(torch.isfinite(output).all()))
                log_q = output - torch.logsumexp(output, dim=1, keepdim=True)
                self.assertTrue(bool((torch.exp(log_q) > 0).all()))
                torch.testing.assert_close(torch.exp(log_q).sum(1),
                                           torch.ones(4, dtype=torch.float64), rtol=0, atol=2e-15)
                torch.testing.assert_close(features, original, rtol=0, atol=0)

    def test_zero_readout_has_the_analytic_unit_factor_normalization(self):
        for arm in m.ARMS:
            with self.subTest(arm=arm):
                owner = self.owner(arm)
                with torch.no_grad():
                    owner.head.weight.zero_()
                    owner.head.bias.zero_()
                features = torch.zeros((2, m.FEATURE_DIM), dtype=torch.float64)
                output = owner(features)
                torch.testing.assert_close(output, torch.full((2, 8), 8 * math.log(2.),
                                                               dtype=torch.float64), rtol=0, atol=1e-15)
                features[:, m.INCOMING_SLICE] -= math.log(8.)
                normalized_incoming = owner(features)
                torch.testing.assert_close(normalized_incoming,
                                           torch.full((2, 8), 5 * math.log(2.), dtype=torch.float64),
                                           rtol=0, atol=1e-15)
                torch.testing.assert_close(torch.logsumexp(normalized_incoming, 1),
                                           torch.full((2,), 8 * math.log(2.), dtype=torch.float64),
                                           rtol=0, atol=1e-15)

    def test_incoming_constant_shifts_are_retained_without_changing_probabilities(self):
        shifts = torch.tensor([-500., -.25, .75, 500.], dtype=torch.float64)[:, None]
        for arm in m.ARMS:
            with self.subTest(arm=arm):
                owner = self.owner(arm)
                original = self.features()
                changed = original.clone()
                changed[:, m.INCOMING_SLICE] += shifts
                before, after = owner(original), owner(changed)
                torch.testing.assert_close(after, before + shifts, rtol=0, atol=2e-13)
                torch.testing.assert_close(torch.softmax(before, 1), torch.softmax(after, 1),
                                           rtol=0, atol=2e-14)

    def test_all_parameters_and_input_fields_receive_real_finite_gradients(self):
        for arm in m.ARMS:
            with self.subTest(arm=arm):
                owner = self.owner(arm)
                features = self.features().requires_grad_(True)
                target = torch.linspace(-.7, .4, 32, dtype=torch.float64).reshape(4, 8)
                (owner(features) - target).square().mean().backward()
                for name, parameter in owner.named_parameters():
                    with self.subTest(parameter=name):
                        self.assertIsNotNone(parameter.grad)
                        self.assertTrue(bool(torch.isfinite(parameter.grad).all()))
                        self.assertTrue(bool((parameter.grad != 0).all()))
                self.assertTrue(bool(torch.isfinite(features.grad).all()))
                self.assertTrue(bool((features.grad != 0).all()))

    def test_forward_rejects_wrong_shape_dtype_device_and_nonfinite_features(self):
        owner = self.owner()
        good = self.features()
        cases = [good.float(), good.int(), good[0], good[:, :-1], good[:, :, None],
                 good[:0], good.tolist(), torch.empty((2, 34), device="meta", dtype=torch.float64)]
        for value in (math.nan, math.inf, -math.inf):
            changed = good.clone()
            changed[0, 0] = value
            cases.append(changed)
        for index, value in enumerate(cases):
            with self.subTest(case=index), self.assertRaises(ValueError):
                owner(value)

    def test_owner_identity_and_configuration_are_strict(self):
        motif = next(iter(m.MOTIFS))
        cases = [(True, "tied", motif, "TRAINED", None),
                 (-1, "tied", motif, "TRAINED", None),
                 (2**63, "tied", motif, "TRAINED", None),
                 (11, "B", motif, "TRAINED", None),
                 (11, "tied", "unknown", "TRAINED", None),
                 (11, "tied", motif, "FIT", None),
                 (11, "tied", motif, "TRAINED", {}),
                 (11, "tied", motif, "TRAINED", {"fixture": 1}),
                 (11, "tied", motif, "TRAINED", {"fixture": True, "width": 2})]
        for arguments in cases:
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                m.BoundaryOperator(*arguments)
        native = m.BoundaryOperator(11, "tied", motif)
        self.assertEqual(native.configuration, {"fixture": False})
        for function in (m.parameter_count, m.shape_registry):
            with self.assertRaises(ValueError):
                function("unknown")

    def test_constructor_preserves_cpu_rng_default_dtype_and_does_not_touch_cuda(self):
        before = torch.random.get_rng_state().clone()
        default_dtype = torch.get_default_dtype()
        with mock.patch.object(torch, "manual_seed", side_effect=AssertionError("global seed")), \
                mock.patch.object(torch.cuda, "manual_seed_all", side_effect=AssertionError("CUDA seed")), \
                mock.patch.object(torch.cuda, "get_rng_state", side_effect=AssertionError("CUDA state")), \
                mock.patch.object(torch.cuda, "get_rng_state_all", side_effect=AssertionError("CUDA state")), \
                mock.patch.object(torch.cuda, "_lazy_init", side_effect=AssertionError("CUDA init")):
            for arm in m.ARMS:
                owner = self.owner(arm)
                self.assertTrue(all(parameter.dtype == torch.float64 and parameter.device.type == "cpu"
                                    for parameter in owner.parameters()))
        self.assertTrue(torch.equal(before, torch.random.get_rng_state()))
        self.assertEqual(torch.get_default_dtype(), default_dtype)

    def test_constructor_restores_cpu_rng_when_layer_initialization_raises(self):
        before = torch.random.get_rng_state().clone()
        with mock.patch.object(m.nn, "Linear", side_effect=RuntimeError("invented init failure")):
            with self.assertRaisesRegex(RuntimeError, "invented init failure"):
                self.owner()
        self.assertTrue(torch.equal(before, torch.random.get_rng_state()))

    def test_same_seed_repeats_state_without_shared_storage_and_other_seed_changes_it(self):
        for arm in m.ARMS:
            with self.subTest(arm=arm):
                left, right, other = self.owner(arm), self.owner(arm), self.owner(arm, seed=1730)
                self.assertEqual(self.digest(m.state_record(left)), self.digest(m.state_record(right)))
                self.assertNotEqual(self.digest(m.state_record(left)), self.digest(m.state_record(other)))
                self.assertFalse({p.data_ptr() for p in left.parameters()}
                                 & {p.data_ptr() for p in right.parameters()})

    def test_explicit_json_state_roundtrip_preserves_hash_and_output(self):
        for arm in m.ARMS:
            with self.subTest(arm=arm):
                source = self.owner(arm)
                record = json.loads(json.dumps(m.state_record(source), allow_nan=False))
                replay = self.owner(arm, seed=1731, role="REPLAY")
                before = torch.random.get_rng_state().clone()
                self.assertIs(m.load_state(replay, record), replay)
                self.assertTrue(torch.equal(before, torch.random.get_rng_state()))
                self.assertEqual(self.digest(record), self.digest(m.state_record(replay)))
                torch.testing.assert_close(source(self.features()), replay(self.features()), rtol=0, atol=0)
                self.assertEqual(replay.role, "REPLAY")

    def test_bad_saved_records_are_rejected_atomically(self):
        owner = self.owner()
        original = m.state_record(owner)
        name = next(iter(original))
        mutations = [lambda value: value.pop(name),
                     lambda value: value.update(extra=value[name]),
                     lambda value: value[name].update(extra=True),
                     lambda value: value[name].update(dtype="float32"),
                     lambda value: value[name].update(shape=[True]),
                     lambda value: value[name].update(shape=[1]),
                     lambda value: value[name]["values"].pop(),
                     lambda value: value[name]["values"].__setitem__(0, float("nan")),
                     lambda value: value[name]["values"].__setitem__(0, float("inf")),
                     lambda value: value[name]["values"].__setitem__(0, True),
                     lambda value: value[name]["values"].__setitem__(0, "0.0")]
        for index, mutate in enumerate(mutations):
            changed = copy.deepcopy(original)
            changed[list(changed)[-1]]["values"][0] += 1.0
            mutate(changed)
            with self.subTest(case=index), self.assertRaises(ValueError):
                m.load_state(owner, changed)
            self.assertEqual(m.state_record(owner), original)
        # Even if decoding has already accepted an altered early tensor, a
        # later malformed tensor must leave every parameter untouched.
        late_failure = copy.deepcopy(original)
        late_failure[name]["values"][0] += 1.0
        late_failure[list(late_failure)[-1]]["dtype"] = "float32"
        with self.assertRaises(ValueError):
            m.load_state(owner, late_failure)
        self.assertEqual(m.state_record(owner), original)
        with self.assertRaises(ValueError):
            m.load_state(self.owner("dedicated"), original)


if __name__ == "__main__":
    unittest.main()
