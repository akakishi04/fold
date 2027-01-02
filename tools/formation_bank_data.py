"""V5-B common split builder. Truth is restricted to targets and scorers."""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import torch

from fold_lm.v05_benchmarks import formation_inputs as raw, unseen_inputs as data
from fold_lm.v05_benchmarks import selective_identity as logic
from fold_lm.v05_benchmarks.unseen_scope import Layout
from fold_lm.v05_benchmarks.unseen_features import features
from tools import unseen_learning as prior
from tools.revision_development import binding
from tools.unseen_development import disclose
from tools.formation_limits import limits

KINDS = (*prior.KINDS, *raw.KINDS, "twin")
REGIONS = ("all", "three", "one", "zero")


@dataclass
class Split:
    tables: list
    rows: list
    events: torch.Tensor
    queries: torch.Tensor
    hand: torch.Tensor
    y: torch.Tensor
    count: np.ndarray
    digest: str


def example(model, facts, truth, blocks):
    events, queries, coords = raw.pack(model, facts)
    addresses, hand = features(model, facts)
    ix = tuple(coords.T)
    if (not np.array_equal(addresses, coords) or not np.all(facts[ix] < 0)
            or len(np.unique(np.concatenate((events[:, :2], coords)), axis=0)) != 64):
        raise ValueError("malformed queries or leaked observations")
    labels = (truth[ix] != queries[:, 2]).astype(np.int64)
    if not np.array_equal(np.where(labels, queries[:, 3], queries[:, 2]), truth[ix]):
        raise ValueError("unexpected label")
    counts = np.zeros_like(facts)
    gaps = facts[tuple(blocks.transpose(2, 0, 1))] >= 0
    counts[tuple(blocks.transpose(2, 0, 1))] = gaps.sum(1)[:, None]
    count = counts[ix]
    if np.bincount(count, minlength=4).tolist() != [16, 24, 0, 4]:
        raise ValueError("unexpected exposure counts")
    return events, queries, hand, labels, count


def conditions(seed, repeat, family, base, blocks, training):
    yield from prior.cases(seed, repeat, family, base, blocks, False)
    if not training:
        yield from raw.novel(seed, repeat, family, base, blocks)
        yield next(pair for pair in prior.symbol.worlds(seed, repeat, family, base, blocks)
                   if pair[0] == "twin")


def dataset(seeds, training, exclude=()):
    tables, rows, records = [], [], []
    seen = set(exclude)
    for seed in seeds:
        for repeat, family, observed, base, blocks in data.generate(seed):
            if (family == prior.HOLDOUT) == training:
                continue
            visible = binding(observed)
            if visible in seen:
                raise ValueError("duplicate visible table")
            seen.add(visible)
            plan = data.plan(blocks)
            proposal, info = logic.infer(observed)
            table = dict(seed=seed, repeat=repeat, family=family, visible=visible,
                         layout=binding(base, blocks, plan), inference=info, answered=proposal is not None)
            tables.append(table)
            if proposal is None:
                continue
            table.update(base_errors=int((proposal != base).sum()), proposal=binding(proposal))
            model = Layout(observed, proposal)
            conditions_seen = {}
            for kind, truth in conditions(seed, repeat, family, base, blocks, training):
                facts = disclose(observed, truth, plan, prior.BUDGET)
                record = example(model, facts, truth, blocks)
                events, queries, hand, y, count = record
                marker = binding(events, queries, hand)
                if kind == "twin" and marker != conditions_seen["symbol"]:
                    raise ValueError("distinguishable twins")
                conditions_seen[kind] = marker
                row = dict(table=len(tables)-1, kind=kind, input=marker, target=binding(truth, y, count))
                if not training:
                    row.update(limits=limits(events, queries, y))
                rows.append(row)
                records.append(record)
            if tuple(conditions_seen) != (prior.KINDS if training else KINDS):
                raise ValueError("missing conditions")
    expected = {(s, r, f) for s in seeds for r in range(data.REPEATS)
                for f in data.FAMILIES if (f == prior.HOLDOUT) != training}
    if (len(tables) != len(expected) or {(t["seed"], t["repeat"], t["family"]) for t in tables} != expected):
        raise ValueError("missing layouts")
    arrays = [np.stack(items) for items in zip(*records, strict=True)]
    events, queries, hand, labels, count = arrays
    return Split(tables, rows, torch.from_numpy(events), torch.from_numpy(queries),
                 prior.tensor(hand), torch.from_numpy(labels), count, binding(*arrays))


def score(y, pred, count):
    if y.shape != (44,) or pred.shape != y.shape or not np.isin(pred, [0, 1]).all():
        raise ValueError("invalid decision vector")
    out = {}
    for name, c in zip(REGIONS, (None, 3, 1, 0), strict=True):
        mask = count >= 0 if c is None else count == c
        out[name] = dict(total=int(mask.sum()), right=int(((y == pred) & mask).sum()),
                         recovered=int(((y == 1) & (pred == 1) & mask).sum()),
                         damaged=int(((y == 0) & (pred == 1) & mask).sum()))
    return out
