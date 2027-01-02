"""V5-B revision of a tentative Latin table after individual observations.

A missing rectangle admits two orientations. A *fact* is a measured cell,
whereas a *confirmed* prediction can also follow from the Latin contract.
No rule used to propose the table can certify its own predictions.
"""
from __future__ import annotations

import numpy as np

from .selective_identity import _blocks


MODES = ("frozen", "point", "reset", "block")


def _index(value, n):
    if (isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer))
            or not 0 <= int(value) < n):
        raise ValueError("expected an integer symbol in range")
    return int(value)


def _readonly(array):
    return np.asarray(memoryview(array).toreadonly())


class Belief:
    """Own mutable state and expose read-only live views for evaluation.

    frozen logs observations without revising the proposal. point revises
    exactly the measured cell, even when this leaves a non-Latin prediction.
    reset and block resolve a whole rectangle from any one observation.
    On its first contradicted prediction reset also retracts all unresolved
    guesses. The -1 symbol represents missing evidence or an abstention.
    """
    __slots__ = ("_table", "_facts", "_confirmed", "_layout", "_policy")

    def __init__(self, observed, proposal, mode):
        if not isinstance(mode, str) or mode not in MODES:
            raise ValueError("unsupported revision policy")
        source, prediction = np.asarray(observed), np.asarray(proposal)
        blocks = _blocks(source)
        n = len(source)
        visible = source >= 0
        symbols = np.arange(n)
        if (prediction.shape != source.shape or prediction.dtype.kind not in "iu"
                or not np.array_equal(source[visible], prediction[visible])
                or not (np.sort(prediction, axis=1) == symbols).all()
                or not (np.sort(prediction.T, axis=1) == symbols).all()):
            raise ValueError("expected a complete Latin proposal matching visible cells")
        self._policy = np.uint8(MODES.index(mode))
        self._table = np.array(prediction, dtype=np.int64, order="C", copy=True)
        self._facts = np.array(source, dtype=np.int64, order="C", copy=True)
        self._confirmed = np.ascontiguousarray(visible)
        # Each row belongs to one hidden rectangle. All indices fit in
        # one byte at the supported sizes of 8, 16 and 32 symbols.
        self._layout = np.empty((n, 5), dtype=np.uint8)
        for (r, s), cols, labels in blocks:
            self._layout[r] = (s, *cols, *labels)
            self._layout[s] = (r, *cols, *labels)

    @property
    def mode(self):
        return MODES[self._policy]

    @property
    def table(self):
        return _readonly(self._table)

    @property
    def facts(self):
        return _readonly(self._facts)

    @property
    def confirmed(self):
        return _readonly(self._confirmed)

    def state_bytes(self):
        """Logical resident payload, excluding Python headers and scratch."""
        return int(self._table.nbytes + self._facts.nbytes + self._confirmed.nbytes
                   + self._layout.nbytes + self._policy.nbytes)

    def observe(self, row, col, value):
        """Record one fact. Return only changed predictions, in row-major order."""
        n = len(self._table)
        r, c, v = (_index(idx, n) for idx in (row, col, value))
        known = self._facts[r, c]
        if known != -1:
            if known != v:
                raise ValueError("conflicting observations")
            return np.empty((0, 2), dtype=np.int64)

        s, left, right, low, high = map(int, self._layout[r])
        if v not in (low, high):
            raise ValueError("observation violates the Latin contract")
        d, w = left+right-c, low+high-v
        cells = ((r, c, v), (r, d, w), (s, c, w), (s, d, v))
        # Validate the orientation even for controls that only store the point.
        if any(self._facts[i, j] not in (-1, label) for i, j, label in cells):
            raise ValueError("observation conflicts with an earlier rectangle fact")

        current = self._table[r, c]
        self._facts[r, c] = v
        if self.mode == "frozen":
            self._confirmed[r, c] = current == v
            return np.empty((0, 2), dtype=np.int64)

        changes = []
        for i, j, label in (cells[:1] if self.mode == "point" else cells):
            if self._table[i, j] != label:
                changes.append((i, j))
                self._table[i, j] = label
            self._confirmed[i, j] = True
        if self.mode == "reset" and current not in (-1, v):
            retract = ~self._confirmed
            changes.extend(zip(*np.nonzero(retract)))
            self._table[retract] = -1
        return np.asarray(sorted(changes), dtype=np.int64).reshape(-1, 2)
