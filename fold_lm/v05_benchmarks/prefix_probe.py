"""V5-B development pairs with identical continuations and opposing inputs.

The two relay regimes retain the ordinary hidden fields and hidden bonds.
Detached from all input and output ports, the hidden graph contributes only
an overall mass factor. Relay decisions are thus matched across families.
"""
from __future__ import annotations

import numpy as np

from . import replay_inputs as source
from .c364_local_operator_contract import digest
from .c364_operator_data import _boundary_bits
from .c371_route_data import _wiring


DOMAIN = "prefix-probe-development-v1"
SEEDS = {"FIT": (917100,), "DEV": (917101, 917102, 917103)}
SIZES = (8, 12)
DEPTHS = (2, 4, 8, 16)
REGIMES = ("ordinary", "relay", "biased")
FAMILIES = {"FIT": ("ring",), "DEV": ("triangle_tail", "ring_chord")}
WIRINGS = 4
PAIRS = 5


def _binding(cell):
    return digest(dict(domain=DOMAIN, regime=cell["regime"], contents=source._binding(cell)))


def _both(values):
    return source._freeze(np.repeat(values, 2, axis=0))


def _opposing(log_inputs):
    inputs = np.empty((2*len(log_inputs), 8), dtype=np.float64)
    inputs[::2], inputs[1::2] = log_inputs, -log_inputs
    return source._freeze(inputs)


def _paired(key, wiring, families, pairs):
    """Rows 2i and 2i+1 vary only in the sign of their incoming log table."""
    n, depth = key["n"], key["depth"]
    spins = 2.*_boundary_bits() - 1.
    ordinary = _opposing(.7*spins.T[np.arange(pairs) % 3])
    streams = dict(**key, probe=DOMAIN)
    signs = source._stream(streams, "poles").choice([-1., 1.], size=(pairs, 3))
    poles = _opposing((signs * [.30, .26, .22]) @ spins.T)
    links = source._stream(streams, "links").uniform(.46, .50, (pairs, depth, 3))
    unaries = source._stream(streams, "bias").uniform(.35, .65, (pairs, 3))
    bias = _both((unaries * [1., -1., 1.]) @ spins.T)
    neutral = source._freeze(np.zeros_like(bias))
    # One direct input contact and one hidden contact per output, in order.
    outputs = tuple((u, n+3+i) for i in range(3) for u in (i, i+3))
    for base in source._paired(streams, wiring, families, pairs):
        edges = base["edges"]
        features = base["features"].copy()
        features[:, :, :3] = 0.             # Incoming unary fields.
        features[:, :, n+3:2*n+5] = 0.      # Input pairs and input/hidden links.
        features[:, :, -6::2] = links
        features[:, :, -5::2] = 0.          # Hidden/output links.
        relay = _both(features)
        orders = _both(base["orders"])
        for regime in REGIMES:
            stock = regime == "ordinary"
            cell = dict(**key, family=base["family"], regime=regime,
                        edges=edges if stock else edges[:-6] + outputs,
                        features=_both(base["features"]) if stock else relay,
                        incoming=ordinary if stock else poles, orders=orders,
                        outer=_both(base["outer"]) if stock else bias if regime == "biased" else neutral)
            cell["digest"] = _binding(cell)
            yield cell


def generate(stage):
    if type(stage) is not str or stage not in SEEDS:
        raise ValueError("expected FIT or DEV")
    for seed in SEEDS[stage]:
        for n in SIZES:
            for wiring_id in range(WIRINGS):
                wiring = _wiring(f"{DOMAIN}/{stage}/{wiring_id}", seed, n)
                for depth in DEPTHS:
                    key = dict(seed=seed, stage=stage, n=n, wiring_id=wiring_id,
                               depth=depth, template="triple")
                    yield from _paired(key, wiring, FAMILIES[stage], PAIRS)


def case(cell, i):
    """Return the usual C371 input plus regime-aware pair and case identities."""
    result = source.case(cell, i)
    pair_id = digest(dict(domain=DOMAIN, input=cell["digest"], pair=int(i)//2))
    result.update(regime=cell["regime"], pair_id=pair_id,
                  id=digest(dict(pair=pair_id, side=int(i) % 2)))
    return result
