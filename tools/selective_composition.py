"""V5-B frozen comparison on labelled polygon actions. No model or rule changes."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
from time import perf_counter
import uuid

import numpy as np

from fold_lm.v05_benchmarks import selective_identity as logic, selective_identity_inputs as inputs
from tools import selective_identity_development as prior


DOMAIN = "selective-composition-v1"
SEEDS = (924101, 924202, 924303)
BUDGETS = (0, 1, 2, 4, 8, 16)


def polygon(seed, repeat, n):
    key = f"{DOMAIN}/{seed}/{repeat}/{n}".encode("ascii")
    rng = np.random.default_rng(int(sha256(key).hexdigest(), 16))
    code = rng.permutation(n)
    inverse = np.argsort(code)
    vertices = n//2
    step = np.arange(vertices)
    # Enumerate permutations of vertices. Resolve composition by exact action
    # on all vertices, independently of the two-step rule checker.
    actions = np.stack([(c//2 + (-1)**int(c % 2)*step) % vertices for c in code])
    index = {tuple(v): i for i, v in enumerate(actions)}
    table = np.array([[index[tuple(left[right])] for right in actions] for left in actions])
    pairs = inverse.reshape(2, vertices).T
    cols = pairs[rng.permutation(vertices)]
    visible = np.ones((n, n), dtype=bool)
    visible[pairs[:, :, None], cols[:, None, :]] = False
    j = rng.integers(vertices)
    block = np.ix_(pairs[j], cols[j])
    twin = table.copy()
    twin[block] = twin[block][::-1]
    return table, twin, visible


def two(observed):
    a, _ = logic.infer(observed, "column")
    b, _ = logic.infer(observed.T, "column")
    if b is None:
        return a
    if a is None or np.array_equal(a, b.T):
        return b.T.copy()
    return None


def assess(truth, visible):
    masked = np.where(visible, truth, -1)
    masked.setflags(write=False)
    choice = two(masked)
    out, info = logic.infer(masked, "search")
    rows = {}
    blocks = logic._blocks(masked)
    for mode, proposal in (("two", choice), ("search", out)):
        if proposal is None:
            rows[mode] = dict(status="abstain", prediction=None, detected=None)
            continue
        if not np.array_equal(proposal[visible], truth[visible]):
            raise ValueError("observed labels changed")
        # Diagnostic verification only, after freezing both predictions.
        failed = [bool(proposal[r[0], c[0]] != truth[r[0], c[0]]) for r, c, _ in blocks]
        if 4*sum(failed) != int((proposal != truth).sum()):
            raise ValueError("unexpected discrepancy outside whole blocks")
        rows[mode] = dict(status="wrong" if any(failed) else "correct", prediction=prior.digest(proposal),
                          detected=[int(any(failed[:b])) for b in BUDGETS])
    return dict(observed=prior.digest(masked), reference=prior.digest(truth),
                rules=info["rules"], result=rows)


def study():
    rows = []
    for seed in SEEDS:
        for repeat in range(8):
            for n in (8, 16, 32):
                table, twin, visible = polygon(seed, repeat, n)
                reference, mask = inputs._cell(seed, repeat, n)
                family = {"composition": (table, visible), "twin": (twin, visible),
                          "ring": (reference["ring"], mask), "transpose": (reference["transpose"], mask.T)}
                cells = {name: assess(*args) for name, args in family.items()}
                a, b = cells["composition"], cells["twin"]
                if (a["observed"] != b["observed"] or a["reference"] == b["reference"]
                        or any(a["result"][m]["prediction"] != b["result"][m]["prediction"]
                               for m in ("two", "search"))):
                    raise ValueError("inconsistent matched predictions")
                rows.extend(dict(seed=seed, repeat=repeat, n=n, family=name, **record)
                            for name, record in cells.items())
    return rows


def run(folder=None):
    start = perf_counter()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=prior.ROOT, text=True).strip()
    rows = study()
    files = prior.sources()
    for f in (Path(__file__).resolve(), prior.ROOT/"docs/selective-composition-protocol.md"):
        files[f.relative_to(prior.ROOT).as_posix()] = sha256(f.read_bytes()).hexdigest()
    payload = dict(rows=rows, sources=files, experiment_id=DOMAIN, native_test=False)
    if folder is not None:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if not all(saved[k] == v for k, v in payload.items()):
            raise ValueError("composition reproduction failed")
        print("verified", sha256(raw).hexdigest(), len(rows))
        return
    peak, method = prior._peak_rss()
    folder = prior.ROOT/"runs"/(DOMAIN+"-"+uuid.uuid4().hex)
    folder.mkdir(parents=True, exist_ok=False)
    print(folder, flush=True)
    manifest = dict(**payload, stage="V5-B development", commit_sha=head, python=platform.python_version(),
                    numpy=np.__version__, host=platform.system(), precision="CPU integer", gpu_used=False,
                    seconds=perf_counter()-start, peak_ram_bytes=peak, peak_method=method,
                    active_modules=["two", "search"], internal_steps=2, coverage="all 288 tables",
                    retrieval=0, external_acquisition=0, simulated_checks=BUDGETS,
                    known_deviations=["designed holes", "related paired inputs", "handwritten library"])
    print(prior._store(folder/"manifest.json", manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
