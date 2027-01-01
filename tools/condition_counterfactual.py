"""V5-B follow-up. Audit split overlap and remove candidate hints with frozen weights."""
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
import torch

from tools import condition_length_development as ref


DOMAIN = "condition-counterfactual-v1"
EVIDENCE = "6ce3ab49fcfb45ef9272edf06b57acaf61b8926b62d4d6e477fa37f13be5d7c1"
EXAMPLES = ref.old.ConditionExamples


def _ids(data):
    code = data.initial_values.clone()
    for j in range(3):
        code = 16*code + 8*data.operations[:, j] + data.candidates[:, j]
    return set(code.tolist())


def _examples(initial, ops, values):
    data = EXAMPLES(initial, ops, values, ref.old.authoritative_targets(initial, ops, values))
    ref._verify(data)
    return data


def _unseen(exclude):
    code = torch.tensor(sorted(set(range(8*16**3))-exclude), dtype=torch.int64)
    events = (code[:, None] >> torch.tensor([8, 4, 0])) & 15
    data = _examples(code >> 12, events >> 3, events & 7)
    if _ids(data) != set(code.tolist()):
        raise ValueError("short input enumeration mismatch")
    return data


def _short(meta):
    train, validation = [], []
    for seed in ref.inputs.SEEDS:
        a, b = ref.old.make_condition_splits(ref.old.ConditionTaskConfig(), train_examples=1024,
                                           validation_examples=512, seed=seed+100)
        if (ref.inputs.binding(a), ref.inputs.binding(b)) != (meta[seed]["train"], meta[seed]["short"]):
            raise ValueError("different training or validation split")
        train.append(_ids(a))
        validation.append(_ids(b))
    overlap = [[len(v & t) for t in train] for v in validation]
    if any(r[i] for i, r in enumerate(overlap)):
        raise ValueError("same-model overlap")
    return overlap, _unseen(set().union(*train, *validation))


def paired_inputs(seed, pattern):
    key = f"{DOMAIN}/{seed}/{pattern}".encode()
    rng = np.random.default_rng(int(sha256(key).hexdigest(), 16))
    ops = np.zeros((32, 64), dtype=np.int64)
    if pattern == "mixed":
        ops[:, :32] = 1
        ops = rng.permuted(ops, axis=1)
    elif pattern in ("early", "late"):
        ops[:, 0 if pattern == "early" else -1] = 1
    elif pattern != "hold":
        raise ValueError("invalid condition pattern")
    candidates = rng.integers(8, size=ops.shape, dtype=np.int64)
    return _examples(torch.arange(8).repeat(32), torch.from_numpy(ops.repeat(8, axis=0)),
                     torch.from_numpy(candidates.repeat(8, axis=0)))


def grouped(data, predicted):
    if predicted.shape != data.targets.shape or data.size % 8:
        raise ValueError("unmatched initial state groups")
    for a in (data.candidates, data.operations):
        groups = a.view(-1, 8, a.shape[1])
        if not (groups == groups[:, :1]).all():
            raise ValueError("different histories within a group")
    if not (data.initial_values.view(-1, 8) == torch.arange(8)).all():
        raise ValueError("missing initial state")
    good = (predicted == data.targets).view(-1, 8, predicted.shape[1]).all(dim=1)
    written = data.operations[::8].cumsum(dim=1) > 0
    written = torch.cat((torch.zeros_like(written[:, :1]), written), dim=1)
    return dict(groups=len(good), complete=int(good.all(dim=1).sum()),
                before=int((good | written).all(dim=1).sum()),
                after=int(((good | ~written).all(dim=1) & written.any(dim=1)).sum()),
                with_write=int(written.any(dim=1).sum()))


