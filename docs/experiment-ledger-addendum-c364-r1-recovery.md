# C364 diagnostic acceptance and R1 execution recovery

2026-12-14 Japan time. **Valid diagnostic observation accepted; C364 scientific
result remains NOT JUDGED.** This is same-C recovery, not a new research question.

## Reviewed evidence

Diagnostic publication `c15ca88daf3d662be025a751aaa4864759f02cd9` has execution
HEAD `d90e1d9f3a79ad4843599657379c8016a3fcd68d`. Only the two log-publication files
changed. The native CRLF reconstruction is exactly 281704 bytes and SHA256
`3cce042f5c1ee781fea8c6ce62f1d6e2f463f6d910bca9a1054590b12517913a`.

The diagnostic executed validly, collected all 18920 installed-file descriptors
in about 35.588 seconds, had no collection errors/unavailable components, and
reported all 846 difference rows without truncation. It performed no current
tests, qualification or science and changed neither Q1 nor the installed runtime.

| Observation | Audited result |
| --- | --- |
| PowerShell | Expected 7.6.10; observed 7.6.11 |
| Changed PowerShell files | 842, including 409 same-size hash changes |
| Added / removed files | One each, both PowerShell versioned runtime DLL names |
| File differences outside PowerShell | Zero |
| Unchanged non-PowerShell descriptors | 17816 |
| Runtime identity / tool paths / roots / Git | Unchanged |
| Expected / observed payload bytes | 3622473468 / 3622483792 |

The two non-file differences are the PowerShell version and resulting file-map
seal. Root and an independent reviewer reconstructed the complete observed
runtime from the pinned Q1 certificate plus all diagnostic rows; its SHA256 is
`ce908901714ed8626a178eaf65f8b58b519ea29b2d54070671d126551cf01416`.
The independent reviewer also reconstructed both full local diagnostic JSON
files, matching their published byte counts and hashes exactly:

| Local diagnostic output | Bytes | SHA256 |
| --- | ---: | --- |
| observed-runtime.json | 2672146 | `d64c5c0db776516cd4b8f197f10b8b8b3ef7a03e5dc27facd9eb88d4b0495ad7` |
| report.json | 258241 | `51b7768ff315410f42ffae2617e31841aec2b59b8e6cab0a3c43527bf797ce64` |

This provides complete evidence for the recovery design. It does not establish
the timing or cause of the PowerShell update, nor reconstruct the unrecorded
runtime at the original R0 failure instant. The current observed update is
sufficient to explain the Q1 full-runtime mismatch.

## Decision and implementation boundary

Keep PowerShell 7.6.11 installed. Prepare the explicitly named
[C364-RUNTIME-Q2 successor boundary](c364-runtime-q2-boundary.md) for this one
attempt, with full runtime equality and fresh affected interface/shared/current
contracts. Keep Q1 immutable and historical. No certificate rewrite, omitted
fingerprint field, global downgrade or broad requalification claim is used.

C364-R1 combines the required current-runtime checks, fresh readiness verifier,
unchanged C364 learning/evaluation, fresh saved verifier and publication into one
native call. This follows the user's request to complete author preparation
and deliver the full scientific sequence, rather than separate software-only
rounds. A failing prerequisite still stops that sequence and preserves evidence.

The scope is restricted to the current C364 call graph. Q1's historical 7010
tests are not rerun or relabeled as current-runtime successes. The exact impact
audit and the additional live PowerShell coverage are recorded in the successor
boundary. Q2 readiness during execution is prospective and attempt-local;
external acceptance follows review of its published proof with the science.

## Changed and held fixed

Changed: additive R1 orchestration, explicit PowerShell 7.6.11 runtime
qualification, current native shell interface tests, revision-aware dispatch,
separate attempt namespace and new proof bindings.

Held fixed: all earlier noncontrol source, original scientific specification and
74 tests, models, parameter counts, data domains, seeds, 4096 updates per seed/arm,
evaluation populations, every scientific threshold, cost accounting/horizon,
saved-output semantics, no automatic retry, and all accepted/invalid evidence.

The prior authoritative handoff is archived byte-for-byte at
`handoff-history/c364-before-runtime-q2.md`. The current handoff records exact
registration/source identities, author checks and independent remote review.
Until that review passes, the new source is PREPARED and not executable.

## Next native result review

After completion retrieve the C364 publication and verify its execution identity,
Q2 actual test/probe proofs, full runtime/source bindings, readiness-before-science
ordering, independent saved verification and final rereads. Then judge the
unchanged scientific gate. A failed qualification or integrity check remains
same-C INVALID recovery. A valid scientific negative is accepted as negative;
no recipe or gate is relaxed to obtain a PASS.
