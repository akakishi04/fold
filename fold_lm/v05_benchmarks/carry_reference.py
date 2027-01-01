"""Opt-in exact hidden reduction for bounded V5-B carry decisions.

Supply dict(carry_inputs.case(cell, i), edges=cell["edges"]) to bind a task
to its wiring. This returns the winning state and three marginal decisions,
without a log partition, probabilities, learned parameters or replay.
The reduction is exact in real arithmetic. Float64 ties use the reduced
mass's first maximum and a nonnegative signed vote for each bit.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import carry_exact, carry_operator


_REQUIRED = frozenset(("n", "depth", "edges", "incoming", "outer", "features", "permutations"))


def _indices(rows, size, count):
    """Keep bools and noninteger IDs out before any array coercion."""
    try:
        items = tuple(tuple(row) for row in rows)
    except TypeError as exc:
        raise ValueError("expected a sequence of index rows") from exc
    if (len(items) != count or any(len(row) != size for row in items)
            or any(isinstance(i, (bool, np.bool_)) or not isinstance(i, (int, np.integer))
                   for row in items for i in row)):
        raise ValueError("invalid integer indices")
    return items


@dataclass(frozen=True, slots=True, eq=False)
class _Plan:
    _operator: carry_operator.Plan
    _hidden: carry_exact._Plan

    @property
    def numeric_bytes(self) -> int:
        """Persistent arrays only, including the shared operator's path indices."""
        return self._operator.numeric_bytes + self._hidden.numeric_bytes

    def decide(self, case: dict) -> list[int]:
        """Validate a complete input, then use only the exact pair operator."""
        if not isinstance(case, dict) or not _REQUIRED.issubset(case):
            raise ValueError("a complete case with explicit edges is required")
        n, depth = case["n"], case["depth"]
        if (type(n) is not int or n != self._operator.n or type(depth) is not int
                or depth not in (1, 2, 4, 8, 16)):
            raise ValueError("unsupported size or depth")
        layout = self._operator.layout
        if _indices(case["edges"], 2, len(layout)) != layout:
            raise ValueError("case edges differ from compiled wiring")
        order = _indices(case["permutations"], 3, depth-1)
        rows = np.asarray(case["features"])
        if rows.shape != (depth, self._operator.width) or rows.dtype.kind not in "iuf":
            raise ValueError("features must match the declared chain")
        return self._operator.decide(dict(case, permutations=order), exact=self._hidden)


def compile_plan(n, edges):
    """Compile a C367 wiring with only direct input-to-output contacts."""
    operator = carry_operator.compile_plan(n, edges)
    return _Plan(operator, carry_exact.compile_plan(n, operator.layout))
