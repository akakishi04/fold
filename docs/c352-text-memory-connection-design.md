# C352 prepared design: frozen text binding into correctable memory

Stage: **V5-F-TEXT-MEMORY-CONNECTION**.
State: **PREPARED / NOT ACTIVE / NOT EXECUTED**.
Required operational qualification: **C350-VERIFICATION-BASELINE-1**.

This document prepares a prospective experiment. It does not activate C352, issue a
user command, judge a result, or change any accepted historical experiment. C351 is
held unexecuted; its authoritative disposition belongs to the handoff. Gate F
remains NOT PASSED. A qualified execution boundary and independent review of the
final committed source are required before a C352 command can be issued.

## One question and fixed comparator

Can all five frozen C350 ordinary-CE models supply the values for a bounded
two-entity memory lifecycle from raw binding text, preserving the answers obtained
when the same frozen memory backend receives oracle semantic descriptors?

The single changed input is the semantic scalar in the Writer descriptor:

| Arm | Write path |
| --- | --- |
| Oracle reference | Registered typed value -> 5-D descriptor -> frozen C218 Writer -> accepted memory |
| Text candidate | Raw two-fact text -> frozen C350 full-256 argmax -> explicit descriptor adapter -> the same frozen Writer and memory |

The namespace role, operation kind, scope, source identity and observation time
remain explicit trusted metadata. The learned task is to bind the requested known
name to its value in the current textual observation. This is not arbitrary entity
discovery, free-form correction parsing, or learned operation selection.

No learning, optimizer, backward call, checkpoint modification, answer correction,
new acquisition policy, memory optimization or external data is introduced.

## Why this is a new connection

C218 learned from `[alpha_bit, beta_bit, semantic_scalar, nuisance1, nuisance2]`.
The factor and value were already explicit. C220/C221 composed the frozen memory
components; C222/C223 added withdrawal/scope and retained-request freshness.

C350 accepts byte prompts and returns 256 byte logits. Its internal variable named
`memory` is attention over the current prompt's GRU states, not a FOLD-R bank.
The new adapter makes actual C350 value predictions drive actual Writer decisions
and MemoryOps. A wrong supported value is written and scored; it is not repaired
from the source text or the scorer. A wrong Writer class drives its actual factor
and relation, subject to the unchanged MemoryOp preconditions.

Historical Gate B trainability and C350's accepted valid negative remain unchanged.
The roadmap's Gate F conditions are not expanded to require arbitrary-length NLP
or a speed win. This pilot also does not claim to complete those Gate F conditions.

## Frozen checkpoints and prospective sampling

C350 uses **all five `mean_ce` checkpoints**, seeds 350001 through 350005. The
`query_swap` candidate and successful-only seed subsets are not selected. All ten
states in the accepted C350 bundle are integrity-checked, but only the five
specified ordinary-CE models are instantiated for science.

All twelve accepted memory checkpoints are used through these three fixed stacks:

| Stack | Writer | Coverage | Selector | Reader |
| --- | ---: | ---: | ---: | ---: |
| 0 | 218001 | 219001 | 217001 | 216001 |
| 1 | 218002 | 219002 | 217002 | 216002 |
| 2 | 218003 | 219003 | 217003 | 216003 |

This index alignment is prospective sampling of three stacks, **not** the complete
81-combination memory cross tested historically. Every text model is paired with
every listed stack. There is no outcome-dependent checkpoint selection.

## Exact observation and adapter ABI

Each runtime observation contains only:

```text
Observation(text: str, names: tuple[str,str], source_id: str)
```

For example, `text="aa=0;bb=1"`, `names=("aa","bb")`. The adapter appends each of
the two declared names independently of any future question:

```text
aa=0;bb=1;aa=
aa=0;bb=1;bb=
```

This is one two-row forward at the write boundary. The model receives exact UTF-8
bytes, BOS257, EOS258 and PAD256 in 64 slots, with task0. Overflow is an error;
there is no truncation. The longest registered Japanese six-character prompt has
63 encoded tokens including BOS/EOS.

The output must be finite floating `[2,256]` logits. Use the full-vocabulary
argmax without masking classes. Only these ASCII byte codes are supported:

| Predicted character | Byte code | Descriptor scalar | Memory semantic class |
| --- | ---: | ---: | ---: |
| `0` | 48 | -1 | 0 |
| `1` | 49 | 0 | 1 |
| `2` | 50 | +1 | 2 |

The literal byte codes 0/1/2 are not digit characters and are rejected. Every other
full256 winner, including `3`, is recorded as `UNSUPPORTED_VALUE_BYTE`; no Writer
call or mutation is made for that slot. This is a scored semantic failure, not
permission to retry or insert the correct value.

