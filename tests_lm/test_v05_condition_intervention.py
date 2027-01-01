from __future__ import annotations

import unittest

import torch

from fold_lm.v05.baselines import ActiveComputeDenseCore, ParameterMatchedSharedCore
from fold_lm.v05.condition_task import HOLD, UPDATE, ConditionHoldUpdateModel, ConditionTaskConfig
from fold_lm.v05.modules import HighPrecisionFixedRoutingCore
from fold_lm.v05_benchmarks.condition_intervention import Model


CORES = {
    "fold": HighPrecisionFixedRoutingCore,
    "dense": ActiveComputeDenseCore,
    "shared": ParameterMatchedSharedCore,
}
VARIANTS = ("original", "keep", "clear", "both")


class ConditionInterventionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(1)

    def setUp(self):
        self.addCleanup(torch.set_rng_state, torch.get_rng_state())
        torch.manual_seed(29)
        self.initial = torch.tensor([0, 1])
        self.operations = torch.tensor([[HOLD, UPDATE, HOLD], [UPDATE, UPDATE, HOLD]])
        self.candidates = torch.tensor([[2, 4, 5], [3, 4, 5]])
        self.inputs = (self.initial, self.operations, self.candidates)

    def test_original_matches_existing_model_and_all_variants_load_at_another_depth(self):
        for name, core_class in CORES.items():
            with self.subTest(core=name):
                model = Model(name, 3)
                self.assertIsInstance(model.core, core_class)
                reference = ConditionHoldUpdateModel(ConditionTaskConfig())
                if name != "fold":
                    reference.core = core_class(reference.core.config)
                reference.load_state_dict(model.state_dict(), strict=True)
                self.assertTrue(torch.equal(reference(*self.inputs), model(*self.inputs)))
                short = Model(name, 2)
                short.load_state_dict(model.state_dict(), strict=True)
                for variant in VARIANTS:
                    full = model(*self.inputs, variant=variant)
                    prefix = short(self.initial, self.operations[:, :2], self.candidates[:, :2], variant)
                    self.assertEqual(full.shape, (2, 4, 8))
                    self.assertTrue(torch.equal(full[:, :3], prefix))

    def test_identity_preserves_state_and_clear_removes_update_history(self):
        for name in CORES:
            model = Model(name, 3)
            original = model(*self.inputs)
            for variant in ("keep", "clear", "both"):
                with self.subTest(core=name, variant=variant):
                    logits = model(*self.inputs, variant)
                    if variant in ("keep", "both"):
                        self.assertTrue(torch.equal(logits[0, 0], logits[0, 1]))
                        self.assertTrue(torch.equal(logits[:, 2], logits[:, 3]))
                        distractors = self.candidates.masked_fill(self.operations == HOLD, 7)
                        changed = model(self.initial, self.operations, distractors, variant)
                        self.assertTrue(torch.equal(logits, changed))
                    else:
                        self.assertTrue(torch.equal(logits[0, 1], original[0, 1]))
                    if variant in ("clear", "both"):
                        # Change only the history before the common UPDATE. Keep
                        # row positions fixed to avoid CPU vector rounding effects.
                        swapped = model(*(x.flip(0) for x in self.inputs), variant=variant)
                        self.assertFalse(torch.equal(logits[:, 0], swapped[:, 0]))
                        self.assertTrue(torch.equal(logits[:, 2:], swapped[:, 2:]))
                    else:
                        self.assertTrue(torch.equal(logits[1, :3], original[1, :3]))

    def test_exact_routes_full_batch_and_zeroed_update_argument(self):
        model = Model("fold", 3)
        calls = []

        def record(module, args, kwargs):
            calls.append((kwargs["route_index"], args[0], args[1]))

        hook = model.core.register_forward_pre_hook(record, with_kwargs=True)
        self.addCleanup(hook.remove)
        for variant in VARIANTS:
            calls.clear()
            model(*self.inputs, variant)
            routes = [UPDATE] if variant in ("keep", "both") else [HOLD, UPDATE]
            self.assertEqual([call[0] for call in calls], routes * 3)
            for i, (route, state, context) in enumerate(calls):
                self.assertEqual(state.shape, (2, 1, 16))
                expected = model.event_embedding(self.candidates[:, i // len(routes)])
                self.assertTrue(torch.equal(context[:, 0], expected))
                zero = route == UPDATE and variant in ("clear", "both")
                self.assertEqual(torch.count_nonzero(state).item() == 0, zero)

    def test_gradients_reach_the_update_and_stop_at_reset(self):
        for name in CORES:
            model = Model(name, 3)
            for variant in VARIANTS:
                with self.subTest(core=name, variant=variant):
                    model.zero_grad(set_to_none=True)
                    logits = model(*self.inputs, variant)
                    logits[:, -1, 0].sum().backward()
                    for parameter in (model.core.gate_logits, model.decoder.weight,
                                      model.event_embedding.weight):
                        self.assertTrue(torch.isfinite(parameter.grad).all())
                        self.assertGreater(parameter.grad.abs().sum().item(), 0)
                    events = model.event_embedding.weight.grad
                    self.assertGreater(events[4].abs().sum().item(), 0)
                    if variant in ("keep", "both"):
                        self.assertEqual(events[5].abs().sum().item(), 0)
                    initial = model.state_embedding.weight.grad
                    self.assertEqual(initial.abs().sum().item() == 0, variant in ("clear", "both"))

    def test_invalid_options_and_inputs_fail_before_routing(self):
        for core, depth in (("other", 3), (None, 3), ("fold", 0), ("fold", True)):
            with self.assertRaises(ValueError):
                Model(core, depth)
        model = Model("fold", 3)
        for invalid in (False, "reset", None):
            with self.assertRaises(ValueError):
                model(*self.inputs, variant=invalid)
        for variant in VARIANTS:
            with self.assertRaises(TypeError):
                model(self.initial.float(), self.operations, self.candidates, variant)
            with self.assertRaisesRegex(ValueError, "CPU"):
                model(*(x.to("meta") for x in self.inputs), variant=variant)
            with self.assertRaises(ValueError):
                model(self.initial, self.operations[:, :2], self.candidates, variant)
            with self.assertRaises(ValueError):
                model(self.initial, self.operations + 1, self.candidates, variant)
            with self.assertRaises(ValueError):
                model(self.initial, self.operations, self.candidates + 8, variant)
