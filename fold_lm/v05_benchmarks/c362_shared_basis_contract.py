"""Pure C362 contracts: bounded two-route Shared Basis language pilot.

No Torch import, model construction, corpus access, or execution at import.
"""
from __future__ import annotations

import hashlib
import json
import math

EXPERIMENT_ID = "C362-v5f-shared-basis-byte-pilot"
STAGE = "V5-F-SHARED-BASIS-BYTE-PILOT"
REVISION = "C362-R0"
ARMS = ("dense", "shared")
SEEDS = (362001, 362002, 362003)
SPLITS = ("TRAIN_PROBE", "DEV")
VOCAB, PAD, BOS, EOS, IGNORE = 259, 256, 257, 258, -100
WIDTH, WINDOW, BATCH_SIZE = 64, 128, 8
STEPS, MID_STEP, RANK = 512, 256, 8
ROUTES = (0, 1)
LR = 0.003
SCHEDULE_VERSION = "c362-window-v1"
REPLAY_TOLERANCE = 1e-12
GEMM_TOLERANCE = 1e-10
MAX_SCIENCE_BYTES = 1536 * 1024 * 1024
MAX_PUBLIC_SUMMARY_BYTES = 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def native_configuration():
    return dict(width=WIDTH, window=WINDOW, batch_size=BATCH_SIZE, steps=STEPS,
                mid_step=MID_STEP, learning_rate=LR, modules=2, internal_steps=2,
                hidden_mult=2, rank=RANK, fixture=False)


def validate_configuration(config):
    expected = native_configuration()
    require(type(config) is dict and set(config) == set(expected), "exact C362 configuration keys")
    require(type(config["fixture"]) is bool, "explicit fixture flag")
    for key in ("width", "window", "batch_size", "steps", "mid_step", "modules",
                "internal_steps", "hidden_mult", "rank"):
        require(type(config[key]) is int and config[key] > 0, "positive integer " + key)
    require(config["modules"] == config["internal_steps"] == config["hidden_mult"] == 2,
            "two active routes, two updates and hidden multiplier two")
    require(0 < config["mid_step"] < config["steps"] and config["rank"] <= config["width"],
            "interior checkpoint and bounded rank")
    require(type(config["learning_rate"]) in (int, float)
            and math.isfinite(config["learning_rate"]) and config["learning_rate"] > 0,
            "finite positive learning rate")
    if config["fixture"]:
        require(all(config[k] <= expected[k] for k in
                    ("width", "window", "batch_size", "steps", "rank")), "bounded invented fixture")
    else:
        require(config == expected, "fixed native C362 configuration")
    return config


def shape_registry(arm, config=None):
    c = validate_configuration(dict(config or native_configuration()))
    require(arm in ARMS, "registered arm")
    d, h, r, m = c["width"], c["width"] * 2, c["rank"], 2
    shapes = {"embedding.weight": [VOCAB, d], "gru.weight_ih_l0": [3*d, d],
              "gru.weight_hh_l0": [3*d, d], "gru.bias_ih_l0": [3*d],
              "gru.bias_hh_l0": [3*d], "norm.weight": [d], "norm.bias": [d],
              "decoder.weight": [VOCAB, d], "decoder.bias": [VOCAB],
              "core.gate_logits": [d]}
    def mlp(prefix):
        return {prefix+".norm.weight": [d], prefix+".norm.bias": [d],
                prefix+".up.weight": [h, d], prefix+".up.bias": [h],
                prefix+".down.weight": [d, h], prefix+".down.bias": [d]}
    shapes.update(mlp("core.shared"))
    if arm == "dense":
        for i in range(m):
            shapes.update(mlp(f"core.module_set.{i}"))
    else:
        for i in range(m):
            shapes.update({f"core.norms.{i}.weight": [d], f"core.norms.{i}.bias": [d]})
        shapes.update({"core.up_biases": [m, h], "core.down_biases": [m, d],
                       "core.up_projection": [h+r, d], "core.down_projection": [d+r, h],
                       "core.up_coeff": [m, h, r], "core.down_coeff": [m, d, r]})
    return dict(sorted(shapes.items()))


def parameter_count(arm, config=None):
    return sum(math.prod(s) for s in shape_registry(arm, config).values())


def fit_order(seed):
    require(seed in SEEDS, "registered seed")
    return ARMS if SEEDS.index(seed) % 2 == 0 else ARMS[::-1]


def sample_indices(seed, step, window_count, batch_size=BATCH_SIZE):
    require(type(seed) is int and seed >= 0 and type(step) is int and step > 0,
            "nonnegative seed and one-based update")
    require(type(window_count) is int and window_count > 0
            and type(batch_size) is int and batch_size > 0, "positive sampler dimensions")
    return [int.from_bytes(hashlib.sha256(
        f"{SCHEDULE_VERSION}|{seed}|{step}|{slot}".encode("ascii")).digest()[:8],
        "big") % window_count for slot in range(batch_size)]


def specification():
    return dict(schema="fold-c362-scientific-specification-v1", experiment_id=EXPERIMENT_ID,
                stage=STAGE, revision=REVISION, purpose="exposed-DEV feasibility pilot",
                configuration=native_configuration(), arms=list(ARMS), seeds=list(SEEDS),
                routes=list(ROUTES), learning_arithmetic="materialized", source_conversion_dtype="float32",
                training_dtype="float64", device="cpu", evaluation_splits=list(SPLITS),
                train_articles=128, train_bytes=262144, train_windows=2176,
                evaluation_articles_per_split=16, byte_targets_per_split=8192,
                eos_targets_per_split=16, windows_per_split=80, batches_per_split=10,
                test_neural_evaluations=0, parent_models_loaded=0, memory_sessions_executed=0,
                trained_owners=6, optimizer_updates=3072, checkpoint_step=MID_STEP,
                initial_final_replay_forwards=360, gemm_native_forwards=60,
                neural_forwards=3492, core_calls=6984, model_constructions=12,
                optimizer_constructions=6, raw_logit_files=42,
                raw_logit_bytes=42 * 8208 * VOCAB * 8,
                parameters={arm: parameter_count(arm) for arm in ARMS},
                paired_initial_function_tolerance=REPLAY_TOLERANCE,
                saved_replay_tolerance=REPLAY_TOLERANCE, gemm_tolerance=GEMM_TOLERANCE,
                gates=dict(all_train_probe_improvement_min=0.05,
                           shared_parameter_bytes_ratio_max=0.90,
                           pooled_shared_dev_nll_ratio_max=1.01),
                gate_scope="registered exposed TRAIN_PROBE/DEV pilot; not unseen quality or production adoption",
                max_science_bytes=MAX_SCIENCE_BYTES,
                max_public_summary_bytes=MAX_PUBLIC_SUMMARY_BYTES,
                automatic_retry=False, extra_seeds_or_steps=False, gate_f_candidate=False,
                production_adoption=False)
