# C357-R0 execution registration

**V5-F-COMMAND-COVERAGE** · **C357-v5f-command-coverage**.
The [scientific contract](c357-command-coverage-preregistration.md) fixes
the three arms and all decisions. Execution authority resides in the
[current handoff](experiment-ledger-and-handoff.md).

## Seals and prior evidence

| Binding | Value |
| --- | --- |
| Science manifest SHA256 | `a190f930a5ff76f80f29abbde928879191802d9d7bbfd36415a963c2ab909018` |
| Cases SHA256 | `952926831c89ae0f406ea51ac4c88b05015edfde3397cf39ced41c1c48161e78` |
| Registration SHA256 | `cd89937bb919c2e1b57772ed568ce443e9445687bd768ddb2f418cd43cff8bb0` |
| Ordered current test IDs SHA256 | `82df7cb01398331f792b0e5abb7c8fc2364f70847066f87d60584b1d19d697cd` |
| C356 native invocation | `ac08757b5f4c496c0757966060d663b7edc3e2c8` |
| C356 publication | `55fd7e0958ebf0e1549af1e7206009e44efe4f94` |
| C356 acceptance and feature parent | `a621c9c8588b2814ebe3c1577542b52d16704636` |
| C356 summary SHA256 | `73d8a8f601888c5caf5448e0718eaea5e0b4e6dcc5c55abffea7074573355502` |
| C356 envelope SHA256 | `d34a91e994401b7ee2ec84af30d42ff88ed561b3645e720f0aeeec08e23300ec` |
| Q1 certificate SHA256 | `c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5` |

The [runner](../tools/c357_execution.py) binds the accepted C356 negative
using its tracked publication blobs, ancestry and terminal records. It
loads no scientific checkpoint. Retain the existing qualified Windows
checkout, its `.venv-py31315` environment and the full Q1 folder containing
`runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json`.
Verify the current runtime, source closure and protected identities.
Reuse the 7010 historical and 80 shared checks as evidence. Do not rerun
historical scientific cohorts or qualification.

## Current source and software checks

The 2533-path feature tree covers 2188 frozen paths (2114 Q1 and 74 additions),
342 mutable controls and three original consumer files. The 77 consumer
pins include the C356 decision and all thirteen C357 additions. Protect all
execution tree blobs including direct and lazy repository dependencies.
Activation follows independent review of a committed preparation and changes
only README, readiness and the handoff.

| Module in actual worker order | Tests |
| --- | ---: |
| `tests_lm.test_v05_c354_memory_command_selector` | 30 |
| `tests_lm.test_v05_c355_factored_command_selector` | 37 |
| `tests_lm.test_v05_c355_command_data` | 20 |
| `tests_lm.test_v05_c355_command_evidence` | 29 |
| `tests_lm.test_v05_c355_factored_commands_science` | 18 |
| `tests_lm.test_v05_c356_frame_transfer_selector` | 15 |
| `tests_lm.test_v05_c356_command_data` | 14 |
| `tests_lm.test_v05_c356_command_evidence` | 33 |
| `tests_lm.test_v05_c356_command_frame_transfer_science` | 19 |
| `tests_lm.test_v05_c357_coverage_selector` | 17 |
| `tests_lm.test_v05_c357_command_data` | 17 |
| `tests_lm.test_v05_c357_command_evidence` | 37 |
| `tests_lm.test_v05_c357_command_coverage_science` | 21 |
| `tests_lm.test_v05_c357_execution` | 48 |
| **Total** | **355** |

Fourteen current workers must pass every planned ID in order, without
exclusions or skips. Then one science worker and one separate saved-evidence
verifier complete the sixteen supervised processes. Time limits per worker
are 1800 seconds for tests and 7200 seconds for science or verification.
Record module proofs, log hashes, exit status and protected context.

## Before and after execution

Run under PowerShell 7.3 or later on `feat/sft-target-loss`. Parse the
[dispatcher](../tools/invoke_active_v2.ps1) and supply the exact activated
feature commit as `-ExpectedHead`. It resolves and parses the
[C357 launcher](../tools/invoke_c357.ps1). Verify branch, tracked tree,
HEAD, unique active state, source review, Q1, native identity, source and
parent before formal execution. A skipped preflight attempts no science
or publication. Keep the exclusive attempt marker in `runs/c357-attempts/`
and the unique `runs/c357-command-coverage-<id>/` directory. Never repeat a
claimed invocation or discard a partial attempt.

The `paired-new-command-coverage-selectors-only-v1` policy checks the three groups of 15 selector
instances, enforces ownership of the 15 training instances and verifies
6000 actual updates. Each selector trains on its ordered 128-row batch.
No old parameters, memory sessions or downstream operations are used.
Retain six canonical scientific files locally under the run's science directory.

- `command-plan.json`
- `command-dataset.json`
- `selector-training.json`
- `selector-models.json`
- `command-evaluations.json`
- `validation-summary.json`

The science worker checks direct and strict JSON replay. The separate
verifier reads saved evidence, checks the ordered duplicate occurrences,
recomputes the decisions and validates the candidate without model inference.
Final uncached rereads precede publication of the decision. A valid scientific
FAIL is evidence. Treat a broken proof as a same-C execution issue.

After formal execution begins, the launcher attempts publication of only
`docs/experiment-run-logs/c357/latest.log` and `latest.json` on the feature
branch. Recover any transport failure from retained evidence. Independently
verify the resulting publication before acceptance or further experiments.
