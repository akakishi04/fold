# C364 — learned local-operator consolidation pilot

2026-12-14 Japan time. Revision **C364-R0**. Stage
**V5-B-NEXT-PRINCIPLE-CONSOLIDATION-PILOT**.
Prepared specification; native result **NOT JUDGED**. Activation and reviewed
source are authoritative only in the Formal state of the handoff.

## One question

Can a recurrently useful exact local computation be fitted into a dedicated
neural operator, transferred into unseen exterior factors and self-fed
compositions, and repay its registered acquisition cost against optimized exact
computation and an equally parameterized recurrent learner?

This implements the first prerequisite in the
[formation and consolidation proposal](proposals/computation-formation-and-consolidation-2026-12-13.md).
The computation, feature interface, matcher and task generator are supplied.
Selection uses a deterministic TRAIN-only rule. It does not learn a planner,
discover new primitives, change topology or update during TEST. Even PASS
establishes only bounded consolidation. Original general-purpose reasoning,
learned structural formation, future12B-class deployment and tokenizer redesign
remain objectives, not demonstrated capabilities. Gate F is unchanged.
C362–C363 remain closed; no parent model/corpus/output is consumed. C351 stays
deferred. No native scientific population is used in authoring or source review.

## Exact task and complete interface

Each block has eight internal binary variables and three retained boundary
variables, spins in{-1,+1}. Its positive factors comprise eight unary fields,
eighteen pairwise couplings, and one incoming factor over internal(0,1,2).
Twelve edges join internal variables; six join internal and boundary variables.
Boundary-only exterior factors are outside the operator. The input contains
**34float64 values**:8fields,18couplings, all8 incoming log-factor entries.
Its output is all8 unnormalized log-factor entries over boundary(8,9,10):

\[
 \log\phi_B(b)=\log\sum_i\exp\left[
 \sum_{v\in I}h_vi_v+\sum_{(u,v)\in E}J_{uv}s_us_v+
 \log\psi_{\rm in}(i_0,i_1,i_2)\right].
\]

Fields are uniform[-0.6,0.6], couplings[-0.5,0.5], first incoming entries
[-0.8,0.8]. Subsequent incoming entries use that arm's actual preceding output
after a registered port permutation. Unnormalized scale is preserved; queries
concern only retained variables, not eliminated interiors.

The three motifs are `ring_chords`, `ladder_diagonals`, `hub_branches`. Exact
computation uses cached deterministic min-fill schedules, vectorized NumPy
factor alignment/addition and logaddexp. It does not enumerate assignments in
measured tasks. A separate exhaustive fixture oracle checks equality to2e-13.
Factor-addition counts are1304/776/1072; peak intermediate entries64/32/64.

## Selection and frozen fitting exposure

Forty-eight TRAIN_DISCOVERY traces contain18ring/19ladder/11hub occurrences.
Frequency times factor-addition count, lexical tie break, gives scores
23472/14744/11792 and selects `ring_chords`. Actual discovery computations/time
are recorded. This rule is supplied, not learned structural discovery.

The selected motif gets4096 TRAIN and128 independent DEV examples, each with
independent unary exterior factors. The data record binds feature/teacher arrays,
exteriors, cases, permutations, motif registry and generator versions. SHA256
keyed domains separate partitions. Native domain is `c364-native-v1`; invented
fixtures and author feasibility use distinct domains/seeds. Data construction
computes TRAIN/DEV teachers, but no TEST teachers are supplied for fitting.

Both arms use seeds**364001/364002/364003**, **4096Adam updates** per seed/arm,
batch64, lr0.001, betas(0.9,0.999), eps1e-8, weight_decay0, foreachFalse,
no scheduler. Registered hash(seed,update,slot) indices give paired arms the
same samples/teachers. No early stopping, checkpoint selection, TEST tuning,
extra seed or automatic retry. Only FINAL states enter task evaluation.

The loss is elementwise mean squared error on unnormalized log factors plus
0.25mean KL between softmax(exact+exterior) and softmax(predicted+exterior).
The operator never receives the future TEST exterior or subsequent block.

## Three computations

| Arm | Computation | Independent parameters |
| --- | --- | ---: |
| A exact | Cached min-fill NumPy sum-product elimination | 0learned |
| B tied | Width82, one transform applied five times | 10423 |
| C dedicated | Width41, five separately learned transforms | 10423 |

Both neural models have input-linear+SiLU, five updates
`h = h + 0.2 * SiLU(layer(h))`, and a nine-value head. Eight logits form a
normalized log table, the ninth gives learned log scale. Incoming logsumexp is
extracted/restored exactly, with common analytic8*log(2) scale baseline. Every
parameter is active; none pads the count. P_B=82^2+45*82+9 and
P_C=5*41^2+49*41+9. All arithmetic is CPUfloat64.

This matches parameter capacity, not hidden width or executed arithmetic, so
weight sharing alone is not isolated. C is an ordinary learned approximation;
no novel mathematical primitive follows from its construction or a PASS.

## Unseen composition and coverage

TEST crosses all3motifs, depths1/2/4, and three unseen exterior templates:
pairwise boundary cycle, three-variable interaction, and concentrated(+6 on
one assignment/-6 elsewhere). Each cell has64tasks: **1728TEST tasks** per
seed/arm/stage. Concentrated favored assignments are balanced. Another
**192RETENTION tasks** have depth1/unary exteriors,64per motif. Retention means
preserving formerly exact supported tasks, not neural continual-learning memory.

