# FOLD experiment ledger and handoff

Updated: 2027-01-02 Japan time.
Conversation protocol: docs/experiment-conversation-handoff-protocol.md, Current response format v3.
Current mode — V5-B C371-R0 accepted as a valid completed diagnostic. Hand-written replay series closed. Decision-based formula selection and the first learned replay policy closed in development. Split replay and last-stage repair closed in development. Four-decision and restricted exact carry references available for opt-in use. Single-slot, selective two-slot and bounded identity studies complete in development. Counterexample revision and observation reuse evaluated. Direct evidence reuse and table-first state sharing are available for opt-in use. Learned revision transferred to unseen pairs with supplied relation features. A FOLD advantage over Dense did not replicate. Shared state formation from paired observations, new initializations and targeted confirmation were evaluated in development. Learned check allocation and compact decision references are available for opt-in comparison. Temporal decisions, biased observation and propagation to a related cell have been evaluated in development. C372 is unregistered. No experiment is open for execution. C370-R0 is accepted as a valid completed diagnostic. C369-R0 is accepted as a valid completed diagnostic. C368 remains ACCEPTED VALID DIAGNOSTIC COMPLETE. C367 remains ACCEPTED VALID DIAGNOSTIC COMPLETE. C366 remains ACCEPTED PASS, C365 remains ACCEPTED VALID DIAGNOSTIC COMPLETE and C364 remains ACCEPTED VALID NEGATIVE.
C357-R1 remains accepted valid negative and its narrow allocation series is closed.
Branch `feat/sft-target-loss`. Keep the qualified Windows environment.

2026-12-13 research objective alignment: The PRIMARY objective is an original
general-purpose reasoning architecture. A conventional 12B-class model is the
REFERENCE SCALE for eventual practical deployment, not a mandatory 12B FOLD
parameter count, validated equivalent ability, or fixed global byte ceiling.
The present local hardware budget is one16GB VRAM GPU plus64GB system RAM.
Local quantized inference is the practical design target; full12B mixed-precision
AdamW training from scratch is not a native requirement. Exploration grows by
stages. See [objective and 12B reference](research-objective-and-12b-scale-2026-12-13.md).
This does not amend accepted scientific evidence, Gate F or ACTIVE state.

2026-12-13 tokenizer alignment: Original-tokenizer redesign remains in scope:
segmentation, vocabulary, embedding and output mapping, not only post-hoc
compression. Byte-259 is the controlled current input baseline, not final
architecture. Preserve byte data as canonical; causal variable grouping is a
candidate at V5-G, while the core-facing I/O interface merits early design.
See [tokenizer research scope](tokenizer-research-scope-2026-12-13.md).
No experiment is activated by this clarification.

2026-12-13 conceptual design proposal: [computation formation and consolidation](proposals/computation-formation-and-consolidation-2026-12-13.md)
sets provisional state/operator/formation/consolidation contracts and one bounded
prerequisite: a learned local transition must transfer to unseen surrounding
structures and justify its full cost against optimized exact computation and a
matched fixed learner. The first proxy uses positive factor-graph elimination;
its planner is supplied, so it does not establish learned self-formation or a
novel reasoning principle. The proposal does not adopt an architecture. Its first
bounded prerequisite is now implemented as C364, with separate preregistration
and disclosed TRAIN/DEV feasibility. Its completed R3 scientific run is now accepted as a valid negative; earlier invalid attempts are preserved below.

2026-12-12 user reaffirmation: after a completion report, retrieve and review
the published data, determine the outcome, then perform the next concrete work
in the same response within the authorized scope. Finish author-side preparation;
do not stop at review, reporting or documentation and wait for another "proceed".
Closing a series, integrating a reference or having no ACTIVE experiment does
not leave the project's next deliverable empty. INVALID directs the next work
to same-C repair. See conversation protocol section 0.2d; this clarification
does not register a new C or authorize automatic native execution.

## V5-B transfer decisions from observed outcomes after C371

[Five studies, controls, costs and replication records](stream-transfer-after-c371.md).
Continuing occasional checks allowed a paused rule to resume. In the primary
partial-change schedule, the three frozen FOLD predictors lost 23, 37 and
26 correct-cell equivalents against uninterrupted transfer with the same
196 checks. They did improve on uninterrupted transfer after abrupt changes.
No FOLD-specific advantage was established. Concentrating checks in one
context can conceal a decline in another.

In a fresh evaluation, passing one observation to the opposite corner of
the same block improved 32-step exact histories by 210 of 46,080 under the
primary schedule and lost 45 when changes were sampled at cell level.
This relation was supplied. Paying for two observations at once made changes
in agreement observable but reduced opportunities to reuse a single answer.
In the primary comparison with 600 checks, using the latest paired agreement
lost 45 points against checking once on each table and always propagating.

Keep the [gate](../fold_lm/v05_benchmarks/stream_gate.py) and
[local relation](../fold_lm/v05_benchmarks/stream_partner.py) as opt-in
references. Close threshold tuning on this distribution. Next investigate
whether a model can choose where to propagate a correction from observed
examples of relations, including abstention. Separate informative examples
from controls with identical observations, permute location identities and
test mismatched examples. Charge for acquiring the examples and check all
32 steps against the supplied rule, Dense and Shared. No default change,
online weight update, ACTIVE, C372, formal TEST or Gate change.

## V5-B learning when to verify after C371

[Results, procedures, source commits and audit hashes](check-value-after-c371.md).
The four development studies used 384 distinct held-out composition layouts.
With the same number of checks per tentative flip count, the learned policy
beat random allocation across episodes in all six starts. Choosing a specific
address within an episode did not yield a consistent benefit. Supplied count
features, the initial extrapolation rule and rollback scopes remain hand-built.
No FOLD-specific advantage was established.

Keep the [per-address](../fold_lm/v05_benchmarks/check_runtime.py) and
[per-table](../fold_lm/v05_benchmarks/check_compact.py) policies as optional
references. The small linear policy gained 47.75 correct-cell equivalents on
15,360 decisions over the same model without a check option, charging 0.25
per check and excluding direct answers. One shared-symbol condition contributed
+79.125. Across the other nine the difference was -31.375, or +24.125 with
directly observed answers credited. Do not enable automatic consolidation.
The follow-up on selective observation, random checks and recovery delay is
reported above. No ACTIVE, C372, formal TEST or Gate change.

## V5-B shared state and checking a tentative revision after C371

[Development results, seven protocols, source commits and audit hashes](formation-transfer-after-c371.md).
Learning how much each observed pair contributed to one shared state helped.
Swapping summaries across tables under the same exception condition cost very
little. Switching to another condition hurt. Field equality and the initial
mask were supplied. On two fresh training sets and six starts, accuracy was
77.62% fixed, 81.74% FOLD, 81.77% Dense and 82.65% FOLD with engineered
features. Full-history exactness was 64.97%, 70.91%, 70.95% and 72.24%.
Keep the original initialization and probe plan. Gains on entirely unobserved
rectangles were small and inconsistent across exception types.

Keep the [guard](../fold_lm/v05_benchmarks/formation_guard.py) and
[one additional observation](../fold_lm/v05_benchmarks/formation_recheck.py)
as opt-in references. In a separate rule comparison, checking a proposed
change and retracting all tentative changes on contradiction yielded 11,149
correct out of 14,358 paired questions. A random check yielded 11,137.
This is a small development result with one sampled order per layout.
No automatic consolidation or default change. The follow-up above evaluated
when and where to verify, including partial contradictions, observation costs,
lost correct revisions and later history errors. C372 remains unregistered.

## V5-B unseen-pair transfer after C371

[Results, limitations, procedures and source commits](unseen-transfer-after-c371.md).
Only still-hidden pairs count. All arms saw the same 20 additional observations.
The initial result on twelve composition tables favored FOLD over Dense by
8, 23 and 12 out of 5,280 decisions. With the same frozen weights on 96 new
composition tables the differences were −80, +116 and −103 out of 42,240.
The replicated mean accuracy was 76.96% fixed, 80.54% adaptive rule, 82.19%
FOLD and 82.24% Dense. All-step exactness over 84,480 ordered histories was
64.04%, 69.24%, 71.49% and 71.54%, respectively. FOLD-specific superiority
did not replicate. Only about 5.7% of the net FOLD gains came from blocks
with no observations. Keep revisions provisional, particularly on scattered exceptions.

Removing the supplied table-wide statistics during training and evaluation
cost FOLD 3.20 points and Dense 3.00 points in a new comparison. The opt-in
[table-first reference](../fold_lm/v05_benchmarks/unseen_reuse.py) shared
one working state across 44 decisions. Predictions matched same-order full
evaluation. Classifier time fell by 11.8% for FOLD and 12.9% for Dense
on this CPU workload. The common feature stage was outside that timing.

The follow-up above evaluated whether the model could build this shared state from
individual observations without the manually aggregated relation features.
It retained the binary proposal and original budget for the model comparisons,
with relabelling, new relations, damage, formation costs, Dense and Shared controls.
No new ACTIVE, C372, formal TEST, Gate or default core change.

## V5-B counterexamples and evidence reuse after C371

[Report, protocols, source commits and audit hashes](revision-after-c371.md).
Under the Latin assumption, revising an affected rectangle and replaying only
affected transitions restored all 257,792 histories on 143 answered tables.
The 32-symbol mixed updates took 20.6% less time, but full replay was faster
for 8 and 16 symbols. A single off-rectangle exception broke 504/6,144 histories
in a separate test of the locality assumption. Keep inferred values provisional.

[Direct observations by revision](../fold_lm/v05_benchmarks/scoped_evidence.py)
reproduced 9,216/9,216 histories on 48 streams with externally supplied revision
labels. Carrying observations between batches within each version reduced
requests from 13,717 to 3,060. Silent version changes broke 245 histories.
On those same streams, batching pending reads took 608 simulated rounds versus
96 for fetching all 3,072 missing values across versions at first use.
This is a reference for measured facts. No weight update or learned transfer
has been established. No default core, native, formal TEST, C372, ACTIVE or Gate change.

The follow-up comparison above excludes observed cells from every transfer score.

## V5-B selective updates and unseen transitions after C371

[Report, protocols, audit digests and source commits](selective-update-after-c371.md).
In the 64-step mixed task the original two-slot FOLD path was exact on 47/1,536
trajectories. Re-embedding the model's own predictions reached 1,536/1,536 for
FOLD, Dense and Shared alike. All nine models already had perfect one-step tables.
Keep recoding as a development control for discrete tasks with explicit destinations.
When only 48 of 64 ordered pairs were taught per table, FOLD got 22/288 withheld
pairs right, Dense 23 and Shared 16. No FOLD-specific advantage was established.

A separate, manually specified library of two-step expressions recovered 71/72
opaque polygon composition tables and abstained once. Both fixed rules abstained
on all 72. Changing only one invisible block left the observations identical,
and all 71 proposed completions then failed. Treat inferred rules as provisional.
The subsequent revision study above compared collateral errors, work and
memory against full replay and reset. No default core change, formal TEST,
native run, C372 registration, ACTIVE or Gate change.

## V5-B retention and update behavior after C371

[Results, protocols, source pins and audit hashes](carry-response-after-c371.md).
The question following the direction study was evaluated in four development comparisons.
The learned local operator and the matched fixed formula missed the same one of 1,152
carry pairs. The learned operator reduced the primary angular error of the response
by 19.15% on new inputs. Exact effects became very small by depth 32.
[Restricted exact decisions](../fold_lm/v05_benchmarks/carry_reference.py) matched the full
oracle on 5,760 questions. This opt-in interface does not return absolute log masses.

In the existing teacher-routed condition task, the FOLD model trained on three operations
got 194 of 3,072 full trajectories right at length 64. Keeping state unchanged on HOLD and
discarding old state on a full UPDATE raised this to 3,072 with frozen weights.
Dense and Shared reached the same ceiling. The follow-up removed the distractor hint
and excluded the union of all short training and validation splits. On 384 common streams,
the original FOLD model got all eight starts right throughout on 13 streams, both changes
together succeeded on all 384. All three original cores succeeded on all 29,288 remaining
short inputs. The study does not establish automatic routing or a FOLD-specific advantage.

The follow-up above compared a reset, a specified-slot update, Dense, Shared and the direct
rule on two values with operations that depend on the previous state. Keep all accepted evidence,
default cores, native runtime and Gate state unchanged. No ACTIVE or C372 registration.

## V5-B direction selection and integration after C371

