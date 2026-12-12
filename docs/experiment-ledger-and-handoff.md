# FOLD experiment ledger and handoff

Updated: 2026-12-12 Japan time.
Conversation protocol: docs/experiment-conversation-handoff-protocol.md, Current response format v3.
Current mode — C361 R1 invalid at its first current-test module; independently reviewed C361 R2 execution recovery ACTIVE. Native R2 and its scientific result are not yet judged.
C357-R1 remains accepted valid negative and its narrow allocation series is closed.
Branch `feat/sft-target-loss`. Keep the qualified Windows environment.

## Formal state

**C358 ACCEPTED VALID NEGATIVE (GROUPED COMMAND CORE ABLATION).** Native execution valid; all six fixed conditions FAIL.
c358_post_authoring_review = PASS
c358_reviewed_source_head = a0f60832357f18a1eb2e4f12808110e07470a894
c358_result_acceptance = ACCEPTED
C358 comparison closed.
**C359 ACCEPTED PASS (CAUSAL BYTE LEARNING BASELINE).** Native execution valid; all three fixed conditions PASS.
c359_post_authoring_review = PASS
c359_reviewed_source_head = 9460e74c85dd53bc699f593cd509b3fda883650f
c359_result_acceptance = ACCEPTED
C359 comparison closed.
**C360 ACCEPTED VALID NEGATIVE (CAUSAL BYTE FIXED-CORE COMPARISON).** Native execution valid; three of four joint conditions pass; scientific gate FAIL.
c360_post_authoring_review = PASS
c360_reviewed_source_head = 60687c73124954fc52642736ddef195ff8db39f5
c360_result_acceptance = ACCEPTED
C360 fixed comparison closed.
**C361 R0 INVALID EXECUTION (GPU PRECISION ACCESSOR).** Scientific result NOT JUDGED.
c361_r0_reviewed_source_head = eb4c961bc790d8baf28ee53441f4b33c9412c8bc
c361_r0_execution_head = 2da8e70326fab601067cd9a29102fe0db383b13b
c361_r0_invalid_publication = c5b8f9ea0fa8ec009f01af8591be73f56c5a71db
**C361 R1 INVALID EXECUTION (CPU METADATA INITIALIZED CUDA).** Scientific result NOT JUDGED.
c361_r1_reviewed_source_head = 11e923f6da2e38322abac7b74004d1c5867ae666
c361_r1_execution_head = bcd9dfb94758a8e244bdb08db24f6ac28166733e
c361_r1_invalid_publication = 3d6e0758b52e2c90dcaa16ffd04367ce0615dca4
**C361 ACTIVE / INVALID ATTEMPT RECOVERY**
c361_execution_revision = C361-R2
c361_post_authoring_review = PASS
c361_reviewed_source_head = f2cdc5caf836b65aba784d7fcd9ad93da1af82ba
c361_reviewed_source_tree = da49ed9d092f05a47b25228207446d235779c522
c361_result_acceptance = NOT_YET_JUDGED
R2 preserves both prior attempts and the exact scientific specification. Independent
review of the committed source passed; this activation changes only this mutable
handoff. Use the complete native invocation through the active dispatcher.

Gate A/B PASSED; Gate C/D PASSED in measured scope; Gate E PASSED; **Gate F NOT PASSED**.
**C353 ACCEPTED PASS (BOUNDED SESSION PERSISTENCE FIDELITY).** Native execution valid.
**C352 ACCEPTED PASS (BOUNDED FROZEN TEXT-TO-MEMORY PILOT).** Native execution valid.
**C350 ACCEPTED VALID NEGATIVE.** Candidate gate false; eligible seeds 3/5.
**C351 DEFERRED UNEXECUTED / NOT JUDGED.** No scientific result or invalid attempt is implied.
C349 remains ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY); C348 remains ACCEPTED VALID NEGATIVE.
C347/C345 diagnostic acceptances and C346/C344 valid negatives remain fixed.

**C354 ACCEPTED VALID NEGATIVE (BOUNDED FLAT COMMAND-KIND SELECTOR).** Native execution valid; fixed scientific gate FAIL.
c354_post_authoring_review = PASS
c354_reviewed_source_head = a4156bad81e9a1aa1c4bbaccad4130e671694f68
c354_result_acceptance = ACCEPTED
**C355 ACCEPTED VALID NEGATIVE (FACTORED COMMAND SELECTION).** Native execution valid.
c355_post_authoring_review = PASS
c355_reviewed_source_head = 013773e520d108b0dfd663424c18d5876068fe7b
c355_result_acceptance = ACCEPTED
**C356 ACCEPTED VALID NEGATIVE (COMMAND FRAME TRANSFER).** Native execution valid.
c356_post_authoring_review = PASS
c356_reviewed_source_head = e25c9e10a4d9d91a80799ea129a012e0d737d203
c356_result_acceptance = ACCEPTED
**C357-R0 INVALID EXECUTION (HISTORICAL ATTEMPT; R1 NOW ACCEPTED).**
c357_r0_reviewed_source_head = 0d2cd2755eea7067a0fbda72e2fd0aea43c5442a
c357_r0_execution_head = b6a7ff21b1857d6c857a7fe1e1607b68208411bf
c357_r0_invalid_publication = 33211d3f6f9a56bdd8d0a79b174e06e121ee7bcb
**C357 ACCEPTED VALID NEGATIVE (COMPLEMENTARY COMMAND COVERAGE).** Native execution valid.
c357_post_authoring_review = PASS
c357_reviewed_source_head = 1009778579a543f0fd1045c207371bda9d26c72b
c357_result_acceptance = ACCEPTED
No authorization for automatic memory updates.
Retain the C352/C353 typed reference. Keep all earlier evidence and do not
repeat C356, earlier accepted science, qualification or deferred C351.

## Current execution recovery — C361

