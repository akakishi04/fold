# C355 preregistration — factored command selection

Prepared: 2026-12-10 Japan time. Revision: **C355-R0**.
Experiment: **C355-v5f-factored-command-selection**.
Stage: **V5-F-FACTORED-COMMAND-SELECTION**.
State at authoring: **PREPARED / NOT ACTIVE / NOT EXECUTED**.
The authoritative handoff controls activation after independent committed-source
review. This document supplies no native scientific result.

## Decision and one question

C354 remains [ACCEPTED VALID NEGATIVE](experiment-ledger-addendum-c354-acceptance.md).
Its flat operation selector fitted all training examples but did not preserve
command correctness or complete memory trajectories. Closing that particular
pilot does not end the user's already requested development of FOLD.

**With the same command texts, seed-paired initial state, training work and
supervision information, does separating execution intent from mentioned operation
improve final operation selection over a flat selector with the same auxiliary
operation supervision, without false operation proposals on fresh NOOP commands?**

The design decision is whether to carry the factored loss/decoding structure into
a later bounded integration. First isolate this newly learned component. C355
does not repeat C354's memory trajectories or load any inherited model weights.
The C352/C353 typed operation reference remains available and unchanged.

## Three prospective arms

All arms allocate the same FOLD byte backbone and eleven output coordinates:
five flat operation logits, two execution-intent logits and four mentioned-operation
logits. Within each new seed, every initial tensor is identical across all arms.
Only raw command UTF-8 bytes enter the model, with the same fixed route for all
commands. Labels, mode, language, split, row identity and any memory state are not
model inputs.

| Arm | Training loss | Executed-label prediction |
| --- | --- | --- |
| `flat` | `0.5 * CE(flat operation)` | First argmax over the five operation logits |
| `flat_aux` | `0.5 * (CE(flat operation) + CE(mentioned operation))` | First argmax over the five operation logits |
| `factored` | `0.5 * (CE(execution intent) + CE(mentioned operation))` | NOOP if intent first-argmax is NO_EXECUTE; otherwise mentioned-operation first-argmax |

The primary comparison is **factored versus flat_aux**. Flat versus flat_aux is
a secondary control for the added supervision. All modes, including NOOP, have
a mentioned-operation training label. The flat operation plus that label carries
the same gold information as execution intent plus that label.

Every loss uses the same sample weights inherited from the executed-operation
label: 1 for a mutating instruction and 1/12 for a NOOP row. Each head's weighted
mean divides by the same sum of sample weights. The intent head does not receive
an additional binary-balancing change. There is no threshold search, confidence
abstention, gold correction or post-hoc seed selection.

The allocated and optimizer-owned parameter inventory is 9323 in every arm.
Active output rows are respectively 5, 9 and 6; unused rows must remain unchanged.
The allocated backbone plus loss-selected head counts are 9221, 9289 and 9238
(`backbone_plus_active_head_parameters`). These exclude only unused output rows;
they do not count every nonzero-gradient coordinate or establish compute savings.
The inherited byte model computes both route states and selects route 0, so
backbone allocation, loss connectivity and executed work are distinct. Equal
allocation does not erase the head differences. Loss geometry and the
two-stage decision rule are also part of the comparison. A positive result would
support this complete loss/decoding choice, not a causal claim about an internal
representation alone or an equal-effective-capacity theorem.

## Data and exposure boundary

| Split | Rows per model | Role |
| --- | ---: | --- |
| TRAIN | 64 | Exactly C354's training command texts and executed labels, augmented with intent/mention labels |
| REGRESSION | 64 | C354's exposed HOLDOUT; retained as regression evidence, not a new confirmation set |
| CONFIRMATION | 128 | Known action phrases in two new frames per language and speech mode; no fitting exposure |

Confirmation contains four mentioned operations, two languages, two existing
lexical variants, four speech modes and two new frames: `4*2*2*4*2 = 128`.
Each of the four executed operation classes has 8 examples; NOOP has 96.
Each language has 64 and each mode has 32. The fixture is authored prospectively
in `c355_command_data.py` without evaluating a fitted model during authoring.
All 256 texts must be unique and fit the unchanged 126-byte body limit.

DO requests an operation. NEGATED forbids or denies an instruction, QUOTED
mentions text, and QUESTION asks about the expression's meaning; the latter three
require NOOP for memory-operation selection. This scope does not answer those
questions or learn general authorization. Source, time, namespace and scope
permissions remain outside this selector.

