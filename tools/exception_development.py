"""Measure the cost of assuming a structured exception under partial evidence."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from fold_lm.v05_benchmarks import exception_inputs as data, selective_identity as logic
from fold_lm.v05_benchmarks.exception_revision import ExceptionBelief, MODES
from fold_lm.v05_benchmarks.revision_replay import Replay
from tools.revision_development import binding, clock, head_sha, oracle, save_or_audit, score, sources


DOMAIN = "exception-v1"
SEEDS = (926101, 926202, 926303)


def sequence(observed, proposal, commands, evidence, mode):
    """Accept facts in order. Only past and current observations enter a step."""
    state = ExceptionBelief(observed, proposal, mode)
    cache = Replay(state.table, *commands, local=True)
    facts = observed.copy()
    resident = state.state_bytes() + sum(a.nbytes for a in cache.arrays())
    for i, j, value in evidence:
        old = state.table.copy()
        changed = state.observe(i, j, value)
        facts[i, j] = value
        if (not np.array_equal(changed, np.argwhere(state.table != old))
                or not np.array_equal(state.facts, facts)
                or not np.array_equal(state.table[facts >= 0], facts[facts >= 0])):
            raise ValueError("measurement retention or revision error")
        reads, scanned = cache.replace(state.table) if len(changed) else (0, 0)
        if not np.array_equal(cache.history, oracle(state.table, *commands)):
            raise ValueError("stale cache")
        yield state.table.copy(), cache.history.copy(), dict(
            changed=len(changed), reads=reads, scanned=scanned, state_bytes=resident,
            digest=binding(state.facts, state.table, cache.history))


def compare(observed, proposal, coords, commands):
    prior = oracle(proposal, *commands)
    history = {}
    results = []
    for mask, truth in data.worlds(proposal, coords):
        reference = oracle(truth, *commands)
        steps = {}
        for mode in MODES:
            evidence = ((i, j, truth[i, j]) for i, j in coords)
            snapshots = []
            last = prior
            for k, (table, saved, cost) in enumerate(sequence(
                    observed, proposal, commands, evidence, mode), 1):
                prefix = mode, k, mask % (1 << (k-1))
                if history.setdefault(prefix, cost["digest"]) != cost["digest"]:
                    raise ValueError("identical observations produced different states")
                outcome = score(reference, prior, saved)
                delta = score(reference, last, saved)
                snapshots.append(dict(**cost, table=score(truth, proposal, table), outcome=outcome,
                                      step_damage=delta["damaged"], step_loss=delta["lost_exact"]))
                last = saved
            if (len(snapshots) != 4 or snapshots[-1]["table"]["right"] != proposal.size
                    or snapshots[-1]["outcome"]["exact"] != len(prior)):
                raise ValueError("incomplete final repair")
            steps[mode] = snapshots
        results.append(dict(mask=mask, target=binding(truth, reference), steps=steps))
    if [row["mask"] for row in results] != list(range(8)):
        raise ValueError("missing exception mask")
    return results


def study():
    rows = []
    for seed in SEEDS:
        for repeat, family, observed, coords, commands in data.generate(seed):
            proposal, detail = logic.infer(observed)
            row = dict(seed=seed, repeat=repeat, family=family, input=binding(observed, coords, *commands),
                       inference=detail, answered=proposal is not None)
            if proposal is not None:
                row.update(initial=binding(proposal), worlds=compare(observed, proposal, coords, commands))
            rows.append(row)
        print("measured", seed, flush=True)
    grid = {(s, r, f) for s in SEEDS for r in range(data.REPEATS) for f in data.FAMILIES}
    if len(rows) != len(grid) or {(r["seed"], r["repeat"], r["family"]) for r in rows} != grid:
        raise ValueError("incomplete proposal grid")
    return rows


def run(folder=None):
    start, head = clock(), head_sha()
    payload = dict(rows=study(), seeds=SEEDS, sources=sources(__file__, "exception-protocol.md"),
                   active_modules=MODES, internal_steps=data.DEPTH, simulated_observations=[1, 2, 3, 4],
                   coverage="all 8 masks per answered proposal", known_deviations=[
                       "conditional on proposal", "deliberate first exception", "uniform mask enumeration",
                       "all other guesses correct by construction", "shared CPU"])
    save_or_audit(payload, folder, DOMAIN, start, head)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
