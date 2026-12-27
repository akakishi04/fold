"""Invented V5-B transfer tasks. No imports generate data or touch native files.

Three input and three output ports stay ordered. Only the five hidden names
may change in an equivalence test. A stronger grouping also ignores permutations
within each set of ports, to keep easy port renamings out of transfer probes.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from itertools import permutations, product
import json
from typing import Iterable

import numpy as np

from . import c364_factor_graph as graph
from . import c364_operator_data as queries

Edges = tuple[tuple[int, int], ...]
HIDDEN = (3, 4, 5, 6, 7)
DOMAIN = "invented-v5b-topology-transfer-v1"
CONDITIONS = ("coefficients", "attachment", "core", "both")
# Each digit specifies the input joined to the corresponding hidden variable.
# Each row pairs two wirings. The left wiring occurs during fitting, the right
# wiring is held out. Changing columns preserves every vertex degree.
_WIRING = (("00122", "02102"), ("20210", "21200"), ("10022", "10202"),
           ("20012", "20102"), ("02201", "02210"))
# Two edges are switched. Both hidden degree sequences are (3, 2, 2, 2, 1).
_TRIANGLE = ((3, 4), (4, 5), (3, 6), (3, 5), (6, 7))
_SQUARE = ((3, 4), (4, 5), (3, 6), (3, 7), (5, 6))
_BOUNDARY = ((0, 8), (4, 8), (1, 9), (5, 9), (2, 10), (6, 10))


def _connected(vertices, edges):
    reached = {vertices[0]}
    while True:
        old = len(reached)
        for i, j in edges:
            if i in reached or j in reached:
                reached.update((i, j))
        if old == len(reached):
            return len(reached) == len(vertices)


def validate_edges(edges: Iterable[tuple[int, int]]) -> Edges:
    """Check the exact layout consumed by the two fixed numerical engines."""
    try:
        pairs = tuple(tuple(pair) for pair in edges)
    except TypeError as exc:
        raise ValueError("expected a sequence of edges") from exc
    if len(pairs) != 18 or any(len(pair) != 2 for pair in pairs):
        raise ValueError("expected 18 pairs")
    if any(isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, np.integer))
           for pair in pairs for v in pair):
        raise ValueError("expected integer vertices")
    pairs = tuple((int(i), int(j)) for i, j in pairs)
    if (len(set(pairs)) != 18 or any(not 0 <= i < j < 8 for i, j in pairs[:12])
            or any(not 0 <= i < 8 for i, _ in pairs[12:])
            or tuple(j for _, j in pairs[12:]) != (8, 8, 9, 9, 10, 10)):
        raise ValueError("expected 12 simple internal edges and two edges per output")
    hidden = tuple((i, j) for i, j in pairs[:12] if i >= 3)
    if len(hidden) != 5 or not _connected(HIDDEN, hidden) or not _connected(range(11), pairs):
        raise ValueError("expected a connected graph with a connected unicyclic hidden core")
    return pairs


def _key(edges, exchange_ports, *, omit_core=False):
    internal = [(i, j) for i, j in edges[:12] if not omit_core or i < 3]
    contacts = [i for i, _ in edges[12:]]

    def encodings():
        inputs = permutations((0, 1, 2)) if exchange_ports else [(0, 1, 2)]
        for prefix in inputs:
            for hidden in permutations(HIDDEN):
                p = prefix + hidden
                # Each undirected edge maps injectively to a bit position.
                mask = sum(1 << (8 * min(p[i], p[j]) + max(p[i], p[j])) for i, j in internal)
                ports = tuple((1 << p[i]) | (1 << p[j])
                              for i, j in zip(contacts[::2], contacts[1::2]))
                yield mask, tuple(sorted(ports)) if exchange_ports else ports

    return min(encodings())


def topology_key(edges: Edges, *, exchange_ports: bool = False):
    """Canonical adjacency, ignoring edge order, coefficients and hidden labels."""
    return _key(validate_edges(edges), exchange_ports)


@dataclass(frozen=True, slots=True)
class Layout:
    condition: str
    pair: int
    edges: Edges


def _edges(wiring, core):
    links = tuple((int(v), h) for v, h in zip(wiring, HIDDEN, strict=True))
    return ((0, 1), (1, 2)) + links + core + _BOUNDARY


def layouts() -> tuple[Layout, ...]:
    """Return five matched quartets and reject structural leakage before fitting."""
    seen = {_key(edges, True) for edges in graph.MOTIFS.values()}
    attachments = set()
    result = []
    for pair, (left, right) in enumerate(_WIRING):
        for wiring in (left, right):
            key = _key(_edges(wiring, _TRIANGLE), True, omit_core=True)
            if key in attachments:
                raise ValueError("duplicate attachment up to port renaming")
            attachments.add(key)
        for condition, (core, wiring) in zip(
                CONDITIONS, product((_TRIANGLE, _SQUARE), (left, right)), strict=True):
            edges = validate_edges(_edges(wiring, core))
            key = _key(edges, True)
            if key in seen:
                raise ValueError("reused graph up to port renaming")
            seen.add(key)
            result.append(Layout(condition, pair, edges))
    return tuple(result)


def relabel(edges: Edges, local, hidden_order):
    """Map old hidden names 3..7 to hidden_order, then sort edges with weights."""
    edges = validate_edges(edges)
    order = tuple(hidden_order)
    if (len(order) != 5 or any(type(v) is not int for v in order)
            or set(order) != set(HIDDEN)):
        raise ValueError("expected a permutation of hidden variables")
    values = np.asarray(local)
    if (values.ndim != 2 or values.shape[1] != 26 or values.dtype.kind not in "iuf"
            or not np.isfinite(values).all()):
        raise ValueError("expected finite local rows")
    p = (0, 1, 2) + order + graph.BOUNDARY
    remapped = [tuple(sorted((p[i], p[j]))) for i, j in edges]
    indices = sorted(range(18), key=lambda i: remapped[i][::-1])
    out = np.empty_like(values)
    out[:, p[:8]] = values[:, :8]
    out[:, 8:] = values[:, [8 + i for i in indices]]
    return validate_edges(remapped[i] for i in indices), out


def _stream(*parts):
    key = json.dumps([DOMAIN, *parts], separators=(",", ":")).encode("ascii")
    return np.random.Generator(np.random.PCG64(int.from_bytes(sha256(key).digest(), "big")))


def _features(rng, n):
    rows = rng.uniform(-1., 1., (n, 26))
    rows[:, :8] *= 0.6
    rows[:, 8:] *= 0.5
    return rows


def fitting_rows(layout: Layout) -> np.ndarray:
    """Only the five designated triangle layouts receive teacher inputs."""
    if (layout.condition != "coefficients" or type(layout.pair) is not int
            or not 0 <= layout.pair < len(_WIRING)
            or validate_edges(layout.edges) != _edges(_WIRING[layout.pair][0], _TRIANGLE)):
        raise ValueError("unknown training layout")
    return _features(_stream("fit", layout.pair), 64)


@dataclass(frozen=True, slots=True, eq=False)
class Query:
    key: str
    local: np.ndarray
    incoming: np.ndarray
    orders: tuple[tuple[int, int, int], ...]
    exterior: np.ndarray


def queries_for_pair(pair: int):
    """The same numeric slots, link order and exterior serve all four layouts."""
    if type(pair) is not int or not 0 <= pair < len(_WIRING):
        raise ValueError("unknown wiring pair")
    templates = ("pair_cycle", "triple", "concentrated")
    for depth, template, index in product((1, 2, 4), templates, range(8)):
        key = f"{pair}/{depth}/{template}/{index}"
        rng = _stream("probe", key)
        local = _features(rng, depth)
        incoming = rng.uniform(-0.8, 0.8, 8)
        # Balance all six axis orders at each link across 24 cases per depth.
        offset = templates.index(template) * 8 + index + pair
        orders = tuple(queries.PORT_PERMUTATIONS[(offset + i) % 6] for i in range(depth - 1))
        outer = queries.outer_log_factor(DOMAIN, "probe", key, template, index)
        for array in (local, incoming, outer):
            array.setflags(write=False)
        yield Query(key, local, incoming, orders, outer)
