"""V5-B bit-aware replay diagnostic. No input construction, timing or fitting on import."""
from __future__ import annotations

from . import c364_local_operator_contract as parent

EXPERIMENT_ID = "C371-v5b-bit-replay"
STAGE = "V5-B-BIT-REPLAY-DIAGNOSTIC"
REVISION = "C371-R0"
SOURCE_ANCHOR = "d7d300e95156e84f11f6eae0025dac28b675fee8"
SEEDS = (371001, 371002, 371003)
SIZES = (8, 12, 16, 24)
FAMILIES = ("ring", "triangle_tail", "ring_chord")
ARMS = ("enumerate", "cutset", "min_fill", "product", "routed", "dual")
EXACT = ("enumerate", "cutset", "min_fill")
REFERENCE = "cutset"
DEPTHS, TEST_TEMPLATES = parent.DEPTHS, parent.TEST_TEMPLATES
HORIZONS = (1, 64, 1024)
TOLERANCE = 1e-10
THRESHOLD = 0.01
MAX_SCIENCE_BYTES = parent.MAX_SCIENCE_BYTES
MAX_PUBLIC_SUMMARY_BYTES = parent.MAX_PUBLIC_SUMMARY_BYTES
require, canonical_bytes, digest = parent.require, parent.canonical_bytes, parent.digest


def native_configuration():
    return dict(fixture=False, domain="c371-native-v1", cases_per_template=24,
                seeds=list(SEEDS), sizes=list(SIZES))


def fixture_configuration():
    return dict(fixture=True, domain="c371-invented-fixture-v1", cases_per_template=1,
                seeds=[910371], sizes=[8, 12])


def validate_configuration(value):
    require(type(value) is dict and type(value.get("fixture")) is bool,
            "explicit C371 configuration and fixture flag")
    target = fixture_configuration() if value["fixture"] else native_configuration()
    require(type(value.get("seeds")) is list and type(value.get("sizes")) is list
            and canonical_bytes(value) == canonical_bytes(target),
            "only fixed native and invented C371 configurations are valid")
    return target


def active_arms(n):
    require(type(n) is int and n in SIZES, "registered hidden count")
    return ARMS if n == 8 else ARMS[1:]


def expected_work(config=None, phase="producer", reroutes=(0, 0, 0), dual_reroutes=(0, 0, 0)):
    """Add the actual number of whole cutset reruns to the fixed task schedule."""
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
    runs = {}
    extras = 0
    for arm, prefix, values in (("routed", "reroute", reroutes), ("dual", "dual_reroute", dual_reroutes)):
        require(type(values) in (tuple, list) and len(values) == len(DEPTHS)
                and all(type(x) is int and 0 <= x <= counts[arm] // len(DEPTHS) for x in values),
                "bounded extra cutset calls at each depth")
        for depth, value in zip(DEPTHS, values, strict=True):
            runs[f"{prefix}_{depth}"] = value
            extras += depth * value
    return dict(tasks=tasks, local_calls=tasks * sum(DEPTHS) // len(DEPTHS) + extras,
                final_queries=tasks + sum(runs.values()), **counts, **runs)


def science_file_names():
    return ("dataset.json", "evaluations.json", "resources.json", "summary.json",
            "artifact-manifest.json")


def specification():
    return dict(schema="fold-c371-scientific-specification-v1", experiment_id=EXPERIMENT_ID,
                revision=REVISION, source_anchor=SOURCE_ANCHOR, stage=STAGE,
                purpose="Measure the incremental bit accuracy, loss and cost of adding a marginal trigger to MAP replay",
                routing=dict(control="routed", candidate="dual", proposal="product", exact="cutset",
                             strict_probability_gap_below=THRESHOLD,
                             control_trigger="proposal top-two joint probability gap < 0.01",
                             dual_trigger="control trigger OR any own bit marginal p with abs(2*p - 1) < 0.01",
                             plan="compile both independent plans eagerly for each cell",
                             rerun="recompute the full trajectory from the original input on every trigger",
                             reuse="no predictions or plans shared across arms or tasks except own structural plans"),
                choices=dict(
                    scoring="offline first rotation per case after timing all arms, route inside timer",
                    arms=["product", "routed", "dual"], reference=REFERENCE,
                    map="lowest index maximizing the last log table plus exterior",
                    regret="cutset softmax mass at the exact MAP minus mass at the chosen index",
                    bit_regret="per case sum of abs(2*p_exact - 1) over bit disagreements vs cutset",
                    bit_replay="maximum tolerance 6e-10 and sum tolerance 6e-10 times cases",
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
                route_absolute_tolerance=TOLERANCE,
                route_check="both proposals vs product and each routed result vs selected reference, all 8 entries at every step, final logZ and 3 marginals, "
                                    "every matched pass and fresh verifier trajectories",
                timing="one independent setup per cell and arm, all active rotations per case, no warmup",
                order="Williams offsets 0 1 -1 2 -2 [3], reverse odd cases for five arms, add cell + case + repeat modulo size, setup case and repeat 0",
                cost_horizons_complete_tasks=list(HORIZONS),
                cost="setup_ns + horizon * mean full task ns across all cases and rotations, with separate nonconcentrated pass totals",
                cost_includes="first prior copy, port permutation, steps, trajectory capture, all queries, ranking, routing and full reruns",
                cost_excludes=["shared data", "scoring", "serialization", "independent verifier"],
                memory="process lifetime through measurement, numeric plan bytes separately",
                base_work=expected_work(), base_verifier_work=expected_work(phase="verifier"),
                extra_work="each reroute_d or dual_reroute_d adds d local calls and one terminal query per actual rerun",
                max_science_bytes=MAX_SCIENCE_BYTES, max_public_summary_bytes=MAX_PUBLIC_SUMMARY_BYTES,
                decision="diagnostic only", new_population=True, new_training=False, learned_parameters=0,
                automatic_retry=False, test_adaptation=False, learned_structure_formation=False,
                novel_principle_proven=False, gate_f_candidate=False, production_adoption=False)
