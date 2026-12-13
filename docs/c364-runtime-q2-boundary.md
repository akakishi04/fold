# C364-RUNTIME-Q2 — qualification limited to one C364 attempt

2026-12-14 Japan time. Prospective successor to the runtime consumer boundary
for **C364-R1 only**. This document is not a qualification result. The
authoritative handoff must identify a reviewed, executable source before use.

## Reason and authority

C364-R0 stopped before current tests or science because the complete runtime
fingerprint differed from accepted Q1. The subsequent independently audited
diagnostic proves that its observed runtime differs only in the PowerShell
installation, 7.6.10 to 7.6.11. All 17,816 non-PowerShell file descriptors and the
entire runtime identity remain equal. This establishes the current difference;
the R0 log did not retain the exact runtime observed at its own failure instant.

The existing [v1 boundary](verification-boundary-v1.md) requires investigation
and a named new qualification after runtime changes, and permits a separately
reviewed successor boundary. This is that explicitly scoped successor. It does
not change `verification_boundary.py`, its equality requirement, the accepted Q1
certificate, any old test, or any historical acceptance.

Qualification ID: **C364-RUNTIME-Q2**. Scope: **THIS_ATTEMPT**.
External acceptance remains **PENDING_EXTERNAL_REVIEW** during execution.
Passing its fresh verifier establishes readiness to execute the already
registered C364 science in that same held session. It does not create an
independently accepted reusable baseline certificate. The completed qualification
proof and scientific result must be reviewed together after publication. A later
consumer cannot silently reuse this qualification.

## Exact evidence anchors

| Evidence | Identity |
| --- | --- |
| Q1 certificate path | `runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json` |
| Q1 certificate SHA256 | `c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5` |
| Invalid R0 execution | `71ef4589757814b3bd99d5a7e6568faf05751459` |
| Invalid R0 publication | `9d30523bd4a961d75aef0cf00d81e81a0f70af57` |
| Diagnostic execution | `d90e1d9f3a79ad4843599657379c8016a3fcd68d` |
| Diagnostic publication and new source anchor | `c15ca88daf3d662be025a751aaa4864759f02cd9` |
| Diagnostic native log SHA256 | `3cce042f5c1ee781fea8c6ce62f1d6e2f463f6d910bca9a1054590b12517913a` |
| Diagnostic native log bytes | 281704 |
| Required new full runtime SHA256 | `ce908901714ed8626a178eaf65f8b58b519ea29b2d54070671d126551cf01416` |
| Required new inventory SHA256 | `c333389b0e10139b1e4ce9edf2768060f9b0cb12f035b34e3038058dbee2e237` |
| Required new file-map SHA256 | `8d2675f29b0e51f67cf0d659ded02673a3cf7f72c5b3d56b7571151a37f1f54e` |

The diagnostic has 846 complete, untruncated difference rows: 842 changed files,
one addition, one removal, PowerShell version, and the resulting file-map seal.
Every file difference lies under `powershell/`. Reconstructing the runtime from
the fixed Q1 runtime and all rows reproduces every observed digest. No package
version assertion or installation manifest substitutes for actual file hashes.

The successor authenticates the immutable Git publication and exact certificate,
validates difference completeness and expected old values, reconstructs the
entire new expected runtime, and then calls the unchanged full runtime collector
under native read leases. The **whole** current fingerprint must equal the new
expected fingerprint. Unknown additional changes, changed Python/Git/settings,
missing files, malformed evidence or incomplete scans fail. PowerShell fields
are never removed from the comparison.

## Source protection and historical attribution

All existing noncontrol blobs at the diagnostic publication remain unchanged.
The original Q1 frozen raw-byte source descriptors remain checked. Every later
addition and unqualified consumer path has an explicit current Git blob pin in
the new registration/control boundary. Mutable handoff/publication files remain
current controls, not inherited test successes. Actual source/runtime/input
bytes remain under native read leases through qualification, scientific work
and final rereads.

Q1's 7010 historical tests and 80 shared tests are retained as historical
evidence at their original runtime. They are **not** described as tests rerun or
newly qualified under PowerShell 7.6.11. All 80 shared tests are explicitly run
again in the current invocation, with new closed proofs. Historical C350 science
and its old raw artifacts are not needed for the new C364 science and are not
replayed.

