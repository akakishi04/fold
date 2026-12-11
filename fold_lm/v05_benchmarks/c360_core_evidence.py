"""C360 saved-only byte-LM evidence reconstruction; no torch or model imports.

The nine owners are checked against paired seed/batch/initial-state contracts.
The complete local float64 logit files support independent logsumexp and NLL
reconstruction. Public output is bounded aggregate evidence, never corpus text
or the logit payload. Native validation rejects software-fixture plans.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np


EXPERIMENT_ID = "C360-v5f-causal-byte-core-comparison"
STAGE = "V5-F-CAUSAL-BYTE-CORE-COMPARISON"
REVISION = "C360-R0"
SEEDS = (360001, 360002, 360003)
ARMS = ("gru64", "core64", "gru88")
SPLITS = ("TRAIN_PROBE", "DEV", "TEST")
PHASES = ("initial", "final")
VOCAB = 259
PAD, BOS, EOS = 256, 257, 258
SPECIFICATION = {
    "schema": "fold-c360-specification-v1",
    "experiment_id": EXPERIMENT_ID, "stage": STAGE, "revision": REVISION,
    "seeds": list(SEEDS), "arms": list(ARMS),
    "model": {"kind": "causal-byte-gru-fixed-core-comparison-v1", "width": 64,
              "wide_width": 88, "vocab_size": VOCAB, "layers": 1, "dropout": 0.0,
              "core": {"arm": "core64", "class": "HighPrecisionFixedRoutingCore",
                       "slots": 1, "modules": 1, "hidden_mult": 2,
                       "internal_steps": 2, "route": 0,
                       "state": "per-position zero working state; causal GRU context"},
              "parameters": {"gru64": 58499, "core64": 91971, "gru88": 93011},
              "dtype": "float64", "device": "cpu", "cpu_threads": 2,
              "initial_pairing": "copy core64 common backbone into independent gru64 storage",
              "fit_order": "rotate ARMS left by seed index"},
    "training": {"updates_per_owner": 512, "batch_size": 8, "window": 128,
                 "checkpoint_step": 256, "optimizer": "Adam", "learning_rate": 0.003,
                 "betas": [0.9, 0.999], "eps": 1e-8, "weight_decay": 0.0,
                 "foreach": False, "amsgrad": False, "clip_grad_norm": 1.0,
                 "schedule": "c360-window-v1", "state_reset": "every-window",
                 "paired_batches": "identical for all three arms within each seed",
                 "selection": "fixed-final-step"},
    "evaluation": {"splits": list(SPLITS), "phases": list(PHASES),
                   "primary": "fresh TEST pooled byte NLL; EOS excluded",
                   "raw_logits": "little-endian float64, ordered valid targets, 259 columns",
                   "replay_max_abs_difference": 1e-12,
                   "test_timing": "after all nine final states are frozen and reread",
                   "unigram": "TRAIN selected excerpts and EOS only; add-one over 259 classes",
                   "fresh_test": "original TEST body-hash ranks 16:32; exclude exposed C359 TEST",
                   "dev": "previously exposed descriptive stratum; no selection"},
    "gate": {"train_probe_initial_gain_nats_each_owner": 0.05,
             "pooled_test_relative_gain_over_unigram_each_arm": 0.05,
             "every_owner_test_strictly_below_unigram": True,
             "pooled_core_relative_gain_over_each_control": 0.01,
             "each_seed_core_no_worse_than_both_controls": True},
    "claims": {"gate_f_pass": False, "production_adoption": False,
               "core_comparison": True, "shared_basis_comparison": False,
               "resource_superiority": False,
               "language": "English WikiText-2 article-prefix subset only"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def read_json(path, max_bytes=64 * 1024 * 1024):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), "regular JSON evidence required")
    require(path.stat().st_size <= max_bytes, "JSON evidence bound")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def specification():
    from .c360_wikitext_data import EXPECTED_MANIFEST_SHA256
    result = copy.deepcopy(SPECIFICATION)
    result["data_manifest_sha256"] = EXPECTED_MANIFEST_SHA256
    return result


def sample_indices(seed, step, window_count, batch_size=8):
    require(type(seed) is int and type(step) is int and step > 0,
            "integer seed and positive schedule step required")
    require(type(window_count) is int and window_count > 0,
            "positive window count required")
    require(type(batch_size) is int and batch_size > 0, "positive batch size required")
    return [int.from_bytes(hashlib.sha256(
        f"c360-window-v1|{seed}|{step}|{slot}".encode("ascii")).digest()[:8], "big")
        % window_count for slot in range(batch_size)]


def parameter_shapes(arm):
    require(type(arm) is str and arm in ARMS, "registered model arm required")
    width = 88 if arm == "gru88" else 64
    result = {
        "embedding.weight": (VOCAB, width),
        "gru.weight_ih_l0": (3 * width, width),
        "gru.weight_hh_l0": (3 * width, width),
        "gru.bias_ih_l0": (3 * width,), "gru.bias_hh_l0": (3 * width,),
        "norm.weight": (width,), "norm.bias": (width,),
        "decoder.weight": (VOCAB, width), "decoder.bias": (VOCAB,),
    }
    if arm == "core64":
        result["core.gate_logits"] = (width,)
        for prefix in ("core.shared", "core.module_set.0"):
            result.update({prefix + ".norm.weight": (width,),
                           prefix + ".norm.bias": (width,),
                           prefix + ".up.weight": (2 * width, width),
                           prefix + ".up.bias": (2 * width,),
                           prefix + ".down.weight": (width, 2 * width),
                           prefix + ".down.bias": (width,)})
    return result


def tensor_values(record, shape, *, dtype="float64"):
    require(type(record) is dict and set(record) == {"shape", "dtype", "values"},
            "tensor record fields")
    require(record["shape"] == list(shape) and record["dtype"] == dtype,
            "tensor record shape/dtype")
    values = record["values"]
    require(type(values) is list and len(values) == math.prod(shape), "tensor flat count")
    require(all(type(x) in (int, float) and math.isfinite(x) for x in values),
            "finite numeric tensor values required")
    return np.asarray(values, dtype=np.float64).reshape(shape)


def check_state(state, arm):
    shapes = parameter_shapes(arm)
    require(type(state) is dict and set(state) == set(shapes), "complete model parameter names")
    return {name: tensor_values(state[name], shape) for name, shape in shapes.items()}


def ordered_targets(windows):
    require(type(windows) is list and windows, "nonempty evaluation windows required")
    seen = set()
    labels, docs = [], []
    for row in windows:
        require(row["id"] not in seen, "duplicate evaluation window")
        seen.add(row["id"])
        xs, ys = row["inputs"], row["targets"]
        require(type(xs) is list and type(ys) is list and 0 < len(xs) == len(ys) <= 128,
                "aligned bounded input/target window")
        require(all(type(y) is int and (0 <= y < 256 or y == EOS) for y in ys),
                "byte/EOS targets only")
        require(all(type(x) is int and 0 <= x < VOCAB and x != PAD for x in xs),
                "unpadded input window")
        labels.extend(ys)
        docs.extend([row["doc_id"]] * len(ys))
    return np.asarray(labels, dtype=np.int64), docs


def unigram_log_probabilities(train_documents):
    counts = np.ones(VOCAB, dtype=np.float64)
    for doc in train_documents:
        raw = doc["text"].encode("utf-8")
        require(raw, "nonempty training document")
        counts[:256] += np.bincount(np.frombuffer(raw, dtype=np.uint8), minlength=256)
        counts[EOS] += 1
    return np.log(counts) - math.log(float(counts.sum()))


def metrics_from_losses(losses, labels, doc_ids):
    losses = np.asarray(losses, dtype=np.float64)
    labels = np.asarray(labels, dtype=np.int64)
    require(losses.shape == labels.shape == (len(doc_ids),), "metric shape")
    require(np.isfinite(losses).all() and (losses >= -1e-10).all(), "finite nonnegative NLL")
    byte_mask, eos_mask = labels < 256, labels == EOS
    require(np.all(byte_mask | eos_mask) and byte_mask.any() and eos_mask.any(),
            "byte and EOS metric population")

    def part(mask):
        count = int(mask.sum())
        total = float(np.sum(losses[mask], dtype=np.float64))
        return {"targets": count, "nll_sum": total, "nll": total / count}

    by_document = []
    order = list(dict.fromkeys(doc_ids))
    ids = np.asarray(doc_ids)
    for doc_id in order:
        bm = (ids == doc_id) & byte_mask
        em = (ids == doc_id) & eos_mask
        require(int(em.sum()) == 1 and bm.any(), "one EOS and nonempty bytes per excerpt")
        by_document.append({"doc_id": doc_id, "byte": part(bm), "eos": part(em)})
    byte, eos = part(byte_mask), part(eos_mask)
    return {"byte": {**byte, "bits_per_byte": byte["nll"] / math.log(2.0)},
            "eos": eos, "targets": len(labels), "documents": by_document}


def reconstruct_logits(path, windows):
    labels, docs = ordered_targets(windows)
    path = Path(path)
    expected_bytes = len(labels) * VOCAB * 8
    require(path.is_file() and not path.is_symlink() and path.stat().st_size == expected_bytes,
            "raw logits exact byte length")
    raw = np.memmap(path, dtype="<f8", mode="r", shape=(len(labels), VOCAB))
    losses = np.empty(len(labels), dtype=np.float64)
    try:
        for offset in range(0, len(labels), 256):
            block = np.asarray(raw[offset:offset + 256])
            require(np.isfinite(block).all(), "nonfinite raw logits")
            maximum = block.max(axis=1)
            partition = maximum + np.log(np.exp(block - maximum[:, None]).sum(axis=1))
            target = block[np.arange(len(block)), labels[offset:offset + len(block)]]
            losses[offset:offset + len(block)] = partition - target
    finally:
        del raw
    return metrics_from_losses(losses, labels, docs)


def decide(per_owner, unigram):
    require([(row["seed"], row["arm"]) for row in per_owner] ==
            [(seed, arm) for seed in SEEDS for arm in ARMS], "complete ordered paired owner set")
    baseline = unigram["TEST"]["byte"]["nll"]
    require(type(baseline) in (float, int) and math.isfinite(baseline) and baseline > 0,
            "finite positive unigram NLL")
    pooled, gains = {}, []
    by_owner = {(row["seed"], row["arm"]): row for row in per_owner}
    for arm in ARMS:
        totals = [by_owner[(seed, arm)]["final"]["TEST"]["byte"] for seed in SEEDS]
        pooled[arm] = math.fsum(row["nll_sum"] for row in totals) / sum(row["targets"] for row in totals)
    for row in per_owner:
        gain = row["initial"]["TRAIN_PROBE"]["byte"]["nll"] - row["final"]["TRAIN_PROBE"]["byte"]["nll"]
        gains.append({"seed": row["seed"], "arm": row["arm"], "gain": gain})
    gates = {
        "all_owners_train_probe_gain_at_least_0_05": all(row["gain"] >= 0.05 for row in gains),
        "all_arms_and_owners_beat_unigram": all(pooled[arm] <= baseline * 0.95 for arm in ARMS)
            and all(row["final"]["TEST"]["byte"]["nll"] < baseline for row in per_owner),
        "pooled_core_improves_both_controls_at_least_one_percent":
            all(pooled["core64"] <= pooled[arm] * 0.99 for arm in ("gru64", "gru88")),
        "every_seed_core_no_worse_than_both_controls": all(
            by_owner[(seed, "core64")]["final"]["TEST"]["byte"]["nll"] <=
            by_owner[(seed, arm)]["final"]["TEST"]["byte"]["nll"]
            for seed in SEEDS for arm in ("gru64", "gru88")),
    }
    return {"passed": all(gates.values()), "conditions": gates,
            "pooled_test_byte_nll_by_arm": pooled, "unigram_test_byte_nll": baseline,
            "pooled_test_relative_gain_over_unigram_by_arm":
                {arm: (baseline - pooled[arm]) / baseline for arm in ARMS},
            "pooled_core_relative_gain_over_control":
                {arm: (pooled[arm] - pooled["core64"]) / pooled[arm]
                 if pooled[arm] > 0 else None for arm in ("gru64", "gru88")},
            "train_probe_gains_nats": gains,
            "interpretation": "bounded fixed-core quality comparison; report extra compute; no Gate F claim"}


def _hex(value, size, name):
    require(type(value) is str and re.fullmatch("[0-9a-f]{" + str(size) + "}", value), name)


def _integer(value, expected, name):
    require(type(value) is int and value == expected, name)


def _check_checkpoint(record, owner, plan, train_windows):
    require(record.get("schema") == "fold-c360-checkpoint-v1" and
            record.get("test_fixture") is False, "native checkpoint schema")
    _integer(record["seed"], owner["seed"], "checkpoint seed")
    require(record["arm"] == owner["arm"], "checkpoint model arm")
    _integer(record["completed_step"], 256, "checkpoint step")
    require(record["schedule_version"] == "c360-window-v1", "checkpoint schedule")
    require(record["configuration"] == {"width": 64, "wide_width": 88, "window": 128, "batch_size": 8,
            "steps": 512, "mid_step": 256, "learning_rate": 0.003, "internal_steps": 2, "fixture": False},
            "checkpoint fixed configuration")
    require(record["training_windows_sha256"] == digest(train_windows), "checkpoint training window set")
    identities = record["identities"]
    require(identities == {key: plan[key] for key in
                          ("invocation_head", "data_manifest_sha256", "source_pins_sha256")},
            "checkpoint source/data identity")
    check_state(record["model"], owner["arm"])
    require(record["model_sha256"] == digest(record["model"]), "checkpoint model digest")
    opt = record["optimizer"]
    require(opt["algorithm"] == "Adam" and set(opt["states"]) == set(parameter_shapes(owner["arm"])),
            "checkpoint complete optimizer ownership")
    expected_hp = {"lr": 0.003, "betas": [0.9, 0.999], "eps": 1e-8,
                   "weight_decay": 0.0, "foreach": False, "amsgrad": False}
    require(opt["hyperparameters"] == expected_hp, "checkpoint fixed Adam recipe")
    for name, shape in parameter_shapes(owner["arm"]).items():
        state = opt["states"][name]
        require(set(state) == {"step", "exp_avg", "exp_avg_sq"}, "optimizer state fields")
        _integer(state["step"], 256, "optimizer checkpoint step")
        tensor_values(state["exp_avg"], shape)
        require((tensor_values(state["exp_avg_sq"], shape) >= 0).all(), "Adam squared moment nonnegative")
    rng = record["torch_rng"]
    require(rng["dtype"] == "uint8" and rng["shape"] == [len(rng["values"])] and
            1 <= len(rng["values"]) <= 65536 and
            all(type(x) is int and 0 <= x <= 255 for x in rng["values"]), "checkpoint RNG encoding")
    history = record["history"]
    for key in ("losses", "batch_window_ids", "target_counts", "byte_counts"):
        require(history[key] == owner[key][:256], "checkpoint history prefix: " + key)
    require(record["measured_work"] == {"forwards": 256, "backwards": 256,
            "optimizer_steps": 256, "rows": 2048, "core_calls": 512 if owner["arm"] == "core64" else 0,
            "targets": sum(history["target_counts"]), "bytes": sum(history["byte_counts"])},
            "checkpoint measured work prefix")
    expected_next = [train_windows[i]["id"] for i in sample_indices(owner["seed"], 257, len(train_windows))]
    require(record["next_batch_window_ids"] == expected_next, "checkpoint next schedule")
    resume = owner["resume"]
    _integer(resume["step"], 256, "recorded resume step")
    require(resume.get("model_equal") is True and resume.get("optimizer_equal") is True and
            resume.get("rng_equal") is True and resume.get("next_batch_equal") is True and
            resume.get("same_model_and_optimizer") is True,
            "checkpoint round-trip equality required")


def validate_saved(science_dir, prepared_dir, hash_file=sha256_file):
    """Rebuild the native result from locked, complete local evidence only."""
    from .c360_wikitext_data import load_prepared, training_windows, evaluation_windows
    folder = Path(science_dir)
    require(folder.is_dir() and not folder.is_symlink(), "regular science directory")
    prepared = load_prepared(Path(prepared_dir), verify=True)
    expected_spec = specification()
    require(digest(prepared["manifest"]) == expected_spec["data_manifest_sha256"],
            "registered prepared manifest required")
    inventory = read_json(folder / "artifacts-manifest.json", 2 * 1024 * 1024)
    require(inventory.get("schema") == "fold-c360-artifacts-v1", "artifact manifest schema")
    expected_files = {"science-plan.json", "models.json", "training.json", "evaluations.json"}
    expected_files.update(f"seed-{seed}-{arm}-step256.json" for seed in SEEDS for arm in ARMS)
    expected_files.update(f"seed-{seed}-{arm}-{phase}-{split.lower()}.f64"
                          for seed in SEEDS for arm in ARMS for phase in PHASES for split in SPLITS)
    files = inventory["files"]
    require(type(files) is list and len(files) == len(expected_files), "complete artifact count")
    by_path = {}
    for item in files:
        require(type(item) is dict and set(item) == {"path", "sha256", "bytes"}, "artifact descriptor fields")
        name = item["path"]
        require(name in expected_files and name not in by_path, "unique registered flat artifact path")
        path = folder / name
        require(path.is_file() and not path.is_symlink(), "regular artifact path")
        require(type(item["bytes"]) is int and 0 < item["bytes"] <= 64 * 1024 * 1024,
                "bounded artifact byte size")
        require(path.stat().st_size == item["bytes"] and hash_file(path) == item["sha256"],
                "artifact bytes/hash mismatch: " + name)
        _hex(item["sha256"], 64, "artifact hash shape")
        by_path[name] = item
    require(set(by_path) == expected_files, "complete artifact names")
    require({p.name for p in folder.iterdir()} <= expected_files |
            {"artifacts-manifest.json", "validation-summary.json"}, "unregistered science output")
    require(sum(x["bytes"] for x in files) <= 1536 * 1024 * 1024, "bounded local science artifacts")
    plan = read_json(folder / "science-plan.json")
    require(plan.get("schema") == "fold-c360-science-plan-v1" and plan.get("test_fixture") is False,
            "native science plan; software fixture rejected")
    require(plan["specification"] == expected_spec and
            plan["data_manifest_sha256"] == expected_spec["data_manifest_sha256"], "fixed science/data specification")
    _hex(plan["invocation_head"], 40, "science execution HEAD")
    _hex(plan["source_pins_sha256"], 64, "science source pin map digest")
    models = read_json(folder / "models.json")
    training = read_json(folder / "training.json")
    evaluation = read_json(folder / "evaluations.json")
    require(models["schema"] == "fold-c360-models-v1" and training["schema"] == "fold-c360-training-v1"
            and evaluation["schema"] == "fold-c360-evaluations-v1", "science record schemas")
    owner_keys = [(seed, arm) for seed in SEEDS for arm in ARMS]
    require([(x["seed"], x["arm"]) for x in models["owners"]] == owner_keys and
            [(x["seed"], x["arm"]) for x in training["owners"]] == owner_keys,
            "nine complete ordered new owners")
    model_map = {(row["seed"], row["arm"]): row for row in models["owners"]}
    common_names = sorted(parameter_shapes("gru64"))
    expected_pairing = [{"seed": seed, "common_names": common_names,
                         "equal": True, "independent_storage": True} for seed in SEEDS]
    require(models["initial_pairing"] == expected_pairing, "explicit paired initial construction record")
    for seed in SEEDS:
        for name in common_names:
            require(model_map[(seed, "gru64")]["initial"][name] ==
                    model_map[(seed, "core64")]["initial"][name],
                    "common initial backbone bytes differ")
    train_rows = training_windows(prepared)
    eval_rows = evaluation_windows(prepared)
    require(set(eval_rows) == set(SPLITS), "fixed evaluation splits")
    targets_total = bytes_total = 0
    for model, owner in zip(models["owners"], training["owners"]):
        initial, final = check_state(model["initial"], model["arm"]), check_state(model["final"], model["arm"])
        require(digest(model["initial"]) != digest(model["final"]), "model must have changed during training")
        for token in (PAD, EOS):
            require(np.array_equal(initial["embedding.weight"][token], final["embedding.weight"][token]),
                    "unused input embedding rows must remain unchanged")
        _integer(owner["updates"], 512, "fixed owner update count")
        for key in ("losses", "batch_window_ids", "target_counts", "byte_counts"):
            require(type(owner[key]) is list and len(owner[key]) == 512, "complete training trajectory: " + key)
        require(all(type(v) in (float, int) and math.isfinite(v) and v >= 0 for v in owner["losses"]),
                "finite complete training losses")
        for step in range(1, 513):
            rows = [train_rows[i] for i in sample_indices(owner["seed"], step, len(train_rows))]
            require(owner["batch_window_ids"][step - 1] == [row["id"] for row in rows],
                    "independent schedule reconstruction")
            count = sum(len(row["targets"]) for row in rows)
            byte_count = sum(sum(y < 256 for y in row["targets"]) for row in rows)
            _integer(owner["target_counts"][step - 1], count, "actual training target count")
            _integer(owner["byte_counts"][step - 1], byte_count, "actual training byte count")
            targets_total += count
            bytes_total += byte_count
        checkpoint = f"seed-{owner['seed']}-{owner['arm']}-step256.json"
        require(owner["checkpoint_file"] == checkpoint and
                owner["checkpoint_sha256"] == by_path[checkpoint]["sha256"], "checkpoint binding")
        _check_checkpoint(read_json(folder / checkpoint), owner, plan, train_rows)
        resources = owner["resources"]
        shapes = parameter_shapes(owner["arm"])
        parameter_count = sum(math.prod(shape) for shape in shapes.values())
        _integer(resources["parameter_tensor_count"], len(shapes), "all parameter tensors counted")
        _integer(resources["parameters"], parameter_count, "all allocated parameters counted")
        _integer(resources["parameter_bytes"], parameter_count * 8, "float64 parameter bytes")
        _integer(resources["optimizer_bytes"], parameter_count * 16 + len(shapes) * 4,
                 "Adam moments and float32 step scalars counted")
        require(type(resources["training_seconds"]) in (int, float) and
                math.isfinite(resources["training_seconds"]) and resources["training_seconds"] >= 0,
                "finite measured training time")
        require(type(resources["checkpoint_seconds"]) in (int, float) and
                math.isfinite(resources["checkpoint_seconds"]) and resources["checkpoint_seconds"] >= 0,
                "finite measured checkpoint time")

    expected_training_work = {
        "model_constructions": 9, "optimizer_constructions": 9,
        "optimizer_steps": 4608, "training_forwards": 4608, "backwards": 4608,
        "training_core_calls": 3072, "training_rows": 36864, "training_targets": targets_total, "training_bytes": bytes_total,
    }
    for key, value in expected_training_work.items():
        _integer(training["work"][key], value, "observed training work: " + key)
    records = evaluation["records"]
    require(type(records) is list and len(records) == 54, "all initial/final split evaluations")
    expected_events = [f"fit_complete:{seed}:{arm}" for i, seed in enumerate(SEEDS)
                       for arm in ARMS[i:] + ARMS[:i]] + ["all_final_states_saved"]
    expected_events += [f"evaluate:{seed}:{arm}:{phase}:{split}"
                        for seed in SEEDS for arm in ARMS for phase in PHASES for split in SPLITS]
    require(evaluation["phase_events"] == expected_events, "all fits frozen before held-out evaluation")
    states_by_owner = {(item["seed"], item["arm"]): item for item in models["owners"]}
    by_eval = {}
    expected_eval_keys = {(seed, arm, phase, split) for seed in SEEDS for arm in ARMS for phase in PHASES for split in SPLITS}
    for record in records:
        key = (record["seed"], record["arm"], record["phase"], record["split"])
        require(key in expected_eval_keys and key not in by_eval, "unique registered evaluation identity")
        rows = eval_rows[record["split"]]
        labels, _ = ordered_targets(rows)
        name = f"seed-{key[0]}-{key[1]}-{key[2]}-{key[3].lower()}.f64"
        require(record["logits_file"] == name and record["dtype"] == "<f8" and
                record["shape"] == [len(labels), VOCAB] and
                record["window_ids"] == [row["id"] for row in rows], "ordered complete logit population")
        require(record["sha256"] == by_path[name]["sha256"] and
                record["bytes"] == by_path[name]["bytes"], "logit artifact descriptor")
        state_sha = digest(states_by_owner[(key[0], key[1])][key[2]])
        require(record["state_sha256"] == state_sha, "evaluated saved phase state")
        _integer(record["forwards"], math.ceil(len(rows) / 8), "direct evaluation forward count")
        core_calls = 2 * math.ceil(len(rows) / 8) if record["arm"] == "core64" else 0
        _integer(record["core_calls"], core_calls, "direct evaluation core call count")
        require(type(record["wall_seconds"]) in (int, float) and math.isfinite(record["wall_seconds"])
                and record["wall_seconds"] >= 0, "finite evaluation time")
        replay = record["replay"]
        if record["phase"] == "final":
            require(type(replay) is dict and replay.get("labels_match") is True and
                    replay.get("state_unchanged") is True, "final reload identity")
            difference = replay["max_abs_logit_difference"]
            require(type(difference) in (int, float) and math.isfinite(difference) and
                    0 <= difference <= 1e-12, "bounded raw-logit reload difference")
            _integer(replay["forwards"], math.ceil(len(rows) / 8), "replay forward count")
            _integer(replay["core_calls"], core_calls, "replay core call count")
            require(replay["seed"] == record["seed"] and replay["arm"] == record["arm"],
                    "same-owner replay identity")
            _integer(replay["decisions"], len(labels), "replay target count")
            require(replay["state_sha256"] == state_sha, "replayed final state")
            _hex(replay["replay_sha256"], 64, "replay raw digest")
            require(type(replay["raw_bytes_identical"]) is bool and replay["raw_bytes_identical"] ==
                    (replay["replay_sha256"] == record["sha256"]), "replay byte equality claim")
            require(type(replay["wall_seconds"]) in (int, float) and math.isfinite(replay["wall_seconds"])
                    and replay["wall_seconds"] >= 0, "finite replay time")
        else:
            require(replay is None, "initial evaluation has no final replay")
        by_eval[key] = reconstruct_logits(folder / name, rows)
    require(set(by_eval) == expected_eval_keys, "complete evaluation key set")
    count_per_phase = sum(len(ordered_targets(rows)[0]) for rows in eval_rows.values()) * 9
    forwards_per_phase = sum(math.ceil(len(rows) / 8) for rows in eval_rows.values()) * 9
    expected_eval_work = {"model_constructions": 18,
                          "initial_evaluation_core_calls": forwards_per_phase // 3 * 2,
                          "final_evaluation_core_calls": forwards_per_phase // 3 * 2,
                          "replay_core_calls": forwards_per_phase // 3 * 2,
                          "initial_evaluation_forwards": forwards_per_phase,
                          "final_evaluation_forwards": forwards_per_phase,
                          "replay_forwards": forwards_per_phase,
                          "evaluation_decisions": 2 * count_per_phase,
                          "replay_decisions": count_per_phase}
    for key, value in expected_eval_work.items():
        _integer(evaluation["work"][key], value, "observed evaluation work: " + key)
    log_probs = unigram_log_probabilities(prepared["documents"]["TRAIN"])
    unigram = {}
    for split, rows in eval_rows.items():
        labels, doc_ids = ordered_targets(rows)
        unigram[split] = metrics_from_losses(-log_probs[labels], labels, doc_ids)
    per_owner = [{"seed": seed, "arm": arm,
                  **{phase: {split: by_eval[(seed, arm, phase, split)] for split in SPLITS}
                     for phase in PHASES}} for seed in SEEDS for arm in ARMS]
    gate = decide(per_owner, unigram)
    work = {**expected_training_work, **expected_eval_work, "model_constructions": 27,
            "model_forwards": 4608 + 3 * forwards_per_phase,
            "core_calls": 3072 + 2 * forwards_per_phase,
            "saved_verifier_model_constructions": 0, "saved_verifier_forwards": 0,
            "saved_verifier_core_calls": 0}
    manifest_descriptor = {"path": "artifacts-manifest.json",
                           "sha256": hash_file(folder / "artifacts-manifest.json"),
                           "bytes": (folder / "artifacts-manifest.json").stat().st_size}
    summary = {"schema": "fold-c360-validation-summary-v1", "experiment_id": EXPERIMENT_ID,
               "stage": STAGE, "revision": REVISION, "invocation_head": plan["invocation_head"],
               "source_pins_sha256": plan["source_pins_sha256"], "status": "PASS" if gate["passed"] else "FAIL",
               "scientific_execution_valid": True, "test_fixture": False,
               "data_manifest_sha256": plan["data_manifest_sha256"], "specification_sha256": digest(expected_spec),
               "metrics": {"per_owner": per_owner, "unigram": unigram}, "gate": gate, "work": work,
               "resources": [dict(seed=row["seed"], arm=row["arm"], **row["resources"]) for row in training["owners"]],
               "evaluation_resources": [{key: row[key] for key in
                   ("seed", "arm", "phase", "split", "forwards", "core_calls", "wall_seconds", "bytes", "replay")}
                   for row in records],
               "process_memory": {key: evaluation[key] for key in
                   ("process_memory_before", "process_memory_after")},
               "artifacts": sorted(files + [manifest_descriptor], key=lambda row: row["path"]),
               "gate_f_candidate": False, "production_adoption": False,
               "parent_models_loaded": 0, "memory_sessions_executed": 0}
    require(len(canonical_bytes(summary)) <= 1024 * 1024, "bounded public science summary")
    if (folder / "validation-summary.json").exists():
        require(read_json(folder / "validation-summary.json") == summary, "saved summary independently reconstructed")
    return summary
