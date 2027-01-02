"""Decompose when, where and how to check with matched observation budgets."""
from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter_ns as clock

import numpy as np
import torch

from fold_lm.v05_benchmarks import check_runtime as runtime
from fold_lm.v05_benchmarks import unseen_inputs as inputs
from tools import check_examples as data, check_learning as learn
from tools import check_value_development as study, check_replication as parent
from tools.revision_development import binding, head_sha, sources
from tools.selective_development import binding as fingerprint

DOMAIN = "check-allocation-v1"
DEV = tuple(range(945101, 945125))
STATES = "80425b4dd43a291fdfb838bdb30e801cbb36aa80950e0b97d3aa2b884a2308aa"
COST = study.COST
COLUMNS = ["action", "free", "forced", "forced_right", "free_right", "joint_right", "direct",
           "uniform_right", "all_right", "symbol_right", "forced_direct"]


def load_models(folder):
    saved = json.loads((folder/"manifest.json").read_bytes())
    states = [r["frozen"] for r in saved["trained"]]
    if (saved["experiment_id"] != parent.DOMAIN or saved["native_test"] is not False
            or sha256(json.dumps(states).encode()).hexdigest() != STATES):
        raise ValueError("unexpected parent study")
    for key, digest in saved["sources"].items():
        path = (learn.bank.ROOT/key).resolve()
        if not path.is_relative_to(learn.bank.ROOT) or sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("unexpected source")
    models = {}
    expected = [f"{c}-{i}-{tag}" for _, inits in parent.GROUPS for i in inits
                for c in learn.CORES for tag in ("check", "passive")]
    if expected != [rec["name"] for rec in saved["trained"]]:
        raise ValueError("model order mismatch")
    for rec in saved["trained"]:
        file = folder/(rec["name"]+".pt")
        if sha256(file.read_bytes()).hexdigest() != rec["sha256"]:
            raise ValueError("file hash mismatch")
        model = learn.net.Model(rec["core"])
        model.load_state_dict(torch.load(file, map_location="cpu", weights_only=True))
        if fingerprint(model.state_dict()) != rec["frozen"]:
            raise ValueError("unexpected model state")
        models.setdefault(rec["name"].rsplit("-", 1)[0], []).append(model.eval())
    seen = {t["visible"] for g in saved["groups"] for t in g["train"]}
    seen.update(t["visible"] for t in saved["dev"])
    return models, seen, sum(r["bytes"] for r in saved["trained"])


def decide(v, values):
    """Actions before any observation. Also define both alternatives for every episode."""
    selected, passive = study.policy.select(v, values, COST)
    free = study.actions.choose(v.bits, v.order, study.policy.bound(v, values[1], True), 0.)
    pending = v.order[v.bits[v.order] == 1]
    forced = 0
    if len(pending):
        i, scope = divmod(int(study.policy.bound(v, values[0])[pending].argmax()), 2)
        forced = 1+int(pending[i])+16*scope
    if (selected and selected != forced) or (not selected and passive != free):
        raise ValueError("decision decomposition mismatch")
    return selected-passive, -free, forced


def diagnostic(s, decisions):
    """Compute the outcome of checking now, or taking the best predicted free action."""
    v, y = s.v, s.labels
    before = int((v.bits == y).sum())
    gain = study.actions.targets(v.bits, v.symbols, y)
    mean = gain[v.bits == 1].astype(np.float64).mean(0) if v.bits.any() else (0., 0.)
    results = {}
    for name, (a, free, check) in decisions.items():
        if (a > 0 and a != check) or (a <= 0 and a != free):
            raise ValueError("wrong control")
        r = study.metrics(v, v.bits, check, y)
        p = study.metrics(v, v.bits, free, y)
        actual = r if a > 0 else p
        uniform = every = symbol = actual[1]
        if a > 0:
            idx, scope = (a-1) % 16, (a-1)//16
            uniform = before+float(mean[scope])
            every = before+int(gain[idx, 0])
            symbol = before+int(gain[idx, 1])
            if actual[1] != (every, symbol)[scope]:
                raise ValueError("scope outcome mismatch")
        results[name] = [a, free, check, r[1], p[1], actual[1], actual[4], uniform, every, symbol, r[4]]
    return results


def matched(rows, name, stratify):
    """Exact expected correct score reallocating the same check count uniformly."""
    bins = defaultdict(list)
    for r in rows:
        if r["kind"] not in data.ORDINARY or not r["eligible"]:
            continue
        bins[r["eligible"] if stratify else 1].append(r["scores"][name])
    result = []
    for key, group in sorted(bins.items()):
        z = np.asarray(group)
        n = int((z[:, 0] > 0).sum())
        # Every eligible case has probability n / len(group) of using its
        # own forced check. Otherwise it uses its own best free decision.
        margin = z[:, 3]-z[:, 4]
        observed = float((z[:, 5]-z[:, 4]).sum())
        expected = float(margin.sum()*n/len(z))
        result.append(dict(bucket=key, n=len(z), checks=n, observed=observed, expected=expected,
                           difference=observed-expected))
    return result


