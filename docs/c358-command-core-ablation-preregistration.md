# C358 — Does the iterative core help on unseen command frames?

**V5-F-COMMAND-CORE-ABLATION** · **C358-v5f-command-core-ablation** · **C358-R0**

The [execution contract](c358-execution-registration.md) binds the source,
runtime and software checks. Only the current
[handoff](experiment-ledger-and-handoff.md) can authorize execution.

## Decision and prior evidence

[C357-R1](experiment-ledger-addendum-c357-acceptance.md) is an accepted
valid negative. Retaining both groups of training examples improved the
exposed regression set but did not improve the fresh command comparison.
Its narrow allocation series is closed. This experiment does not reopen
that comparison or alter any accepted result.

The [post-C357 evaluation design](command-understanding-evaluation-after-c357.md)
calls for whole-family separation, explicit exposure, contrasts between
acting and mentioning an instruction, and a simple sequence-model control.
The existing command selector already reads byte order with a small causal
GRU before its iterative core. Removing that extra core is a concrete way
to ask whether it contributes to this task under the present training recipe.

**One question:** with identical training data, surviving initial weights
and optimizer updates, does the current full selector improve command
decisions on unseen frame families over a core-free GRU selector, and what
additional parameter, work and storage costs does it incur?

This is distinct from the historical [C233 byte-prediction core comparison](experiment-ledger-addendum-c233-c234.md)
and [C260 contextual-binding comparison](experiment-ledger-addendum-c260-c261.md).
Their tasks, controls and accepted outcomes remain unchanged. C358 evaluates
command-kind and execution-versus-mention decisions only. It implements no
new next-generation architecture, memory write policy or general language model.

A qualified PASS supports retaining the current core as a candidate for
further command-understanding work. A valid FAIL does not support an advantage
under this recipe. If either arm cannot fit TRAIN, describe the result as
confounded by fixed-recipe trainability; do not turn that into a general
architecture ranking. Neither arm has been evaluated on these prospective
frames, so attainable scores and headroom are unknown. A comparator ceiling
remains a valid failure to show superiority under the fixed rule below.

## Prospective corpus and exposure

The [frame specification](../fold_lm/v05_benchmarks/c358_command_frames.py)
was authored separately without seeing prior command generators or model
error lists. It supplies nine families per language: four TRAIN, one DEV
and four TEST. Each family has four modes: DO, NEGATED, QUOTED and QUESTION.
The author supplies an explicit labeling rationale. QUOTED includes
unquoted reported language; QUESTION includes imperative requests to explain.
A quoted instruction can be an actual DO when the outer sentence requests
execution. Quotation marks alone do not determine the target.

The [generator](../fold_lm/v05_benchmarks/c358_command_data.py) combines
frames with four mentioned operations and two lexical variants. DO requires
that exact operation; the other three modes require NOOP for memory.
The five labels are ASSERT, REPLACE, RETRACT, END_SCOPE and NOOP.
Every contrast quartet shares language, frame family, operation and phrase;
its four modes stay together within one row split. Whole frame families are
disjoint among TRAIN, DEV and the primary FRESH_FRAME split.

| Split | Rows | DO | NOOP | Quartets | Nonpadding byte tokens | Purpose |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| TRAIN | 256 | 64 | 192 | 64 | 14632 | Four known-phrase frame families per language; only fit input |
| DEV | 64 | 16 | 48 | 16 | 3736 | One separate family per language; descriptive only |
| FRESH_FRAME | 256 | 64 | 192 | 64 | 15808 | Four unseen families per language with taught operation phrases; primary |
| FRESH_PHRASE | 256 | 64 | 192 | 64 | 14760 | TRAIN frames with cold operation phrases; secondary |
| FRESH_BOTH | 256 | 64 | 192 | 64 | 15936 | TEST frames with cold operation phrases; secondary |
| REGRESSION | 64 | 16 | 48 | 16 | 2844 | Exposed C354 holdout; historical diagnostic |
| **Total** | **1152** | **288** | **864** | **288** | **67716** | **All final-step evaluations** |

Every split balances EN/JA, four modes and four mentioned operations.
Each DO operation has one sixteenth of the rows; NOOP has three quarters.
The 1088 new texts are disjoint from all 512 distinct historical C354–C357
texts. The 64 regression texts retain their original source associations.
All 1152 complete texts are unique.

