# C347 preflight native-crash investigation

Date: 2026-11-29 Japan time.
Stage: V5-B-SAVED-LOSS-TRANSITION. SAME C347 execution recovery.

## State and provenance

C347 remains ACTIVE / NOT YET JUDGED. The supplied invocation suffix reports
AUTHORING_RUNTIME_PREFLIGHT_FAILED, experiment_executed=False and
execution_log_publish_attempted=False. The Validate phase stopped before Execute;
this is operational SKIPPED, not a completed scientific result. C346 remains
ACCEPTED VALID NEGATIVE. C348 is NOT REGISTERED.

Evidence now includes the earlier pasted invocation suffix, original-file
attachments module-231.log and regression-plan.json, and the completed collector's
report.json. All three attachments were read to EOF and independently audited.
The report retains regression.log and validation.log and a successful Windows
event query with zero matching records. This document is an investigation note,
not a formal result publication or a replacement for the original evidence files.

| Attached file | Bytes | SHA256 |
| --- | ---: | --- |
| module-231.log | 1706 | 3069b31c7f582f60e4ccf4b7d9707bc5bc447394ad0b16b5fa46011246d472f0 |
| regression-plan.json | 697688 | cc838c93f26d0a14ab95154c722bc2150d20b9bc1ff96589ccf645a3136299d3 |
| report.json | 427737 | 1d1fd4f8f048e683529c428c1b3e09ff403ce443fab9a71ed2aaf3a88d0c95cf |

These are hashes of the supplied bytes. Upload filesystem timestamps are not
evidence of the original Windows log modification time; the collector records
the Windows file's own timestamp separately. Raw attachments are not copied into
the formal latest.log/json paths.

The user identified this exact attempt directory:

```text
M:\asobiba\fold\runs\c347-saved-loss-transition-e2d5ca1308da480aa6c5c3045d552a6a
```

The plan's commit_sha matches the original registered invocation HEAD:
`add330b861020cb903d63208e4c1f444e82328f1`.
This establishes the recorded plan identity, not an attestation of every loaded
runtime source byte or the native Python patch version. Do not substitute the
later collector/documentation HEAD or current branch tip for the attempt HEAD.

## Direct observations from the complete supplied module log

- Module index231: tests_lm.test_v05_c341_saved_length_gate_localization.
- Planned tests32; begin marker parent_pid96372 and runtime pid100756.
- Twenty-seven success dots precede `Windows fatal exception: access violation`.
- Current-thread marker: `0x00015a34` (thread identity, not the process PID).
- Python frames: model_c341_saved_length_gate_localization.py line202 in
  `<genexpr>`, line202 in analyze, line266 in run_diagnostic.
- The next frame is tests_lm/test_v05_c341_saved_length_gate_localization.py
  line228 in test_28_reporting_emits_every_failure_in_both_arms. The remaining
  frames proceed through unittest, c330_recovery_r1.execute_module and the C347
  module child. The attachment ends after the C347 entry-point frame.
- No regression_module_complete, process_exit or final unittest summary is
  present. The Python traceback does not contain a native DLL, fault offset or
  native call stack.
- The earlier suffix's process_exit for phase=regression is1/0x00000001.
  It is the enclosing coordinator's exit, not the named module's native exit.

The subsequently supplied report resolves the latter value: regression.log records
module231 exit3221225477/0xC0000005, launcher PID96372. Its worker begin marker has
parent_pid96372 and pid100756, satisfying the existing direct-child redirector
relationship. validation.log independently retains the same module exit followed
by enclosing regression exit1/PID31596. No fabricated native code is inferred
from the Python message or from the coordinator's exit.

The Python runtime and a Windows virtual-environment redirector may have distinct
PIDs. C330-R1.2 already validates their bounded relationship. A different outer
Popen PID alone does not prove that two excerpts belong to different attempts;
match the exact run folder, plan and process records instead.

## Attached regression-plan validation

Strict JSON parsing rejects duplicate keys and nonfinite constants. The supplied
plan parses successfully as fold-c347-regression-plan-v1 and records manifest
8e85821c7d4e69c49cd0695ccb5126a7dbb8b5cc0f5b9ca77f5fb0cd98a0aee3.
Both the author and independent auditor confirmed:

- 245 unique modules and6724 unique ordered test IDs.
- Recomputed full ID SHA256
  28b5c7fc80732b94cdb32f94f241cc142dff3e9da0dc68fdba26ded270ffef58,
  matching the plan declaration and registration.
- The first6652IDs retain the registered parent prefix SHA256
  39ced3110d4a2d9288390401f53000fc322e4541a17ea47384553e7767425394.
- Module231 contains exactly the32 C341 IDs extracted by AST from the source
  at add330b8, in unittest name order; the inherited excluded C204 test ID is absent.
