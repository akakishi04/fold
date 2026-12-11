# C359-R0 preregistration — causal byte learning on real document excerpts

Date: 2026-12-11 Japan time.
Stage: **V5-F-CAUSAL-BYTE-BASELINE**.
Experiment: **C359-v5f-causal-byte-baseline**, revision **C359-R0**.
State: **PREPARED / NOT ACTIVE** until independent review of committed source
passes and the authoritative handoff activates the reviewed implementation.

## Question and decision

Can a small causal GRU, trained with a fixed budget on real English article
excerpts, beat a TRAIN-only byte-frequency reference on held-out documents?

This establishes a language-learning control and its evaluation machinery.
It does not compare a FOLD core, Shared Basis, a hierarchy, memory banks or
an alternative credit-assignment rule. Those are separate interventions after
this foundation. C358 remains an accepted valid negative and is not retried.
The [post-C358 decision](research-direction-after-c358.md) motivates this step.

**PASS** supports this bounded learning baseline and reuse of its data/I/O
contract for a separately registered comparison. **Valid FAIL** does not
support the registered learning recipe. Do not change seeds, excerpts, steps
or the deciding metric to obtain a PASS. Diagnose the saved result and make
the next research decision explicitly. An integrity failure is INVALID and
requires same-C recovery before scientific interpretation.

Neither outcome passes Gate F, establishes general language ability, permits
automatic memory writes or changes C351's deferred unexecuted status.
The typed and independently confirmed C352/C353 memory reference remains.

## Data: finite, attributed and document-disjoint

The [data contract](c359-data-contract.md) fixes WikiText-2 raw v1, its exact
4,721,645-byte ZIP and SHA256, the immutable download endpoint, member hashes,
article-boundary parser, source metadata and duplicate audits. No additional
dataset library is installed. Failed acquisition stops before reserving a
scientific attempt. There is no alternate dataset or silent URL fallback.

The original TRAIN / validation / TEST article splits are kept. The verified
source contains 600 / 60 / 60 articles. Sort articles within each original
split by their body hash, then retain a fixed number of bounded prefixes.
The article title is provenance, not a model input feature. The model receives
only the selected text bytes and the explicit sequence tokens.

| Collection | Articles | Maximum UTF-8 bytes per excerpt | Registered bytes | Windows | Prediction targets |
| --- | ---: | ---: | ---: | ---: | ---: |
| TRAIN | 128 | 2048 | 262144 | 2176 | 262272 |
| TRAIN_PROBE | first 16 selected TRAIN articles | 512 | 8192 | 80 | 8208 |
| DEV | 16 original validation articles | 512 | 8192 | 80 | 8208 |
| TEST | 16 original test articles | 512 | 8192 | 80 | 8208 |

These counts are data-processing results, obtained without constructing,
fitting or evaluating a model on the registered corpus. Selected prefixes
end at UTF-8 boundaries. Every excerpt has one EOS target. EOS means the end
of the registered excerpt, including truncated prefixes, not necessarily
the end of the original Wikipedia article.

All source articles are checked for cross-split title, raw, body and
ASCII-case/whitespace-normalized exact duplicates. ASCII word 5-gram sets
are checked for Jaccard or containment at least 0.8; selected prefixes are
checked too. Passing these mechanical checks does not prove semantic or
topic independence. TRAIN_PROBE intentionally overlaps TRAIN and is never
called a holdout. DEV and TEST do not supply training bytes, frequencies,
checkpoint selection or additional features.

The fixed source card declares CC-BY-SA-3.0 and GFDL in its metadata while
its licensing prose links CC-BY-SA-4.0. The data contract records this upstream
inconsistency and the original attribution. Dataset bodies, token arrays,
checkpoints and raw logits remain local; this repository does not redistribute
the corpus or claim that the source's inconsistent license text was resolved.

## Causal I/O and context contract

Use raw UTF-8 byte IDs 0 through 255, PAD=256, BOS=257 and EOS=258.
For each excerpt, construct `tokens = [BOS] + bytes + [EOS]`.
At offsets 0, 128, 256, ... use at most 128 input tokens and their shifted
next-token labels. The last window is shorter when necessary. Each target
position appears exactly once during a complete evaluation.

The GRU state starts at zero for **every window** during training and
evaluation. It does not carry information from another window or article.
For a noninitial window, the first input is the byte just before that
window's first target. This is a bounded-context reference, not a stateful
long-document experiment. The implementation also tests causal incremental
forward correctness, but this registration does not use cross-window state.

Right padding supplies PAD input and ignored `-100` targets; valid lengths
exclude it from recurrent state and loss. Training cross-entropy is summed
over valid targets and divided by their count in the actual minibatch.
The model must never receive future target bytes as input at an earlier
prediction position. BOS/PAD are never correct target labels.

The decoder has **259** output classes. Their probability mass is included
in every loss calculation, including predictions of PAD/BOS. The uniform
reference would therefore be `log(259)` nats, not `log(256)`.

## Model, initialization and fixed fit budget

One model family only: byte embedding width 64, one unidirectional GRU layer
of width 64, LayerNorm and a 259-class linear decoder. Dropout is zero.
All 58499 stored parameters, including unused input embedding rows, are
counted. No existing checkpoint, FOLD core, retrieval or memory session is used.

| Item | Fixed value |
| --- | --- |
| Seeds | 359001, 359002, 359003 |
| Runtime | CPU, float64 model/math, two threads, deterministic algorithms |
| Updates | 512 per seed, 1536 total |
| Minibatch | 8 windows, each at most 128 valid targets |
| Sampling | deterministic counter-hash sampling with replacement |
| Adam | lr 0.003, betas (0.9, 0.999), eps 1e-8, weight decay 0 |
| Adam execution | foreach=False, amsgrad=False |
| Gradient clipping | global norm 1.0, nonfinite gradients rejected |
| Checkpoint | after update 256, strict save/read/restore to the same fit owner |
| Selected model | update 512 only; no best-DEV checkpoint |