The descriptor uses the trusted requested role and nuisance `(1,1)`:
`[1,0,scalar,1,1]` for alpha, `[0,1,scalar,1,1]` for beta. Frozen C218 Writer's actual
six-class argmax is decoded by its accepted `memory_op` function. An invalid
ASSERT/REPLACE precondition is recorded as an operation rejection, with no repair.
Only the accepted operation's exact logical precondition message is classified
that way (fresh-factor ASSERT, live-observed REPLACE/RETRACT, or observed-record
END_SCOPE conflict). Numeric, state, revision, unknown runtime and
malformed/nonfinite model-output errors propagate as execution defects.

## Fixed fixture and sequence

Primary: lengths2/3/4/5 × English/Japanese × two fact orders × six ordered distinct
pairs from values0/1/2 = **96 trajectories**. Names use only the `repeat` profile:
`a`/`b` or `甲`/`乙`, repeated by length. Shared-prefix/shared-suffix and additional
entities are not silently included in the claim.

Secondary: the same construction at length6 gives **24 original6 stress
trajectories**. This reports a known limitation separately; it neither overrides
the primary result nor declares C350's original6 generalization issue solved.
These fixtures are prospective composition probes, not a newly independent
language benchmark; their vocabulary and grammar overlap earlier work.

For initial values `(a,b)`, replacement is `(a,3-a-b)`. The beta value changes to
the third supported class; alpha remains an anchor. Both names are extracted at
both write events, including the unchanged anchor. The exact state sequence is:

1. Initial observation: extract both values, ASSERT both, query alpha and beta HOT.
2. Commit H1 to H2, publish the representation change, query both COMMITTED.
3. Only now construct and extract the replacement observation; REPLACE both,
   publish the changes, query both current values.
4. Trusted RETRACT beta, publish, query alpha and beta. Beta must suppress MISSING.
5. Trusted END_SCOPE project, publish, query both. Beta must suppress OUT_OF_SCOPE.

At each transition after the first snapshot, replay the two retained prior leases
through the unchanged C223 `RequestSession`. They must be rejected before any
Coverage/Selector/provider/bank/Reader work. There are ten fresh query slots and
eight stale attempts per trajectory. This uses explicit immutable-state
publication; it is not an answer cache, concurrency or distributed-state claim.

If both writes at a new observation boundary are rejected, the same immutable
state is conservatively published once to expire prior leases. This does not
insert an observed fact or advance the semantic/evidence clocks.

Replacement text is not inferred ahead of its write boundary. The initial HOT and
COMMITTED queries finish before replacement extraction. A two-row extraction is
shared across the three memory stacks for the same text model/event; there is no
speculative future-observation cache. Subsequent queries do not call the text
encoder or reread raw history.

## Exact work and observations

| Quantity | Registered count |
| --- | ---: |
| Text models / memory models | 5 / 12 |
| Oracle trajectories | 120 × 3 = 360 |
| Candidate trajectories | 120 × 5 × 3 = 1800 |
| Total trajectories | 2160 |
| Text forwards / rows | 1200 / 2400 |
| Writer slots | 8640 |
| Fresh query slots / stale attempts | 21600 / 17280 |
| Snapshot numerical reference reads | 21600 |
| New training / gradients / optimizers / checkpoint writes | 0 / 0 / 0 / 0 |

The numerical audit reads compare the actual reduced bank result with its full
reference after each snapshot; they are separate from query-time bank reads.
Actual model forward hooks measure each family's calls and rows. Unsupported
text bytes or suppression may reduce downstream call counts; these are recorded,
not relabelled as an incomplete run merely because a learned prediction is wrong.
The full inventory of queries and rejected writes must still be present.

Each text extraction also has a separate write-local forward hook. Its actual
one-call/two-row record must reconcile with the whole-evaluation text hook. An
extra encoder call during a query therefore fails verification rather than being
hidden behind an asserted zero. Saved per-world call counts are independently
recomputed from the actual adopted operations and query/stale traces.

This pilot does not measure total memory cost, peak RAM/VRAM, cold-start latency or
speed superiority. Warm raw replay is absent by construction and is disclosed as
a property of this bounded runtime path, not a long-history scaling measurement
or a measurement of every process-level file read. The saved zero claim is checked
as an exact integer, together with the two write-boundary receipts, whole-run
forward accounting and query traces that carry only fixed query identities.

## Prospective outcome and verification

The prepared primary criterion is exact preservation on every primary trajectory:
four correct learned writes, ten correct answer/coverage decisions, eight stale
rejections, numerical-reference agreement and observed-only provenance. The oracle
reference must also satisfy all registered trajectories. Scores are retained for
each text seed, memory stack, language and length. Stress outcomes are reported
separately and never rescue or replace a primary outcome.

This strict criterion belongs to this small prepared pilot, not a retroactive
change to Gate B, C350, or the roadmap. A complete semantic miss is a valid negative.
Missing rows, malformed outputs, changed inputs, invalid fingerprints or unprotected
dependencies are execution defects. No threshold adjustment follows an outcome.

