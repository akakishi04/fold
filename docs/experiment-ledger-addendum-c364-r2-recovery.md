# C364-R1 failure review and C364-R2 recovery

2026-12-14 Japan time. Stage: V5-B-NEXT-PRINCIPLE-CONSOLIDATION-PILOT.

## Verdict and exact evidence

**C364-R1 INVALID EXECUTION / scientific result NOT JUDGED.** Continue the
same C364 with a separately reviewed R2 execution revision. The scientific
specification remains C364-R0. This does not accept a scientific negative or
change any earlier acceptance, comparison, threshold or Gate F.

| Evidence | Identity |
| --- | --- |
| Execution HEAD | `728a13346ae946817229aaf61c663ecd82cb2491` |
| Log publication | `259e69420da68dea0be24c04aa2ea10f2e0165fa` |
| Native console bytes | 93986, CRLF |
| Native console SHA256 | `c97f60a679b5e4c1f9e11912c0939a403cab01974227a8ab81fa31563c003c4c` |
| Full observed/registered runtime SHA256 | `ce908901714ed8626a178eaf65f8b58b519ea29b2d54070671d126551cf01416` |
| Failing phase | `powershell-interface.log`, exit 1, 15.687756 seconds |

Root and an independent reviewer fetched the exact publication. Its parent is
the execution HEAD; only the two C364 publication files changed. Reconstructing
native CRLF bytes reproduces metadata length and SHA256. The complete runtime
comparison passed. All 186 registered test IDs passed in 12 fresh module
processes, with closed proofs, exact ordering, no omissions or skips.

The actual interface probe, publisher stale-HEAD rejection and publisher
wrong-branch rejection passed. The next case intentionally made a tracked file
dirty. The publisher was supposed to refuse publication. Instead, the harness
failed while interpreting that refusal's stderr:

```text
native_powershell_probe -> publisher_probe -> dirty = invoke(initial)
  -> _run -> stderr.decode("utf-8", errors="strict")
UnicodeDecodeError: byte 0x81 at position 334
```

Publisher success, launcher round trip, fresh qualification verifier, science
and saved scientific verification were not reached. The complete failed R1
attempt and its marker remain preserved. `execution_log_publish = PASS`
reports successful evidence publication, not experiment validity.

## Cause, reproduction and prior review gap

The source assumed a UTF-8 wire encoding without setting the fresh PowerShell
process's console encoding before its target/error renderer ran. File encoding
and `$OutputEncoding` alone do not establish that redirected-output contract.
The old helper captured stderr but decoded it before saving the raw bytes.

The published failure proves invalid UTF-8 on stderr; it does not establish
the complete native encoding or recover the lost buffer. Byte 0x81 alone is
insufficient to identify CP932. In controlled author reproduction, the actual
unchanged publisher under explicitly selected CP932 generated an error-renderer
ellipsis encoded as 81 63 and the same decoder failure. Explicit UTF-8 setup
made its dirty-tree refusal retain exit 1 and its message while decoding
strictly. Stale/wrong refusals and a clean local-bare publication also passed.
These are controlled author fixtures, not recovered native stderr or Windows
qualification.

Prior shared publication tests used replacement decoding, and the author's
default shell emitted UTF-8. Their success did not cover the strict decoder's
legacy-console error path. Review also missed that isolated Python `-I`
ignores `PYTHONIOENCODING`; generated Python children now configure their own
streams explicitly. A bootstrap must preserve a successfully handled native
exit 23, deliberate script exit 17, terminating errors and parse failures
separately; blindly exiting with a leftover `$LASTEXITCODE` is incorrect.

## R2 correction and evidence contract

R2 adds a single bounded transport used by every fresh PowerShell call in the
probe. Named string arguments are passed as a UTF-8 JSON payload and splatted
as a hashtable; they are not evaluated as code. A fixed encoded bootstrap sets
strict UTF-8 console input/output and pipeline encoding before the actual
target. `-OutputFormat Text` avoids an implicit CLIXML stderr representation.
Each Windows probe child receives a private hidden console with redirected
pipes, so its console setup cannot change the caller's code page.