Known operation phrases are the two C354 variants per operation and
language. The two separately authored cold variants have never supplied
semantic supervision to either C358 arm. Consequently FRESH_PHRASE and
FRESH_BOTH test cold semantic transfer as well as wording. They cannot
isolate instruction-frame understanding and do not enter the primary gate.
They may reuse TRAIN or TEST frame families by design; only the primary
frame split is a held-out-family comparison.

All metadata is bound to the exact source registry and actual TRAIN
membership: phrase/frame/text exposure, phrase semantics taught, old
experimental exposure, source ID, group, intent and labeling rationale.
The generator rejects multiple registered operation phrases in one text,
wrong labels, malformed groups, duplicate IDs/texts, invalid exposure flags,
NUL and overlength input. The maximum is 90 UTF-8 bytes against a limit of
126; truncation is forbidden.

These are designed bilingual templates, not a sample of natural user
requests. Template families remain related in vocabulary and grammar.
The same finite texts are reused across five seeds; those predictions are
not independent language samples. No pretrained vocabulary or broad
language understanding is assumed. Multi-operation requests, long
discourse, ambiguous permissions, operand extraction, response generation
and actual memory mutation are outside this experiment.

Dataset SHA256:
`772c789c985f3ab60fe24fd79b3f7bc3fab5a97b06b0a479176eca5856192e2f`.

## Two arms and fixed training

The [selector](../fold_lm/v05/core_ablation_selector.py) has two arms.

| Property | Full | GRU only |
| --- | --- | --- |
| Common path | Byte embedding → causal GRU → final normalization → 11-output head | Same modules and dimensions |
| Iterative core after GRU | Existing two-step, route-0 core | Removed |
| Allocated parameters | 9323 | 5995 |
| Core parameters | 3328 | 0 |
| Core module calls per forward | 4 | 0 |
| Logical float64 parameter bytes | 74584 | 47960 |

The full path computes both routes at each of its two internal steps,
even though route 0 is selected. Its 1104 unselected-route parameters
and the two unused intent-head rows must remain unchanged during fitting.
Both arms retain all 11 head outputs; operation rows 0–4 and mentioned
operation rows 7–10 participate in the objective. Rows 5–6 are inactive.
Count all allocated parameters and optimizer state; do not subtract
unused parameters from the resource totals.

For each fresh seed 358001–358005, construct both owners before fitting
either one. Explicitly copy every surviving INITIAL tensor from full to
GRU only, including the embedding, GRU, normalization and head, into
independent storage. Check exact common-state equality. Never copy a
trained full state into the comparator. The smaller constructor may
temporarily create an untrained core before discarding it; the model
contains no dormant core afterward, and process-memory scope includes
that transient allocation.

Use CPU float64, width 16, byte BOS/UTF-8/EOS/PAD in 128 slots, and two
Torch threads in the qualified runtime. Only command token bytes enter
the model. IDs, splits, modes, labels, language tags and memory contents
are not network inputs. All targets are supervision only.

Both arms use C355 flat_aux: executed-operation cross-entropy and
mentioned-operation cross-entropy with coefficients 0.5 each. Sample
weights are 1 on DO and 1/12 on NOOP, normalized by their sum. This gives
the four individual DO classes and aggregate NOOP equal total weight.
The first argmax among operation logits 0–4 determines the decision;
the auxiliary head does not choose it.

Fit 400 full-batch updates on the same ordered 256 TRAIN rows, learning
rate 0.01, Adam betas 0.9/0.999, epsilon 1e-8 and zero weight decay.
No clipping, resampling, early stopping, intermediate evaluation, learning
rate search, seed selection or post-result threshold changes. DEV is
reported at the final step only; it selects no checkpoint or recipe.

Removing the core changes capacity and computation as well as structure.
This is a capacity-reducing ablation under matched data and update count.
It is neither parameter-matched nor compute-matched, and cannot identify
a pure architectural effect independently of those changes. Both arms
get the same common initialization, not the same complete state shape.

## Exact work, resources and retained evidence

Ten fits perform 4000 forward/backward/Adam updates, 1024000 row
presentations, 131072000 padded slots and 58528000 nonpadding tokens.
Initial audit, training and final JSON reload construct ten selectors
each, thirty total. Only the ten training owners acquire an optimizer.

