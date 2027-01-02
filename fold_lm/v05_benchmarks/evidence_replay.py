"""Full-history reference using only observed transitions, with no locality prior.

Each prefix stops before its first unobserved lookup. No requests are sent.
The caller may stop at any time and retain the completed prefix of each row.
"""
from __future__ import annotations

from collections import Counter

import numpy as np

from .revision_replay import _copy, _view
from .revision_table import _index


class EvidenceReplay:
    """Each command runs once, when all of its inputs have been observed."""
    __slots__ = ("_facts", "_history", "_dest", "_value", "_cursor", "_blocked")

    def __init__(self, observed, commands):
        observed = np.asarray(observed)
        if observed.ndim != 2 or len(observed) not in (8, 16, 32) or observed.shape[1] != len(observed):
            raise ValueError("unsupported table shape")
        if not isinstance(commands, (list, tuple)) or len(commands) != 3:
            raise ValueError("expected starts, destinations and commands")
        n = len(observed)
        self._facts = _copy(observed, -1, n)
        start = _copy(commands[0], 0, n)
        self._dest = _copy(commands[1], 0, 2)
        self._value = _copy(commands[2], -1, n)
        if (self._dest.ndim != 2 or self._value.shape != self._dest.shape
                or start.shape != (len(self._dest), 2) or len(start) > 8192 or self._dest.shape[1] > 64):
            raise ValueError("invalid or oversized command stream")
        b, t = self._dest.shape
        self._history = np.full((b, t+1, 2), -1, dtype=np.int64)
        self._history[:, 0] = start
        self._cursor = np.zeros(b, dtype=np.uint8)
        self._blocked = np.full(b, -1, dtype=np.int16)
        for i in range(b):
            self._resume(i)

    def _resume(self, i):
        history = self._history[i]
        t = int(self._cursor[i])
        self._blocked[i] = -1
        while t < self._dest.shape[1]:
            d = int(self._dest[i, t])
            v = self._value[i, t]
            if v < 0:
                x, y = history[t, d], history[t, 1-d]
                v = self._facts[x, y]
                if v < 0:
                    self._blocked[i] = len(self._facts)*x+y
                    break
            history[t+1, d] = v
            history[t+1, 1-d] = history[t, 1-d]
            t += 1
        self._cursor[i] = t

    @property
    def facts(self):
        return _view(self._facts)

    @property
    def history(self):
        return _view(self._history)

    def state_bytes(self):
        return sum(x.nbytes for x in (self._facts, self._history, self._dest, self._value,
                                      self._cursor, self._blocked))

    def requests(self):
        return dict(Counter(divmod(k, len(self._facts)) for k in self._blocked.tolist() if k >= 0))

    def suggest(self):
        hits = self.requests()
        return min(hits, key=lambda p: (-hits[p], p), default=None)

    def accept(self, row, col, value):
        n = len(self._facts)
        i, j, v = (_index(x, n) for x in (row, col, value))
        if (i, j) != self.suggest():
            raise ValueError("unexpected or stale observation")
        self._facts[i, j] = v
        for r in np.flatnonzero(self._blocked == i*n+j):
            self._resume(r)
