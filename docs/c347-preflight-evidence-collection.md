# C347 existing-evidence collection

Date: 2026-11-29 Japan time. Operational C347 recovery support only.
Stage remains V5-B-SAVED-LOSS-TRANSITION; C347 ACTIVE / NOT YET JUDGED.
C346 ACCEPTED VALID NEGATIVE; C348 NOT REGISTERED.

## Purpose and authorization boundary

The current native access-violation excerpt is incomplete and the failed Validate
did not publish a formal log. This collector packages the existing local evidence
into one attachable JSON report. It does not reproduce the crash, run tests or
science, repair the cause, or authorize a C347 retry.

The Python entry point uses only the standard library. Its only child commands
are a read-only Git HEAD lookup and, on Windows, the read-only PowerShell event
helper. It imports no FOLD experiment module, Torch or NumPy. It does not call a
launcher, change dependencies, change Windows configuration, commit or push.

New operational files:

- tools/collect_c347_preflight_failure.py
- tools/collect_c347_windows_events.ps1
- tests_tools/test_c347_preflight_collection.py

The test module is an author-side tooling check, outside C347's preregistered
6724tests/245modules. The inherited exact three-module tests_tools registry,
all seven C347 OWN files, scientific manifest, source/input counts and scientific
conditions remain unchanged. No historical source or accepted test is edited.

## Exact input and local output

The CLI requires --run-folder. There is no latest-directory discovery or default
substitution. For the supplied failure, use exactly:

```text
runs/c347-saved-loss-transition-e2d5ca1308da480aa6c5c3045d552a6a
```

The directory must be an ordinary direct child of this repository's runs/ and
match the C347 attempt naming scheme. Links/junctions and paths outside runs/
are rejected. Only these files are read:

| File | Required | Maximum bytes | Contents retained |
| --- | --- | ---: | --- |
| module-231.log | yes | 10 MiB | Complete UTF-8 text, original SHA256/bytes/time |
| regression.log | yes | 10 MiB | Complete UTF-8 text, original SHA256/bytes/time |
| regression-plan.json | yes | 5 MiB | Raw hash/bytes/time, plan identity and selected32IDs; complete valid inventory text omitted |
| validation.log | no | 10 MiB | Complete UTF-8 text when present, original SHA256/bytes/time |
| module-231.json | no | 10 MiB | Complete UTF-8 text when present, original SHA256/bytes/time |

The missing module231 receipt is expected after a native interruption before the
test runner returns. Optional missing files are reported as MISSING, not created.
No other module files, parent artifacts, checkpoints, data or model weights are
scanned or loaded. A malformed plan remains preserved for inspection.

Log text is decoded explicitly as UTF-8 without newline conversion; re-encoding
the report's text field reconstructs the captured source bytes, including CRLF.
Invalid UTF-8 is flagged and bounded source bytes are preserved as base64 instead.
Missing, oversized, unsafe, unreadable and changing sources remain explicit.

Each opened source's identity/type is checked before reading. The files are read
again once after event collection to detect changes in status, bytes, hash or
modification time. A changed input cannot yield a complete capture. These checks
detect observed changes; they are not a claim of a locked or atomic filesystem
snapshot. Original inputs are never rewritten or deleted.

The only output is an exclusive new local file:

```text
runs/c347-preflight-capture-<new-id>/report.json
```

The console prints its absolute path and SHA256. Existing captures are never
overwritten. /runs/ is already ignored by Git; the report is attached manually.
The formal publisher and docs/experiment-run-logs/c347/latest.* are untouched.

## Identity and interpretation

Report schema: fold-c347-preflight-capture-v1.

- attempt_execution_head comes from the saved regression plan.
- collector.collector_current_head is the Git HEAD during collection. It can be
  newer because investigation/tooling commits were added after the failure.
- collector.sources records the current collector/helper source-file hashes,
  not historical C341/C347 source hashes or independent loaded-code attestation.
- If validation.log has an authoring_runtime_preflight_begin record, its HEAD
  must agree with the plan for complete collection.
- Plan checking locates the expected schema/manifest/module231/32IDs. It is not
  full regression validation and does not substitute for the scientific verifier.
- process_records separates the exact named module's exit from phase=regression.
  Exit decimal must fit signed/unsigned32 and match its hexadecimal encoding.
  The launcher PID must equal the runtime PID or its direct parent, preserving
  the existing Windows venv redirector relationship. Mismatches remain visible.

