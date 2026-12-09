# C354 preregistration: learned commands for the bounded text-memory session

Stage: **V5-F-TEXT-MEMORY-COMMANDS**.
Experiment: **C354-v5f-text-memory-commands**. Revision: **C354-R0**.
State at authoring: **PREPARED / NOT ACTIVE / NOT EXECUTED**.
The authoritative handoff controls activation after independent review of the
complete committed source. This document contains no native scientific result.

## Research decision and one question

The user explicitly requested the next development step after C353 acceptance.
The next decision is whether a learned selector can replace one remaining trusted
field, the operation kind, at a bounded command interface:

> Can command text alone select ASSERT, REPLACE, RETRACT, END_SCOPE or NOOP and
> drive the unchanged text-memory session with the same actual operations, state,
> answers and provenance as an independently executed oracle-kind comparator,
> including refusing mutation when an operation is negated, quoted or questioned?

C352 established the frozen value-extraction-to-memory connection. C353 established
bounded session persistence. Neither learned operation kind: C218's Writer predicts
factor/relation classes from a structured descriptor, C220 records operation kind
as oracle, and C352/C353 receive the initial/replacement phase or explicit control
call from their caller. This experiment removes that operation-kind input from
the candidate path while retaining the other trusted fields explicitly.

A strict PASS would support the new command adapter within this finite interface.
A complete valid negative would retain the explicit typed operation interface
and identify the measured command-selection or integration limit. Neither outcome
automatically starts another loss variant, increases training, changes the gate or
registers a further C number. C350's valid negative, C352/C353 bounded acceptances,
C351's deferred status and Gate F NOT PASSED remain unchanged.

## Changed and held fixed

| Item | C354 treatment |
| --- | --- |
| New learned component | A command-kind selector receiving only UTF-8 command text |
| New runtime adapter | Its actual predicted class calls the existing C353 session API |
| Runtime input envelope | Separate command text and an unchanged two-fact Observation payload, with trusted source and offered time |
| Comparator | Oracle-kind dispatch on an independently executed session with the same frozen components and payloads |
| New selector seeds | All five seeds 354001 through 354005 |
| Existing text models | All five accepted C350 mean_ce seeds 350001 through 350005, unchanged |
| Seed pairing | Index-aligned selector/text seeds; all three fixed memory stacks for each pair |
| Memory models | The same twelve frozen Writer/Coverage/Selector/Reader models in three fixed stacks |
| Memory cases | All 120 unchanged C352 cases: 96 primary and 24 original6 stress |
| Trusted metadata | Known names/roles, beta/project control target, scope authorization, source identity and observation time |
| Value adapter | Unchanged full 256-class argmax, ASCII 48/49/50 mapped to -1/0/+1; other winners rejected without repair |
| Numerical and session implementation | Unchanged accepted C353 and underlying memory reference |
| Accepted model training or weight writes | Zero |

The five new selector/text pairs are not the full 25-pair cross-product. No seed
is chosen after seeing its behavior. An operation classifier is added to the
existing FOLD architecture; this experiment does not compare FOLD with a GRU-only
baseline or establish an advantage attributable to the shared core.

## Authored command data and held-out composition

The fixture has exactly **128 authored command strings**:

`4 referenced operations × 2 languages × 2 lexical variants × 4 speech modes × 2 frames`.

The modes are DO, NEGATED, QUOTED and QUESTION. DO targets its referenced operation;
the other three target NOOP. Thus the same action phrase occurs in instructions,
prohibitions, quoted descriptions and questions about its meaning. A keyword's
presence alone is insufficient to determine the target. Question templates ask
what a quoted phrase means; they do not use ambiguous polite action requests such
as "Would you ...?". NOOP means no memory mutation, not that the system answers
the question or otherwise implements a conversational response.

TRAIN contains rows where `lexical_variant == frame`; HOLDOUT contains the other
combinations. Each verb variant, frame, language and mode is represented in TRAIN,
but the held combinations are absent. This is compositional transfer inside an
authored finite grammar, not unseen-vocabulary or general-language competence.

| Per split | Count |
| --- | ---: |
| Command strings | 64 |
| ASSERT / REPLACE / RETRACT / END_SCOPE | 4 each |
| NOOP | 48 |
| English / Japanese | 32 each |
| DO / NEGATED / QUOTED / QUESTION | 16 each |
| Nonpadding UTF-8 input tokens, including BOS/EOS | 2844 |

| Canonical data identity | SHA256 |
| --- | --- |
| All 128 rows | `fdf7a974c6d9b09b67c783dc79cd42a252a6fa099047047c803776436030a838` |
| TRAIN rows | `ef7a491f9db92ad585dc3ae4e6be84fec29dcc7bb94c9c2a2635cc76d1a77ee5` |
| HOLDOUT rows | `df3a204de42a0ed033b2a4d1e4d0085f3c962076a1ace4fe28514fc313b1649b` |

