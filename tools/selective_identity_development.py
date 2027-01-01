"""V5-B comparison of visible-only identity induction and two fixed controls."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter
import uuid

import numpy as np

from fold_lm.v05_benchmarks import selective_identity as logic, selective_identity_inputs as inputs
from fold_lm.v05_benchmarks.c371_route_experiment import _peak_rss
from tools.replay_value_development import ROOT, _store


MODES = ("latin", "column", "search")


def sources():
    files = {Path(module.__file__).resolve() for name, module in tuple(sys.modules.items())
             if name.startswith(("fold_lm.", "tools.")) and getattr(module, "__file__", None)
             and Path(module.__file__).resolve().is_relative_to(ROOT)}
    files.update((Path(__file__).resolve(), ROOT/"docs/selective-identity-protocol.md"))
    return {f.relative_to(ROOT).as_posix(): sha256(f.read_bytes()).hexdigest() for f in files}


def digest(a):
    return sha256(np.ascontiguousarray(a, dtype="<i8")).hexdigest()


def measure(table, visible):
    masked = np.where(visible, table, -1)
    masked.setflags(write=False)
    predicted = {mode: logic.infer(masked, mode) for mode in MODES}
    result = {}
    for mode, (answer, report) in predicted.items():
        if answer is None:
            result[mode] = dict(status="abstain", digest=None, errors=None, details=report)
            continue
        if (not np.array_equal(answer[visible], table[visible])
                or not np.all(np.sort(answer, axis=1) == np.arange(len(table)))
                or not np.all(np.sort(answer.T, axis=1) == np.arange(len(table)))):
            raise ValueError("invalid completion")
        errors = int((answer != table).sum())
        result[mode] = dict(status="wrong" if errors else "correct", digest=digest(answer),
                            errors=errors, details=report)
    return dict(reference=digest(table), observed=digest(masked), result=result)


def evaluate():
    rows = {}
    for seed in inputs.SEEDS:
        for repeat, n, family, table, visible in inputs.generate(seed):
            key = seed, repeat, n, family
            if key in rows:
                raise ValueError("duplicate table")
            rows[key] = dict(seed=seed, repeat=repeat, n=n, family=family, **measure(table, visible))
        for repeat in range(inputs.REPEATS):
            for n in inputs.SIZES:
                ring, twin = [rows[seed, repeat, n, f] for f in ("ring", "twin")]
                if (ring["observed"] != twin["observed"] or ring["reference"] == twin["reference"]
                        or any(ring["result"][m]["digest"] != twin["result"][m]["digest"] for m in MODES)):
                    raise ValueError("identical observations require identical predictions")
    expected = {(s, r, n, f) for s in inputs.SEEDS for r in range(inputs.REPEATS)
                for n in inputs.SIZES for f in inputs.FAMILIES}
    if rows.keys() != expected:
        raise ValueError("incomplete identity comparison")
    return list(rows.values())


def totals(rows):
    return {m: {v: sum(row["result"][m]["status"] == v for row in rows)
                for v in ("correct", "wrong", "abstain")} for m in MODES}


def run(folder=None):
    start = perf_counter()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    rows = evaluate()
    groups = {f: totals([r for r in rows if r["family"] == f]) for f in inputs.FAMILIES}
    data = dict(rows=rows, groups=groups, sources=sources(), experiment_id=inputs.DOMAIN, native_test=False)
    if folder is not None:
        raw = (folder/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if not all(v == saved[k] for k, v in data.items()):
            raise ValueError("inconsistent identity audit")
        print("verified", sha256(raw).hexdigest(), len(rows))
        return
    peak, method = _peak_rss()
    folder = ROOT/"runs"/(inputs.DOMAIN+"-"+uuid.uuid4().hex)
    folder.mkdir(parents=True, exist_ok=False)
    print(folder, flush=True)
    manifest = dict(**data, stage="V5-B development", commit_sha=head, python=platform.python_version(),
                    numpy=np.__version__, host=platform.system(), precision="CPU integer", gpu_used=False,
                    seconds=perf_counter()-start, peak_ram_bytes=peak, peak_method=method,
                    active_modules=MODES, internal_steps=2, coverage="all tables including abstentions",
                    retrieval=0, external_acquisition=0, known_deviations=[
                        "designed missingness", "finite hand-specified grammar", "paired controls"])
    print(_store(folder/"manifest.json", manifest), groups)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    run(parser.parse_args().audit)
