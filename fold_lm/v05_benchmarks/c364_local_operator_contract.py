"""Pure, finite C364 numerical-consolidation contract; no import-time work."""
from __future__ import annotations

import hashlib
import json
import math

EXPERIMENT_ID = "C364-v5b-local-operator-consolidation"
STAGE = "V5-B-NEXT-PRINCIPLE-CONSOLIDATION-PILOT"
REVISION = "C364-R0"
SOURCE_ANCHOR = "5be8e3e451fef1af3b19e3334860cf43e460de3e"
ARMS = ("tied", "dedicated")
SEEDS = (364001, 364002, 364003)
MOTIFS = ("ring_chords", "ladder_diagonals", "hub_branches")
OPERATION_COUNTS = dict(ring_chords=1304, ladder_diagonals=776, hub_branches=1072)
FEATURE_DIM, OUTPUT_SIZE = 34, 8
WIDTHS = dict(tied=82, dedicated=41)
PARAMETERS = 10423
LR = 0.001
DATA_SEED = 364000
DEPTHS = (1, 2, 4)
TEST_TEMPLATES = ("pair_cycle", "triple", "concentrated")
MAX_SCIENCE_BYTES = 256 * 1024 * 1024
MAX_PUBLIC_SUMMARY_BYTES = 1024 * 1024
REPLAY_TOLERANCE = 1e-12
HORIZON = 1000000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def native_model_configuration():
    return {"fixture": False}


def native_configuration():
    return dict(fixture=False, domain="c364-native-v1", steps=4096, batch_size=64,
                train_count=4096, dev_count=128, cases_per_template=64,
                retention_count=64, seeds=list(SEEDS))


def fixture_configuration():
    return dict(fixture=True, domain="c364-invented-fixture-v1", steps=2, batch_size=2,
                train_count=4, dev_count=2, cases_per_template=1,
                retention_count=1, seeds=[910364])


def validate_configuration(value):
    reference = native_configuration()
    require(type(value) is dict and set(value) == set(reference), "exact C364 configuration keys")
    require(type(value["fixture"]) is bool, "explicit fixture flag")
    if value["fixture"]:
        require(value == fixture_configuration(), "fixed invented fixture configuration")
    else:
        require(value == reference, "fixed native configuration")
    return value


def discovery_trace():
    return [MOTIFS[int.from_bytes(hashlib.sha256(
        f"c364-discovery-TRAIN-v1|{i}".encode("ascii")).digest()[:8], "big") % len(MOTIFS)]
        for i in range(48)]


def selection_record():
    trace = discovery_trace()
    candidates = [dict(motif=m, count=trace.count(m), operations=OPERATION_COUNTS[m],
                       score=trace.count(m) * OPERATION_COUNTS[m]) for m in MOTIFS]
    selected = sorted(candidates, key=lambda row: (-row["score"], row["motif"]))[0]["motif"]
    return dict(schema="fold-c364-selection-v1", split="TRAIN_DISCOVERY",
                trace=trace, candidates=candidates, selected_motif=selected,
                policy="count-times-compiled-factor-add-entries-lexicographic-tie",
                learned_selection=False)


def selected_motif():
    return selection_record()["selected_motif"]


def fit_order(seed, config=None):
    cfg = validate_configuration(dict(config or native_configuration()))
    require(seed in cfg["seeds"], "registered training seed")
    return ARMS if cfg["seeds"].index(seed) % 2 == 0 else ARMS[::-1]


def owner_plan(config=None):
    cfg = validate_configuration(dict(config or native_configuration()))
    selected_calls = cfg["cases_per_template"] * len(TEST_TEMPLATES) * sum(DEPTHS)
    final_calls = selected_calls + cfg["retention_count"]
    dev_batches = math.ceil(cfg["dev_count"] / cfg["batch_size"])
    result = []
    for role in ("TRAINED", "REPLAY"):
        for seed in cfg["seeds"]:
            for arm in fit_order(seed, cfg):
                training = cfg["steps"] if role == "TRAINED" else 0
                result.append(dict(seed=seed, arm=arm, motif=selected_motif(), role=role,
                    parameters=PARAMETERS, training_forwards=training,
                    evaluation_forwards=final_calls + (2 * dev_batches if role == "TRAINED" else 0),
                    optimizer_updates=training))
    return result


