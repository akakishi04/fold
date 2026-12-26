# C366 execution registration

2026-12-27 Japan time · C366-R0 · V5-B

Use the [formal state](experiment-ledger-and-handoff.md) for availability.
Execution requires exactly one active experiment, the reviewed revision
and its source commit, the activation commit and a clean tracked tree.
The [research decision](research-direction-after-c365.md),
[scientific preregistration](c366-positive-transfer-preregistration.md)
and [runtime boundary](c366-runtime-boundary.md) specify the question,
the numerical comparison and the failure policy.

## Bound source and evidence

- Branch `feat/sft-target-loss`. Source anchor `3d6722f2f8b3682e1e00da9eec5d2835dc768ea3` is the C365 acceptance.
- [Machine registration](c366-execution-registration.json), canonical SHA256
  `0f772ba24982f3e2bab12c4e991355d4d3305b11d2fb9da6797fd9d1a78cc39f`.
  The [executor](../tools/c366_execution.py) checks this digest and the
  [science contract](../fold_lm/v05_benchmarks/c366_structured_operator_contract.py).
- Retain 2,114 frozen baseline blobs. The allowlist covers 277 earlier
  additions and 18 new files. The three further consumer files bring
  the explicit consumer inventory to 298. Two editable control files
  carry the handoff and README. No earlier scientific source is replaced.
- Require `C366-OPERATOR-RUNTIME-2` for this attempt. The previous runtime
  records are historical. The scientific workload uses no file inputs.
  The runtime check still needs its retained C350 evidence and current
  Windows environment.
- Entry `tools/invoke_active_v7.ps1` selects `tools/invoke_c366.ps1`.
  The exact expected HEAD is the control-only activation following a
  successful independent review of the prepared commit.

## Preflight revision C366-P2

The [P1 invocation](https://github.com/akakishi04/fold/commit/cdea317ddffe479aec53a218d5cc0b6d4db18548)
stopped before reserving an attempt. The console identified a single
changed PATH hash. The [runtime boundary](c366-runtime-boundary.md)
records the evidence and how it exactly reconstructs the new reference.
The trial must verify the whole current runtime at each required stage.
Qualification remains pending and scoped to this C366 attempt. Only the
reviewed P2 profile can run. The prior 150 test IDs retain their order,
with four new tests of runtime reconstruction, mutations and stale
readiness. The scientific preregistration, implementation, seeds, limits,
timing and selection rules are unchanged.

## Historical preflight revision C366-P1

The original [R0 registration](https://github.com/akakishi04/fold/blob/5e81b2d45f36095433f1120fd7cf5302aca0baad/docs/c366-execution-registration.json)
stopped before reservation. P1 keeps the C366-R0 science, seed population,
comparison, runtime reference, qualification scope and source allowlist.
It adds a pre-reservation comparison, five preflight tests after the original
145 ordered tests, and a fresh review. The [runtime boundary](c366-runtime-boundary.md)
describes session handling, the diagnostic fields and stop conditions.
An unresolved mismatch cannot initiate a test worker or scientific run.

## Current module selection

Load every case of the following modules in order with the `tests_lm.`
prefix. Exact ordered IDs are in the machine registration. Require the
same start and success lists, zero skips and zero unexpected outcomes.
The first seven modules cover transport, the inherited verification
boundary and the two C364 graph/data dependencies. The last three exercise
the new numerical operators, the comparison with saved reconstruction
and the execution path. This selection has no exclusions.

| Module | Test IDs |
| --- | ---: |
| test_c364_subprocess_transport_r3 | 2 |
| test_verification_boundary | 32 |
| test_verification_baseline | 26 |
| test_verification_publication | 17 |
| test_verification_transition | 5 |
| test_v05_c364_factor_graph | 12 |
| test_v05_c364_operator_data | 11 |
| test_v05_c366_positive_transfer | 12 |
| test_v05_c366_structured_operator_science | 13 |
| test_v05_c366_execution | 24 |
| **Total** | **154** |

## Completion and review

A single invocation runs the actual PowerShell probe, all current modules,
a fresh readiness check, the registered numerical comparison and its fresh
saved verifier. It then closes the native evidence and publishes the
execution log. Keep the six scientific files on the native machine.
Compare 51,840 timed task records with 17,280 primary task replays and
two saved repeats per primary. Each process separately makes 8,448
conditional exact calls for local error scoring.

After publication, validate the execution HEAD, run identity, source pins,
runtime, proof closures and summary agreement. Recompute all cell gates
and the three seed costs for both candidates before accepting a verdict.
An execution error leaves the attempt intact for same-experiment diagnosis.
A transport-only fault calls for recovering that log. No second measurement
or automatic retry is authorized.
