"""Synthetic TRAIN labels and separate observable views for one optional check."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from fold_lm.v05_benchmarks import check_actions as actions, check_worlds, check_value
from fold_lm.v05_benchmarks.unseen_scope import Layout
from tools import formation_bank_data as data
from tools.revision_development import binding, logic


ORDINARY = data.prior.KINDS
EXTRA = (*data.raw.KINDS, "twin", *check_worlds.KINDS)
SIBLINGS = ("twin", *check_worlds.KINDS)


@dataclass
class Example:
    table: int
    kind: str
    v: check_value.View
    labels: np.ndarray
    digest: str


def teacher(v, labels):
    """Absolute number of correct cells gained by conditional or blind actions."""
    conditional = actions.targets(v.bits, v.symbols, labels)
    diff = v.bits*(1-2*labels)
    passive = np.column_stack((np.full(16, diff.sum()), (v.symbols[:, None] == v.symbols[None]) @ diff))
    passive[v.bits == 0] = 0
    return np.stack((conditional, passive.astype(np.float32)))


def worlds(seed, repeat, family, base, blocks, training):
    yield from data.conditions(seed, repeat, family, base, blocks, training)
    if not training:
        yield from check_worlds.stress(seed, repeat, family, base, blocks)


def dataset(seeds, training, exclude=()):
    seen = set(exclude)
    tables, samples = [], []
    for seed in seeds:
        for repeat, family, observed, base, blocks in data.data.generate(seed):
            if (family == data.prior.HOLDOUT) == training:
                continue
            key = binding(observed)
            if key in seen:
                raise ValueError("reused layout")
            seen.add(key)
            prior, info = logic.infer(observed)
            table = dict(seed=seed, repeat=repeat, family=family, visible=key,
                         inference=info, answered=prior is not None)
            tables.append(table)
            if prior is None:
                continue
            table.update(proposal=binding(prior), base_errors=int((prior != base).sum()))
            layout = Layout(observed, prior)
            order = data.data.rng(seed, repeat, family, "check-value-v1").permutation(16)
            identities = {}
            for kind, truth in worlds(seed, repeat, family, base, blocks, training):
                facts = data.disclose(observed, truth, data.data.plan(blocks), 20)
                v = check_value.view(layout, facts, order)
                ix = tuple(v.coords.T)
                labels = (truth[ix] != v.symbols).astype(np.int64)
                if (not (facts[ix] < 0).all() or
                        not np.array_equal(np.where(labels, layout.alt[(layout.encode(facts) < 0).all(1)].ravel(),
                                                    v.symbols), truth[ix])):
                    raise ValueError("invalid target")
                digest = binding(facts, v.x, v.coords, v.symbols, v.order, v.bits, v.guarded)
                if kind in SIBLINGS and digest != identities["symbol"]:
                    raise ValueError("distinguishable counterfactual")
                identities[kind] = digest
                samples.append(Example(len(tables)-1, kind, v, labels, digest))
            if tuple(identities) != (ORDINARY if training else ORDINARY+EXTRA):
                raise ValueError("condition coverage")
    expected = {(s, r, f) for s in seeds for r in range(data.data.REPEATS)
                for f in data.data.FAMILIES if (f == data.prior.HOLDOUT) != training}
    if len(tables) != len(expected) or {(t["seed"], t["repeat"], t["family"]) for t in tables} != expected:
        raise ValueError("layout coverage")
    return tables, samples


def training_arrays(samples):
    if any(row.kind not in ORDINARY for row in samples):
        raise ValueError("stress data in training")
    pairs = [(s.v.x[s.v.bits == 1], teacher(s.v, s.labels)[:, s.v.bits == 1])
             for s in samples if s.v.bits.any()]
    return np.concatenate([x for x, _ in pairs]), np.concatenate([y for _, y in pairs], axis=1)
