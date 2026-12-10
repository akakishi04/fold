# C357 — Complementary command coverage

2026-12-11 Japan time · V5-F-COMMAND-COVERAGE · C357-R1

**ACCEPTED VALID NEGATIVE.** The native execution is valid and two of the
five [preregistered conditions](c357-command-coverage-preregistration.md)
pass. Combining both training halves preserves more of the exposed
phrase–frame combinations, but does not improve the registered fresh
comparison. The narrow training-allocation series is closed under its
preregistered valid-FAIL rule.

The [explicit approval interface](confirmed-memory-commands.md) and the
C352/C353 typed reference remain available for experiments. Gate F remains
NOT PASSED and C351 remains DEFERRED UNEXECUTED / NOT JUDGED.

## Evidence and execution validity

| Identity | Value |
| --- | --- |
| Independently reviewed source | `1009778579a543f0fd1045c207371bda9d26c72b` |
| Native execution HEAD | `220405fcd8baa02192ab04dd28e46799284cb147` |
| Log publication | `eef9b6862d56cd829fcde69dca3127f229bf5918` |
| Native console SHA256 | `153cbb364e46bae69fc5bee17a2f73e75ffa71b756d2684d842dc70f74d2e6fe` |
| Execution registration SHA256 | `aa9335da7586701f1c4a893d9c14f5ab601498618daeb89e4830431bb92465b3` |
| Execution context SHA256 | `5936409934eff4e66b403b96472d6846e7e041d8638785a9fbec50d54d5fbfda` |
| Candidate SHA256 | `75f0f0e82d757f61ca5f306ffe32ef51971dbbb1bf96b888571525c335394caa` |
| Execution summary SHA256 | `205eaa2ec1e6a7341f15952dc71648adcb573600b8e179e10755492420aa0e80` |
| Final envelope SHA256 | `836e94acee91f5edf9103282b557fc7cccf57054710e70af3575d52f8ac84c22` |
| Scientific validation summary SHA256 | `87b90263bea36cd639ac77d294888a441b9e7d82877ea4841a010351616300a8` |

