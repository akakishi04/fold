# Research direction after accepted C359

Date: 2026-12-11 Japan time. This decision follows
[C359 ACCEPTED PASS](experiment-ledger-addendum-c359-acceptance.md).
It chooses the next bounded question; it is not a scientific result or an
execution registration. At this acceptance commit no experiment is active.

## What changed

C359 establishes that the causal byte-GRU and fixed training/evidence path can
learn the registered English excerpt task: TEST byte NLL 1.9747520584220475
versus TRAIN-only unigram 3.2398006669236894, a 39.0471% relative reduction.
All three trainability/baseline conditions pass. This provides a measured
control for testing a FOLD component on real language loss. It does not show
that a FOLD core helps; no core was present.

C358's valid negative remains intact. Its finite command-frame task and
fixed recipe did not support that tested core configuration, and one core
owner failed trainability. C359 does not overturn that result. It supplies a
different, explicit task on which a separate fixed comparison can be made.

## Selected next question: C360 design

Prepare a three-arm causal-byte comparison under equal sampled training
windows and equal optimizer updates:

| Arm | Structure | Parameters | Purpose |
| --- | --- | ---: | --- |
| gru64 | width64 causal GRU | 58499 | direct C359-style control |
| core64 | width64 GRU plus two fixed core updates per position | 91971 | proposed fixed FOLD component |
| gru88 | width88 causal GRU | 93011 | slightly larger capacity control |

The candidate uses the existing uncompressed HighPrecisionFixedRoutingCore,
with one slot, one module, hidden multiplier two and fixed route zero.
Every position starts its own zero working state and receives only that
position's causal GRU representation. The final working state feeds the
normalization/byte decoder. No core state crosses positions or documents.
The core adds all 33472 allocated parameters. The wide control has 1040 more
parameters than the candidate; this is an approximate capacity control,
not equality of computation, optimization difficulty or elapsed time.

Copy identical common initial backbone values into independently owned
candidate/control tensors. Pair all three arms by seed and sampled windows,
rotate fit order across seeds, fix 512 updates and freeze all final states
before any evaluation. The wide control has different tensor shapes and is
not claimed to share initial tensors. No old trained weights are loaded.

Use a new primary TEST block: next 16 eligible original TEST articles after
the 16 exposed C359 articles under the same full-body-hash ordering. Retain
the same bounded training prefixes and a descriptive, already exposed DEV.
Fix exact source identities and exclusion before neural scoring. Do not
reuse exposed C359 TEST as fresh confirmatory evidence, select examples on
loss, or retune after seeing C360 results.

The planned joint gate requires all nine fits to improve training-probe loss,
all arms to beat the unigram, the pooled core loss to beat both controls by at
least 1%, and no paired-seed core regression against either control. Exact
gates, data seals, workload and resource bounds belong in C360's separate
preregistration before execution. The 1% threshold is an engineering decision,
not a statistical significance claim.

## Resource interpretation and subsequent branches

Report parameter and optimizer bytes, actual core calls, update time,
checkpoint time, evaluation/replay time, complete local evidence size and
process-lifetime RSS with their measured scopes. If quality improves with
extra compute, record the tradeoff. Do not infer efficiency from quality or
from equal update counts. The fixed CPU float64 reference provides a basis
for a separately scoped GPU/runtime comparison after this question is judged.

A valid negative closes this fixed comparison. Do not add seeds, extend steps
or search widths to repair the registered result. Inspect the measured
trainability and quality/cost evidence to decide a new question. An invalid
execution permits repair of the same experiment's implementation/evidence,
not changing its scientific gates or silently retrying the scientific run.

Shared Basis compression, hierarchical state, alternative operators,
layer-local credit, longer context and Japanese/general language ability
remain separate hypotheses. Their value is not decided by this one core
comparison; compare each with a concrete suitable control. Avoid combining
all candidate mechanisms before individual effects and runtime costs can be
interpreted. Early resource evaluation remains part of the development path.

Gate F is still NOT PASSED. C351 remains deferred and unexecuted. Typed,
independently confirmed memory operations remain the reference; a language
model does not gain authority to update memory from passing an NLL test.

## Work required before one native invocation

Implement the new model/data/evidence/launcher and corruption tests, make the
registration reviewable in a remote commit, re-fetch the exact source, and
complete three independent post-authoring reviews plus the selected current
software tests and actual PowerShell parsing. Activation may change only the
three mutable controls. Preserve all accepted source, prior logs, Q1, native
folders and attempt markers. Sync acceptance with the next executable change
so the user needs no acceptance-only pull.