Fresh saved verification reconstructs the discrete lifecycle from the actual
adopted Writer classes, never from the scorer's correct values. It checks each
operation's trusted envelope and logical precondition, exact live record inventory,
source ID and observed provenance revision/time, tombstones, ended scopes,
semantic/evidence/storage clocks, committed placement, exported bindings and
export clock. Every live record must be observed; checking only an export that
already filters assumed records is insufficient. A separate scalar calculation
of the fixed C216 numeric registry checks that the recorded reduced and full
vectors both represent those actual records. Query execution and work counts
must agree with the saved Coverage class, selected port and actual provider gate.

A wrong supported value, wrong Writer factor, logical operation rejection, or
wrong Coverage/Selector/Reader class can still form a valid negative trajectory.
A forged source, assumed record, missing record, impossible clock or inconsistent
trace is invalid saved evidence. The replay makes no neural calls and does not
repeat any accepted training or historical scientific execution.

Software tests use explicit toy predictors and the real accepted memory runtime.
The toy parser is confined to tests. No native C350 or historical memory checkpoint
was available or executed during authoring; toy PASS is not native evidence.

The future executor must first qualify the operational baseline, protect all actual
direct/lazy source dependencies, verify accepted parent artifacts and retain their
hashes, then verify the full committed implementation independently. This science
library intentionally has no user CLI or launcher. Its caller owns authorization,
HEAD/branch checks, locks, process supervision and final protection rereads.

## Inputs and immutable loaders

| Input | SHA256 |
| --- | --- |
| C350 `science/summary.json` | `aab3c8e03228b60167ea8a7f06a13584bc7bafb5d5173ee92aa26b3914a44b95` |
| C223 `summary.json` | `1b08cf76a1c233ce849f2b7fe81dbb7fa44120e59a75b32e2f42c4ebccdad2ca` |
| C218 `writer-checkpoints.pt` | `3313bb507527b7e4798333c8b8c7f1e0e2ea2f9f2cd513060b505184c87d5c9d` |
| C219 `coverage-checkpoints.pt` | `1ba50ab3b621b75a0b5c0528f2eb03c6f11e8a0000122563357709d386cee0a1` |
| C217 `selector-checkpoints.pt` | `ab8892e6562a4801a30fea853fdbc712d69d9c5077e32c0b8fab6e555fead215` |
| C216 `reader-checkpoints.pt` | `bf96cf6cec13bfdb9c71e374b0e11dd104365add1c5947f2123f4e4ea9f051af` |

C350 scientific execution is `5ace50aa451bca94f37e4b6438285b66c8b591a6`;
C223 is `cdcc1d4211a149003f44dbdbd18a7e5367c013ab`. The C350 summary binds
`trained-models.pt` and `training-traces.json` by artifact name, bytes and SHA256.
The public C350 console supplies the summary hash; do not invent a bundle hash
that was not printed. Native loading records the exact bound bundle hash.

`load_native_models` hashes both accepted summaries before using them, verifies
the entire inherited972-source C350 closure plus new OWN/direct dependencies,
uses `C350.load_states`, checks all ten stored state hashes against accepted trace
fingerprints, and uses `C350.make_model(seed, C324.context()[-1])` for the five
registered states. The actual C324 dependency checker checks the model/context.

Memory restoration uses C220 `restore_writer_models`, `restore_coverage_models`,
`restore_selector_models`, `restore_reader_models`, including their exact schemas,
seed tuples, configurations and accepted final model fingerprints. The accepted
C223 input map resolves the inherited checkpoint files and C219 summary. No old
`run`, training, parent preflight or scientific evaluation is invoked. The query
factory is C221 `request_for`; leases are the unchanged production implementation
accepted by C223. Missing local artifacts block execution rather than trigger a
historical training rerun or a network replacement.

## Outputs and API for the future executor

`evaluate(text_models, stacks)` returns a complete bundle. `save_outputs` writes an
exclusive new output directory; `verify_outputs` rehashes it and reconstructs the
saved discrete scoring without any model/checkpoint forward.

| File | Content |
| --- | --- |
| `connection-plan.json` | Exact cases, cohort, ABI, parent identities, prospective criteria and work |
| `text-bindings.json` | Both write-boundary predictions, prompts/input hashes and measured text work |
| `lifecycle-results.json` | Actual adopted Writer classes/operations, states, query and stale traces, scores |
| `component-fingerprints.json` | Before/after frozen identities and actual forward-hook counters |
| `validation-summary.json` | Full counts, per-seed/stack/language/length results, primary and stress separation |

The enclosing qualified executor must add the execution identity, protected source
and artifact receipts, test evidence and final reread records. These five science
files alone are not an execution-validity attestation or activation authority.
