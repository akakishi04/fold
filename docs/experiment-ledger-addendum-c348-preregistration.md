# C348 preregistration: fixed smooth within-query-pair maximum

Date: 2026-12-06 Japan time.
Experiment: C348-v5b-pair-smoothmax.
Stage: V5-B-PAIR-SMOOTHMAX.
Acceptance base: 0331f737e34951496eaff8290b48b0d438071374.
Manifest SHA256: 305b1c3d486d012c0ac5647c39f9af1dc478b74a43170349faa69327826c2b4b.

This file is one of seven new OWN files. Source, tests, runner and launchers must
finish authoring and pass independent review of complete committed remote bytes
before activation. The later documentation-only readiness HEAD is the user's
ExpectedHead; neither the source-only registration nor the main merge is that
execution identity. C347 acceptance is a separate preceding commit.

## One scientific question

At identical rates and training budgets, does a prospectively fixed smooth
within-query-pair maximum improve interior answer and both-query correctness
while retaining every registered domain against hard pair-max and ordinary CE?

C347 resolved an arithmetic discrepancy in C346. Interior HOLDOUT half-rate
pair-max lost 170 correct answers and 120 complete pairs against default pair-max,
despite lower aggregate mean CE and pair-max. Rescued and still-wrong answers
supplied large loss reductions; exact correctness and loss need not move together.
One large seed recovery strongly affected the aggregate, and the mismatch also
occurred within another individual seed. Ordinary CE remained the strong control.

This motivates testing a different within-pair weighting at the default rates.
It does not prove hard-max gradient starvation, clipping, learning-rate causality,
undertraining or a capacity limit. C348 is a new prospective candidate comparison,
not a reinterpretation of C346's accepted negative or C347's diagnostic PASS.

## Changed and held constant

For full256 per-query cross entropies a and b, define

```text
mean_pair(a,b) = (a+b)/2
hard_pair(a,b) = max(a,b)
smooth_pair(a,b) = tau * (logsumexp([a/tau,b/tau]) - log(2))
tau = 1.0 nat, fixed before this cohort is run
```

The selected batch loss is the mean over 24 canonical pairs. Use stable
logsumexp, not exp followed by a naive sum. In exact arithmetic mean_pair <=
smooth_pair <= hard_pair and smooth_pair(a,a)=a. The smooth derivative weights
are softmax([a/tau,b/tau]); finite precision can underflow a very small weight.
Do not promise an unconditional nonzero useful gradient for every member.
The subtractive log(2) normalizes values and does not alter gradient weights.

| Arm | Selected objective | Noncore LR | Core LR | Role |
| --- | --- | ---: | ---: | --- |
| mean_ce | Mean full256 CE across 48 answers | 0.005 | 0.0005 | Ordinary-CE reference |
| pair_max | Mean hard maximum across 24 pairs | 0.005 | 0.0005 | Matched hard-max control |
| pair_smoothmax | Mean normalized smooth maximum, tau=1 | 0.005 | 0.0005 | Candidate |

All arms use the same optimizer group rates from initialization. The changed
factor is the objective reduction. There is no half-rate arm, temperature search,
auxiliary penalty, coefficient schedule, loss scaling, rate compensation,
optimizer restart, clipping change or later checkpoint selection. Compute all
registered reductions from the same logits in every arm to preserve accounting.
The intervention changes both weighting and objective curvature; an outcome
alone cannot uniquely identify a prior optimizer failure mechanism.

Fresh initialization seeds348001..348005 and paired order seeds348101..348105.
All three models at each seed have independent storage and exactly equal initial
states. Canonical event order, actual tokens/targets, pair metadata and exposure
fingerprints match. No accepted trained weights initialize a fit. The authored
task family is reused; fresh seeds do not make an untouched external benchmark.

Architecture remains native mean+last dual readout,14256 parameters/core3328,
64 slots, full256 output classes, CPU float64, two threads. AdamW uses betas
(.9,.999), eps1e-8, weight_decay0 and global clip1. Each model retains one
continuous optimizer for2400 updates: one1200-event cycle repeated twice,
48 rows/24 complete query pairs per update. All15 fits finish before the full
normal/masked/order evaluation and replay. No production runtime is changed.

## Data and actual exposure

Canonical192 TRAIN/96 HOLDOUT logical rows, three profiles and both languages.
Reuse immutable mixed45 banks, balanced selectors and complete query metadata.
Before optimizer creation and before every training forward, verify that each
pair has distinct counterpart queries and targets and matching canonical fields.
Even batch size or arbitrary adjacency is not a pairing proof.

| Domain | Presentations per logical TRAIN row over2400 updates |
| --- | ---: |
| original2 | 200 |
| original3 | 200 |
| original4 | 50 |
| original5 | 50 |
| original6 | 0 |
| interior4 | 100 |

These are per-model counts across profiles, not sums across seeds. Each model
uses115200 training rows and3168000 nonpadding tokens including BOS/EOS. HOLDOUT
and masked views are never fitted. Original6 TRAIN denotes a value-combination
partition; its names/prompts have zero training exposure. Original1 remains
descriptive and cannot rescue the registered original2..6/interior4 gate.
Matched updates, rows and tokens do not establish equal measured FLOPs or time.

