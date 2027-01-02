"""Estimate expected gain on other cells before spending one observation."""
from __future__ import annotations

import argparse
from pathlib import Path
from time import perf_counter_ns as clock

import numpy as np

from fold_lm.v05_benchmarks import check_value as policy, check_actions as actions
from tools import check_learning as learn, check_examples as data
from tools.revision_development import binding, head_sha, sources

DOMAIN = "check-value-v1"
TRAIN = tuple(range(943001, 943013))
DEV = tuple(range(943101, 943125))
INITS = (4201, 4202, 4203)
COST = .25


def menu(v, values, cost=COST, conservative=False, full=True):
    """Negative indices are passive rollbacks. Zero is abstention."""
    bits = v.guarded if conservative else v.bits
    random, first = actions.select(bits, v.order)
    eligible = bool(bits.any())
    out = dict(keep=0, random=random+1, target=first+1 if eligible else 0,
               symbol=first+17 if eligible else 0)
    if not eligible:
        for name in values:
            for mode in ("check", "passive", "joint", "place", "blind") if full else ("check", "passive", "joint"):
                out[mode+"-"+name] = 0
        return out
    for name, pair in values.items():
        checked = policy.bound(v, pair[0])
        free = policy.bound(v, pair[1], passive=True)
        a = actions.choose(bits, v.order, checked, cost)
        b = actions.choose(bits, v.order, free, 0.)
        out["check-"+name] = a
        out["passive-"+name] = -b
        if a and b:
            advantage = checked[(a-1) % 16, (a-1)//16]-cost
            joint = a if advantage > free[(b-1) % 16, (b-1)//16] else -b
        else:
            joint = a-b
        out["joint-"+name] = joint
        if full:
            # Preserve check frequency and scope but replace the location.
            out["place-"+name] = first+1+16*((a-1)//16) if a else 0
            out["blind-"+name] = -a
    return out


def deploy(v, bits, action, answer):
    """Apply a frozen decision with at most one scalar response."""
    if action < 0:
        if answer is not None:
            raise ValueError("unexpected observation for passive action")
        return policy.blind(bits, v.symbols, -action)
    return actions.apply(bits, v.symbols, action, answer)


def outcomes(v, bits, action, labels):
    """Scorer restores the original prediction at the checked address for attribution."""
    idx = (action-1) % 16
    answer = int(labels[idx]) if action > 0 else None
    actual = deploy(v, bits, action, answer)
    indirect = actual.copy()
    if action > 0:
        if actual[idx] != answer:
            raise ValueError("direct observation dropped")
        indirect[idx] = bits[idx]
    return actual, indirect


def metrics(v, bits, action, labels):
    actual, pred = outcomes(v, bits, action, labels)
    right = int((labels == pred).sum())
    recovered = int(((bits != labels) & (pred == labels)).sum())
    lost = int(((bits == labels) & (pred != labels)).sum())
    direct = int((actual == labels).sum())-right
    if (direct not in (0, 1) or direct > int(action > 0)
            or right != int((labels == bits).sum())+recovered-lost):
        raise ValueError("accounting mismatch")
    return [action, right, recovered, lost, direct]


def score(sample, values, conservative=False):
    v, labels = sample.v, sample.labels
    bits = v.guarded if conservative else v.bits
    decisions = menu(v, values, conservative=conservative)
    unique = {a: metrics(v, bits, a, labels) for a in set(decisions.values())}
    scores = {name: unique[a] for name, a in decisions.items()}
    gains = actions.targets(bits, v.symbols, labels)
    for a, rec in unique.items():
        if a > 0 and gains[(a-1) % 16, (a-1)//16] != rec[2]-rec[3]:
            raise ValueError("counterfactual and realized gain differ")
    active = gains[bits == 1]
    ceiling = max(0., float(gains.max())-COST)
    return dict(eligible=int(bits.sum()), symbols=len(np.unique(v.symbols[bits == 1])),
                unequal=bool(len(active) and np.any(active != active[0])), ceiling=ceiling, scores=scores)


def evaluate(samples, estimates):
    rows, checks = [], {}
    for i, s in enumerate(samples):
        values = {name: raw[i] for name, raw in estimates.items()}
        row = dict(table=s.table, kind=s.kind, input=s.digest, labels=binding(s.labels),
                   fixed=int((s.labels == 0).sum()), values=binding(*values.values()),
                   linked=score(s, values), guarded=score(s, values, True))
        marker = (row["values"], tuple(v[0] for base in ("linked", "guarded")
                                      for v in row[base]["scores"].values()))
        if s.kind == "symbol":
            checks[s.table] = marker
        if s.kind in data.SIBLINGS and checks[s.table] != marker:
            raise ValueError("pre-check decision leaked hidden truth")
        rows.append(row)
    return rows


def run(folder=None):
    start, head = clock(), head_sha()
    audit = folder is not None
    folder = learn.bank.setup(folder, DOMAIN)
    models, raw, target, train = learn.fit(folder, audit, TRAIN, INITS)
    dev, samples = data.dataset(DEV, False, {r["visible"] for r in train["train"]})
    estimates, groups = learn.predict(models, raw, target, samples)
    rows = evaluate(samples, estimates)
    payload = dict(experiment_id=DOMAIN, **train, dev=dev, seeds=list(DEV), rows=rows, groups=groups,
                   score_columns=["signed_action", "indirect_right", "recovered", "lost", "direct"],
                   active_modules=list(estimates), cost=COST, internal_steps=2,
                   simulated_observations="20 + 0 or 1 per arm", coverage="16 initially unobserved cells",
                   known_deviations=["synthetic", "explicit count features", "supplied transfer and scopes",
                                     "counterfactual training labels", "assumed cell-equivalent cost"],
                   sources=sources(__file__, "check-value-protocol.md"))
    learn.save(folder, audit, start, head, payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
