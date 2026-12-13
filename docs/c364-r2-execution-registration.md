# C364-R2 execution registration

2026-12-14 Japan time. Same-C transport recovery; scientific revision C364-R0.
Stage: **V5-B-NEXT-PRINCIPLE-CONSOLIDATION-PILOT**. Native R2 remains unexecuted.

## Exact registration

- JSON: `docs/c364-r2-execution-registration.json`
- Canonical SHA256: `0d336cc6c4b2057e8a203b33a06c5ec753420faa4958771fed704c6055dff31f`
- Source anchor: `259e69420da68dea0be24c04aa2ea10f2e0165fa`
- Branch: `feat/sft-target-loss`
- Current tests: **225**, **15 fresh module processes**, no exclusions/skips.
- Explicit post-Q1 additions: **250**; plus **3** exact current consumer pins.
- Preserved Q1 frozen paths: **2114**.
- Native interpreter: `.venv-py31315/Scripts/python.exe`, isolated and no bytecode.
- Required PowerShell: **7.6.11**; complete runtime SHA256
  `ce908901714ed8626a178eaf65f8b58b519ea29b2d54070671d126551cf01416`.

## Current module inventory

| Module | Tests |
| --- | ---: |
| `tests_lm.test_verification_boundary` | 32 |
| `tests_lm.test_verification_baseline` | 26 |
| `tests_lm.test_verification_publication` | 17 |
| `tests_lm.test_verification_transition` | 5 |
| `tests_lm.test_v05_c364_factor_graph` | 12 |
| `tests_lm.test_v05_c364_operator_data` | 11 |
| `tests_lm.test_v05_c364_local_operator_model` | 12 |
| `tests_lm.test_v05_c364_local_operator_science` | 9 |
| `tests_lm.test_v05_c364_local_operator_evidence` | 12 |
| `tests_lm.test_v05_c364_execution` | 18 |
| `tests_lm.test_c364_runtime_qualification` | 18 |
| `tests_lm.test_v05_c364_execution_r1` | 14 |
| `tests_lm.test_c364_subprocess_transport` | 13 |
| `tests_lm.test_c364_runtime_qualification_r2` | 11 |
| `tests_lm.test_v05_c364_execution_r2` | 15 |

The JSON lists all exact ordered loader IDs. The original 186 tests remain
selected. Three new modules target raw-byte transport, proof semantics and
probe-before-tests execution ordering. Tiny invented neural unit fixtures
remain distinguishable from the registered scientific workload.

## Scientific work and scope

The [original preregistration](c364-local-operator-preregistration.md) is
unchanged: 3 seeds, 2 learned arms, 4096 Adam updates per arm/seed, **24576
updates**, **41496 neural forwards**, 12 model owners and 6 optimizers.
TRAIN/DEV/TEST, self-fed composition, retention, all thresholds and the
1000000-task amortization horizon are fixed. No parent weights or external
dataset are consumed. Q2 overhead remains execution overhead, not algorithm
acquisition cost. Gate F and general self-improvement are not claimed here.

## One invocation and retained failure evidence

The reviewed `tools/invoke_active_v4.ps1` selects `tools/invoke_c364_r2.ps1`.
User invocation must start the installed PowerShell executable as a fresh
process, bind the reviewed activation HEAD and parse the dispatcher first.
R2 makes an exclusive reservation under `runs/c364-r2-attempts`; all output
stays under `runs/c364-r2-local-operator-consolidation-<UUID>`.

Order: complete pinned runtime/source; actual PowerShell interface/publisher/
launcher probe; all current test modules; fresh readiness verifier; unchanged
science; fresh saved-only verification; final parent rereads; log publication.
A valid scientific FAIL remains a scientific result; prerequisite or evidence
failure is INVALID. No retry/resume or new-C execution is automatic.

The [failure review and transport contract](experiment-ledger-addendum-c364-r2-recovery.md)
defines strict UTF-8 setup, raw-before-decode evidence, ten bound PowerShell
cases, limits, exit semantics and scoped outer-console restoration. All fresh
probe calls use private Windows consoles. The unchanged scientific publisher
is exercised against disposable local bare repositories before actual science.

Q1's 7010 historical tests remain historical. The same complete Q2 runtime is
checked under native leases; readiness is THIS_ATTEMPT and acceptance remains
PENDING_EXTERNAL_REVIEW. No native readiness/science is asserted by author
tests or post-authoring source review.

## Source preservation and independent review

All existing noncontrol source at the failure publication is preserved.
R0/R1 attempt directories and logs remain intact. Previous handoff archive:
71263 bytes, SHA256
`9ea9a30d82f0c43cca29e4e769c27aa157a0299f02f02852abf9f291fe151439`.
The authoritative handoff records exact independently reviewed remote HEAD/
tree and a control-only activation. Any implementation correction requires
reviewing the updated remote bytes before the user receives a command.