[Results, interpretation and reproduction](decision-direction-after-c371.md).
The open question from the prior learned replay study has been evaluated.
[Split routing](split-replay-protocol.md) preserved the nine top-state misses on 442,368 new DEV
queries but increased bit disagreements from 31 to 159. Restarting from the last step with
escalation cut extra stages by 40.79% but introduced seven new misses. Close both variants.

[Backward evaluation](backward-decision-protocol.md) produced all four decisions of the
full reference on 8,640 queries. The matched forward and backward implementations used
64,800 and 15,269 stages. Elapsed time decreased by 61.26% in this mix.
[Paired initial-input stress](prefix-probe-protocol.md) added 5,760 queries. The backward path
never stopped early on the 967 pairs whose answers changed, and cost 17.12% more than
forward when the first input was carried through all stages. Learned and fixed direction
choices coincided on every query. Retain the fixed option, with full forward as default.

[PositiveDecisionReference](../fold_lm/v05_benchmarks/positive_decision_reference.py)
is integrated at `4700975c35fd62656e29c08bbef5bdb464e37e9e` for decision-only comparisons on
materialized inputs. All 14,400 decision sets were checked through the API. Full distribution
and trajectory consumers retain their old reference. The follow-up above investigated
learned local operations on inputs that require retaining earlier information without an
obvious exterior cue. Keep the exact decision references as controls. No C372 registration,
native run or Gate change. The new comparisons are developer evidence only.

## Earlier C372 candidate — development evaluation complete, no registration

[Learned replay results](replay-value-development-after-c371.md) ·
[study protocol](replay-value-development-protocol.md).
Primary source `d0c425c990f055f3c2fcc00a272509d6df26687f`,
post hoc diagnostics `921a8539117d5108f53f2e5b509aeab9a2ab748b` and
`c01d0cd673ab21861c9bc2681afd46f4e79c9f17`. The single-query comparison
is complete. Across 442,368 fresh DEV examples, predicted avoided loss reduced
mean decision loss by 52.58% relative to C371 dual and 83.13% relative to the
calibrated margin control. Bit disagreements fell from 41 to 16 versus dual,
but top-state disagreements rose from 5 to 9. Replays fell from 33,374 to
25,132 (24.70% versus the 25% target). End-to-end elapsed ratios versus dual
were 1.0407 on the primary sample and 1.0128 for a faster selector on separate
timing rows. Neither established a speed advantage. Close this implementation.
Keep the ranking comparison as a control. The follow-up study above evaluated separate
protection for the top state and a cheaper bit decision on fresh inputs.
No new registration, native run, TEST or Gate change.

### Earlier decision study

[Decision study and next question](formation-decision-after-c371.md) ·
[development protocol](formation-decision-protocol.md). Independent remote source review
covered `f7f9bf6c3f75ddf09466cfe3bd3d5fa56a5bb17c` and the post hoc diagnostic
`b14d33605e55dcef7937d21f0bc9e3e627953914`.
Under the same SELECT occurrence cap, downstream loss did not beat both trajectory
selection and a fixed fit in any of three seeds on the primary DEV population.
Close the five-term search. On 98,304 nested queries, C371 dual changed decisions
on 676 of its 7,384 replay triggers and missed five bit decisions.
Its original accepted evidence is unchanged.

This study motivated the completed single-query comparison above against
dual and a calibrated margin rule under the same calibration budget.

## Development after C371

[Five-term study](formation-development-after-c371.md) · [development protocol](formation-development-protocol.md).
Source `96d6593301ad1f96be8a95ca5d3c9fb44850c531`, post hoc attribution
`83f3d16e14d021ec2e735577c329dcec7259ec8e`. Both retrieved for independent review.
On 864 development tasks with a topology omitted from TRAIN, the selected correction
reduced trajectory error by 65.48% relative to product. It beat a fixed five-term
fit in only one of three seeds and took longer than cutset in all three.
Both learned approaches introduced the same four new decision errors across
all 3,888 DEV tasks. Close this search. Retain the controls. The follow-up decision study above tested the proposed change of selection objective. No native run requested, no new formal TEST, no Gate change.

## Formal state

**C371 ACCEPTED VALID DIAGNOSTIC COMPLETE (MARGINAL REPLAY).**
c371_execution_revision = C371-R0
c371_preflight_revision = C371-P0
c371_runtime_qualification_id = C371-BIT-RUNTIME-1
c371_runtime_scope = THIS_ATTEMPT
c371_runtime_acceptance = ACCEPTED_FOR_C371_P0_ONLY
c371_runtime_reusable_certificate = FALSE
c371_post_authoring_review = PASS
c371_reviewed_source_head = 68645ce06bc8529b8152a2139aa304158c3047a2
c371_reviewed_source_tree = 9344e4e724033684897f91082eb836ac7d51a205
c371_execution_head = 12ffbb739c13c98ad1c7e1a64c2fd565d97546a4
c371_result_publication = 243f7dbd65cc7c9d366637474b62b035fab89eca
c371_result_acceptance = ACCEPTED

[Evidence and series review](experiment-ledger-addendum-c371-acceptance.md).
In the 4,752 primary cases the 154 additional reruns corrected all
20 residual bit disagreements. All three seeds reduced both bit loss
and disagreements. Nine of 11 pairs combined improvement and stable
cost advantage under reuse in the same population. Joint decisions
already agreed. Maximum marginal error was unchanged. Retain the
fixed references and close this hand-written replay comparison.
The subsequent TRAIN/DEV study is recorded above. No Gate or adoption change.
[Prior handoff](handoff-history/c371-before-acceptance.md).

**C370 ACCEPTED VALID DIAGNOSTIC COMPLETE (SELECTIVE REPLAY).**
c370_execution_revision = C370-R0
c370_preflight_revision = C370-P0
c370_runtime_qualification_id = C370-ROUTE-RUNTIME-1
c370_runtime_scope = THIS_ATTEMPT
c370_runtime_acceptance = ACCEPTED_FOR_C370_P0_ONLY
c370_runtime_reusable_certificate = FALSE
c370_post_authoring_review = PASS
c370_reviewed_source_head = 5a1d0bbf5680145c4739ed309a26f60fc6337f10
c370_reviewed_source_tree = 094f9b4a60df4dedaa1ef2c728c59a3c10490724
c370_execution_head = 1cc4601776815ed12bb663b25bb485f34e1e81a4
c370_result_publication = d7d300e95156e84f11f6eae0025dac28b675fee8
c370_result_acceptance = ACCEPTED

[Evidence review and tables](experiment-ledger-addendum-c370-acceptance.md).
On the 4,752 primary cases, 213 exact reruns corrected all 12 joint
disagreements but only two of the 26 cases with a bit disagreement.
All 12 pairs were cheaper than the fastest exact method under repeated
use. Five of the ten fixed pairs had both lower disagreement and loss
and a stable cost advantage. The other five started at zero joint loss.
C370 is closed. Assess individual marginal uncertainty and the extra
cost of acting on it. No adoption, learning or Gate change.
[Prior handoff](handoff-history/c370-before-acceptance.md).

**C369 ACCEPTED VALID DIAGNOSTIC COMPLETE (CHOICE FIDELITY).**
c369_execution_revision = C369-R0
c369_preflight_revision = C369-P0
c369_runtime_qualification_id = C369-CHOICE-RUNTIME-1
c369_runtime_scope = THIS_ATTEMPT
c369_runtime_acceptance = ACCEPTED_FOR_C369_P0_ONLY
c369_runtime_reusable_certificate = FALSE
c369_post_authoring_review = PASS
c369_reviewed_source_head = cb5bff26f51fdaa4525b203c5a5f682a72177ba7
c369_reviewed_source_tree = f56e2b5caf56a2d7c39c2a3bbc5b5706ab456648
c369_execution_head = cd7f5616a148a3241a45e16d6e80359d5c18151a
c369_result_publication = 0658942d1979499153d90d49d7d64f557c6755d0
c369_result_acceptance = ACCEPTED

[Evidence review and paired tables](experiment-ledger-addendum-c369-acceptance.md).
All 169 tests and the saved replay completed. In the 4,752 primary
cases, product disagreed with the exact MAP 5 times versus 56 for
isolated. Both disagreements and aggregate regret fell in every seed.
All five fell within the 210 product flags. The flag does not protect
individual bit decisions. Ten cost-stable conditions overlap C368.
C369 is closed. Measure the actual cost and residual errors of selective
full recomputation next. No training, adoption or Gate change.
[Prior handoff](handoff-history/c369-before-acceptance.md).

**C368 ACCEPTED VALID DIAGNOSTIC COMPLETE (PRODUCT COST).**
c368_execution_revision = C368-R0
c368_preflight_revision = C368-P0
c368_runtime_qualification_id = C368-PRODUCT-RUNTIME-1
c368_runtime_scope = THIS_ATTEMPT
c368_runtime_acceptance = ACCEPTED_FOR_C368_P0_ONLY
c368_runtime_reusable_certificate = FALSE
c368_post_authoring_review = PASS
c368_reviewed_source_head = 3759b22928c4f1ad52e095d65d528dae9a66f352
c368_reviewed_source_tree = a65fe93c5f9616df39bc062ffd69dae944db1d84
c368_execution_head = 20b8649eccf4e2011917e57b91ba713e09d2a003
c368_result_publication = 13d76722889631eec66934b991bc0480a524d31c
c368_result_acceptance = ACCEPTED

[Evidence review and complete paired tables](experiment-ledger-addendum-c368-acceptance.md).
All 160 tests, the measurement and the saved replay completed.
Product agreed with fixed to within 2.85e-14. At 64 and 1,024 uses per
plan, 11 of 12 conditions were cheaper than both fixed and the fastest
exact method for all seeds and all matched single-pass omissions.
Keep n=16 ring_chord outside that set. No training, adoption or Gate change.
C368 is closed. Next measure decision changes and their loss on fresh data.
[Previous handoff](handoff-history/c368-before-acceptance.md).

**C367 ACCEPTED VALID DIAGNOSTIC COMPLETE (SCALE AND TOPOLOGY COST).**
c367_execution_revision = C367-R0
c367_preflight_revision = C367-P0
c367_runtime_qualification_id = C367-SCALE-RUNTIME-1
c367_runtime_scope = THIS_ATTEMPT
c367_runtime_acceptance = ACCEPTED_FOR_C367_P0_ONLY
c367_runtime_reusable_certificate = FALSE
c367_post_authoring_review = PASS
c367_reviewed_source_head = 79d291a8d17ab8455d8fd7de0c3fe9160edd9a19
c367_reviewed_source_tree = 0fd7f3200dc2187b1f6084546182a5bdc86b6f45
c367_execution_head = 7eabf29a70d921140bfbee1067850de5294dabf5
c367_result_publication = b35ede747f2908ee75b9d3b99df9a3c67cc78f5a
c367_result_acceptance = ACCEPTED

[Evidence review and all paired cost and quality tables](experiment-ledger-addendum-c367-acceptance.md).
Native execution, all 147 tests and the saved-output verification completed.
With 64 or 1,024 tasks per plan the isolated estimate cost less than the
fastest exact method for every seed at n=8, 12, 16 and 24 on all three graphs.
The fixed correction improved all six error summaries in every cell, but
never had a consistent cost advantage over exact computation. This closes
C367. No adoption, learned mechanism or Gate change. Investigate one
equivalent positive-product evaluation with fresh paired data.
[Previous handoff](handoff-history/c367-before-acceptance.md).

