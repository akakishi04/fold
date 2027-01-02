"""V5-B whole-history scoring from unobserved first lookups."""
from __future__ import annotations

from hashlib import sha256

import numpy as np

from tools.revision_development import binding
from tools.revision_scores import oracle


DOMAIN = "unseen-rollout-v1"
N = 32
DEPTH = 32


def _rng(seed, repeat, label):
    key = f"{DOMAIN}/{seed}/{repeat}/{label}".encode("ascii")
    return np.random.Generator(np.random.PCG64(int(sha256(key).hexdigest(), 16)))


def commands(seed, repeat, coords):
    """Read each address first with destination 0 and again with destination 1."""
    cells = np.asarray(coords)
    if (type(seed) is not int or seed <= 0 or type(repeat) is not int or repeat < 0
            or cells.dtype != np.int64 or cells.ndim != 2 or not 1 <= len(cells) <= N*N
            or cells.shape[1] != 2 or (cells < 0).any() or (cells >= N).any()
            or len(np.unique(cells, axis=0)) != len(cells)):
        raise ValueError("expected distinct unobserved addresses and a valid stream")
    start = np.concatenate((cells, cells[:, ::-1]))
    shape = len(start), DEPTH-1
    dest = np.empty((len(start), DEPTH), dtype=np.int64)
    dest[:len(cells), 0] = 0
    dest[len(cells):, 0] = 1
    dest[:, 1:] = _rng(seed, repeat, "destination").integers(2, size=shape, dtype=np.int64)
    order = _rng(seed, repeat, "set-order").permuted(np.broadcast_to(np.arange(DEPTH-1), shape), axis=1)
    symbols = _rng(seed, repeat, "set-value").integers(N, size=shape, dtype=np.int64)
    value = np.full_like(dest, -1)
    value[:, 1:] = np.where(order < 8, symbols, -1)
    return start, dest, value


def _table(value):
    a = np.asarray(value)
    if a.shape != (N, N) or a.dtype.kind not in "iu" or (a < 0).any() or (a >= N).any():
        raise ValueError("expected a complete 32-symbol table")
    return a.astype(np.int64, copy=False)


def evaluate(truth, proposals, cmd):
    """Replay every proposed table in parallel without teacher forcing."""
    if not isinstance(proposals, dict) or "fixed" not in proposals:
        raise ValueError("a fixed prediction is required for comparison")
    if not isinstance(cmd, tuple) or len(cmd) != 3:
        raise ValueError("expected three command arrays")
    start, dest, value = map(np.asarray, cmd)
    reference = oracle(_table(truth), start, dest, value)
    if dest.shape[1] != DEPTH or not (value[:, 0] == -1).all():
        raise ValueError("expected 32 steps starting with an unobserved lookup")
    tables = np.stack([_table(a) for a in proposals.values()])
    arms = np.arange(len(tables))[:, None]
    rows = np.arange(len(start))
    states = np.empty((len(tables), len(start), DEPTH+1, 2), dtype=np.int64)
    states[:, :, 0] = start
    for t in range(DEPTH):
        d = dest[:, t]
        previous = states[:, :, t]
        first, second = previous[:, rows, d], previous[:, rows, 1-d]
        next_state = states[:, :, t+1]
        next_state[:, rows, 1-d] = second
        next_state[:, rows, d] = np.where(value[:, t] < 0, tables[arms, first, second], value[:, t])

    wrong = states != reference[None]
    exact = ~wrong.any(axis=(2, 3))
    fixed = exact[list(proposals).index("fixed")]
    return {name: dict(sequences=len(start), exact=int(exact[i].sum()),
                       final=int((~wrong[i, :, -1].any(axis=1)).sum()),
                       lost_exact=int((fixed & ~exact[i]).sum()), gained_exact=int((~fixed & exact[i]).sum()),
                       wrong=int(wrong[i].sum()), digest=binding(states[i]))
            for i, name in enumerate(proposals)}
