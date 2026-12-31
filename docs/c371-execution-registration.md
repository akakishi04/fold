# C371 execution registration

2027-01-01 Japan time · V5-B · C371-R0 · C371-P0

The [formal state](experiment-ledger-and-handoff.md) controls execution.
See the [preregistered comparison](c371-bit-replay-preregistration.md)
and [runtime boundary](c371-runtime-boundary.md).

## Protected sources and inputs

- Branch `feat/sft-target-loss`. The source anchor is
  `d7d300e95156e84f11f6eae0025dac28b675fee8`. The [C370 review](experiment-ledger-addendum-c370-acceptance.md)
  was committed at `cae5d35f4d8ca67d6caa98842e1bb23129438a63`.
- The [executor](../tools/c371_execution.py) validates the canonical SHA256
  of the [machine registration](c371-execution-registration.json),
  `29465200c2abb68fc5aa6a0971596f9867cee98f59b069f36db6880dba3d6170`.
  The [scientific specification](../fold_lm/v05_benchmarks/c371_route_contract.py)
  has SHA256 `796715126ac9e6a29d73b02a69fe3ddddfbac74ead19a2e2770e57274e215d67`.
- The inventory contains 2,114 frozen baseline files, 399 prior additions,
  18 new files, three original consumer files and 370 mutable controls.
  That gives 420 consumer pins and 2,904 tracked paths. The review bridge
  permits control changes only.
- The five C371 benchmark modules, C368 product kernels, C367 scale
  kernels, C364 factor graph, operator data, local operator contract,
  package initializers, lazy helpers, verification modules, tests and
  shell transport are protected. No prior scores, trained weights, models
  or external data are inputs to the comparison. The retained Q1 runtime
  certificate and historical evidence are prerequisites. Readiness is
  specific to the current invocation.
- Generate one fresh population of 7,776 cases in 36 cells after readiness.
  The primary analysis of bit disagreements, bit regret and timing uses
  the same 4,752 nonconcentrated cases in 11 fixed pairs. Record the full
  timing population separately. The control uses the joint probability
  margin. The candidate adds a test of the three binary margins using
  the same strict threshold of 0.01. Charge plans, proposals and every
  triggered rerun separately for each policy.

## Current contracts

The machine registration lists ordered IDs under `tests_lm.`.
Each module runs in its own fresh interpreter. All selected IDs must
start and succeed in order. No skips or exclusions are authorized.

| Module | Tests |
| --- | ---: |
| test_c364_subprocess_transport_r3 | 2 |
| test_verification_boundary | 32 |
| test_verification_baseline | 26 |
| test_verification_publication | 17 |
| test_verification_transition | 5 |
| test_v05_c364_factor_graph | 12 |
| test_v05_c364_operator_data | 11 |
| test_v05_c367_scale_kernels | 7 |
| test_v05_c368_product_kernels | 8 |
| test_v05_c371_route_metrics | 11 |
| test_v05_c371_route_experiment | 13 |
| test_v05_c371_route_evidence | 26 |
| test_v05_c371_runtime | 10 |
| test_v05_c371_execution | 18 |
| **Total** | **198** |

## One invocation and review

Parse the [v12 dispatcher](../tools/invoke_active_v12.ps1) in the outer
PowerShell block and supply the exact activation HEAD. The dispatcher
parses the [C371 launcher](../tools/invoke_c371.ps1) before invoking it.
Skipped preflight starts no measurement and publishes no log. Reserve
once and preserve the attempt. Never retry automatically.

The 18 workers comprise the shell probe, 14 contract modules, an
independent runtime qualification verifier, the measurement and a
fresh numerical verifier. Each has a 1,800-second limit. The producer
times 215,784 tasks with at least 503,496 local calls. The verifier
reconstructs 40,824 first pass tasks with at least 95,256 local calls.
Each rerun adds one final query and one local call per step. Reconcile
both schedules and both sets of triggers by depth. Check exact controls,
each proposal and each selected trace. Score first pass decisions outside
timing. The six scientific files share a 256 MiB limit and are retained
locally. The public summary is bounded by 1 MiB.

Only the console and metadata under `docs/experiment-run-logs/c371/`
are published as `latest.log` and `latest.json`. On completion, fetch
both files and verify execution identity, log bytes, readiness, worker
proofs, receipt, saved replay and final record. Reconstruct all 36
decision groups, losses, additional reruns and both sets of 567 horizon
costs with matched pass omissions. Compare the primary population
before considering secondary groups. Report any remaining errors and
timing tradeoffs. A valid diagnostic does not establish learning or
pass a Gate. Recover the existing log alone if publication fails.
