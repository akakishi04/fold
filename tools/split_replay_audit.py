"""Verify V5-B split replay development records without fitting or re-timing."""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path

import numpy as np

from fold_lm.v05_benchmarks import split_inputs as inputs
from fold_lm.v05_benchmarks import split_replay
from tools import split_replay_summary as summary
from tools import split_replay_timing as timing


ROOT = Path(__file__).resolve().parents[1]
_MASKS = (*timing.ARMS[2:], "escalate")
_PARTIAL = ("suffix", "cascade")


def _read(path, descriptor):
    raw = path.read_bytes()
    if len(raw) != descriptor["bytes"] or sha256(raw).hexdigest() != descriptor["sha256"]:
        raise ValueError(f"stored file changed: {path.name}")
    return raw


def _sources(files):
    expected = {Path(m.__file__).resolve().relative_to(ROOT).as_posix()
                for m in (inputs, split_replay, summary, timing)}
    expected.update(("tools/split_replay_development.py", "tools/replay_value_development.py",
                     "docs/split-replay-protocol.md"))
    if not expected <= files.keys():
        raise ValueError("missing split replay sources")
    for name, value in files.items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or sha256(path.read_bytes()).hexdigest() != value:
            raise ValueError(f"source mismatch: {name}")


def _validate(arrays):
    n = len(arrays["dual"])
    if not n or any(a.shape != (n,) for a in arrays.values()):
        raise ValueError("inconsistent case coverage")
    if any(arrays[k].dtype != np.bool_ for k in _MASKS):
        raise ValueError("expected Boolean triggers")
    if (any(not np.array_equal(arrays[k], arrays["dual"]) for k in _PARTIAL)
            or np.any(arrays["escalate"] & ~arrays["dual"])):
        raise ValueError("invalid suffix or escalation decision")
    for prefix in ("", "patch_"):
        for kind in ("map", "bit"):
            flip = arrays[prefix+kind+"_flip"]
            loss = arrays[prefix+kind+"_loss"]
            if (flip.dtype != np.bool_ or loss.dtype != np.float64 or not np.isfinite(loss).all()
                    or np.any((loss < 0.) | (loss > 1. + 1.e-14)) or np.any((loss > 0.) & ~flip)):
                raise ValueError("invalid recorded outcome")
    return n


def _scores(a, arm):
    """Recover selected outcomes, including incorrect patches of correct proposals."""
    n = len(a["dual"])
    zero = np.zeros(n, dtype=np.bool_)
    fired = a[arm] if arm in _MASKS else zero
    if arm in _PARTIAL:
        patched = fired if arm == "suffix" else fired & ~a["escalate"]
    else:
        patched = zero
    kept = ~fired if arm != "cutset" else zero
    result = dict(count=n, reroutes=int(fired.sum()))
    for kind in ("map", "bit"):
        flip, loss = kind+"_flip", kind+"_loss"
        result[flip] = int(np.count_nonzero((a[flip] & kept) | (a["patch_"+flip] & patched)))
        result[loss] = math.fsum(np.where(kept, a[loss], np.where(patched, a["patch_"+loss], 0.)))/n
    result["loss"] = .5*(result["map_loss"]+result["bit_loss"])
    return result


def _timed(cell, a):
    expected = ((p, i, arm) for p in (0, 1) for i in range(timing.SAMPLE)
                for arm in timing._order(i, p))
    for row, (p, i, arm) in zip(cell["timings"], expected, strict=True):
        fired = bool(arm in _MASKS and a[arm][i])
        patch = fired and arm in _PARTIAL
        full = (fired and not patch) or (arm == "cascade" and bool(a["escalate"][i]))
        steps = int(patch) + cell["depth"]*int(full)
        if ((row["repeat"], row["i"], row["arm"]) != (p, i, arm)
                or row["rerouted"] != fired or row["full"] != full or row["steps"] != steps):
            raise ValueError("timing order or recorded work mismatch")


