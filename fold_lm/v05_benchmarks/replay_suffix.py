"""V5-B development. Reuse the product prefix and redo one terminal step.

The cutset contraction is exact conditional on the approximate prefix.
Use a complete cutset trajectory as the independent scoring reference.
"""
from __future__ import annotations

import numpy as np

from . import c364_factor_graph as graph
from . import c367_scale_kernels as kernels
from . import c371_route_experiment as replay
from . import replay_batch


def _require_cutset(cutset, depth):
    if not isinstance(cutset, kernels._Cutset) or depth < 2:
        raise ValueError("expected a cutset plan and at least two steps")


def scalar(case, proposal, cutset):
    """Return a C371 trajectory with the same prefix and one new output."""
    rows, orders = case["features"], case["permutations"]
    depth = len(rows)
    _require_cutset(cutset, depth)
    outputs = proposal["outputs"]
    if len(outputs) != depth or len(orders) != depth - 1:
        raise ValueError("proposal and port orders must cover this trajectory")
    q = graph.permute_boundary_table([outputs[-2]], orders[-1])[0]
    tail = replay._trajectory(dict(incoming=q, features=rows[-1:], permutations=[],
                                  outer=case["outer"]), cutset)
    tail["outputs"] = [*outputs[:-1], *tail["outputs"]]
    return tail


def batch(cell, proposal_outputs, cutset):
    """Return terminal log tables for a batch sharing one cutset plan."""
    rows, orders = np.asarray(cell["features"]), np.asarray(cell["orders"])
    outputs = np.asarray(proposal_outputs)
    if rows.ndim != 3 or not len(rows):
        raise ValueError("expected nonempty trajectories")
    count, depth, _ = rows.shape
    _require_cutset(cutset, depth)
    if outputs.shape != (count, depth, 8) or orders.shape != (count, depth - 1, 3):
        raise ValueError("proposal and port orders must cover these trajectories")
    last = orders[:, -1]
    if last.dtype.kind not in "iu" or np.any(last < 0) or np.any(last > 2):
        raise ValueError("invalid terminal port order")
    indices = replay_batch._PORTS[tuple(last.T)]
    if np.any(indices < 0):
        raise ValueError("expected a permutation of the three terminal ports")
    q = np.take_along_axis(outputs[:, -2], indices, axis=1)
    return replay_batch.run(cutset, rows[:, -1:], q, orders[:, :0])[:, 0]
