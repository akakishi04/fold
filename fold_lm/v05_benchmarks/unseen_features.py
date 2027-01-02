"""Two ordered count vectors for each unresolved V5-B relation query."""
from __future__ import annotations

import numpy as np

from .unseen_symbol import links, units


def _pairs(layout, evidence):
    """Table-wide unordered pairs, counting joint flips then disagreements."""
    counts = []
    i, j = np.triu_indices(4, k=1)
    for relation in (1, 2, 3):
        take = layout.relation[i, j] == relation
        left, right = evidence[:, i[take]], evidence[:, j[take]]
        counts.extend((((left == 1) & (right == 1)).sum(),
                       ((left >= 0) & (right >= 0) & (left != right)).sum()))

    # Count one vote per (rectangle, proposed output) for cross-rectangle
    # pairs. With no vote or conflicting reports the unit does not participate.
    labels, kept, flipped = units(layout, evidence)
    n = len(layout.prior)
    same = np.bincount(labels[kept & ~flipped], minlength=n)
    changed = np.bincount(labels[flipped & ~kept], minlength=n)
    counts.extend(((changed*(changed-1)//2).sum(), (same*changed).sum()))
    return np.array(counts, dtype=np.int64)


def features(layout, facts):
    """Return pending coordinates and (query support, global pair counts).

    Both vectors use row, column, diagonal, then equal proposed output in
    other rectangles. The query vector retains both flags of a conflicting
    external unit, just as in the fixed linked predictor.
    """
    evidence = layout.encode(facts)
    pending = evidence == -1
    coords = layout.coords[pending]
    x = np.empty((len(coords), 2, 8), dtype=np.int64)
    for k, relation in enumerate((1, 2, 3)):
        partner = evidence[:, np.arange(4) ^ relation][pending]
        x[:, 0, 2*k] = partner == 0
        x[:, 0, 2*k+1] = partner == 1
    same, changed, _ = links(layout, evidence)
    x[:, 0, 6] = same[:, [0, 1, 1, 0]][pending]
    x[:, 0, 7] = changed[:, [0, 1, 1, 0]][pending]
    x[:, 1] = _pairs(layout, evidence)
    return coords, x
