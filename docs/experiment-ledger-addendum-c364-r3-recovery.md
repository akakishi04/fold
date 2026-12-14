# C364-R2 failure review and C364-R3 portability recovery

2026-12-14 Japan time. Stage: V5-B-NEXT-PRINCIPLE-CONSOLIDATION-PILOT.

## Verdict and exact evidence

**C364-R2 INVALID EXECUTION / scientific result NOT JUDGED.** Recovery remains
within C364. Scientific revision stays C364-R0. The failed R2 attempt and its
registration are preserved; no previous test failure is relabeled PASS.

| Evidence | Verified identity |
| --- | --- |
| Execution HEAD | `3f3ffd41b71e7a6d28870e5c41536abba107643f` |
| Publication HEAD | `2b2d335761d9d6f8f24f3abc9819cf88b82937f4` |
| Native CRLF log bytes | 106030 |
| Native log SHA256 | `d62bbe93c213a879fc7f32c75fc73ad13a743e8fc713ae874cd74da5687fc5b1` |
| Failed worker | `module-12.log`, exit 1, 24.134088 seconds |
| Unittest output | 13 tests in 11.623 seconds, 2 failures |

Root and an independent reviewer fetched the exact publication. Its parent is
the execution HEAD and only the two C364 publication files changed. Native
CRLF reconstruction matches length and SHA256. All 13 completed worker records
(the actual PowerShell probe plus 12 test modules) have consistent canonical
hashes, context, invocation identity and worker/launcher PID relationships.
The 186 completed test IDs match the first 12 registered groups exactly,
without omissions or skips.

## What passed, and what did not execute

The full runtime comparison passed against the unchanged SHA256
`ce908901714ed8626a178eaf65f8b58b519ea29b2d54070671d126551cf01416`.
The actual native PowerShell probe completed in 33.797037 seconds: explicit
UTF-8 interface, all three actual publisher refusals, successful publication,
dispatcher skips, failed reservation and successful copied-launcher fixture.
Its complete transport receipt contains 56 subprocess captures and all 10
PowerShell cases. The previous Unicode decode failure did not recur in this
native probe. This is evidence for the repair in that tested scope, not final
Q2 qualification or a valid scientific execution.

After the 186 completed tests, the new transport module reported 11 successes
and two failures. Thus 199 tests ran with 197 reported successes and two
failures; the failed module has no completed success proof. The remaining 26
registered tests were not reached. Fresh qualification, scientific learning/
evaluation and saved scientific verification were not reached. Publication
PASS means that the failure log was published successfully.

## The two exact causes

### Disposable Git remote used a native filesystem string

`tests_lm.test_c364_subprocess_transport.TestSubprocessTransport.test_actual_publisher_refusals_and_local_roundtrip`
registered its local bare remote using `str(remote)`. On Windows this produced
backslashes. The unchanged publisher requires the canonical repository suffix
`[:/]akakishi04/fold(?:\.git)?$`, so it correctly rejected the fixture's origin
before reaching the stale-HEAD case the test expected.

The actual qualification helper already used `bare.as_posix()` and had passed
that native round trip. R3 corrects the unittest fixture to the same path
contract, verifies Git's stored origin, and explicitly checks a PureWindowsPath
case on every author/native host. The publisher's origin guard is unchanged.

### Native text output was incorrectly required to end in LF

`tests_lm.test_c364_subprocess_transport.TestSubprocessTransport.test_empty_native_argument_and_child_environment_do_not_mutate_parent`
expected `日本語\n` from a Python `print()` call. The Windows child emitted
`日本語\r\n`, which the transport preserved correctly. The erroneous assertion
prevented the later pipeline/Tee subcase of this unittest from running.

R3 tests native `os.linesep`, deliberate LF and deliberate CRLF separately on
every host. Each compares both the exact decoded text and saved raw UTF-8
bytes for stdout and stderr. The transport does not normalize newlines, strip
output, relax decoding or accept missing evidence. The original isolated
Python, empty/Unicode argument, environment, pipeline/Tee and restoration
contracts remain tested.

These are authoring/review defects in the new test fixtures. Successful Linux
tests did not exercise the Windows path representation or native newline
assumptions. The replacement checks now make both distinctions observable in
the author environment as well as on Windows.

## Explicit replacements and execution order

The two original test methods remain unchanged in the preserved R2 source.
R3 preregisters exactly those two IDs as excluded predecessors, each mapped
one-to-one to a method with the same suffix in
`tests_lm.test_c364_subprocess_transport_r3.TestSubprocessTransportR3`.
Reasons are `WINDOWS_LOCAL_REMOTE_PATH_SEPARATOR` and `NATIVE_STDERR_NEWLINE`.
The two old native failures remain failures in the R2 evidence.

R3 requires both predecessor IDs to exist exactly once in the original loader,
selects every other ID in original order, rejects unknown omissions, and
requires both replacements. The selected suite uses the existing start/
success tracker and retains zero-skip/zero-failure completion requirements.
The exact mapping is included in registration, public execution output and
the final execution summary. Excluded predecessors are not reported as
reexecuted or passed.

The actual PowerShell probe remains first. The two replacement tests now run
immediately after it, before the bulk older modules, so the current portability
failure is checked early. All 223 unaffected R2 tests remain selected, plus
the two replacements and eight R3 execution-contract tests: **233 selected
tests in 17 fresh module processes**. The other 11 original transport tests
are unchanged. Source review found no additional concrete Windows path/newline
defect in those tests or the previously unreached R2 helper/executor tests.

After all current tests, the same invocation continues through fresh Q2
readiness, unchanged science, saved-only verification, final rereads and log
publication. There is no separate software-only user round or automatic retry.

## Preservation and limits

The actual R2 transport and shared PowerShell interface probe remain unchanged.
New R3 qualification/launcher files retarget only revision, entry paths and
the preservation anchor. Scientific model/data/gates, three seeds, two learned
arms, 24576 updates and 41496 neural forwards remain fixed. Q1 is historical;
Q2 stays THIS_ATTEMPT, externally pending and non-reusable. Native R3 remains
unexecuted during author checks.

All existing noncontrol source at publication 2b2d335 is preserved. The previous
handoff archive is `handoff-history/c364-before-r3-portability-recovery.md`,
72485 bytes, SHA256
`40f857852d90afbb126d7e8ce24595a9b14e154398f65acea65bf4cffb78f560`.
The [R3 registration](c364-r3-execution-registration.md) binds the complete
source and exact selected IDs. Final independent review must fetch the exact
committed remote source before a control-only activation and user command.

After native completion, retrieve the new publication, review its actual
evidence and scientific verdict, then continue concrete research work. R0/R1/
R2 attempts are retained; no next-C launch or threshold change is part of this
recovery.

## Primary API references

- [Python text-stream newline handling](https://docs.python.org/3.13/library/io.html#io.TextIOWrapper)
- [PurePath.as_posix](https://docs.python.org/3.13/library/pathlib.html#pathlib.PurePath.as_posix)
