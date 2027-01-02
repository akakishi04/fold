"""V5-B transfer across rectangles sharing the same proposed output symbol.

Only the twin stress condition depends on which rectangles are probed.
All labels refer to the private, unperturbed base.
"""
from __future__ import annotations

import numpy as np

from . import unseen_inputs as data
from .revision_inputs import world


N, REPEATS, FAMILIES = data.N, data.REPEATS, data.FAMILIES
generate, plan = data.generate, data.plan
KINDS = ("clean", "symbol", "independent", "mixed", "twin")


def worlds(seed, repeat, family, base, blocks):
    """Keep the number of changed diagonals matched in the three noisy designs."""
    table, cells = np.asarray(base), np.asarray(blocks)
    if table.shape != (N, N):
        raise ValueError("expected a 32-symbol table")
    opposite = world(table, cells, N//2)
    # Canonical unit order: rectangle by coordinates, then original symbol.
    ordered = np.array(sorted(sorted(map(tuple, block)) for block in cells), dtype=np.int64)
    units = []
    for block in ordered:
        labels = table[tuple(block.T)]
        units.extend(block[labels == label] for label in np.unique(labels))
    coords = np.stack(units)
    symbols = table[tuple(coords[:, 0].T)]

    # Every symbol is eligible, including those absent from the hidden subset.
    chosen = data.rng(seed, repeat, family, "symbol-v1/labels").choice(N, 8, replace=False)
    shared = np.isin(symbols, chosen)
    independent = data.rng(seed, repeat, family, "symbol-v1/independent").permutation(shared)
    draw = data.rng(seed, repeat, family, "symbol-v1/mixed")
    selected = draw.choice(N, N//2, replace=False)
    mixed = shared.copy()
    mixed[selected] = draw.permutation(shared[selected])

    yield "clean", table.copy()
    for kind, mask in (("symbol", shared), ("independent", independent), ("mixed", mixed)):
        truth = table.copy()
        ix = tuple(coords[mask].reshape(-1, 2).T)
        truth[ix] = opposite[ix]
        if kind == "symbol":
            twin = truth.copy()
            untouched = tuple(cells[12:].reshape(-1, 2).T)
            twin[untouched] = table[untouched]
        yield kind, truth
    yield "twin", twin
