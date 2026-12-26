"""V5-B C366. Fixed positive transfer approximations for ring_chords.

At each of the 64 assignments of the boundary and incoming spins, the five
remaining spins form one cycle. Both arms approximate its log partition.
The incoming factor is contracted over its own three internal variables.
Only signs and feature positions are compiled. Numerical kernels have no cache.
"""
from __future__ import annotations

from itertools import product

import numpy as np


ARMS = ("cluster1", "cluster2")
_TABLE_SHAPE = (26, 6, 64)
_CYCLE = (11, 12, 13, 14, 19)
_NEXT = (1, 2, 3, 4, 0)
_SECOND = (2, 3, 4, 0, 1)


def storage_record():
    """Numeric array sizes exclude object overhead and temporary work arrays."""
    return dict(learned_parameters=0, feature_dependent_cache_bytes=0,
                assignment_map_shape=list(_TABLE_SHAPE),
                assignment_map_bytes_per_plan=26 * 6 * 64 * 8,
                log_kernel_bytes_per_row=8 * 8 * 8, output_bytes_per_row=8 * 8,
                dtype="float64", scope="array payloads only, excluding temporary arrays")


def specification():
    return dict(schema="fold-c366-positive-transfer-v1", motif="ring_chords",
                arms=list(ARMS), incoming=[0, 1, 2], boundary=[8, 9, 10],
                hidden_cycle=[3, 4, 5, 6, 7], cycle_feature_indices=list(_CYCLE),
                unary_abs_max=0.6, coupling_abs_max=0.5,
                assignment_order="000 to 111, bit zero has spin -1",
                kernel_axes=["batch", "boundary", "incoming"],
                cluster1="independent spins and isolated-edge factors",
                cluster2="cluster1 plus adjacent two-edge ratios and log1p loop term",
                contraction="logsumexp over all eight incoming states",
                storage=storage_record())


def compile_tables():
    """Build a private, immutable sign map in each candidate's setup interval.

    The first output row is energy C of terms involving only fixed spins.
    The next five rows give the effective fields on spins 3, 4, 5, 6, 7.
    Feature indices match the ordered C364 ring_chords edge list.
    """
    signs = np.zeros(_TABLE_SHAPE, dtype=np.float64)
    for j, (b0, b1, b2, x0, x1, x2) in enumerate(product((-1, 1), repeat=6)):
        signs[:3, 0, j] = (x0, x1, x2)
        signs[8:10, 0, j] = (x0 * x1, x1 * x2)
        signs[20:26:2, 0, j] = (x0 * b0, x1 * b1, x2 * b2)
        for i in range(5):
            signs[3 + i, 1 + i, j] = 1
        signs[10, 1, j] = x2
        signs[16, 2, j], signs[21, 2, j] = x0, b0
        signs[17, 3, j], signs[23, 3, j] = x1, b1
        signs[18, 4, j], signs[25, 4, j] = x2, b2
        signs[15, 5, j] = x0
    return np.frombuffer(signs.tobytes(), dtype=np.float64).reshape(_TABLE_SHAPE)


def _matrix(values, width):
    raw = np.asarray(values)
    if raw.dtype.kind not in "iuf" or raw.ndim != 2 or raw.shape[1] != width:
        raise ValueError(f"expected a real matrix of shape (batch, {width})")
    return np.asarray(raw, dtype=np.float64)


def log_kernel(local26, arm, tables=None):
    """Build the (batch, boundary, incoming) log kernel without incoming weights.

    Pass the result of compile_tables() in timed runs. A standalone call
    without tables builds its own map. No data-dependent fitting is performed.
    """
    if type(arm) is not str or arm not in ARMS:
        raise ValueError("unknown positive transfer arm")
    local = _matrix(local26, 26)
    if not (np.all(np.abs(local[:, :8]) <= 0.6) and np.all(np.abs(local[:, 8:]) <= 0.5)):
        raise ValueError("local fields and couplings must be finite and inside the registered bounds")
    if tables is None:
        tables = compile_tables()
    if (type(tables) is not np.ndarray or tables.shape != _TABLE_SHAPE
            or tables.dtype != np.float64 or tables.flags.writeable):
        raise ValueError("expected immutable compiled sign map")

    conditioned = np.einsum("nf,fij->nij", local, tables)
    direct, fields = conditioned[:, 0], conditioned[:, 1:]
    edges = local[:, _CYCLE, None]
    m, t = np.tanh(fields), np.tanh(edges)
    # |H| <= 1.6 and |J| <= 0.5 keep the five-factor products bounded.
    # Each isolated edge contributes E[1+t_i s_i s_{i+1}] under independent fields.
    a = 1.0 + t * m * m[:, _NEXT]
    log_k = (direct + np.log((2.0 * np.cosh(fields)).prod(axis=1))
             + np.log(np.cosh(edges).prod(axis=1)) + np.log(a.prod(axis=1)))
    if arm == "cluster2":
        # Shared spin s_{i+1} squares to one in the product of two incident edges.
        # B/(A_i A_{i+1}) corrects the independent-edge approximation.
        a_next = a[:, _NEXT]
        b = a + a_next - 1.0 + t * t[:, _NEXT] * m * m[:, _SECOND]
        loop = t.prod(axis=1) * (1.0 - m * m).prod(axis=1)
        log_k += np.log((b / (a * a_next)).prod(axis=1)) + np.log1p(loop)
    if not np.isfinite(log_k).all():
        raise ValueError("nonfinite transfer kernel")
    return log_k.reshape(len(local), 8, 8)


def predict(features, arm, tables=None):
    """Return unnormalized log weights in boundary assignment order."""
    x = _matrix(features, 34)
    incoming = x[:, None, 26:]
    if not np.isfinite(incoming).all():
        raise ValueError("nonfinite incoming log weights")
    kernel = log_kernel(x[:, :26], arm, tables)
    output = np.logaddexp.reduce(kernel + incoming, axis=2)
    if not np.isfinite(output).all():
        raise ValueError("nonfinite transfer output")
    return output
