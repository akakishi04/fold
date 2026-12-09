# FOLD experiment ledger and handoff

Updated: 2026-12-10 Japan time.
Conversation protocol: docs/experiment-conversation-handoff-protocol.md, Current response format v3.
Current mode: C353 remains accepted and closed; C354 command-kind learning passed independent committed-source review and is ready for one native invocation.

## Formal state

Gate A/B PASSED; Gate C/D PASSED in measured scope; Gate E PASSED; **Gate F NOT PASSED**.
**C353 ACCEPTED PASS (BOUNDED SESSION PERSISTENCE FIDELITY).** Native execution valid.
**C352 ACCEPTED PASS (BOUNDED FROZEN TEXT-TO-MEMORY PILOT).** Native execution valid.
**C350 ACCEPTED VALID NEGATIVE.** Candidate gate false; eligible seeds 3/5.
**C351 DEFERRED UNEXECUTED / NOT JUDGED.** No scientific result or invalid attempt is implied.
C349 remains ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY); C348 remains ACCEPTED VALID NEGATIVE.
C347/C345 diagnostic acceptances and C346/C344 valid negatives remain fixed.

**C354 ACTIVE / NOT YET JUDGED.**
c354_post_authoring_review = PASS
c354_reviewed_source_head = a4156bad81e9a1aa1c4bbaccad4130e671694f68
The user explicitly requested advancing development after C353 acceptance.
Retain the accepted C353 persistence reference; the new question is command-kind learning.
Do not rerun C353, C352, Q1 or accepted C344..C350, and do not invoke deferred C351.
C354 registers training of five new command selectors only; the accepted text and memory models remain frozen.
Gate promotion and production adoption are not claimed.

## Active work — C354

Stage: **V5-F-TEXT-MEMORY-COMMANDS**. Experiment: **C354-v5f-text-memory-commands**, revision **C354-R0**.
Design: [command-kind preregistration](c354-text-memory-commands-preregistration.md).
Operation: [execution registration](c354-execution-registration.md).

C352/C353 still receive the operation kind from the caller. The new decision is
whether a bounded learned command-text selector can replace that trusted field
while driving the existing frozen value/memory path correctly. The selector sees
only command UTF-8 bytes. The two-fact payload, known names, source, time and
scope/target authorization remain separate trusted inputs. Existing C350 value
prompts, all five mean_ce text states, three fixed memory stacks and C353 session
methods stay unchanged.

Outputs are ASSERT, REPLACE, RETRACT, END_SCOPE and NOOP. The latter includes
negated instructions, quoted descriptions and questions about operation meanings.
Actual predicted classes drive the session, including wrong choices and logical
rejections; there is no gold correction or fallback. COMMIT remains explicit
storage maintenance. The oracle-kind comparator runs in a separate session after
the candidate, and cannot supply its state or answers to the candidate.

The prospective 128 authored EN/JA commands split into 64 TRAIN and 64 HOLDOUT
combinations of familiar phrases and frames. Each split has four examples per
mutating class and 48 NOOP examples. Class-balanced CE weights are
`[1,1,1,1,1/12]`. Five fresh 9221-parameter selectors (seeds 354001..354005) train
for 400 full-batch Adam updates each: 2000 updates, 128000 command presentations,
5688000 nonpadding tokens. The existing uncompressed FOLD byte/core architecture
has width 16, two modules, two internal steps, 128 fixed byte slots and a new
instance-local five-class output. No shared-core advantage is claimed.

Selector/text seeds pair by index; all three memory stacks and all 120 unchanged
C352 cases are retained. This gives 1800 candidate/oracle pairs, eight commands
plus an explicit commit per arm, 32400 post-step states, 64800 fresh queries and
64800 prebound request probes. The candidate makes 14400 command predictions.
The 640 direct command-evaluation rows are replayed from final JSON selector
states in another 640 rows. These are structured combinations, not independent
new language samples or all 25 selector/text seed combinations.

The fixed gate requires every seed's held-out command to be correct, all runtime
command choices correct, complete state/action/answer/provenance parity, no false
mutation or downstream model work on NOOP dispatch, and actual-generation request
guards. Original value/Writer/memory accuracy remains separately reported. A
well-formed negative stays valid; source/protection/schema/incomplete-work faults
remain invalid same-C recovery. New command text/selector identity are not added
to C353 checkpoints; command-adapter persistence is outside this experiment.

Current software plan: **246 tests in 8 modules**, followed by one scientific
worker and one saved-only verifier: ten supervised phases. Reuse the accepted
7010 historical and 80 shared tests without rerunning them. Q1's native runtime,
certificate and the same nine protected input files remain required. All 2132
preexisting noncontrol blobs are preserved; fourteen new C354 paths make the
complete post-Q1 addition set 29 paths, with 32 explicit consumer pins.

Prepared source `a4156bad81e9a1aa1c4bbaccad4130e671694f68` passed three independent
committed-remote reviews. The complete remote software suite passed 246/246,
with exact planned/started/successful IDs, zero failures/errors/skips and preserved
Torch global settings. All eleven new Python files compile with no free-name
findings; dispatcher, new launcher and publisher pass actual PowerShell AST parsing.
The observed prepared dispatcher skipped without science or publication. See
[review receipts](verification-baseline-readiness.md#c354-committed-source-review).
This separate activation changes the three mutable controls only; the reviewed
noncontrol map is exact. No native C354 scientific result exists. Keep every
native parent folder and attempt marker; C355 is not automatically registered.

## Latest accepted evidence — C353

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

The user requested the next development after C353 was accepted and closed.
C354 addresses the still-trusted operation-kind input. A PASS would support an
opt-in adapter for this bounded command/payload interface; a negative retains
trusted typed operation selection and must identify a concrete next design
choice before another experiment. C224..C230's earlier cost/replay track and
C131..C132's storage-fencing work are not repeated.

Acceptance-only documentation updates do not require a separate local pull.
Synchronize once as part of this reviewed execution command. The unchanged
versioned dispatcher must resolve exactly C354, with ExpectedHead equal to this
activation commit and review bridge to the source HEAD above. Only the three
existing mutable controls change after review. A preflight skip claims no attempt
and publishes no log. A claimed failure retains its folder/marker for same-C
inspection; publication-only failure never reruns science. Do not reuse an old
ExpectedHead, requalify, rerun accepted science, delete attempts or invoke
deferred C351 automatically. After the run, retrieve the remote console evidence
before accepting any scientific result or choosing another experiment.

C354 adds fourteen source/test/launcher/registration paths and updates only README,
this handoff and readiness. Existing accepted source, tests, launchers, logs and
registrations stay unchanged. All fifteen prior post-Q1 additions, including both
C352/C353 acceptance documents, are explicitly pinned by the new consumer.
No old registration is widened and no later tree is called identical to an
accepted invocation. C355 is not registered automatically.

## Inherited regression compatibility seals

C272 manifest:89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
Retain this permanent seal and immutable acceptance references. Never edit
accepted/pinned source or tests to track mutable ACTIVE or latest-log state.
