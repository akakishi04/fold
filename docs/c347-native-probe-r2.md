# C347-NATIVE-PROBE-R2 — preserve terminal process evidence

Updated: 2026-11-30 Japan time.
Operational recovery within V5-B-SAVED-LOSS-TRANSITION. C347 remains
ACTIVE / NOT YET JUDGED; C346 remains ACCEPTED VALID NEGATIVE; C348 is not
registered. This revision repairs the diagnostic observer, not accepted C341
science or the registered C347-R0 execution.

## Observed R2 result — 2026-11-30

Operational evidence review:NON_REPRODUCED. The user supplied report(2).json,
35808bytes/SHA256
6b7dfe29692af1ca3b3d2069ba9c66dc7660adb00aac096d49651afcec563566.
Probe HEAD:4e4dc642e59e84a208da17eabddd85897732a919.
Folder:runs/c347-native-probe-71ec63c157c34cf699e82bdd8244858d/.
This is the completed one-shot R2 invocation registered below; do not invoke it
again. R1 remains UNRESOLVED and the original preflight remains operational
SKIPPED. The separate next-step registration is
[C347 validation resumption](c347-validation-resumption.md).

Root and an independent reviewer reconciled strict JSON, exact embedded bytes,
receipt duplication, all32 ordered IDs against the original plan and accepted
source AST, the commit_sha-only derived plan, and all6 CRLF source claims against
the pinned Git blobs. The report is user-supplied execution evidence; raw
ready/go/invocation files and the native process were not independently observed.

| Embedded file | Bytes | SHA256 |
| --- | ---: | --- |
| module-231.json | 8414 | 9088c8de51ccd89afcb30de983fd1ffd48deea5cdeb047e3eecade2bc0df5e77 |
| worker.log | 454 | 577dc1dcc842dc433dc9390138031f18ad110a1320bbd3394bd343246dc80acd |
| procdump.log | 2172 | 0c3094c7fe928d0311d76841cecc2390e5946f56453565670217ac7e27dac8a5 |

All32 tests passed in17.365s, including the originally interrupted test28.
Failures/errors/skips/expected failures/unexpected successes are all0. Original
module begin/complete markers, receipt, ready identity and commands agree:
runtimePID34876,redirectorPID32948,ownedProcDumpPID34780. All three exited0.
There was exactly1module-child invocation, no dump, no dump-tail allowance, no
cancel/termination intervention, and no finalization error. Cleanup consists only
of three natural-exit waits. debugger_coverage_complete=true and
controller_intervention=false. The worker's retained HANDLE supplied exit0 before
cleanup and again after cleanup with after_controller_intervention=false.

The report directly captures the termination ordering that R1 did not record:
at first monitoring loss, GetExitCodeProcess returned0 while the same runtime
HANDLE was not yet signaled. Its terminal observation remained0; that HANDLE
then signaled with exit0, and the post-cleanup reread still returned0. R2 waited
for and preserved the completed shutdown without forcing it. This confirms the
corrected observer handles that condition in this invocation. It strengthens
the R1 shutdown-race interpretation without retroactively filling R1's missing
evidence or establishing the cause of the original access violation.

ProcDump again has a156-byte ASCII header followed by UTF-16LE. Exact decoding
records runtimePID34876 exiting0 at11:14:27, followed by process-exited and
dump-count-not-reached messages at11:14:28. There is no R1-style cancellation
marker. The tool timestamp2026-11-30T02:14:01.8685856Z and native creation time
place the run at2026-11-30 11:14 Japan time.

The original697688-byte plan still hashes to
cc838c93f26d0a14ab95154c722bc2150d20b9bc1ff96589ccf645a3136299d3.
Changing only commit_sha to4e4dc642 reproduces697688bytes/SHA256
7d29271422dd7b03c34f8cc240340eb11ce02e82e7ced6b2bee0f907c910ed17.
Full6724-ID inventory and6652-ID inherited prefix remain exact; neither inventory
is a completed full-regression receipt. source_preservation and
original_plan_preservation both report OK. All6 pinned source claims reconcile
with the reviewed checkout; the controller's Windows47206bytes hash to
d22574bdd5fce2df445a471157b15004b46a5b899f54412ebdd631c51eb94a6e.

