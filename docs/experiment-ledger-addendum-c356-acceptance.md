# C356 — Training frame transfer

2026-12-10 Japan time · V5-F-COMMAND-FRAME-TRANSFER · C356-R0

**ACCEPTED VALID NEGATIVE.** The native comparison is valid. Only one
of the five [preregistered conditions](c356-command-frame-transfer-preregistration.md)
passes. Replacing half the texts reduced false proposals but lost correct
instructions and earlier combinations. Retain neither arm for unattended
writes. The [independent approval interface](confirmed-memory-commands.md)
remains available for experiments. Gate F stays open and C351 stays deferred.

## Evidence and validity

| Identity | Value |
| --- | --- |
| Reviewed source | `e25c9e10a4d9d91a80799ea129a012e0d737d203` |
| Native invocation | `ac08757b5f4c496c0757966060d663b7edc3e2c8` |
| Publication | `55fd7e0958ebf0e1549af1e7206009e44efe4f94` |
| Native console SHA256 | `811bebd8503e5cf0f0a554b5f8ea51b5d311c7f5f60d944b4c8f82c4ed33474f` |
| Registration SHA256 | `62c896fc53cafedb5378991d9d1ab45048ba6f4f100420ebc337e9f8af48dfad` |
| Execution context SHA256 | `d21a7ca6511ed2a2a90f4dcabd2929f265c3d224ab9b40b34c705e3633bf400c` |
| Candidate SHA256 | `15cd937ff7a1157d42c5220b0bf33ed4138fc18f62536c5410f649bd037b238a` |
| Summary SHA256 | `73d8a8f601888c5caf5448e0718eaea5e0b4e6dcc5c55abffea7074573355502` |
| Envelope SHA256 | `d34a91e994401b7ee2ec84af30d42ff88ed561b3645e720f0aeeec08e23300ec` |

Publication adds only the [log](experiment-run-logs/c356/latest.log) and
[metadata](experiment-run-logs/c356/latest.json) directly above the invocation.
Restoring CRLF to the 844248 Git bytes gives the exact 844526 native bytes.
The [registration](c356-execution-registration.md) matches. All 260 current
tests in ten modules passed in loader order. Twelve supervised processes
exited zero and two native lock probes passed. Reused qualification evidence
covers 7010 historical and 80 shared tests.

Ten new flat_aux models at five paired seeds ran 400 Adam steps each. The
paired initial states matched and inactive output rows were preserved. All
2560 direct final decisions reproduced from JSON with zero maximum absolute
logit drift. The independent saved verifier reported zero model constructions
and zero forwards. No old model was loaded and no memory session was created.

The remote review reconstructed the context, execution evidence, child
receipts and logs, candidate and envelope. Three scientific files could be
reconstructed from published information, namely plan, dataset and validation
summary. The raw training receipts, learned states and evaluations stayed
local. For final labels, the published error lists and the known correct
complement recover all 2560 decisions, including 353 errors. Recalculation
covers 36 full distributions and 828 subgroup tables. Auxiliary mention
counts were checked for range and pooling only. The native verifier remains
the evidence for actual fit, logits and replay.

## Decision metrics

| Measure | Original | Mixed |
| --- | ---: | ---: |
| TRAIN exact | 318/320 | 320/320 |
| Exposed regression exact | 312/320 | 291/320 |
| Exposed regression macro | 1181/1200 | 1050/1200 |
| Fresh exact | 467/640 | 499/640 |
| Fresh false proposals on NOOP | 106/480 | 68/480 |
| Fresh correct DO | 93/160 | 87/160 |
| Fresh missed DO | 41/160 | 49/160 |
| Fresh wrong operation on DO | 26/160 | 24/160 |
| Fresh five-class macro | 1490/2400 | 1456/2400 |

| Seed | Original /480 | Mixed /480 | Difference | False proposals original → mixed | Correct DO original → mixed |
| --- | ---: | ---: | ---: | ---: | ---: |
| 356001 | 316 | 285 | −31 | 20 → 3 | 20 → 16 |
| 356002 | 312 | 359 | +47 | 12 → 1 | 19 → 22 |
| 356003 | 312 | 311 | −1 | 12 → 13 | 19 → 19 |
| 356004 | 281 | 312 | +31 | 31 → 24 | 18 → 20 |
| 356005 | 269 | 189 | −80 | 31 → 27 | 17 → 10 |

The only passing comparison is the pooled reduction in false proposals.
Mixed wins on two seeds and loses on three. It misses the per-seed,
pooled macro, pooled correct DO and pooled regression conditions.
Absolute readiness is false. Of 480 NOOP cases, 70 are corrected and
32 become errors. Of 160 instructions, 12 are corrected and 18 are lost.
Thus raw accuracy rises by 32/640 (+5 points) while macro falls by
(38 − 12 × 6)/2400 (−1.417 points). Always selecting NOOP scores 75%
raw and 20% macro. Wrong proposals here never reach a memory writer.

## What changed and what remains uncertain

| Correct per 80 new decisions | Original | Mixed |
| --- | ---: | ---: |
| EN instruction | 21 | 16 |
| EN negation | 63 | 65 |
| EN quotation | 79 | 78 |
| EN meaning request | 59 | 60 |
| JA instruction | 72 | 71 |
| JA negation | 57 | 60 |
| JA quotation | 70 | 73 |
| JA meaning request | 46 | 76 |

In a post-hoc breakdown the Japanese frame “「{phrase}」が何を意味するか説明してください。”
alone moves from 6 to 36 correct out of 40. Its counterpart stays at 40/40.
Those 30 gains account for most of the net reduction of 38 false proposals.
Japanese negation hides opposing movements of 38 → 28 and 19 → 32 out of
40 per frame. The model appears sensitive to the particular text. Each
frame score repeats eight sentences across five initializations.

The intervention dropped 32 existing sentences while introducing 32 exposed
ones. Punctuation, frame assignment and nonpadding length changed as well.
The outcome cannot distinguish displaced examples, capacity, lexical
associations and optimization. The fixed byte model is almost exact on
training, the held-out templates are distinct, the tasks use known phrases,
and class-balanced scoring reveals a loss hidden by NOOP prevalence.
The mixed result provides no reason to enlarge the network immediately.

## Decision

Close the replacement-only comparison. One further controlled test is
justified before changing model size. Pair two complementary 64-text sets
with the same frame and phrase frequencies and compare both repeated sets
against their union at equal presentations and updates. Require improvement
on new forms while checking old combinations and both error directions.
The two controls expose whether the particular choice of half drives the
result. Success would favor retaining coverage in future training. A failure
would end this narrow allocation approach without authorizing repeated
hand-tuning of these templates. This decision does not activate any run.