**C358 ACCEPTED VALID NEGATIVE (GROUPED COMMAND CORE ABLATION).** Native execution valid; all six fixed conditions FAIL.
c358_post_authoring_review = PASS
c358_reviewed_source_head = a0f60832357f18a1eb2e4f12808110e07470a894
c358_result_acceptance = ACCEPTED
C358 comparison closed.
**C359 ACCEPTED PASS (CAUSAL BYTE LEARNING BASELINE).** Native execution valid; all three fixed conditions PASS.
c359_post_authoring_review = PASS
c359_reviewed_source_head = 9460e74c85dd53bc699f593cd509b3fda883650f
c359_result_acceptance = ACCEPTED
C359 comparison closed.
**C360 ACCEPTED VALID NEGATIVE (CAUSAL BYTE FIXED-CORE COMPARISON).** Native execution valid; three of four joint conditions pass; scientific gate FAIL.
c360_post_authoring_review = PASS
c360_reviewed_source_head = 60687c73124954fc52642736ddef195ff8db39f5
c360_result_acceptance = ACCEPTED
C360 fixed comparison closed.
**C361 R0 INVALID EXECUTION (GPU PRECISION ACCESSOR).** Scientific result NOT JUDGED.
c361_r0_reviewed_source_head = eb4c961bc790d8baf28ee53441f4b33c9412c8bc
c361_r0_execution_head = 2da8e70326fab601067cd9a29102fe0db383b13b
c361_r0_invalid_publication = c5b8f9ea0fa8ec009f01af8591be73f56c5a71db
**C361 R1 INVALID EXECUTION (CPU METADATA INITIALIZED CUDA).** Scientific result NOT JUDGED.
c361_r1_reviewed_source_head = 11e923f6da2e38322abac7b74004d1c5867ae666
c361_r1_execution_head = bcd9dfb94758a8e244bdb08db24f6ac28166733e
c361_r1_invalid_publication = 3d6e0758b52e2c90dcaa16ffd04367ce0615dca4
**C361 ACCEPTED PASS (FROZEN NUMERICAL COMPATIBILITY).** Native R2 execution valid; all 81 fixed comparisons PASS.
c361_execution_revision = C361-R2
c361_post_authoring_review = PASS
c361_reviewed_source_head = f2cdc5caf836b65aba784d7fcd9ad93da1af82ba
c361_reviewed_source_tree = da49ed9d092f05a47b25228207446d235779c522
c361_execution_head = 10e520f75809e8247fe29eeaf43a483dfae1fbff
c361_result_publication = 5dc408b1a61682cb31d4c6577502dc4d4b54e6ba
c361_result_acceptance = ACCEPTED
C361 frozen precision/runtime comparison closed. R0 and R1 remain historical
invalid attempts; the unchanged scientific specification was judged in R2.
active_experiment = NONE
reference_integration = C361_FROZEN_INFERENCE
c362_learned_byte_reference = INTEGRATED_OPT_IN
c362_reference_post_authoring_review = PASS
c362_reference_reviewed_source_head = 6a15fc9f3014c4957fc941b0a9f2ba97bc8c39cf
c362_reference_reviewed_source_tree = e6a73c387ba04a88ca8913a112c9591052979b2a
C361, C362 and C363 are closed within their accepted scopes. Preserve every
accepted/invalid native attempt and source. C364 preparation is a new bounded
numerical-consolidation question, separate from prior acceptance. Gate F remains NOT PASSED.

**C362 ACCEPTED PASS (SHARED BASIS BYTE LEARNING PILOT).**
c362_execution_revision = C362-R0
c362_post_authoring_review = PASS
c362_reviewed_source_head = 46afb3d9958dbf41299978845b19293867b081ca
c362_reviewed_source_tree = a2f4626563ca1b81a08a1b4a3df3d380d4dd74c1
c362_execution_head = 084e25ccf46c39ec4bec99316f7d835a34e78e52
c362_result_publication = 1a3427aa60d3db633cc3fbeff96db53a76200374
c362_result_acceptance = ACCEPTED
C362 native execution is valid and all three registered conditions pass.
The bounded TRAIN/known-DEV comparison is closed; no retry or changed recipe.
C351 stays deferred. No old C360/C361 command is to be repeated.

**C363 ACCEPTED PASS (FROZEN SHARED BASIS TEST, POOLED MARGIN).**
c363_execution_revision = C363-R0
c363_post_authoring_review = PASS
c363_reviewed_source_head = 08073228a4016c37cae93967a2bba1a632718945
c363_reviewed_source_tree = f73c8408e379ead10c9c1989dd157ca96ae8eede
c363_execution_head = 4ed42fe142c8d253b6d89722235f7039643afa76
c363_result_publication = 34ceefc296f53eb0eda1eeb58f4ebd024303564f
c363_result_acceptance = ACCEPTED
Native execution is valid; independent public-evidence audits pass. The sole
pooled1% byte-loss gate passes. Seed362003 individually exceeds1%; all three
seeds have higher Shared loss. C362–C363 fixed comparison closed.

**C364 R0 INVALID EXECUTION (RUNTIME FINGERPRINT MISMATCH).** Scientific result NOT JUDGED.
c364_r0_post_authoring_review = PASS
c364_r0_reviewed_source_head = b1776420fcd7eee6919054b9ee93af2e108d6071
c364_r0_reviewed_source_tree = d42a5254d1beca0ea176335818707470a4a9f00d
c364_r0_result_acceptance = NOT_JUDGED
c364_r0_execution_head = 71ef4589757814b3bd99d5a7e6568faf05751459
c364_r0_invalid_publication = 9d30523bd4a961d75aef0cf00d81e81a0f70af57
**C364 DIAGNOSTIC ACCEPTED (COMPLETE POWERSHELL RUNTIME DIFFERENCE).**
c364_runtime_diagnostic_review = PASS
c364_runtime_diagnostic_reviewed_source_head = 28287edd94c42812be78c52453bb15b359a21d35
c364_runtime_diagnostic_reviewed_source_tree = 54b77884503affeb40d3443d1b505783d60cf8c6
c364_diagnostic_execution_head = d90e1d9f3a79ad4843599657379c8016a3fcd68d
c364_diagnostic_publication = c15ca88daf3d662be025a751aaa4864759f02cd9
c364_diagnostic_result_acceptance = ACCEPTED
**C364 R1 INVALID EXECUTION (POWERSHELL STDERR DECODE).** Scientific result NOT JUDGED.
c364_r1_post_authoring_review = PASS
c364_r1_reviewed_source_head = a9d6a168f3ac0ac0354b6def1228d2d923104161
c364_r1_reviewed_source_tree = f877aa96afaddfbee4e8e6b6f5495bc279c044d4
c364_r1_result_acceptance = NOT_JUDGED
c364_r1_execution_head = 728a13346ae946817229aaf61c663ecd82cb2491
c364_r1_invalid_publication = 259e69420da68dea0be24c04aa2ea10f2e0165fa
c364_r1_failure_review = PASS
**C364 R2 INVALID EXECUTION (TWO WINDOWS FIXTURE ASSERTIONS).** Scientific result NOT JUDGED.
c364_r2_post_authoring_review = PASS
c364_r2_reviewed_source_head = bb481a29effff852188765e8d7145fd59029e39c
c364_r2_reviewed_source_tree = d1e5b1dcf75c79afc9722325684cb57f9e773ea5
c364_r2_result_acceptance = NOT_JUDGED
c364_r2_execution_head = 3f3ffd41b71e7a6d28870e5c41536abba107643f
c364_r2_invalid_publication = 2b2d335761d9d6f8f24f3abc9819cf88b82937f4
c364_r2_failure_review = PASS
**C364 ACCEPTED VALID NEGATIVE (LEARNED LOCAL-OPERATOR CONSOLIDATION).**
c364_execution_revision = C364-R3
c364_scientific_revision = C364-R0
c364_result_acceptance = ACCEPTED
c364_r3_post_authoring_review = PASS
c364_r3_reviewed_source_head = 4ed8f1b826adf33d0ad4dd9fec94a3604b829f3a
c364_r3_reviewed_source_tree = a6b74bd1170956a7bd111832d93f7cacb5efe3bc
c364_r3_execution_head = ce5806396a09f24c5058df5ecd0adf84d56d6c11
c364_r3_result_publication = 4e45e5a4ce496c696f4af3fa9b6af8d5762c20db
c364_r3_result_acceptance = ACCEPTED
c364_runtime_q2_scope = THIS_ATTEMPT
c364_runtime_q2_acceptance = ACCEPTED_FOR_C364_R3_ONLY
c364_runtime_q2_reusable_certificate = FALSE
All233 selected tests/17modules, full24576updates/41496forwards and a fresh
zero-neural saved verifier completed. Native execution is valid; dedicated
quality and cost conditions fail. The two R3 replacements are exactly bound.
All21worker proofs and candidate hashes were independently reconstructed.
C364's fixed comparison is closed; exact computation remains the reference.
R0/R1/R2 failures and every original native record remain unchanged.
[Acceptance and deciding metrics](experiment-ledger-addendum-c364-acceptance.md).

**C365 ACCEPTED VALID DIAGNOSTIC COMPLETE (SAVED OPERATOR ERROR DIAGNOSIS).**
c365_execution_revision = C365-R0
c365_post_authoring_review = PASS
c365_reviewed_source_head = 805fc3503b0970a2fc5309bd07af0d5ff0078b35
c365_reviewed_source_tree = e6f4e899c9fb45e89e33eb69e661cd839d019daf
c365_execution_head = 4813191e0c942e10abadc0140666163b5face9a7
c365_result_publication = 55c1d9d9d170137865231c2ff528dab14e6cb9b1
c365_result_acceptance = ACCEPTED
c365_runtime_scope = THIS_ATTEMPT
c365_runtime_qualification_id = C365-DIAGNOSTIC-RUNTIME-1
c365_runtime_acceptance = ACCEPTED_FOR_C365_ONLY
c365_runtime_reusable_certificate = FALSE
All 147 selected tests/10 modules and all 3840 saved trajectories completed.
Producer and fresh saved verifier each observe 8448 conditional calls/65280
queries and zero neural work. All 14 worker proofs were independently rebuilt.
No mask passes all strata. Unary-only repair passes marginal gates in all
30 strata per arm, while residual inherited error leaves logZ conditions unmet;
its energy is predominantly scalar.
C365 closes with a diagnostic COMPLETE; it does not change C364's negative.
[Acceptance and deciding metrics](experiment-ledger-addendum-c365-acceptance.md).

**C366 ACCEPTED PASS (STRUCTURED POSITIVE TRANSFER).**
c366_execution_revision = C366-R0
c366_preflight_revision = C366-P2
c366_initial_preflight_head = 5e81b2d45f36095433f1120fd7cf5302aca0baad
c366_initial_preflight = SKIPPED_BEFORE_RESERVATION
c366_p1_head = cdea317ddffe479aec53a218d5cc0b6d4db18548
c366_p1_preflight = PATH_ONLY_SKIPPED_BEFORE_RESERVATION
c366_post_authoring_review = PASS
c366_reviewed_source_head = 39edccd8377dcc7d176838d91f23c7e34f13e59f
c366_reviewed_source_tree = 4068ce6867537ae5e0efe11d618ffb89fa686369
c366_execution_head = 5d7d85b707dfd60be5b46aba5e09f6ad59e17d29
c366_result_publication = fa17a71b2dbae9202375c48e043cd3f46c6649fe
c366_result_acceptance = ACCEPTED
c366_runtime_scope = THIS_ATTEMPT
c366_runtime_qualification_id = C366-OPERATOR-RUNTIME-2
c366_runtime_acceptance = ACCEPTED_FOR_C366_P2_ONLY
c366_runtime_reusable_certificate = FALSE
c366_selected_comparator = cluster1
c366_acceptance_commit = 5fc6bb196976a45148fbb779d2c314c6c75a7250
c366_reference_integration = INTEGRATED_OPT_IN
c366_reference_post_authoring_review = PASS
c366_reference_reviewed_source_head = a3c50b84a0d9a2c7be492c50b82bd0a7a29d23b9
c366_reference_reviewed_source_tree = 89ad9dbb3cb0209335099bc24893c3fc63e9c071
Native execution is valid. Both fixed candidates pass 30/30 numerical
strata and 3/3 cost seeds. The preregistered priority selects cluster1 for
ring_chords. Keep the two control motifs exact. No training, self-formation
or production adoption was tested. C366 is closed. Preserve both preflight
stops. [Acceptance and deciding metrics](experiment-ledger-addendum-c366-acceptance.md).

Gate A/B PASSED; Gate C/D PASSED in measured scope; Gate E PASSED; **Gate F NOT PASSED**.
**C353 ACCEPTED PASS (BOUNDED SESSION PERSISTENCE FIDELITY).** Native execution valid.
**C352 ACCEPTED PASS (BOUNDED FROZEN TEXT-TO-MEMORY PILOT).** Native execution valid.
**C350 ACCEPTED VALID NEGATIVE.** Candidate gate false; eligible seeds 3/5.
**C351 DEFERRED UNEXECUTED / NOT JUDGED.** No scientific result or invalid attempt is implied.
C349 remains ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY); C348 remains ACCEPTED VALID NEGATIVE.
C347/C345 diagnostic acceptances and C346/C344 valid negatives remain fixed.