Python3.13.15/64-bit and the registered venv are recorded. Torch2.10.0+cu130 and
NumPy2.3.5 are distribution metadata, not an attestation of loaded module versions.
ProcDump12.02 retains the pinned hashes and reported Valid Microsoft signature.
The unchanged Csound PYTHONPATH observation supplies no causal diagnosis.
scientific_experiment_executed=false,scientific_validation_receipt=false,
publication_attempted=false,native_diagnosis_complete=false,automatic_retries=0.
No formal latest.log/json was created by this probe. C347 remains unjudged.

## R1 result: 32 tests complete, observer result unresolved

The user supplied report(1).json from
runs/c347-native-probe-3eda30225add4e109477c4089f181c3a/.
It is 35256 bytes with SHA256
a6ef0a96983f993ea9810ad594a6b799f2bac72f7e7e271f861b7bb70d499eb3.
Probe HEAD: 02c51229f77bc3f4d962bdca4ff3c5393010d3fe.
The original failed scientific-preflight attempt remains
add330b861020cb903d63208e4c1f444e82328f1 in
runs/c347-saved-loss-transition-e2d5ca1308da480aa6c5c3045d552a6a/.

The root and an independent reviewer verified strict JSON, every embedded
file's exact bytes/hash, the original and derived plan, all32 ordered test IDs,
the module receipt and log markers, and all6 source identity claims. The
uploaded report is evidence supplied by the user; its internal consistency
does not make it an independently observed Windows execution.

| Embedded file | Bytes | SHA256 |
| --- | ---: | --- |
| module-231.json | 8415 | 8ec2133784f1cf1678aca539d09138879d02405c8a65509271c1bff2ee9b325a |
| worker.log | 456 | 64d77e247ec2aa8e93602b3278472801f3471e2b965d205aa2feabaffb5bfcab |
| procdump.log | 2188 | 7cac1b2c07f7117bfcdda6adb3f7b19a446416976af6967aba38cdc1e07c35af |

The receipt's started_ids and success_ids equal the original plan group231,
the accepted C341 source AST and report.plan.test_ids, in order. All32 tests
passed in21.971s, with failures/errors/skips/expected failures/unexpected
successes0. Test28, which was interrupted in the original attempt, succeeded.
Begin and complete records agree on runtimePID104440 and redirectorPID51592.
The unchanged original module_child completed its own branch/HEAD/tracked-tree/
ACTIVE guard before its complete marker. This is narrower than the probe's
separate source-byte checks and original-plan reread.

ProcDump's first156bytes are an ASCII banner; the remaining bytes are UTF-16LE.
Both segments are preserved exactly in the report's UTF-8-encoded text field,
including NULs and CRLFs. Decoding the segments for inspection reveals a
PID104440 Process Exit record with code0x00000000 at06:32:40. The tool's UTC
timestamp and native creation time place this attempt on2026-11-30 Japan time.
No dump was produced. No recurrence of0xC0000005 was recorded in this probe.

The recorded operational status remains UNRESOLVED:

- debugger_coverage_complete=false;
- error=ValueError: debugger coverage lost before worker exit;
- worker_exit is absent;
- cleanup cancel returned0xFFFFFFFF and a TerminateProcess call returned error5;
- monitor_exit=0;
- redirector_exit=0xE0000347, exactly the diagnostic controller's STOP_CODE;
- scientific_experiment_executed=false, scientific_validation_receipt=false,
  publication_attempted=false, automatic_retries=0.

The redirector's code is cleanup intervention evidence, not the original
access-violation code. The missing final runtime-HANDLE exit and failed
cleanup prevent retroactive promotion to R1 NON_REPRODUCED. R1's controller
exception also bypassed its own final source guard and original-plan reread;
do not claim those checks completed. Raw ready/go/invocation files were not
attached, so their validation is a controller attestation rather than a new
independent raw-byte reconstruction.

The original697688-byte plan hash is
cc838c93f26d0a14ab95154c722bc2150d20b9bc1ff96589ccf645a3136299d3.
Changing only commit_sha to the probe HEAD reproduces the report's derived
hash ac4914551cddaa07a7cba74f130a8ab619b13fbcc261c888e6bd20dc84229b5b.
All6724 ordered IDs/245modules and the6652-ID inherited prefix match their
registered hashes. These inventory checks do not attest a full-suite run.
All6 source claims match committed Git blobs after exact LF-to-CRLF checkout
conversion; the accepted C341 benchmark/test blobs also match accepted C346.