## Fixed capability gate and reporting

Keep the inherited exact scorer semantics: local accuracy>=.90, query-pair>=.80,
evidence-mask drop>=.35, query-mask drop>=.35 and both-order>=.80. The candidate
gate is the conjunction of four separately reported requirements:

1. All five candidate states pass every original2..6 and interior4 complete gate.
2. Candidate-minus-hard-pair-max normal answer AND both-query-correct counts are
   nonnegative for EACH5 seeds x6 domains x2 splits:120 inequalities.
3. The same120 inequalities hold against ordinary mean CE.
4. Pooled interior gains against hard pair-max are strictly positive for all four
   endpoints: TRAIN answers/pairs and HOLDOUT answers/pairs.

Two controls produce120 seed/control/domain/split contrasts and240 retention
inequalities. Keep every seed and stratum. Report eligible candidate count, each
arm's complete-pass set, all retention failures and all four strict gains and
headroom counts. A perfect hard-max control gives zero headroom at that endpoint;
the strict conjunction remains a valid negative. Do not reselect seeds, extend
training, relax thresholds or add a favorable subset after seeing results.

Record answer/pair rescues, regressions and support/collapse partitions for both
splits and controls. A composite FAIL does not imply every measured effect is
absent; identify which subgate failed and which paired outcomes changed.

From saved full256 normal logits, compute all180 state/domain/split terminal
mean-CE, hard-pair-max and fixed-tau smooth-pair summaries and all120
candidate-minus-control contrasts, using all three metrics for every arm.
Coverage is77760 answers/38880 pairs across all three profiles/both languages.
Use full-class first-index argmax and exact metadata pairing. Loss signs are
descriptive and cannot substitute for the correctness gate or select a model.
Domain/split averages are not whole-training exposure-weighted objectives.
Persist all2400 preupdate mean-CE/hard-max/smooth-max/selected losses, norms and
both optimizer group rates per state. Preupdate trace losses and norms are not final-checkpoint losses, exact clipping
event counts or update-magnitude measurements. Slot4 mixes multiple domains.

## Scientific work and outputs

15 training/evaluation states and15 optimizers;36000 updates/backwards/optimizer
steps;1728000 training rows;41130 model forwards;2220480 total row presentations;
164520 core forwards;82260 query-projection calls;30 strict state loads;
one checkpoint-bundle load and one new bundle write; network calls0.
Raw saved logit payload is1008599040 bytes. Preflight, parent reconstruction and
historical regression fixtures have separate accounting outside scientific WORK.

Six required local-only science outputs:

```text
experiment-plan.json
training-traces.json
trained-models.pt
evaluations.pt
measurements.json
validation-summary.json
```

Primaryscience/summary.json uses fold-c348-trained-v1, with status PASS iff the
fixed candidate gate passes and FAIL otherwise; scientific_execution_valid=true,
capability_gate_applicable=true, gate_f_candidate=false, production_adoption=false.
The envelope is fold-c348-execution-envelope-v1. A complete verified capability
miss is a valid scientific negative. Gate F is not passed by this local comparison.

Data, tensor bundles, checkpoints and generated run artifacts stay local. Only
the formal console log and its metadata are mirrored to
docs/experiment-run-logs/c348/latest.log and latest.json by a dedicated publication
commit. The scientific execution HEAD and later publication HEAD remain distinct.

## Immediate accepted parent and source protection

The immediate parent is accepted diagnostic C347, not trained C346.
Execution1adf3afc65e17496492fce28ed251c55e7b3490a;
publication275fef68c150e1e407c170792bf5ce009208638e.
Folder:runs/c347-saved-loss-transition-6662846d93544098aa659c15d4bc0320/.
Primary35964790f9984e595ca2dcf2c69d9b6805c1aedff66f716022be26b59c451605.
Envelope9db39d0445522afccf3c5701e167a5a466632fc854e89c4edae59f4b6f0f0f5e.
Executor blob be4e4220b24e99e55a7c32b289ad85e8cfe278c0.
Benchmark blob5981644b491a390f2a0de7063a9966d76eb7e4c5.

Require fold-c347-diagnostic-v1/fold-c347-execution-envelope-v1, PASS,
diagnostic_execution_valid=true, capability_gate_applicable=false and no Gate F
or production promotion. Call the real C347 check_summary; keep nested C346's
candidate_gate=false/eligible_seed_count=0 and its complete accepted summary.
C347 science sources are unchanged from the original reviewed science revision.

C347.semantic_recheck(c347_science,c346_science,data_out,cx,read) takes five
distinct arguments under no_neural. The C347 reconstruction uses its protected
C346 saved inputs; do not separately rerun ancestor training or neural replay.
C348 run_training(out,data_out,cx,root,pins,read) takes six arguments outside
no_neural, and C348 semantic_recheck(out,data_out,cx,read) takes four inside it.
Terminal-audit helpers and architecture/data helpers retain their original
schema roles; the diagnostic immediate parent is not a training helper alias.
Every direct or lazy repository-local deciding dependency remains pinned.

