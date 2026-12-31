# C370 execution registration

2026-12-31 Japan time · V5-B · C370-R0 · C370-P0

The [formal state](experiment-ledger-and-handoff.md) controls execution.
See the [preregistered comparison](c370-selective-replay-preregistration.md)
and [runtime boundary](c370-runtime-boundary.md) for the interpretation.

## Protected sources and inputs

- Branch `feat/sft-target-loss`. The source anchor is
  `0658942d1979499153d90d49d7d64f557c6755d0`. The [C369 review](experiment-ledger-addendum-c369-acceptance.md)
  was committed at `5590d25ec86193cf6f13a685944ea12d58cdb30e`.
- The [executor](../tools/c370_execution.py) checks the canonical SHA256
  of the [machine registration](c370-execution-registration.json),
  `0901809b7d0f34d728bd73c63c85c531a68803d607d8ddac6dd379783914a2b4`.
  The [scientific specification](../fold_lm/v05_benchmarks/c370_route_contract.py)
  has SHA256 `fd295f5b7c493baa66c2750c11421821c67a6ea693257c3dd593e57255b11002`.
- The inventory contains 2,114 frozen baseline files, 379 prior additions,
  18 new files, three original consumer files and 368 mutable controls.
  That gives 400 consumer pins and 2,882 tracked paths. The review bridge
  permits control changes only.
- Protected dependencies include the five C370 benchmark modules, C368
  product kernels, C367 scale kernels, C364 factor graph, operator data
  and local operator contract, package initializers, lazy helpers,
  verification modules, tests and shell transport. There are no parent
  predictions, saved inputs, trained weights, models or external data
  on the deciding path. The retained Q1 certificate and historical
  evidence remain prerequisites. Qualification is specific to this attempt.
- After readiness, the producer constructs one fresh set of 7,776 cases
  in 36 cells. The primary decision comparison uses the same 11 size
  and family pairs and two exterior templates as C369. It contains 4,752
  new cases. Timing covers all three templates. The ten pairs stable in
  both prior measurements are fixed in advance for the joint analysis.

## Ordered contracts

The machine registration lists the complete IDs under `tests_lm.`.
Run each module in a fresh interpreter. All IDs must start and succeed
in the registered order. No skips or exclusions are authorized.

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
| test_v05_c370_route_metrics | 6 |
| test_v05_c370_route_experiment | 10 |
| test_v05_c370_route_evidence | 20 |
| test_v05_c370_runtime | 10 |
| test_v05_c370_execution | 18 |
| **Total** | **184** |

## One invocation

The outer PowerShell block parses the [v11 dispatcher](../tools/invoke_active_v11.ps1)
and supplies the exact activation HEAD. The dispatcher parses the
[launcher](../tools/invoke_c370.ps1) before invocation. Skipped preflight
starts no measurement and publishes no log. Reserve once, preserve the
attempt and never retry automatically.

The 18 workers comprise the PowerShell probe, 14 contract modules, the
qualification verifier, the measurement and a fresh numerical verifier.
Each worker has a 1,800-second limit. The producer measures 141,912 tasks
and at least 331,128 local calls. The verifier reconstructs 33,048 first
pass tasks and at least 77,112 calls. Each actual reroute adds a query
and one local call per step to its own phase. The routed arm pays for
both plans and for every triggered full rerun. Verify proposal, branch,
selected trace and counts independently. Score first pass decisions
outside timing. Check every pass against controls and repeat signatures.
The six local scientific files share a 256 MiB limit. The public summary
has a 1 MiB limit.

## Completion review

Only the console and metadata are published under
`docs/experiment-run-logs/c370/latest.log` and `latest.json`.
After completion, fetch both files and verify the execution HEAD, log
bytes, qualification, worker proofs, producer receipt, fresh replay and
final record. Reconcile all denominators, actual reroutes by depth, paired
choices, losses and marginal decisions. Recompute all 459 horizon totals
and matched pass omissions. Interpret decision changes together with
costs in the preregistered groups. A complete diagnostic does not decide
adoption or any Gate. Recover only the existing log if publication fails.