def _check_cells(cells, arrays):
    total = _validate(arrays)
    offset = 0
    for cell in cells:
        scores = cell["scores"]
        n = scores["product"]["count"]
        if type(n) is not int or n < 1 or offset+n > total or set(scores) != set(timing.ARMS):
            raise ValueError("invalid cell coverage")
        a = {k: v[offset:offset+n] for k, v in arrays.items()}
        for arm in timing.ARMS:
            if _scores(a, arm) != scores[arm]:
                raise ValueError(f"outcome mismatch for {arm}")
            fired = scores[arm]["reroutes"]
            partial = fired if arm in _PARTIAL else 0
            full = int(a["escalate"].sum()) if arm == "cascade" else fired-partial
            if cell["work"][arm] != dict(full=full, steps=full*cell["depth"]+partial):
                raise ValueError(f"work mismatch for {arm}")
        if cell["stage"] == "DEV":
            _timed(cell, a)
        offset += n
    if offset != total:
        raise ValueError("incomplete audit rows")


def _work(cells):
    return {arm: {key: sum(c["work"][arm][key] for c in cells) for key in ("full", "steps")}
            for arm in timing.ARMS}


def _inputs(seed, stage, expected, cells=None):
    """Regenerate only deterministic inputs. No trajectory evaluation."""
    digest = sha256()
    source = inputs.generate(seed, stage)
    if cells is None:
        for sample in source:
            digest.update(sample["digest"].encode("ascii"))
    else:
        keys = ("seed", "stage", "n", "wiring_id", "family", "depth", "template", "digest")
        for sample, record in zip(source, cells, strict=True):
            if (any(sample[k] != record[k] for k in keys)
                    or len(sample["incoming"]) != record["scores"]["product"]["count"]):
                raise ValueError("input identity or cell population changed")
            digest.update(sample["digest"].encode("ascii"))
    if digest.hexdigest() != expected:
        raise ValueError(f"input digest mismatch for {seed} {stage}")


def audit(folder):
    folder = Path(folder)
    raw = (folder/"manifest.json").read_bytes()
    manifest = json.loads(raw)
    if (manifest["experiment_id"] != inputs.DOMAIN or manifest["native_test"] is not False
            or tuple(item["seed"] for item in manifest["seeds"]) != inputs.SEEDS
            or tuple(manifest["active_modules"]) != timing.ARMS
            or manifest["timed_rows_per_cell"] != timing.SAMPLE):
        raise ValueError("unexpected split replay development input")
    _sources(manifest["source_files"])
    primary, check = [], []
    for item in manifest["seeds"]:
        seed, train = item["seed"], item["train"]
        model = json.loads(_read(folder/f"{seed}-policy.json", train["policy"]))
        split_replay.Policy.restore(model)
        _inputs(seed, "FIT", train["fit_sha256"])
        _inputs(seed, "CAL", train["cal_sha256"])
        cells = json.loads(_read(folder/f"{seed}-cells.json", item["cells"]))
        if any(c["stage"] not in ("DEV", "CHECK") for c in cells):
            raise ValueError("unexpected evaluation stage")
        for stage, output in (("DEV", primary), ("CHECK", check)):
            group = [c for c in cells if c["stage"] == stage]
            evidence = item[stage.lower()]
            _inputs(seed, stage, evidence["inputs_sha256"], group)
            data = _read(folder/f"{seed}-{stage}.npz", evidence["audit"])
            with np.load(BytesIO(data), allow_pickle=False) as z:
                _check_cells(group, dict(z))
            if (summary.summarize(group) != evidence["scores"] or _work(group) != evidence["work"]
                    or sum(c["checked"] for c in group) != evidence["checked"]
                    or max(c["max_delta"] for c in group) != evidence["max_delta"]
                    or not 0. <= evidence["max_delta"] <= 1.e-10):
                raise ValueError(f"aggregate mismatch for {seed} {stage}")
            if stage == "DEV" and summary.timing(group) != item["time"]:
                raise ValueError(f"timing mismatch for {seed}")
            output.extend(group)
    for key, group in (("dev", primary), ("check", check)):
        if summary.summarize(group) != manifest[key] or _work(group) != manifest[key+"_work"]:
            raise ValueError(f"pooled mismatch for {key}")
    if (summary.timing(primary) != manifest["time"]
            or {a: summary.paired(primary, a) for a in ("split", "suffix", "cascade")} != manifest["intervals"]):
        raise ValueError("pooled timing or paired interval mismatch")
    return dict(original_sha256=sha256(raw).hexdigest(), sources=len(manifest["source_files"]),
                dev=manifest["dev"]["product"]["count"], check=manifest["check"]["product"]["count"],
                timings=sum(len(c["timings"]) for c in primary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(audit(parser.parse_args().folder), allow_nan=False))
