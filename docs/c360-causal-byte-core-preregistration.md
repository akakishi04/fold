# C360 causal-byte fixed-core comparison preregistration

Date: 2026-12-11 Japan time. Revision **C360-R0**.
Stage **V5-F-CAUSAL-BYTE-CORE-COMPARISON**.
Experiment **C360-v5f-causal-byte-core-comparison**.

This registration follows [accepted C359](experiment-ledger-addendum-c359-acceptance.md)
and the [separate research decision](research-direction-after-c359.md).
No C360 registered-corpus neural fit or evaluation has occurred at authoring.
Activation requires independent review of re-fetched committed source and
all selected current software checks. See the [data contract](c360-data-contract.md)
and [native execution contract](c360-execution-registration.md).

## One question and comparison

Does adding the existing uncompressed fixed two-step FOLD core improve fresh
held-out byte NLL over both a same-width GRU and a slightly larger-capacity
GRU under identical sampled training windows and optimizer-update budgets?

C359 established a finite real-language learning control. C358 remains a valid
negative on its different command-frame task. Neither is changed or rerun.
C360 tests one specified core placement and recipe; it is not a search for an
architecture or a general verdict on all cores.

| Arm | Structure | Parameters | Logical parameter bytes | Logical Adam bytes |
| --- | --- | ---: | ---: | ---: |
| gru64 | embedding → causal GRU64 → norm → byte decoder | 58499 | 467992 | 936020 |
| core64 | embedding → causal GRU64 → two core updates → norm → byte decoder | 91971 | 735768 | 1471624 |
| gru88 | embedding → causal GRU88 → norm → byte decoder | 93011 | 744088 | 1488212 |

All values include every allocated trainable parameter. GRU controls have
nine parameter tensors; the core candidate has 22. Adam counts include two
float64 moment tensors and a float32 scalar step for each parameter tensor.
These are logical tensor sizes, not process RAM or serialized JSON sizes.
The width88 control has 1040 more parameters than the candidate. It controls
approximately for capacity, not exact parameter count, FLOPs, elapsed time,
activation memory or optimization difficulty.

The candidate uses immutable `HighPrecisionFixedRoutingCore` with
`LearnedCoreConfig(width=64, slots=1, modules=1, hidden_mult=2)`.
Each causal GRU position is flattened to a separate `[1,64]` context with a
zero working state. Two route-zero updates use the same context; the resulting
working state feeds LayerNorm and the byte decoder. There is no dormant
extra route, cross-position working-state transfer or document-state carry.
Only the original causal GRU state supports chunk continuation. Inputs never
include a target byte before it is predicted. Right padding cannot advance
the authoritative continuation state and is excluded from loss.

The existing core constructor samples float32 parameters, which are converted
to CPU float64 before any forward. All learned parameters, logits and moments
used for scientific work are float64. Global default dtype stays float32 for
Adam step scalars. No GPU, low-precision or optimizer fallback is allowed.

## Fixed data and exposure boundary

Use the same exact 4721645-byte WikiText-2 raw v1 archive as C359, SHA256
`ef7edb566e3e2b2d31b29c1fdb0c89a4cc683597484c3dc2517919c615435a11`.
Original TRAIN/DEV/TEST article partitions remain separate. Title removal,
body normalization, UTF-8 prefix boundaries and duplicate criteria are fixed
by the data contract. Full bodies are used only for mechanical source ranking
and duplicate audits; selected body prefixes are the model inputs.

| Collection | Articles | Selected byte targets | Windows | Targets including EOS | Role |
| --- | ---: | ---: | ---: | ---: | --- |
| TRAIN | 128 | 262144 | 2176 | 262272 | optimizer input |
| TRAIN_PROBE | 16 | 8192 | 80 | 8208 | trainability diagnostic |
| DEV | 16 | 8192 | 80 | 8208 | exposed descriptive stratum |
| TEST | 16 | 8192 | 80 | 8208 | new primary held-out stratum |

TRAIN uses 2048-byte prefixes. Probe, DEV and TEST use 512-byte prefixes.
Probe overlaps the first 16 selected TRAIN articles by design. TRAIN, probe
and DEV bytes match C359; DEV has already been exposed and never selects a
checkpoint, seed, budget or architecture. New TEST is the next 16 original
TEST articles, ranks 16:32 by full-body SHA256 then source ID, excluding the
exact 16 exposed C359 TEST source IDs. Source IDs and the exposure frontier
are fixed in the new manifest before model evaluation. The new TEST has been
mechanically parsed/hashed but not neurally scored during authoring/review.

