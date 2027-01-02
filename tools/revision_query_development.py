"""Evaluate simulated requests for the unresolved part of one rectangle."""
from __future__ import annotations

import argparse
from itertools import permutations
from pathlib import Path

import numpy as np

from fold_lm.v05_benchmarks import exception_inputs as data, selective_identity as logic
from fold_lm.v05_benchmarks.revision_query import RevisionQuery
from tools.revision_development import binding, clock, head_sha, oracle, save_or_audit, sources

DOMAIN = "revision-query-v1"
SEEDS = (927101, 927202, 927303)
BATCHES = (4, 16, 512)


def requirements(reference, commands, pending):
    """Scorer only. Encode the distinct pending reads on each true path."""
    _, dest, values = commands
    prior = reference[:, :-1]
    x = np.where(dest == 0, prior[..., 0], prior[..., 1])
    y = np.where(dest == 0, prior[..., 1], prior[..., 0])
    needed = np.zeros(len(prior), dtype=np.uint8)
    for bit, (i, j) in enumerate(pending):
        needed |= ((x == i) & (y == j) & (values == -1)).any(axis=1).astype(np.uint8) << bit
    return needed


def random_cost(required):
    """Sum of acquisition counts over all six fixed orders with early stopping."""
    total = 0
    for order in permutations((1, 2, 4)):
        remaining = required
        for bit in order:
            if not remaining:
                break
            remaining &= ~bit
            total += 1
    return total


def evaluate(observed, proposal, coords, commands, truth):
    first = tuple(coords[0])
    pending = [tuple(map(int, p)) for p in coords[1:]]
    reference = oracle(truth, *commands)
    needed = requirements(reference, commands, pending)
    union = int(np.bitwise_or.reduce(needed))
    q = RevisionQuery(observed, proposal, commands, (*first, truth[first]))
    steps = []
    asked = reads = 0
    for index in range(4):
        current = q.history
        known = current >= 0
        exact = known.all(axis=(1, 2))
        if (not np.array_equal(exact, (needed & asked) == needed)
                or (current[known] != reference[known]).any()
                or not np.array_equal(q.facts[q.facts >= 0], truth[q.facts >= 0])
                or np.count_nonzero(q.facts >= 0) != np.count_nonzero(observed >= 0)+index+1):
            raise ValueError("lost evidence, incomplete repair or unsound response")
        targets = q.requests()
        cell = q.suggest()
        if index == 0:
            # One-query coverage for each uniform comparator, after one
            # supplied correction. All candidates give full coverage if done.
            options = [int(((needed & (1 << k)) == needed).sum()) for k in range(3)]
            active = [options[pending.index(p)] for p in targets]
            uniform_six = 2*sum(options)
            frontier_six = sum(active)*(6//len(active)) if active else 6*len(needed)
        steps.append(dict(complete=int(exact.sum()), missing=int((~known).sum()),
                          requested=cell, digest=binding(q.facts, current)))
        if cell is None:
            break
        bit = 1 << pending.index(cell)
        if (asked & bit or not union & bit or index == 3
                or sum(targets.values()) != len(exact)-int(exact.sum())):
            raise ValueError("unnecessary or repeated request")
        # Only now does the simulated observer release the requested value.
        reads += q.accept(*cell, truth[cell])
        asked |= bit
    if asked != union or len(steps) != union.bit_count()+1 or not np.array_equal(q.history, reference):
        raise ValueError("did not reach the exact acquisition bound")
    return dict(steps=steps, lower_bound=union.bit_count(), random_six=random_cost(union),
                uniform_six=uniform_six, frontier_six=frontier_six,
                after_one=steps[min(1, len(steps)-1)]["complete"], extra_replay_reads=reads,
                state_bytes=q.state_bytes(), reference=binding(truth, reference, needed))


def study():
    rows = []
    for seed in SEEDS:
        for repeat, family, observed, coords, commands in data.generate(seed):
            proposal, detail = logic.infer(observed)
            rng = data._rng(seed, repeat, "query-workload-v1")
            order = rng.permutation(len(commands[0]))
            row = dict(seed=seed, repeat=repeat, family=family, inference=detail,
                       input=binding(observed, coords, *commands, order), answered=proposal is not None)
            if proposal is not None:
                row.update(initial=binding(proposal), batches=[])
                for size in BATCHES:
                    subset = tuple(x[order[:size]] for x in commands)
                    results = [dict(mask=mask, **evaluate(observed, proposal, coords, subset, truth))
                               for mask, truth in data.worlds(proposal, coords)]
                    if ([r["mask"] for r in results] != list(range(8))
                            or any(r["steps"][0] != results[0]["steps"][0] for r in results)):
                        raise ValueError("invalid world set or first question")
                    row["batches"].append(dict(size=size, worlds=results))
            rows.append(row)
        print("measured", seed, flush=True)
    grid = {(s, r, f) for s in SEEDS for r in range(data.REPEATS) for f in data.FAMILIES}
    if len(rows) != len(grid) or {(r["seed"], r["repeat"], r["family"]) for r in rows} != grid:
        raise ValueError("incomplete proposal grid")
    return rows


def run(folder=None):
    start, head = clock(), head_sha()
    payload = dict(rows=study(), seeds=SEEDS, sources=sources(__file__, "revision-query-protocol.md"),
                   active_modules=["defer", "first_reads", "full"], internal_steps=data.DEPTH,
                   simulated_observations="one supplied plus 0 to 3 requests",
                   coverage="all answered proposals, eight worlds per batch",
                   known_deviations=["one affected rectangle", "exact external observations",
                                     "independent alternatives", "shared CPU"])
    save_or_audit(payload, folder, DOMAIN, start, head)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
