"""Audit existing DEV/CHECK outputs. Never choose or export a deployment threshold."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from fold_lm.v05_benchmarks import replay_value
from fold_lm.v05_benchmarks.replay_inputs import DOMAIN, SEEDS
from tools import replay_value_summary as summary


def _verify(path, descriptor):
    raw = path.read_bytes()
    if len(raw) != descriptor["bytes"] or sha256(raw).hexdigest() != descriptor["sha256"]:
        raise ValueError("audit input changed")


def allocation(arrays):
    truth = arrays["map_flip"] | arrays["bit_flip"]
    loss = .5*(arrays["map_loss"] + arrays["bit_loss"])
    learned = arrays["learned"]
    dual = arrays["dual"]
    result = {}
    for name, mask in (("added", learned & ~dual), ("dropped", dual & ~learned),
                       ("neither", ~dual & ~learned), ("both", dual & learned)):
        result[name] = dict(n=int(mask.sum()), changed=int((truth & mask).sum()),
                            mass=math.fsum(loss[mask]))
    # Descriptive ranking on a completed batch. This cannot act on a single
    # incoming query: it uses the batch sizes and the other proposal scores.
    k = (3 * int(dual.sum()))//4
    matched = {}
    for name, priority in (("learned", arrays["value"]), ("simple", -arrays["minimum"])):
        order = np.argsort(-priority, kind="stable")
        if 0 < k < len(order) and priority[order[k-1]] == priority[order[k]]:
            raise ValueError("unresolved tie at diagnostic cutoff")
        kept = order[k:]
        matched[name] = dict(n=k, map_flip=int(arrays["map_flip"][kept].sum()),
                             bit_flip=int(arrays["bit_flip"][kept].sum()),
                             mass=math.fsum(loss[kept]))
    return dict(overlap=result, same_count=matched)


def break_even(teacher_ns, times):
    base, trial = times["dual"], times["learned"]
    savings = base["ns"]/base["runs"] - trial["ns"]/trial["runs"]
    return math.ceil(teacher_ns / savings) if savings > 0 else None


def _check_cells(cells, arrays, policy):
    if (not np.array_equal(arrays["learned"], arrays["value"] > policy.threshold)
            or not np.array_equal(arrays["simple"], arrays["minimum"] < policy.simple_threshold)
            or not np.array_equal(arrays["dual"], arrays["minimum"] < .01)
            or np.any(arrays["learned"] & (arrays["minimum"] >= policy._skip))):
        raise ValueError("frozen thresholds changed")
    i = 0
    for cell in cells:
        for arm, metrics in cell["scores"].items():
            n = metrics["count"]
            group = slice(i, i+n)
            kept = ~arrays[arm][group]
            if n - kept.sum() != metrics["reroutes"]:
                raise ValueError("trigger count mismatch")
            for kind in ("map", "bit"):
                count = int((arrays[kind+"_flip"][group] & kept).sum())
                error = math.fsum(arrays[kind+"_loss"][group] * kept)/n
                if count != metrics[kind+"_flip"] or error != metrics[kind+"_loss"]:
                    raise ValueError("score mismatch")
        i += n
    if i != len(arrays["value"]):
        raise ValueError("case coverage mismatch")


def audit(folder):
    raw = (folder/"manifest.json").read_bytes()
    manifest = json.loads(raw)
    if (manifest["experiment_id"] != DOMAIN or manifest["native_test"] is not False
            or tuple(item["seed"] for item in manifest["seeds"]) != SEEDS):
        raise ValueError("unexpected development input")
    results, primary, check = [], [], []
    for item in manifest["seeds"]:
        seed, train = item["seed"], item["train"]
        model = folder / f"{seed}-policy.json"
        records = folder / f"{seed}-cells.json"
        _verify(model, train["policy"])
        _verify(records, item["cells"])
        policy = replay_value.Policy.restore(json.loads(model.read_bytes()))
        cells = json.loads(records.read_bytes())
        for stage, output in (("DEV", primary), ("CHECK", check)):
            group = [c for c in cells if c["stage"] == stage]
            evidence = item[stage.lower()]
            path = folder / f"{seed}-{stage}.npz"
            _verify(path, evidence["audit"])
            with np.load(path, allow_pickle=False) as data:
                arrays = dict(data)
            _check_cells(group, arrays, policy)
            if summary.summarize(group) != evidence["scores"]:
                raise ValueError("aggregate mismatch")
            if stage == "DEV":
                if summary.timing(group) != item["time"]:
                    raise ValueError("timing mismatch")
                results.append(dict(seed=seed, **allocation(arrays),
                                    break_even=break_even(train["ns"]["total"], item["time"])))
            output.extend(group)
    if (summary.summarize(primary) != manifest["dev"] or summary.summarize(check) != manifest["check"]
            or summary.timing(primary) != manifest["time"] or summary.paired(primary) != manifest["intervals"]):
        raise ValueError("pooled result mismatch")
    return dict(original_sha256=sha256(raw).hexdigest(), post_hoc=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(audit(parser.parse_args().folder), allow_nan=False))
