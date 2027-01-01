"""V5-B development inputs for choosing a transfer rule by its terminal decisions.

Each stream supplies paired graph families. A single terminal state is queried
many ways, so exterior queries are nested observations, not extra wirings.
"""
from __future__ import annotations

import numpy as np

from . import c364_operator_data as reference
from . import formation_data as base
from .c364_local_operator_contract import digest


DOMAIN = "formation-decision-development-v1"
SEEDS = (913101, 913102, 913103)
WIRINGS = 4
QUERIES = 128
_TEMPLATES = ("pair_cycle", "triple")
_TRAIN_FAMILIES = ("ring", "triangle_tail")
_STAGES = {
    "FIT": ("TRAIN", (8, 12), _TRAIN_FAMILIES, (1,), 9),
    "SELECT": ("SELECT", (8, 12), _TRAIN_FAMILIES, (2, 4), 4),
    "DEV": ("DEV", (8, 12, 16), _TRAIN_FAMILIES + ("ring_chord",), (1, 2, 4), 8),
}


def bank(case):
    """Return the original exterior and 127 new draws from its template.

    The first exterior is inherited from the paired input generator. Extra
    exteriors use a fresh stream shared by all families of the same pair.
    Generation uses no candidate outputs, hidden factors or reference label.
    """
    if case["split"] not in ("SELECT", "DEV") or case["template"] not in _TEMPLATES:
        raise ValueError("exterior banks require SELECT or DEV and a supported template")
    outer = case["outer"]
    if outer.shape != (8,) or outer.dtype != np.float64 or not np.isfinite(outer).all():
        raise ValueError("expected the original finite float64 exterior")
    key = digest(dict(domain=DOMAIN, pair_id=case["pair_id"], kind="extra-exteriors"))
    rng = np.random.Generator(np.random.PCG64(int(key, 16)))
    spin = 2.0 * reference._boundary_bits() - 1.0
    result = np.empty((QUERIES, 8), dtype=np.float64)
    result[0] = outer
    result[1:] = rng.uniform(-.8, .8, size=(QUERIES - 1, 3)) @ spin.T
    if case["template"] == "pair_cycle":
        pairs = spin * spin[:, (1, 2, 0)]
        result[1:] += rng.uniform(-.9, .9, size=(QUERIES - 1, 3)) @ pairs.T
    else:
        result[1:] += rng.uniform(-.9, .9, size=(QUERIES - 1, 1)) * np.prod(spin, axis=1)
    result.setflags(write=False)
    return result


def _binding(seed, stage, cells):
    banks = []
    if stage != "FIT":
        for cell in cells:
            for case in cell["cases"]:
                banks.append(dict(id=case["id"], exteriors=reference.array_descriptor(bank(case))))
    return digest(dict(domain=DOMAIN, seed=seed, stage=stage, inputs=base._binding(cells), banks=banks))


def build(seed, stage):
    """Return ordered cells and a binding covering all inputs including exteriors.

    A case retains the paired generator's seed (a sub-seed) and domain. Cell
    wiring IDs are local to a stage and seed. FIT maps to the teacher's TRAIN.
    """
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("expected a decision development seed")
    if type(stage) is not str or stage not in _STAGES:
        raise ValueError("expected FIT, SELECT or DEV")
    split, sizes, families, depths, count = _STAGES[stage]
    cells = []
    for wiring_id in range(WIRINGS):
        sub_seed = int(digest(dict(domain=DOMAIN, seed=seed, stage=stage, wiring_id=wiring_id)), 16)
        for n in sizes:
            paired = base._paired_cells(sub_seed, split, n, families, depths, _TEMPLATES, count)
            cells.extend(dict(cell, wiring_id=wiring_id) for cell in paired)
    return cells, _binding(seed, stage, cells)
