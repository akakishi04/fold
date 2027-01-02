"""V5-B ordered composition cases with a single public view per hidden-world family."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from fold_lm.v05_benchmarks import check_value, check_worlds, unseen_inputs, unseen_symbol_inputs
from fold_lm.v05_benchmarks.unseen_scope import Layout
from tools import check_examples
from tools.revision_development import binding, logic


KINDS = ("symbol", "twin", *check_worlds.KINDS)


@dataclass(frozen=True)
class Case:
    """Expose only v to the policy. Remaining fields belong to the scorer and replay."""
    v: check_value.View
    labels: dict[str, np.ndarray]
    layout: Layout
    facts: np.ndarray
    truths: dict[str, np.ndarray]


def _case(seed, repeat, family, observed, prior, base, blocks):
    args = seed, repeat, family, base, blocks
    truths = {k: a for k, a in unseen_symbol_inputs.worlds(*args) if k in ("symbol", "twin")}
    truths.update(check_worlds.stress(*args))
    if tuple(truths) != KINDS:
        raise ValueError("incomplete hidden worlds")
    layout = Layout(observed, prior)
    facts = check_examples.data.disclose(observed, truths["symbol"], unseen_inputs.plan(blocks), 20)
    order = unseen_inputs.rng(seed, repeat, family, "stream-order-v1").permutation(16)
    v = check_value.view(layout, facts, order)
    ix = tuple(v.coords.T)
    known = facts >= 0
    empty = (layout.encode(facts) < 0).all(axis=1)
    if known[ix].any() or not np.array_equal(v.coords, layout.coords[empty].reshape(16, 2)):
        raise ValueError("invalid untouched addresses")
    alt = layout.alt[empty].ravel()
    labels = {}
    for kind, truth in truths.items():
        if truth.shape != facts.shape or not np.array_equal(truth[known], facts[known]):
            raise ValueError("a hidden world changed public evidence")
        # Validate all original holes, including those outside the sixteen targets.
        if (layout.encode(truth) < 0).any():
            raise ValueError("incomplete truth")
        flips = (truth[ix] != v.symbols).astype(np.int64)
        if not np.array_equal(np.where(flips, alt, v.symbols), truth[ix]):
            raise ValueError("nonbinary target")
        labels[kind] = flips
    return Case(v, labels, layout, facts, truths)


def generate(seeds):
    """Preserve seed order, with one case for each of the four composition repeats."""
    seeds = tuple(seeds)
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("expected distinct stream seeds")
    tables, cases, seen = [], [], set()
    for seed in seeds:
        for repeat, family, observed, base, blocks in unseen_inputs.generate(seed):
            if family != check_examples.data.prior.HOLDOUT:
                continue
            visible = binding(observed)
            if visible in seen:
                raise ValueError("reused visible layout")
            seen.add(visible)
            prior, info = logic.infer(observed)
            if prior is None or not np.array_equal(prior, base):
                raise ValueError("missing or incorrect unperturbed proposal")
            case = _case(seed, repeat, family, observed, prior, base, blocks)
            v = case.v
            tables.append(dict(seed=seed, repeat=repeat, family=family, visible=visible,
                               answered=True, base_errors=0, proposal=binding(prior), inference=info,
                               input=binding(case.facts, v.x, v.coords, v.symbols, v.order, v.bits, v.guarded),
                               target=binding(*case.labels.values(), *case.truths.values())))
            cases.append(case)
    expected = [(s, r) for s in seeds for r in range(unseen_inputs.REPEATS)]
    if [(t["seed"], t["repeat"]) for t in tables] != expected:
        raise ValueError("incomplete or unordered layout coverage")
    return tables, cases
