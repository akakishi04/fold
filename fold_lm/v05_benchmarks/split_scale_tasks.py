"""Invented V5-B development inputs for separating scale and state contrasts.

The four conditions in each quartet share numeric slots. Both hidden cores
contain the same triangle. Moving one leaf changes the hidden degree sequence
while keeping the cycle, number of edges and output contacts fixed.
"""
from __future__ import annotations

from hashlib import sha256
from itertools import product
import json

import numpy as np

from . import c364_factor_graph as graph
from . import c364_operator_data as queries
from . import topology_tasks as previous
from .topology_tasks import CONDITIONS, HIDDEN, Layout, Query, _features, _key, validate_edges

DOMAIN = "invented-v5b-split-scale-v1"
_WIRING = (("00212", "12020"), ("01220", "22001"), ("02021", "12200"),
           ("12002", "00221"), ("22100", "01022"))
_CORE_A = ((3, 4), (4, 5), (3, 5), (3, 6), (3, 7))
_CORE_B = ((3, 4), (4, 5), (3, 5), (3, 6), (4, 7))
_BOUNDARY = ((3, 8), (4, 8), (0, 9), (5, 9), (1, 10), (6, 10))


def _edges(wiring, core):
    links = tuple((int(v), h) for v, h in zip(wiring, HIDDEN, strict=True))
    return ((0, 1), (1, 2)) + links + core + _BOUNDARY


def layouts() -> tuple[Layout, ...]:
    """Exclude prior graphs and wirings even after hidden and port renaming."""
    prior = tuple(graph.MOTIFS.values()) + tuple(g.edges for g in previous.layouts())
    seen = {_key(edges, True) for edges in prior}
    attachments = {_key(edges, True, omit_core=True) for edges in prior}
    result = []
    for pair, wirings in enumerate(_WIRING):
        for condition, (core, wiring) in zip(
                CONDITIONS, product((_CORE_A, _CORE_B), wirings), strict=True):
            edges = validate_edges(_edges(wiring, core))
            key = _key(edges, True)
            if key in seen:
                raise ValueError("reused graph up to port renaming")
            seen.add(key)
            # Each attachment is intentionally reused once with the other core.
            if core == _CORE_A:
                attachment = _key(edges, True, omit_core=True)
                if attachment in attachments:
                    raise ValueError("reused attachment up to port renaming")
                attachments.add(attachment)
            result.append(Layout(condition, pair, edges))
    return tuple(result)


def _stream(*parts):
    key = json.dumps([DOMAIN, *parts], separators=(",", ":")).encode("ascii")
    return np.random.Generator(np.random.PCG64(int.from_bytes(sha256(key).digest(), "big")))


def fitting_rows(layout: Layout) -> np.ndarray:
    """Only the five left wirings on core A receive fitting inputs."""
    if (not isinstance(layout, Layout) or layout.condition != "coefficients"
            or type(layout.pair) is not int or not 0 <= layout.pair < len(_WIRING)
            or validate_edges(layout.edges) != _edges(_WIRING[layout.pair][0], _CORE_A)):
        raise ValueError("unknown training layout")
    return _features(_stream("fit", layout.pair), 64)


def queries_for_pair(pair: int):
    """Keep the previous depth, exterior template and axis-order schedule."""
    if type(pair) is not int or not 0 <= pair < len(_WIRING):
        raise ValueError("unknown wiring pair")
    templates = ("pair_cycle", "triple", "concentrated")
    for depth, template, index in product((1, 2, 4), templates, range(8)):
        key = f"{pair}/{depth}/{template}/{index}"
        rng = _stream("probe", key)
        local = _features(rng, depth)
        incoming = rng.uniform(-0.8, 0.8, 8)
        offset = templates.index(template) * 8 + index + pair
        orders = tuple(queries.PORT_PERMUTATIONS[(offset + i) % 6] for i in range(depth - 1))
        # Random exteriors use the new domain. The eight concentrated tables
        # are fixed by the favored assignment, independently of any RNG.
        exterior = queries.outer_log_factor(DOMAIN, "probe", key, template, index)
        for array in (local, incoming, exterior):
            array.setflags(write=False)
        yield Query(key, local, incoming, orders, exterior)
