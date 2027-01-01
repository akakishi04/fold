"""V5-B development inputs for learning a transferable local operator.

TRAIN and DEV draw separate graph contacts, fields and exterior queries.
Within a split, graph families are paired by seed, size and case coordinates.
Only the input graph and numerical factors are generated here.
"""
from __future__ import annotations

import numpy as np

from . import c364_operator_data as reference
from .c364_local_operator_contract import digest
from .c371_route_data import _wiring


DOMAIN = "after-c371-formation-development-v1"
SEEDS = (912101, 912102, 912103)
_SPLITS = {
    "TRAIN": ((8, 12), ("ring", "triangle_tail"), (1,), ("pair_cycle", "triple"), 48),
    "DEV": ((8, 12, 16), ("ring", "triangle_tail", "ring_chord"),
            (1, 2, 4), ("pair_cycle", "triple", "concentrated"), 16),
}


def _paired_cells(seed, split, n, families, depths, templates, count):
    wiring = _wiring(f"{DOMAIN}/{split}", seed, n)
    cells = [dict(n=n, family=name, edges=wiring[name], cases=[]) for name in families]
    # Assign each shared edge a stable column before removing absent edges.
    # This also pairs the last six output couplings despite different layouts.
    union = wiring["ring_chord"]
    width = n + 3
    columns = [list(range(width)) + [width + union.index(edge) for edge in cell["edges"]]
               for cell in cells]
    orders = reference.PORT_PERMUTATIONS
    for depth in depths:
        for template in templates:
            for index in range(count):
                key = dict(domain=DOMAIN, seed=seed, split=split, n=n,
                           depth=depth, template=template, index=index)
                pair_id = digest(key)
                stream = digest(dict(pair_id=pair_id, kind="features"))
                rng = np.random.Generator(np.random.PCG64(int(stream, 16)))
                incoming = rng.uniform(-0.8, 0.8, size=8)
                raw = rng.uniform(-1., 1., size=(depth, width + len(union)))
                raw[:, :width] *= 0.6
                raw[:, width:] *= 0.5
                outer = reference.outer_log_factor(DOMAIN, split, pair_id, template, index)
                incoming.setflags(write=False)
                outer.setflags(write=False)
                permutations = [orders[int(digest(dict(pair_id=pair_id, step=i)), 16) % len(orders)]
                                for i in range(depth - 1)]
                for cell, indices in zip(cells, columns, strict=True):
                    family = cell["family"]
                    features = np.ascontiguousarray(raw[:, indices])
                    features.setflags(write=False)
                    cell["cases"].append(dict(**key, pair_id=pair_id, family=family,
                        id=digest(dict(pair_id=pair_id, family=family)), incoming=incoming,
                        features=features, outer=outer, permutations=[list(p) for p in permutations]))
    return cells


def _binding(cells):
    """Bind case order, topology, port orders and all canonical float64 arrays."""
    records = []
    for cell in cells:
        cases = [dict(case, **{k: reference.array_descriptor(case[k])
                               for k in ("incoming", "features", "outer")})
                 for case in cell["cases"]]
        records.append(dict(cell, cases=cases))
    return digest(dict(domain=DOMAIN, exterior_generator=reference.OUTER_VERSION, cells=records))


def build(seed, split):
    """Return ordered development cells and a SHA256 of their input descriptors."""
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("expected a formation development seed")
    if type(split) is not str or split not in _SPLITS:
        raise ValueError("formation development accepts only TRAIN and DEV")
    sizes, families, depths, templates, count = _SPLITS[split]
    cells = []
    for n in sizes:
        cells.extend(_paired_cells(seed, split, n, families, depths, templates, count))
    return cells, _binding(cells)
