# C347-NATIVE-PROBE-R1 — one native module diagnostic

Historical revision. The2026-11-30 user report completed all32tests but retained
UNRESOLVED with evidence consistent with an observer exit/cleanup race. Preserve
that attempt; the result audit and separately scoped operational recovery are in
[C347-NATIVE-PROBE-R2](c347-native-probe-r2.md). R1 is not a current retry command.

Date: 2026-11-29 Japan time.
Stage: V5-B-SAVED-LOSS-TRANSITION, operational SAME C347 recovery.
C347 ACTIVE / NOT YET JUDGED; C346 ACCEPTED VALID NEGATIVE; C348 NOT REGISTERED.

## Evidence and one operational question

The completed existing-evidence capture establishes a Windows access violation
in the inherited C341 test module, with no matching Application Error/WER event.
Report427737bytes/SHA256:
1d1fd4f8f048e683529c428c1b3e09ff403ce443fab9a71ed2aaf3a88d0c95cf.
The exact failed attempt is
runs/c347-saved-loss-transition-e2d5ca1308da480aa6c5c3045d552a6a/,
recorded HEADadd330b861020cb903d63208e4c1f444e82328f1.
Module231 exited3221225477/0xC0000005 after27successes, inside test28.
The preceding231modules/6258tests have successful console completion records.
See [the investigation](c347-preflight-native-crash-investigation.md) for full
byte identities, corroboration and interpretation boundaries.

Question: in one instrumented invocation of the same32-test module, does a native
failure recur, and if so what exception address and loaded module does its dump
identify? This is not a new scientific C number or a change to C347-R0.

## Fixed scope

- Exactly one invocation of unchanged tools/c347_execution.py module mode,
  module-index231, tests_lm.test_v05_c341_saved_length_gate_localization.
- All32test IDs in the attached original plan, in the same order. No single-test
  shortcut, exclusions, fixture edits or repeated-until-success execution.
- Preserve the original module_child guard/spec/helpers/validate_plan/loader
  sequence. A direct python -m unittest replacement would omit that preamble.
- Keep .venv-py31315, Windows x64, Python3.13.15, Torch2.10.0+cu130 and NumPy2.3.5.
  No dependency upgrade. Record Python identity and installed distribution
  metadata explicitly; metadata is not loaded-module runtime attestation.
- C341's unchanged setUpClass selects threads2; its fixture uses synthetic logits.
  C347 science, full6724-test Validate, training and accepted-artifact replay are
  not called. The probe is outside the registered tests_tools module inventory.
- C347 OWN7, manifest,951sources/9681inputs, all scientific data,seeds,arms,gates
  and the original C341 benchmark/test blobs remain unchanged.

The observer intentionally changes the startup context: a stdlib handshake and
native debugger are present. Debugger scheduling,addresses and wrapper imports
can affect reproducibility. A non-reproduction does not establish a repair or
rule out interpreter,extension,environment or hardware faults.

## Original plan and separate output

Original regression-plan.json is read-only and identified by697688bytes/SHA256
cc838c93f26d0a14ab95154c722bc2150d20b9bc1ff96589ccf645a3136299d3.
Strict JSON,245unique modules/6724unique IDs, the full ordered-ID hash and the
6652-ID parent prefix are checked. Module231's32IDs are compared with the accepted
C341 source AST. No full-suite loader or earlier test module is executed.

The bootstrap creates one new ordinary,ignored directory:

```text
runs/c347-native-probe-<new-id>/
```

The controller preserves original-plan.json and writes a derived
regression-plan.json with only commit_sha rebound to the reviewed probe HEAD.
It records both hashes and the changed field. An exclusive probe-start.json
prevents reusing a started directory. The old attempt's files are never modified.
The original plan is checked again after the invocation.

The probe's module-231.json is diagnostic evidence in this separate directory.
It is not a validation receipt, cannot replace earlier proof files, and must not
be incorporated into a formal C347 regression as if the full suite completed.

## Tool bootstrap and license

tools/invoke_c347_native_probe.ps1 verifies branch,ExpectedHead,tracked-tree and
unique ACTIVE C347 before setup, and again before the controller. Its source is
parsed with the actual PowerShell AST parser. Native Python checks its patch
version and compiles the two probe Python sources before any test invocation.

The bootstrap obtains Microsoft Sysinternals ProcDump from the official URL:
https://download.sysinternals.com/files/Procdump.zip .
The bytes were downloaded and hashed on2026-11-29; the official page describes
ProcDump12.02. These pins are mandatory, not best-effort checks:

