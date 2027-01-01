"""V5-B finite response of an eight-state chain to reversing its input field."""
from __future__ import annotations

import numpy as np

from .c364_operator_data import _boundary_bits
from .replay_batch import _PORTS


def _update(w, z):
    # If u and u+d are the two input distributions, w=T u and z=T d,
    # subtract the two normalized outputs algebraically before rounding.
    total = w.sum(axis=1, keepdims=True)
    change = z.sum(axis=1, keepdims=True)
    if np.any(total <= 0) or np.any(total+change <= 0):
        raise FloatingPointError("response lost positive mass")
    baseline = w/total
    return baseline, (z-baseline*change)/(total+change)


def propagate(transfer, incoming, orders, outer):
    """Return p(q)-p(-q) on eight states and the three bit-one marginals.

    Positive matrices have axes (pair, step, output, input). Orders between
    steps give the old axis used by each new port. The two boundary vectors
    are log weights, with identical exterior factors in both passes.
    """
    matrices, q, e, order = map(np.asarray, (transfer, incoming, outer, orders))
    if (matrices.ndim != 4 or not matrices.size or matrices.shape[2:] != (8, 8)
            or matrices.shape[1] > 64 or any(a.dtype.kind not in "iuf" for a in (matrices, q, e))):
        raise ValueError("expected a batch of 1 to 64 positive real matrices")
    batch, depth = matrices.shape[:2]
    matrices, q, e = (a.astype(np.float64, copy=False) for a in (matrices, q, e))
    if (q.shape != (batch, 8) or e.shape != q.shape or (matrices <= 0).any()
            or not all(np.isfinite(a).all() for a in (matrices, q, e))):
        raise ValueError("invalid response matrices or log weights")
    if (order.shape != (batch, depth-1, 3) or order.dtype.kind not in "iu"
            or np.any(order < 0) or np.any(order > 2)):
        raise ValueError("invalid response port indices")
    indices = _PORTS[order[..., 0], order[..., 1], order[..., 2]]
    if (indices < 0).any():
        raise ValueError("repeated response port")
    with np.errstate(over="raise", invalid="raise", divide="raise", under="raise"):
        centered = q - (.5*q.max(axis=1, keepdims=True)+.5*q.min(axis=1, keepdims=True))
        u, v = np.exp(-centered), np.exp(centered)
        u /= u.sum(axis=1, keepdims=True)
        d = v/v.sum(axis=1, keepdims=True)-u
        small = np.max(np.abs(centered), axis=1) < 1.
        if np.any(small):
            h = centered[small]
            u[small], d[small] = _update(np.exp(-h), 2.*np.sinh(h))
        for step in range(depth):
            if step:
                idx = indices[:, step-1]
                u = np.take_along_axis(u, idx, axis=1)
                d = np.take_along_axis(d, idx, axis=1)
            matrix = matrices[:, step]
            u, d = _update((matrix @ u[..., None])[..., 0], (matrix @ d[..., None])[..., 0])
        factor = np.exp(e-e.max(axis=1, keepdims=True))
        _, d = _update(factor*u, factor*d)
        response = np.column_stack((d, d @ _boundary_bits()))
    if not np.isfinite(response).all():
        raise FloatingPointError("nonfinite response")
    return response
