# C366 runtime and evidence boundary

V5-B · C366-R0 · 2026-12-27 Japan time

## Inputs and process ownership

The authoritative handoff supplies the unique active experiment and the
independently reviewed source. The activation may change only control files.
The execution HEAD must equal the user command's expected commit on
`feat/sft-target-loss`. Historical source and logs stay intact. A fresh attempt
is reserved once under `runs/c366-attempts`. The output folder is
`runs/c366-structured-operator-<id>`. Scientific execution follows reservation.

The execution context registers **zero raw scientific file inputs**. C366
generates its own bound population from code and the fixed domain and data
seeds. The retained C350 qualification file is still a required runtime
dependency. It identifies the historical baseline. The current P2 implementation uses
the frozen C364-R3 evidence to reconstruct the earlier runtime. Native
execution requires Windows, PowerShell 7.6.11 and the project's
`.venv-py31315/Scripts/python.exe`.

## Current P2 runtime reference

On 2026-12-27 the operator supplied a redacted `c366_runtime_delta`
from the [P1 activation](https://github.com/akakishi04/fold/commit/cdea317ddffe479aec53a218d5cc0b6d4db18548).
It reported MISMATCH followed by a preflight skip, no science and no log
publication. The call stopped before `claim_attempt`. The console report is
transcribed under `p1_runtime_delta` in the [registration](c366-execution-registration.json).
Its canonical SHA256 is
`93145e8f9b9394bd06958d5d50e2c7359bc5534d25a9a2438f4eb8f2436f62ef`.
This is user-provided evidence. There is no P1 scientific run log.

| Item | Reviewed SHA256 |
| --- | --- |
| Previous PATH | `b3d0cffbe6be5f587ee1699148bf76aa04b2c8e663af0cdd8ee2958c0fdb85a4` |
| Observed PATH | `f459c6a31ef5e427526aea73d84259a57bffe4c93b707292506e22e6094d5f69` |
| Previous identity | `15505b4d87633de82fafdb0889f50bed498031308e74a3fbbdd8f5e007af9122` |
| Observed identity | `292aa503bc3c76511ac178e9644666b5ce1176d8d6cc2bdf60d042d0ece24a21` |
| Unchanged inventory | `c333389b0e10139b1e4ce9edf2768060f9b0cb12f035b34e3038058dbee2e237` |
| Previous runtime | `ce908901714ed8626a178eaf65f8b58b519ea29b2d54070671d126551cf01416` |
| P2 runtime | `a5831025746c02fbef3182e3106e129c6fcae73248f8c94b54fb4b622755b792` |

Rebuild the preceding runtime from the original C350 certificate and
[reviewed C364 evidence](https://github.com/akakishi04/fold/commit/c15ca88daf3d662be025a751aaa4864759f02cd9).
Changing only the expected `identity.path_sha256` yields exactly the reported
identity and full runtime digests. All other 32 identity fields and the
inventory of 18,920 files, 3,622,483,792 bytes, roots, tool locations and
versions remain fixed. The hash alone does not identify the edited directory
or the software responsible. The inventory is scoped and cannot prove that
every external dependency or Windows component is unchanged.

The new **C366-OPERATOR-RUNTIME-2** qualification applies to THIS_ATTEMPT
only. The prior Q1 record and prior qualifications stay immutable. P2 keeps
the PATH inherited by the launcher. It does not reconstruct PATH, write
registry values or copy the expected identity into observations. The
seven unrelated process variables listed in the P1 history below are
cleared for the invocation and restored on exit as before.

Require full comparison before reservation, then repeat under held reads
in the parent, the runtime verifier and the saved verifier. A worker must
match the actual parent identity and the registered runtime. All captured
probe subprocess environments must carry the same PATH digest. The
previous PATH and an unreviewed third PATH both stop. A different file,
root, tool version, numerical setting or incomplete collection also stops.
The preflight report uses `C366-P2`. File changes, if present, stay local in
`runs/c366-preflight-p2-<id>.json`. No full PATH is requested or printed.

A successful match continues in the same invocation through the existing
reservation, full measurement, independent verification and publication.
Only the reviewed activation HEAD is eligible. Do not restart on a skip or
error without reviewing the new evidence. P2 author checks do not qualify
the native PC.

## Historical P1 recovery before reservation

The following procedure describes the previous P1 implementation. P2
supersedes its PATH policy and its reference fingerprint.

The Windows console for [the initial activation](https://github.com/akakishi04/fold/commit/5e81b2d45f36095433f1120fd7cf5302aca0baad)
reported `unchanged Q1 CPU runtime required` followed by
`C366_R0_PREFLIGHT_SKIPPED`, `scientific_executed = False` and
`execution_log_publish_attempted = False`. The exception precedes
`claim_attempt`. It leaves C366 unexecuted and unjudged. No new execution
log exists. This operational repair does not change the scientific revision.

At that point the registered interpreter, NumPy and Torch version checks,
thread setup and historical certificate had passed. The exception did not
identify which of the 33 fields differed. The published C350 certificate
and C365 evidence agree on the identity SHA256
`15505b4d87633de82fafdb0889f50bed498031308e74a3fbbdd8f5e007af9122`.
The earlier C364 PowerShell inventory change is already in the expected
18,920-file runtime. Do not infer a new PowerShell update from this skip.

1. Inside the dedicated PowerShell child, retain an exact PATH. If it
   differs, use the standard Windows machine plus user PATH only if its
   SHA256 exactly matches the historical process PATH SHA256
   `b3d0cffbe6be5f587ee1699148bf76aa04b2c8e663af0cdd8ee2958c0fdb85a4`.
   Otherwise retain the inherited value for diagnosis. Clear only the
   seven Q1-unset variables OMP_NUM_THREADS, MKL_NUM_THREADS,
   OPENBLAS_NUM_THREADS, OMP_DYNAMIC, MKL_DYNAMIC, KMP_DUPLICATE_LIB_OK
   and CUBLAS_WORKSPACE_CONFIG for this invocation. The launcher reports
   `c366_session` with names and PATH selection only and restores the
   process environment in its finally block. No registry writes, package
   changes, certificate updates or automatic retries occur.
2. Before reserving anything, use the unchanged native identity collector
   and verify the original certificate. Reconstruct the reviewed C366
   reference from that certificate and the immutable C364 diagnostic.
   Compare the complete current runtime using the original fingerprint
   collector. Report progress during hashing. Require both identity reads
   to agree, byte-for-byte canonical runtime equality and the source guard
   again. This read-only check grants no qualification. All existing held
   checks by the parent and the two fresh verifiers remain mandatory.
3. On mismatch the console emits `c366_runtime_delta`. Each ordinary field
   lists the reference value first and the observation second. PATH is
   represented by its hash. Environment changes name keys only. Sensitive
   strings are redacted. An unstable or incomplete scan stops as well.
   File changes are counted by root. If present, the relative file delta
   and descriptors are saved locally using exclusive creation under
   `runs/c366-preflight-p1-<id>.json`. The console shows its name and
   digest or reports that local detail was unavailable. Never publish the
   preflight output as a scientific log. A residual mismatch requires
   review before a different runtime could be qualified.
4. A match proceeds to the single original reservation and the entire
   comparison. No earlier attempt directory is removed or reused.

## Single registered run

1. The v7 dispatcher parses the selected launcher. Both check the current
   execution context before scientific work or publication. Preflight skips
   produce no scientific log.
2. The current executable exercises the actual dispatcher, launcher and
   publisher in disposable local Git fixtures. The interface check, four
   publisher cases and five dispatcher/launcher cases are bound to strict
   UTF-8 raw process captures. The unchanged C364 probe wire schema and
   validators from the C365 runtime helper remain intentional dependencies.
3. Each selected current module runs in a new process. Every ordered test ID
   must start and succeed, including the new numerical and integration tests.
   A fresh verifier checks the runtime, source, shell records and all
   current tests before issuing the scoped readiness record.
4. The producer measures every fixed arm, instance and timing pass. Observers
   count complete cases, local applications, kernel builds, scoring calls
   and final queries. The corresponding backend wrappers count an invocation
   on either path. No neural forward, gradient, optimizer or checkpoint
   operation is authorized. Both scientific PASS and scientific FAIL require
   the same verification and publication.
5. The fresh verifier checks the exact inventory, bindings, outputs and
   reconstruction. It independently generates and replays primary cases.
   Its workload differs from the three timing passes. The final summary
   must equal the producer summary. Held native files undergo final rereads.
6. The launcher publishes console text and metadata only under
   `docs/experiment-run-logs/c366/`. Native payloads stay under `runs/`.
   Runtime acceptance remains pending external review when the log is written.

The recorded worker limit is 1,800 seconds per child. The aggregate scientific
file cap is 256 MiB and the public summary cap is 1 MiB. Resource reporting
includes serialized file sizes, static map and logical schedule sizes and the
producer's process peak RSS through measurement. This RSS includes the
interpreter and previously loaded libraries. It does not measure a separate
peak for each algorithm or later serialization. There is no GPU computation.
Setup and timed tasks are counted separately from scoring and supervision.

After a completion report, fetch the exact published log and metadata, check
the execution and publication identities, reconstruct the evidence, then
review the quality and cost tables. Publication alone grants no verdict.
Retain a failed attempt. If only log publication fails, recover transport
without repeating the measurement.
