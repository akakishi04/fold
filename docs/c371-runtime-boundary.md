# C371 runtime and evidence boundary

C371-R0 runs the [V5-B marginal replay diagnostic](c371-bit-replay-preregistration.md)
under the [execution registration](c371-execution-registration.md). The
[dispatcher](../tools/invoke_active_v12.ps1) selects the
[C371 launcher](../tools/invoke_c371.ps1) from the formal handoff.

## What the measurement includes

Every size uses `cutset`, `min_fill`, `product`, `routed` and `dual`.
Only n = 8 also uses `enumerate`. A timed CPU float64 task includes the
full trajectory, terminal query and ranking. Both policies eagerly pay
for their own product and cutset plans. Each computes its own product
proposal and starts again from the original input when the top-two
joint probabilities differ by strictly less than 0.01. The dual policy
also reruns when any of its own three terminal marginals p satisfies
`abs(2*p - 1) < 0.01`. Overlap incurs just one rerun per policy.
A rerun adds one query and one local call per step inside the timer.
The exact reference and offline scores never enter either decision.

Totals are recorded by pass for all tasks and also for the subset with
pair_cycle and triple exteriors. Williams orders balance positions and
directed neighbours within tasks across each depth and template.
Both policies use fixed rules. C371 consumes no C370 scientific
artifacts, trained weights or external datasets. It performs no learning
and makes no decision on adoption or Gate passage.

## Which runtime can run C371

C371-P0 requires native Windows, PowerShell 7.6.11 and the project's
`.venv-py31315/Scripts/python.exe`. The [runtime check](../tools/c371_runtime_boundary.py)
reconstructs the reference from the retained local C350 Q1 certificate,
the frozen C364 diagnostic and the [C366-P1 console witness](c366-runtime-boundary.md).
C366-P1 recorded a preflight mismatch. Applying its single reviewed PATH
change to the earlier reference reconstructs the exact C366-P2 target.
All earlier qualifications, including C370, remain scoped to their own
attempts. C371 requires a fresh observation and independent review.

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
the redacted `c371_runtime_delta` if emitted. File differences can produce
a local `runs/c371-preflight-p0-<id>.json` with a digest on the console.
No preflight output is published. Review the difference before any repair.
Keep the reference hashes and historical certificate unchanged.

## One invocation

1. The v12 dispatcher parses itself and the selected C371 launcher.
   It checks the branch `feat/sft-target-loss`, clean tracked tree,
   expected HEAD, unique active experiment, R0 revision and source review
   in the handoff. The reserve process checks the reviewed source and
   activation bridge before and after preflight. A stale invocation cannot
   run science or publish. The dispatcher reports an existing validated
   publication separately.
2. Reservation creates `runs/c371-attempts/<execution-head>.json` and
   `runs/c371-bit-replay-<id>` exclusively. Starting the logged phase
   requires exit 0, a single C371 preflight PASS record and the run folder.
   A failed reservation never reaches the publisher. Keep any partial
   reservation for review.
3. The parent holds the source and runtime files open while validating
   them. The shell worker checks the v12 dispatcher, C371 launcher and
   unchanged publisher. Ten shell calls cover one shared C364 interface
   probe, four direct publisher cases and five dispatcher and launcher
   cases. Fixtures use disposable local Git repositories, file transport
   and a marked stub. They check stale HEAD, wrong branch, dirty tree,
   failed reservation, UTF-8 preservation and publication of two paths.
4. Each registered current test module runs in its own process. A separate
   verifier rereads the ordered results, raw shell captures, source and
   runtime. Only this attempt's `C371-BIT-RUNTIME-1` readiness record
   unlocks measurement. Historical results stay separate. The check issues
   no reusable certificate.
5. The producer times the registered methods and saves the scientific
   evidence under `runs/`. A fresh verifier reads the saved outputs,
   checks timing arithmetic and replays the primary trajectories. It
   checks exact controls, both proposals against `product`, both
   decisions, the selected trajectories, per-policy work, joint and
   marginal losses and both sets of timing totals. The parent
   checks invocation identity, readiness and the held files at completion.
6. After reservation the launcher attempts console publication once,
   including on failure. Only `docs/experiment-run-logs/c371/latest.log`
   and `latest.json` may enter that commit. Distinguish the execution HEAD
   from the publication commit. Runtime acceptance remains
   `PENDING_EXTERNAL_REVIEW` until independent review of the published
   evidence. Recover the same log after a transport-only failure.
   Never rerun the diagnostic automatically.
