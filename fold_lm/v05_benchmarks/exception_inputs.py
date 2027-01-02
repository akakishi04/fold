"""V5-B counterexamples sharing a first correction, with unresolved neighbours."""
from __future__ import annotations

from hashlib import sha256

import numpy as np

from fold_lm.v05_benchmarks import selective_identity as logic, selective_identity_inputs as inputs
from fold_lm.v05_benchmarks.revision_inputs import FAMILIES
from tools.selective_composition import polygon


DOMAIN = "exception-inputs-v1"
N = 16
REPEATS = 4
DEPTH = 32


def _rng(seed, repeat, label):
    key = f"{DOMAIN}/{seed}/{repeat}/{N}/{label}".encode("ascii")
    return np.random.Generator(np.random.PCG64(int(sha256(key).hexdigest(), 16)))


def _mixed(seed, repeat):
    starts = np.arange(N*N, dtype=np.int64)
    initial = np.tile(np.column_stack((starts//N, starts % N)), (2, 1))
    shape = (len(initial), DEPTH)
    dest = _rng(seed, repeat, "dest").integers(2, size=shape, dtype=np.int64)
    order = _rng(seed, repeat, "set-order").permuted(np.broadcast_to(np.arange(DEPTH), shape), axis=1)
    values = _rng(seed, repeat, "set-values").integers(N, size=shape, dtype=np.int64)
    values[order >= DEPTH//4] = -1
    return initial, dest, values


def generate(seed):
    """Expose one ordered hidden rectangle and a common mixed workload per repeat."""
    if type(seed) is not int or seed <= 0:
        raise ValueError("expected a positive integer seed")
    for repeat in range(REPEATS):
        commands = _mixed(seed, repeat)
        tables, visible = inputs._cell(seed, repeat, N)
        tables["composition"], _, poly = polygon(seed, repeat, N)
        for family in FAMILIES:
            mask = poly if family == "composition" else visible.T if family == "transpose" else visible
            observed = np.where(mask, tables[family], -1)
            rng = _rng(seed, repeat, f"reveal/{family}")
            rectangles = logic._blocks(observed)
            rows, cols, _ = rectangles[rng.integers(len(rectangles))]
            coords = np.array([(i, j) for i in rows for j in cols], dtype=np.int64)
            rng.shuffle(coords, axis=0)
            yield repeat, family, observed, coords, tuple(a.copy() for a in commands)


def worlds(proposal, coords):
    """Flip the revealed cell, then independently flip neighbours by bits 0, 1, 2.

    All eight worlds start from the proposed completion. Only masks 0 and 7
    correspond to the single-cell and whole-block endpoints, respectively.
    """
    table, cells = np.asarray(proposal), np.asarray(coords)
    if (table.shape != (N, N) or table.dtype.kind not in "iu"
            or not np.all(np.sort(table, axis=1) == np.arange(N))
            or not np.all(np.sort(table.T, axis=1) == np.arange(N))):
        raise ValueError("expected a complete Latin proposal")
    if (cells.shape != (4, 2) or cells.dtype.kind not in "iu" or (cells < 0).any()
            or (cells >= N).any() or len(np.unique(cells, axis=0)) != 4
            or any(len(np.unique(axis)) != 2 for axis in cells.T)):
        raise ValueError("expected four distinct positions covering one rectangle")
    labels = np.unique(table[tuple(cells.T)])
    if len(labels) != 2:
        raise ValueError("expected an alternating rectangle")
    for mask in range(8):
        changed = table.copy()
        for j, (row, col) in enumerate(cells):
            if j == 0 or mask & (1 << (j-1)):
                changed[row, col] = labels[int(table[row, col] == labels[0])]
        yield mask, changed