Rows retain IDs and generation metadata for audit only. None of the ID, split,
language tag, lexical-variant index, mode, frame or expected label enters the
runtime model. The model receives the command text's bytes alone. The longest
authored command is 69 UTF-8 bytes; the interface permits at most 126 bytes.
Empty, malformed or oversized inputs are rejected without truncation.

## Selector architecture and fixed training budget

The selector uses the existing `ShortByteLanguageModel`: width 16, two core modules,
two internal steps and 128 input slots. A five-class decoder replaces the decoder
on this new model instance only. The class order is ASSERT, REPLACE, RETRACT,
END_SCOPE, NOOP. There are **9221 trainable parameters**. Input is BOS, raw UTF-8
bytes, EOS and PAD; task route is the same constant for every command. CPU float64
and two intra-op threads are used. Existing text models keep their separate,
unchanged 64-slot value-extraction contract.

Each of the five fresh seeds receives exactly 400 full-batch Adam updates over
its 64 TRAIN commands. Learning rate is 0.01, betas are 0.9/0.999, epsilon is
1e-8 and weight decay is zero. There is no gradient clipping or adaptive stopping.
Weighted cross-entropy uses weights `[1, 1, 1, 1, 1/12]`, giving the same total
weight to each class despite the NOOP count. The training function receives only
TRAIN texts and class targets. It has no held-out evaluation argument.

The final 400-step model is the sole evaluated checkpoint. No intermediate
checkpoint selection, held-out tuning, seed selection or additional fit is allowed.
Record actual training forwards, backward calls, optimizer steps, row/token
presentations, losses and initial/final state fingerprints.

| New selector training work | Per seed | All five seeds |
| --- | ---: | ---: |
| Optimizer updates / forwards / backward calls | 400 each | 2000 each |
| Row presentations | 25600 | 128000 |
| Nonpadding token presentations | 1137600 | 5688000 |

Evaluate all 128 commands for each final model, giving **640 direct evaluation
rows**. Save the five complete final states in the declared JSON checkpoint and
strictly reload them for the same **640-row replay**, with finite logits and the
registered 1e-12 replay tolerance. These are evaluation and checkpoint checks,
not additional training or 1280 independent language examples. TRAIN accuracy is
reported as fitting; the held-out command criterion is evaluated separately for
every seed, language, class and speech mode.

## Runtime causal boundary

The candidate dispatcher accepts a Message with `command_text`, an Observation
and an offered evidence time. All classes carry the same valid two-fact payload
ABI, including NOOP and control commands. Payload presence does not encode the
class. The selector sees none of that payload, the session state, source, time,
expected operation or sequence position. Its actual finite five-class argmax is
the only input that chooses the candidate operation.

ASSERT and REPLACE invoke the unchanged session's two-role observation path with
the predicted phase. RETRACT addresses the trusted beta/project target; END_SCOPE
addresses the trusted project scope. NOOP preserves the session. COMMIT is explicit
runtime maintenance and is not a learned command label. Names, command/payload
framing and scope/target authorization are not learned by this experiment.

An incorrect well-formed prediction must execute its proposed supported operation
or encounter a declared semantic precondition rejection. It must not be corrected
from the expected label, redirected to the oracle, replaced with a gold value or
retried with another operation. Wrong writes, false mutation and logical rejection
remain visible in the scientific record. Malformed model outputs or unexpected
runtime/numerical exceptions remain execution errors.

Candidate and oracle run independently from separate initial sessions, using the
same frozen weights. Both actually perform their text extraction and memory calls;
one arm does not borrow extracted values, operation results or state from the
other. Gold answers are used only by scoring. The oracle's explicit operation-kind
input is isolated in its comparator entry point and is never a candidate fallback.

## Fixed trajectory workload and request guards

Five index-aligned selector/text pairs, three memory stacks and 120 cases produce
**1800 candidate/oracle trajectory pairs**. All 64 held-out command strings are
assigned prospectively and evenly within their label/language categories across
the cases; assignment is independent of model output.

Each arm receives eight command messages: four DO mutations and four NOOP messages.
The initial two-fact payload is offered before the replacement message; the
replacement payload becomes available only when that message arrives. Offered
message times are `1 + 3 * command_index`, reserving time for both role writes.

| Step | Offered operation or maintenance | State checkpoint label |
| --- | --- | --- |
| 1 | NOOP | noop_empty |
| 2 | ASSERT | asserted |
| 3 | Explicit COMMIT maintenance | committed |
| 4 | NOOP | noop_committed |
| 5 | REPLACE | replaced |
| 6 | NOOP | noop_replaced |
| 7 | RETRACT | retracted |
| 8 | END_SCOPE | ended |
| 9 | NOOP | noop_ended |