Prepared `manifest.json`: 302128 bytes, SHA256
`715268f2866d3e05183b160efb351e0edfcc375accdca2f02e249ed1d4770f21`.
Prepared `documents.json`: 345022 bytes, SHA256
`082c6565c865da36d9cec68f1893b9cd7449eb17c9afd0d57091d1bd6be7046a`.
Prepared files and corpus bodies stay ignored/local. A local exact-hash C359
archive is reused if present, preserving the old cache. Acquisition is bounded
and happens before exclusive scientific attempt reservation. No alternate
data source or test-based example selection is permitted.

Bytes 0–255, PAD256, BOS257 and EOS258 form 259 output classes. Each excerpt
is represented as BOS + bytes for inputs and bytes + EOS for targets, cut into
aligned windows of at most 128 targets. Each window resets hidden state.
EOS means the end of a fixed excerpt, not a natural article ending. Report EOS
loss separately; only byte NLL decides the registered comparison.

## Paired initialization, fixed training and evaluation order

Seeds are **360001, 360002, 360003**. Each seed constructs three new owners
before fitting any of them. Copy the nine common candidate backbone tensors
into gru64 and verify exact equality plus independent storage across all
owners. Gru88 shares the seed only because its tensor shapes differ. No
accepted model weights or parent checkpoint is loaded.

Each of nine owners uses exactly 512 Adam updates, batch size8, window128,
learning rate0.003, betas(0.9,0.999), eps1e-8, weight_decay0, foreachFalse,
amsgradFalse, and gradient-norm clipping at1.0. No scheduler, early stopping,
checkpoint selection, data augmentation or extra update is allowed.

For each one-based step and slot, select the first eight SHA256 bytes of
`c360-window-v1|{seed}|{step}|{slot}` as an unsigned big-endian integer modulo
the ordered TRAIN window count. This gives identical batches across all
three arms within a seed. Fit orders rotate:

| Seed | First | Second | Third |
| --- | --- | --- | --- |
| 360001 | gru64 | core64 | gru88 |
| 360002 | core64 | gru88 | gru64 |
| 360003 | gru88 | gru64 | core64 |

The step256 finite JSON checkpoint saves model, complete Adam moments and
step scalars, RNG, history, next sample IDs, identities and measured work.
It is reloaded into the same model and optimizer and must reproduce exact
state, RNG and next batch. Resume causes no extra fit. Synthetic tests also
compare a fresh-object restored next update to uninterrupted training.

All nine final states are serialized and reread before any INITIAL or FINAL
split evaluation. Evaluate both phases in canonical seeds × arms × phases ×
splits order, with batch size8 and no gradients. INITIAL models load their
saved initial states; FINAL models retain the fitted frozen state. A separate
fresh model for each owner loads FINAL JSON and replays all three splits.
Require unchanged state, identical argmax labels and maximum raw-logit drift
at most1e-12. Publish whether raw bytes are identical and their hashes.
No subsequent optimizer updates are allowed after any evaluation.

## Metrics, fixed gates and statistical interpretation

For each byte target compute stable 259-class logsumexp minus its target
logit. Sum over byte positions and divide by byte count; document means do
not receive equal weight when their byte counts differ. Report nat/byte,
bits/byte, counts and per-document values. EOS has a separate denominator.
The TRAIN-only unigram adds one to each of259 classes and counts all selected
TRAIN bytes and one EOS per training excerpt. It never counts DEV or TEST.

Pool each arm's FINAL TEST loss by its byte counts over all three seeds.
Each arm then contains24576 evaluated byte decisions over the same8192 unique
TEST bytes. Seed repetition does not create more independent documents.
Report paired per-seed results and all four conditions below. **PASS requires
all four**; thresholds are fixed engineering gates, not significance tests.

1. Every one of the nine owners improves TRAIN_PROBE byte NLL from INITIAL
   by at least0.05 nats.
2. Every owner has TEST byte NLL strictly below the unigram, and each arm's
   pooled TEST NLL is at most0.95 times the unigram TEST NLL.
3. Pooled core64 TEST NLL is at most0.99 times pooled gru64 and at most0.99
   times pooled gru88 TEST NLL: at least1% relative improvement over both.
