"""V5-B local revision when new observations may violate Latin structure."""
from __future__ import annotations

import numpy as np

from .revision_table import Belief, _index, _readonly


MODES = ("point", "block", "two", "defer")


class ExceptionBelief:
    """Keep measurements separate from reversible guesses.

    Only the initial observations and proposal are subject to the Latin
    contract. Inside each originally hidden rectangle, block and two infer
    the opposite orientation given one or two distinct supporting facts,
    respectively, and no contradictory fact. point retains other guesses.
    defer abstains on unobserved cells in any rectangle with an exception.
    """
    __slots__ = ("_table", "_facts", "_layout", "_policy")

    def __init__(self, observed, proposal, mode):
        if not isinstance(mode, str) or mode not in MODES:
            raise ValueError("unsupported exception policy")
        start = Belief(observed, proposal, "point")
        self._policy = np.uint8(MODES.index(mode))
        self._facts = start.facts.copy()
        self._table = start.table.copy()
        n = len(self._table)
        # Row partner, two hidden columns, and the corresponding *original*
        # guesses. Every index and guess at the supported sizes fits in a byte.
        rows = np.arange(n)
        cols = np.nonzero(self._facts < 0)[1].reshape(n, 2)
        partners = np.nonzero(self._facts.T < 0)[1].reshape(n, 2)
        other = partners[cols[:, 0]].sum(axis=1) - rows
        self._layout = np.column_stack((other, cols, self._table[rows[:, None], cols])).astype(np.uint8)

    @property
    def mode(self):
        return MODES[self._policy]

    @property
    def facts(self):
        return _readonly(self._facts)

    @property
    def table(self):
        return _readonly(self._table)

    def state_bytes(self):
        """Persistent numeric payload only. Excludes temporary buffers and headers."""
        return int(self._table.nbytes + self._facts.nbytes + self._layout.nbytes + self._policy.nbytes)

    def observe(self, row, col, value):
        """Accept one observation and return changed coordinates in row-major order."""
        r, c, v = (_index(i, len(self._table)) for i in (row, col, value))
        prior = self._facts[r, c]
        if prior != -1:
            if prior != v:
                raise ValueError("conflicting observations")
            return np.empty((0, 2), dtype=np.int64)

        self._facts[r, c] = v
        cells = []
        for i in sorted((r, int(self._layout[r, 0]))):
            _, left, right, a, b = map(int, self._layout[i])
            cells.extend(((i, left, a, b), (i, right, b, a)))
        known = [(self._facts[i, j], base, flip) for i, j, base, flip in cells if self._facts[i, j] >= 0]
        defer = self.mode == "defer" and any(fact != base for fact, base, _ in known)
        swap = (self.mode in ("block", "two") and len(known) >= (2 if self.mode == "two" else 1)
                and all(fact == flip for fact, _, flip in known))

        changed = []
        for i, j, base, flip in cells:
            predicted = self._facts[i, j]
            if predicted < 0:
                predicted = -1 if defer else (flip if swap else base)
            if self._table[i, j] != predicted:
                self._table[i, j] = predicted
                changed.append((i, j))
        return np.asarray(changed, dtype=np.int64).reshape(-1, 2)
