"""V5-B revision worlds and replay inputs. Only observed cells are initially public."""
from __future__ import annotations

from hashlib import sha256

import numpy as np

from fold_lm.v05_benchmarks import selective_identity as logic, selective_identity_inputs as inputs
from tools.selective_composition import polygon


DOMAIN = "revision-inputs-v1"
SEEDS = (925101, 925202, 925303)
SIZES = (8, 16, 32)
REPEATS = 4
FAMILIES = ("ring", "grid", "transpose", "composition")
DEPTH = 32


def _rng(seed, repeat, n, label):
    key = f"{DOMAIN}/{seed}/{repeat}/{n}/{label}".encode("ascii")
    return np.random.Generator(np.random.PCG64(int(sha256(key).hexdigest(), 16)))


def world(base, blocks, k):
    """Reverse the first k alternating rectangles, preserving all other symbols."""
    a, b = np.asarray(base), np.asarray(blocks)
    if (a.ndim != 2 or len(a) not in SIZES or a.shape[1] != len(a) or a.dtype.kind not in "iu"
            or not np.all(np.sort(a, axis=1) == np.arange(len(a)))
            or not np.all(np.sort(a.T, axis=1) == np.arange(len(a)))):
        raise ValueError("expected a Latin base")
    n = len(a)
    if (b.shape != (n//2, 4, 2) or b.dtype.kind not in "iu" or (b < 0).any() or (b >= n).any()
            or isinstance(k, (bool, np.bool_)) or not isinstance(k, (int, np.integer))
            or not 0 <= k <= len(b)):
        raise ValueError("invalid revision blocks or flip count")
    out = a.copy()
    seen = np.zeros((n, 2), dtype=bool)
    for index, coords in enumerate(b):
        rows, cols = map(np.unique, coords.T)
        if (len(rows) != 2 or len(cols) != 2 or len(np.unique(coords, axis=0)) != 4
                or seen[rows, 0].any() or seen[cols, 1].any()):
            raise ValueError("expected disjoint 2x2 revision blocks")
        seen[rows, 0] = seen[cols, 1] = True
        ix = np.ix_(rows, cols)
        box = a[ix]
        if not np.array_equal(box, box[::-1, ::-1]):
            raise ValueError("expected two alternating labels")
        if index < k:
            out[ix] = box[::-1]
    return out


def generate(seed):
    """Yield repeat, size, family, observed table, private base and reveal order."""
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("invalid revision seed")
    for repeat in range(REPEATS):
        for n in SIZES:
            tables, visible = inputs._cell(seed, repeat, n)
            tables["composition"], _, poly = polygon(seed, repeat, n)
            for family in FAMILIES:
                mask = poly if family == "composition" else visible.T if family == "transpose" else visible
                base = tables[family]
                observed = np.where(mask, base, -1)
                rectangles = [[(i, j) for i in rows for j in cols]
                              for rows, cols, _ in logic._blocks(observed)]
                rng = _rng(seed, repeat, n, f"reveal/{family}")
                blocks = np.array(rectangles, dtype=np.int64)[rng.permutation(n//2)]
                for coords in blocks:
                    rng.shuffle(coords, axis=0)
                world(base, blocks, 0)
                yield repeat, n, family, observed, base, blocks


def programs(seed, repeat, n, kind):
    """Two full passes over lexical starts. A value of -1 means lookup, otherwise SET."""
    if (type(seed) is not int or seed not in SEEDS or type(repeat) is not int or not 0 <= repeat < REPEATS
            or type(n) is not int or n not in SIZES or kind not in ("chain", "mixed")):
        raise ValueError("invalid revision program coordinate")
    starts = np.arange(n*n, dtype=np.int64)
    initial = np.tile(np.column_stack((starts//n, starts % n)), (2, 1))
    shape = (len(initial), DEPTH)
    dest = _rng(seed, repeat, n, "dest").integers(2, size=shape, dtype=np.int64)
    values = np.full(shape, -1, dtype=np.int64)
    if kind == "mixed":
        places = _rng(seed, repeat, n, "set-order").permuted(np.broadcast_to(np.arange(DEPTH), shape), axis=1)
        symbols = _rng(seed, repeat, n, "set-values").integers(n, size=shape, dtype=np.int64)
        take = places < DEPTH//4
        values[take] = symbols[take]
    return initial, dest, values
