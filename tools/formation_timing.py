"""Single-table V5-B prediction times, starting with a layout and disclosed facts."""
from __future__ import annotations

from time import perf_counter_ns

import numpy as np
import torch

from fold_lm.v05_benchmarks.formation_inputs import pack
from fold_lm.v05_benchmarks.formation_links import links
from fold_lm.v05_benchmarks.unseen_features import features
from tools.unseen_learning import tensor


@torch.inference_mode()
def predict(model, mode, layout, facts, holes):
    """Time all per-table feature and link construction, through CPU decisions."""
    if mode not in ("bank", "pair", "grid", "hand"):
        raise ValueError("unknown timing mode")
    if (not isinstance(holes, np.ndarray) or holes.dtype != np.bool_ or holes.shape != (32, 32)
            or not np.array_equal(holes, layout.initial < 0)):
        raise ValueError("expected the initial table mask")
    start = perf_counter_ns()
    if mode == "hand":
        _, raw = features(layout, facts)
        x = tensor(raw)
        packed = formed = perf_counter_ns()
        scores = model(x)
    else:
        events, queries, _ = pack(layout, facts)
        context = torch.from_numpy(events).unsqueeze(0)
        reads = torch.from_numpy(queries).unsqueeze(0)
        if mode != "bank":
            mask = torch.from_numpy(holes).unsqueeze(0) if mode == "grid" else None
            context, reads = links(context, reads, mask)
        packed = perf_counter_ns()
        state = model.form(context)
        formed = perf_counter_ns()
        scores = model.answer(state, reads)[0]
    if scores.shape != (44, 2) or not torch.isfinite(scores).all():
        raise ValueError("expected 44 finite binary logit pairs")
    bits = scores.argmax(-1).numpy()
    end = perf_counter_ns()
    return bits, dict(pack=packed-start, form=formed-packed, answer=end-formed)


def measure(arms, layout, facts, holes, offset):
    """Rotate the arm order, then reverse it. Keep both timing records."""
    if not arms or type(offset) is not int:
        raise ValueError("expected timing arms and an integer offset")
    order = list(arms)
    k = offset % len(order)
    order = order[k:]+order[:k]
    result = {}
    for name in order+order[::-1]:
        model, mode = arms[name]
        bits, ns = predict(model, mode, layout, facts, holes)
        row = result.setdefault(name, dict(bits=bits, ns=[]))
        if not np.array_equal(row["bits"], bits):
            raise ValueError("inconsistent predictions across timing passes")
        row["ns"].append(ns)
    return result