**C354 ACCEPTED VALID NEGATIVE (BOUNDED FLAT COMMAND-KIND SELECTOR).** Native execution valid; fixed scientific gate FAIL.
c354_post_authoring_review = PASS
c354_reviewed_source_head = a4156bad81e9a1aa1c4bbaccad4130e671694f68
c354_result_acceptance = ACCEPTED
**C355 ACCEPTED VALID NEGATIVE (FACTORED COMMAND SELECTION).** Native execution valid.
c355_post_authoring_review = PASS
c355_reviewed_source_head = 013773e520d108b0dfd663424c18d5876068fe7b
c355_result_acceptance = ACCEPTED
**C356 ACCEPTED VALID NEGATIVE (COMMAND FRAME TRANSFER).** Native execution valid.
c356_post_authoring_review = PASS
c356_reviewed_source_head = e25c9e10a4d9d91a80799ea129a012e0d737d203
c356_result_acceptance = ACCEPTED
**C357-R0 INVALID EXECUTION (HISTORICAL ATTEMPT; R1 NOW ACCEPTED).**
c357_r0_reviewed_source_head = 0d2cd2755eea7067a0fbda72e2fd0aea43c5442a
c357_r0_execution_head = b6a7ff21b1857d6c857a7fe1e1607b68208411bf
c357_r0_invalid_publication = 33211d3f6f9a56bdd8d0a79b174e06e121ee7bcb
**C357 ACCEPTED VALID NEGATIVE (COMPLEMENTARY COMMAND COVERAGE).** Native execution valid.
c357_post_authoring_review = PASS
c357_reviewed_source_head = 1009778579a543f0fd1045c207371bda9d26c72b
c357_result_acceptance = ACCEPTED
No authorization for automatic memory updates.
Retain the C352/C353 typed reference. Keep all earlier evidence and do not
repeat C356, earlier accepted science, qualification or deferred C351.

## Latest development work — V5-B scale and state contrasts

[Windows review, numerical results and decision](topology-windows-and-split-scale.md).
The received Windows development summary agrees with local regeneration
of all 864 error statistics for the first topology grid to within 6.76e-15.
Compiled exact took 231.02 microseconds per task versus 406.85 for the
learned correction. The learned correction reduced mean absolute logZ error
by 30.30% and increased mean marginal error by 17.32% versus fixed unit gains.
The Windows summary covers the first grid only.

[New split-scale design](split-scale-design.md). On a new Linux development
grid of 20 graphs and 360 shared inputs, the zero-field fixed correction
had the lowest mean logZ error among approximations in all four groups.
Fitting centered changes alone reduced mean marginal error by 13.01% versus
unit. Compiled exact was faster. In a post-hoc diagnostic the same gains
worsened marginal errors on both older square groups by 3.23% and 3.25%.
The change in cycle length is confounded with branch shape. Both grids
are exposed. Keep the exact reference and close this two-gain search.

Independent remote review passed on the comparison at
`ec48a4d02de47d26e2018de09d439a151a9aa4d8`,
tree `c3e5cb2966a2e7bd77e18a680c0542412465036a`, and on the diagnostic at
`122211d6ff1d4c8358ee57bdb945c9c2a9b78d47`,
tree `d04d919064438639905f566994c56e0ca2de6ff4`.
The 104 related tests passed on Linux LF and CRLF checkouts. Non-time
outputs matched exactly. These checks grant no Windows qualification.

The C367 diagnostic above measures cost and numerical error by hidden
size, topology and plan reuse with matched exact controls. It uses fixed
methods, with zero fitting work. Keep the earlier grids out of this run.

## Previous development work — V5-B transfer across topologies

[Development report, limitations and next decision](topology-transfer-development.md).
After C366, a generator separates new coefficients, new attachment wiring,
a different hidden core and both structural changes. Five matched quartets
use 20 different graphs. All new graphs and the three historical motifs
are distinct even with exchangeable ports. Only five training layouts
supply 320 teacher kernels. The 1440 tasks share 360 numeric input sets.
All of these invented cases and layouts are now exposed.

Two independent reviews passed on remote source
`6a7944670926eab20c4c508bc52fc6f69af1b0aa`,
tree `c29a26b1438bedcc69d051c73f0d18cd94260adf`.
Separately fitting adjacent and cycle gains reduced mean absolute logZ
error versus their fixed unit values in every group while increasing mean
marginal error in every group. The learned variant also took longer on
average than compiled exact on this Linux development host.

The subsequent common-shift diagnostic passed independent remote review
at `8522f3d6655edada30b9a267a2726c66767a370e`,
tree `98ec4e885f58fb9f2e550c29771053e5acef1f39`.
On the same observed data it preserved fixed marginals within 1.50e-15
and reduced average logZ error by 35.22%. Errors grew for 459 of 1440
tasks. The maximum grew in the joint-shift group. There is no timing
claim for this post-hoc diagnostic. All 24 new and 59 related tests
passed on Linux LF and CRLF checkouts. Pyflakes was clean for all nine
new Python files. These are development checks only.

The follow-up separating common scale and relative state weights is
recorded above. Do not tune a formal threshold on the exposed grid.
This historical development grid needs no rerun. No native qualification,
learned structure claim or Gate change follows from it.

## Completed integration — V5-B positive transfer reference

[C366 acceptance](experiment-ledger-addendum-c366-acceptance.md) closes
the [fixed comparison](c366-positive-transfer-preregistration.md). The
154 ordered tests passed in ten modules. All 14 worker records and the
fresh saved verification agree. The preregistered mixed-task cost ratio
for cluster1 was 0.739608 / 0.816291 / 0.820844. This result compares
against the measured min-fill implementation only. Keep the original
[execution contract](c366-execution-registration.md), both skipped
preflights and the [attempt-specific P2 record](c366-runtime-boundary.md).

