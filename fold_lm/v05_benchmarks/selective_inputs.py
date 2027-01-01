"""V5-B teacher-routed two-slot operations and matched initial-state probes."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json

import numpy as np
import torch


DOMAIN = "selective-inputs-v1"
HOLD, SET, SUB = 0, 1, 2
VOCAB = 8
SEEDS = (921101, 921202, 921303)
DEPTHS = (8, 32, 64)
PATTERNS = ("write", "mixed", "chain", "delay")
STREAMS = 8
STARTS = VOCAB**2
COUNT = STREAMS * STARTS


@dataclass(frozen=True)
class Examples:
    initial: torch.Tensor
    ops: torch.Tensor
    dest: torch.Tensor
    values: torch.Tensor
    targets: torch.Tensor

    @property
    def size(self) -> int:
        return self.initial.shape[0]


def _check(x, limit):
    if not isinstance(x, torch.Tensor) or x.dtype != torch.long or x.device.type != "cpu":
        raise ValueError("expected CPU int64 tensors")
    if not x.numel() or torch.any(x < 0) or torch.any(x >= limit):
        raise ValueError("empty tensor or invalid symbol")


def oracle(initial, ops, dest, values):
    """All states including the initial pair. SUB reads both pre-event slots."""
    for tensor, limit in ((initial, VOCAB), (ops, 3), (dest, 2), (values, VOCAB)):
        _check(tensor, limit)
    if (ops.ndim != 2 or ops.shape != dest.shape or ops.shape != values.shape
            or initial.shape != (ops.shape[0], 2)):
        raise ValueError("expected [batch,2] starts and matching [batch,steps] events")
    current = initial
    history = [current]
    for step in range(ops.shape[1]):
        slot = dest[:, step:step+1]
        op = ops[:, step:step+1]
        own = current.gather(1, slot)
        difference = (own - current.gather(1, 1-slot)) % VOCAB
        update = torch.where(op == SUB, difference, values[:, step:step+1])
        current = current.scatter(1, slot, torch.where(op == HOLD, own, update))
        history.append(current)
    return torch.stack(history, dim=1)


def binding(data: Examples) -> str:
    """Hash the complete ordered tensor payload including trajectory labels."""
    arrays = {}
    for name in ("initial", "ops", "dest", "values", "targets"):
        tensor = getattr(data, name)
        if tensor.dtype != torch.long or tensor.device.type != "cpu":
            raise ValueError("bindings require CPU int64 tensors")
        x = np.ascontiguousarray(tensor.numpy(), dtype="<i8")
        arrays[name] = dict(shape=list(x.shape), dtype=x.dtype.str, sha256=sha256(x).hexdigest())
    payload = json.dumps(dict(domain=DOMAIN, arrays=arrays), sort_keys=True, separators=(",", ":"))
    return sha256(payload.encode("ascii")).hexdigest()


def _rng(seed, label):
    key = f"{DOMAIN}/{seed}/{label}".encode("ascii")
    return np.random.Generator(np.random.PCG64(int(sha256(key).hexdigest(), 16)))


def _examples(*arrays):
    args = tuple(torch.from_numpy(np.ascontiguousarray(x, dtype=np.int64)) for x in arrays)
    return Examples(*args, oracle(*args))


def _short(seed, label, count, excluded):
    # Each integer encodes two initial symbols and four independent commands
    # (operation, destination, candidate). Ignore only exact input duplicates.
    radix = 3*2*VOCAB
    rng = _rng(seed, label)
    selected = []
    for code in rng.integers(STARTS*radix**4, size=count+128, dtype=np.int64).tolist():
        if code not in excluded:
            excluded.add(code)
            selected.append(code)
            if len(selected) == count:
                break
    if len(selected) != count:
        raise ValueError("short input sampling budget exhausted")
    codes = np.asarray(selected)
    initial = codes[:, None] // (radix**4 * np.array([VOCAB, 1])) % VOCAB
    commands = codes[:, None] // (radix**np.arange(3, -1, -1)) % radix
    return _examples(initial, commands // (2*VOCAB), commands // VOCAB % 2, commands % VOCAB)


def training(seed):
    """Reconstruct earlier exclusions locally so call order cannot affect splits."""
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("unknown selective development seed")
    excluded = set()
    for key in SEEDS:
        train = _short(key, "fit", 4096, excluded)
        short = _short(key, "short", 1024, excluded)
        if key == seed:
            return train, short


def _cell(seed, depth, pattern):
    rng = _rng(seed, f"long/{depth}/{pattern}")
    ops = np.full((STREAMS, depth), HOLD, dtype=np.int64)
    if pattern == "write":
        ops[:, :depth//2] = SET
    elif pattern == "mixed":
        ops[:, :depth//2] = SUB
        ops[:, depth//2:3*depth//4] = SET
    elif pattern == "chain":
        ops.fill(SUB)
    elif pattern == "delay":
        ops[:, 0] = SUB
    else:
        raise ValueError("unknown selective pattern")
    if pattern in ("write", "mixed"):
        ops = rng.permuted(ops, axis=1)
    dest = rng.integers(2, size=ops.shape, dtype=np.int64)
    values = rng.integers(VOCAB, size=ops.shape, dtype=np.int64)
    if len(np.unique(np.column_stack((ops, dest, values)), axis=0)) != STREAMS:
        raise ValueError("repeated command stream")
    starts = np.arange(STARTS)
    initial = np.tile(np.column_stack((starts // VOCAB, starts % VOCAB)), (STREAMS, 1))
    return _examples(initial, *(x.repeat(STARTS, axis=0) for x in (ops, dest, values)))


def generate(seed):
    """Eight command streams per cell, each with all 64 starts in lexical order."""
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("unknown selective development seed")
    for depth in DEPTHS:
        for pattern in PATTERNS:
            yield pattern, _cell(seed, depth, pattern)
