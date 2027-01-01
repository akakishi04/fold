"""Opt-in developer reference for four decisions on C367 three-port chains.

Use the full trajectory reference to request probabilities, log Z or states.
This API accepts only an already available, validated sequence of local factors.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Sequence

import numpy as np
from numpy.typing import ArrayLike

from . import backward_decision as solver
from . import c367_scale_kernels as kernels
from .prefix_direction import FIXED


@dataclass(frozen=True, slots=True)
class DecisionResult:
    action: int
    bits: tuple[int, int, int]
    direction: Literal["forward", "backward"]
    stages: int
    numerical_fallback: bool
    omitted_stages: int


class PositiveDecisionReference:
    """Compile a single wiring once. No state or input is carried between queries."""

    __slots__ = ("_plan",)

    def __init__(self, n: int, edges: Sequence[tuple[int, int]]):
        if type(n) is not int or n not in (8, 12, 16, 24):
            raise ValueError("use a measured C367 size")
        self._plan = kernels.compile_plan("cutset", n, edges)

    @property
    def plan_numeric_bytes(self) -> int:
        """Persistent numeric arrays only, excluding Python objects and temporary work."""
        return self._plan.numeric_bytes

    def decide(self, local: ArrayLike, incoming: ArrayLike, permutations: Sequence[Sequence[int]],
               exterior: ArrayLike, *, mode: Literal["forward", "backward", "fixed"] = "forward"
               ) -> DecisionResult:
        """Return the winning state and each marginal bit with execution accounting.

        The default computes all stages. 'fixed' selects backward at depth >=4
        with nonconstant exterior, the simple control from the paired study.
        The stopping rule checks all four decisions for every input column.
        A near tie at the first stage incurs a separate full C371 traversal.
        """
        if not isinstance(mode, str) or mode not in ("fixed", "forward", "backward"):
            raise ValueError("expected forward, backward or fixed")
        rows = np.asarray(local)
        if rows.ndim != 2 or rows.dtype.kind not in "iuf" or len(rows) not in (2, 4, 8, 16):
            raise ValueError("expected real rows at depth 2, 4, 8 or 16")
        depth = len(rows)
        try:
            orders = tuple(tuple(p) for p in permutations)
        except TypeError as exc:
            raise ValueError("expected port permutations") from exc
        case = dict(depth=depth, n=self._plan.n, features=rows.astype(np.float64, copy=False),
                    incoming=kernels._vector(incoming, 8), permutations=orders,
                    outer=kernels._vector(exterior, 8))
        reverse = FIXED.reverse(case) if mode == "fixed" else mode == "backward"
        result = (solver.backward if reverse else solver.forward)(case, self._plan)
        action, bits = result["decision"]
        return DecisionResult(action, bits, "backward" if reverse else "forward",
                              result["steps"], result["fallback"], max(0, depth-result["steps"]))