Within one task every block uses the same motif; arbitrary mixed-motif chains
are outside scope. IDs are canonical. Boundary-port composition is tested,
not a learned matcher over arbitrary renamed graphs. Unselected motifs explicitly
dispatch to A in both neural arms. Every selected call must use its learned
operator; no error-dependent exact fallback.

Each trajectory is self-fed. Whole-task error compares against the full exact
trajectory. Local error compares with a detached exact oracle on that arm's
actual preceding approximation. This prevents teacher forcing from hiding
composition errors. Scoring oracles are outside neural timing intervals.

All fitting, DEV and12owner constructions/restores finish before primary task
timing. A/B/C run consecutively per task, rotated by(case index+seed index)%3.
Fresh B/C replay uses a separate modulo2 rotating pass. There are no hidden
warmup forwards. This reduces order bias; hardware noise remains. Three seeds
and fixed generated cases are not a population-level significance claim.

## Fixed gates

Thresholds are frozen before native execution. Author feasibility misses the
local-error limits; those limits are not relaxed.

| Condition | Requirement |
| --- | --- |
| Learning, every seed/both arms | FINAL DEV loss<=0.80*initial DEV loss |
| Input-sensitive C, every seed | C DEV loss<=0.90*scale-preserving TRAIN-mean DEV loss |
| C marginal error, each selected-motif stratum/seed | Mean<=0.02, p95<=0.05, max<=0.10 |
| C absolute logZ error, each such stratum/seed | p95<=0.35, max<=1.00 |
| C local complete-table error, each such stratum/seed | p95<=0.20, max<=0.60 |
| Eligible selected calls | 100%learned, no hidden fallback |
| C amortized cost, every seed | <=0.95of A and <=0.95of B at fixed horizon |
| Saved integrity | Full trajectory/query replay difference<=1e-12, unchanged weights |

Marginal error per task is max absolute error of3retained marginals. Local
error per call is max absolute error of8log-factor entries. Strata remain
separate by TEST/RETENTION, depth and exterior template. Unselected exact
outputs cannot dilute learned quality. The TRAIN-mean baseline removes known
incoming logsumexp, averages TRAIN target residuals, then restores DEV input
scale; it detects a constant learned response plus known scale.

Joint PASS requires all learning, C-quality, coverage and cost conditions.
B quality is fully reported. Integrity failure is INVALID; a valid quality/cost
gate miss is a saved and published scientific FAIL, without automatic retry.

## Costs, runtime and memory

The horizon is**1,000,000complete tasks**, equal three-motif TEST mix:
T_a(H)=acquisition_a+H*mean_complete_TEST_task_time_a. This is extrapolated
amortization, not one million executed tasks. Break-even and inference-only
ratios are also reported.

Each learned arm pays shared data/teacher/discovery preparation and first
independent analysis, own construction, replay loading, state snapshots,
fitting, initial/final DEV, and FINAL/REPLAY measurements including retention.
The fitting interval begins before Adam construction and includes optimizer
setup, minibatch sampling and every update through the final update.
Shared analysis is conservatively charged in full per seed/arm and includes
other arms' audits. A pays discovery/schedule preparation represented there,
plus future measured tasks. Extra teacher/case generation is charged to learned
arms. Measured tasks include copying, fixed matching/dispatch, permutation,
native forward guards, computation, insertion, exterior application and query.
This is not kernel-only speed or accelerator throughput.

Excluded from algorithmic acquisition: author calibration, duplicate producer
analysis, JSON serialization/fsync, producer saved-file reread, fresh verifier,
and orchestrator source-proof overhead. Do not call this repayment of every
project/verification expense. `c364_science_elapsed_seconds` covers the producer
through saved verification; `science_process_seconds` covers the entire
supervised science process; execution `elapsed_seconds` includes tests and
fresh verifier. Receipt `science_seconds` stops before its saved verification.
Resource `producer_seconds` stops before duplicate analysis/serialization.

Process-lifetime RSS is sampled after fitting, task evaluation and first
independent analysis. Later serialization/verification may peak higher. This
is not per-arm RAM or full-invocation peak. All12owners are retained for
independent storage. CPU64/two threads only; no GPU/VRAM claim. Evidence cap
256MiB, summary1MiB. Manifest bytes cover weights, trajectories and metadata.

## Interpretation and next decision

[Author feasibility](c364-author-feasibility.md) discloses all three finite
recipes/checkpoints. SiLU residual learning beats the mean response, but still
misses strict local quality and dedicated is less accurate than tied on that
one author seed. Formal failure is a material possibility. No formal native
partition was inspected. This experiment measures where the recipe fails by
composition/exterior type as well as whether joint gates hold.

After completion, audit published metadata/logs before deciding next work.
If quality fails, inspect local versus accumulated error before scaling. If
cost fails despite quality, retain exact computation at this scope/horizon.
Joint PASS supports only a new, separately registered formation/selection
question. A new recipe requires new exposure accounting; do not rerun a valid
negative until it passes. INVALID instead requires same-C repair with all
attempt data preserved. No automatic production or large-model training.