Retain all501 C347 outputs:4 science + primary + envelope +495 validation/proofs.
The495 closure is493 regression proofs(3+245 JSON/log pairs), validation-receipt.json
and the closed validation.log. Reuse the pinned C347 verify_validation and match
its binding against the accepted envelope. Do not omit the receipt/log when
enumerating inherited outputs or invoke the parent's current-ACTIVE guard.

Child958 sources=951+7 OWN;10189 protected inputs=9681+501+7. Native read leases
have capacity10189 with no eviction or unlocked fallback; final uncached rereads
cover every identity. Accepted ancestor sources, tests and artifacts are immutable.
The sealed manifest is the executable authority for registration counts.

## Regression inventory and execution boundary

Own tests: 101 (66 science,
35 execution).
Full tests: 6825 across247 isolated modules. Actual source
loaders must construct the complete6724-ID/245-module C347 prefix unchanged.
Parent ordered-ID SHA256:
28b5c7fc80732b94cdb32f94f241cc142dff3e9da0dc68fdba26ded270ffef58.
Full ordered-ID SHA256: c4491483c64ab4289549bedc30fcd69169f3fd65772c951921205123e53edd7f.
Actual candidate count: 6826 before the sole inherited exclusion:
tests_lm.test_v05_c204_live_v2_mixed_channel_loop.C204Tests.test_33_active_dispatcher_resolves_current_formal_state.
No new exclusion, skip or accepted-test edit. Preserve the C272 compatibility
seal and run all11 C272..C282 handoff consumers on the final activation bytes.

Use the existing registered .venv-py31315: Python3.13.15, Torch2.10.0+cu130,
NumPy2.3.5, CPU float64, two threads. No environment upgrade is part of C348.
Branch feat/sft-target-loss; prefix runs/c348-pair-smoothmax-<id>/.
Route: invoke_active_v2 -> invoke_c348 -> run_c348 -> c348_execution.
Parse the dispatcher in the standard user block and the selected launcher/runner
before execution. Wrong branch, dirty tracked tree, stale HEAD, wrong/nonunique
ACTIVE or parser failure skips before scientific logging and publication.

Validate performs compile/import/inventory, six inherited C344-R1 native cleanup
checks, registered runtime/locking/source/input/parent checks, and one C348 native
objective/model/backward preflight BEFORE the complete regression. The preflight
checks all five schedules and uses one discarded native model with three zero-step
optimizer configurations:24 forwards,96 row presentations,96 core calls,
48 query-projection calls,12 backwards,0 updates.
It covers all three arms, both cycles/families and English/Japanese query pairs.
Record its structured successful result inside validation-receipt.json; this is
not an extra output file and does not alter scientific WORK. A failed preflight
must prevent regression and training.

After one full regression succeeds, close validation.log, verify every indexed
module/ID/process proof, reread the inputs and write the bound validation receipt.
247 modules give497 regression proof files(3+2*247); receipt/log make499 files in
the validation closure. Execute reuses that exact499-file closure and preflight
result under leases. It runs zero additional full regressions or native preflights.
Both the scientific worker and fresh verifier check the pure preflight receipt,
closed log hash, proof map and final uncached10189-input/499-output rereads.

Final successor retention is507 files=499 validation/proofs +6 science + primary
and envelope. The envelope binds native-preflight and regression execution counts
Validate=1/Execute=0. Windows may reuse numeric PIDs after a module has exited;
proofs bind each indexed invocation's own launcher/worker topology.

A Validate failure stays local with AUTHORING_RUNTIME_PREFLIGHT_FAILED,
experiment_executed=false and execution_log_publish_attempted=false. No scientific
result is judged from that failure and no retry is automatic. Preserve the attempt.

## Review, stop and next response

Before a user command, complete normal and CP932-simulated own tests, source import/
compile/free-name audit, actual full-suite inventory construction, PowerShell AST
checks and an executed validation-failure launcher fixture. Independently re-fetch
committed OWN7 through EOF, recompute the seal, audit parent/schema/ABI/direct pins,
and record the reviewed SHA and PASS in the authoritative handoff. Final readiness
also requires all11 historical handoff consumers and the actual new guard.
Author checks do not claim that the full Windows runtime gate already ran.

Any missing protected source/input, wrong schema, nonfinite, failed/skipped test,
broken replay/receipt or absent final fresh verification is an integrity failure,
not a usable capability result. Stay on C348 for recovery without changing the
scientific design. A verified capability FAIL is accepted negative under the
unchanged gate. Do not rerun accepted ancestors or automatically retry this run.
If only log publication fails, repair transport using the existing log; do not
rerun science. Freeze the experiment branch while the user is executing.

After a valid result, fetch the remote metadata/log, distinguish execution and
publication identities, apply Current response format v2 and prepare the next
one-question experiment. C349 is not registered by this document.
