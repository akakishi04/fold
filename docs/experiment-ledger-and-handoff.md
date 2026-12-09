# FOLD experiment ledger and handoff

Updated: 2026-12-09 Japan time.
Conversation protocol: docs/experiment-conversation-handoff-protocol.md, Current response format v3.
Current mode: C353 typed session persistence active after independent committed-source review; native execution not yet performed.

## Formal state

Gate A/B PASSED; Gate C/D PASSED in measured scope; Gate E PASSED; **Gate F NOT PASSED**.
**C352 ACCEPTED PASS (BOUNDED FROZEN TEXT-TO-MEMORY PILOT).** Native execution valid.
**C350 ACCEPTED VALID NEGATIVE.** Candidate gate false; eligible seeds 3/5.
**C351 DEFERRED UNEXECUTED / NOT JUDGED.** No scientific result or invalid attempt is implied.
C349 remains ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY); C348 remains ACCEPTED VALID NEGATIVE.
C347/C345 diagnostic acceptances and C346/C344 valid negatives remain fixed.

**C353 ACTIVE / NOT YET JUDGED.** Native scientific execution is pending.
c353_post_authoring_review = PASS
c353_reviewed_source_head = 032b86ad1dbd4c1f0a3121276dffb748b8c3d46e
The next decision is to test persistence and fresh-process continuation of the bounded C352 reference.
Do not rerun C352, Q1 or accepted C344..C350, and do not invoke the deferred C351 command.
No new training, Gate promotion or production adoption is authorized by this acceptance.

## Active next work — C353

Stage: **V5-F-SESSION-RESUME**. Experiment: **C353-v5f-session-resume**, revision **C353-R0**.
Design: [session persistence preregistration](c353-session-resume-preregistration.md).
Operation: [execution registration](c353-execution-registration.md).

The new question is whether a complete current typed memory state can be saved,
restored in a fresh Python process and continued with the same actual operations,
state, answers and provenance, without historical text/model inference. The new
reusable reference API is `fold_lm/v05/text_memory_session.py`. This is an explicit
new development decision after acceptance, not a rerun of C352's saturated endpoint.

C224..C230 already studied replay, ordinary retained state, checked-factor reuse,
update/query costs and prepared capsules. C230 closed that local optimization track.
C353 does not repeat it or claim an unmeasured speed/storage advantage.

The intervention is typed persistence and restoration. All five C350 mean_ce seeds,
three memory stacks, 120 C352 cases and existing learned/numerical components stay
fixed. The 1800 sessions have five cuts each: HOT, COMMITTED, REPLACED, RETRACTED and
ENDED_SCOPE, giving 9000 restorations. Each restored case is queried immediately
and continues through its remaining lifecycle: 27000 resumed state observations,
54000 fresh query decisions. Text inference is 4800 producer plus 3600 resumed-future
calls, 8400 total/16800 rows. Historical text inference at restore must be zero.

The gate is exact persistence/continuation fidelity and request guards, with the
unchanged 1e-10 numerical tolerance. Original semantic accuracy is reported separately;
an identically preserved wrong prediction does not become language capability.
Fresh owners replace live request objects; no portable lease, durable latest-version
registry, crash/fsync guarantee, concurrency or Gate F claim is made.

Current tests comprise **127 tests in 4 modules**: unchanged C352 science 30, new
session 30, scientific evidence 27 and executor 40. Counts and ordered IDs are sealed
from actual loaders in the execution registration. The
native path has seven supervised phases: four current test workers, producer,
consumer and saved-only verifier. Reuse the accepted 7010 historical +80 shared
test evidence without rerunning it. Consume the same nine protected model inputs.
All fourteen post-Q1 additions and three original C352 files are explicitly pinned.

