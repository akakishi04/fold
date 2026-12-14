# C365 — saved local-operator error diagnosis

2026-12-14 Japan time. Revision **C365-R0**.
Stage **V5-B-NEXT-PRINCIPLE-CONSOLIDATION-DIAGNOSIS**.
Status: PREPARED / NOT ACTIVE until exact committed-source review and activation.
This is **post-hoc scientific diagnosis**, not a new learned capability test.

## One question and fixed input

Which interaction orders of newly injected local error must be corrected to
recover the existing task query thresholds while leaving inherited incoming
error intact?

The sole empirical input is the accepted C364-R3 run:

- execution `ce5806396a09f24c5058df5ecd0adf84d56d6c11`;
- publication `4e45e5a4ce496c696f4af3fa9b6af8d5762c20db`;
- native log SHA256 `f72cc2081aee0ca1e8587cc37ca06a6a0e3fc95f51b85beb115c2550218a2a7a`;
- dataset binding `f0b1198446543e3ce122274ef9e7ac92a9b7c5b3d66ae561269f11153f284cf2`;
- scientific summary SHA256 `5cc63465aeff3b268dc3db676162ab89123f4bf9e1c90738f54ae274f2f3b7a7`.

All seven science files and the canonical receipt are authenticated by the
immutable published receipt and the frozen parent saved verifier. All bytes
remain protected through deciding work and final rereads. The current loader
must verify parent schema, writer semantics, exact file inventory, raw hashes,
parent summary and source identity. It must not substitute another latest run.

Parent TEST and RETENTION are exposed evidence. Dataset regeneration is only
the unchanged deterministic reconstruction of that same saved population;
there is no new test population or claim of out-of-sample selection. Only
selected motif `ring_chords` and FINAL learned trajectories are analyzed.
Tied and dedicated, seeds364001/364002/364003, are reported separately.
Unselected exact motifs do not dilute the diagnostic.

Native cohort:640 trajectories per seed/arm =3840 total. Each has depth 1/2/4 as
originally registered, totaling1408 local calls per seed/arm =8448 total. There are
30 strata per arm: all original TEST depth/exterior cells plus RETENTION unary.
No additional training, neural forward, optimizer construction or checkpoint
loading into an owner is permitted. Parent model records are read for integrity
only, never instantiated as a model.

## Exact decomposition

Use the original factor-table assignment order and spins in{-1,+1}. For all
subsets S of the three boundary variables, define the Walsh coefficients

\[
 a_S(y)=\frac18\sum_b y(b)\prod_{i\in S}s_i(b),\qquad
 y(b)=\sum_S a_S(y)\prod_{i\in S}s_i(b).
\]

Orders 0/1/2/3 have 1/3/3/1 coefficients: scalar, unary, pair, triple. This is an
exact change of coordinates, not a learned representation. The scalar is the
mean of the8 log entries, **not logsumexp or logZ**. Altering nonconstant
coefficients can change logZ too. Verify inversion and Parseval numerically.

For each saved call let P be its actual prediction, C the exact operator given
that arm's actual preceding saved prediction (after the recorded port
permutation), and E the corresponding full exact trajectory output:

\[
 L=P-C,\qquad H=C-E,\qquad D=P-E=L+H.
\]

At depth 1 the incoming input is identical, so H=0 within the registered
numerical tolerance. At later steps H preserves the effect of previous errors.
C is an independent scoring oracle; it never replaces the recorded model
prediction. Validate the total identity percall and percoefficient.

Per stratum report energy by order for L/H/D and the cross term
2< L,H >. Squared total error equals local plus inherited plus cross term.
Do not interpret local/inherited energies alone as an additive causal
percentage; cancellation and reinforcement are possible. Preserve absolute
magnitudes, not just proportions. Cohort and coefficient inventories must be
complete, finite and ordered, without selected omission.

## Final-step component repair

All 16subsets of the four orders are fixed in advance, including empty and all.
For each trajectory alter its FINAL output table only:

\[
 P_M=P-\sum_{S:\,|S|\in M}a_S(L)\,\chi_S.
\]

This replaces selected coefficients with those of the conditional oracle C,
while preserving the incoming trajectory and inherited error. Apply the saved
exterior factor and compare queries to E with that same exterior. Never insert
an edited intermediate table and then reuse later saved neural predictions as
if they had been recomputed. No counterfactual neural rollout is claimed.

The empty subset must reproduce the parent's FINAL query metrics. Scalar-only
repair must leave normalized marginals unchanged. Full local repair must equal
C; it can retain inherited error and therefore need not pass the task gates.
It is not a quality ceiling: local and inherited errors may cancel, so a strict
subset can pass even if full repair fails.
The full exact E path is a separate identity/sanity reference.

Report every subset for every arm/seed/split/depth/exterior stratum. Query
conditions are the unchanged marginal mean<=0.02,p95<=0.05,max<=0.10 and
absolute logZ p95<=0.35,max<=1.00. A sufficient subset must satisfy all five
conditions in every one of the30 strata for that arm. Report **all
inclusion-minimal sufficient subsets**, retaining ties and nonmonotonic effects;
do not pick one favorable stratum, seed, component or subset after observing
results. The absolute local complete-table criterion and cost are not claimed
to be repaired by this terminal query diagnostic.

## Outcome and decision boundaries

The output status is COMPLETE after valid measurement and independent saved
verification. It is not scientific PASS of a new model. The summary explicitly
sets new capability/adoption/novel principle/learned formation/Gate F claims false.
C364 remains ACCEPTED VALID NEGATIVE whatever these corrections show.

A low-order sufficient set motivates a structured local representation; an
indispensable higher-order component motivates preserving those interactions.
If full final local repair fails, inherited error alone remains sufficient to
violate a query threshold after local error is eliminated; this means only that
conditional-exact final replacement is insufficient. Only if no registered
subset suffices can the diagnosis conclude that none of these 16final component
repairs recovers all query gates. No sufficient strict subset is also a useful
diagnosis. These are exposed-data
constraints on the next design, not evidence that an implementable learner can
obtain the oracle coefficients or repay its cost.

No threshold, parent condition, seed, task or model is altered. There is no
same-C training retry or automatic next experiment. Missing parent files,
source/runtime mismatch, semantic disagreement, omitted/nonfinite records or
saved-reconstruction disagreement invalidates this diagnostic and preserves
its attempt. A scientific pattern that is unfavorable is still a valid COMPLETE
measurement.

## Execution boundary

One reviewed invocation runs current software checks and the actual shell
interface, establishes its own current diagnostic runtime proof, analyzes the
saved data, performs a fresh zero-neural saved verification, closes all leases
and publishes the diagnostic console log. The original parent source and data
are preserved. C364-Q2 is accepted only for its original attempt; see
[c365-runtime-boundary.md](c365-runtime-boundary.md) for the new scoped boundary.
Current test IDs, source additions, input bytes and limits are fixed in
`c365-execution-registration.json`. This document does not supply an executable
HEAD before committed-source independent review.

## Resource reporting and known limits

The receipt reports elapsed producer time and exact serialized output bytes;
the execution record reports full invocation and child-process times. No new
inference-speed, per-arm memory, GPU/VRAM or end-to-end algorithmic repayment
measurement is part of this saved-data diagnosis. Peak RAM/VRAM are not measured
here; this is an explicit reporting limit, and the 256MiB artifact cap is not a
RAM claim. C364's accepted measured costs remain the only cost evidence used in
the next-design judgment. The diagnostic's complete case coverage and zero
neural work are reported separately from its software and parent-integrity work.