For seed `s`, update `u` in 1..512 and minibatch slot `j` in 0..7,
hash the ASCII string `c359-window-v1|s|u|j` with SHA256, interpret its first
eight bytes as an unsigned big-endian integer, then take the remainder modulo
2176. The resulting index selects the ordered TRAIN window. The independent
saved verifier reconstructs every batch from this formula. No external
sampler entropy or held-out data is used.

There are 12288 sampled training windows. Record actual valid byte targets,
EOS targets and padded positions instead of equating 12288 × 128 with actual
training bytes. The 128th-byte-aligned excerpts produce one short EOS-only
window per article; its loss contributes one target, not 128.

Checkpoint evidence contains exact model tensors, Adam moments and step
scalars, Torch RNG, schedule cursor, source/data/configuration identities,
the completed history and the next planned batch. Restore all of them and
continue the remaining 256 updates. No extra update or exploratory fit is
allowed. Software fixtures separately compare resumed and uninterrupted
next updates on artificial data; native checkpoint round-trip evidence is
reported for what it checks and is not described as a second full fit.

## Evaluation and deciding conditions

Freeze all three final states before evaluating held-out outcomes. Evaluate
saved INITIAL and FINAL models on TRAIN_PROBE, DEV and TEST. No training,
model choice or parameter change follows TEST inspection. DEV is diagnostic
in this first registration; it does not select a checkpoint or a recipe.

The frequency control counts bytes in the selected TRAIN excerpts and one
EOS per TRAIN excerpt, adds one count to each of the 259 classes, and
normalizes over all 259 classes. It uses no TRAIN_PROBE-specific boundary,
DEV or TEST frequency. This is a weak, explicit context-free reference;
beating it does not establish superiority over other neural language models.

The primary metric is token-weighted **TEST byte negative log likelihood**
in nats per raw byte, excluding EOS. Report bits per byte, EOS NLL, all
document-level counts and losses, each seed and the seed-pooled result.
Do not mix EOS loss into byte NLL or average documents without byte weights.

All three conditions are required for PASS:

1. Every seed improves TRAIN_PROBE byte NLL over its saved INITIAL model by
   at least **0.05 nats per byte**.
2. Pooled FINAL TEST byte NLL is at least **5% lower** than the TRAIN-only
   unigram TEST byte NLL: `final <= 0.95 * unigram`.
3. Every individual seed has strictly lower TEST byte NLL than the unigram.

These are prospectively chosen engineering decision thresholds, not a
statistical-significance claim. Repeated bytes, related articles and seeds
are not independent samples of a general language population. There is
no confidence claim based on treating every byte as an independent trial.

Poor but finite learning is a valid negative. Missing outputs, nonfinite
math, changed data/source, wrong work counts or failed save/replay checks
make execution invalid, irrespective of the apparent NLL improvement.

## Saved evidence, work and resources

Save full INITIAL/FINAL tensors, every training loss/batch/target count,
the midpoint checkpoints and raw evaluation logits locally. Each raw logit
file is a shape-bound little-endian float64 array, one row per valid target,
259 columns. The 18 fixed evaluation files total **306125568 bytes**.
Do not print these arrays or dataset bodies to the public console.

Reload each FINAL JSON state into a new model and repeat all three evaluation
collections. Require identical decoded argmax labels, unchanged model state,
and maximum raw-logit difference at most 1e-12. Replay logits need not be
stored a second time. Record the actual difference and work.

There are nine model constructions, three Adam optimizers and exactly 1536
updates. Initial evaluation, final evaluation and final replay each make
90 forwards and 73872 target decisions. Training makes 1536 forwards and
backwards. Total registered neural forwards are 1806. The separate saved
verifier constructs no model and performs no neural forward.

The independent verifier reconstructs each batch schedule and all NLL values
from the complete logits, checks source/data/checkpoint bindings and recomputes
the fixed gates. It does not trust an exported logsumexp or a success flag.
All outputs are bound by exact byte lengths and SHA256. The science output
directory is bounded at 512 MiB; the public scientific summary at 1 MiB.

Report 467992 logical parameter bytes and 936020 Adam tensor-state bytes per
owner, serialized checkpoint/JSON/logit bytes, actual target counts and measured
work. Timed components are training updates with finite checks, direct evaluation
with raw-logit writing/hashing, and replay forwards with saved-logit comparison.
Checkpoint I/O and JSON reading/restoration have no separate timer; their cost
is included in the native science-phase elapsed time. Training time excludes
model construction, checkpoint I/O and evaluation. Process RSS is lifetime
cumulative, not an isolated model peak. No GPU/VRAM or general speed claim is made.

## Execution, review and retention

The [execution contract](c359-execution-registration.md) defines Q1 reuse,
source protection, bounded data preparation, current software contracts,
one-attempt reservation, process evidence, native read leases, independent
saved verification and final uncached rereads. Earlier accepted source and
tests remain unchanged. No historical scientific run or Q1 requalification
is requested.

All new software checks use explicitly artificial examples. They may fit
tiny fixtures to test causality, padding, checkpoint continuation, counter
sampling and evidence rejection; they do not fit or score the registered
WikiText excerpts. After authoring, re-fetch the committed GitHub bytes,
run the selected software checks and complete independent review before
activation. Only README, readiness and the authoritative handoff may change
between the reviewed source and its activated invocation.

Keep the data cache, native attempt marker, raw logits, model states,
checkpoint, all proof files and the Q1 certificate. Publish only the closed
console log and publication metadata using the existing mechanism.