Runtime Python3.13.15 and the registered64-bit venv are recorded. Torch
2.10.0+cu130 and NumPy2.3.5 are distribution metadata, with
loaded_module_versions_attested=false. The observed Csound PYTHONPATH entry
does not establish a cause. ProcDump12.02 has the pinned bytes and a reported
Valid Microsoft Corporation signature. No environment change is justified
by this report alone.

## Technical cause of the observer failure

R1 queried the worker's exit code only after WaitForSingleObject reported its
retained HANDLE signaled. On a detected debugger/monitor loss it made one
immediate second HANDLE poll; without a dump, a still-pending HANDLE caused
an immediate error. Its five-second tolerance applied only after a dump.

Windows documents that EXIT_PROCESS_DEBUG_EVENT occurs after the last thread
exits and the exit code is updated, while kernel shutdown awaits the debugger's
ContinueDebugEvent. The retained process HANDLE can therefore remain pending
after a terminal exit code exists. The observed successful receipt and ProcDump
exit0 strongly support this termination-order race in the observer. R1 did not
record raw GetExitCodeProcess at the failing instant, so the exact native
interleaving is inferred, not independently captured.

Cleanup then tried to terminate retained handles immediately. Windows documents
error5 when TerminateProcess targets an already terminated process. That is
consistent with this report, but error5 alone is not proof of harmless cleanup.
The subsequent redirector STOP_CODE and the missing post-cleanup runtime exit
show that observer cleanup damaged or omitted useful termination evidence.

This identifies an operational implementation defect. It does not identify the
component responsible for the original C347 access violation.

## R2 scope and fixed conditions

R2 makes one explicitly reviewed measurement of the corrected observer's
termination handling. It is not a repeat-until-pass procedure. The old R1
folder/report and the original failed attempt remain untouched.

The R1 contract continues to govern the actual module, original entry point,
all32 IDs/order, source pins, runtime/distribution requirements, original plan,
actual-runtime-PID binding, attach-before-import gate, ProcDump bytes/signature,
second-chance-only one-mini-dump command, parser limits and exclusive output
creation. The launcher remains tools/invoke_c347_native_probe.ps1. Its final
reviewed readiness HEAD is the required ExpectedHead. A fresh ignored
runs/c347-native-probe-<32hex>/ directory is used, never an old attempt folder.

The controller report/start record explicitly names C347-NATIVE-PROBE-R2.
Report schema remains additive-compatible with fold-c347-native-probe-v1;
the unchanged launcher retains its separate bootstrap-failure report schema.
No accepted
C341 file, C347 OWN file, inherited test registry, manifest, test exclusion,
seed, arm, threshold, data or scientific workload changes.

## Terminal status and cleanup contract

GetExitCodeProcess is queried separately from process-HANDLE signaling. A raw
status different from STILL_ACTIVE(259) is terminal-status evidence, not by
itself proof that kernel teardown completed. The final exit still requires
the same retained, identity-verified HANDLE to signal.

When a debugger/monitor poll is lost while that HANDLE remains pending:

1. Record the raw status and observation phase.
2. A terminal raw status permits at most5seconds of shutdown settling, bounded
   by the original module deadline. The eventual signaled-HANDLE exit must
   equal the observed terminal code.
3. STILL_ACTIVE with no dump remains an immediate unresolved monitoring loss.
   There is no arbitrary debugger-free execution grace period.
4. The inherited dump-teardown allowance remains bounded and can establish a
   captured-crash outcome only with final AV exit and valid PID-matched AV dump.

Natural completion of the owned worker, redirector and monitor is awaited with
bounded deadlines before forced cleanup. Each intervention is reported with
process role/identity. A TerminateProcess error5 is benign only when bounded
waiting confirms the same HANDLE has signaled; a still-live or unqueryable
process remains a cleanup error. The runtime exit is reread after cleanup and
before handles close, explicitly separated from pre-intervention observations.
Forced cleanup cannot produce a successful natural-exit or captured-crash
classification. A final source guard and original-plan reread are attempted
even after an exception; any failure remains visible and blocks success.