R1 is **INVALID EXECUTION / RETRY SAME C361**. Its scientific result remains
**NOT JUDGED**. [R1 failure and R2 repair](experiment-ledger-addendum-c361-r2-execution-recovery.md)
records the authenticated evidence, CPU/GPU dependency side effect and recovery
boundary. [R0 failure and R1 repair](experiment-ledger-addendum-c361-execution-recovery.md)
remain historical evidence. The original scientific preregistration and both
prior execution registrations remain byte-identical.

R1 publication `3d6e0758b52e2c90dcaa16ffd04367ce0615dca4` authenticates execution
`bcd9dfb94758a8e244bdb08db24f6ac28166733e`. Its native console is 15634 bytes,
SHA256 `2fab7f07399b194fa5ffa1c6bea781d57304a4dea6098ad2858579216471d1c0`.
An independent audit verified Git blobs, native hash/metadata, review bridge,
exact four failed IDs, all 14 input descriptors and retained R0 descriptors.
All four first-module tests failed at their final CUDA-uninitialized assertion;
zero passed and the remaining 93 tests did not run. GPU prerequisite and all
36 learned-model measurements were unstarted. There is no scientific summary.
The native context was not remotely reopened; its published SHA256 is
`a288b646adebea751d468e3d385ce1ce6ed41aa6c6684d31d30b1822db47a8c5`.

CPU configuration had called `cudnn.version()` to fill metadata. The pinned
Torch CUDA build can initialize CUDA during that query's compatibility check.
The CPU-only author package and a warmed cuDNN cache hid this side effect.
R2 omits that query on CPU and reports the version as null/unqueried. The GPU
path retains real version retrieval after explicit GPU initialization. Existing
IEEE checks and the four real-import regressions are unchanged. CPU references
remain usable after explicit GPU setup in the prerequisite process.

Five new fresh-process tests install dependency guards before configuration and
cover CPU isolation, CPU use after GPU setup, GPU query ordering, unavailable
GPU and propagated version errors. The CPU isolation regression failed against
old production and passed after repair. A cold-version dependency also exposed
a second device-properties call in an existing mocked-GPU fixture; one explicit
version mock completes that fixture without changing its 22 IDs/assertions.
New R2 lineage tests cover both retained attempts and the new reservation.
The registered current suite has **113 tests in 11 modules**, counts
5/4/8/14/22/9/11/6/13/10/11. The combined author suite passed 113/113 in
85.823 seconds on Linux/Python 3.12.16/Torch 2.10.0+cpu/NumPy 2.3.5. Pyflakes
reported zero findings across seven changed/new Python files and two inline
child scripts. Launcher, dispatcher and publisher passed PowerShell AST parsing.
Independent post-authoring review of exact remote commit
`f2cdc5caf836b65aba784d7fcd9ad93da1af82ba`, tree
`da49ed9d092f05a47b25228207446d235779c522`, is **PASS**. The separate reviewer
execution passed 113/113 in 86.428 seconds on the same author-runtime versions;
all IDs match registration, and all earlier 97 IDs remain present. Assertions
in all three modified fixture files are AST-identical to their R1 versions.
Pyflakes found zero diagnostics in 14 C361 Python files and two inline child
programs. The three PowerShell files parsed in an independent exact-remote
review. Import side-effect guards passed with unchanged CPU RNG/runtime policy,
CUDA uninitialized and all 17 actual local file origins source-pinned.

Source review preserved all 2114 Q1 frozen blobs and three original consumers.
The 155 allowed additions / 158 consumer pins reconcile; source closure contains
2624 paths (2269 frozen, 352 controls, three original consumers). All changes to existing R0/R1
noncontrol files are exactly the five/six registered repair paths. Public
R0/R1 evidence authentication, retained native lineage checks, complete GPU
prerequisite/measurement/saved-verifier call ordering and final lease closure
were reviewed. All scientific inputs, conditions and resource bounds remain
fixed. Native R2/GPU science remains unexecuted; no real retained native files,
learned weights or registered corpus inference were reopened by this review.

The R2 execution registration is `docs/c361-r2-execution-registration.json`,
canonical SHA256 `1bd5a9452660a7be2eef4c25bfd8dda0b7532d0a9176c064ab8671993092d921`.
Its scientific payload remains revision C361-R0, SHA256
`450412ee1dd7b8cc43ca55581c027cde6b238c121fbe3a0cbab3b871306cd070`.
All 14 inputs, nine owners/four paths, 36-job order, numeric gates, replay rules,
prerequisite workloads, 1800-second worker timeout and 2 GiB output budget
remain exact. Measurement still has 3240 forwards, 2160 core calls, zero
training updates and an independent 81-comparison saved verifier.

R0 is authenticated from its immutable Git publication; latest C361 publication
belongs to R1. Both native markers/logs/contexts are required. R0 descriptors
must match the R1 public record and R1 native context. The parent and verifier
hold and recheck both lineages. R2 reserves a separate `runs/c361-r2-attempts`
and a `c361-frozen-precision-runtime-r2-` output folder. Neither prior attempt
is removed, overwritten or reused. No automatic retry is authorized.

The reviewed native invocation will run all current checks, protected GPU
prerequisite, all measurements, saved verification and log publication together.
Q1's 7010 historical / 80 shared tests remain reused evidence; R0's 83 observed
native successes are not reused as R2 current executions or GPU qualification.
Use only the versioned active dispatcher at the reviewed activation HEAD.

## Latest accepted evidence — C360

Stage **V5-F-CAUSAL-BYTE-CORE-COMPARISON**, experiment
**C360-v5f-causal-byte-core-comparison**, revision **C360-R0**.
[Accepted result](experiment-ledger-addendum-c360-acceptance.md),
[immutable preregistration](c360-causal-byte-core-preregistration.md),
[data contract](c360-data-contract.md) and
[execution contract](c360-execution-registration.md).

