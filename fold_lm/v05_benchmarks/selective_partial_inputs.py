"""V5-B partial transition tables with matched masks and independent read sequences."""
from __future__ import annotations

from hashlib import sha256

import numpy as np


DOMAIN = "selective-partial-v1"
SEEDS = (922101, 922202, 922303)
FAMILIES = ("ring", "grid", "random")
REPEATS = 3


def _rng(seed, repeat, label):
    key = f"{DOMAIN}/{seed}/{repeat}/{label}".encode("ascii")
    return np.random.Generator(np.random.PCG64(int(sha256(key).hexdigest(), 16)))


def _mask(rng):
    """Hide two disjoint permutations of the column labels across rows."""
    first = rng.permutation(8)
    for _ in range(128):
        second = rng.permutation(8)
        if np.all(first != second):
            visible = np.ones((8, 8), dtype=np.bool_)
            visible[np.arange(8), first] = False
            visible[np.arange(8), second] = False
            return visible
    raise ValueError("disjoint mask draw budget exhausted")


def _tables(p, q, rng):
    """Row x is the old destination, column y is the old source.

    p gives destination coordinates and q independently gives displacements.
    The grid encodes (a, b) in Z4 x Z2 as 2*a+b. Its axes wrap separately.
    """
    inverse = np.argsort(p).astype(np.int64)
    x, y = p[:, None], q[None, :]
    ring = inverse[(x-y) % 8]
    grid = inverse[2*((x//2-y//2) % 4) + (x % 2-y % 2) % 2]
    unrelated = np.column_stack([rng.permutation(8) for _ in range(8)]).astype(np.int64)
    return dict(ring=ring, grid=grid, random=unrelated)


def generate(seed):
    """Yield repeat, family, complete table and mask of exposed cells."""
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("unknown partial transition seed")
    for repeat in range(REPEATS):
        visible = _mask(_rng(seed, repeat, "visibility"))
        p = _rng(seed, repeat, "dest-coordinates").permutation(8)
        q = _rng(seed, repeat, "source-displacements").permutation(8)
        tables = _tables(p, q, _rng(seed, repeat, "random-columns"))
        for family in FAMILIES:
            yield repeat, family, tables[family], visible.copy()


def challenge(seed, repeat):
    """Eight 64-step SUB-only streams shared by all three table families."""
    if (type(seed) is not int or seed not in SEEDS
            or type(repeat) is not int or not 0 <= repeat < REPEATS):
        raise ValueError("unknown partial transition coordinate")
    return _rng(seed, repeat, "challenge-destination").integers(2, size=(8, 64), dtype=np.int64)
