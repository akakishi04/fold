"""V5-B development inputs for unseen pairs after a fixed observation budget.

Only the masked table and the observations already released are public.
The private world and the disclosure order use distinct random streams.
"""
from __future__ import annotations

from hashlib import sha256

import numpy as np

from fold_lm.v05_benchmarks import revision_inputs as prior
from fold_lm.v05_benchmarks import selective_identity as logic, selective_identity_inputs as inputs
from tools.selective_composition import polygon


DOMAIN = "unseen-inputs-v1"
N = 32
REPEATS = 4
FAMILIES = prior.FAMILIES
KINDS = ("clean", "grouped", "scattered", "mixed", "row", "column", "diagonal")


def rng(seed, repeat, family, label):
    if (type(seed) is not int or seed <= 0 or type(repeat) is not int or not 0 <= repeat < REPEATS
            or family not in FAMILIES or not isinstance(label, str) or not label):
        raise ValueError("invalid input stream")
    key = f"{DOMAIN}/{seed}/{repeat}/{N}/{family}/{label}".encode("utf-8")
    return np.random.Generator(np.random.PCG64(int(sha256(key).hexdigest(), 16)))


def generate(seed):
    """Yield repeat, family, visible evidence, private base and reveal layout."""
    if type(seed) is not int or seed <= 0:
        raise ValueError("expected a positive seed")
    for repeat in range(REPEATS):
        tables, visible = inputs._cell(seed, repeat, N)
        tables["composition"], _, poly = polygon(seed, repeat, N)
        for family in FAMILIES:
            mask = poly if family == "composition" else visible.T if family == "transpose" else visible
            base = tables[family]
            observed = np.where(mask, base, -1)
            rectangles = [[(i, j) for i in rows for j in cols]
                          for rows, cols, _ in logic._blocks(observed)]
            draw = rng(seed, repeat, family, "reveal")
            blocks = np.array(rectangles, dtype=np.int64)[draw.permutation(N//2)]
            for coords in blocks:
                draw.shuffle(coords, axis=0)
            prior.world(base, blocks, 0)
            yield repeat, family, observed, base, blocks


def plan(blocks):
    """One probe in twelve rectangles, then two more in each of the first four."""
    b = np.asarray(blocks)
    if (b.shape != (N//2, 4, 2) or b.dtype.kind not in "iu" or (b < 0).any() or (b >= N).any()
            or len(np.unique(b.reshape(-1, 2), axis=0)) != 2*N):
        raise ValueError("expected distinct hidden coordinates")
    return np.concatenate((b[:12, 0], b[:4, 1:3].reshape(-1, 2)), dtype=np.int64)


def worlds(seed, repeat, family, base, blocks):
    """Hold exception counts fixed at 16 for each non-clean condition."""
    table, cells = np.asarray(base), np.asarray(blocks)
    if table.shape != (N, N):
        raise ValueError("expected a 32-symbol table")
    flipped = prior.world(table, cells, N//2)
    # Draw on canonical row-major rectangles so reordering the probes cannot
    # affect any exception. Indices 0,1,2,3 are top left through bottom right.
    ordered = np.array(sorted(sorted(map(tuple, block)) for block in cells), dtype=np.int64)
    pairs = {"row": [[0, 1], [2, 3]], "column": [[0, 2], [1, 3]], "diagonal": [[0, 3], [1, 2]]}
    for kind in KINDS:
        draw = rng(seed, repeat, family, "exceptions/"+kind)
        marked = np.zeros((N//2, 4), dtype=bool)
        if kind == "grouped":
            marked[draw.choice(N//2, 4, replace=False)] = True
        elif kind == "scattered":
            marked.flat[draw.choice(2*N, 16, replace=False)] = True
        elif kind == "mixed":
            marked[draw.choice(N//2, 2, replace=False)] = True
            marked.flat[draw.choice(np.flatnonzero(~marked), 8, replace=False)] = True
        elif kind in pairs:
            chosen = draw.choice(N//2, 8, replace=False)
            which = np.asarray(pairs[kind])[draw.integers(2, size=8)]
            marked[chosen[:, None], which] = True
        truth = table.copy()
        ix = tuple(ordered[marked].T)
        truth[ix] = flipped[ix]
        yield kind, truth