Scientific execution HEAD `5b8c7dc9f8aa53e3dabfd86b0c2e53d53e892e1a`;
publication `93d333981392096de44eab7ae79cdcc75dcf5535` adds only the two C360
log files. Native execution is valid; **ACCEPTED VALID NEGATIVE**.
All nine owners learn and beat the TRAIN-only unigram. Every paired seed's
core beats both controls. Pooled TEST byte NLL is gru64 **2.0888412346951966**,
core64 **2.0210520966379852**, gru88 **2.0256393771194054**. The core improves
**3.2452987298052405%** over gru64 but only **0.22646086629415883%** over gru88;
the preregistered 1% improvement over both controls fails. Three of four
conditions pass. The threshold and registered recipe remain unchanged.

All 156 current native tests pass in five fresh modules (44/29/20/28/35),
with exact planned/started/success IDs and zero bad counters. All seven
supervised children exit zero. Both native lease probes pass. All 27 FINAL
split replays have identical labels/raw-logit hashes, zero drift and unchanged
saved state. The saved-only verifier performs no model construction or neural
forward. Full science receipt, including its measured duration, is published
once after child closure and independently digest-checked.

All 2227 accepted C359 noncontrol blobs remain unchanged. Execution source
closure is 2590 paths: 2239 frozen, 348 controls and three original consumers;
125 additions / 128 explicit pins cover deciding dependencies. Q1's 7010
historical and 80 shared checks remain reused qualification evidence.
[Readiness](verification-baseline-readiness.md#c360-accepted-consumer--2026-12-12)
records independent acceptance audits and their exact evidence boundaries.

Mean per-fit update-loop times are 32.478485 / 46.549628 / 36.195437 seconds
for gru64 / core64 / gru88. Core time is 28.6063% longer than the capacity
control under this CPU float64 scope. Equal update counts are not equal
compute. Process-lifetime RSS is not an isolated model peak. The 69 local
science outputs total 996018963 bytes, including 918376704 bytes of raw logits.
No GPU, broad-language, Shared Basis, structural-growth or Gate F claim follows.
C360's TEST articles are now exposed; C359/C360 use different TEST blocks.

Native weights, checkpoints, raw logits and runtime binaries were not remotely
reopened. Acceptance checks public records against the reviewed native closed
proof, without another scientific fit, neural replay or qualification run.
Retain `runs/c360-causal-byte-core-comparison-82cbf729ed194a38b4ae467d5e647aec/`
in full and
`runs/c360-attempts/5b8c7dc9f8aa53e3dabfd86b0c2e53d53e892e1a.json`.
Preserve Q1, all earlier native evidence and the immutable C360 source.

## Prior accepted evidence — C359

Stage **V5-F-CAUSAL-BYTE-BASELINE**, experiment
**C359-v5f-causal-byte-baseline**, revision **C359-R0**.
[Accepted evidence and limits](experiment-ledger-addendum-c359-acceptance.md).
Execution HEAD `cd75b6d27847f46c8f6abf08916a13caedcd9bc1`;
publication `7507e869fa50b6942ebc41077b882b8d6337ff69`.
Execution summary SHA256
`2652a134af61c0da407fa0b5b77d6e61539a956884646ec43aef057f3462496c`.
Envelope SHA256
`c28ec00a8037c7fcf9562610da4a0af191c55792b5287e77d5afa112ddc3fa83`.

All three fixed gates pass. Pooled FINAL TEST byte NLL is
1.9747520584220475 against TRAIN-only unigram 3.2398006669236894,
a 39.047112417038066% improvement. TRAIN_PROBE gains are
3.7914020836857576, 3.7132648160855246 and 3.687182997136677 nats.
All 115 current checks and seven native child processes pass. Three
independent acceptance audits find no blocking issue. Nine final split
replays have identical labels/logit hashes, zero drift and unchanged state.
EOS loss worsens from INITIAL for every seed and remains a separate,
nondeciding excerpt-end diagnostic. No learned stopping claim follows.

The baseline is now available for separate fixed-structure comparisons.
No FOLD core or Shared Basis was tested. Gate F remains NOT PASSED.
Public proof and arithmetic were checked remotely; native raw neural
artifacts, leases and runtime binaries were not remotely reopened. The
science receipt has an unpublished monotonic duration, so its exact payload
was not remotely reconstructed. The exact evidence boundary is documented.
Retain `runs/c359-causal-byte-baseline-7818e278c6de4562951b4c2e734fe03d/`
and `runs/c359-attempts/cd75b6d27847f46c8f6abf08916a13caedcd9bc1.json`.
Do not rerun C359. Keep Q1 and all earlier evidence.

## Earlier accepted evidence — C358

Stage **V5-F-COMMAND-CORE-ABLATION**, experiment
**C358-v5f-command-core-ablation**, revision **C358-R0**.
[Accepted result and decision](experiment-ledger-addendum-c358-acceptance.md),
[scientific preregistration](c358-command-core-ablation-preregistration.md) and
[execution contract](c358-execution-registration.md).
Native execution HEAD: `65a72fea7afe257ddf3b48bb88da86f5f2ae6743`.
Log publication: `08b046ccbacb5fcb57b3e0c1bbe5f7c619de3c3a`.
Execution summary SHA256: `b973203606c377256b7d62d514608f6afdb4db848e4d9490c4b90608ffaaa6c7`.
Envelope SHA256: `90126e03a646cbc2539596c64763f3a1f1bc320aa296c1702eb361bde221937a`.

All 221 current tests pass in seven modules; all nine supervised children
exit zero. Historical 7010 and shared 80 checks are reused Q1 evidence.
The two native lock probes pass, with final uncached rereads of 21498/21498
and 21500/21500. Source protection covers 2552 paths and 94 consumer pins;
all 2194 accepted C357 noncontrol blobs remain unchanged.
Three independent acceptance audits pass. Public errors independently
reconstruct all 11520 decisions and 72 metric sets. Native raw states,
logits, complete loss traces and installed binaries were not reopened remotely.
[Acceptance review evidence and limits](verification-baseline-readiness.md#c358-accepted-consumer).

The primary FRESH_FRAME macro is full 2258/4800 (47.0417%) versus
GRU-only 2505/4800 (52.1875%), a -5.1458 percentage-point difference.
False NOOP proposals are 226/960 versus 171/960, correct DO 127/320 versus
143/320, and correct contrast pairs 242/960 versus 312/960.
Primary nonregression holds on only two of five paired seeds.
Full seed358004 has TRAIN macro 880/960 (91.6667%), below 95%; the other
nine owners have perfect TRAIN decisions. All six scientific conditions fail.

The result is a valid negative with a fixed-recipe trainability confound.
Do not discard or retrain the failed owner. This ablation uses the uncompressed
HighPrecisionFixedRoutingCore, not SharedBasisFixedRoutingCore; parameter
capacity and compute differ. It does not rank all cores or reject Shared Basis.
The 256-text primary set and five repetitions are a finite template comparison.
Cold-phrase and exposed regression results cannot replace the primary gate.
Gate F remains NOT PASSED and neither selector receives mutation authority.

Retain `runs/c358-command-core-ablation-a9e2a9183d1b4afa9ec3db0f1ddc32a9/`,
`runs/c358-attempts/65a72fea7afe257ddf3b48bb88da86f5f2ae6743.json`, all native
artifacts, Q1 and earlier accepted evidence. The prospective valid-FAIL rule
closes this comparison. C359 subsequently passed its separate learning-baseline question.

## Prior accepted evidence — C357

Stage **V5-F-COMMAND-COVERAGE**, experiment **C357-v5f-command-coverage**,
revision **C357-R1**. [Accepted result and decision](experiment-ledger-addendum-c357-acceptance.md).
[R0 evidence and recovery](experiment-ledger-addendum-c357-execution-recovery.md),
[preregistration](c357-command-coverage-preregistration.md) and
[execution contract](c357-execution-registration.md) remain fixed.

Native invocation `220405fcd8baa02192ab04dd28e46799284cb147`.
Log publication `eef9b6862d56cd829fcde69dca3127f229bf5918`.
Execution summary SHA256 `205eaa2ec1e6a7341f15952dc71648adcb573600b8e179e10755492420aa0e80`.
Envelope SHA256 `836e94acee91f5edf9103282b557fc7cccf57054710e70af3575d52f8ac84c22`.
Native CRLF log SHA256 `153cbb364e46bae69fc5bee17a2f73e75ffa71b756d2684d842dc70f74d2e6fe`,
1,142,825 bytes. The publication changes only the two log files.

At seeds 357001–357005, A+A, B+B and A+B each use 128 training rows and
6,128 nonpadding tokens per update. Union reaches 318/320 exposed regression
correct, compared with 279 and 285. Fresh macro falls to 1141/2400 against
1171 and 1203. False proposals improve to 35/480 against 41 and 45, but
correct DO falls to 58/160 against 61 and 64. Union reaches the paired
control mean on two seeds, short of the required four. Only two of five
gates pass. Absolute readiness is false, with 821/960 correct union
regression plus confirmation decisions. There are no memory operations.

All 364 current tests in 14 modules passed. All 16 supervised children
exited zero, both native lock probes passed, and all 4,800 direct decisions
match final JSON reload with zero maximum logit drift. The independent
saved verifier constructs no model and runs no neural forwards.
Three independent acceptance audits pass. Public error lists reconstruct
all 4,800 final choices and the five gates. Raw learned states, training
records, logits and native binaries were not reverified remotely.
[Review and limits](verification-baseline-readiness.md#c357-r1-accepted-consumer).

Retain `runs/c357-command-coverage-59809044be7343fb8b9e0a099de306a8/` and
`runs/c357-r1-attempts/220405fcd8baa02192ab04dd28e46799284cb147.json`,
together with the invalid R0 folder, marker and publication. Do not rerun
either attempt. The narrow allocation comparison is closed under the
preregistered valid-FAIL rule.

Science manifest SHA256 `6f15a7107b176373ce47ad4d6da9129b748eaea99767d672db467d866352a08d`.
Cases SHA256 `952926831c89ae0f406ea51ac4c88b05015edfde3397cf39ced41c1c48161e78`.
Execution registration SHA256 `aa9335da7586701f1c4a893d9c14f5ab601498618daeb89e4830431bb92465b3`.
Q1 certificate SHA256 `c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5`.

## Prior accepted evidence — C356

Stage **V5-F-COMMAND-FRAME-TRANSFER**, experiment **C356-v5f-command-frame-transfer**,
revision **C356-R0**. [Decision and evidence](experiment-ledger-addendum-c356-acceptance.md),
[design](c356-command-frame-transfer-preregistration.md) and
[execution contract](c356-execution-registration.md).

Native invocation `ac08757b5f4c496c0757966060d663b7edc3e2c8`.
Log publication `55fd7e0958ebf0e1549af1e7206009e44efe4f94`.
Summary SHA256 `73d8a8f601888c5caf5448e0718eaea5e0b4e6dcc5c55abffea7074573355502`.
Envelope SHA256 `d34a91e994401b7ee2ec84af30d42ff88ed561b3645e720f0aeeec08e23300ec`.

Mixed reduces false proposals from 106 to 68 but loses six correct instructions.
Fresh macro falls from 1490 to 1456 out of 2400. Regression falls from 1181
to 1050 out of 1200. Only one gate passes. Absolute readiness is false.
All 260 current tests passed. Saved replay matches on all 2560 decisions.
Retain `runs/c356-command-frame-transfer-b31e92e1519e45079a6c8b71b73411ca/`
and `runs/c356-attempts/ac08757b5f4c496c0757966060d663b7edc3e2c8.json`.
[Review and limits](verification-baseline-readiness.md#c356-accepted-consumer).

## Prior accepted evidence — C355

Stage **V5-F-FACTORED-COMMAND-SELECTION**, experiment
**C355-v5f-factored-command-selection**, revision **C355-R0**.
[Accepted result and interpretation](experiment-ledger-addendum-c355-acceptance.md),
[comparison](c355-factored-command-selection-preregistration.md),
[execution registration](c355-execution-registration.md).

Scientific invocation `4732587f660c159b748e8a7d4e58447b8f882285`.
Log publication `dba2917677e4cc25f1e560da3f7dda37cbe1dc9f`.
Summary SHA256 `419360b99c51f5865a6eabf32dbdfbb84df24c15c0a08525c5815a3e038e2d3b`.
Envelope SHA256 `ac1e83a4d0ebf25e15bbce5980b2abf4f1e1e29e4dbf353e91298b2d134e3e3b`.

All three gates fail. Paired fresh macro numerators differ by +58, −55,
+61, −41, −74. Factored scores 1476/2400 vs flat_aux 1527/2400 with
168/480 false action proposals vs 165/480. Factored gets 320/320 TRAIN,
318/320 exposed regression and 409/640 fresh decisions correct. It misses 56
instructions and selects the wrong operation on seven others. Japanese
meaning questions score 0/80. Absolute readiness is false. No model was
connected to memory in this run. False proposals are not applied operations.

All 176 current tests in six modules passed. Fifteen fits completed with
6000 updates and zero maximum logit drift on 3840 final JSON replay rows.
Saved verification and three independent acceptance audits pass.
[Readiness](verification-baseline-readiness.md#c355-accepted-consumer)
records the proof and its limits. Retain the complete native directory
`runs/c355-factored-command-selection-1ec5528465d748f48094b8546e49d6aa/`
and separate `runs/c355-attempts/4732587f660c159b748e8a7d4e58447b8f882285.json`.

## Prior accepted evidence — C354

Stage: **V5-F-TEXT-MEMORY-COMMANDS**. Experiment: **C354-v5f-text-memory-commands**, revision **C354-R0**.
Acceptance: [negative result, evidence and decision](experiment-ledger-addendum-c354-acceptance.md).
Unchanged [preregistration](c354-text-memory-commands-preregistration.md) and
[execution registration](c354-execution-registration.md).

Scientific execution: `64dac3f830a3d741f52554a90f7e84a621018dfe`.
Log publication: `dace265c962764d72a2fb6bce7765218262e5c9c`; its sole parent is the execution HEAD.
Execution summary SHA256: `19f04f4ac6001fe95de9c0c5b74c745df07e4c485a7b3d13703d9be53cd223c7`.
Envelope SHA256: `91ab77ff7795c66de317f67e8087db3bcb5c9e51e4c5a4e85e149beaddcd9e59`.
Native CRLF log 130161 bytes matches publication metadata; terminal FAIL is execution-valid.

| Selector seed | TRAIN | HOLDOUT | Runtime command decisions | Complete candidate/oracle trajectories |
| --- | ---: | ---: | ---: | ---: |
| 354001 | 64/64 | 62/64 | 2760/2880 | 270/360 |
| 354002 | 64/64 | 62/64 | 2700/2880 | 180/360 |
| 354003 | 64/64 | 64/64 | 2880/2880 | 360/360 |
| 354004 | 64/64 | 64/64 | 2880/2880 | 360/360 |
| 354005 | 64/64 | 62/64 | 2700/2880 | 180/360 |

All TRAIN 320/320 are correct; HOLDOUT 314/320 (98.125%), with only 2/5 exact seeds.
All six heldout errors are English, five DO and one NEGATED. Runtime choices are
13920/14400, full trajectory parity 1350/1800 and fresh query correctness 28530/32400.
Primary exact paths 1080/1440 and original6 stress 270/360 contrast with an exact
oracle-kind comparator. All 150 registered groups reconcile to those totals.

NOOP has 30 false mutating proposals and 90 downstream model calls. Its zero adopted
MemoryOps does not mean unchanged session state: the executed observe path retains
observations/index/work and publishes generation even after rejected paired writes.
This effect is inferred from exact aggregate work and source; raw per-step native
trajectories were not independently replayed. Each NOOP string is assigned to one
of four lifecycle positions, not tested at every position. Actual-generation lease
guards pass in 1800/1800 trajectories per arm; this does not repair wrong commands.

All 246 native current tests in 8 modules pass with exact IDs and zero failures/errors/
skips. Historical 7010 and shared 80 evidence is reused without rerunning. All 10
supervised processes exit 0 and both native lock probes pass. The 2482-file source
closure, 18920 logical runtime descriptors, certificate and 9 direct inputs are bound.
Fifteen new selector instances include exactly 5 trained owners/optimizers and 2000
updates; all 17 inherited models stay frozen. Final saved verification runs 0 neural
forwards. Exact final rereads cover 21441/3950852368 and 21443/3950855900 files/bytes.
Three independent acceptance audits pass; [readiness](verification-baseline-readiness.md#c354-accepted-consumer)
records their hashes and limits. No native science or tests are rerun for acceptance.

Keep `runs/c354-text-memory-commands-992a0d7007c04abf9380efd39ea91abb/` in full,
including all 8 science outputs, weights, context, receipts/logs, candidate,
verifier evidence, summary and envelope. Separately retain
`runs/c354-attempts/64dac3f830a3d741f52554a90f7e84a621018dfe.json`.
Native weights/runtime and 5 large
raw science outputs were not independently downloaded; exact public evidence and
reviewed native validation remain the stated acceptance boundary.

## Prior accepted evidence — C353

Stage: **V5-F-SESSION-RESUME**. Experiment: **C353-v5f-session-resume**, revision **C353-R0**.
Acceptance: [result, evidence and reference contract](experiment-ledger-addendum-c353-acceptance.md).
Unchanged design: [session persistence preregistration](c353-session-resume-preregistration.md).
Unchanged operation: [execution registration](c353-execution-registration.md).

| Identity | Value |
| --- | --- |
| Independently reviewed source | `032b86ad1dbd4c1f0a3121276dffb748b8c3d46e` |
| Scientific execution HEAD | `2e297b415bfbbd99d297666ab2a0fa6541bcff0b` |
| Log publication; sole parent is execution HEAD | `c84ff1dddd0136efcc8e9b7644f0b86a27e4e6d1` |
| Execution registration SHA256 | `e0fd53a7dd0d04c9fcea93b9bd1b8b29fe486788ebbcdad642c2507ab7e54b3c` |
| Execution summary SHA256 | `c93c19682e818e90fd27f79429f132c4c015a6ffaf68cbbae91bbfe122c53405` |
| Final envelope SHA256 | `bb431ac5fa8653af0d9816650e2695b1dcd9df97ec5fe7ed0603efb63be55dec` |
| Context SHA256 | `e6c8f90212b190e2cc9f0fbfd2d2868379d3bf1b49d3b8701d06714bf7c0c1f6` |

c353_post_authoring_review = PASS
c353_reviewed_source_head = 032b86ad1dbd4c1f0a3121276dffb748b8c3d46e
c353_result_acceptance = ACCEPTED

The publication adds only `docs/experiment-run-logs/c353/latest.log` and `latest.json`.
The Git LF log (261508 bytes) reconstructs exactly to the native CRLF log (261678
bytes), SHA256 `72ee2636a57cb68ffff2d89b65aa622b243e9eba7d3b0b433fde99fe1595bd50`.
The final native status is PASS with `run_execution_valid = true`.

| Deciding criterion | Accepted result |
| --- | ---: |
| New uninterrupted session equals unchanged C352 reference | 1800/1800 |
| Serialized state equals uninterrupted state | 9000/9000 |
| Restored current state and remaining lifecycle equal uninterrupted execution | 9000/9000 |
| Registered seed/stack/language/length/cut groups | 750/750, each 12/12 identical |
| Resumed state observations | 27000 |
| Correct resumed fresh query decisions | 54000/54000 |
| Restore forwards, all five model families | 0 |
| New training / checkpoint weight writes | 0/0 |
| Frozen model fingerprints | Unchanged |

The 120 fixed cases, five text seeds and three fixed memory stacks give 1800
sessions. Each has HOT, COMMITTED, REPLACED, RETRACTED and ENDED_SCOPE restore cuts.
Stale-request and foreign-owner guards pass. Semantic quality is reported separately:
restored primary suffixes are 7200/7200 exact with 43200/43200 correct decisions;
original6 stress suffixes are 1800/1800 with 10800/10800. These alternatives are not
9000 independent language examples, and this subset does not repair C350's broader gate.

All **127 current native tests in four modules** pass: C352 helper 30, new session
30, scientific evidence 27 and executor 40. Exact planned/started/success IDs match,
with zero failures, errors, skips, expected failures or unexpected successes.
The accepted 7010 historical plus 80 shared Q1 tests are reused without rerunning.
All seven supervised processes exit 0: four tests, producer, fresh consumer and
saved-only verifier. Both lock probes pass. The 2465-source-file closure, complete
qualified runtime, certificate and same nine direct inputs are bound. Independent
final uncached rereads cover 21416 files /3915002216 unique bytes; parent rereads
cover 21418 /3915005173. All three independent acceptance audits pass.

[Readiness](verification-baseline-readiness.md#c353-accepted-consumer) records exact
review receipts and source/runtime protection. Remote reviewers reconstructed the
context, receipts, six child logs, plan, validation summary and candidate/envelope.
They did not independently rehash native runtime binaries/model tensors or replay
four large raw outputs. The verifier log lacks a standalone published hash; its
source-emitted span and byte delta are reconciled without claiming an independent
hash match. Native checks remain bound to reviewed execution source and public records.

Retain the entire native folder
`runs/c353-session-resume-9870a9a98b1a4f849d1b6834b9c3909b/`, including all six science
outputs, context, attempt marker, current-test evidence, phase receipts/logs,
candidate, verifier receipt/log, final summary and envelope. Raw outputs and model
weights remain local. No native science, models or qualification are rerun for acceptance.

## Accepted experimental reference contract

Keep `fold_lm/v05/text_memory_session.py` as the bounded experimental reference for
typed observation, commit, retraction, scope end, query, checkpoint and restoration
under trusted expected identity. It preserves complete current H1/H2 state,
clocks, factor/provenance records, tombstones, ended scopes, known names, frozen
bindings and retained raw observations/index. H2 aggregates are checked against
factor records. A fresh RequestSession owner is created after restoration.

The contract remains two known roles, fixed namespace/scope semantics and the
registered frozen models. Operation/source/time metadata is trusted. Hypothesis
persistence, arbitrary language and learned metadata expansion were not tested.
The caller supplies an external expected checkpoint digest and binding; no live
request lease is transported across processes. Durable latest-version enforcement,
crash/fsync behavior, concurrency and distributed ownership are not established.

Restore uses zero neural forwards but does read/hash raw bytes for integrity.
Consumer text inference handles future replacement observations. Total registered
text work is 8400 forwards /16800 rows; no past text is inferred during restore.
The 16178220-byte sum of 9000 alternative checkpoint payloads is not one resident
session. Storage fragments overlap. Raw integrity I/O, candidate-scan count and
peak RAM/VRAM were not measured. No speed, compression, long-history performance,
production adoption, general language capability or Gate F claim follows.

## Prior accepted evidence — C352

The [C352 acceptance and reference contract](experiment-ledger-addendum-c352-acceptance.md)
remain fixed. Scientific execution: `e9de96d7eba43ee8057c3c6427b34b82fd4641ce`;
log publication: `ee1e83e2df66ee8a2242f0172f85bfe0ae203a75`;
reviewed source: `12b3509ead504f142c587ecc3da8b1df21881e61`.
Summary SHA256 `b18a0c0002f7105e8dfcc6e90a04c4eef804623bab1922e9f295b421d712ed1c`;
envelope SHA256 `290ab25e45675e157c02ca4670207ffd0c364b61220951e213cde119311ed0eb`.

All 2160 candidate/oracle trajectories and 21600 fresh decisions were correct;
candidate primary 1440/1440 and original6 stress 360/360 were exact. The 59 current
native tests passed, with 7010+80 accepted Q1 tests reused. This established the
bounded actual-text-to-memory connection using five mean_ce text seeds and three
fixed memory stacks. It covers two-fact text with repeated a/b or 甲/乙 names,
values 0/1/2, both fact orders, lengths 2..5 primary and 6 stress. The prompt subset
is 1/18 of C350's broader normal cohort per length, seed and arm. Names and
operation/scope/source/time metadata are trusted; later queries use the numerical
bank and frozen Coverage/Selector/Reader without text forwards.

Retain `runs/c352-text-memory-connection-302c55158759447ab6e78c7d4a956789/` in full.
C353's new reference-comparator work is counted in its own registration and does
not reopen or rerun this accepted C352 native attempt.

## Operational state

Branch: **feat/sft-target-loss**. Retained native project Python:
`.venv-py31315/Scripts/python.exe` in the user's existing Windows checkout.

**C350-VERIFICATION-BASELINE-1 QUALIFIED / ACCEPTED**
post_authoring_review = PASS
reviewed_source_head = 1eb7d84f5f0174d318b1c0107aa6d36bdb20043c
qualification_acceptance = ACCEPTED
accepted_certificate_sha256 = c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5
qualification_invocation_head = ddf81e1d1df34ab71fda7be17e700a4275839ad0
qualification_log_publication_head = 8c1eddf87835877e32febc18376dd4d6f823fea3

Retain `runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json`,
4509070 canonical bytes. [Qualification history](verification-baseline-readiness.md)
records its 7010/251 historical and 80/4 shared tests, 255 module receipts/logs,
261 supervised exits and 6 cleanup probes. Publication-time NOT_YET_REVIEWED
metadata remains historical evidence. Q1 itself ran no C350 cohort training,
C351 diagnostic or later consumer science; C352 and C353 have separate accepted executions.

C352 is the first accepted consumer and C353 is the next accepted consumer. Runtime identity
`15505b4d87633de82fafdb0889f50bed498031308e74a3fbbdd8f5e007af9122`
matches Q1, C352 and C353. Native runtime is Windows/Python 3.13.15/Torch 2.10.0+cu130/NumPy 2.3.5,
intra-op threads 2, default dtype float32; text models/numerical banks use explicit
float64 and learned memory models float32. The runtime has 18920 logical
descriptors and 18919 unique paths because the Python executable is listed twice.

The initial Q1 virtual-module preflight skip, R1 correction and C352 metadata-EOL
preflight skip remain recorded in readiness. Successful C352 context reconstruction
binds Q1 latest.json to exact LF bytes after the guarded repair. The failed local
bytes were not captured by this scientific log. Neither skip is a scientific negative.

## Historical evidence and deferred C351

C350 acceptance: [C350 report](experiment-ledger-addendum-c350-c351.md).
Execution `5ace50aa451bca94f37e4b6438285b66c8b591a6`; publication
`7b0aaea30269e3e08f89b59adda948e5ab2944c6`.
Retain `runs/c350-query-swap-aux-86ca8651c96d4eefb5f79c8ec66b4625/`,
including its 515 outputs. Science summary SHA256
`aab3c8e03228b60167ea8a7f06a13584bc7bafb5d5173ee92aa26b3914a44b95`;
envelope `ee393709d7a641d3fd25a09ed4ebcf53ecd5bbeb7ecb835e2de519b567930cf3`.
C350 candidate/control complete gates remain 3/5 and 2/5, nonregression 114/120,
all four strict interior gains/headrooms 0. Original6 remains unresolved in its
broader scope. C349/C348/C347 accepted artifacts and prior failure histories stay
retained; C347's original access-violation cause is unknown.

C351's unchanged seven source/launcher/preregistration files remain at original
registration `de988c6f1025c0180cedfa522820a5b1d3aec6ac`, reviewed readiness
`44dc0bee1f55cdb6ff83d76290649d6eba6665cf`. See its
[preregistration](experiment-ledger-addendum-c351-preregistration.md) and
[review](c351-post-authoring-review.md). Its number is reserved, not reused.
Original handoff archive: `docs/handoff-history/c351-pre-strategy-transition.md`,
13634 bytes, SHA256 `93ace6146599ee670dc3df5496fb8732851add5140012a5d077691d0669a78ab`.
Resumption requires an explicit research decision and review of a new invocation HEAD.

## Next decision and stop boundary

[Explicit review](confirmed-memory-commands.md) is implemented as a serial
in-process adapter on the typed reference. The software check used 77 tests
and a separate replay of 1920 public decisions at six session cuts. All 11520
unauthorized offers left session state unchanged. These checks used toy model
weights, not native learned session inference. Host approval can still be
wrong. Do not grant mutation authority to a selector.

C357-R1 is accepted as a valid negative. The initial R0 failure is historical;
preserve both attempts and Q1. Its narrow allocation comparison is closed.
C358 is also accepted valid negative and its registered core-contribution
comparison is closed. Its six conditions all fail, with a full-arm TRAIN
limitation. Do not tune, exclude seeds or rerun C358 to seek a passing result.
C359 separately established a real-language learning control with ACCEPTED PASS;
it is not a revised C358 comparison. Its observed TEST articles are now exposed.

The [next evaluation design](command-understanding-evaluation-after-c357.md)
prepares independent language groups, unseen frame/phrase strata,
intent-changing contrasts, error-direction scoring and total resource
accounting. Existing C354–C357 examples and errors are exposed development
material. C358 completed the first prospective frame comparison and simple
GRU control; its corpus and errors are now exposed development material too.
Its cold semantic strata remain secondary; a designed short
corpus does not fulfill the whole broader-language evaluation program.

The [next-generation direction agreed on 2026-12-10](https://github.com/akakishi04/fold/blob/dcf6351bf38764cb34aaad454f77f2d46f45ae4b/docs/proposals/next-generation-fold-design-direction-2026-12-10.md)
is preserved. Hierarchical shared bases, structural growth/contraction,
heterogeneous computation and FFN-equivalent redesign are research
directions. Particular formulas, layouts and names are undecided.
This does not revise the v0.5 gates or authorize a new run.

The [post-C358 decision](research-direction-after-c358.md) separates language
learning, current-core usefulness and Shared Basis compression. C359 implements
the first learning baseline with a finite dataset, article splits, causal byte
I/O, saved continuation, fixed NLL gates and complete local logit evidence.
The old attention/capsule LM and current v0.5 source are retained unchanged.
The [hypothesis review](https://github.com/akakishi04/fold/blob/eefc6311bb63e6df38ca284b0535c16db33b0a0a/docs/proposals/hypothesis-review-2026-12-11.md)
supplies design conditions; specific formulas and new architectures remain
undecided. The bounded archive was acquired and its deterministic data manifest
verified during authoring, without model construction, fitting or inference
on the registered text. C359 software uses invented fixtures for its checks.

C359 and C360 implementation and evidence are accepted and immutable.
C360 closes the fixed two-step core recipe as a valid negative. Do not widen,
lengthen, add seeds or rerun the same comparison to seek PASS. The small gain
over the capacity control and the additional update time are retained together.
GRU controls remain comparison references; this core is not adopted as the
default language path. All observed C360 TEST data are exposed development
material. A later scientific comparison needs its own question, data policy,
budget, preregistration and independent review.

The [post-C360 decision](research-direction-after-c360.md) selects closure and
reference integration. The [frozen-state precision/runtime design](runtime-precision-bridge-design-after-c360.md)
separates a new CPU float64 adapter from precision conversion and GPU execution.
It preserves all nine FINAL owners, exposed input identity, per-window hidden
reset, causal/padding semantics and zero training. That design is now implemented
and registered as C361 under the fixed preregistration linked above. It is a
frozen-model precision/runtime question, with no new architecture or language
capability claim. Native numerical results remain unjudged.

The [2026-12-12 self-forming architecture outline](https://github.com/akakishi04/fold/blob/8d18d1877a54baef6797b5bdb27f8819b6381ec3/docs/proposals/self-forming-variable-dimensional-architecture-2026-12-12.md)
remains a research direction, with mechanisms and performance undecided. It does
not change current v0.5/Gates or authorize a new experiment. Main-only documents
and code must remain byte-identical during integration.

The acceptance handoff is archived byte-exact at
`handoff-history/c360-before-runtime-design-transition.md`, 34769 bytes,
SHA256 `92f40ccd1fb9f6844089332a724ac4926ecabd460066825039f0417336bec0e6`.
Acceptance commit: `0aaa39e65e267ba0f3a46e04cd8b5423f6077cf3`.
The result and this subsequent integration/design are separate commits.

The parent loader and CPU reference adapter were prepared before C361 registration.
The [read-only FINAL loader](../fold_lm/v05_benchmarks/c360_final_parent.py) and
its eight fixtures remain at `d8c3eb513bf4c80171fbc4807f587c2e27dd26ba` /
`b69e9b140cf83033b4ff4150bc71d6c27336001b`. On 2026-12-12 (Japan time), the user
reported completion of those eight tests; no native console log was supplied.
An independent review of exact remote source at
`2affd1e6b109ce63e3aa30f4a4835237a6fdd794` separately passed all eight fixtures
on Linux/Python 3.12.16/NumPy 2.3.5 and found no prepared-loader blocker.

The [separate frozen CPU float64 adapter](../fold_lm/v05/c360_cpu_reference.py)
and [14 invented-fixture tests](../tests_lm/test_v05_c360_cpu_reference.py) now
preserve the original C360 calculation and input/state semantics. Author-side
checks pass 14/14 under Linux/Python 3.12.16/Torch 2.10.0+cpu/NumPy 2.3.5.
[Implementation and review evidence](c360-cpu-reference-adapter-review.md)
records the scope and remaining work. Independent review of exact remote source
`06040e916ba71e1fbdab6e0efa713a596cce9c79` is PASS: actual enumeration and
execution pass 22/22 (8 loader + 14 adapter), Pyflakes has zero findings, import
performs no model construction, and accepted source/tests remain unchanged.
The 14-case adapter suite subsequently passed within the invalid C361 R0 attempt; this is an observed module success, not a completed scientific execution.

adapter_post_authoring_review = PASS
adapter_reviewed_source_head = 06040e916ba71e1fbdab6e0efa713a596cce9c79

On 2026-12-12 (Japan time), the user rejected software-test-only handoff rounds.
The previously issued standalone 14-case command remains WITHDRAWN. Its suite
subsequently ran within integrated C361 R0, without a separate software-only
handoff. That observed success does not validate the failed complete attempt.

C361 R0 reached the native GPU prerequisite and failed on the precision accessor
before learned-model measurement. The next operation is the reviewed C361 R1
execution recovery described above. Its single invocation includes the necessary
current checks and continues into frozen-model measurement, saved verification
and publication. Completion is followed by remote log review and the numerical/
resource decision. Do not issue another user-only software-test round.

No actual C360 learned weights or registered corpus were executed by the author.
Author checks used invented fixtures; native numerical/GPU success is not
assumed. C360 and all accepted sources/tests remain unchanged. C351 remains
deferred. Preserve failed attempts and accepted native artifacts; no automatic
retry, threshold changes or reuse of the old C360 command.

## Inherited regression compatibility seals

C272 manifest:89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
Retain this permanent seal and immutable acceptance references. Never edit
accepted/pinned source or tests to track mutable ACTIVE or latest-log state.