Raw stdout, stderr, process exit and capture metadata are closed and fsynced
before strict decoding. A failed decoder retains byte offsets, nearby hex,
file paths and hashes. Invalid bytes, timeout, incomplete output, size excess
or spawn failure fail the attempt; there is no replacement/ignore decoding or
guessed-code-page retry. Limits are 1 MiB per command, 32 MiB per session,
256 commands and 128 KiB per metadata record. Child commands normally have
90-second limits; the fresh worker keeps its registered 3600-second limit.

Saved verification rehashes the complete raw closure, rebuilds the exact
bootstrap arguments, rehashes target scripts and decodes strictly again. Ten
ordered PowerShell cases bind actual executable, target, named arguments,
working directory, PID/exit and output markers: interface; three publisher
refusals and its successful publication; three dispatcher skips, failed
reservation and successful fixture dispatch. Refusal flags alone are not
accepted. A negative case cannot contain a publication PASS. Native proof
requires Windows private-console isolation. Disposable Git fixtures suppress
inherited Git redirection/configuration, hooks and signing and use local bare
remotes only.

The outer R2 launcher also matches PowerShell's native pipeline decoder to
Python's explicit UTF-8 before `Tee-Object`, restoring the prior console and
pipeline encoding in `finally`. This is a temporary console setting, not an
installed runtime or persistent configuration change. Generated Python `-I`
interface/launcher fixtures explicitly configure both output streams.

## Same invocation through the scientific result

The first worker after the complete pinned runtime/source comparison is now
the actual PowerShell interface/probe. It precedes the bulk test bodies, so a
repeat of this interface failure stops before spending time on all modules.
Then the same invocation executes all registered current tests, a fresh
qualification verifier, unchanged learning/evaluation, a fresh saved-only
scientific verifier, final source/output rereads and evidence publication.

All original 186 tests remain selected, plus 13 transport, 11 R2 helper and
15 R2 executor cases: **225 tests in 15 fresh module processes**, no exclusions.
Some scientific unit fixtures deliberately construct/train tiny invented
models; they do not consume the registered native scientific populations.
No author fixture PASS is promoted to native qualification or science.

Q1 remains immutable historical evidence. The same complete reviewed
PowerShell 7.6.11 runtime must match. Q2 is THIS_ATTEMPT with external
acceptance pending public-evidence review, never a reusable certificate.
The R2 source/attempt identities are separate; R0/R1 science, data, gates,
24576 optimizer updates and 41496 neural forwards remain fixed.

## Preservation and review

All existing noncontrol paths at publication 259e694 remain byte-identical.
The preceding handoff is archived at
`handoff-history/c364-before-r2-transport-recovery.md`: 71263 bytes,
SHA256 `9ea9a30d82f0c43cca29e4e769c27aa157a0299f02f02852abf9f291fe151439`.
The [R2 registration](c364-r2-execution-registration.md) binds all new paths
and ordered test IDs. The authoritative handoff records exact committed
remote-source review and the separate control-only activation. A native
command is supplied only after that independent review passes.

After the native completion report, retrieve the new published evidence,
review actual readiness and scientific results, then determine the next
research action. No automatic retry, attempt deletion, next-C launch or gate
relaxation is authorized by this recovery.

## Primary technical references

- [Console.OutputEncoding](https://learn.microsoft.com/en-us/dotnet/api/system.console.outputencoding)
- [Windows process creation flags](https://learn.microsoft.com/en-us/windows/win32/procthread/process-creation-flags)
- [Windows standard handles and new consoles](https://learn.microsoft.com/en-us/windows/console/getstdhandle)
- [Python 3.13 isolated mode](https://docs.python.org/3.13/using/cmdline.html#cmdoption-I)
