"""V5-B evaluate equal-output hypotheses with no probes in target rectangles."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from fold_lm.v05_benchmarks import unseen_symbol_inputs as worlds, unseen_inputs as data
from fold_lm.v05_benchmarks import unseen_symbol as rules, selective_identity as logic
from fold_lm.v05_benchmarks.unseen_scope import Layout
from tools.revision_development import binding, clock, head_sha, save_or_audit, sources
from tools.unseen_development import assess, disclose
from tools.unseen_scores import regions, score

DOMAIN = "unseen-symbol-v1"
SEEDS = (931101, 931202, 931303)
BUDGET = 20


def split(layout, facts, blocks):
    untouched = regions(blocks, facts)["untouched"]
    changed_mask = (layout.initial < 0) & (facts >= 0)
    supported = np.isin(layout.prior, layout.prior[changed_mask])
    return dict(seen_output=untouched & supported, novel_output=untouched & ~supported)


def table(seed, repeat, family, observed, base, blocks):
    prior, info = logic.infer(observed)
    plan = data.plan(blocks)
    row = dict(seed=seed, repeat=repeat, family=family, input=binding(observed, base, blocks, plan),
               inference=info, answered=prior is not None)
    if prior is None:
        return row
    model = Layout(observed, prior)
    row.update(base_errors=int((prior != base).sum()), prior=binding(prior), worlds={})
    for name, truth in worlds.worlds(seed, repeat, family, base, blocks):
        facts = disclose(observed, truth, plan, BUDGET)
        marker = binding(facts)
        outputs, diagnostics = rules.propose(model, facts)
        if tuple(outputs) != rules.ARMS or marker != binding(facts):
            raise ValueError("arm set or evidence changed")
        results = assess(truth, prior, facts, blocks, outputs)
        for group, subset in split(model, facts, blocks).items():
            for arm, guess in outputs.items():
                results[arm][group] = score(truth, prior, guess, facts, subset)
                if arm != "memory" and group == "novel_output" and results[arm][group]["changed"]:
                    raise ValueError("unsupported transfer")
        change = int((truth != base).sum())
        row["worlds"][name] = dict(selection=diagnostics, changed=change, facts=marker,
                                   prediction=binding(*outputs.values()), truth=binding(truth), scores=results)
    cases = row["worlds"]
    if (tuple(cases) != worlds.KINDS
            or len({cases[k]["changed"] for k in ("symbol", "independent", "mixed")}) != 1
            or any(cases["symbol"][k] != cases["twin"][k] for k in ("facts", "prediction"))):
        raise ValueError("unmatched conditions")
    return row


def study():
    rows = []
    for seed in SEEDS:
        rows.extend(table(seed, *args) for args in data.generate(seed))
        print("measured", seed, flush=True)
    grid = {(s, r, f) for s in SEEDS for r in range(data.REPEATS) for f in data.FAMILIES}
    if len(rows) != len(grid) or {(r["seed"], r["repeat"], r["family"]) for r in rows} != grid:
        raise ValueError("incomplete grid")
    return rows


def run(folder=None):
    start, head = clock(), head_sha()
    payload = dict(rows=study(), seeds=SEEDS, sources=sources(__file__, "unseen-symbol-protocol.md"),
                   active_modules=rules.ARMS, internal_steps=1, simulated_observations=BUDGET,
                   coverage="all unobserved cells on all proposals; primary on untouched blocks",
                   known_deviations=["manually chosen output relation", "binary alternatives", "shared base",
                                     "counterfactual twin only for stress", "CPU only"])
    save_or_audit(payload, folder, DOMAIN, start, head)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
