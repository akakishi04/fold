"""V5-B compare revisions of a hypothesized transition and its saved consequences."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter_ns as clock
import uuid

import numpy as np

from fold_lm.v05_benchmarks import revision_inputs as inputs, selective_identity as logic
from fold_lm.v05_benchmarks.revision_replay import Replay
from fold_lm.v05_benchmarks.revision_table import Belief
from fold_lm.v05_benchmarks.c371_route_experiment import _peak_rss
from tools.replay_value_development import ROOT, _store
from tools.revision_scores import oracle, score


DOMAIN = "revision-v1"
ARMS = ("frozen", "point", "reset", "full", "local")
KINDS = ("chain", "mixed")


def sources(module, procedure):
    files = {Path(m.__file__).resolve() for name, m in tuple(sys.modules.items())
             if name.startswith(("fold_lm.", "tools.")) and getattr(m, "__file__", None)
             and Path(m.__file__).resolve().is_relative_to(ROOT)}
    files.update((Path(module).resolve(), ROOT/"docs"/procedure))
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in files}


def binding(*arrays):
    h = sha256()
    for array in arrays:
        x = np.ascontiguousarray(array)
        h.update(str((x.shape, x.dtype.str)).encode())
        h.update(x.tobytes())
    return h.hexdigest()


def case(observed, proposal, commands, arm, evidence):
    """The measured path receives one new fact, never the table of true answers."""
    if arm not in ARMS:
        raise ValueError("unknown revision arm")
    begin = clock()
    state = Belief(observed, proposal, "block" if arm in ("full", "local") else arm)
    cache = Replay(state.table, *commands, local=arm == "local")
    ready = clock()
    delta = state.observe(*evidence)
    reads, scanned = cache.replace(state.table) if len(delta) else (0, 0)
    end = clock()
    return state, cache, dict(changed=len(delta), reads=reads, scanned=scanned,
                              state_bytes=state.state_bytes()+sum(a.nbytes for a in cache.arrays()),
                              index_bytes=cache.arrays()[-1].nbytes if arm == "local" else 0,
                              build_ns=ready-begin, update_ns=end-ready)


def check(state, cache, commands, facts, prior, reference, table):
    if not np.array_equal(facts, state.facts):
        raise ValueError("lost or fabricated observations")
    if not np.array_equal(cache.history, oracle(state.table, *commands)):
        raise ValueError("saved revision differs from complete replay")
    if (state.table[state.confirmed] != table[state.confirmed]).any():
        raise ValueError("wrong confirmed state")
    return dict(outcome=score(reference, prior, cache.history), digest=binding(cache.history),
                certified=int(state.confirmed.sum()), raw=int((facts >= 0).sum()))


def measure(commands, observed, proposal, table, cell, offset):
    x, y = map(int, cell)
    evidence = (x, y, int(table[x, y]))
    facts = observed.copy()
    facts[x, y] = evidence[2]
    prior = oracle(proposal, *commands)
    reference = oracle(table, *commands)
    result = {}
    order = ARMS[offset:]+ARMS[:offset]
    for sequence in (order, order[::-1]):
        for arm in sequence:
            state, cache, cost = case(observed, proposal, commands, arm, evidence)
            report = check(state, cache, commands, facts, prior, reference, table)
            setup, duration = cost.pop("build_ns"), cost.pop("update_ns")
            summary = dict(**report, **cost, table=score(table, proposal, state.table))
            row = result.setdefault(arm, dict(summary=summary, build_ns=[], update_ns=[]))
            if row["summary"] != summary:
                raise ValueError("non-reproducible intervention")
            row["build_ns"].append(setup)
            row["update_ns"].append(duration)
    if result["local"]["summary"]["digest"] != result["full"]["summary"]["digest"]:
        raise ValueError("local and full disagree")
    return dict(arm=result, commands=binding(*commands), evidence=evidence,
                table_reads=int((commands[2] < 0).sum()), prior=binding(prior), truth=binding(reference))


def study():
    rows = []
    for seed in inputs.SEEDS:
        for repeat, n, family, observed, base, blocks in inputs.generate(seed):
            proposal, detail = logic.infer(observed)
            row = dict(seed=seed, repeat=repeat, n=n, family=family, layout=binding(observed, base, blocks),
                       inference=detail, answered=proposal is not None)
            if proposal is not None:
                truth = inputs.world(base, blocks, 1)
                if not np.array_equal(observed[observed >= 0], truth[observed >= 0]):
                    raise ValueError("changed visible evidence")
                row.update(base_errors=int((proposal != base).sum()), initial=binding(proposal))
                for j, kind in enumerate(KINDS):
                    commands = inputs.programs(seed, repeat, n, kind)
                    row[kind] = measure(commands, observed, proposal, truth, blocks[0, 0],
                                        (len(rows)+j) % len(ARMS))
            rows.append(row)
        print("measured", seed, flush=True)
    grid = {(s, i, n, f) for s in inputs.SEEDS for i in range(inputs.REPEATS)
            for n in inputs.SIZES for f in inputs.FAMILIES}
    if (len(rows) != len(grid)
            or {(r["seed"], r["repeat"], r["n"], r["family"]) for r in rows} != grid):
        raise ValueError("incomplete proposal grid")
    return rows


def stripped(rows):
    # Elapsed times are observations, not reproducibility targets.
    data = json.loads(json.dumps(rows))
    for r in data:
        if r["answered"]:
            for kind in KINDS:
                for arm in ARMS:
                    block = r[kind]["arm"][arm]
                    for k in ("build_ns", "update_ns"):
                        times = block.pop(k)
                        if len(times) != 2 or min(times) <= 0:
                            raise ValueError("invalid timing records")
    return data


def save_or_audit(payload, folder, domain, start, head, normalize=lambda x: x):
    payload = json.loads(json.dumps(payload, allow_nan=False))
    if folder is not None:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if (saved["experiment_id"] != domain or saved["native_test"] is not False
                or any(saved[key] != value for key, value in payload.items() if key != "rows")
                or normalize(saved["rows"]) != normalize(payload["rows"])):
            raise ValueError("study reproduction mismatch")
        print("verified", sha256(raw).hexdigest(), len(saved["sources"]), len(saved["rows"]))
        return
    peak, method = _peak_rss()
    path = ROOT/"runs"/(domain+"-"+uuid.uuid4().hex)
    path.mkdir(parents=True, exist_ok=False)
    print(path, flush=True)
    manifest = dict(**payload, experiment_id=domain, stage="V5-B development", commit_sha=head,
                    python=platform.python_version(), numpy=np.__version__, host=platform.system(),
                    precision="CPU integer", gpu_used=False, peak_vram_bytes=0, native_test=False,
                    serialized_bytes=len(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()),
                    seconds=(clock()-start)/1.e9, peak_ram_bytes=peak, peak_method=method,
                    retrieval=0, external_acquisition=0)
    print(_store(path/"manifest.json", manifest))


def head_sha():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def run(folder=None):
    start, head = clock(), head_sha()
    rows = study()
    stripped(rows)
    payload = dict(rows=rows, seeds=inputs.SEEDS, sources=sources(__file__, "revision-protocol.md"), active_modules=ARMS,
                   internal_steps=inputs.DEPTH, coverage="all answered proposals in both workloads",
                   simulated_observations=1, known_deviations=["hidden block design", "conditional on proposal",
                   "logical numeric storage excludes Python headers", "shared CPU"])
    save_or_audit(payload, folder, DOMAIN, start, head, stripped)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
