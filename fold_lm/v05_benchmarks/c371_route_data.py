"""C371 paired graph families. Native TEST construction is Windows-only."""
from __future__ import annotations

import sys

import numpy as np

from . import c364_operator_data as reference
from . import c371_route_contract as c


def _stream(key):
    return np.random.Generator(np.random.PCG64(int(c.digest(key), 16)))


def _wiring(domain, seed, n):
    """Pair contacts by seed and size. Order each edge by ascending endpoints."""
    rng = _stream(dict(domain=domain, seed=seed, n=n, kind="wiring"))
    inputs = ((0, 1), (1, 2)) + tuple((int(w), 3 + i) for i, w in enumerate(rng.integers(3, size=n)))
    outputs = tuple((int(v), out) for out in range(n + 3, n + 6)
                    for v in sorted(rng.choice(n + 3, size=2, replace=False)))
    path = [(i, i + 1) for i in range(3, n + 2)]
    ring = (3, n + 2)
    chord = (3, 5)
    extra = dict(ring=[ring], triangle_tail=[chord], ring_chord=[ring, chord])
    return {family: inputs + tuple(sorted(path + extra[family])) + outputs for family in c.FAMILIES}


def _paired_cases(cfg, seed, n, wiring):
    # The chorded ring includes every edge in all three families. Project its
    # draws by edge identity so dropping one edge does not move the others.
    union = wiring["ring_chord"]
    columns = {family: list(range(n + 3)) + [n + 3 + union.index(edge) for edge in edges]
               for family, edges in wiring.items()}
    cases = {family: [] for family in wiring}
    for depth in c.DEPTHS:
        for template in c.TEST_TEMPLATES:
            for index in range(cfg["cases_per_template"]):
                key = dict(domain=cfg["domain"], seed=seed, n=n, split="TEST",
                           depth=depth, template=template, index=index)
                pair_id = c.digest(key)
                rng = _stream(dict(pair_id=pair_id, kind="features"))
                incoming = rng.uniform(-0.8, 0.8, size=8)
                raw = rng.uniform(-1.0, 1.0, size=(depth, n + 3 + len(union)))
                raw[:, :n + 3] *= 0.6
                raw[:, n + 3:] *= 0.5
                outer = reference.outer_log_factor(cfg["domain"], "TEST", pair_id, template, index)
                incoming.setflags(write=False)
                outer.setflags(write=False)
                choices = reference.PORT_PERMUTATIONS
                orders = [list(choices[int(c.digest(dict(pair_id=pair_id, step=i)), 16) % len(choices)])
                          for i in range(depth - 1)]
                for family, indices in columns.items():
                    features = np.ascontiguousarray(raw[:, indices])
                    features.setflags(write=False)
                    cases[family].append(dict(id=c.digest(dict(pair_id=pair_id, family=family)),
                        pair_id=pair_id, family=family, features=features, incoming=incoming,
                        outer=outer, permutations=orders, **key))
    return cases


def _descriptor(case):
    row = {key: case[key] for key in ("id", "pair_id", "depth", "template", "index", "permutations")}
    for field in ("features", "incoming", "outer"):
        row[field] = reference.array_descriptor(case[field])
    return row


def build_dataset(config):
    cfg = c.validate_configuration(config)
    c.require(cfg["fixture"] or sys.platform == "win32", "native C371 population requires Windows")
    cells, records, splits = [], [], []
    for seed in cfg["seeds"]:
        for n in cfg["sizes"]:
            wiring = _wiring(cfg["domain"], seed, n)
            paired = _paired_cases(cfg, seed, n, wiring)
            for family in c.FAMILIES:
                identity = dict(seed=seed, n=n, family=family)
                cases = paired[family]
                cells.append(dict(**identity, edges=wiring[family], cases=cases))
                block = dict(**identity, edges=[list(edge) for edge in wiring[family]],
                             cases=[_descriptor(case) for case in cases])
                records.append(block)
                splits.append(dict(**identity, split="TEST", cases=len(cases), sha256=c.digest(block)))
    ids = [case["id"] for cell in cells for case in cell["cases"]]
    count = (len(cfg["seeds"]) * len(cfg["sizes"]) * len(c.FAMILIES)
             * len(c.DEPTHS) * len(c.TEST_TEMPLATES) * cfg["cases_per_template"])
    c.require(len(ids) == len(set(ids)) == count, "complete unique C371 population")
    record = dict(schema="fold-c371-dataset-v1", configuration=cfg,
                  specification_sha256=c.digest(c.specification()),
                  exterior_generator=reference.OUTER_VERSION, splits=splits, cells=records)
    return dict(cells=cells, configuration=cfg, record=record, binding=c.digest(record))


def arm_order(n, cell_index, case_index, repeat):
    """Williams order, reversing alternate cases for odd arm counts."""
    arms = c.active_arms(n)
    size = len(arms)
    # Consecutive differences alternate +1, -2, +3, -4, ... modulo size.
    # Each arm occupies each position once. For five arms, two consecutive
    # cases balance all directed neighbours within the same depth/template.
    offsets = (0, 1, -1, 2, -2, 3)[:size]
    if size % 2 and case_index % 2:
        offsets = offsets[::-1]
    shift = cell_index + case_index + repeat
    return tuple(arms[(shift + offset) % size] for offset in offsets)
