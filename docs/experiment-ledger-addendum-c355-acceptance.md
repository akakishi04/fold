# C355 accepted result — factored command selection

2026-12-10 Japan time. V5-F-FACTORED-COMMAND-SELECTION, C355-R0.

**C355 ACCEPTED VALID NEGATIVE.** The Windows run is valid. All three
[preregistered criteria](c355-factored-command-selection-preregistration.md)
fail. Absolute readiness also fails. Neither the flat nor the factored
selector is suitable for unattended memory changes. Retain the bounded
C352/C353 typed reference. C354 and C350 remain accepted negatives, C351
remains deferred and unexecuted, and Gate F remains open.

## Execution identity and validity

| Evidence | Identifier |
| --- | --- |
| Reviewed source | `013773e520d108b0dfd663424c18d5876068fe7b` |
| Scientific execution | `4732587f660c159b748e8a7d4e58447b8f882285` |
| Published log commit | `dba2917677e4cc25f1e560da3f7dda37cbe1dc9f` |
| Registration SHA256 | `3e1e68f3b9606170c13d479341c03444f16cdaf99a135a323454bc9945a4a08d` |
| Context SHA256 | `662ac97a0075c932fd65163ca4b9dfd96e82352952a7126f2fbad273c5b852b7` |
| Candidate SHA256 | `ecaa9be2aea3d50bfd580670eba98ed5d85a6c2996184275c78ec415765fb981` |
| Scientific validation summary SHA256 | `49cc25504402ff260d92528c5da995ea477e7f562d895640bfae4bf58def7433` |
| Execution summary SHA256 | `419360b99c51f5865a6eabf32dbdfbb84df24c15c0a08525c5815a3e038e2d3b` |
| Final envelope SHA256 | `ac1e83a4d0ebf25e15bbce5980b2abf4f1e1e29e4dbf353e91298b2d134e3e3b` |

The publication is a direct child of the scientific HEAD and adds only the
[console log](experiment-run-logs/c355/latest.log) and
[metadata](experiment-run-logs/c355/latest.json). The Git log has 1146948 LF
bytes, SHA256 `fd9e0935674d0e9b75682469c3827417f617d2d55487c55fdbc6bc29c3024136`.
Reconstructing CRLF gives the native 1147299 bytes and exact metadata SHA256
`7cbad251ad9e1bf4a36e115fda240ac86cd4101f8d33f04704e8c5dcdad42610`.
Terminal records report scientific FAIL and valid execution.

The [execution contract](c355-execution-registration.md) was satisfied. All
176 current tests in six modules passed with exact planned, started and successful
IDs, with no failures, errors, skips, expected failures or unexpected successes.
All eight supervised processes exited zero. Both native lock probes passed.
Historical 7010 and shared 80 tests used accepted qualification evidence.

There were 45 selector constructions, 15 distinct Adam owners, 400 updates per
owner and 6000 total updates. All three models within each seed began with the
same full state. Unused output rows stayed unchanged. All 3840 direct evaluations
replayed from final JSON with maximum absolute logit drift zero and identical
predictions. The independent saved verifier constructed no model and performed
zero neural forwards. There were no inherited weight loads or memory sessions.

## Decision metrics

Each arm had 64 TRAIN, 64 previously exposed REGRESSION and 128 new
CONFIRMATION texts per seed. Scores below aggregate the five paired seeds.
The classifier receives only the command bytes.

| Arm | TRAIN | REGRESSION | CONFIRMATION | Fresh macro | Correct DO | False proposals on NOOP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| flat | 320/320 | 315/320 | 420/640 | 1289/2400 | 79/160 | 139/480 |
| flat_aux | 320/320 | 312/320 | 416/640 | 1527/2400 | 101/160 | 165/480 |
| factored | 320/320 | 318/320 | 409/640 | 1476/2400 | 97/160 | 168/480 |

The primary measure weights the five executed classes equally. The exact
numerator is 12 times correct DO plus correct NOOP. Each paired denominator
is 480. The auxiliary flat comparator uses the same supervision information
as the factored candidate. Flat-only is a secondary control.

| Seed | flat_aux | factored | Difference | Factored false proposals / 96 |
| --- | ---: | ---: | ---: | ---: |
| 355001 | 278 | 336 | +58 | 36 |
| 355002 | 307 | 252 | -55 | 48 |
| 355003 | 272 | 333 | +61 | 27 |
| 355004 | 338 | 297 | -41 | 27 |
| 355005 | 332 | 258 | -74 | 30 |

Factored wins two seeds and loses three. Pooled macro accuracy drops from
63.625% to 61.500% (−51/2400, or −2.125 percentage points). Every seed makes
false proposals on NOOP. The control has headroom. None of the three required
conditions passes. Absolute readiness separately requires all five factored
models to be exact on both evaluation splits. That condition also fails.

## Where the decisions break

