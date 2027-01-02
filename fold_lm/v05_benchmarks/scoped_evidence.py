"""V5-B bounded reuse of direct observations within one fixed scope."""
from __future__ import annotations

import numpy as np

from .evidence_replay import EvidenceReplay
from .revision_replay import _copy


def _key(name):
    if not isinstance(name, str) or not 1 <= len(name) <= 64:
        raise ValueError("expected a nonempty scope or revision of at most 64 UTF-8 bytes")
    data = name.encode("utf-8")
    if len(data) > 64:
        raise ValueError("scope or revision exceeds 64 UTF-8 bytes")
    return data


class ScopedEvidence:
    """Restart the command replay from measured cells for the requested revision.

    The caller gives each immutable world in a scope a distinct revision.
    The active replay owns its facts. At capacity two, the only other retained
    revision is the previous distinct one, and only its facts survive a switch.
    """
    __slots__ = ("_observed", "_scope", "_capacity", "_revision", "_replay", "_previous")

    def __init__(self, observed, scope, capacity=2):
        self._scope = _key(scope)
        if (isinstance(capacity, (bool, np.bool_)) or not isinstance(capacity, (int, np.integer))
                or capacity not in (1, 2)):
            raise ValueError("expected capacity one or two")
        self._capacity = np.uint8(capacity)
        table = np.asarray(observed)
        if table.shape not in ((8, 8), (16, 16), (32, 32)):
            raise ValueError("unsupported table shape")
        self._observed = _copy(table, -1, len(table))
        self._observed.setflags(write=False)
        self._revision = self._replay = self._previous = None

    def start(self, revision, commands):
        """Open a new batch. Only a successful start changes retention order."""
        key = _key(revision)
        if key == self._revision:
            facts = self._replay.facts
        elif self._previous is not None and key == self._previous[0]:
            facts = self._previous[1]
        else:
            facts = self._observed
        # EvidenceReplay copies its inputs. Validate before dropping any cache entry.
        replay = EvidenceReplay(facts, commands)
        if self._capacity == 2 and self._replay is not None and key != self._revision:
            self._previous = (self._revision, self._replay.facts)
        self._revision, self._replay = key, replay

    def _active(self):
        if self._replay is None:
            raise ValueError("no active batch")
        return self._replay

    @property
    def facts(self):
        return self._active().facts

    @property
    def history(self):
        return self._active().history

    def suggest(self):
        return self._active().suggest()

    def accept(self, revision, i, j, v):
        """Record only an answer for the current revision and current request."""
        replay = self._active()
        if _key(revision) != self._revision:
            raise ValueError("observation for a different revision")
        replay.accept(i, j, v)

    def state_bytes(self):
        """Resident array and label bytes, excluding object headers and scratch."""
        size = self._observed.nbytes + len(self._scope) + self._capacity.nbytes
        if self._replay is not None:
            size += len(self._revision) + self._replay.state_bytes()
        if self._previous is not None:
            key, facts = self._previous
            size += len(key) + facts.nbytes
        return size
