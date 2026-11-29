# C347 preflight native-crash investigation

Date: 2026-11-29 Japan time.
Stage: V5-B-SAVED-LOSS-TRANSITION. SAME C347 execution recovery.

## State and provenance

C347 remains ACTIVE / NOT YET JUDGED. The supplied invocation suffix reports
AUTHORING_RUNTIME_PREFLIGHT_FAILED, experiment_executed=False and
execution_log_publish_attempted=False. The Validate phase stopped before Execute;
this is operational SKIPPED, not a completed scientific result. C346 remains
ACCEPTED VALID NEGATIVE. C348 is NOT REGISTERED.

Evidence now includes the earlier pasted invocation suffix and two original-file
attachments: module-231.log and regression-plan.json. Both attachments were read
to EOF and independently audited. The enclosing regression.log and Windows event
records are still missing. This document is an investigation note, not a formal
result publication or a replacement for the original evidence files.

| Attached file | Bytes | SHA256 |
| --- | ---: | --- |
| module-231.log | 1706 | 3069b31c7f582f60e4ccf4b7d9707bc5bc447394ad0b16b5fa46011246d472f0 |
| regression-plan.json | 697688 | cc838c93f26d0a14ab95154c722bc2150d20b9bc1ff96589ccf645a3136299d3 |

These are hashes of the supplied bytes. Upload filesystem timestamps are not
evidence of the original Windows log modification time. Raw attachments are not
copied into the formal latest.log/json paths.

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
6724 planned IDs do not mean6724 tests passed. Completion of preceding modules
cannot be established from this plan and the module231 log alone.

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
exit1. Read the module-phase record before assigning a native exit value.

module-231.json is written only after execute_module returns. Its absence after
a native interruption is expected; absence alone is not an additional defect.
No partial regression can satisfy the full validation receipt or authorize science.

## Current cause boundary

The immediate observed failure class is a Windows access violation during the
historical regression process. The underlying faulty component is not identified.
The Python frame is the interrupted execution location, not a native root-cause
diagnosis. Do not claim a defective comprehension, insufficient RAM, CPU failure,
CUDA failure, CPython incompatibility, stale bytecode or a PyTorch/NumPy bug from
these two attachments alone.

Primary references, consulted2026-11-29:

- [Python3.13 faulthandler](https://docs.python.org/3.13/library/faulthandler.html):
  the fault report contains Python filenames,function names and line numbers;
  Windows exceptions are supported.
- [Microsoft access violation](https://learn.microsoft.com/en-us/shows/inside/c0000005):
  invalid memory reads,writes or execution raise an access-violation exception;
  the documented code is0xC0000005. That code has not yet been read from this
  attempt's module process_exit record.
- [Microsoft application-crash investigation](https://learn.microsoft.com/en-us/troubleshoot/windows-server/performance/troubleshoot-application-service-crashing-behavior):
  Application event1000 can identify the faulting application/module,exception
  code and offset;1001 may provide WER information. A reported DLL can itself
  be a victim of earlier corruption, so its name alone does not settle causation.

## Next bounded action

The standalone [existing-evidence collector](c347-preflight-evidence-collection.md)
implements the collection below as one local report. It is operational tooling;
its independent committed-byte review is already PASS at
8c669fe73adfeefe1e3cec1d38b677b247eb1cef. It does not repair or rerun the experiment,
and does not publish formal latest logs. The newly supplied files do not require
a replacement collector or another software-validation run.

The two attached files are already audited; do not ask for their contents again.
Collect the remaining existing evidence from the exact attempt directory above:

1. Matching regression.log,including the named module's process_exit record and
   validation/runtime records when available. Optional module-231.json only if
   it exists; the collector also preserves an existing validation.log.
2. The original module-231.log modification timestamp and existing Application
   events1000/1001 near that time,
   retaining timestamps,provider,faulting application/module,exception code and
   offset. No event found and event-read failure must remain distinguishable.

The existing collector's report.json is the preferred single attachment. It
preserves the already supplied logs alongside the missing records and states
PARTIAL when evidence is unavailable. A PARTIAL report still contains useful
evidence and must not trigger an automatic experiment retry.

Do not select the newest directory blindly. Do not infer the actual native PID
from the outer wrapper or the thread marker. No event found does not negate the
access-violation text already observed.

No experiment rerun,benchmark edit,test exclusion,environment upgrade,registry
change or scientific publication is authorized by this note. A concrete repair
must follow evidence, preserve the C347 scientific contract, and receive the
required independent committed-byte review before a retry launcher is issued.
If further diagnosis requires a bounded reproducer, register its operational
scope separately; a diagnostic success cannot substitute for the full regression.

## Unchanged registration

Execution revision C347-R0; manifest
8e85821c7d4e69c49cd0695ccb5126a7dbb8b5cc0f5b9ca77f5fb0cd98a0aee3.
All seven OWN files remain byte-for-byte unchanged. Full6724tests/245modules,
951sources/9681protected inputs and all scientific data,seeds,arms,thresholds,
workload and output contracts remain unchanged. Native runtime gate is pending.

No formal C347 latest.log/json is created or replaced. This investigation note
and the mutable handoff record the interruption without fabricating missing log
bytes or changing any accepted scientific verdict.
