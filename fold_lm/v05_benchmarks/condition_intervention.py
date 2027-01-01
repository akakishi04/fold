"""V5-B development ablations of the teacher-routed condition task."""
from __future__ import annotations

import torch

from fold_lm.v05.baselines import ActiveComputeDenseCore, ParameterMatchedSharedCore
from fold_lm.v05.condition_task import UPDATE, ConditionHoldUpdateModel, ConditionTaskConfig


class Model(ConditionHoldUpdateModel):
    """Hold state by identity (keep), reset before updating (clear), or do both.

    The operation labels still select the branch. Every UPDATE uses the learned
    event embedding and core. Depth and intervention introduce no checkpoint keys.
    """

    def __init__(self, core: str, depth: int) -> None:
        if type(core) is not str or core not in ("fold", "dense", "shared"):
            raise ValueError("core must be fold, dense or shared")
        with torch.device("cpu"):
            super().__init__(ConditionTaskConfig(operation_steps=depth))
            if core == "dense":
                self.core = ActiveComputeDenseCore(self.core.config)
            elif core == "shared":
                self.core = ParameterMatchedSharedCore(self.core.config)

    def _validate_inputs(
        self,
        initial_values: torch.Tensor,
        operations: torch.Tensor,
        candidates: torch.Tensor,
    ) -> None:
        if isinstance(initial_values, torch.Tensor) and initial_values.device.type != "cpu":
            raise ValueError("condition interventions require CPU inputs")
        super()._validate_inputs(initial_values, operations, candidates)

    def forward(
        self,
        initial_values: torch.Tensor,
        operations: torch.Tensor,
        candidates: torch.Tensor,
        variant: str = "original",
    ) -> torch.Tensor:
        if type(variant) is not str or variant not in ("original", "keep", "clear", "both"):
            raise ValueError("variant must be original, keep, clear or both")
        if variant == "original":
            return super().forward(initial_values, operations, candidates)

        self._validate_inputs(initial_values, operations, candidates)
        keep = variant in ("keep", "both")
        clear = variant in ("clear", "both")
        working = self.state_embedding(initial_values).unsqueeze(1)
        logits = [self._decode(working)]
        for step in range(self.config.operation_steps):
            context = self.event_embedding(candidates[:, step]).unsqueeze(1)
            hold_state = working if keep else self.core(
                working, context, route_index=self.config.hold_route
            )
            update_input = torch.zeros_like(working) if clear else working
            update_state = self.core(update_input, context, route_index=self.config.update_route)
            update_mask = (operations[:, step] == UPDATE).view(-1, 1, 1)
            working = torch.where(update_mask, update_state, hold_state)
            logits.append(self._decode(working))
        return torch.stack(logits, dim=1)
