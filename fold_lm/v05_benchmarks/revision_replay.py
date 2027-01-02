"""Exact replay of a fixed batch of already-issued two-slot commands.

This is a bounded development cache, not an incremental language session.
The local path scans a saved access log and refreshes changed reads as it goes.
"""
from __future__ import annotations

import numpy as np


def _copy(a, low, high):
    a = np.asarray(a)
    if a.dtype.kind != "i" or not a.size or np.any(a < low) or np.any(a >= high):
        raise ValueError("invalid integer inputs")
    return a.astype(np.int64, order="C", copy=True)


def _view(a):
    return np.asarray(memoryview(a).toreadonly())


class Replay:
    """Bounded register trajectories. Optional flat cell addresses per lookup."""
    __slots__ = ("_table", "_history", "_dest", "_value", "_keys")

    def __init__(self, table, initial, dest, value, local=False):
        n = len(table)
        if type(local) is not bool or n not in (8, 16, 32) or np.shape(table) != (n, n):
            raise ValueError("expected a supported table and boolean replay mode")
        self._table = _copy(table, -1, n)
        starts = _copy(initial, 0, n)
        self._dest = _copy(np.asarray(dest).T, 0, 2)
        self._value = _copy(np.asarray(value).T, -1, n)
        if (self._dest.ndim != 2 or self._dest.shape != self._value.shape
                or starts.shape != (self._dest.shape[1], 2) or self._dest.shape[0] > 64
                or len(starts) > 8192):
            raise ValueError("invalid or oversized command stream")
        t, b = self._dest.shape
        self._history = np.empty((t+1, b, 2), dtype=np.int64)
        self._history[0] = starts
        self._keys = np.empty((t, b), dtype=np.int16) if local else None
        self._full()

    @property
    def history(self):
        return _view(self._history.transpose(1, 0, 2))

    def arrays(self):
        return tuple(_view(a) for a in (self._table, self._history, self._dest, self._value,
                                         self._keys) if a is not None)

    def _keys_at(self, step, rows):
        state = self._history[step]
        d = self._dest[step, rows]
        x, y = state[rows, d], state[rows, 1-d]
        return np.where((x < 0) | (y < 0), -1, x*len(self._table)+y)

    def _full(self):
        reads = 0
        flat = np.append(self._table.ravel(), -1)
        for step, values in enumerate(self._value):
            after = self._history[step+1]
            after[:] = self._history[step]
            rows = np.flatnonzero(values < 0)
            keys = self._keys_at(step, rows)
            if self._keys is not None:
                self._keys[step].fill(-1)
                self._keys[step, rows] = keys
            update = values.copy()
            update[rows] = flat[keys]
            after[np.arange(len(values)), self._dest[step]] = update
            reads += len(rows)
        return reads

    def replace(self, table):
        """Refresh the cache. Return evaluated lookup count and scanned log length."""
        if np.shape(table) != self._table.shape:
            raise ValueError("different table shape")
        updated = _copy(table, -1, len(self._table))
        changed = (updated != self._table).ravel()
        self._table = updated
        if self._keys is None:
            return self._full(), 0
        if not changed.any():
            return 0, 0
        # Sentinel -1 denotes SET or unknown. Neither has a direct dependency.
        direct = np.append(changed, False)[self._keys]
        flat = np.append(updated.ravel(), -1)
        reads = 0
        dirty = np.zeros(self._history.shape[1], dtype=bool)
        for step, hit in enumerate(direct):
            # Outputs of both kinds of commands copy the non-destination.
            # Propagate changed inputs even through SET, without a table read.
            touched = np.flatnonzero(hit | dirty)
            if not touched.size:
                continue
            rows = touched[self._value[step, touched] < 0]
            after = self._history[step+1]
            before = after[touched]
            d = 1-self._dest[step, touched]
            after[touched, d] = self._history[step, touched, d]
            if rows.size:
                keys = self._keys_at(step, rows)
                self._keys[step, rows] = keys
                after[rows, self._dest[step, rows]] = flat[keys]
                reads += len(rows)
            dirty[touched] = (before != after[touched]).any(axis=1)
        return reads, int(direct.size)