[Reference API, development measurements and decision](positive-transfer-reference-after-c366.md).
The [additive source](https://github.com/akakishi04/fold/commit/a3c50b84a0d9a2c7be492c50b82bd0a7a29d23b9)
keeps min-fill exact by default. Explicitly request cluster1 on ring_chords
or a compiled exact implementation on all three motifs. Every call rebuilds
its numeric kernel where applicable. Unknown routes and invalid inputs fail.
There is no response cache. No accepted source or result was changed.

Two independent post-authoring reviews of the remote source passed.
The 11 new tests plus 48 existing C364 and C366 graph, data, operator
and science tests passed on Linux on both LF and CRLF checkouts. Pyflakes
reported no findings for the four new files. All 5952 kernel entries in
the direct enumeration fixtures agreed within 1e-12. A separate reviewer
checked all six port orders at all three depths using independent extended
precision summation. The v7 dispatcher skipped with zero active matches,
no experiment and no publication. These checks grant no native qualification.

On 432 invented cases on a shared Linux host, the warm mixed-task means
across five processes were 195.92 microseconds fully compiled exact and
211.31 with cluster1 on the ring. Only the ring route changed. Process times
vary widely and min-fill plans share a cache. These exploratory means
exclude setup. No new scientific verdict was issued. Retain the faster
exact comparator for future design checks.

[Handoff immediately before acceptance](handoff-history/c366-before-acceptance.md).

## Preserved C364 runtime-difference diagnostic preparation

[Failure audit and diagnostic contract](experiment-ledger-addendum-c364-execution-recovery.md).
The log is intact: native9352bytes/SHA256
9a04b9c69d45649001d1125f98493d48f93ad78407a5e5599320ffab192ab013,
with matching CRLF reconstruction from the published Git bytes. Native lock
probe passed; the full Q1 runtime comparison raised `qualified runtime changed`.
There are no context/phase/worker/scientific-summary records, and source order
places the failure before all74 current tests and all model work.

Reservation checks identity, while the failing later check includes installed
files, roots, executable versions and full metadata. The console omits the
observed fingerprint, so the changed component remains unknown. No evidence
supports blaming a specific package, tool update, dtype or thread change yet.

The additive diagnostic uses unchanged identity/inventory collectors separately,
records complete difference counts and bounded useful details, retains full
observed data locally and publishes labeled diagnostic console via the existing
C364 publisher. It does not filter Q1, replace the certificate, modify installed
runtime files, run historical/current tests or execute the scientific writer.
Collector errors cannot become a match. A match does not qualify or start science.

Dedicated operational entry: `tools/invoke_c364_runtime_diagnostic.ps1`, exact
reviewed invocation HEAD required. It uses the same native interpreter and a
new exclusive `runs/c364-runtime-diagnostic-<UUID>` folder. Source anchor is the
failed publication9d30523bd4a961d75aef0cf00d81e81a0f70af57; every old noncontrol
blob remains unchanged. Independent exact-remote review PASS covers source
28287edd94c42812be78c52453bb15b359a21d35/tree54b77884503affeb40d3443d1b505783d60cf8c6:
all2337 prior noncontrol paths preserved, exactly5 additive paths, byte-exact
handoff archive,16/16 focused author fixtures, both new Python modules compile
and pyflakes0, launcher/publisher PowerShell AST PASS, clean diff. This
enablement changes only README and this handoff; the reviewed diagnostic source
is unchanged. No native runtime collection, qualification or science was run by
the author/reviewer. The next native invocation is diagnostic-only.

The previous handoff is archived at
`handoff-history/c364-before-runtime-diagnostic.md`,63096bytes,
SHA256239a4a550218c8fcd8ce8d9e58fd795c3deb04c00080fdea4e96ab533e4d0c96.
The first failed scientific publication remains at9d30523 even when diagnostic
console later becomes C364 latest.log/latest.json. Publication is not scientific
acceptance. After the user's diagnostic completion, retrieve and audit its
published differences and prepare the smallest same-C runtime recovery.
Do not repeat R0, advance to a new C, or change the fixed scientific conditions.

## Preserved C364 scientific preparation — local-operator consolidation

Stage **V5-B-NEXT-PRINCIPLE-CONSOLIDATION-PILOT**, revision **C364-R0**.
[Scientific preregistration](c364-local-operator-preregistration.md),
[execution registration](c364-execution-registration.md),
[author feasibility and full exposure record](c364-author-feasibility.md).

One question: can a dedicated learned local elimination transfer into unseen
surrounding factors/self-fed chains and repay its registered acquisition cost
against optimized exact elimination and an equal-capacity recurrent learner?
Both learned arms have10423 active parameters, six hidden stages, SiLU residual
updates, three seeds and4096 Adam updates per seed/arm. All12 fresh fitted/replay
owners use CPUfloat64/two threads. Native work:24576updates,16920evaluation
forwards,41496total neural forwards;28800 complete task records. The candidate
is tested at depths1/2/4 and three unseen exterior factor types. No learned
structure formation, tokenizer update, online TEST learning or Gate F claim.

All74 author fixture checks pass (12/11/12/9/12/18). Full writer fixtures
actually fit, compare interleaved complete tasks, restore, serialize and verify
saved outputs. Their two-update FAIL is a valid invented negative, not native
science. Author feasibility tried three finite recipes only on separately
generated TRAIN/DEV. SiLU learns below the mean baseline; dedicated remains
less accurate than tied on that one seed, and both miss strict local-error
gates. Keep those limits fixed and expose failures in the formal comparison.

Initial review found and repaired an artifact-manifest descriptor mismatch and
blockwise timing-order bias. Comparison now interleaves the same task across
A/B/C after all fitting, rotating order. Complete exact output and absolute
scale are kept; approximate outputs self-feed, and scoring oracles run outside
candidate timers. Model-free evidence reconstructs every gate and replay.
Two independent reviews of the repaired published source now PASS. The final
activation changes only README and this mutable handoff; every noncontrol
byte must equal the reviewed source at invocation.

Independent review record, 2026-12-14 Japan time:

- Prepared remote source1ec8344a65780fb2182fdbc5c6c556680ef7b4c7 was independently
  cloned and reviewed. A real cost omission was found: Adam construction was
  outside the fitting interval. Repaired sourceb1776420fcd7eee6919054b9ee93af2e108d6071
  includes that time and clarifies the numeric verifier module versus the
  full runtime/proof-checking process. Both reviewers re-fetched the exact fix.
- Scientific review PASS: all74 actual registered tests pass on final source
  (6.503s); generator embargo observed908 invented calls and zero native calls.
  Separate exhaustive checks of15 one-block cases and full19-variable two-block
  joints on all3motifs agree within the registered numeric tolerances. The new
  timing assertion fails when old timer placement is reintroduced in memory.
- Execution review PASS: full74 tests passed before the four-file repair and
  affected science/execution27 tests pass on the final source. Constructor,
  Adam, positional gradient guards, API restoration, fresh verifier, complete
  valid-FAIL publication, proof/context/PID/log binding and final held rereads
  were inspected. All3 PowerShell entry/publisher AST parses pass.
- Both reviews check all13 new Python files with compilation and pyflakes;
  independent free-name audit finds0 unbound globals. Real loader IDs remain
  12/11/12/9/12/18, no exclusions. Registration canonical/raw SHA256 is
  60ac3293500643a08247ea008c8e45fe55138a3163d1220a554a35224c0aef69.
  Q1 additions220, consumer pins223, unchanged Q1 frozen blobs2114, tracked2693.
  Current native Windows/Q1 execution remains unperformed; these are source
  and software reviews, not scientific or new runtime qualification.

Source anchor5be8e3e451fef1af3b19e3334860cf43e460de3e; byte-exact prior handoff
`handoff-history/c363-before-local-operator-consolidation.md`,57880bytes,
SHA25628291626b077ef878124f60bcf05f9eccc29884c56b5909f663bba1221aa6895.
Retain Q1 and every previous attempt. No old corpus or parent weights required.
After completion, retrieve published `docs/experiment-run-logs/c364/latest.*`,
review validity and deciding metrics, then perform the next concrete work.
Integrity failure means same-C repair; a valid negative is not automatically
retried or bypassed by a new C. C351 stays deferred and Gate F NOT PASSED.

## Completed integration — learned byte reference

Stage **V5-F reference infrastructure**. [Reference API contract](c362-c363-learned-byte-reference.md)
and [post-C363 research decision](research-direction-after-c363.md).
The new typed FINAL loader and retained-owner document scorer are integrated
as additive files. Two independent exact-remote source reviews PASS on repaired
source6a15fc9f3014c4957fc941b0a9f2ba97bc8c39cf,
treee6a73c387ba04a88ca8913a112c9591052979b2a. No native learned-model or
registered-corpus evaluation was performed during authoring/review.

`fold_lm.v05_benchmarks.c362_final_reference.load_final_bundle(root)` reads only
accepted C362 models/receipt, authenticates native parent/FINAL pins, and requires
explicit seed/arm selection. `fold_lm.v05.frozen_byte_reference.FrozenByteReference`
restores one unchanged accepted model and reuses it for bounded caller-supplied
UTF-8 text, with source/input hashes, byte/EOS metrics and complete work scopes.
No automatic corpus selection, fitting, default Shared adoption or science gate.

All26 focused invented-fixture checks pass (13 typed+13 runtime), with zero
pyflakes findings in the four new Python files. Review found and repaired a
partial-forward case whose inherited counters stayed0: an incomplete-evaluation
flag now blocks reuse after any started evaluation fails. Both reviewers
re-fetch the repair and verify their independent GRU/core failure cases plus
three focused interruption/input/reuse tests. No unresolved findings remain.

The concrete software deliverable is complete; no additional native action
or software-only handoff is needed. This is software readiness, not a new
scientific PASS or native runtime qualification. At that integration no C364 was registered. Future
formal consumers must pin new dependencies and their own prospective inputs/
conditions; C362/C363/Q1 registries remain unchanged. The next research question
is shared versus independent lowrank residuals at comparable capacity, requiring
its own initial-function/data contract; it is not registered by this integration.

C363 acceptance0fa01052768e3dc5dc14be48a361c799b184120b precedes this integration.
Its handoff is archived at `handoff-history/c363-before-learned-byte-reference.md`,
53155bytes, SHA256f4186440cb398b9d3849203b6c8a1fbc9a182c613f16bb6b2881c53c4c3600dc.
Gate F NOT PASSED; C351 deferred; accepted source and all native evidence retained.

## Latest accepted evidence — C363

Stage **V5-F-FROZEN-SHARED-BASIS-TEST**, revision **C363-R0**.
[Accepted result and audit limits](experiment-ledger-addendum-c363-acceptance.md),
[unchanged preregistration](c363-frozen-shared-basis-test-preregistration.md),
[execution contract](c363-execution-registration.md).

Execution4ed42fe142c8d253b6d89722235f7039643afa76; publication
34ceefc296f53eb0eda1eeb58f4ebd024303564f adds only the two C363 log files.
Native console406299 bytes, SHA256
`bc667dbe5b1436e0a7a81d6782358cd130ced5a27f8baa58d5ebe9eaa0fd36eb`.
Execution summary SHA256
`e873798836268371d1b31f19e18842a09a3ea05d730244553acb391a92e3b3b4`.

All54 current tests (14/10/14/16), all six supervised children and both lease
probes pass. Independent public audits reconstruct the console, six child logs,
proof/candidate/receipt/summaries and all eight science JSONs. All336 article-stage
records reproduce the fixed metrics and resource arithmetic. Verifier21616 and
parent21620 final uncached rereads complete. Native raw logits/weights/runtime
and complete context bytes were not remotely reopened; native numerical proof
and public arithmetic are authenticated within the acceptance record's scope.

Pooled TEST byte NLL is dense1.9401096155863666 versus Shared1.9555376188669515:
ratio1.0079521296923843, or0.795213% higher, within the fixed1% margin. Seed
increases are0.608804%,0.729981%,1.049871%; the third exceeds1% individually.
The prospective gate is pooled, not all-seed. Seed-averaged loss is higher for
Shared on26/28 articles. EOS NLL increases2.13801% as an ungated excerpt-ending
diagnostic. Capacity reduction10.83598% is inherited from C362, not retrained.
All six fresh replays have zero difference/flips and unchanged parent state.

The run restores12 fresh owners from six accepted FINAL states and records
216 forwards/432 core calls, with zero optimizer/backward/update/train/GEMM/GPU/
memory work. Twenty science files total357355888 bytes. Producer through receipt
is36.4098315s; coordinator492.271171s excludes reservation/publication. RSS
snapshot1.021294GiB is process-wide through the work snapshot, not per-arm peak.
No inference-speed advantage or new native API qualification follows.

The28 articles exhaust original TEST ranks[32:60), after C359[0:16) and
C360[16:32). No original TEST article remains unseen for future model selection.
Preserve `runs/c363-frozen-shared-basis-test-51b02a5b1ddb457890704dc7cae25002/`
and its attempt record, all C362 FINAL models/receipt, prior evidence and Q1.

Close C362–C363. The subsequent opt-in typed FINAL loader and reusable document
scorer are now integrated as the completed concrete deliverable described above.
Explicit seed/arm choice keeps dense and Shared available. Author checks and
independent published-source review are complete without a software-only native
round. C364 is separately preregistered above. Gate F NOT PASSED; C351 deferred; no standard
Shared adoption.

C362 acceptance remains source anchor6c308c1a339c86028aec97a2543109b250b02f9d.
The prior handoff archive `handoff-history/c362-before-frozen-test.md` remains
49117bytes, SHA256b3fe89835385614b63e5fbb922e42362c95eaa8e75671aa26c858c45e7c80ef4.
Accepted source/Q1/runtime/parents and the permanent C272 seal are retained.

## Prior accepted evidence — C362

Stage **V5-F-SHARED-BASIS-BYTE-PILOT**, revision **C362-R0**.
[Accepted result and scope](experiment-ledger-addendum-c362-acceptance.md),
[unchanged preregistration](c362-shared-basis-byte-preregistration.md),
[execution contract](c362-execution-registration.md).

Execution084e25ccf46c39ec4bec99316f7d835a34e78e52; publication
1a3427aa60d3db633cc3fbeff96db53a76200374 adds only the two C362 log files.
Native console681901 bytes, SHA256
`f05537d121a7a3ae1a48c79915fcc17f10e9f08ecd7331b943c6f0085f20daeb`.
Execution summary SHA256
`f2ceef9d0f0cbca31c501ddcaeb49d24f19973824b441dd9932b8aebca88380e`.

All56 current tests (24/8/12/12) and all six supervised children pass.
Independent public audits authenticate the original console, six child logs,
candidate/receipt/proofs/summaries,672 article-metric records, fixed gates and
resource arithmetic. Verifier21635/parent21639 final uncached rereads complete.
Historical7010/shared80 are reused evidence, not current test executions.
Raw native files and the complete context object were not remotely reopened;
these bounds are explicit in the acceptance record.

All six owners learn; minimum TRAIN_PROBE improvement3.8970860570 exceeds0.05.
Complete parameters fall108675→96899 (10.83598%). Pooled DEV byte NLL is
dense1.8874906692 versus shared1.8943974642: Shared increases0.3659247%, within
1%. All three seeds show small increases. EOS NLL increases3.2766% as an ungated
excerpt-ending diagnostic. Mean512-update time is52.44685 versus52.63001 seconds,
so no speed gain is established. All24 numeric checks pass; initial/replay drift
is0, GEMM maximum difference8.8818e-15, all argmax flips0.

The run trains six independent owners for3072 updates, restores six fresh FINAL
replay owners and records3492 forwards/6984 core calls. Science takes372.26268s;
coordinator897.53410s excludes reservation/publication. Science57 files total
806836743 bytes; RSSsnapshot1.0112GiB is process-wide through the work snapshot.
No TEST neural evaluation, parent learned owner or memory session is used.

Retain `runs/c362-shared-basis-byte-pilot-28b27c44fccd4fc28ee92c11bc856714/`
and its attempt record, C360/C361 and Q1. Final states are the FINAL rows of
C362 `science/models.json`, not the step256 checkpoint files.

The separately registered C363 comparison has now completed on all28 previously
unscored TEST articles, as recorded above. C362's acceptance and source remain
unchanged. Gate F NOT PASSED; C351 deferred; no production adoption.

## Prior accepted evidence — C361

Stage **V5-F-FROZEN-PRECISION-RUNTIME**, execution revision **C361-R2**,
unchanged scientific specification **C361-R0**.
[Accepted result and numerical/resource tables](experiment-ledger-addendum-c361-acceptance.md),
[fixed preregistration](c361-frozen-precision-runtime-preregistration.md),
[R2 registration](c361-r2-execution-registration.json),
[readiness and acceptance audit](verification-baseline-readiness.md#c361-accepted-consumer--2026-12-12).

Scientific execution HEAD `10e520f75809e8247fe29eeaf43a483dfae1fbff`;
publication `5dc408b1a61682cb31d4c6577502dc4d4b54e6ba` changes only the two C361
log files. Native console: 615476 bytes, SHA256
`7a4526f9c2d022df3356d4ae9783043b8cd17d3cb06c20f92560d97eb6d08f08`.
Execution summary SHA256:
`b7d97f8c2c68af14ae995350752c6bef481dc737908d1c70e4144523fb4dd0b3`.
Native execution is valid; **ACCEPTED PASS for frozen numerical compatibility**.

All 113 current native tests pass in 11 fresh modules, with exact registered,
started and successful IDs and zero bad counters. All 49 supervised children
exit zero: 11 modules, one GPU prerequisite, 36 measurement jobs and one
independent saved verifier. Three native lease probes pass. Final uncached
rereads cover GPU 140, saved verifier 21833 and parent 21838 files.
The 7010 historical / 80 shared Q1 tests remain reused evidence, not newly
executed GPU qualification. The measured native runtime is Windows 11 /
Python 3.13.15 / Torch 2.10.0+cu130 / NumPy 2.3.5, with RTX 4070 Ti SUPER,
CUDA 13.0 / cuDNN 91200 and two CPU intra-op threads.

All 81 fixed numerical comparisons pass. Original CPU64 matches accepted C360
and the new CPU64 adapter exactly. Maximum float32 cross-path logit difference
is 8.475780487060547e-5; byte NLL difference 1.3013089805724576e-7 and EOS NLL
difference 3.727973222567016e-6. All argmax flips and all same-backend replay
drifts are zero. The fixed tolerance gates are unchanged. All 36 CPU64
cold/replay outputs match their corresponding nine accepted parent hashes.

The same nine FINAL owners use the same exposed 16 TEST documents: 8192 byte
and 16 EOS targets, 80 windows, ten batches per pass. There are 324 full passes,
3240 forwards, 2160 core calls and zero training updates. Science outputs total
918601299 bytes. The saved verifier does no model construction or forward.
This is a fixed-state runtime comparison, not new unseen language-quality data.

GPU32's paired warm speedup over CPU32 has arm medians 4.0918x / 3.7857x /
4.4935x for gru64 / core64 / gru88. These are same-seed ratios of five-pass job
medians, then medians over three seeds. Timing includes finite/runtime guards
and valid-target selection. First full inference inside the job, including
setup/loading but excluding process launch/import, is instead slower on GPU:
CPU32 arm medians 1.4813 / 1.6715 / 1.7010 seconds versus GPU32 1.8839 /
2.0950 / 2.1356 seconds. No whole-run fourfold speedup is established.

Two independent public-evidence audits pass. They reconstruct candidate and
receipt digests, exact worker/test records, all resource rows, fixed metric
gates and the empty flip-detail artifact. Raw native checkpoints, logits,
contexts, runtime files and leases were not remotely reopened. Numerical
recomputation from raw logits was performed by the recorded native verifier;
remote acceptance authenticates its closed evidence and reported arithmetic.

Retain the complete native folder
`runs/c361-frozen-precision-runtime-r2-099feb2c661145a0beed7c3199cf6416/` and
`runs/c361-r2-attempts/10e520f75809e8247fe29eeaf43a483dfae1fbff.json`.
Retain C360 parents, both prior invalid attempts and Q1. R0's GPU precision
accessor failure and R1's CPU metadata/CUDA initialization failure remain in
[the R1 recovery record](experiment-ledger-addendum-c361-execution-recovery.md)
and [the R2 recovery record](experiment-ledger-addendum-c361-r2-execution-recovery.md).
Their publication identities remain in Formal state; neither was retrospectively
accepted as a scientific execution. No old C361 command is to be repeated.

## Prior accepted evidence — C360

Stage **V5-F-CAUSAL-BYTE-CORE-COMPARISON**, experiment
**C360-v5f-causal-byte-core-comparison**, revision **C360-R0**.
[Accepted result](experiment-ledger-addendum-c360-acceptance.md),
[immutable preregistration](c360-causal-byte-core-preregistration.md),
[data contract](c360-data-contract.md) and
[execution contract](c360-execution-registration.md).

Scientific execution HEAD `5b8c7dc9f8aa53e3dabfd86b0c2e53d53e892e1a`;
publication `93d333981392096de44eab7ae79cdcc75dcf5535` adds only the two C360
log files. Native execution is valid; **ACCEPTED VALID NEGATIVE**.
All nine owners learn and beat the TRAIN-only unigram. Every paired seed's
core beats both controls. Pooled TEST byte NLL is gru64 **2.0888412346951966**,
core64 **2.0210520966379852**, gru88 **2.0256393771194054**. The core improves
**3.2452987298052405%** over gru64 but only **0.22646086629415883%** over gru88;
the preregistered 1% improvement over both controls fails. Three of four
conditions pass. The threshold and registered recipe remain unchanged.

All 156 current native tests pass in five fresh modules (44/29/20/28/35),
with exact planned/started/success IDs and zero bad counters. All seven
supervised children exit zero. Both native lease probes pass. All 27 FINAL
split replays have identical labels/raw-logit hashes, zero drift and unchanged
saved state. The saved-only verifier performs no model construction or neural
forward. Full science receipt, including its measured duration, is published
once after child closure and independently digest-checked.

All 2227 accepted C359 noncontrol blobs remain unchanged. Execution source
closure is 2590 paths: 2239 frozen, 348 controls and three original consumers;
125 additions / 128 explicit pins cover deciding dependencies. Q1's 7010
historical and 80 shared checks remain reused qualification evidence.
[Readiness](verification-baseline-readiness.md#c360-accepted-consumer--2026-12-12)
records independent acceptance audits and their exact evidence boundaries.

Mean per-fit update-loop times are 32.478485 / 46.549628 / 36.195437 seconds
for gru64 / core64 / gru88. Core time is 28.6063% longer than the capacity
control under this CPU float64 scope. Equal update counts are not equal
compute. Process-lifetime RSS is not an isolated model peak. The 69 local
science outputs total 996018963 bytes, including 918376704 bytes of raw logits.
No GPU, broad-language, Shared Basis, structural-growth or Gate F claim follows.
C360's TEST articles are now exposed; C359/C360 use different TEST blocks.

Native weights, checkpoints, raw logits and runtime binaries were not remotely
reopened. Acceptance checks public records against the reviewed native closed
proof, without another scientific fit, neural replay or qualification run.
Retain `runs/c360-causal-byte-core-comparison-82cbf729ed194a38b4ae467d5e647aec/`
in full and
`runs/c360-attempts/5b8c7dc9f8aa53e3dabfd86b0c2e53d53e892e1a.json`.
Preserve Q1, all earlier native evidence and the immutable C360 source.

## Prior accepted evidence — C359

Stage **V5-F-CAUSAL-BYTE-BASELINE**, experiment
**C359-v5f-causal-byte-baseline**, revision **C359-R0**.
[Accepted evidence and limits](experiment-ledger-addendum-c359-acceptance.md).
Execution HEAD `cd75b6d27847f46c8f6abf08916a13caedcd9bc1`;
publication `7507e869fa50b6942ebc41077b882b8d6337ff69`.
Execution summary SHA256
`2652a134af61c0da407fa0b5b77d6e61539a956884646ec43aef057f3462496c`.
Envelope SHA256
`c28ec00a8037c7fcf9562610da4a0af191c55792b5287e77d5afa112ddc3fa83`.

All three fixed gates pass. Pooled FINAL TEST byte NLL is
1.9747520584220475 against TRAIN-only unigram 3.2398006669236894,
a 39.047112417038066% improvement. TRAIN_PROBE gains are
3.7914020836857576, 3.7132648160855246 and 3.687182997136677 nats.
All 115 current checks and seven native child processes pass. Three
independent acceptance audits find no blocking issue. Nine final split
replays have identical labels/logit hashes, zero drift and unchanged state.
EOS loss worsens from INITIAL for every seed and remains a separate,
nondeciding excerpt-end diagnostic. No learned stopping claim follows.

The baseline is now available for separate fixed-structure comparisons.
No FOLD core or Shared Basis was tested. Gate F remains NOT PASSED.
Public proof and arithmetic were checked remotely; native raw neural
artifacts, leases and runtime binaries were not remotely reopened. The
science receipt has an unpublished monotonic duration, so its exact payload
was not remotely reconstructed. The exact evidence boundary is documented.
Retain `runs/c359-causal-byte-baseline-7818e278c6de4562951b4c2e734fe03d/`
and `runs/c359-attempts/cd75b6d27847f46c8f6abf08916a13caedcd9bc1.json`.
Do not rerun C359. Keep Q1 and all earlier evidence.

## Earlier accepted evidence — C358

Stage **V5-F-COMMAND-CORE-ABLATION**, experiment
**C358-v5f-command-core-ablation**, revision **C358-R0**.
[Accepted result and decision](experiment-ledger-addendum-c358-acceptance.md),
[scientific preregistration](c358-command-core-ablation-preregistration.md) and
[execution contract](c358-execution-registration.md).
Native execution HEAD: `65a72fea7afe257ddf3b48bb88da86f5f2ae6743`.
Log publication: `08b046ccbacb5fcb57b3e0c1bbe5f7c619de3c3a`.
Execution summary SHA256: `b973203606c377256b7d62d514608f6afdb4db848e4d9490c4b90608ffaaa6c7`.
Envelope SHA256: `90126e03a646cbc2539596c64763f3a1f1bc320aa296c1702eb361bde221937a`.

All 221 current tests pass in seven modules; all nine supervised children
exit zero. Historical 7010 and shared 80 checks are reused Q1 evidence.
The two native lock probes pass, with final uncached rereads of 21498/21498
and 21500/21500. Source protection covers 2552 paths and 94 consumer pins;
all 2194 accepted C357 noncontrol blobs remain unchanged.
Three independent acceptance audits pass. Public errors independently
reconstruct all 11520 decisions and 72 metric sets. Native raw states,
logits, complete loss traces and installed binaries were not reopened remotely.
[Acceptance review evidence and limits](verification-baseline-readiness.md#c358-accepted-consumer).

The primary FRESH_FRAME macro is full 2258/4800 (47.0417%) versus
GRU-only 2505/4800 (52.1875%), a -5.1458 percentage-point difference.
False NOOP proposals are 226/960 versus 171/960, correct DO 127/320 versus
143/320, and correct contrast pairs 242/960 versus 312/960.
Primary nonregression holds on only two of five paired seeds.
Full seed358004 has TRAIN macro 880/960 (91.6667%), below 95%; the other
nine owners have perfect TRAIN decisions. All six scientific conditions fail.

The result is a valid negative with a fixed-recipe trainability confound.
Do not discard or retrain the failed owner. This ablation uses the uncompressed
HighPrecisionFixedRoutingCore, not SharedBasisFixedRoutingCore; parameter
capacity and compute differ. It does not rank all cores or reject Shared Basis.
The 256-text primary set and five repetitions are a finite template comparison.
Cold-phrase and exposed regression results cannot replace the primary gate.
Gate F remains NOT PASSED and neither selector receives mutation authority.

Retain `runs/c358-command-core-ablation-a9e2a9183d1b4afa9ec3db0f1ddc32a9/`,
`runs/c358-attempts/65a72fea7afe257ddf3b48bb88da86f5f2ae6743.json`, all native
artifacts, Q1 and earlier accepted evidence. The prospective valid-FAIL rule
closes this comparison. C359 subsequently passed its separate learning-baseline question.

## Prior accepted evidence — C357

Stage **V5-F-COMMAND-COVERAGE**, experiment **C357-v5f-command-coverage**,
revision **C357-R1**. [Accepted result and decision](experiment-ledger-addendum-c357-acceptance.md).
[R0 evidence and recovery](experiment-ledger-addendum-c357-execution-recovery.md),
[preregistration](c357-command-coverage-preregistration.md) and
[execution contract](c357-execution-registration.md) remain fixed.

Native invocation `220405fcd8baa02192ab04dd28e46799284cb147`.
Log publication `eef9b6862d56cd829fcde69dca3127f229bf5918`.
Execution summary SHA256 `205eaa2ec1e6a7341f15952dc71648adcb573600b8e179e10755492420aa0e80`.
Envelope SHA256 `836e94acee91f5edf9103282b557fc7cccf57054710e70af3575d52f8ac84c22`.
Native CRLF log SHA256 `153cbb364e46bae69fc5bee17a2f73e75ffa71b756d2684d842dc70f74d2e6fe`,
1,142,825 bytes. The publication changes only the two log files.

At seeds 357001–357005, A+A, B+B and A+B each use 128 training rows and
6,128 nonpadding tokens per update. Union reaches 318/320 exposed regression
correct, compared with 279 and 285. Fresh macro falls to 1141/2400 against
1171 and 1203. False proposals improve to 35/480 against 41 and 45, but
correct DO falls to 58/160 against 61 and 64. Union reaches the paired
control mean on two seeds, short of the required four. Only two of five
gates pass. Absolute readiness is false, with 821/960 correct union
regression plus confirmation decisions. There are no memory operations.

All 364 current tests in 14 modules passed. All 16 supervised children
exited zero, both native lock probes passed, and all 4,800 direct decisions
match final JSON reload with zero maximum logit drift. The independent
saved verifier constructs no model and runs no neural forwards.
Three independent acceptance audits pass. Public error lists reconstruct
all 4,800 final choices and the five gates. Raw learned states, training
records, logits and native binaries were not reverified remotely.
[Review and limits](verification-baseline-readiness.md#c357-r1-accepted-consumer).

Retain `runs/c357-command-coverage-59809044be7343fb8b9e0a099de306a8/` and
`runs/c357-r1-attempts/220405fcd8baa02192ab04dd28e46799284cb147.json`,
together with the invalid R0 folder, marker and publication. Do not rerun
either attempt. The narrow allocation comparison is closed under the
preregistered valid-FAIL rule.

Science manifest SHA256 `6f15a7107b176373ce47ad4d6da9129b748eaea99767d672db467d866352a08d`.
Cases SHA256 `952926831c89ae0f406ea51ac4c88b05015edfde3397cf39ced41c1c48161e78`.
Execution registration SHA256 `aa9335da7586701f1c4a893d9c14f5ab601498618daeb89e4830431bb92465b3`.
Q1 certificate SHA256 `c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5`.

## Prior accepted evidence — C356

Stage **V5-F-COMMAND-FRAME-TRANSFER**, experiment **C356-v5f-command-frame-transfer**,
revision **C356-R0**. [Decision and evidence](experiment-ledger-addendum-c356-acceptance.md),
[design](c356-command-frame-transfer-preregistration.md) and
[execution contract](c356-execution-registration.md).

Native invocation `ac08757b5f4c496c0757966060d663b7edc3e2c8`.
Log publication `55fd7e0958ebf0e1549af1e7206009e44efe4f94`.
Summary SHA256 `73d8a8f601888c5caf5448e0718eaea5e0b4e6dcc5c55abffea7074573355502`.
Envelope SHA256 `d34a91e994401b7ee2ec84af30d42ff88ed561b3645e720f0aeeec08e23300ec`.

Mixed reduces false proposals from 106 to 68 but loses six correct instructions.
Fresh macro falls from 1490 to 1456 out of 2400. Regression falls from 1181
to 1050 out of 1200. Only one gate passes. Absolute readiness is false.
All 260 current tests passed. Saved replay matches on all 2560 decisions.
Retain `runs/c356-command-frame-transfer-b31e92e1519e45079a6c8b71b73411ca/`
and `runs/c356-attempts/ac08757b5f4c496c0757966060d663b7edc3e2c8.json`.
[Review and limits](verification-baseline-readiness.md#c356-accepted-consumer).

## Prior accepted evidence — C355

Stage **V5-F-FACTORED-COMMAND-SELECTION**, experiment
**C355-v5f-factored-command-selection**, revision **C355-R0**.
[Accepted result and interpretation](experiment-ledger-addendum-c355-acceptance.md),
[comparison](c355-factored-command-selection-preregistration.md),
[execution registration](c355-execution-registration.md).

Scientific invocation `4732587f660c159b748e8a7d4e58447b8f882285`.
Log publication `dba2917677e4cc25f1e560da3f7dda37cbe1dc9f`.
Summary SHA256 `419360b99c51f5865a6eabf32dbdfbb84df24c15c0a08525c5815a3e038e2d3b`.
Envelope SHA256 `ac1e83a4d0ebf25e15bbce5980b2abf4f1e1e29e4dbf353e91298b2d134e3e3b`.

All three gates fail. Paired fresh macro numerators differ by +58, −55,
+61, −41, −74. Factored scores 1476/2400 vs flat_aux 1527/2400 with
168/480 false action proposals vs 165/480. Factored gets 320/320 TRAIN,
318/320 exposed regression and 409/640 fresh decisions correct. It misses 56
instructions and selects the wrong operation on seven others. Japanese
meaning questions score 0/80. Absolute readiness is false. No model was
connected to memory in this run. False proposals are not applied operations.

All 176 current tests in six modules passed. Fifteen fits completed with
6000 updates and zero maximum logit drift on 3840 final JSON replay rows.
Saved verification and three independent acceptance audits pass.
[Readiness](verification-baseline-readiness.md#c355-accepted-consumer)
records the proof and its limits. Retain the complete native directory
`runs/c355-factored-command-selection-1ec5528465d748f48094b8546e49d6aa/`
and separate `runs/c355-attempts/4732587f660c159b748e8a7d4e58447b8f882285.json`.

## Prior accepted evidence — C354

Stage: **V5-F-TEXT-MEMORY-COMMANDS**. Experiment: **C354-v5f-text-memory-commands**, revision **C354-R0**.
Acceptance: [negative result, evidence and decision](experiment-ledger-addendum-c354-acceptance.md).
Unchanged [preregistration](c354-text-memory-commands-preregistration.md) and
[execution registration](c354-execution-registration.md).

Scientific execution: `64dac3f830a3d741f52554a90f7e84a621018dfe`.
Log publication: `dace265c962764d72a2fb6bce7765218262e5c9c`; its sole parent is the execution HEAD.
Execution summary SHA256: `19f04f4ac6001fe95de9c0c5b74c745df07e4c485a7b3d13703d9be53cd223c7`.
Envelope SHA256: `91ab77ff7795c66de317f67e8087db3bcb5c9e51e4c5a4e85e149beaddcd9e59`.
Native CRLF log 130161 bytes matches publication metadata; terminal FAIL is execution-valid.

| Selector seed | TRAIN | HOLDOUT | Runtime command decisions | Complete candidate/oracle trajectories |
| --- | ---: | ---: | ---: | ---: |
| 354001 | 64/64 | 62/64 | 2760/2880 | 270/360 |
| 354002 | 64/64 | 62/64 | 2700/2880 | 180/360 |
| 354003 | 64/64 | 64/64 | 2880/2880 | 360/360 |
| 354004 | 64/64 | 64/64 | 2880/2880 | 360/360 |
| 354005 | 64/64 | 62/64 | 2700/2880 | 180/360 |

All TRAIN 320/320 are correct; HOLDOUT 314/320 (98.125%), with only 2/5 exact seeds.
All six heldout errors are English, five DO and one NEGATED. Runtime choices are
13920/14400, full trajectory parity 1350/1800 and fresh query correctness 28530/32400.
Primary exact paths 1080/1440 and original6 stress 270/360 contrast with an exact
oracle-kind comparator. All 150 registered groups reconcile to those totals.

NOOP has 30 false mutating proposals and 90 downstream model calls. Its zero adopted
MemoryOps does not mean unchanged session state: the executed observe path retains
observations/index/work and publishes generation even after rejected paired writes.
This effect is inferred from exact aggregate work and source; raw per-step native
trajectories were not independently replayed. Each NOOP string is assigned to one
of four lifecycle positions, not tested at every position. Actual-generation lease
guards pass in 1800/1800 trajectories per arm; this does not repair wrong commands.

All 246 native current tests in 8 modules pass with exact IDs and zero failures/errors/
skips. Historical 7010 and shared 80 evidence is reused without rerunning. All 10
supervised processes exit 0 and both native lock probes pass. The 2482-file source
closure, 18920 logical runtime descriptors, certificate and 9 direct inputs are bound.
Fifteen new selector instances include exactly 5 trained owners/optimizers and 2000
updates; all 17 inherited models stay frozen. Final saved verification runs 0 neural
forwards. Exact final rereads cover 21441/3950852368 and 21443/3950855900 files/bytes.
Three independent acceptance audits pass; [readiness](verification-baseline-readiness.md#c354-accepted-consumer)
records their hashes and limits. No native science or tests are rerun for acceptance.

Keep `runs/c354-text-memory-commands-992a0d7007c04abf9380efd39ea91abb/` in full,
including all 8 science outputs, weights, context, receipts/logs, candidate,
verifier evidence, summary and envelope. Separately retain
`runs/c354-attempts/64dac3f830a3d741f52554a90f7e84a621018dfe.json`.
Native weights/runtime and 5 large
raw science outputs were not independently downloaded; exact public evidence and
reviewed native validation remain the stated acceptance boundary.

## Prior accepted evidence — C353

Stage: **V5-F-SESSION-RESUME**. Experiment: **C353-v5f-session-resume**, revision **C353-R0**.
Acceptance: [result, evidence and reference contract](experiment-ledger-addendum-c353-acceptance.md).
Unchanged design: [session persistence preregistration](c353-session-resume-preregistration.md).
Unchanged operation: [execution registration](c353-execution-registration.md).

| Identity | Value |
| --- | --- |
| Independently reviewed source | `032b86ad1dbd4c1f0a3121276dffb748b8c3d46e` |
| Scientific execution HEAD | `2e297b415bfbbd99d297666ab2a0fa6541bcff0b` |
| Log publication; sole parent is execution HEAD | `c84ff1dddd0136efcc8e9b7644f0b86a27e4e6d1` |
| Execution registration SHA256 | `e0fd53a7dd0d04c9fcea93b9bd1b8b29fe486788ebbcdad642c2507ab7e54b3c` |
| Execution summary SHA256 | `c93c19682e818e90fd27f79429f132c4c015a6ffaf68cbbae91bbfe122c53405` |
| Final envelope SHA256 | `bb431ac5fa8653af0d9816650e2695b1dcd9df97ec5fe7ed0603efb63be55dec` |
| Context SHA256 | `e6c8f90212b190e2cc9f0fbfd2d2868379d3bf1b49d3b8701d06714bf7c0c1f6` |

c353_post_authoring_review = PASS
c353_reviewed_source_head = 032b86ad1dbd4c1f0a3121276dffb748b8c3d46e
c353_result_acceptance = ACCEPTED

The publication adds only `docs/experiment-run-logs/c353/latest.log` and `latest.json`.
The Git LF log (261508 bytes) reconstructs exactly to the native CRLF log (261678
bytes), SHA256 `72ee2636a57cb68ffff2d89b65aa622b243e9eba7d3b0b433fde99fe1595bd50`.
The final native status is PASS with `run_execution_valid = true`.

| Deciding criterion | Accepted result |
| --- | ---: |
| New uninterrupted session equals unchanged C352 reference | 1800/1800 |
| Serialized state equals uninterrupted state | 9000/9000 |
| Restored current state and remaining lifecycle equal uninterrupted execution | 9000/9000 |
| Registered seed/stack/language/length/cut groups | 750/750, each 12/12 identical |
| Resumed state observations | 27000 |
| Correct resumed fresh query decisions | 54000/54000 |
| Restore forwards, all five model families | 0 |
| New training / checkpoint weight writes | 0/0 |
| Frozen model fingerprints | Unchanged |

The 120 fixed cases, five text seeds and three fixed memory stacks give 1800
sessions. Each has HOT, COMMITTED, REPLACED, RETRACTED and ENDED_SCOPE restore cuts.
Stale-request and foreign-owner guards pass. Semantic quality is reported separately:
restored primary suffixes are 7200/7200 exact with 43200/43200 correct decisions;
original6 stress suffixes are 1800/1800 with 10800/10800. These alternatives are not
9000 independent language examples, and this subset does not repair C350's broader gate.

All **127 current native tests in four modules** pass: C352 helper 30, new session
30, scientific evidence 27 and executor 40. Exact planned/started/success IDs match,
with zero failures, errors, skips, expected failures or unexpected successes.
The accepted 7010 historical plus 80 shared Q1 tests are reused without rerunning.
All seven supervised processes exit 0: four tests, producer, fresh consumer and
saved-only verifier. Both lock probes pass. The 2465-source-file closure, complete
qualified runtime, certificate and same nine direct inputs are bound. Independent
final uncached rereads cover 21416 files /3915002216 unique bytes; parent rereads
cover 21418 /3915005173. All three independent acceptance audits pass.

[Readiness](verification-baseline-readiness.md#c353-accepted-consumer) records exact
review receipts and source/runtime protection. Remote reviewers reconstructed the
context, receipts, six child logs, plan, validation summary and candidate/envelope.
They did not independently rehash native runtime binaries/model tensors or replay
four large raw outputs. The verifier log lacks a standalone published hash; its
source-emitted span and byte delta are reconciled without claiming an independent
hash match. Native checks remain bound to reviewed execution source and public records.

Retain the entire native folder
`runs/c353-session-resume-9870a9a98b1a4f849d1b6834b9c3909b/`, including all six science
outputs, context, attempt marker, current-test evidence, phase receipts/logs,
candidate, verifier receipt/log, final summary and envelope. Raw outputs and model
weights remain local. No native science, models or qualification are rerun for acceptance.

## Accepted experimental reference contract

Keep `fold_lm/v05/text_memory_session.py` as the bounded experimental reference for
typed observation, commit, retraction, scope end, query, checkpoint and restoration
under trusted expected identity. It preserves complete current H1/H2 state,
clocks, factor/provenance records, tombstones, ended scopes, known names, frozen
bindings and retained raw observations/index. H2 aggregates are checked against
factor records. A fresh RequestSession owner is created after restoration.

The contract remains two known roles, fixed namespace/scope semantics and the
registered frozen models. Operation/source/time metadata is trusted. Hypothesis
persistence, arbitrary language and learned metadata expansion were not tested.
The caller supplies an external expected checkpoint digest and binding; no live
request lease is transported across processes. Durable latest-version enforcement,
crash/fsync behavior, concurrency and distributed ownership are not established.

Restore uses zero neural forwards but does read/hash raw bytes for integrity.
Consumer text inference handles future replacement observations. Total registered
text work is 8400 forwards /16800 rows; no past text is inferred during restore.
The 16178220-byte sum of 9000 alternative checkpoint payloads is not one resident
session. Storage fragments overlap. Raw integrity I/O, candidate-scan count and
peak RAM/VRAM were not measured. No speed, compression, long-history performance,
production adoption, general language capability or Gate F claim follows.

## Prior accepted evidence — C352

The [C352 acceptance and reference contract](experiment-ledger-addendum-c352-acceptance.md)
remain fixed. Scientific execution: `e9de96d7eba43ee8057c3c6427b34b82fd4641ce`;
log publication: `ee1e83e2df66ee8a2242f0172f85bfe0ae203a75`;
reviewed source: `12b3509ead504f142c587ecc3da8b1df21881e61`.
Summary SHA256 `b18a0c0002f7105e8dfcc6e90a04c4eef804623bab1922e9f295b421d712ed1c`;
envelope SHA256 `290ab25e45675e157c02ca4670207ffd0c364b61220951e213cde119311ed0eb`.

All 2160 candidate/oracle trajectories and 21600 fresh decisions were correct;
candidate primary 1440/1440 and original6 stress 360/360 were exact. The 59 current
native tests passed, with 7010+80 accepted Q1 tests reused. This established the
bounded actual-text-to-memory connection using five mean_ce text seeds and three
fixed memory stacks. It covers two-fact text with repeated a/b or 甲/乙 names,
values 0/1/2, both fact orders, lengths 2..5 primary and 6 stress. The prompt subset
is 1/18 of C350's broader normal cohort per length, seed and arm. Names and
operation/scope/source/time metadata are trusted; later queries use the numerical
bank and frozen Coverage/Selector/Reader without text forwards.

Retain `runs/c352-text-memory-connection-302c55158759447ab6e78c7d4a956789/` in full.
C353's new reference-comparator work is counted in its own registration and does
not reopen or rerun this accepted C352 native attempt.

## Operational state

Branch: **feat/sft-target-loss**. Retained native project Python:
`.venv-py31315/Scripts/python.exe` in the user's existing Windows checkout.

**C350-VERIFICATION-BASELINE-1 QUALIFIED / ACCEPTED**
post_authoring_review = PASS
reviewed_source_head = 1eb7d84f5f0174d318b1c0107aa6d36bdb20043c
qualification_acceptance = ACCEPTED
accepted_certificate_sha256 = c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5
qualification_invocation_head = ddf81e1d1df34ab71fda7be17e700a4275839ad0
qualification_log_publication_head = 8c1eddf87835877e32febc18376dd4d6f823fea3

Retain `runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json`,
4509070 canonical bytes. [Qualification history](verification-baseline-readiness.md)
records its 7010/251 historical and 80/4 shared tests, 255 module receipts/logs,
261 supervised exits and 6 cleanup probes. Publication-time NOT_YET_REVIEWED
metadata remains historical evidence. Q1 itself ran no C350 cohort training,
C351 diagnostic or later consumer science; C352 and C353 have separate accepted executions.

C352 is the first accepted consumer and C353 is the next accepted consumer. Runtime identity
`15505b4d87633de82fafdb0889f50bed498031308e74a3fbbdd8f5e007af9122`
matches Q1, C352 and C353. Native runtime is Windows/Python 3.13.15/Torch 2.10.0+cu130/NumPy 2.3.5,
intra-op threads 2, default dtype float32; text models/numerical banks use explicit
float64 and learned memory models float32. The runtime has 18920 logical
descriptors and 18919 unique paths because the Python executable is listed twice.

The initial Q1 virtual-module preflight skip, R1 correction and C352 metadata-EOL
preflight skip remain recorded in readiness. Successful C352 context reconstruction
binds Q1 latest.json to exact LF bytes after the guarded repair. The failed local
bytes were not captured by this scientific log. Neither skip is a scientific negative.

## Historical evidence and deferred C351

C350 acceptance: [C350 report](experiment-ledger-addendum-c350-c351.md).
Execution `5ace50aa451bca94f37e4b6438285b66c8b591a6`; publication
`7b0aaea30269e3e08f89b59adda948e5ab2944c6`.
Retain `runs/c350-query-swap-aux-86ca8651c96d4eefb5f79c8ec66b4625/`,
including its 515 outputs. Science summary SHA256
`aab3c8e03228b60167ea8a7f06a13584bc7bafb5d5173ee92aa26b3914a44b95`;
envelope `ee393709d7a641d3fd25a09ed4ebcf53ecd5bbeb7ecb835e2de519b567930cf3`.
C350 candidate/control complete gates remain 3/5 and 2/5, nonregression 114/120,
all four strict interior gains/headrooms 0. Original6 remains unresolved in its
broader scope. C349/C348/C347 accepted artifacts and prior failure histories stay
retained; C347's original access-violation cause is unknown.

C351's unchanged seven source/launcher/preregistration files remain at original
registration `de988c6f1025c0180cedfa522820a5b1d3aec6ac`, reviewed readiness
`44dc0bee1f55cdb6ff83d76290649d6eba6665cf`. See its
[preregistration](experiment-ledger-addendum-c351-preregistration.md) and
[review](c351-post-authoring-review.md). Its number is reserved, not reused.
Original handoff archive: `docs/handoff-history/c351-pre-strategy-transition.md`,
13634 bytes, SHA256 `93ace6146599ee670dc3df5496fb8732851add5140012a5d077691d0669a78ab`.
Resumption requires an explicit research decision and review of a new invocation HEAD.

## Next decision and stop boundary

[Explicit review](confirmed-memory-commands.md) is implemented as a serial
in-process adapter on the typed reference. The software check used 77 tests
and a separate replay of 1920 public decisions at six session cuts. All 11520
unauthorized offers left session state unchanged. These checks used toy model
weights, not native learned session inference. Host approval can still be
wrong. Do not grant mutation authority to a selector.

C357-R1 is accepted as a valid negative. The initial R0 failure is historical;
preserve both attempts and Q1. Its narrow allocation comparison is closed.
C358 is also accepted valid negative and its registered core-contribution
comparison is closed. Its six conditions all fail, with a full-arm TRAIN
limitation. Do not tune, exclude seeds or rerun C358 to seek a passing result.
C359 separately established a real-language learning control with ACCEPTED PASS;
it is not a revised C358 comparison. Its observed TEST articles are now exposed.

The [next evaluation design](command-understanding-evaluation-after-c357.md)
prepares independent language groups, unseen frame/phrase strata,
intent-changing contrasts, error-direction scoring and total resource
accounting. Existing C354–C357 examples and errors are exposed development
material. C358 completed the first prospective frame comparison and simple
GRU control; its corpus and errors are now exposed development material too.
Its cold semantic strata remain secondary; a designed short
corpus does not fulfill the whole broader-language evaluation program.

The [next-generation direction agreed on 2026-12-10](https://github.com/akakishi04/fold/blob/dcf6351bf38764cb34aaad454f77f2d46f45ae4b/docs/proposals/next-generation-fold-design-direction-2026-12-10.md)
is preserved. Hierarchical shared bases, structural growth/contraction,
heterogeneous computation and FFN-equivalent redesign are research
directions. Particular formulas, layouts and names are undecided.
This does not revise the v0.5 gates or authorize a new run.

The [post-C358 decision](research-direction-after-c358.md) separates language
learning, current-core usefulness and Shared Basis compression. C359 implements
the first learning baseline with a finite dataset, article splits, causal byte
I/O, saved continuation, fixed NLL gates and complete local logit evidence.
The old attention/capsule LM and current v0.5 source are retained unchanged.
The [hypothesis review](https://github.com/akakishi04/fold/blob/eefc6311bb63e6df38ca284b0535c16db33b0a0a/docs/proposals/hypothesis-review-2026-12-11.md)
supplies design conditions; specific formulas and new architectures remain
undecided. The bounded archive was acquired and its deterministic data manifest
verified during authoring, without model construction, fitting or inference
on the registered text. C359 software uses invented fixtures for its checks.

C359 and C360 implementation and evidence are accepted and immutable.
C360 closes the fixed two-step core recipe as a valid negative. Do not widen,
lengthen, add seeds or rerun the same comparison to seek PASS. The small gain
over the capacity control and the additional update time are retained together.
GRU controls remain comparison references; this core is not adopted as the
default language path. All observed C360 TEST data are exposed development
material. A later scientific comparison needs its own question, data policy,
budget, preregistration and independent review.

The [post-C360 decision](research-direction-after-c360.md) selects closure and
reference integration. The [frozen-state precision/runtime design](runtime-precision-bridge-design-after-c360.md)
separates a new CPU float64 adapter from precision conversion and GPU execution.
It preserves all nine FINAL owners, exposed input identity, per-window hidden
reset, causal/padding semantics and zero training. That design is now implemented
and completed as C361 under the fixed preregistration linked above. R2 is
ACCEPTED PASS for that frozen-model precision/runtime question. CPU64 reference
fidelity, bounded CPU32/GPU32 numerical compatibility and actual inference costs
are now measured. This is no new architecture or language-capability result.
The [post-C361 decision](research-direction-after-c361.md) closes this comparison
and integrates the [frozen runtime reference](c361-frozen-runtime-reference.md).
It fixes reusable entrypoints, owner/state semantics, precision/device policy,
cost scopes and future consumer protection obligations. Retain CPU64 as oracle;
for the measured workload, CPU32 has lower first-complete-pass medians than GPU32,
while resident-model/input repeated inference favors GPU32. Explicit device
selection preserves the measured distinction. This is a reference contract;
it adds no automatic runtime selection or serving implementation. No new C or
GPU-training qualification is registered.

The [2026-12-12 self-forming architecture outline](https://github.com/akakishi04/fold/blob/8d18d1877a54baef6797b5bdb27f8819b6381ec3/docs/proposals/self-forming-variable-dimensional-architecture-2026-12-12.md)
remains a research direction, with mechanisms and performance undecided. It does
not change current v0.5/Gates or authorize a new experiment. Main-only documents
and code must remain byte-identical during integration.

The earlier C360 acceptance handoff is archived byte-exact at
`handoff-history/c360-before-runtime-design-transition.md`, 34769 bytes,
SHA256 `92f40ccd1fb9f6844089332a724ac4926ecabd460066825039f0417336bec0e6`.
Acceptance commit: `0aaa39e65e267ba0f3a46e04cd8b5423f6077cf3`.
The result and this subsequent integration/design are separate commits.

The C361 acceptance handoff is archived byte-exact at
`handoff-history/c361-before-runtime-reference-integration.md`, 43343 bytes,
SHA256 `5bdc74076cb732da3d282442c339d4dce5d556134beef5ccb9fae093de43f15f`.
C361 acceptance commit: `142524a07e1b39009f0b3600069a079bcf51a407`.
This reference integration is a separate subsequent commit. On the clean
acceptance checkout, the unchanged dispatcher returned
ACTIVE_EXPERIMENT_UNRESOLVED / matches=0 / experiment_executed=False /
execution_log_publish_attempted=False with exit 0 in author PowerShell 7.5.4.
This was a control-state check, not a new native or scientific execution.

The [read-only FINAL loader](../fold_lm/v05_benchmarks/c360_final_parent.py)
and [CPU64 reference adapter](../fold_lm/v05/c360_cpu_reference.py) were reviewed
before C361 registration. Their eight and fourteen current tests now also pass
inside the complete valid C361 R2 execution. Earlier software-only results and
the successful modules inside invalid attempts remain preparation history;
they are not separate scientific outcomes. The [adapter review](c360-cpu-reference-adapter-review.md)
retains the exact historical source and author-runtime boundaries.

On 2026-12-12 (Japan time), the user rejected software-test-only handoff rounds.
The withdrawn standalone adapter command remains withdrawn. C361 R2 completed
current tests, protected GPU prerequisite, frozen-model measurements, saved
verification and publication in one reviewed native invocation. Independent
acceptance now closes that complete run. Any future experimental handoff must
likewise prepare the actual research measurement and evidence closure together.

The core64 owner remains a comparison reference. Its paired warm runtime is
about 1.284x gru88 on CPU32 and 1.379x on GPU32, so C361 supplies no reason to
reverse C360's fixed-core standard-path decision. A GPU-training bridge becomes
useful only with a concrete training question and a separate fixed contract for
gradients, optimizer state, learning trajectories and total cost. The present
zero-update evidence does not establish any of these.

C351 remains deferred and Gate F remains NOT PASSED. C362 and C363 are accepted
within their fixed scopes and this compression comparison is closed. No ACTIVE
experiment or current native invocation. The opt-in learned byte reference is
implemented, independently reviewed and integrated as the completed next
concrete deliverable. Preserve accepted/invalid artifacts and source. No
automatic retry, threshold adjustment or reuse of any old C360–C363 command.
This integration adds no scientific PASS or C364 activation. The following
research intervention needs a prospective contract and distinct evaluation data.

The pre-C362 handoff is archived byte-exact at
`handoff-history/c361-before-c362-shared-basis-pilot.md`, 45102 bytes,
SHA256 `e5b8b4f1bbd1abea1099c0a97480954a13796ea8811f9fb8f4e960939ec190f6`.
Its source is commit3944320523d3f7710d22d8438658639e4afce1b5. C361 acceptance
is already complete; do not wait for another completion report to prepare C362.

## Inherited regression compatibility seals

C272 manifest:89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
Retain this permanent seal and immutable acceptance references. Never edit
accepted/pinned source or tests to track mutable ACTIVE or latest-log state.
