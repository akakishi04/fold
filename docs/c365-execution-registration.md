# C365 execution registration

2026-12-14 Japan time. Scientific and execution revision **C365-R0**.
Stage **V5-B-NEXT-PRINCIPLE-CONSOLIDATION-DIAGNOSIS**. Prepared until independent exact-remote review and activation.

## Exact registered boundary

- JSON: `docs/c365-execution-registration.json`
- Canonical SHA256: `36b6a0b57f80379415b1ce599e3bfdf08e2db5e9b538274bd32d3e88d32ca469`
- Preservation anchor: `83f1d35e5933ef7df9872859cd8241a216f1c48b`
- Branch: `feat/sft-target-loss`
- Current tests: **147 in 10 fresh module processes**, no exclusions or skips.
- Post-Q1 source additions: **275**, plus **3** nonbaseline consumer pins.
- Preserved Q1 frozen paths: **2114**.
- Direct parent input closure: **8 files / 22945606 bytes**.
- Native interpreter: `.venv-py31315/Scripts/python.exe`, isolated/no bytecode.
- Required PowerShell: **7.6.11**; complete runtime SHA256
  `ce908901714ed8626a178eaf65f8b58b519ea29b2d54070671d126551cf01416`.
- Worker timeout: **1800 seconds**; complete diagnostic artifact cap: **256 MiB**.

## Current test selection

| Module | Tests |
| --- | ---: |
| `tests_lm.test_c364_subprocess_transport_r3` | 2 |
| `tests_lm.test_verification_boundary` | 32 |
| `tests_lm.test_verification_baseline` | 26 |
| `tests_lm.test_verification_publication` | 17 |
| `tests_lm.test_verification_transition` | 5 |
| `tests_lm.test_v05_c364_factor_graph` | 12 |
| `tests_lm.test_v05_c364_operator_data` | 11 |
| `tests_lm.test_v05_c364_local_operator_evidence` | 12 |
| `tests_lm.test_v05_c365_operator_error_diagnostic` | 16 |
| `tests_lm.test_v05_c365_execution` | 14 |

These are actual loader IDs, all listed in the JSON. The 117 unchanged selected
shared/numerical/evidence/transport checks plus 16 diagnostic and 14 execution
checks are rerun currently. The whole prior C364 suite is historical, not
credited as rerun. The old defective R2 methods are not selected modules here;
there is no excluded method within any selected current module. R3's corrected
two-case module is executed in full.

## Scientific work and interpretation

The immutable C364 parent is execution
`ce5806396a09f24c5058df5ecd0adf84d56d6c11`, publication
`4e45e5a4ce496c696f4af3fa9b6af8d5762c20db`.
The [scientific registration](c365-error-diagnostic-preregistration.md) fixes
all 3840 FINAL trajectories, 8448 conditional exact-oracle calls, 61440 repair
queries and 3840 full-exact reference queries per analyzer. A separate process
independently reconstructs the diagnostic once more. Parent-integrity numerical
reconstruction is separately identified; these are not whole-invocation totals.
No scientific model/optimizer construction, neural call, backward/update or
checkpoint load occurs. Raw parent model records are integrity metadata only.

All 16 final-step local-component repair subsets and all original strata are
reported. Full local repair is a conditional-exact endpoint, not a quality
ceiling; local and inherited errors can cancel. COMPLETE means valid post-hoc
diagnosis on exposed parent data. It cannot improve C364's verdict, demonstrate
an implementable repaired model, new generalization or cost repayment.

## One native invocation

`tools/invoke_active_v6.ps1` resolves the sole ACTIVE C365 and invokes
`tools/invoke_c365.ps1`. Both are syntax-parsed before scientific execution.
The attempt is exclusive under `runs/c365-attempts`; old attempts remain intact.

Actual shell probe -> all current tests -> fresh C365 runtime readiness ->
complete saved-data diagnosis -> fresh saved-only verifier -> final read-lease
checks -> console publication. The new qualification
**C365-DIAGNOSTIC-RUNTIME-1 / THIS_ATTEMPT** compares all current runtime bytes;
it does not inherit C364-Q2 as a reusable qualification. Its external acceptance
remains pending during execution. See [runtime boundary](c365-runtime-boundary.md).

The unchanged UTF-8 transport and shared shell-interface probe are retained.
Actual new dispatcher/launcher and unchanged publisher are exercised in local
fixtures. Native failures preserve their complete attempt with no retry.
Missing input, stale source, runtime mismatch or incomplete evidence cannot
become a valid diagnostic. No result is claimed before native completion and
external data review.
