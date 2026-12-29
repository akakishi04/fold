# C367 runtime and evidence boundary

C367-R0 runs the [V5-B scale and cost diagnostic](c367-scale-cost-preregistration.md)
under the [execution registration](c367-execution-registration.md). It measures
CPU float64 computation on generated inputs. There are no parent scientific
files, trained weights or external datasets to load. A valid measurement
does not establish trainability, production adoption or a Gate pass.

## Which runtime can run C367

C367-P0 requires native Windows, PowerShell 7.6.11 and the project's
`.venv-py31315/Scripts/python.exe`. The retained C350 certificate is a required
local dependency. Reconstruct the reference from its immutable Q1 record,
the frozen C364 diagnostic and the [C366-P1 console witness](c366-runtime-boundary.md).
C366-P1 was a preflight mismatch. Its single reviewed PATH change reconstructs
the exact C366-P2 reference. The same evidence fixes the C367 comparison
target. The C366 execution and its acceptance grant no C367 qualification.

| Fixed evidence | SHA256 |
| --- | --- |
| C366-P1 canonical witness | `93145e8f9b9394bd06958d5d50e2c7359bc5534d25a9a2438f4eb8f2436f62ef` |
| Inherited PATH | `f459c6a31ef5e427526aea73d84259a57bffe4c93b707292506e22e6094d5f69` |
| Runtime identity | `292aa503bc3c76511ac178e9644666b5ce1176d8d6cc2bdf60d042d0ece24a21` |
| File inventory | `c333389b0e10139b1e4ce9edf2768060f9b0cb12f035b34e3038058dbee2e237` |
| Complete runtime | `a5831025746c02fbef3182e3106e129c6fcae73248f8c94b54fb4b622755b792` |

The launcher inherits PATH and never rewrites it. For this invocation it
clears the seven variables recorded absent in Q1, then restores their
original process settings on exit. They are `OMP_NUM_THREADS`,
`MKL_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `OMP_DYNAMIC`, `MKL_DYNAMIC`,
`KMP_DUPLICATE_LIB_OK` and `CUBLAS_WORKSPACE_CONFIG`. The Python collector
reads the current identity and full inventory independently. All probe
subprocesses must also have the reviewed PATH digest.

Before reservation, a different PATH, another identity or file change,
unstable observations or incomplete collection stop the invocation.
Inspect the redacted `c367_runtime_delta` if emitted. File differences can
also produce a local `runs/c367-preflight-p0-<id>.json` with a digest on
the console. No preflight output is published. Review the difference
before any repair. Never substitute the currently observed hash into
the reference, change the older certificate or retry automatically.

## One invocation

1. The v8 dispatcher parses itself and the selected C367 launcher. It
   checks the branch `feat/sft-target-loss`, tracked tree, expected HEAD,
   unique active experiment, R0 revision and source review in the handoff.
   The reserve process verifies the reviewed source and activation bridge
   again, before and after preflight. A stale invocation cannot run science
   or publish. A validated existing publication is reported separately.
2. A successful reservation exclusively creates
   `runs/c367-attempts/<execution-head>.json` and
   `runs/c367-scale-cost-<id>`. Starting the logged phase requires exit 0,
   a single explicit C367 preflight PASS record and an existing run folder.
   A failed reservation never reaches the publisher. Keep any partial
   reservation for review.
3. Under held reads, the parent validates the complete source and runtime.
   The shell worker tests the actual v8 dispatcher, C367 launcher and
   unchanged publisher. The shared C364 interface and transport retain
   their wire formats. The ten shell calls cover one interface probe,
   four direct publisher cases and five dispatcher/launcher cases.
   The fixtures permit only local Git file transport to disposable bare
   repositories. Their interpreter runs a marked stub. The probes check
   stale HEAD, wrong branch, dirty tree, failed reservation, UTF-8 byte
   preservation and successful publication of exactly two paths.
4. Each registered current test module runs in a fresh process. A separate
   verifier rereads all ordered test results, shell evidence including raw
   captures, source and runtime. Only this attempt's readiness record for
   `C367-SCALE-RUNTIME-1` can unlock measurement. Historical results are
   kept separate. No reusable certificate is issued.
5. The producer measures the registered exact and approximate arms. An
   independent saved-output verifier checks the evidence and replays the
   numerical work. Invocation identity, readiness and held files are
   checked through completion. All scientific payloads stay under `runs/`.
6. After reservation the launcher attempts console publication once, even
   if the run fails. Only `docs/experiment-run-logs/c367/latest.log` and
   `latest.json` may enter that commit. The execution HEAD and publication
   commit have distinct roles. Runtime acceptance remains
   `PENDING_EXTERNAL_REVIEW` until independent review of the published
   evidence. A transport-only failure calls for recovery of that same log,
   without rerunning the diagnostic.
