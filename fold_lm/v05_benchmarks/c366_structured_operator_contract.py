"""V5-B prospective positive-transfer comparison. No data or model work on import."""
from __future__ import annotations

from fold_lm.v05 import c366_positive_transfer as transfer
from . import c364_local_operator_contract as parent

EXPERIMENT_ID = "C366-v5b-structured-positive-transfer"
STAGE = "V5-B-NEXT-PRINCIPLE-STRUCTURED-POSITIVE-TRANSFER"
REVISION = "C366-R0"
SOURCE_ANCHOR = "3d6722f2f8b3682e1e00da9eec5d2835dc768ea3"
SEEDS = (366001, 366002, 366003)
CANDIDATES = ("cluster1", "cluster2")
ARMS = ("exact",) + CANDIDATES
SELECTED = "ring_chords"
MOTIFS, DEPTHS, TEST_TEMPLATES = parent.MOTIFS, parent.DEPTHS, parent.TEST_TEMPLATES
PASSES = 3
HORIZON = parent.HORIZON
TOLERANCE = parent.REPLAY_TOLERANCE
MAX_SCIENCE_BYTES = parent.MAX_SCIENCE_BYTES
MAX_PUBLIC_SUMMARY_BYTES = parent.MAX_PUBLIC_SUMMARY_BYTES
require, canonical_bytes, digest = parent.require, parent.canonical_bytes, parent.digest


def native_configuration():
    return dict(fixture=False, domain="c366-native-v1", cases_per_template=64,
                retention_count=64, seeds=list(SEEDS))


def fixture_configuration():
    return dict(fixture=True, domain="c366-invented-fixture-v1", cases_per_template=1,
                retention_count=1, seeds=[910366])


def validate_configuration(value):
    require(type(value) is dict and type(value.get("fixture")) is bool,
            "explicit C366 configuration and fixture flag")
    target = fixture_configuration() if value["fixture"] else native_configuration()
    require(type(value.get("seeds")) is list and canonical_bytes(value) == canonical_bytes(target),
            "only the fixed native and invented C366 configurations are valid")
    return target


def expected_work(config=None, phase="producer"):
    cfg = validate_configuration(native_configuration() if config is None else config)
    require(phase in ("producer", "verifier"), "registered scientific phase")
    passes = PASSES if phase == "producer" else 1
    n = len(cfg["seeds"])
    per_motif = n * (len(TEST_TEMPLATES) * len(DEPTHS) * cfg["cases_per_template"]
                     + cfg["retention_count"])
    calls = n * (len(TEST_TEMPLATES) * sum(DEPTHS) * cfg["cases_per_template"]
                 + cfg["retention_count"])
    tasks = passes * len(ARMS) * len(MOTIFS) * per_motif
    local = passes * len(ARMS) * len(MOTIFS) * calls
    builds = passes * len(CANDIDATES) * calls
    return dict(tasks=tasks, local_calls=local, exact_calls=local - builds,
                kernel_builds=builds, cluster1_builds=passes * calls, cluster2_builds=passes * calls,
                conditional_oracle_calls=len(CANDIDATES) * calls, final_queries=tasks)


def gates():
    old = parent.specification()["gates"]
    return {key: old[key] for key in (
        "probability_mean_max", "probability_p95_max", "probability_max",
        "logz_p95_max", "logz_max", "local_logfactor_p95_max", "local_logfactor_max",
        "eligible_coverage", "amortized_cost_ratio_max")}


def science_file_names():
    return ("dataset.json", "evaluations.json", "resources.json", "summary.json",
            "artifact-manifest.json")


def specification():
    return dict(schema="fold-c366-scientific-specification-v1", experiment_id=EXPERIMENT_ID,
                revision=REVISION, source_anchor=SOURCE_ANCHOR, stage=STAGE,
                purpose="Can a structured positive transfer retain quality and save full-task cost?",
                configuration=native_configuration(), arithmetic="cpu-float64-numpy",
                arms=list(ARMS), exact_arm="owned cached min-fill schedules and frozen NumPy execution",
                selected_motif=SELECTED, motifs=list(MOTIFS), depths=list(DEPTHS),
                test_templates=list(TEST_TEMPLATES), retention="unary depth 1 on every motif",
                transfer=transfer.specification(), transfer_storage=transfer.storage_record(),
                selection="fixed ring_chords only, exact dispatch on the other two motifs",
                incoming="own preceding complete log table after the registered port permutation",
                timing_passes=PASSES, order="rotate arms by (case index within seed + seed index + pass) mod 3",
                quality="primary pass, selected motif, every seed/split/template/depth separately",
                local_oracle="exact on each candidate's own input outside all timed tasks",
                reference_scope="full exact trajectory for the final query",
                gates=gates(), replay_absolute_tolerance=TOLERANCE,
                cost_horizon_complete_tasks=HORIZON,
                cost="owned static setup once per arm and seed plus horizon times pooled mean of all TEST passes",
                cost_includes="dispatch, copying, permutation, all per-call kernel builds and contractions, query",
                cost_excludes=["shared case generation", "outside-timer scoring", "serialization",
                               "instrumentation outside complete tasks", "separate verifier"],
                decision="first of cluster1 then cluster2 meeting every gate, otherwise keep exact",
                work=expected_work(), verifier_work=expected_work(phase="verifier"),
                max_science_bytes=MAX_SCIENCE_BYTES, max_public_summary_bytes=MAX_PUBLIC_SUMMARY_BYTES,
                new_population=True, new_training=False, learned_parameters=0, automatic_retry=False,
                test_adaptation=False, learned_structure_formation=False, novel_principle_proven=False,
                gate_f_candidate=False, production_adoption=False)