Independent review of the complete committed source, tests, launcher and manifests
passed at `032b86ad1dbd4c1f0a3121276dffb748b8c3d46e`, tree
`b3c4d6bb5a333c8f532ef46bcd6692310a0ebc9a`, retrieved in a fresh network checkout.
The remote software suite passed all 127 tests in 71.869 seconds with no excluded
tests or failure categories. Its tested source was `5f060041461aaf149579ce66f50d98f941afb7f4`;
the subsequent reviewed correction changes only the preregistration's numeric-audit
unit. Every code/test/launcher byte and all registration seals remain identical.

Three independent reviews cover runtime/launcher, session/science and source/input
closure. [Readiness](verification-baseline-readiness.md#c353-reviewed-active-consumer)
records their exact receipts, source preservation and review limits. No native
weights, science or qualification were executed by these software reviews.

This activation changes only README, this handoff and readiness, preserving the
entire reviewed noncontrol blob map. Use the unchanged `tools/invoke_active_v2.ps1`
with the exact activation commit as ExpectedHead, from `feat/sft-target-loss`.
After the native run, retrieve the published C353 console evidence before judging
the result or deciding further work. C354 is not registered.

## Latest accepted evidence — C352

Acceptance and reference contract: [C352 acceptance](experiment-ledger-addendum-c352-acceptance.md).
Stage: V5-F-TEXT-MEMORY-CONNECTION. Experiment revision: C352-R0.

| Identity | Value |
| --- | --- |
| Scientific execution HEAD | `e9de96d7eba43ee8057c3c6427b34b82fd4641ce` |
| Log publication; sole parent is execution HEAD | `ee1e83e2df66ee8a2242f0172f85bfe0ae203a75` |
| Independently reviewed source | `12b3509ead504f142c587ecc3da8b1df21881e61` |
| Registration SHA256 | `93dbc874069112a0153540bc9010e43bb3070b295f4262165ce16eb627e8958a` |
| Execution summary SHA256 | `b18a0c0002f7105e8dfcc6e90a04c4eef804623bab1922e9f295b421d712ed1c` |
| Final envelope SHA256 | `290ab25e45675e157c02ca4670207ffd0c364b61220951e213cde119311ed0eb` |
| Context SHA256 | `8d7c03ca5f11bf0a57e08337c5fdf6f82f2609911dbb7a63605791101f280407` |

The publication adds only `docs/experiment-run-logs/c352/latest.log` and `latest.json`.
The original native CRLF log is 63443 bytes, SHA256
`06cf0a4d4a95058faf30e86bd98139773a0947afae373e2e09475c7ad9120f00`;
the Git LF form is 63355 bytes, SHA256
`ea0e0abfaa3322354bd3d60c30be8020cd1e376233f2ed299162c0816599585e`.
Exact reconstruction matches publication metadata. Terminal status is PASS and
`run_execution_valid = true` after all four supervised child exits 0.

| Arm and stratum | Exact trajectories | Correct fresh decisions |
| --- | ---: | ---: |
| Candidate mean_ce, primary | 1440/1440 | 14400/14400 |
| Candidate mean_ce, original6 stress | 360/360 | 3600/3600 |
| Oracle, primary | 288/288 | 2880/2880 |
| Oracle, original6 stress | 72/72 | 720/720 |
| Total | 2160/2160 | 21600/21600 |

All 180 seed/stack/language/length/arm cells are exact: 12/12 trajectories and
120/120 decisions each. Every text seed has primary 288/288 and stress 72/72.
Rejected writes are 0. The fixed exact score also checks actual Writer actions,
8 stale-request rejections per trajectory, numerical reference agreement and
observed provenance/export. There are 17280 stale requests, no text forward at
later query time, and no new training or frozen-model changes.

Current native tests: **59 in 2 modules**, science 30 plus executor 29; exact
ordered started/success IDs, zero failures/errors/skips/expected failures/unexpected successes.
Reused Q1 evidence: **7010 historical plus 80 shared tests**, not reexecuted.
Source 2453 files, full qualified runtime, certificate and 9 direct scientific
inputs were bound. Independent final uncached rereads cover 21397 files and parent
rereads 21399 files; both native lock probes pass. All three acceptance reviews
pass. Exact receipts, hashes, timing scopes and remote-audit limits are in the addendum.

Retain the complete native folder
`runs/c352-text-memory-connection-302c55158759447ab6e78c7d4a956789/`.
Its five science outputs are `connection-plan.json`, `text-bindings.json`,
`lifecycle-results.json`, `component-fingerprints.json`, `validation-summary.json`;
keep the context, receipts/logs, current-test evidence, candidate, summary and
envelope as well. Raw outputs/checkpoints stay local; do not publish them or delete
the retained attempt. Original logs and registration remain unchanged.

## Bounded reference contract and interpretation

All five frozen C350 mean_ce seeds 350001..350005 feed three prospectively fixed
memory stacks (12 models). This is not all 81 memory seed combinations.
Observation inputs are two-fact text, two known names in alpha/beta order and a
source identity. Namespace role, operation, scope and observation time are trusted.
At initial and replacement write boundaries, extract both names in one two-row
forward, using the unchanged 64-slot UTF-8 prompt and unrestricted 256-class argmax.
ASCII 48/49/50 map to scalar -1/0/+1; all other winners are rejected without truth repair.
Actual Writer classes drive HOT, COMMITTED, replacement, retraction and ended-scope memory.
Later queries use Coverage/Selector/Reader and the numerical bank, with no text forward.

Supported fixture: repeated a/b or 甲/乙 names, values 0/1/2, both fact orders,
lengths 2..5 primary and 6 stress. Each length uses 48 unique extraction prompts
per text seed (96 presentations across initial/replacement observations), a strict
1/18 subset of C350's 864 normal prompts per length, seed and arm. The 2160
trajectories are structured fixture/model combinations, not independent new text samples.
The original6 subset PASS does not recover C350's broader gate or identify which
excluded name/profile/value condition caused its failures.

This establishes the registered connection from actual text predictions to the
frozen memory lifecycle. Learned metadata extraction, arbitrary names/free-form
language, realistic long-history scaling, total resource cost versus full history,
Gate F and production adoption remain unestablished. Warm raw replay bytes = 0
describes this pilot query path, not total process I/O or a cost advantage.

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
C351 diagnostic or C352 science; C352's later accepted execution is separate.

C352 is the first accepted consumer of that evidence boundary. Runtime identity
`15505b4d87633de82fafdb0889f50bed498031308e74a3fbbdd8f5e007af9122`
matches Q1. Native runtime is Windows/Python 3.13.15/Torch 2.10.0+cu130/NumPy 2.3.5,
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

The two priorities in [research direction after C350](research-direction-after-c350.md)
are completed: accepted reusable verification and accepted bounded text-to-memory
connection. C352 remains closed. The user subsequently asked to continue development;
C353 fixes the new persistence decision, comparator, workload, accounting and gate
before any native result. Preserve prior regression domains and all fixed model
combinations; no new loss or favorable seed selection is introduced.

Source review has passed and C353 is now the unique ACTIVE experiment. The unchanged
versioned dispatcher resolves C353 from Formal state and validates the exact
ExpectedHead before execution. An old ExpectedHead never authorizes another C352
attempt. Retain all attempts and do not requalify or rerun automatically. A preflight
skip requires inspection of its reported cause; a claimed invalid attempt stays
preserved for same-C recovery. Publication-only failure transports the retained
closed log without repeating science.

Acceptance changes three existing mutable controls and adds one acceptance document
at `docs/experiment-ledger-addendum-c352-acceptance.md`. That new document is a new
noncontrol path, not part of the earlier C352 source review/registration. Every
pre-existing noncontrol blob and the original publication logs are preserved.
A future consumer must explicitly declare/pin all post-Q1 additions, including
this document and the four C352 additions; never widen the old registration or
label this later tree source-identical to the accepted invocation.

## Inherited regression compatibility seals

C272 manifest:89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
Retain this permanent seal and immutable acceptance references. Never edit
accepted/pinned source or tests to track mutable ACTIVE or latest-log state.
