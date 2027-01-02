"""Fresh training sets and downstream use of one optional check."""
from __future__ import annotations

import argparse
from pathlib import Path
from time import perf_counter_ns as clock

import numpy as np

from fold_lm.v05_benchmarks import unseen_inputs as inputs
from tools import check_examples as data, check_learning as learn, check_histories
from tools import check_value_development as study
from tools.revision_development import binding, head_sha, sources

DOMAIN = "check-replication-v1"
DEV = tuple(range(944101, 944125))
GROUPS = ((tuple(range(944001, 944013)), (4301, 4302, 4303)),
          (tuple(range(944021, 944033)), (4304, 4305, 4306)))
PRICES = (0., .25, .5, 1.)
COLUMNS = ["signed_action", "right", "recovered", "lost", "direct", "exact", "actual_exact",
           "actual_gained", "actual_lost"]


def select(v, values):
    """All policies start from linked. Passive rollback everywhere reproduces fixed."""
    first = study.actions.select(v.bits, v.order)[1]+1 if v.bits.any() else 0
    guard = 0 if v.guarded.any() else -first
    actions = dict(fixed=-first, keep=0, random=int(v.order[0])+1,
                   target=first, symbol=first+16 if first else 0, guard=guard,
                   guard_target=guard or first, guard_symbol=guard or (first+16 if first else 0))
    for name, pair in values.items():
        if not first:
            selected = [(0, 0)]*len(PRICES)
            free = 0
        else:
            selected = [study.policy.select(v, pair, cost) for cost in PRICES]
            free = study.actions.choose(v.bits, v.order, study.policy.bound(v, pair[1], True), 0.)
        a, b = selected[1]
        actions["passive-"+name] = -free
        actions["joint-"+name] = a-b
        # Same episode, spend, and scope. Only the choice of location changes.
        actions["place-"+name] = first+16*((a-1)//16) if a else -b
        # Force the same rollback on checked episodes, without seeing the response.
        actions["blind-"+name] = -a-b
        actions["wait-"+name] = -b
        for price, (c, p) in zip(PRICES, selected, strict=True):
            if price != study.COST:
                actions[f"cost{price:g}-"+name] = c-p
    return actions


def score(layout, facts, truth, seed, repeat, sample, actions):
    v = sample.v
    if not np.array_equal(v.coords, layout.coords[(layout.encode(facts) < 0).all(1)].reshape(-1, 2)):
        raise ValueError("target order mismatch")
    if not np.array_equal(sample.labels, truth[tuple(v.coords.T)] != v.symbols):
        raise ValueError("answer binding mismatch")
    variants = dict(fixed=np.zeros_like(v.bits))
    ids = {variants["fixed"].tobytes(): "fixed"}

    def register(bits):
        key = bits.tobytes()
        if key not in ids:
            ids[key] = str(len(ids))
            variants[ids[key]] = bits
        return ids[key]

    outputs = {}
    for a in sorted(set(actions.values())):
        actual, indirect = study.outcomes(v, v.bits, a, sample.labels)
        outputs[a] = register(actual), register(indirect)
    if outputs[actions["fixed"]] != ("fixed", "fixed") or outputs[actions["guard"]][0] != register(v.guarded):
        raise ValueError("baseline does not match pre-check definition")
    series = check_histories.replay(layout, facts, truth, seed, repeat, variants)
    scores = {}
    for a, (actual, indirect) in outputs.items():
        rec = study.metrics(v, v.bits, a, sample.labels)
        h, h0 = series[actual], series[indirect]
        if (h0["exact"] > 2*rec[1] or h["exact"] > 2*(rec[1]+rec[4])
                or (a <= 0 and h != h0) or h["exact"] < h0["exact"]
                or h["exact"] != series["fixed"]["exact"]+h["gained_exact"]-h["lost_exact"]):
            raise ValueError("history mismatch")
        scores[str(a)] = rec+[h0["exact"], h["exact"], h["gained_exact"], h["lost_exact"]]
    digests = {k: row["digest"] for k, row in series.items()}
    return dict(table=sample.table, kind=sample.kind, input=sample.digest, labels=binding(sample.labels),
                eligible=int(v.bits.sum()), multiplicity=int(v.x[:, 1, 3].max()), actions=actions,
                scores=scores, digests=digests)


def evaluate(seeds, tables, samples, estimates):
    rows, siblings = [], {}
    for seed in seeds:
        for repeat, family, observed, base, blocks in inputs.generate(seed):
            if family != data.data.prior.HOLDOUT:
                continue
            prior, _ = data.logic.infer(observed)
            if prior is None:
                continue
            layout = data.Layout(observed, prior)
            for kind, truth in data.worlds(seed, repeat, family, base, blocks, False):
                i = len(rows)
                s = samples[i]
                t = tables[s.table]
                facts = data.data.disclose(observed, truth, inputs.plan(blocks), 20)
                if (t["seed"], t["repeat"], t["visible"], s.kind) != (seed, repeat, binding(observed), kind):
                    raise ValueError("episode mismatch")
                vals = {k: z[i] for k, z in estimates.items()}
                actions = select(s.v, vals)
                if kind == "symbol":
                    siblings[s.table] = actions
                if kind in data.SIBLINGS and actions != siblings[s.table]:
                    raise ValueError("inconsistent counterfactual decision")
                row = score(layout, facts, truth, seed, repeat, s, actions)
                row["values"] = binding(*vals.values())
                rows.append(row)
    if not rows or len(rows) != len(samples):
        raise ValueError("missing assessments")
    return rows


def run(folder=None):
    start, head = clock(), head_sha()
    audit = folder is not None
    folder = learn.bank.setup(folder, DOMAIN)
    dev, samples = data.dataset(DEV, False)
    seen = {r["visible"] for r in dev}
    estimates, groups, records = {}, [], []
    for j, (seeds, inits) in enumerate(GROUPS):
        models, raw, target, train = learn.fit(folder, audit, seeds, inits)
        for t in train["train"]:
            if t["visible"] in seen:
                raise ValueError("unexpected overlap")
            seen.add(t["visible"])
        pred, count = learn.predict(models, raw, target, samples)
        pred[f"table-{j}"] = pred.pop("table")
        estimates.update(pred)
        records.extend(train.pop("trained"))
        groups.append(dict(**train, keys=count))
    rows = evaluate(DEV, dev, samples, estimates)
    payload = dict(experiment_id=DOMAIN, trained=records, groups=groups, dev=dev, seeds=DEV, rows=rows,
                   score_columns=COLUMNS, active_modules=list(estimates), cost=study.COST, prices=PRICES,
                   internal_steps=2, depth=32, simulated_observations="20 + 0 or 1 per arm",
                   coverage="16 initial addresses, 32 histories per episode",
                   known_deviations=["synthetic", "supplied proposals and features", "assumed cost",
                                     "shared DEV cases", "fixed guard on other 28 addresses"],
                   sources=sources(__file__, "check-replication-protocol.md"))
    learn.save(folder, audit, start, head, payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