4. For each of the three paired seeds, core64 TEST NLL is no greater than
   either gru64 or gru88 TEST NLL.

Correct finite execution that misses any condition is a **valid negative**.
Keep all nine owners; do not remove a failed seed, extend training, change
width or learning rate, acquire more TEST articles or retry for a pass.
A trainability failure is reported as a confound of this fixed-recipe result,
not proof of a universal architecture defect. Source/runtime/data/nonfinite,
replay or evidence failures are **invalid execution** and require same-C
implementation review rather than reinterpretation of a scientific result.

## Work, local artifacts and measurement scope

The fixed sampler implies the following targets per arm; each row is used
by all three arms of that seed:

| Seed | Sampled windows | Byte targets | EOS targets | Padded positions |
| --- | ---: | ---: | ---: | ---: |
| 360001 | 4096 | 492032 | 252 | 32004 |
| 360002 | 4096 | 494848 | 230 | 29210 |
| 360003 | 4096 | 493568 | 240 | 30480 |

Across nine owners:36864 sampled windows,4441344 byte targets,2166 EOS
targets and275082 padded positions. Native observation checks actual work:
27 model constructions,9 optimizers,4608 training forwards/backwards/updates,
270 INITIAL forwards,270 FINAL forwards and270 replay forwards, totaling
**5418 neural forwards**. Actual immutable-core calls are3072 during training
plus180 each for INITIAL/FINAL/replay, totaling**3612**; controls have zero.
Initial plus FINAL evaluations contain443232 target decisions; replay221616.

Four main JSON records,9 midpoint checkpoints and54 raw-logit files form67
payloads. With artifact manifest and validation summary there are69 science
outputs. Raw logits contain918376704 bytes. Complete science output is bounded
to1536 MiB; the public validation summary is bounded to1 MiB. All raw logits,
checkpoints and corpus text remain local; public output contains bounded
aggregate/per-document evidence, identities, sizes and digests.

Report each owner's update-loop time, separate checkpoint time including
serialization/fsync/hash/reread/restore checks, direct evaluation/write/hash
time, replay forward/comparison time, total native science-phase time and
logical parameter/optimizer bytes. Final-state JSON I/O and other unassigned
bookkeeping are included in total science-phase time, not presented as an
isolated speed measurement. Record process-lifetime high-water RSS with its
source and availability. Samples occur before fitting, after each fit and
after evaluation/export. The final sample precedes saved-only reconstruction;
it is not the peak across the complete science child or independent verifier,
and is not isolated per-model peak memory. Rotating
fit order reduces a simple order confound but does not create a controlled
hardware throughput benchmark. Equal updates and near parameter counts do
not establish equal computation or total cost.

## Independent reconstruction, authorization and next decision

The saved-only verifier imports no model and performs no fitting or neural
forward. It reconstructs target order, all losses from complete local raw
logits, unigram, paired initialization records, sample schedules, checkpoint
schemas, counts and gates. Native source/runtime/data/output hashes, read
leases, process identities, actual work counters and final uncached rereads
bind those records to the registered execution. The child emits a compact
closed-receipt byte-count/hash marker. After child exit and closed-proof
validation, the parent emits the exact full science receipt once, including
its duration. This avoids interleaving worker-heartbeat text inside the long
public record and leaves every receipt field available for reconstruction.

Software tests use invented bytes or a completely replaced synthetic corpus.
Mechanical parsing/hashing of the exact corpus is permitted during authoring
and review; registered neural fitting/evaluation is reserved for the single
native invocation. Keep Q1, earlier accepted source and all attempt evidence.

A PASS supports this core's bounded quality improvement over both registered
controls, with separately measured extra cost. It does not establish efficient
production use, Shared Basis compression, hierarchy, long-context reasoning,
Japanese capability, general language understanding, learned natural stopping
or Gate F. Memory-write authorization remains independently confirmed.

After a valid result, close this comparison and choose the next separate
quality/cost or runtime question from its evidence. A negative does not ban
other core designs or Shared Basis hypotheses. Early GPU/runtime comparisons
remain planned as a separately reviewed bridge; they are not inferred from
this CPU reference result.

Scientific specification SHA256:
`97583f0af3334caacb2047c5a8e87655c79f1d7c0a6a189252b349442cd9982d`.