Confirmation tests new surface frames with known operation phrases. It is an
authored, bounded generalization check, not a natural-language distribution sample.
The same examples recur across arms and seeds, so repeated evaluation rows are
not independent language samples. No frame or label is changed after a native fit
or after seeing confirmation performance.

## Fixed learning and evaluation work

Five fresh paired seeds are **355001..355005**. Each arm trains one new selector
per seed: 15 fits. Architecture remains width 16, two modules, two internal steps,
128 byte slots, fixed route 0, CPU float64 and uncompressed FOLD byte/core.
Each fit uses full-batch Adam for exactly 400 updates, learning rate 0.01, betas
0.9/0.999, epsilon 1e-8 and zero weight decay. There is no early stopping, clipping,
validation-based checkpoint choice or evaluation during fitting.

| Work | Registered total |
| --- | ---: |
| Initial-state audit constructions | 15 |
| Training constructions / complete-owner optimizers | 15 / 15 |
| Final JSON-state replay constructions | 15 |
| Total selector constructions | 45 |
| Optimizer updates / backward calls | 6000 / 6000 |
| Training row presentations | 384000 |
| Nonpadding training tokens | 17064000 |
| Direct final evaluations | 3840 rows |
| Final-state reload replay evaluations | 3840 rows |
| Inherited model loading/training | 0 / 0 |
| Memory-session trajectories | 0 |

Each model evaluates all three splits after its final update, with deterministic
first-argmax decoding. Strict final JSON reload must reproduce all eleven logits
within absolute maximum drift 1e-12 and all decoded labels exactly. Initial/final
state identity, inactive-row invariance, actual optimizer ownership and actual
forward/backward/update counts are recorded rather than inferred from a loop limit.

Synthetic software tests may exercise tiny artificial fits or explicitly labelled
zero-fit evidence. They are not this scientific cohort and cannot pass the default
native scientific verifier. No author/reviewer fits the registered 64 TRAIN rows.

## Primary comparison gate

For each seed and arm on CONFIRMATION, let `D` be correct DO examples across the
four operation classes and `N` be correct NOOP examples. The five-class macro
accuracy is exactly `(12*D + N)/480`. Compare the integer numerator, without
rounding floating-point percentages.

All three conditions must hold for a scientific PASS:

1. For each of the five seeds, factored's confirmation macro numerator is at least
   flat_aux's paired numerator.
2. The sum of factored's five numerators is strictly greater than flat_aux's sum.
3. Factored makes zero false mutating proposals on confirmation NOOP, in every seed.

This is a prospective comparative gate for C355. It does not revise C354's fixed
gate. If flat_aux is already perfect, equality supplies no strict improvement and
the comparison is a valid negative. A completed, well-formed FAIL is valid evidence,
not permission to repeat training, swap seeds or broaden the gate.

Separately report an absolute selector-readiness flag: all five factored models
must be correct on every REGRESSION and CONFIRMATION executed label. This flag
is not the comparative gate and does not establish memory integration, lifecycle
NOOP state preservation, production adoption or Gate F completion.

## Evidence, reporting and limits

Retain all training losses, full initial/final states, direct/replay logits and
actual predictions, exact dataset/manifest, per-seed and pooled confusion matrices,
language/mode/class breakdowns, work records and the reconstructed validation
summary. The independent saved verifier validates complete membership and order,
training boundaries, states, predictions, replay and integer gates from saved
evidence, with zero model construction and zero neural forwards.

Report both the comparative verdict and absolute correctness. Report false-NOOP
proposals as selector decisions; no memory operation is executed in C355. Any later
integration must still cover NOOP across lifecycle states and check observation
history, index, generation and adopted factors. Zero selector errors here cannot
stand in for that future runtime evidence.

Measure actual training/evaluation durations and exact artifact bytes. Separate
logical parameter bytes from JSON storage and process residency. Peak RAM/VRAM,
history cost, candidate scans, compression advantage and model speed superiority
are not measured claims of this experiment.

## Execution and next decision

The [execution registration](c355-execution-registration.md) fixes the source,
qualification, runtime, current tests, native worker ordering and publication
boundary. The existing versioned dispatcher remains the user-facing entry point.
Source review must pass before a separate activation; synchronization includes
the already published C354 acceptance in the same pull as this preparation.

If the primary comparison passes, the factored structure earns further bounded
integration work; absolute readiness determines whether language errors still need
to be addressed first. A negative keeps the typed operation reference and does
not justify an automatic longer fit or favorable seed choice. Flat/flat_aux and
per-component results remain diagnostic evidence for the next named design decision.
No result automatically registers C356, promotes Gate F or installs a mutation authority.
