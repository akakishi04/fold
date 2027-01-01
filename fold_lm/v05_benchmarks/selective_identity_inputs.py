"""V5-B hidden 2x2 blocks for testing the identifiability of a partial table."""
from __future__ import annotations

from hashlib import sha256

import numpy as np


DOMAIN = "selective-identity-v1"
SEEDS = (923101, 923202, 923303)
SIZES = (8, 16, 32)
REPEATS = 8
FAMILIES = ("ring", "grid", "transpose", "relabel", "twin")


def _rng(seed, repeat, n, label):
    key = f"{DOMAIN}/{seed}/{repeat}/{n}/{label}".encode("ascii")
    return np.random.Generator(np.random.PCG64(int(sha256(key).hexdigest(), 16)))


def _cell(seed, repeat, n):
    half = n//2
    p = _rng(seed, repeat, n, "dest").permutation(n)
    q = _rng(seed, repeat, n, "source").permutation(n)
    inverse = np.argsort(p).astype(np.int64)
    x, y = p[:, None], q[None, :]
    ring = inverse[(x-y) % n]
    grid = inverse[2*((x//2-y//2) % half) + (x % 2-y % 2) % 2]

    # Adding n/2 is an involution in both coordinate systems. Pairing
    # antipodal rows with antipodal columns hides an alternating square.
    matching = _rng(seed, repeat, n, "matching").permutation(half)
    rows = inverse.reshape(2, half).T
    columns = np.argsort(q).reshape(2, half).T[matching]
    visible = np.ones((n, n), dtype=np.bool_)
    visible[rows[:, :, None], columns[:, None, :]] = False

    # Swapping both rows within one hidden square leaves all row and column
    # symbol sets unchanged, including every entry accessible to a learner.
    idx = _rng(seed, repeat, n, "twin").integers(half)
    block = np.ix_(rows[idx], columns[idx])
    twin = ring.copy()
    twin[block] = ring[block][::-1]
    output = _rng(seed, repeat, n, "output").permutation(n).astype(np.int64)
    tables = dict(ring=ring, grid=grid, transpose=ring.T.copy(), relabel=output[ring], twin=twin)
    return tables, visible


def generate(seed):
    """Yield repeat, size, family, complete table, and boolean visibility."""
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("unknown identity study seed")
    for repeat in range(REPEATS):
        for n in SIZES:
            tables, visible = _cell(seed, repeat, n)
            for family in FAMILIES:
                mask = visible.T if family == "transpose" else visible
                yield repeat, n, family, tables[family], mask.copy()