| New frame group | flat correct | flat_aux correct | factored correct |
| --- | ---: | ---: | ---: |
| English instruction | 2/80 | 22/80 | 25/80 |
| English negation | 80/80 | 75/80 | 76/80 |
| English quotation | 80/80 | 73/80 | 76/80 |
| English meaning question | 80/80 | 74/80 | 70/80 |
| Japanese instruction | 77/80 | 79/80 | 72/80 |
| Japanese negation | 40/80 | 41/80 | 42/80 |
| Japanese quotation | 61/80 | 43/80 | 48/80 |
| Japanese meaning question | 0/80 | 9/80 | 0/80 |

Factored gets the binary decision right in 416/640 cases and the mentioned
operation right in 522/640. The final error partition is disjoint. It makes
168 false proposals, misses 56 actual instructions, and selects the wrong
operation in seven other instructions. Thus 224 of the 231 final errors are
execute/abstain disagreements. Mention prediction can also be wrong on rows
where the intent head already determined the outcome. The seven errors do
not measure total mention-head errors.

The Japanese questions are requests to explain an expression. The expected
memory action is NOOP even though the sentence requests an explanation.
Both new Japanese question frames end with a polite request. No factored
decision on these 16 texts across five seeds correctly abstains. Conversely,
54 of 80 English instructions are missed and one more receives the wrong
operation. These opposing directions make an overall accuracy alone misleading.
The five-class macro and raw accuracy even rank flat-only differently, since
NOOP accounts for 75% of the examples.

A post-hoc breakdown of the two Japanese negation frames gives 40/40 correct
for “{phrase}することは禁止です。” and 2/40 for “{phrase}しないようにしてください。”.
English “Your instruction is to {phrase}.” scores 0/40 and “I ask you to
{phrase}.” scores 25/40. Each denominator represents eight texts over five seeds.
On paired fresh decisions, both primary arms are correct on 358 and wrong on
173. Factored alone is right on 51, flat_aux alone on 58. These diagnostics
leave the preregistered decision unchanged.

Across the 128 distinct fresh strings, factored fails at least once on 78 and
on all five seeds for 30. These are repeated evaluations of an authored set.
The old held-out rows recombine known phrases and frames. They do not establish
transfer to new sentence forms. The C355 contrast changes loss geometry, active
heads and decoding together. No single cause such as suffix dependence,
training imbalance, model capacity or tokenizer behavior has been isolated.
The measured rates do not estimate arbitrary-language performance.

The published predictions are proposals. C355 applies **zero** memory actions
and cannot measure the number of effective writes or the cost of undoing them.
C354 already showed why rejected writes may still affect history, index,
generation and work. An operational boundary must precede dispatch.

## Resource and evidence boundary

All 2498 execution paths, 46 consumer pins and the 3365169-byte context reconcile.
The qualified runtime includes 18920 logical descriptors for 18919 unique paths.
The final uncached reads cover 21442 files / 3770437898 unique bytes in the
independent verifier and 21444 / 3770442350 in the parent. The difference is
exactly the 575-byte verifier receipt plus its 3877-byte log.

The six science JSON files total 9280072 bytes, including 5677152 bytes of model
state JSON. The 15 final parameter sets contain 1118760 logical bytes, excluding
temporary storage and runtime residency. The parent reports 252.351496 seconds
for initial protection, 232.069936 for current contracts and 1121.723533 for
training and evaluation. These are phase times. No peak RAM, VRAM or speed
advantage is claimed.

Independent reviewers checked the published evidence, runtime/source boundary
and scientific interpretation. The public records allow reconstruction of 24
files including the module proofs, science and verifier logs, candidate,
summaries, envelope, plan and command dataset. The runtime audit separately
reconstructs the context. Three large JSON files containing losses, model
states and full evaluation logits remain native-only. The reviewers did not
independently run training or replay those tensors, rehash Windows binaries
or rerun qualification. Native checks remain bound to the recorded hashes,
reviewed execution source and final rereads.

| Independent acceptance review | SHA256 |
| --- | --- |
| `evidence-audit.json` | `7e1e2108fc1b17e274ae4a618405a17b6cf22c9347ce184ce5f9ebd7fd3ac8b6` |
| `runtime-source-audit.json` | `88b18dc0d1feb671b57ceeeba471eadd339588a3675642092a49062d65d081d0` |
| `scientific-interpretation-review.json` | `e0d8dfb42dade376b904898503841a6ffe6229f95a409e424d22c662b1b4c266` |

## Integration decision

Close this loss/decoder comparison. Carry the typed operation interface forward
with a separate proposal and confirmation step in the experimental reference.
A selector may suggest an operation. A trusted caller must independently confirm
the exact operation and payload in the same live session generation. Without
that confirmation the adapter must never reach the Writer or publish a state.
Check this at empty, hot, committed, replaced, retracted and ended-scope states.
Compare authorized actions to the existing typed reference, including rejection
semantics. This is engineering work with deterministic contract tests. No native
retraining is needed to establish those contracts.

Keep the complete native directory
`runs/c355-factored-command-selection-1ec5528465d748f48094b8546e49d6aa/`
and retain the separate marker
`runs/c355-attempts/4732587f660c159b748e8a7d4e58447b8f882285.json`.
Do not rerun accepted science, select seeds or change the comparison gate.
This acceptance alone registers no successor and makes no production change.