| File | Bytes | SHA256 |
| --- | ---: | --- |
| Procdump.zip | 1295601 | 5fe68e81632f13188930affff20a9a9910170bae654360850d3108cead708a2d |
| procdump64.exe | 743752 | 22c2a2b09ade73a342a18dab838354385f73fc98e324b9903fd61fff949c5124 |
| Eula.txt | 7490 | 8329bcbadc7f81539a4969ca13f0be5b8eb7652b912324a1926fc9bfb6ec005a |

Only the two exact archive entries procdump64.exe and Eula.txt are extracted into
the new output's bin/. Hash mismatch, duplicate/missing entries, invalid signature
or non-Microsoft publisher stops setup. No alternative download or retry is used.
Windows Get-AuthenticodeSignature must return Valid with Microsoft Corporation
as the signer. Hashes,signature identity and file version enter tool-receipt.json.

The user command explicitly supplies -AcceptProcDumpEula. The controller uses
ProcDump's -accepteula option; Sysinternals may store the acceptance state. Do not
describe this as zero registry writes. No AeDebug/WER configuration or postmortem
debugger registration is requested. Tool download/signature setup is operational
work, separate from C347's unchanged scientific network-call contract.

## Runtime PID and debugger gate

1. Start a stdlib-only worker using the same registered venv executable.
2. Before any FOLD import, the worker records a fresh nonce,HEAD,pid,parent_pid,
   native process creation time and initial debugger-present=false.
3. Bind the launched process's retained handle and the worker's real native
   handle,creation time,image and parent relation. The runtime PID may be the
   launcher's direct child because Windows venv uses a redirector. Never reuse
   the failed attempt's historical PID100756.
4. Start the verified ProcDump with PID targeting:

   ```text
   procdump64.exe -accepteula -mm -e -n 1 <actual-runtime-pid> <new-dump-folder>
   ```

5. Require the owned monitor to be alive and the verified worker to be debugged.
   Publish an identity-bound go record; the worker rechecks nonce,HEAD,PID,
   creation time and local debugger presence before entering the original path.
6. Execute the unchanged module_child once in the same process via runpy. Do not
   exec or launch another interpreter after attaching the debugger.

module_child_invocations is the marker immediately before attempting the original
entry point,at most1. Reaching module_child's actual begin marker is separately
recorded in module_markers; an import/prelude crash can occur before that point.

IsDebuggerPresent only detects a debugger, not its identity. The gate combines
the initially absent debugger, new owned monitor, process identity and matching
ready/go records. External interference cannot be ruled out by that API alone.
ProcDump -x is not used because it could monitor the venv redirector instead.

Use -e without1: only unhandled,second-chance exceptions trigger a dump. At most
one mini dump is requested. No -i,-u,-wer,-k,-r,-t or first-chance filter is added.
Ready and attach have30-second deadlines; module execution has180seconds;
monitor completion has30seconds. These are operational diagnostic limits, not
new scientific timeouts. Cleanup has separate bounded waits and no retry.

Process termination targets only this invocation's verified handles and monitor.
ProcDump -cancel is scoped to this bound worker PID; it can affect all ProcDump
instances monitoring that same PID. It is used for graceful detach when needed,
followed by bounded owned-process termination. Never stop processes by the generic
name python or target another application. Cleanup failures are retained and
cannot yield a successful probe.

## Dump metadata and report

tools/c347_native_dump.py is a stdlib-only,read-only parser. It reads finalized
dump bytes with bounded seeks/chunked hashing and a256MiB file limit. A dump may
exceed that limit; it then remains local and is reported TOO_LARGE, not success.
The limit is an analysis cap, not a promise that ProcDump writes bounded bytes.

The parser verifies header/version,stream directory,RVA/size/count boundaries,
UTF-16 names and required exception/module structures. It records:

- native exception code,thread ID,instruction address and parameters;
- for access violations,read/write/execute and the inaccessible address,
  separately from the address of the faulting instruction;
- MiscInfoStream ProcessId, when its validity flag is set, matched to the actual
  worker PID. Exception ThreadId is never used as a process identity;
- loaded module basenames,versions,image ranges and the fault's module-relative
  address using half-open image ranges. Zero or multiple matches stay explicit.

Malformed,changing,unsafe or wrong-PID dumps are INVALID. Missing PID or other
incomplete metadata remains PARTIAL. No native stack unwinding,source-symbol
resolution or first-corruption diagnosis is implemented. The complete raw dump
is retained locally for later analysis without another test invocation.

