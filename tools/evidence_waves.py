"""Post hoc round counting on the scoped study. No actual acquisition."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from fold_lm.v05_benchmarks.evidence_replay import EvidenceReplay
from tools import scoped_evidence_development as parent
from tools.revision_development import binding, clock, head_sha, oracle, save_or_audit, sources

DOMAIN = "evidence-waves-v1"


def group(facts, commands, answer):
    """Request every distinct current first gap at once, then rebuild from facts.

    The cost model counts response rounds and cells only. The observer receives
    the complete packet before exposing any of its responses.
    """
    current = facts.copy()
    packets = []
    while True:
        model = EvidenceReplay(current, commands)
        pending = sorted(model.requests())
        if not pending:
            return current, model.history, packets
        if any(current[p] >= 0 for p in pending):
            raise ValueError("repeated request")
        values = np.asarray(answer(tuple(pending)))
        if (values.shape != (len(pending),) or values.dtype.kind not in "iu"
                or (values < 0).any() or (values >= len(current)).any()):
            raise ValueError("invalid response packet")
        current[tuple(np.array(pending).T)] = values
        packets.append(pending)


def replay(row, observed, commands, order, a, b):
    stored = {}
    results = []
    for t, (rev, serial) in enumerate(zip(parent.ORDER, row["arms"]["keyed"], strict=True)):
        truth = a if rev == "A" else b
        before = stored.get(rev, observed)
        ix = order[t*parent.SIZE:(t+1)*parent.SIZE]
        subset = tuple(x[ix] for x in commands)
        after, history, packets = group(before, subset, lambda cells: [truth[p] for p in cells])
        requested = [p for packet in packets for p in packet]
        if (sorted(requested) != sorted(serial["asked"])
                or binding(before, after, history) != serial["digest"]
                or not np.array_equal(history, oracle(truth, *subset))):
            raise ValueError("observation or history mismatch with serial execution")
        results.append(dict(packet_sizes=list(map(len, packets)), serial=len(requested),
                            eager=0 if rev in stored else int((observed < 0).sum()),
                            digest=serial["digest"]))
        stored[rev] = after
    return results


def study():
    baseline = parent.study()
    grid = {(r["seed"], r["repeat"], r["family"]): r for r in baseline}
    rows = []
    for seed in parent.SEEDS:
        for repeat, family, observed, coords, commands in parent.data.generate(seed):
            prior = grid.pop((seed, repeat, family))
            row = dict(seed=seed, repeat=repeat, family=family, answered=prior["answered"])
            order = parent.data._rng(seed, repeat, "reuse-order-v1").permutation(len(commands[0]))
            order = order[:parent.SIZE*len(parent.ORDER)]
            if binding(observed, coords, *commands, order) != prior["input"]:
                raise ValueError("wrong stream")
            if row["answered"]:
                proposal, _ = parent.logic.infer(observed)
                _, a = next(parent.data.worlds(proposal, coords))
                b = a.copy()
                p = prior["changed"]
                b[p] = (b[p]+1) % len(a)
                if binding(a, b) != prior["worlds"]:
                    raise ValueError("wrong worlds")
                row.update(batches=replay(prior, observed, commands, order, a, b),
                           input=prior["input"], worlds=prior["worlds"])
            rows.append(row)
    if grid:
        raise ValueError("missing cases")
    return rows


def run(folder=None):
    start, head = clock(), head_sha()
    payload = dict(rows=study(), seeds=parent.SEEDS, sources=sources(__file__, "evidence-waves.md"),
                   internal_steps=parent.data.DEPTH, active_modules=["keyed", "group", "eager"],
                   simulated_observations="distinct requested cells per synchronous round",
                   coverage="all answered proposals from the scoped study", known_deviations=[
                       "post hoc reuse of data", "unlimited packet size", "ideal additive cost",
                       "no CPU or waiting time comparison"])
    save_or_audit(payload, folder, DOMAIN, start, head)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
