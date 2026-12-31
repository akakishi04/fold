# C370 runtime and evidence boundary

C370-R0 runs the [V5-B selective replay diagnostic](c370-selective-replay-preregistration.md)
under the [execution registration](c370-execution-registration.md). The
[dispatcher](../tools/invoke_active_v11.ps1) selects the
[C370 launcher](../tools/invoke_c370.ps1) from the formal handoff.

## What the measurement includes

Each method runs on fresh CPU float64 inputs. Every size uses `cutset`,
`min_fill`, `product` and `routed`. Only `n = 8` also uses `enumerate`.
Every timed task includes the final query and ranking. The `routed` arm
pays for its own `product` and `cutset` plans at setup. It computes its
own product trajectory first. If the largest two joint probabilities
differ by **strictly less than 0.01**, it starts again from the original
input and computes the full cutset trajectory inside the same timer.
At a gap of 0.01 or higher it keeps the proposal. Each rerun at depth
`d` adds `d` local calls and one final query. The exact reference and
offline scores never enter this decision.

The fixed routing rule is hand-written. C370 consumes no C369 scientific
artifacts, trained weights or external datasets. It performs no learning
and makes no decision on production adoption or Gate passage.

## Which runtime can run C370

C370-P0 requires native Windows, PowerShell 7.6.11 and the project's
`.venv-py31315/Scripts/python.exe`. The [runtime check](../tools/c370_runtime_boundary.py)
reconstructs the reference from the retained local C350 Q1 certificate,
the frozen C364 diagnostic and the [C366-P1 console witness](c366-runtime-boundary.md).
C366-P1 recorded a preflight mismatch. Applying its single reviewed PATH
change to the earlier reference reconstructs the exact C366-P2 target.
All earlier qualifications, including C369, remain scoped to their own
attempts. C370 requires a fresh observation and independent review.

| Fixed evidence | SHA256 |
| --- | --- |
| C366-P1 canonical witness | `93145e8f9b9394bd06958d5d50e2c7359bc5534d25a9a2438f4eb8f2436f62ef` |
| Inherited PATH | `f459c6a31ef5e427526aea73d84259a57bffe4c93b707292506e22e6094d5f69` |
| Runtime identity | `292aa503bc3c76511ac178e9644666b5ce1176d8d6cc2bdf60d042d0ece24a21` |
| File inventory | `c333389b0e10139b1e4ce9edf2768060f9b0cb12f035b34e3038058dbee2e237` |
| Complete runtime | `a5831025746c02fbef3182e3106e129c6fcae73248f8c94b54fb4b622755b792` |

The launcher inherits PATH unchanged. For this invocation it clears the
seven variables recorded absent in Q1 and restores their previous process
settings on exit. They are `OMP_NUM_THREADS`, `MKL_NUM_THREADS`,
`OPENBLAS_NUM_THREADS`, `OMP_DYNAMIC`, `MKL_DYNAMIC`,
`KMP_DUPLICATE_LIB_OK` and `CUBLAS_WORKSPACE_CONFIG`. Python collects
the current identity and full inventory independently. All probe
subprocesses must also have the reviewed PATH digest.

A different PATH, any other identity or file change, unstable observations
or incomplete collection stop the invocation before reservation. Inspect
the redacted `c370_runtime_delta` if emitted. File differences can produce
a local `runs/c370-preflight-p0-<id>.json` with a digest on the console.
No preflight output is published. Review the difference before any repair.
Keep the reference hashes and historical certificate unchanged.

## One invocation

1. The v11 dispatcher parses itself and the selected C370 launcher.
   It checks the branch `feat/sft-target-loss`, clean tracked tree,
   expected HEAD, unique active experiment, R0 revision and source review
   in the handoff. The reserve process checks the reviewed source and
   activation bridge before and after preflight. A stale invocation cannot
   run science or publish. The dispatcher reports an existing validated
   publication separately.
2. Reservation creates `runs/c370-attempts/<execution-head>.json` and
   `runs/c370-selective-replay-<id>` exclusively. Starting the logged phase
   requires exit 0, a single C370 preflight PASS record and the run folder.
   A failed reservation never reaches the publisher. Keep any partial
   reservation for review.
3. The parent holds the source and runtime files open while validating
   them. The shell worker checks the v11 dispatcher, C370 launcher and
   unchanged publisher. Ten shell calls cover one shared C364 interface
   probe, four direct publisher cases and five dispatcher and launcher
   cases. Fixtures use disposable local Git repositories, file transport
   and a marked stub. They check stale HEAD, wrong branch, dirty tree,
   failed reservation, UTF-8 preservation and publication of two paths.
4. Each registered current test module runs in its own process. A separate
   verifier rereads the ordered results, raw shell captures, source and
   runtime. Only this attempt's `C370-ROUTE-RUNTIME-1` readiness record
   unlocks measurement. Historical results stay separate. The check issues
   no reusable certificate.
5. The producer times the registered methods and saves the scientific
   evidence under `runs/`. A fresh verifier reads the saved outputs,
   checks timing arithmetic and replays the primary trajectories. It
   checks exact controls, proposal agreement with `product`, the routing
   decision, the selected result, rerun work and choice scores. The parent
   checks invocation identity, readiness and the held files at completion.
6. After reservation the launcher attempts console publication once,
   including on failure. Only `docs/experiment-run-logs/c370/latest.log`
   and `latest.json` may enter that commit. Distinguish the execution HEAD
   from the publication commit. Runtime acceptance remains
   `PENDING_EXTERNAL_REVIEW` until independent review of the published
   evidence. Recover the same log after a transport-only failure.
   Never rerun the diagnostic automatically.
