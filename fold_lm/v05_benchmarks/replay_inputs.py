"""V5-B replay-value development inputs. One query per independently drawn row.

A wiring retains its contacts across depths and exterior templates. Families
at a common coordinate share the same fields, common edges and exterior.
Each of FIT, CAL, DEV and CHECK draws its own wirings and numerical streams.
"""
from __future__ import annotations

from hashlib import sha256

import numpy as np

from . import c364_operator_data as reference
from .c364_local_operator_contract import digest
from .c371_route_data import _wiring


DOMAIN = "replay-value-development-v1"
SEEDS = (914101, 914102, 914103)
DEPTHS = (2, 4)
TEMPLATES = ("pair_cycle", "triple")
_KNOWN = ("ring", "triangle_tail")
_STAGES = {
    "FIT": ((8, 12), _KNOWN, 12, 128),
    "CAL": ((8, 12), _KNOWN, 8, 96),
    "DEV": ((8, 12), ("ring_chord",), 24, 768),
    "CHECK": ((8, 12, 16), _KNOWN + ("ring_chord",), 4, 64),
}
_KEYS = ("seed", "stage", "n", "wiring_id", "depth", "template")
_ARRAYS = ("features", "incoming", "orders", "outer")


def _stream(key, kind):
    value = digest(dict(domain=DOMAIN, coordinates=key, kind=kind))
    return np.random.Generator(np.random.PCG64(int(value, 16)))


def _freeze(a):
    """Use an immutable buffer even for slices shared between paired families."""
    return np.frombuffer(a.tobytes(order="C"), dtype=a.dtype).reshape(a.shape)


def _binding(cell):
    arrays = {}
    for key in _ARRAYS:
        a = cell[key]
        canonical = np.ascontiguousarray(a, dtype=a.dtype.newbyteorder("<"))
        arrays[key] = dict(shape=list(a.shape), dtype=canonical.dtype.str,
                           sha256=sha256(canonical).hexdigest())
    return digest(dict(domain=DOMAIN, coordinates={k: cell[k] for k in _KEYS},
                       family=cell["family"], edges=cell["edges"], arrays=arrays))


def _exteriors(key, size):
    spin = 2. * reference._boundary_bits() - 1.
    rng = _stream(key, "outer")
    value = rng.uniform(-.8, .8, size=(size, 3)) @ spin.T
    if key["template"] == "pair_cycle":
        pairs = spin * spin[:, (1, 2, 0)]
        value += rng.uniform(-.9, .9, size=(size, 3)) @ pairs.T
    else:
        value += rng.uniform(-.9, .9, size=(size, 1)) * spin.prod(axis=1)
    return _freeze(value)


def _paired(key, wiring, families, size):
    n, depth = key["n"], key["depth"]
    incoming = _freeze(_stream(key, "incoming").uniform(-.8, .8, size=(size, 8)))
    perms = np.asarray(reference.PORT_PERMUTATIONS, dtype=np.int64)
    order_ids = _stream(key, "orders").integers(len(perms), size=(size, depth - 1))
    orders = _freeze(perms[order_ids])
    outer = _exteriors(key, size)
    union = wiring["ring_chord"]
    width = n + 3
    raw = _stream(key, "features").uniform(-1., 1., size=(size, depth, width + len(union)))
    raw[:, :, :width] *= .6
    raw[:, :, width:] *= .5
    for family in families:
        edges = wiring[family]
        columns = [*range(width), *(width + union.index(edge) for edge in edges)]
        cell = dict(**key, family=family, edges=edges, incoming=incoming, orders=orders,
                    outer=outer, features=_freeze(raw.take(columns, axis=2)))
        cell["digest"] = _binding(cell)
        yield cell


def generate(seed, stage):
    """Stream cells in size, wiring, depth, template and family order."""
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("unknown replay development seed")
    if type(stage) is not str or stage not in _STAGES:
        raise ValueError("expected FIT, CAL, DEV or CHECK")
    sizes, families, count, size = _STAGES[stage]
    for n in sizes:
        for wiring_id in range(count):
            wiring = _wiring(f"{DOMAIN}/{stage}/{wiring_id}", seed, n)
            for depth in DEPTHS:
                for template in TEMPLATES:
                    key = dict(seed=seed, stage=stage, n=n, wiring_id=wiring_id,
                               depth=depth, template=template)
                    yield from _paired(key, wiring, families, size)


def case(cell, i):
    """View one immutable input using the scalar C371 trajectory interface."""
    if (isinstance(i, (bool, np.bool_)) or not isinstance(i, (int, np.integer))
            or not 0 <= i < len(cell["incoming"])):
        raise ValueError("invalid replay case index")
    key = {k: cell[k] for k in _KEYS}
    pair_id = digest(dict(domain=DOMAIN, coordinates=key, index=int(i)))
    return dict(**key, family=cell["family"], split=cell["stage"], index=int(i), pair_id=pair_id,
                id=digest(dict(pair_id=pair_id, family=cell["family"])),
                features=cell["features"][i], incoming=cell["incoming"][i],
                permutations=cell["orders"][i].tolist(), outer=cell["outer"][i])