The source audit of Q1's 251 selected historical modules found four selected
tests which actually spawn PowerShell, in the C347, C348, C349 and C350 execution
modules (`test_32_real_powershell_native_validation_failure_cannot_publish_or_run_science`).
Seventeen other selected modules mention PowerShell only in source/static
assertions. Those four process tests exercise their own historical launchers;
none is on C364-R1's execution path. They remain historical evidence without a
new-runtime claim. This scoped qualification does not certify every historical
launcher or arbitrary future PowerShell workflow.

## Fresh verification before science

The current plan is enumerated from real unittest loaders and exact ordered
test IDs, in `c364-r1-execution-registration.json`. It includes:

1. All four unchanged shared verification modules (80 tests).
2. All six unchanged original C364 modules (74 tests).
3. The new successor-boundary and R1 execution contract modules.
4. A separate actual-PowerShell interface probe on the installed 7.6.11 host.

Each selected test module runs in its own isolated interpreter. Every selected
test must start and succeed in order; no skipped, omitted, expected-failure or
unexpected-success test is accepted. Current counts are derived from the actual
plan, not inferred from historical receipts.

The shared publisher tests concern the operational Q1 publisher and the old
dispatcher. They do not establish the new live C364 shell interface. The
additional probe therefore uses the actual new dispatcher/launcher and the
unchanged experiment publisher in disposable local fixtures. Its scope covers
native arguments, spaces/non-ASCII text, environment handoff, UTF-8/Tee behavior,
exit/failure propagation, syntax of the real shell entrypoints, revision-aware
dispatch, preflight rejection, and experiment log publication to a local bare
Git repository. Fixture origins are local filesystem paths. No fixture push
contacts GitHub or changes the real repository. Fixture executor responses are
explicitly invented and cannot count as C364 science or native model results.

A fresh qualification verifier reads the context, exact module proofs/logs and
native probe evidence; independently hashes the current full source/runtime;
checks process identities and all plan bindings; and closes its native lease
session before emitting its readiness proof. The parent validates that proof
before launching the scientific worker. The scientific worker also requires
the bound readiness evidence. Partial tests, a failed probe, a changed runtime,
an unclosed proof or failed final reread prevents science.

## Scientific work and final verification

Execution revision is **C364-R1**. Scientific specification revision remains
**C364-R0**, byte-for-byte, including its seeds, TRAIN/DEV/TEST domains, fitted
models, thresholds, cost horizon, output schema and interpretation limits.
The original 74 C364 tests remain unchanged and selected.

After readiness passes, the same invocation executes the unchanged registered
learning/evaluation writer. A second fresh verifier checks the saved scientific
outputs without constructing models, optimizers, backward calls or neural
forwards, and checks the qualification binding again. Parent-held bytes remain
fixed until final uncached rereads complete. Only then may a valid scientific
summary be emitted. A valid negative scientific gate is published normally;
integrity failure is INVALID.

No native qualification or scientific population is run on the author platform.
Author fixtures and PowerShell parsing are preparation evidence only.

## Attempts and public evidence

The new namespace is `runs/c364-r1-attempts` and
`runs/c364-r1-local-operator-consolidation-<UUID>`. R0's marker and entire attempt
remain untouched. Reservation requires exact HEAD, branch, clean tracked tree,
unique reviewed C364-R1 activation and the pinned evidence. A consumed R1 marker
blocks a second attempt; no automatic retry, overwrite or resume is implemented.

`tools/invoke_active_v3.ps1` resolves C364 and its R1 execution revision from the
unique Formal state, then selects `tools/invoke_c364_r1.ps1`. Earlier dispatchers
and the R0 launcher remain unchanged. The R1 launcher performs reservation
before logging/publication, then executes qualification, science, saved
verification and publication in one call. Scientific failure is published;
preflight rejection does not publish a new attempt.

Only the console log and metadata go to the usual C364 `latest.log/latest.json`.
Q2 current evidence is clearly attributed to this attempt and remains pending
external acceptance. Full local context, probe evidence, current test receipts,
readiness proof, models and scientific files stay in the unique ignored folder.
Both earlier C364 publications remain addressable by their immutable commits.