For each owner, evaluate every split in fixed 64-row batches after the
last update: 4 TRAIN, 1 DEV, 4 FRESH_FRAME, 4 FRESH_PHRASE, 4 FRESH_BOTH
and 1 REGRESSION. This is 18 forwards per owner. Direct evaluation
totals 180 forwards, 11520 decisions and 677160 nonpadding tokens.
Saved-model replay repeats exactly that inventory. Full-arm core calls
are 8000 during fitting, 360 during direct evaluation and 360 during
replay; the GRU-only arm has zero. No accepted model is fitted or loaded,
no historical scientific cohort is rerun and no MemorySession is created.

Keep six canonical local JSON artifacts containing the plan, instantiated
dataset, complete loss/work receipts, initial/final states, raw direct/replay
logits and reconstructed summary. Exact serialized byte sizes and hashes
are recorded. Ten final states contain 612720 logical parameter bytes;
including initial states doubles this to 1225440. Actual JSON bytes and
Adam moment/step-tensor storage are measured separately. Serialized
metadata is not counted as trainable model parameters.

Record actual wall time, row/token/core work and per-process high-water
RSS before/after phases. RSS is cumulative for the lifetime of the process:
it includes initialization, earlier arms, verification and retained artifacts.
It is **not an isolated per-arm RAM peak**. An unavailable counter is
reported as missing with a reason, never as zero memory. No GPU is used.
The full arm runs before GRU only within each pair, so timing includes
instrumentation and ordering effects and is not a controlled speed benchmark.

Require finite states, complete owner/work records, unchanged inactive
coordinates and exact final-state identity before/after evaluation.
Direct and replay decoded labels must agree; maximum raw-logit difference
must be at most 1e-12. The separate saved verifier constructs no models,
tensors or neural forwards. It reads canonical saved bytes and rebuilds
metrics and decisions; it is not an additional independent fit or neural
replay. Software fixtures are explicitly TEST_FIXTURE and forbidden by
the native verifier.

## Fixed decision rule

Measure macro recall over the five executed classes. For each 256-row
split, the exact numerator is `12 × correct DO + correct NOOP` and the
denominator is 960. Across five seeds, the primary denominator is 4800.
A two-percentage-point gain therefore requires a numerator difference
of at least 96. Each 64-row split has denominator 240 per seed.

Also report exact correct DO, false operation proposals on NOOP, each
class/language/mode/frame-family score, and error rows. Each quartet
contributes three contrasts: its DO paired with each NOOP mode. A
contrast counts as correct only when **both labels** are correct, not
merely different. Report all-four-correct quartets as well. Seed identity
is part of the group key when pooling.

All six conditions must hold:

1. Every arm at every seed achieves TRAIN macro recall at least 95%,
   and its last recorded fit loss is strictly below its first.
2. Pooled full FRESH_FRAME macro recall exceeds GRU only by at least
   two percentage points.
3. Full has no more pooled FRESH_FRAME false NOOP proposals than GRU only.
4. Full has at least as many pooled FRESH_FRAME correct DO decisions.
5. Full has at least as many pooled FRESH_FRAME correct contrast pairs.
6. Full FRESH_FRAME macro is at least GRU only on at least four of five
   paired seeds.

These are joint engineering criteria, not a statistical population test.
Report every seed difference and subgroup loss even if all conditions pass.
A perfect comparator can leave no room for the required gain; this is
a valid failure to demonstrate superiority, not an invalid execution.

Absolute readiness is separate and descriptive: every full-arm REGRESSION,
FRESH_FRAME, FRESH_PHRASE and FRESH_BOTH decision must be correct at all
five seeds. That is 4160 decisions. It does not grant memory authority.

## Outcomes and stop rule

A finite, complete run is scientifically valid even if the TRAIN
qualification or any primary condition fails. Report such an outcome
as valid FAIL with its failed conditions. A missed TRAIN qualification
limits transfer interpretation; do not discard the seed or refit it.

A qualified PASS supports a task-specific contribution of the current
core for further study, subject to its extra capacity/work and this finite
corpus. A valid FAIL closes this registered comparison. Do not automatically
increase steps, width, data, seeds, change the comparator, or register the
next experiment to seek a passing result. Inspect the evidence and make
a separate research decision.

An integrity, source, nonfinite, proof or replay failure is same-C execution
recovery. Preserve the attempted run and claim; never automatically retry.
Neither PASS nor FAIL changes C357, passes Gate F, changes production,
authorizes automatic writes, or demonstrates general language understanding.