- The final two modules are the registered C347 science40 and execution32 tests.

This is a plan inventory, not successful execution evidence. In particular,
6724 planned IDs do not mean6724 tests passed. The later complete regression.log
provides the separate completion evidence below.

## Completed evidence collection and measured progress

The supplied report has schema fold-c347-preflight-capture-v1 and reports
collection_status=COMPLETE, required_log_capture_complete=true and
native_diagnosis_complete=false. Its retained text re-encodes to the declared
original UTF-8 bytes and hashes, including original line endings:

| Retained log | Bytes | SHA256 |
| --- | ---: | --- |
| regression.log | 178253 | 74feb0d1c0b5ff998bad2a8a787a7aa07b68fd9392ae454fdfbd4fd658f869a6 |
| validation.log | 204598 | cd59d2b6586220f709a83e607f44fd463b3501e03b6a5daf2b021348b8e31776 |

The report's module231 bytes match the previous attachment exactly; its omitted
plan inventory is identified by the same697688bytes/SHA256 as the attached plan.
All captured attempt-file records have UNCHANGED final checks. module-231.json is MISSING.
The collection took place at2026-11-29T11:10:28.249019Z, with collector HEAD
11de3c5bea4ff1cac8dd9828ea9e9f7f21c6c505. The two collector source hashes match
the reviewed Git blobs after exact LF-to-CRLF checkout conversion.
collector.git_status=OK means the HEAD lookup succeeded, not a clean-tree proof.

Both full logs agree on indices0..230:231module begin/complete records,231exit0
records and6258completed tests. Each completed group agrees with the plan's module,
count,order,cumulative progress and PID relationship and has a matching unittest
Ran N tests / OK summary. Index231 begins at completed6258,then27success dots and
the test28 crash. No index232-or-later begin appears. These are corroborated console
records; the individual module JSON proof files were not fetched or re-verified.

validation.log also records six successful cleanup checks, native_lock_probe PASS,
actual951sources/9681inputs and the registered manifest. The complete regression,
final input rereads,validation receipt and scientific Execute did not complete.
Exact native Python/Torch/NumPy versions are not printed in these logs; registered
versions are not a substitute for an observed runtime-version record.

## Windows event query result

Original module-log mtime:2026-11-28T08:06:24.257120Z (17:06:24 Japan time).
The bounded Application Error1000 / Windows Error Reporting1001 query covered
07:56:24.257120Z..08:16:24.257120Z, with runtime_pid100756.
Result:NO_MATCHING_EVENTS;queried_events0;query_truncated=false;parse_failures0;
error=null. This is a completed empty query, not a query failure. No event record
exists in the capture to bind to that PID or identify a faulting DLL/offset.
An empty event query does not negate the observed access violation. Repeating
the same completed collection is not the next diagnostic step.

## Source inspection

The interrupted Python line202 is:

```python
cc,oo = [[r for r in rows if tuple(r[k] for k in fields) == key]
         for rows in (cells,orders)]
```

This groups ordinary JSON-derived dictionaries by arm,domain,split,profile and
language. That line calls no Torch/CUDA/NumPy operation, loads no model and performs
no training. Native extensions have been used earlier in the test fixture, so
the absence of a native call at this line does not rule out an earlier defect.

The full attached stack now confirms
C341ScienceTests.test_28_reporting_emits_every_failure_in_both_arms as the active
test. Its line228 contains both run_diagnostic and a later report_failures call;
the lower frames locate the interruption inside run_diagnostic, before that
report_failures call. Earlier tests and setUpClass also exercise analyze,
including the same grouping line.

The following Git blobs are identical at accepted C346 execution
622e623faa0c3c698a18033eb8b4bca554088918 and inspected C347 HEAD add330b8:

| Path | Git blob |
| --- | --- |
| fold_lm/v05_benchmarks/model_c341_saved_length_gate_localization.py | 1af9dadce1b3b2dd6c329397654c8e970f3f5afd |
| tests_lm/test_v05_c341_saved_length_gate_localization.py | 45c89bf4c66d7f74f87ff2c3c408f3ba08f7bee8 |

Accepted C346 publication426c52f9f33f2465e8b1cd1879182558b443f660,
docs/experiment-run-logs/c346/latest.log, records index231 as32/32 PASS in21.943s,
with a complete module marker and exit0. This is historical success, not evidence
that the current interruption is repaired or harmless.

C347 uses a fresh interpreter for every module already. The inherited C344-R1
timeout-monitor boundary is a no-op for C341. C347's heartbeat does not impose an
elapsed timeout. Adding per-module process isolation again is not a new repair.

## Exit and receipt interpretation

