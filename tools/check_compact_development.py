"""One decision per episode versus a policy assigning values to each pending cell."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter_ns as clock

import numpy as np
import torch

from fold_lm.v05_benchmarks import check_compact as compact, check_runtime as runtime
from fold_lm.v05_benchmarks import unseen_inputs as inputs
from tools import check_allocation as alloc, check_examples as data, check_learning as learn
from tools import check_replication as replay, check_value_development as study
from tools.revision_development import binding, head_sha, sources

DOMAIN = "check-compact-v1"
DEV = tuple(range(946101, 946125))
COST = study.COST


def train_arrays(samples):
    if any(s.kind not in data.ORDINARY for s in samples):
        raise ValueError("held-out conditions in training")
    examples = [s for s in samples if s.v.bits.any()]
    x = np.stack([compact.features(s.v) for s in examples])
    y = np.stack([data.teacher(s.v, s.labels)[:, s.v.bits == 1, 0].mean(1) for s in examples])
    return x, y


def fit(folder, audit, parent_groups):
    records, groups, models = [], [], {}
    for (seeds, inits), old in zip(replay.GROUPS, parent_groups, strict=True):
        tables, train = data.dataset(seeds, True)
        if (binding(*data.training_arrays(train)) != old["train_digest"]
                or [t["visible"] for t in tables] != [t["visible"] for t in old["train"]]):
            raise ValueError("training cases changed")
        x, y = train_arrays(train)
        groups.append(dict(seeds=list(seeds), inits=list(inits), training_cases=len(x),
                           digest=binding(x, y), train=tables))
        features, target = learn.bank.prior.tensor(x), torch.from_numpy(y)
        for init in inits:
            gen = torch.Generator().manual_seed(init+8000)
            draws = torch.randint(len(x), (learn.STEPS, learn.BATCH), generator=gen)
            for core in learn.CORES:
                name = f"{core}-{init}"
                model, record = learn.fit_one(folder, audit, name, core, init, features, target, draws)
                records.append(record)
                models[name] = model
            print("trained", init, flush=True)
    return models, records, groups


@torch.inference_mode()
def predict(models, samples):
    x = learn.bank.prior.tensor(np.stack([compact.features(s.v) for s in samples]))
    return {k: m(x).numpy() for k, m in models.items()}


def menu(v, old, small):
    first = study.actions.select(v.bits, v.order)[1]+1 if v.bits.any() else 0
    guard = 0 if v.guarded.any() else -first
    # A hand-built three-way comparator. If support across observations
    # conflicts, retract. When repeated and unopposed, keep. Otherwise check.
    rule = -first if v.x[0, 1, 7] else 0 if v.guarded.any() else first
    result = dict(fixed=-first, keep=0, target=first, guard=guard,
                  guard_target=guard or first, rule=rule)
    for name, pair in old.items():
        a, b = study.policy.select(v, pair, COST)
        result["original-"+name] = a-b
    for name, scores in small.items():
        result["compact-"+name] = compact.select(v, scores, COST)
        result["passive-"+name] = -first if scores[1] > 0 else 0
    return result


def timed(layout, facts, truth, sample, actions, models, original, offset):
    names = [k for k in models if k.startswith("linear-")]
    pairs = [(prefix, name) for name in names for prefix in ("compact", "original")]
    start_at = offset % len(pairs)
    order = pairs[start_at:]+pairs[:start_at]
    times = {}
    for prefix, name in order+order[::-1]:
        key = prefix+"-"+name
        fn, model = ((compact.decide, models[name]) if prefix == "compact"
                     else (runtime.decide, original[name]))
        begin = clock()
        choice = fn(layout, facts, sample.v.order, model, COST)
        ready = clock()
        answer = None if choice.probe is None else int(truth[choice.probe])
        received = clock()
        applied = choice.complete(answer)
        end = clock()
        expected, _ = study.outcomes(sample.v, sample.v.bits, actions[key], sample.labels)
        if choice.action != actions[key] or not np.array_equal(applied, expected):
            raise ValueError("unexpected single-table prediction")
        times.setdefault(key, []).append([ready-begin, end-received])
    return times


def evaluate(seeds, tables, samples, models, original):
    old = alloc.estimates(samples, original)
    small = predict(models, samples)
    rows, timings, siblings = [], [], {}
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
                if (t["seed"], t["repeat"], t["visible"], s.kind) != (seed, repeat, binding(observed), kind):
                    raise ValueError("episode mismatch")
                facts = data.data.disclose(observed, truth, inputs.plan(blocks), 20)
                o = {k: v[i] for k, v in old.items()}
                c = {k: v[i] for k, v in small.items()}
                actions = menu(s.v, o, c)
                if kind == "symbol":
                    siblings[s.table] = actions
                if kind in data.SIBLINGS and siblings[s.table] != actions:
                    raise ValueError("condition leakage")
                row = replay.score(layout, facts, truth, seed, repeat, s, actions)
                row["values"] = binding(*o.values(), *c.values())
                rows.append(row)
                if repeat == 0 and kind in data.ORDINARY:
                    times = timed(layout, facts, truth, s, actions, models, original, len(timings))
                    timings.append(dict(row=i, times=times))
    if len(rows) != len(samples):
        raise ValueError("missing scores")
    return rows, timings


def run(parent, folder=None):
    start, head = clock(), head_sha()
    audit = folder is not None
    folder = learn.bank.setup(folder, DOMAIN)
    original, seen, size = alloc.load_models(parent)
    old_groups = json.loads((parent/"manifest.json").read_bytes())["groups"]
    models, records, groups = fit(folder, audit, old_groups)
    tables, samples = data.dataset(DEV, False, seen)
    rows, timings = evaluate(DEV, tables, samples, models, original)
    timing_index = alloc.verify_times(timings)
    payload = dict(experiment_id=DOMAIN, stage="V5-B development", native_test=False, trained=records,
                   groups=groups, parent=alloc.STATES, parent_bytes=size, dev=tables, seeds=list(DEV),
                   rows=rows, active_modules=list(models), score_columns=replay.COLUMNS,
                   internal_steps=2, depth=32, training_steps=learn.STEPS, batch_episodes=learn.BATCH,
                   simulated_observations="20 + up to 1", cost=COST, retrieval=0, external_acquisition=0,
                   coverage="16 untouched addresses, 32 histories per episode",
                   known_deviations=["synthetic", "explicit count features", "forced global scope",
                                     "first pending cell in random order", "changed training unit"],
                   sources=sources(__file__, "check-compact-protocol.md"))
    payload = json.loads(json.dumps(payload, allow_nan=False))
    if audit:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if any(saved[k] != v for k, v in payload.items()) or alloc.verify_times(saved["timings"]) != timing_index:
            raise ValueError("reproduction mismatch")
        print("verified", sha256(raw).hexdigest(), len(rows), len(timings))
        return
    peak, method = learn.bank._peak_rss()
    manifest = dict(**payload, timings=timings, commit_sha=head, seconds=(clock()-start)/1.e9,
                    peak_ram_bytes=peak, peak_method=method, precision="CPU float32", gpu_used=False,
                    peak_vram_bytes=0, python=learn.platform.python_version(), torch=str(torch.__version__),
                    numpy=np.__version__, host=learn.platform.system(), serialized_bytes=sum(r["bytes"] for r in records))
    print(learn._store(folder/"manifest.json", manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    run(args.parent, args.audit)