The user initially attaches only report.json. It contains worker/monitor log
bytes and hashes, original/derived plan identity,runtime/tool identity, separate
process exits,the32-ID receipt when present,and bounded dump metadata. No dump
memory or binary is embedded. Failures and partial results after output-directory
creation retain their evidence, including missing/wrong Python prerequisites.
Invalid repository,platform or missing EULA acceptance stops before directory
creation and reports the reason directly in the terminal.

## Outcome and stop

| Condition | Operational outcome |
| --- | --- |
| Full32-ID receipt,worker exit0,monitoring coverage,no dump | NON_REPRODUCED |
| Native AV exit and one valid,PID-matched AV dump | NATIVE_CRASH_CAPTURED; individual metadata may remain incomplete |
| Missing prerequisite or attach gate before invocation | PREFLIGHT_FAILED |
| Operational deadline exceeded | TIMEOUT |
| Other failure,missing binding,invalid dump or incomplete coverage | UNRESOLVED |

ProcDump's exit code is reported separately and is never substituted for the
test result. NON_REPRODUCED is not formal PASS. NATIVE_CRASH_CAPTURED identifies
captured evidence, not a defective component's root cause. All outcomes retain
native_diagnosis_complete=false and no scientific execution/publication.
Do not automatically repeat the probe, run full Validate or register C348.

## Author verification and independent review

Author integration check:69/69 PASS in9.657s, failures/errors/skips0, using
Python3.12.14 and actual PowerShell7.5.4. Breakdown:controller25, minidump parser32,
PowerShell bootstrap12. Fixtures cover native process identity/owned cleanup,
attach-before-invocation,normal-exit races,timeout/finalization failures,plan
immutability,wrong-PID/malformed/partial dumps,hash/signature rejection,archive
paths/duplicates,actual Git guards and preflight-failure report/exit-code handling.
They use synthetic process events,dump bytes and tool responses; they do not
deliberately crash Windows or run the FOLD module. The root also validated the
actual attached plan and original C341 source without importing FOLD:all32 IDs
and source pins match,and commit_sha is the only derived-plan field changed.

native_probe_post_authoring_review = PASS
native_probe_post_authoring_review_target = 10082830b55184c30b8d8997b6afce0b295dc0a5

The independent reviewer fetched all9changed files from that remote commit to EOF
and recomputed every Git blob/hash. All5Python files passed AST/compile,pyflakes
and every-scope symbol-table checks with zero unbound globals. The actual
PowerShell7.5.4 parser reported zero errors on the fetched launcher. The69fixture
definitions agree with the author's executed total;the reviewer did not rerun them.
PID/creation-time ownership,attach gating,runpy call order,plan binding,dump parsing,
outcome classification and failure-report retention have no blocking findings.
Formal state,legacy compatibility seal,OWN7,accepted C341 and the inherited
regression registry remain unchanged. No formal C347 log is created or replaced.

Use the final documentation-only readiness checkpoint containing this PASS as
the probe ExpectedHead. The review target above identifies the source commit;
the subsequent readiness commit changes only this contract and the handoff.
All6tool/test blobs remained exactly those reviewed at that readiness checkpoint.
It enabled only the bounded diagnostic command. Native Windows debugger
attachment and this user's32-test invocation were pending at that checkpoint;
the subsequently supplied R1result is recorded in the R2audit linked above.
Software fixture success is not a native runtime
attestation,root-cause diagnosis or formal C347 scientific evidence.

## Primary references

- [Microsoft ProcDump](https://learn.microsoft.com/en-us/sysinternals/downloads/procdump)
- [IsDebuggerPresent](https://learn.microsoft.com/en-us/windows/win32/api/debugapi/nf-debugapi-isdebuggerpresent)
- [CheckRemoteDebuggerPresent](https://learn.microsoft.com/en-us/windows/win32/api/debugapi/nf-debugapi-checkremotedebuggerpresent)
- [MINIDUMP_HEADER](https://learn.microsoft.com/en-us/windows/win32/api/minidumpapiset/ns-minidumpapiset-minidump_header)
- [MINIDUMP_EXCEPTION_STREAM](https://learn.microsoft.com/en-us/windows/win32/api/minidumpapiset/ns-minidumpapiset-minidump_exception_stream)
- [MINIDUMP_EXCEPTION](https://learn.microsoft.com/en-us/windows/win32/api/minidumpapiset/ns-minidumpapiset-minidump_exception)
- [MINIDUMP_MODULE](https://learn.microsoft.com/en-us/windows/win32/api/minidumpapiset/ns-minidumpapiset-minidump_module)
- [MINIDUMP_MISC_INFO](https://learn.microsoft.com/en-us/windows/win32/api/minidumpapiset/ns-minidumpapiset-minidump_misc_info)