tools/c347_execution.py writes the actual module-child decimal and hexadecimal
exit into the enclosing regression.log, under phase
tests_lm.test_v05_c341_saved_length_gate_localization. A nonzero child exit then
raises the generic module-failure ValueError; the coordinator can consequently
exit1. The uploaded regression.log now confirms the module-phase value0xC0000005.

module-231.json is written only after execute_module returns. Its absence after
a native interruption is expected; absence alone is not an additional defect.
No partial regression can satisfy the full validation receipt or authorize science.

## Current cause boundary

The immediate observed failure class is a Windows access violation during the
historical regression process. The underlying faulty component is not identified.
The Python frame is the interrupted execution location, not a native root-cause
diagnosis. Do not claim a defective comprehension, insufficient RAM, CPU failure,
CUDA failure, CPython incompatibility, stale bytecode or a PyTorch/NumPy bug from
the supplied logs and completed empty event query alone.

Primary references, consulted2026-11-29:

- [Python3.13 faulthandler](https://docs.python.org/3.13/library/faulthandler.html):
  the fault report contains Python filenames,function names and line numbers;
  Windows exceptions are supported.
- [Microsoft access violation](https://learn.microsoft.com/en-us/shows/inside/c0000005):
  invalid memory reads,writes or execution raise an access-violation exception;
  the documented code is0xC0000005, matching this attempt's module process_exit.
- [Microsoft application-crash investigation](https://learn.microsoft.com/en-us/troubleshoot/windows-server/performance/troubleshoot-application-service-crashing-behavior):
  Application event1000 can identify the faulting application/module,exception
  code and offset;1001 may provide WER information. A reported DLL can itself
  be a victim of earlier corruption, so its name alone does not settle causation.

## Next bounded action

Existing-evidence collection is complete. The first separately registered action
was [C347-NATIVE-PROBE-R1](c347-native-probe-r1.md): one invocation of the unchanged
module231 path, all32test IDs in their original order, with a native debugger
attached to the actual runtime PID before FOLD imports. It is an operational
probe, not a retry of full Validate or scientific Execute. No automatic repeats.

Microsoft ProcDump captures at most one unhandled-exception minidump. A bounded
stdlib parser identifies the exception address and containing module, with an
explicit dump-PID binding. This does not implement native stack unwinding or
identify the first memory-corrupting operation. The raw dump remains local for
later analysis if needed. Only the new report.json is requested initially.

The probe preserves the original attempt and copies its plan into a new dedicated
folder, rebinding only that copy's commit_sha to the probe HEAD. A complete
diagnostic with the required process/monitoring evidence means NON_REPRODUCED
in this instrumented single invocation, not a repaired cause,
formal regression success or permission to run science. Required implementation
review must pass before the probe command is issued. No C341 edits,exclusions,
environment upgrades or C348 registration are part of this recovery.

### R1 observation and R2 observer recovery — 2026-11-30

The new user attachment report(1).json is35256bytes/SHA256
a6ef0a96983f993ea9810ad594a6b799f2bac72f7e7e271f861b7bb70d499eb3,
from probeHEAD02c51229f77bc3f4d962bdca4ff3c5393010d3fe. Its exact32-ID receipt
and worker log show32PASS21.971s, including the previously interrupted test28.
The owned ProcDump log records runtimePID104440 exit0. No dump or recurrent AV
was recorded. All embedded hashes,derived plan and6source claims reconcile.

R1 remains UNRESOLVED: the controller rejected debugger loss while the process
HANDLE was still pending, omitted final worker_exit and encountered cleanup
error5. Redirector exit0xE0000347 equals its own forced-cleanup code. This is
strong evidence of a diagnostic observer shutdown race, not a second observed
native AV. The original AV's faulty component remains unknown. The controller's
own final source/oldplan reread was bypassed, though module_child's final guard
preceded its complete marker. Do not merge this diagnostic with the old partial
full suite or reinterpret it as a formal validation receipt.

[C347-NATIVE-PROBE-R2](c347-native-probe-r2.md) records the full audit and the
minimal observer repair: separate raw terminal status from HANDLE signaling,
allow only proven terminal shutdown to settle, preserve genuine live-detach
failure, wait for natural exit before forcing cleanup and retain post-cleanup
exit evidence. Independent remote review is required before its one bounded
invocation. No automatic repeat or full scientific retry is authorized by R1.

## Unchanged registration

Execution revision C347-R0; manifest
8e85821c7d4e69c49cd0695ccb5126a7dbb8b5cc0f5b9ca77f5fb0cd98a0aee3.
All seven OWN files remain byte-for-byte unchanged. Full6724tests/245modules,
951sources/9681protected inputs and all scientific data,seeds,arms,thresholds,
workload and output contracts remain unchanged. Native runtime gate is pending.

No formal C347 latest.log/json is created or replaced. This investigation note
and the mutable handoff record the interruption without fabricating missing log
bytes or changing any accepted scientific verdict.