def expected_work(config=None):
    plan = owner_plan(config)
    train = sum(p["training_forwards"] for p in plan)
    evaluation = sum(p["evaluation_forwards"] for p in plan)
    return dict(model_constructions=len(plan),
                optimizer_constructions=sum(p["role"] == "TRAINED" for p in plan),
                backward_calls=train, optimizer_updates=train,
                training_forwards=train, evaluation_forwards=evaluation,
                neural_forwards=train + evaluation, parent_models_loaded=0)


def sample_indices(seed, step, count, batch_size):
    require(type(step) is int and step > 0 and count > 0 and batch_size > 0, "sampler dimensions")
    return [int.from_bytes(hashlib.sha256(
        f"c364-minibatch-v1|{seed}|{step}|{slot}".encode("ascii")).digest()[:8], "big") % count
        for slot in range(batch_size)]


def science_file_names():
    return ("dataset.json", "models.json", "training.json", "evaluations.json",
            "resources.json", "artifact-manifest.json", "summary.json")


def specification():
    return dict(schema="fold-c364-scientific-specification-v1", experiment_id=EXPERIMENT_ID,
        stage=STAGE, revision=REVISION, source_anchor=SOURCE_ANCHOR,
        purpose="one learned local transition transferred to unseen self-fed compositions",
        configuration=native_configuration(), arithmetic="cpu-float64", threads=2,
        input_features=FEATURE_DIM, output_log_factors=OUTPUT_SIZE,
        internal_variables=8, boundary_variables=3, pairwise_factors=18,
        incoming_factor_variables=3, motifs=list(MOTIFS), selection=selection_record(),
        arms=list(ARMS), exact_arm="cached-min-fill-numpy-vectorized",
        widths=WIDTHS, parameters={arm: PARAMETERS for arm in ARMS},
        hidden_stages=6, hidden_intermediate_uses=5,
        architecture_difference="tied recurrent transform versus five distinct transforms",
        activation="SiLU", intermediate_update="h-plus-0.2-times-SiLU-transform-h",
        input_scale="incoming-logsumexp-extracted-and-restored-exactly",
        optimizer=dict(name="Adam", learning_rate=LR, foreach=False),
        checkpoints="FINAL-only-no-early-stopping", teacher="exact-sum-product-elimination",
        loss="mean-squared-log-factor-error-plus-quarter-exterior-KL",
        test_depths=list(DEPTHS), test_templates=list(TEST_TEMPLATES),
        test_motif_mix="equal-three-motifs; unselected-dispatch-to-exact",
        task_timing_order="after-all-fitting; per-case-exact-tied-dedicated-rotated-by-case-plus-seed-index",
        retention="previously-supported-exact-unary-context; not continual-neural-forgetting",
        work=expected_work(), owner_plan=owner_plan(),
        gates=dict(dev_loss_ratio_max=0.80, dedicated_train_mean_loss_ratio_max=0.90,
                   probability_mean_max=0.02,
                   probability_p95_max=0.05, probability_max=0.10,
                   logz_p95_max=0.35, logz_max=1.0,
                   local_logfactor_p95_max=0.20, local_logfactor_max=0.60,
                   eligible_coverage=1.0, amortized_cost_ratio_max=0.95),
        cost_horizon_complete_tasks=HORIZON,
        cost_scope="instrumented single-task wall time plus registered algorithm acquisition; all three motifs",
        cost_exclusions=["author calibration", "duplicate producer consistency analysis",
                         "artifact serialization and producer saved-file reread",
                         "fresh saved verifier and orchestrator source-proof overhead"],
        replay_absolute_tolerance=REPLAY_TOLERANCE,
        max_science_bytes=MAX_SCIENCE_BYTES, max_public_summary_bytes=MAX_PUBLIC_SUMMARY_BYTES,
        automatic_retry=False, test_adaptation=False, learned_structure_formation=False,
        novel_principle_proven=False, gate_f_candidate=False, production_adoption=False)