Every step first binds one request for each role, performs its actual operation,
then probes those two prebound requests and makes two fresh current queries.
The prebound request expectation follows actual request-owner generation: a
changed generation must reject it as STALE before downstream work; an unchanged
generation leaves it CURRENT and executable. The new run does not relabel every
probe stale merely because a step was attempted.

| Integrated work | Count |
| --- | ---: |
| Candidate command predictions | 14400 |
| Oracle command dispatches | 14400 |
| Explicit commits across both arms | 3600 |
| Post-step states across both arms | 32400 |
| Fresh current query decisions | 64800 |
| Prebound request probes | 64800 |
| Session checkpoint restorations | 0 |

Correct NOOP must preserve the full state, checkpoint digest, observation index,
session work counters and request generation, with no downstream text/Writer/
Coverage/Selector/Reader forward during dispatch. The subsequent CURRENT request
probes and fresh queries are separately counted work; zero NOOP-dispatch forwards
does not mean the entire surrounding measurement step performs no inference.

## Fixed criterion and scientific interpretation

The command adapter passes only if the complete registered cohort satisfies all
of the following, without excluding a seed, language, case, mode or trajectory:

- Every held-out command is classified correctly for every new selector seed.
- Every command actually offered to a candidate trajectory selects its expected
  operation, including every negated, quoted and question NOOP.
- Candidate and oracle agree at every step on actual operations and their
  outcomes, complete session state, provenance, retained observations/index,
  current answers and coverage. Numerical reference agreement retains 1e-10.
- Every NOOP has no false mutation and no downstream model forward during its
  dispatch, and the measured request-freshness guards follow actual generation.
- Frozen model fingerprints remain unchanged, final selector checkpoint replay
  agrees, and the complete registered execution/accounting evidence is valid.

Report original value/Writer/memory semantic accuracy separately for primary and
original6 stress. Agreement with an oracle-kind arm cannot turn a shared wrong
value prediction into correct language understanding. The original6 workload is
the unchanged C352 subset and cannot repair C350's broader valid-negative gate.

A complete well-formed command, operation or state mismatch is a valid negative.
Missing evidence, incomplete work, malformed outputs, source/runtime/input drift,
invalid receipts, unexpected exceptions or failed protection are INVALID / RETRY
SAME C354. Do not relax a scientific criterion to handle an execution defect.

## Artifacts, resource accounting and limits

Retain these eight science files in the unique native run folder:

1. `command-plan.json`
2. `command-dataset.json`
3. `selector-training.json`
4. `selector-models.json`
5. `command-evaluations.json`
6. `command-trajectories.json`
7. `command-components.json`
8. `validation-summary.json`

Record actual per-family model work, prebound-probe versus fresh-query work,
checkpoint/data/output bytes and explicitly bounded phase durations. Keep raw
observations, indices, provenance and validation records visible in storage
accounting. Their overlapping representations are not disjoint resident memory.
Diagnostic artifacts are not the model's live state, and nested timing intervals
must not be summed as total launcher wall time. Peak RAM/VRAM, candidate-scan
counts and a controlled full-history cost comparison are not measured here.

The unchanged C353 checkpoint does not include the new raw control text or the
command selector's identity/binding. C354 does not claim persisted command-adapter
semantics, fresh-process command continuation, durable latest-version enforcement,
crash/fsync durability, concurrency or distributed ownership. It also does not
establish arbitrary-name or free-form-language parsing, automatic scope/source/time
inference, compression or speed superiority, production adoption or Gate F.

## Execution boundary and next decision

The additive [execution registration](c354-execution-registration.md) fixes the
exact manifests, ordered current test IDs, input descriptors, source pin map,
supervised phase sequence and final evidence protection before activation.
The current plan uses eight test modules; its exact loader-derived counts and
ordered IDs are recorded there. Reuse Q1's accepted 7010 historical and 80 shared
tests without rerunning or representing them as newly executed C354 tests.

C354 introduces 14 new paths. Together with the 15 existing post-Q1 additions,
the declared addition set has 29 paths; including the three original C352
unqualified consumer files gives 32 explicit consumer pins. Exact path/blob
equality and complete tracked-module origin coverage remain mandatory; these
counts cannot substitute for the actual closure audit. Accepted source, tests,
launchers, registrations, publication logs and native attempts remain unchanged.

Publish PREPARED source, independently review freshly retrieved committed bytes,
then change only mutable controls to activate C354 after review PASS. Retain
strict source-byte policy, native runtime identity, protected reads and final
uncached rechecks. Preflight skips perform no science or log publication.
Publication-only failure transports the retained closed log without rerunning.

After the user reports completion, retrieve remote console evidence before any
formal verdict. A strict PASS supports retaining this bounded learned operation
adapter; a valid negative retains the explicit typed operation interface. Record
the specific limitation and decision without an automatic follow-on experiment.
Repository synchronization for this preparation also brings down the prior
acceptance documentation; it is not a separate user task.
