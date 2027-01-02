"""Bounded, opt-in requests for full histories after one supplied counterexample.

The caller owns the observation budget and acquisition. The policy never reads
an answer source. Unrelated predictions remain provisional. A missing value is
-1, even when a later overwrite will make the final pair complete.
"""
from __future__ import annotations

from collections import Counter

import numpy as np

from .exception_revision import ExceptionBelief
from .revision_replay import Replay
from .revision_table import _index


def first_reads(cache):
    """Count the first unresolved read of each incomplete trajectory."""
    table, _, dest, value = cache.arrays()[:4]
    history = cache.history
    missing = (history < 0).any(axis=2)
    rows = np.flatnonzero(missing.any(axis=1))
    if not rows.size:
        return {}
    steps = missing[rows].argmax(axis=1)-1
    if (steps < 0).any() or (value[steps, rows] != -1).any():
        raise ValueError("first gap must be a lookup")
    d = dest[steps, rows]
    x = history[rows, steps, d]
    y = history[rows, steps, 1-d]
    if (x < 0).any() or (y < 0).any() or (table[x, y] != -1).any():
        raise ValueError("invalid prefix")
    return dict(Counter(zip(x.tolist(), y.tolist())))


class RevisionQuery:
    """Recompute short histories and ask for the most frequent first gap.

    One changed value inside an initially hidden rectangle is provided.
    Other cells in this rectangle may independently disagree with the prior.
    Completeness guarantees correctness only if the remaining table is valid.
    """
    __slots__ = ("_state", "_cache")

    def __init__(self, observed, proposal, commands, first):
        self._state = ExceptionBelief(observed, proposal, "defer")
        self._cache = Replay(self._state.table, *commands)
        changed = self._state.observe(*first)
        if len(changed) != 4:
            raise ValueError("expected a new counterexample in a hidden rectangle")
        self._cache.replace(self._state.table)

    @property
    def history(self):
        return self._cache.history

    @property
    def facts(self):
        return self._state.facts

    def state_bytes(self):
        return self._state.state_bytes()+sum(x.nbytes for x in self._cache.arrays())

    def requests(self):
        """Return candidate addresses and the number of first gaps at each."""
        return first_reads(self._cache)

    def suggest(self):
        hits = self.requests()
        return min(hits, key=lambda p: (-hits[p], p), default=None)

    def accept(self, row, col, value):
        """Require the current suggestion and return replayed lookup count."""
        n = len(self._state.table)
        cell = _index(row, n), _index(col, n)
        if cell != self.suggest():
            raise ValueError("unexpected or stale observation")
        self._state.observe(*cell, value)
        return self._cache.replace(self._state.table)[0]
