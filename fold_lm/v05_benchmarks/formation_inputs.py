"""V5-B event records and evaluation-only combinations of row and column changes."""
from __future__ import annotations

from hashlib import sha256

import numpy as np

from . import unseen_inputs as data
from .revision_inputs import world


KINDS = ("union", "xor")
N = data.N


def pack(layout, facts):
    """Emit canonical records with one correction bit only on observed events."""
    flags = layout.encode(facts)
    known = flags >= 0
    if layout.prior.shape != (N, N) or known.sum() != 20:
        raise ValueError("expected 20 newly observed entries in a 32-symbol table")
    fields = np.concatenate((layout.coords, layout.base[..., None], layout.alt[..., None]),
                            axis=2, dtype=np.int64)
    events = np.column_stack((fields[known], flags[known]))
    return events, fields[~known], layout.coords[~known]


def relabel(events, queries, seed):
    """Preserve order and correction bits, using one output alphabet for both candidates."""
    if (isinstance(seed, (bool, np.bool_)) or not isinstance(seed, (int, np.integer)) or seed < 0):
        raise ValueError("expected a nonnegative integer seed")
    renamed = []
    for shape, records in (((20, 5), events), ((44, 4), queries)):
        x = np.asarray(records)
        if (x.shape != shape or x.dtype.kind not in "iu" or (x < 0).any() or (x >= N).any()
                or (x[:, 2] == x[:, 3]).any() or (x[:, 4:] > 1).any()):
            raise ValueError("invalid records")
        renamed.append(x.astype(np.int64, copy=True))
    for name, col in (("row", 0), ("column", 1), ("output", slice(2, 4))):
        key = f"formation-relabel-v1/{int(seed)}/{name}".encode("ascii")
        draw = np.random.Generator(np.random.PCG64(int(sha256(key).hexdigest(), 16)))
        permutation = draw.permutation(N)
        for x in renamed:
            x[:, col] = permutation[x[:, col]]
    return tuple(renamed)


def novel(seed, repeat, family, base, blocks):
    """Pair OR and exclusive OR on the same four rows and same four columns."""
    table, cells = np.asarray(base), np.asarray(blocks)
    if table.shape != (N, N):
        raise ValueError("expected a 32-symbol table")
    opposite = world(table, cells, N//2)
    rows = data.rng(seed, repeat, family, "formation-v1/rows").choice(N, 4, replace=False)
    cols = data.rng(seed, repeat, family, "formation-v1/columns").choice(N, 4, replace=False)
    r, c = cells.reshape(-1, 2).T
    a, b = np.isin(r, rows), np.isin(c, cols)
    for name, mask in (("union", a | b), ("xor", a ^ b)):
        truth = table.copy()
        truth[r[mask], c[mask]] = opposite[r[mask], c[mask]]
        yield name, truth