The output's experiment_executed=False and publication_attempted=False describe
the collector's own actions. They do not independently determine whether an
arbitrary selected historical attempt ever reached science. Likewise, a reported
native exception or DLL name does not prove its underlying cause.

## Windows event collection

Helper schema: fold-c347-windows-events-v1.
The helper uses PowerShell7.3+ with no profile and reads existing Application
Error1000 / Windows Error Reporting1001 records within10minutes before/after the
module log's UTC modification time. It queries at most201 records and retains at
most200, marking the result TRUNCATED when the bound is exceeded.

Named application fields identify Python-related records. An explicit unrelated
application is excluded even if its message mentions Python. Selected application,
module, exception, offset, process and report fields are retained; machine names,
security identities, complete XML and unrelated messages are not copied.
If the application fields are unavailable, a Python-related message fallback is
explicitly labelled. Malformed records and truncated fields remain visible.

The Python caller gives the helper a30-second timeout, without retry. The event
status distinguishes OK, NO_MATCHING_EVENTS, QUERY_FAILED, TRUNCATED, UNAVAILABLE
and NOT_WINDOWS. No matching event means only that the bounded query found none.
It does not negate the existing access-violation log. Read errors are never
silently converted to no events; the report still retains the collected logs.

API reference: [Microsoft Get-WinEvent](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.diagnostics/get-winevent).
The command is available only on Windows; Linux author tests use explicit fixtures.

## Completion and stopping

required_log_capture_complete concerns stable required local evidence and its
locator/process consistency. collection_complete additionally requires a completed
Windows query with OK or NO_MATCHING_EVENTS. QUERY_FAILED, TRUNCATED, UNAVAILABLE
and NOT_WINDOWS therefore keep the overall capture PARTIAL.

- CLI exit0: overall capture COMPLETE.
- CLI exit2: capture PARTIAL; a report was still saved and its path printed.
- An invalid directory or inability to create the report raises an error; do not
  assume a report exists unless a path was emitted.

native_diagnosis_complete is always False. COMPLETE never means the crash is fixed,
the C347 scientific experiment passed, or a retry is ready. A PARTIAL report is
still useful; inspect its explicit missing/error fields before requesting more.
The next human action is to attach the one report. No automatic experiment retry.

## Author verification and review

Author fixture tests:23/23 PASS in4.180s, no failures/errors/skips. Python3.12.14
and actual PowerShell7.5.4 were used. The PowerShell binary was verified against
the official release SHA256:
1fd7983fe56ca9e6233f126925edb24bf6b6b33e356b69996d925c4db94e2fef.

Checks cover original Japanese/CRLF bytes, two distinct HEADs, native vs coordinator
exit, missing/duplicate/malformed exits, signed exits, unrelated/missing PIDs,
out-of-range exit values, changing inputs, pre-read identity replacement, unsafe
paths/links, oversized/non-UTF8 input, exclusive output, event error/truncation,
an actual CLI capture, actual PowerShell AST parsing and mocked event processing.
Python pyflakes and git diff whitespace checks passed.
An actual PowerShell -File invocation also produced one JSON response accepted
by the Python event adapter;its Linux result was correctly NOT_WINDOWS.

An independent pre-publication reviewer found and verified fixes for pre-read
file identity, native PID/exit bounds and incomplete-event completion reporting.
No further blocking source findings remained.

collector_post_authoring_review = PASS
collector_post_authoring_review_target = 8c669fe73adfeefe1e3cec1d38b677b247eb1cef

The independent reviewer fetched all six changed files from this exact remote
commit to EOF and recomputed their Git blob hashes;each matches the committed
object. The commit has sole parent7b63e5a6911b870513e31fee3d927cab2b2055a7 and
treecad090ca0c72b151affbff12fbcf3bf09277851b. Remote Python compilation and
symbol-table audit found zero unbound global names. The three prior fixes and
negative fixtures are present. Formal state,compatibility seals and OWN7 remain
unchanged;no C347 formal latest log is created. The reviewer did not repeat tests.

This PASS releases the existing-evidence collection command only. Native Windows
event access and the user's actual files have not been executed/read by the author
environment. The original crash remains unresolved and C347's native scientific
runtime gate remains pending. This documentation checkpoint is not a scientific
retry registration or permission to substitute its HEAD into invoke_active.