These changes repair observation and evidence retention. They do not relax
the requirement for complete exact-ID receipt/markers, final native exit,
monitoring evidence, no conflicting exit codes, no cleanup errors and no dump
for NON_REPRODUCED. A native capture still requires one finalized, structurally
valid, actual-runtime-PID-matched AV dump and native AV exit. ProcDump's own
exit code or human-readable output never substitutes for the runtime HANDLE.

## Outcome, next decision and stop

All outcomes remain operational. NON_REPRODUCED means this one instrumented
module completed under the corrected observer; it does not mean the original
fault is repaired, full6724-test validation passed or scientific Execute ran.
NATIVE_CRASH_CAPTURED means new native evidence is available for analysis.
PREFLIGHT_FAILED, TIMEOUT and UNRESOLVED retain their evidence without retry.

The diagnostic-only registration required the newly printed report.json to be
reviewed before any next same-C decision. That review is now complete above.
Keep all original folders and any raw dump local. R2 itself grants no automatic
probe, full Validate, scientific Execute, accepted C346 or C348 repetition.
The separately reviewed validation-resumption registration governs the next
formal attempt; it does not change this diagnostic's outcome or scope.

## Author verification and independent review

Final author integration checks:85/85 PASS in8.352s, failures/errors/skips0.
Breakdown:controller41,unchanged minidump parser32,unchanged PowerShell bootstrap12.
The runtime was Python3.12.14 on Linux with actual PowerShell7.5.4 for launcher
AST,archive/signature fixtures,repository guards and failure-report behavior.
The two modified Python files passed AST/compile,pyflakes and every-scope
symbol-table checks with zero unbound globals.

New controller fixtures cover the observed multi-poll terminal shutdown,
STILL_ACTIVE loss even with a complete32-ID receipt,terminal/nonzero/conflicting
or reverted exit status,shutdown timeout after a returning debugger flag,
monitor/redirector exit disagreement,valid/invalid dump-tail evidence,error5
with/without confirmed signaling,natural redirector completion,forced cleanup
provenance,post-cleanup exit capture,and final preservation guards on exceptions.
They simulate native process events; they do not run Windows,C341 tests or
scientific execution. Native R2 was pending at this authoring checkpoint; its
subsequent observed result is recorded at the top of this document.

native_probe_r2_post_authoring_review = PASS
native_probe_r2_post_authoring_review_target = 062b23155cf5266f6cd5e51fd2f3deb7e49df97e

The independent reviewer fetched all6changed files from that remote commit to
EOF and verified each Git blob/SHA256. Both changed Python files passed
AST/compile/pyflakes and every-scope binding review(71controller/107test scopes),
with zero undefined globals. Actual unittest suites constructed from fetched
bytes contain41+32+12=85unique IDs, without executing fixtures or importing FOLD,
Torch or NumPy. The unchanged launcher passes actual PowerShell7.5.4 AST parsing.
Terminal-status/HANDLE separation,live-detach rejection,bounded settling,
cleanup provenance,final preservation checks and the R1evidence boundary have
no blocking findings. OWN7,acceptedC341,registry,formal logs and the preserved
handoff scientific/control sections remain unchanged.

The final documentation-only R2 readiness checkpoint was
4e4dc642e59e84a208da17eabddd85897732a919. It changed only this document and the handoff;the reviewed
controller/test blobs remain59be21cb76ae9979bea9fd08403df30d180520a9 and
098ea93c87dac810b825f059d89301361562b784. It enabled only the now-completed R2
diagnostic. The original fault's diagnosis remains unresolved; neither the author
fixtures, static review nor this successful probe establishes its repair.

## Primary references

Consulted2026-11-30. These define process/debugger behavior; they do not
independently establish the original access violation's root cause.

- [Debugging Events](https://learn.microsoft.com/en-us/windows/win32/debug/debugging-events)
- [GetExitCodeProcess](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getexitcodeprocess)
- [TerminateProcess](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-terminateprocess)
- [R1 diagnostic contract](c347-native-probe-r1.md)
- [Original C347 preflight investigation](c347-preflight-native-crash-investigation.md)