The publication is directly above the execution HEAD and changes only the
[console log](https://github.com/akakishi04/fold/blob/eef9b6862d56cd829fcde69dca3127f229bf5918/docs/experiment-run-logs/c357/latest.log)
and [publication metadata](https://github.com/akakishi04/fold/blob/eef9b6862d56cd829fcde69dca3127f229bf5918/docs/experiment-run-logs/c357/latest.json).
Restoring CRLF to the 1,142,373 Git bytes recovers exactly 1,142,825 native
bytes with the recorded SHA256. Final status is FAIL with
`run_execution_valid = true`.

All **364 current tests in 14 modules** passed with the exact ordered
planned, started and successful IDs. There were no failures, errors,
skips or unexpected results. All 16 supervised processes exited zero.
Both native lock probes passed. The 7,010 historical tests and 80 shared
qualification tests are explicitly reused evidence; this execution did
not run them again.

All 2,536 source descriptors and 78 consumer pins match the invocation.
The 2,114 Q1 frozen files and 2,178 prior C356 noncontrol files are
preserved. The reconstructed native context matches its full published
digest. The qualified runtime identity and all 31 execution identity
markers agree. Final uncached rereads cover 21,496 unique files in the
independent verifier and 21,500 in the parent.

Fifteen new selectors at five paired seeds ran 400 Adam updates each:
6,000 updates, 768,000 training row presentations and 36,768,000 nonpadding
tokens. Each arm uses 128 rows and 6,128 nonpadding tokens per update.
The three arms share the same initial state within each seed. All inactive
output rows remain unchanged. All 4,800 direct final decisions match
the JSON weight reload, with maximum absolute logit drift **0**.
The saved verifier uses zero model constructions and zero neural forwards.
There are no parent weight loads, memory session constructions or memory
dispatches.

[R0](experiment-ledger-addendum-c357-execution-recovery.md) remains an
invalid attempt. Its original log and marker are retained. R1 fixed the
post-fit TRAIN evaluation layout to two ordered 64-row calls while keeping
full-batch fitting, deciding evaluation sets and exact duplicate-output
checks. This successful recovery does not retrospectively accept R0.

## Deciding metrics

A and B each contain 64 distinct training texts. The controls repeat A
or B; union uses both. All arms receive 128 training rows per update.
The exposed regression set has 64 distinct texts and fresh confirmation
has 128. Each is evaluated at the same five initializations.

| Measure, pooled across five seeds | repeat_a | repeat_b | union |
| --- | ---: | ---: | ---: |
| TRAIN exact, including repeated occurrences | 634/640 | 640/640 | 640/640 |
| Exposed regression exact | 279/320 | 285/320 | 318/320 |
| Exposed regression five-class macro | 1005/1200 | 1033/1200 | 1198/1200 |
| Fresh exact | 500/640 | 499/640 | 503/640 |
| Fresh five-class macro | 1171/2400 (48.792%) | 1203/2400 (50.125%) | 1141/2400 (47.542%) |
| Fresh false proposals on NOOP | 41/480 | 45/480 | 35/480 |
| Fresh correct operation on DO | 61/160 | 64/160 | 58/160 |
| Fresh missed DO, predicted NOOP | 87/160 | 92/160 | 91/160 |
| Fresh wrong operation on DO | 12/160 | 4/160 | 11/160 |

Macro is mean recall over ASSERT, REPLACE, RETRACT, END_SCOPE and NOOP.
For fresh pooled results its exact numerator is
`12 × correct DO + correct NOOP`, with denominator 2,400.
Absolute readiness also fails: union gets 821/960 regression plus
confirmation decisions correct, leaving 139 errors.

| Preregistered condition for union | Observed result | Pass |
| --- | --- | --- |
| Strict fresh macro improvement over both controls | −30/2400 vs A; −62/2400 vs B | No |
| Fresh false proposals no higher than either control | 35 vs 41 and 45 | Yes |
| Fresh correct DO at least as high as either control | 58 vs 61 and 64 | No |
| Exposed regression macro at least as high as either control | 1198 vs 1005 and 1033, out of 1200 | Yes |
| At least four seeds at or above the paired control mean | 2/5 | No |

The consistency condition is exactly `2 × union ≥ repeat_a + repeat_b`.
The first four conditions compare with each control separately.

| Seed | repeat_a /480 | repeat_b /480 | union /480 | 2 × union − A − B |
| --- | ---: | ---: | ---: | ---: |
| 357001 | 234 | 197 | 190 | −51 |
| 357002 | 241 | 259 | 233 | −34 |
| 357003 | 237 | 188 | 231 | +37 |
| 357004 | 246 | 266 | 208 | −96 |
| 357005 | 213 | 293 | 279 | +52 |

## Interpretation

The union recovers exposed regression combinations: its correct DO reaches
80/80 and its false proposals fall to 2/240. This supports keeping coverage
loss separate from model-size explanations. It does not establish that
the same allocation improves unseen instruction understanding.

On fresh text, raw accuracy improves by three decisions against A and
four against B. Its net gain of six or ten correct NOOP decisions is
partly offset by losing three or six correct instructions. With five-class
weighting, those instruction losses dominate: macro falls by 1.250 and
2.583 percentage points. Always proposing NOOP would obtain 75% raw
accuracy and 20% macro on this designed split. Raw accuracy alone is
therefore insufficient for the intended task.

Paired error transitions also expose reversals. Against A, union corrects
25 NOOP mistakes and introduces 19, while gaining 13 correct instructions
and losing 16. Against B, it corrects 29 NOOP mistakes and introduces 19,
while gaining 12 correct instructions and losing 18. These are paired
changes over the same texts and seeds, not additional independent samples.

| Fresh correct per 80 decisions | repeat_a | repeat_b | union |
| --- | ---: | ---: | ---: |
| EN instruction | 10 | 13 | 12 |
| EN negation | 69 | 67 | 68 |
| EN meaning request | 76 | 74 | 77 |
| EN quotation | 79 | 79 | 77 |
| JA instruction | 51 | 51 | 46 |
| JA negation | 65 | 67 | 68 |
| JA meaning request | 72 | 70 | 77 |
| JA quotation | 78 | 78 | 78 |

An exploratory frame breakdown illustrates the remaining sensitivity.
Union is correct on 40/40 occurrences of `今すぐ{phrase}してください。`,
but only 6/40 of `次の指示を実行してください。「{phrase}」`; it predicts
NOOP 28 times and a wrong operation six times on the latter. A and B
score 11/40 and 13/40 there. For
`Act on this request: "{phrase}".`, union scores 1/40 and misses the
other 39 instructions. The English plain directive scores 11/40.

Each frame contains eight sentences evaluated at five seeds. This analysis
was performed after seeing the result. It motivates evaluating composition
more broadly; it does not identify a cause or authorize fitting these
particular failing templates as the next intervention.

## Confounds and acceptance boundary

The public error lists plus the known correct complements reconstruct all
4,800 final operation choices, including 502 errors across all arms and
splits. Independent recalculation matches 54 full distributions, 1,242
subgroup tables, paired transitions and all five gates. Three scientific
JSON files—plan, dataset and validation summary—reconstruct exactly.
The execution context, 14 module receipts and logs, science receipt and log,
candidate, independent verifier receipt and log, and final envelope also
match their recorded hashes.

The native training records, learned states, raw logits and physical
runtime files were not downloaded or independently replayed remotely.
Actual fitting, duplicate-logit equality and final reload remain supported
by the reviewed native verifier and its bound receipts. Mentioned-operation
head counts were checked for range and pooling; final-label reconstruction
does not recover that head's raw predictions. The original R0 marker body
is local; R1 records its identity and verifies retention in reviewed code.
[Readiness](verification-baseline-readiness.md#c357-r1-accepted-consumer)
records the three acceptance audit identities and their limits.

The 640 fresh decisions per arm reuse 128 designed texts, known operation
phrases and much shared vocabulary across five initializations. Exposed
regression is not a new holdout. Exact train performance does not prove
adequate representation, optimization or general language learning.
Neither population significance nor general natural-language competence
is established. The result does not distinguish architectural limits,
training adequacy and sensitivity to this small dataset. No downstream
write was attempted, so proposal errors are not applied memory operations.
The acceptance audit reruns no native science, model inference, qualification
or current test suite.

## Decision and concrete preparation

Close this narrow allocation comparison as specified before the run.
Preserve the registered source, C356 acceptance, both C357 attempts and the
bounded typed reference. Clear the active experiment in the handoff.
No C358 is registered.

The [next evaluation design](command-understanding-evaluation-after-c357.md)
sets out a broader language-learning question, grouped data splits,
contrast-pair scoring, resource accounting, comparator roles and decision
boundaries. It prepares the evaluation needed before another model
intervention. It does not select a new architecture or make a runnable
experiment.

The [agreed next-generation direction](https://github.com/akakishi04/fold/blob/dcf6351bf38764cb34aaad454f77f2d46f45ae4b/docs/proposals/next-generation-fold-design-direction-2026-12-10.md)
remains a direction with implementation choices open. C357's closure follows
its own preregistration; the direction document does not alter its verdict
or existing gates.

Retain the complete native directory
`runs/c357-command-coverage-59809044be7343fb8b9e0a099de306a8/`
and the separate R1 marker
`runs/c357-r1-attempts/220405fcd8baa02192ab04dd28e46799284cb147.json`.
Keep all six scientific outputs, native context, receipts/logs, candidate,
verifier evidence, summary and envelope, together with the R0 evidence
and Q1 certificate. No acceptance-only local synchronization is needed;
combine the next pull with the next reviewed executable operation.