@torch.inference_mode()
def estimates(samples, models):
    x = learn.bank.prior.tensor(np.stack([s.v.x for s in samples]).reshape(-1, 2, 8))
    return {name: np.stack([torch.cat([m(t) for t in x.split(2048)]).reshape(-1, 16, 2).numpy()
                            for m in pair], axis=1) for name, pair in models.items()}


def analyze(samples, models):
    all_values = estimates(samples, models)
    rows, markers = [], {}
    for i, s in enumerate(samples):
        decisions = {name: decide(s.v, values[i]) for name, values in all_values.items()}
        if s.kind == "symbol":
            markers[s.table] = decisions
        if s.kind in data.SIBLINGS and decisions != markers[s.table]:
            raise ValueError("decisions changed without observable evidence")
        row = dict(table=s.table, kind=s.kind, input=s.digest, target=binding(s.labels),
                   eligible=int(s.v.bits.sum()), scores=diagnostic(s, decisions))
        rows.append(row)
    return rows


def timing(seeds, tables, samples, rows, models):
    measurements = []
    pos = {(tables[s.table]["seed"], tables[s.table]["repeat"], s.kind): i for i, s in enumerate(samples)}
    for seed in seeds:
        for repeat, family, observed, base, blocks in inputs.generate(seed):
            if repeat or family != data.data.prior.HOLDOUT:
                continue
            prior, _ = data.logic.infer(observed)
            if prior is None:
                continue
            layout = data.Layout(observed, prior)
            for kind, truth in data.worlds(seed, repeat, family, base, blocks, True):
                idx = pos[seed, repeat, kind]
                v = samples[idx].v
                facts = data.data.disclose(observed, truth, inputs.plan(blocks), 20)
                names = list(models)
                start_at = len(measurements) % len(names)
                order = names[start_at:]+names[:start_at]
                times = {k: [] for k in order}
                actual = {}
                for k in order+order[::-1]:
                    pair = models[k]
                    start = clock()
                    decision = runtime.decide(layout, facts, v.order, pair, COST)
                    planned = clock()
                    observed_symbol = int(truth[decision.probe]) if decision.probe is not None else None
                    received = clock()
                    updated = decision.complete(observed_symbol)
                    end = clock()
                    code = rows[idx]["scores"][k][0]
                    expected, _ = study.outcomes(v, v.bits, code, samples[idx].labels)
                    if k in actual and actual[k] != decision.action:
                        raise ValueError("nondeterministic runtime")
                    actual[k] = decision.action
                    if decision.action != code or not np.array_equal(updated, expected):
                        raise ValueError("single-layout path diverged from batched estimates")
                    times[k].append([planned-start, end-received])
                measurements.append(dict(row=idx, times=times))
    return measurements


def verify_times(x):
    if not x or any(len(v) != 2 or any(len(t) != 2 or min(t) <= 0 for t in v)
                    for row in x for v in row["times"].values()):
        raise ValueError("missing or malformed timing")
    return [(r["row"], sorted(r["times"])) for r in x]


def run(source, folder=None):
    start, head = clock(), head_sha()
    audit = folder is not None
    folder = learn.bank.setup(folder, DOMAIN)
    models, seen, size = load_models(source)
    tables, samples = data.dataset(DEV, False, seen)
    rows = analyze(samples, models)
    timings = timing(DEV, tables, samples, rows, models)
    index = verify_times(timings)
    payload = dict(experiment_id=DOMAIN, stage="V5-B development", native_test=False, rows=rows,
                   parent_states=STATES, dev=tables, seeds=list(DEV), columns=COLUMNS, active_modules=list(models),
                   cost=COST, internal_steps=2, simulated_observations="20 + 0 or 1", retrieval=0,
                   external_acquisition=0, coverage="all 16 unobserved cells per answered case",
                   known_deviations=["synthetic", "offline same-budget diagnostic", "assumed cost", "shared CPU"],
                   matched={k: matched(rows, k, True) for k in models},
                   uniform={k: matched(rows, k, False) for k in models},
                   sources=sources(__file__, "check-allocation-protocol.md"))
    if audit:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if any(saved[k] != v for k, v in payload.items()) or verify_times(saved["timings"]) != index:
            raise ValueError("reproduction mismatch")
        print("verified", sha256(raw).hexdigest(), len(rows), len(timings))
        return
    peak, method = learn.bank._peak_rss()
    manifest = dict(**payload, timings=timings, commit_sha=head, seconds=(clock()-start)/1.e9,
                    peak_ram_bytes=peak, peak_method=method, precision="CPU float32", gpu_used=False,
                    peak_vram_bytes=0, python=learn.platform.python_version(), torch=str(torch.__version__),
                    numpy=np.__version__, host=learn.platform.system(), serialized_bytes=size)
    print(learn._store(folder/"manifest.json", manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    run(args.parent, args.audit)
