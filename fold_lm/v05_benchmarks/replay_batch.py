"""V5-B development quality scoring with independent vectorized trajectories.

Use the scalar C371 path for cost measurements. Here only the batch axis is
new. State shifts, port order, signs and structural maps follow C367/C368.
"""
from __future__ import annotations

from itertools import permutations

import numpy as np

from . import c367_scale_kernels as prior
from . import c368_product_kernels as kernels


def _permutations():
    # C364 permute_boundary_table maps new axis j to old axis order[j].
    indices = np.full((3, 3, 3, 8), -1, dtype=np.intp)
    ports = np.arange(8).reshape((2, 2, 2))
    for order in permutations(range(3)):
        indices[order] = ports.transpose(order).ravel()
    indices.setflags(write=False)
    return indices


_PORTS = _permutations()


def _product(plan, rows):
    """C368 positive product, reducing the bond and path axes per case."""
    coeff = np.zeros((len(rows), (plan.n + 1) * len(plan.signs)))
    coeff[:, plan.slots] = rows[:, plan.terms]
    energies = coeff.reshape(-1, len(plan.signs)) @ plan.signs
    energies = energies.reshape(len(rows), plan.n + 1, 64)
    direct, fields = energies[:, 0], energies[:, 1:]
    bonds = rows[:, 2 * plan.n + 5:-6]
    t = np.tanh(bonds.T)
    # Contiguous cases within each vertex. Advanced indexing gives private
    # copies for each edge/path, reused in-place even if a vertex repeats.
    m = np.tanh(fields.transpose(1, 0, 2), order="C")
    left, right = plan.endpoints
    edge = m[left]
    edge *= t[:, :, None]
    edge *= m[right]
    edge += 1.
    i, j, u, v, w = plan.paths
    adjacent = m[u]
    adjacent *= (t[i] * t[j])[:, :, None]
    adjacent *= m[w]
    center = m[v]
    np.square(center, out=center)
    np.subtract(1., center, out=center)
    adjacent *= center
    del center
    adjacent /= edge[i] * edge[j]
    adjacent += 1.
    loops = np.multiply.reduceat(t[plan.cycle_edges], plan.cycle_starts)
    mass = np.exp(direct) * np.cosh(fields).prod(axis=1)
    mass *= (2.**plan.n * np.cosh(bonds).prod(axis=1))[:, None]
    mass *= edge.prod(axis=0) * adjacent.prod(axis=0) * (1. + loops.sum(axis=0))[:, None]
    return mass.reshape(-1, 8, 8)


def _cutset(plan, rows):
    """C367 forest contraction with weights[vertex, case, spin, boundary]."""
    columns = np.ascontiguousarray(rows.T)
    k = plan.n + 3
    end = 2 * plan.n + 5
    free = len(plan.links)
    mass = np.exp(columns[plan.direct,].T @ plan.signs[:len(plan.direct)])
    weights = np.empty((free, len(rows), 2, plan.signs.shape[1]))
    # Use the positive spin slot for the fields before exponentiation.
    fields = weights[:, :, 1]
    np.multiply(plan.links[:, None, :], columns[end-free:end, :, None], out=fields)
    fields += columns[k-free:k, :, None]
    for index, target, sign in plan.contacts:
        fields[target] += columns[index, :, None] * plan.signs[sign]
    np.exp(fields, out=fields)
    np.reciprocal(fields, out=weights[:, :, 0])
    bonds = np.exp(columns[end:-6, :, None, None] * np.array([[1., -1.], [-1., 1.]]))
    for child, parent, edge in plan.core.postorder:
        weights[parent] *= bonds[edge] @ weights[child]
    for root in plan.core.roots:
        mass *= weights[root, :, 0] + weights[root, :, 1]
    return mass.reshape(-1, 8, 8, 2).sum(axis=3)


def run(plan, features, incoming, orders):
    """Return every per-step log table for B tasks on one wiring.

    Inputs have shape (B, depth, width), (B, 8) and (B, depth-1, 3).
    Exterior factors, actions and routing labels are absent from this path.
    """
    if isinstance(plan, kernels._Product):
        compute = _product
    elif isinstance(plan, prior._Cutset):
        compute = _cutset
    else:
        raise ValueError("expected a C368 product or C367 cutset plan")
    rows, q, orders = map(np.asarray, (features, incoming, orders))
    if (rows.ndim != 3 or not rows.size or rows.shape[2] != plan.width
            or rows.dtype.kind not in "iuf" or q.dtype.kind not in "iuf"):
        raise ValueError("expected nonempty real batches with the plan width")
    batch, depth, _ = rows.shape
    rows = np.asarray(rows, dtype=np.float64)
    q = np.asarray(q, dtype=np.float64)
    if q.shape != (batch, 8) or not np.isfinite(q).all() or not np.isfinite(rows).all():
        raise ValueError("expected finite features and eight finite incoming entries per task")
    k = plan.n + 3
    if np.any(np.abs(rows[:, :, :k]) > .6) or np.any(np.abs(rows[:, :, k:]) > .5):
        raise ValueError("field or coupling outside C367 bounds")
    if (orders.shape != (batch, depth - 1, 3) or orders.dtype.kind not in "iu"
            or np.any(orders > 2) or np.any(orders < 0)):
        raise ValueError("expected per-task permutations of three ports")
    indices = _PORTS[orders[..., 0], orders[..., 1], orders[..., 2]]
    if (indices < 0).any():
        raise ValueError("expected three distinct ports")
    outputs = np.empty((batch, depth, 8))
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        for step in range(depth):
            if step:
                q = np.take_along_axis(q, indices[:, step - 1], axis=1)
            shift = q.max(axis=1, keepdims=True)
            with np.errstate(over="ignore"):
                centered = q - shift
            mass = compute(plan, rows[:, step])
            q = np.log((mass @ np.exp(centered)[:, :, None])[:, :, 0]) + shift
            outputs[:, step] = q
    if not np.isfinite(outputs).all():
        raise FloatingPointError("nonfinite trajectory")
    return outputs