def _load(folder):
    raw = (folder/"manifest.json").read_bytes()
    saved = json.loads(raw)
    identity = [[r["seed"], r["core"], r["variant"], r["train"], r["short"], r["stats"]["frozen"]]
                for r in saved["trained"]]
    if sha256(json.dumps(identity, separators=(",", ":")).encode()).hexdigest() != EVIDENCE:
        raise ValueError("different splits, assignments or learned tensors")
    for name, digest in saved["sources"].items():
        if sha256((ref.ROOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError("original sources differ")
    states, splits = {}, {}
    for row in saved["trained"]:
        a, b, c = row["seed"], row["core"], row["variant"]
        path = folder/f"{a}-{b}-{c}.pt"
        if sha256(path.read_bytes()).hexdigest() != row["checkpoint"]:
            raise ValueError("different checkpoint")
        states[a, b, c] = torch.load(path, weights_only=True, map_location="cpu")
        if ref._binding(states[a, b, c]) != row["stats"]["frozen"]:
            raise ValueError("incorrect restored model")
        splits[a] = row
    return states, splits


@torch.inference_mode()
def evaluate(folder):
    states, splits = _load(folder)
    overlap, short = _short(splits)
    rows, small = [], []
    for seed in ref.inputs.SEEDS:
        for core in ref.CORES:
            model = ref.net.Model(core, 3)
            model.load_state_dict(states[seed, core, "original"])
            small.append(dict(seed=seed, core=core, scores={
                v: ref.score(model, short, v) for v in ("original", "both")}))
        for pattern in ref.inputs.PATTERNS:
            data = paired_inputs(seed, pattern)
            scores = {}
            for core in ref.CORES:
                model = ref.net.Model(core, 64).eval()
                model.load_state_dict(states[seed, core, "original"])
                scores[core] = {}
                for variant in ref.VARIANTS:
                    mode = variant
                    if variant == "trained":
                        model.load_state_dict(states[seed, core, "both"])
                        mode = "both"
                    logits = model(data.initial_values, data.operations, data.candidates, variant=mode)
                    if not torch.isfinite(logits).all():
                        raise ValueError("invalid prediction")
                    scores[core][variant] = grouped(data, logits.argmax(dim=-1))
            rows.append(dict(seed=seed, pattern=pattern, digest=ref.inputs.binding(data), scores=scores))
    return dict(overlap=overlap, short=ref.inputs.binding(short), small=small, rows=rows)


def main(parent, audit=None):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    begin = perf_counter()
    result = evaluate(parent)
    sources = ref._source()
    for path in (Path(__file__).resolve(), ref.ROOT/"docs/condition-counterfactual-protocol.md"):
        sources[path.relative_to(ref.ROOT).as_posix()] = sha256(path.read_bytes()).hexdigest()
    if audit:
        raw = (audit/"manifest.json").read_bytes()
        saved = json.loads(raw)
        if (saved["sources"] != sources or saved["result"] != result or saved["parent"] != EVIDENCE
                or saved["experiment_id"] != DOMAIN):
            raise ValueError("audit mismatch")
        print("verified", sha256(raw).hexdigest(), len(result["rows"]))
        return
    peak, method = ref._peak_rss()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ref.ROOT, text=True).strip()
    folder = ref.ROOT/"runs"/("condition-counterfactual-"+uuid.uuid4().hex)
    folder.mkdir(exist_ok=False, parents=True)
    print(folder, flush=True)
    manifest = dict(experiment_id=DOMAIN, commit_sha=head, sources=sources, parent=EVIDENCE,
                    stage="V5-B development", python=platform.python_version(), numpy=np.__version__,
                    torch=str(torch.__version__), gpu_used=False, precision="CPU float32", result=result,
                    active_modules=ref.CORES, internal_steps=[3, 64], native_test=False,
                    coverage="all 8 initial values per stream", retrieval=0, external_acquisition=0,
                    seconds=perf_counter()-begin, peak_ram_bytes=peak, peak_method=method,
                    known_deviations=["post-study diagnostic", "teacher routing", "dependent rows"])
    print(ref._store(folder/"manifest.json", manifest), result["overlap"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    main(args.parent, args.audit)
