"""V5-B choice fidelity diagnostic. No input construction, timing or fitting on import."""
from __future__ import annotations

from . import c364_local_operator_contract as parent

EXPERIMENT_ID = "C369-v5b-choice-fidelity"
STAGE = "V5-B-CHOICE-FIDELITY-DIAGNOSTIC"
REVISION = "C369-R0"
SOURCE_ANCHOR = "13d76722889631eec66934b991bc0480a524d31c"
SEEDS = (369001, 369002, 369003)
SIZES = (8, 12, 16, 24)
FAMILIES = ("ring", "triangle_tail", "ring_chord")
ARMS = ("enumerate", "cutset", "min_fill", "isolated", "fixed", "product")
EXACT = ("enumerate", "cutset", "min_fill")
REFERENCE = "cutset"
DEPTHS, TEST_TEMPLATES = parent.DEPTHS, parent.TEST_TEMPLATES
HORIZONS = (1, 64, 1024)
TOLERANCE = 1e-10
MAX_SCIENCE_BYTES = parent.MAX_SCIENCE_BYTES
MAX_PUBLIC_SUMMARY_BYTES = parent.MAX_PUBLIC_SUMMARY_BYTES
require, canonical_bytes, digest = parent.require, parent.canonical_bytes, parent.digest


def native_configuration():
    return dict(fixture=False, domain="c369-native-v1", cases_per_template=24,
                seeds=list(SEEDS), sizes=list(SIZES))


def fixture_configuration():
    return dict(fixture=True, domain="c369-invented-fixture-v1", cases_per_template=1,
                seeds=[910369], sizes=[8, 12])


def validate_configuration(value):
    require(type(value) is dict and type(value.get("fixture")) is bool,
            "explicit C369 configuration and fixture flag")
    target = fixture_configuration() if value["fixture"] else native_configuration()
    require(type(value.get("seeds")) is list and type(value.get("sizes")) is list
            and canonical_bytes(value) == canonical_bytes(target),
            "only fixed native and invented C369 configurations are valid")
    return target


def active_arms(n):
    require(type(n) is int and n in SIZES, "registered hidden count")
    return ARMS if n == 8 else ARMS[1:]


def expected_work(config=None, phase="producer"):
    cfg = validate_configuration(native_configuration() if config is None else config)
    require(phase in ("producer", "verifier"), "registered scientific phase")
    counts = dict.fromkeys(ARMS, 0)
    for n in cfg["sizes"]:
        arms = active_arms(n)
        rotations = len(arms) if phase == "producer" else 1
        for arm in arms:
            counts[arm] += (len(cfg["seeds"]) * len(FAMILIES) * len(DEPTHS)
                            * len(TEST_TEMPLATES) * cfg["cases_per_template"] * rotations)
    tasks = sum(counts.values())
    return dict(tasks=tasks, local_calls=tasks * sum(DEPTHS) // len(DEPTHS),
                final_queries=tasks, **counts)


def science_file_names():
    return ("dataset.json", "evaluations.json", "resources.json", "summary.json",
            "artifact-manifest.json")


def specification():
    return dict(schema="fold-c369-scientific-specification-v1", experiment_id=EXPERIMENT_ID,
                revision=REVISION, source_anchor=SOURCE_ANCHOR, stage=STAGE,
                purpose="Measure changes to downstream choices and exact probability loss for "
                        "the fixed product correction and isolated approximation",
                choices=dict(
                    scoring="offline first rotation per case after all timings, without rerouting",
                    arms=["product", "isolated"], reference=REFERENCE,
                    map="lowest index maximizing the last log table plus exterior",
                    regret="cutset softmax mass at the exact MAP minus mass at the chosen index",
                    bits="each of the three terminal bit-one marginals >= 0.5",
                    gap="largest minus second largest joint probability",
                    exact_gap_lower_bounds=[0.0, 0.01, 0.05],
                    flag="own joint probability gap strictly below 0.01",
                    missed="unflagged MAP disagreement",
                    strata=["all", "nonconcentrated", "by_exact_gap", "by_depth", "by_template"],
                    nonconcentrated=["pair_cycle", "triple"],
                    replay="exact MAP indices, bit choices, gap bins and counts, "
                           "absolute tolerance per regret maximum and per case for regret sums"),
                configuration=native_configuration(), arithmetic="cpu-float64-numpy",
                arms=list(ARMS), exact_arms=list(EXACT), reference=REFERENCE, enumerate_max_hidden=8,
                families=list(FAMILIES), depths=list(DEPTHS), test_templates=list(TEST_TEMPLATES),
                wiring="one uniform input per hidden, two distinct uniform internals per output",
                inputs="PCG64 uniform symmetric unary 0.6, coupling 0.5, first incoming log entries 0.8",
                pairing="shared wiring, common edge and unary draws, prior, port permutations and exterior",
                incoming="own complete previous log table under the recorded port permutation",
                quality="primary per-case max abs across all steps and entries, abs logZ, max abs marginal",
                aggregation="linear p95 and maximum over cases per seed, size, family and arm",
                replay_absolute_tolerance=TOLERANCE, exact_control_absolute_tolerance=TOLERANCE,
                product_fixed_absolute_tolerance=TOLERANCE,
                product_fixed_check="all 8 entries at every step, final logZ and 3 marginals, "
                                    "every matched pass and fresh verifier trajectories",
                timing="one independent setup per cell and arm, all active rotations per case, no warmup",
                order="rotate active arms by cell ordinal + case ordinal + repeat, setup by cell ordinal",
                cost_horizons_complete_tasks=list(HORIZONS),
                cost="setup_ns + horizon * mean full task ns across all cases and rotations",
                cost_includes="first prior copy, port permutation, steps, trajectory capture and final query",
                cost_excludes=["shared data", "scoring", "serialization", "independent verifier"],
                memory="process lifetime through measurement, numeric plan bytes separately",
                work=expected_work(), verifier_work=expected_work(phase="verifier"),
                max_science_bytes=MAX_SCIENCE_BYTES, max_public_summary_bytes=MAX_PUBLIC_SUMMARY_BYTES,
                decision="diagnostic only", new_population=True, new_training=False, learned_parameters=0,
                automatic_retry=False, test_adaptation=False, learned_structure_formation=False,
                novel_principle_proven=False, gate_f_candidate=False, production_adoption=False)
