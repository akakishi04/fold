"""V5-B development inputs for teacher-routed HOLD/UPDATE length transfer."""
from __future__ import annotations

from hashlib import sha256
import json

import numpy as np
import torch

from ..v05.condition_task import HOLD, UPDATE, ConditionExamples, authoritative_targets


DOMAIN = "condition-length-v1"
SEEDS = (920101, 920102, 920103)
DEPTHS = (8, 32, 64)
PATTERNS = ("hold", "early", "late", "mixed")
COUNT = 256
VOCAB = 8


def binding(examples: ConditionExamples) -> str:
    """Bind ordered inputs and all trajectory labels, including split shapes."""
    arrays = {}
    for name in ("initial_values", "operations", "candidates", "targets"):
        tensor = getattr(examples, name)
        if tensor.dtype != torch.int64 or tensor.device.type != "cpu":
            raise ValueError("condition bindings require CPU int64 tensors")
        array = np.ascontiguousarray(tensor.numpy(), dtype="<i8")
        arrays[name] = dict(shape=list(array.shape), dtype=array.dtype.str,
                            sha256=sha256(array).hexdigest())
    text = json.dumps(dict(domain=DOMAIN, arrays=arrays), sort_keys=True, separators=(",", ":"))
    return sha256(text.encode("ascii")).hexdigest()


def duplicate_count(examples: ConditionExamples) -> int:
    """Count repeated input rows after their first occurrence within this cell."""
    rows = torch.cat((examples.initial_values[:, None], examples.operations, examples.candidates), dim=1)
    return examples.size - len(np.unique(rows.numpy(), axis=0))


def _cell(seed: int, depth: int, pattern: str) -> ConditionExamples:
    key = f"{DOMAIN}/{seed}/{depth}/{pattern}".encode("ascii")
    rng = np.random.Generator(np.random.PCG64(int(sha256(key).hexdigest(), 16)))
    initial = rng.permutation(np.arange(COUNT, dtype=np.int64) % VOCAB)
    operations = np.full((COUNT, depth), HOLD, dtype=np.int64)
    if pattern == "early":
        operations[:, 0] = UPDATE
    elif pattern == "late":
        operations[:, -1] = UPDATE
    elif pattern == "mixed":
        operations[:, :depth//2] = UPDATE
        operations = rng.permuted(operations, axis=1)
    elif pattern != "hold":
        raise ValueError("unknown condition pattern")

    # A uniform nonzero offset excludes the current value, even at UPDATE.
    # Keep repeated draws so that duplicate_count can audit the original sample.
    candidates = rng.integers(1, VOCAB, size=operations.shape, dtype=np.int64)
    current = initial
    for step in range(depth):
        candidates[:, step] = (current + candidates[:, step]) % VOCAB
        current = np.where(operations[:, step] == UPDATE, candidates[:, step], current)
    args = tuple(map(torch.from_numpy, (initial, operations, candidates)))
    return ConditionExamples(*args, authoritative_targets(*args))


def generate(seed: int):
    """Yield independent (pattern, examples) cells in depth-major order."""
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("unknown condition length development seed")
    for depth in DEPTHS:
        for pattern in PATTERNS:
            yield pattern, _cell(seed, depth, pattern)
