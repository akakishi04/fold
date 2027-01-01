"""V5-B local training and matched carry/reset probes on three-port chains.

All exteriors are even in the three spins. A reset erases the incoming
state at a single internal transition and injects a new field one step later.
The two regimes use identical incoming, permutation and exterior tables.
"""
from __future__ import annotations

import numpy as np

from . import replay_inputs as source
from .c364_local_operator_contract import digest
from .c364_operator_data import PORT_PERMUTATIONS, _boundary_bits


DOMAIN = "carry-positive-v1"
SEEDS = (918101, 918102, 918103)
DEPTHS = (2, 4, 8, 16)
REGIMES = ("carry", "reset")
PAIRS = 8
_STAGES = {
    "FIT": ((8, 12), 8, (1,), ("ring", "triangle_tail")),
    "DEV": ((8, 12), 6, DEPTHS, ("ring_chord",)),
    "CHECK": ((16,), 3, DEPTHS, ("ring_chord",)),
}


def _wiring(seed, stage, n, wiring_id):
    key = dict(domain=DOMAIN, seed=seed, stage=stage, n=n, wiring_id=wiring_id)
    rng = source._stream(key, "balanced-links")
    # Randomize which ports get an extra link and then shuffle all n slots.
    ports = rng.permutation(np.resize(rng.permutation(3), n))
    links = tuple((int(u), 3+i) for i, u in enumerate(ports))
    contacts = tuple((u, n+3+j) for j in range(3) for u in sorted((j, (j+1) % 3)))
    layouts = source._wiring(f"{DOMAIN}/{stage}/{wiring_id}", seed, n)
    return {family: edges[:2] + links + edges[2+n:-6] + contacts
            for family, edges in layouts.items()}


def _signed(rng, low, high, shape):
    return rng.choice([-1., 1.], size=shape) * rng.uniform(low, high, size=shape)


def _binding(cell):
    return digest(dict(domain=DOMAIN, regime=cell["regime"], contents=source._binding(cell)))


def _cells(key, edges, count, paired):
    """One independent coefficient stream per coordinate including family."""
    streams = dict(**key, domain=DOMAIN)
    depth, n = key["depth"], key["n"]
    k = n + 3
    features = np.zeros((count, depth, k+len(edges)))
    rng = source._stream(streams, "couplings")
    features[:, :, k:k+2] = rng.uniform(-.25, .25, (count, depth, 2))
    hidden = features[:, :, k+2:-6]
    hidden[:] = rng.uniform(-.45, .45, size=hidden.shape)
    # Sort contacts by edge identity. For output 2 the primary is second.
    for j, (u, v) in enumerate(edges[-6:]):
        features[:, :, j-6] = (_signed(rng, .46, .5, (count, depth)) if u == v-k
                               else rng.uniform(-.18, .18, size=(count, depth)))
    spin = 2.*_boundary_bits()-1.
    incoming = _signed(source._stream(streams, "incoming"), .12, .25, (count, 3)) @ spin.T
    pairs = spin * spin[:, (1, 2, 0)]
    outer = source._stream(streams, "outer").uniform(-.3, .3, (count, 3)) @ pairs.T
    perm = np.asarray(PORT_PERMUTATIONS, dtype=np.int64)
    orders = perm[source._stream(streams, "orders").integers(len(perm), size=(count, depth-1))]

    def rows(values):
        return source._freeze(np.repeat(values, 2, axis=0) if paired else values)

    if paired:
        incoming = np.stack((incoming, -incoming), axis=1).reshape(2*count, 8)
    base = dict(**key, edges=edges, orders=rows(orders), outer=rows(outer),
                incoming=source._freeze(incoming))
    for regime in REGIMES if paired else ("carry",):
        if regime == "reset":
            # With all six contacts zero the outgoing table is constant
            # over its eight states, regardless of the incoming log weights.
            features[:, depth//2-1, -6:] = 0.
            features[:, depth//2, :3] = _signed(source._stream(streams, "reset"), .35, .55, (count, 3))
        cell = dict(**base, regime=regime, features=rows(features))
        cell["digest"] = _binding(cell)
        yield cell


def generate(seed, stage):
    """FIT has independent rows. In DEV and CHECK, rows 2i and 2i+1 are opposites."""
    if type(seed) is not int or seed not in SEEDS or type(stage) is not str or stage not in _STAGES:
        raise ValueError("unknown carry development coordinate")
    sizes, wirings, depths, families = _STAGES[stage]
    paired = stage != "FIT"
    for n in sizes:
        for wiring_id in range(wirings):
            layouts = _wiring(seed, stage, n, wiring_id)
            for depth in depths:
                for family in families:
                    key = dict(seed=seed, stage=stage, n=n, wiring_id=wiring_id, depth=depth,
                               family=family, template="pair_cycle")
                    yield from _cells(key, layouts[family], PAIRS if paired else 128, paired)


def case(cell, i):
    """Provide the C371 scalar input and a regime-specific pair identifier."""
    result = source.case(cell, i)
    index = int(i) if cell["stage"] == "FIT" else int(i)//2
    pair_id = digest(dict(domain=DOMAIN, cell=cell["digest"], pair=index))
    result.update(regime=cell["regime"], pair_id=pair_id, id=digest(dict(pair=pair_id, index=int(i))))
    return result
