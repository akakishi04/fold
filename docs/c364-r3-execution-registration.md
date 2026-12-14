# C364-R3 execution registration

2026-12-14 Japan time. Same-C Windows fixture recovery; scientific revision
C364-R0. Stage: V5-B-NEXT-PRINCIPLE-CONSOLIDATION-PILOT.

## Exact boundary

- JSON: `docs/c364-r3-execution-registration.json`
- Canonical SHA256: `f3ebf43b89d1c99e81227dce908728a31676226252557709f2419a4d43789874`
- Source anchor: `2b2d335761d9d6f8f24f3abc9819cf88b82937f4`
- Branch: `feat/sft-target-loss`
- Selected tests: **233** in **17 fresh module processes**, no runtime skips.
- Explicit predecessor replacements: **2**, listed below and in the JSON.
- Explicit post-Q1 additions: **260**; plus **3** current consumer pins.
- Preserved Q1 frozen paths: **2114**.
- Native interpreter: `.venv-py31315/Scripts/python.exe`, isolated/no bytecode.
- Required PowerShell: **7.6.11** and the complete unchanged runtime SHA256
  `ce908901714ed8626a178eaf65f8b58b519ea29b2d54070671d126551cf01416`.

## Exact two test replacements

Excluded predecessor IDs:

```text
tests_lm.test_c364_subprocess_transport.TestSubprocessTransport.test_actual_publisher_refusals_and_local_roundtrip
tests_lm.test_c364_subprocess_transport.TestSubprocessTransport.test_empty_native_argument_and_child_environment_do_not_mutate_parent
```

Replacement IDs:

```text
tests_lm.test_c364_subprocess_transport_r3.TestSubprocessTransportR3.test_actual_publisher_refusals_and_local_roundtrip
tests_lm.test_c364_subprocess_transport_r3.TestSubprocessTransportR3.test_empty_native_argument_and_child_environment_do_not_mutate_parent
```

The mappings are one-to-one in this order. Reasons are respectively
`WINDOWS_LOCAL_REMOTE_PATH_SEPARATOR` and `NATIVE_STDERR_NEWLINE`. Failed R2
evidence is preserved; these predecessors are not reexecuted or credited as
PASS. Their complete bodies stay frozen. All other prior IDs are selected.
The new loader validates exact exclusions, predecessor presence, complete
remaining order, replacement inclusion, and actual start/success accounting.

## Ordered current inventory

| Module | Selected tests |
| --- | ---: |
| `tests_lm.test_c364_subprocess_transport_r3` | 2 |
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
| `tests_lm.test_c364_subprocess_transport` | 11 |
| `tests_lm.test_c364_runtime_qualification_r2` | 11 |
| `tests_lm.test_v05_c364_execution_r2` | 15 |
| `tests_lm.test_v05_c364_execution_r3` | 8 |

The JSON includes every ordered selected ID. This is 223 unchanged R2 cases,
two replacements and eight R3 execution checks. The two replacements run
immediately after the actual PowerShell worker to check this failure early.

## Same native invocation through science

`tools/invoke_active_v5.ps1` selects `tools/invoke_c364_r3.ps1`. Start the
installed PowerShell executable as a fresh process, parse the dispatcher and
bind the independently reviewed activation HEAD. Reservation is exclusive in
`runs/c364-r3-attempts`; prior attempt directories remain untouched.

Order: full source/runtime under native leases; actual PowerShell probe;
two portability replacements; all remaining current modules; fresh Q2
readiness verifier; unchanged learning/evaluation; fresh saved-only verifier;
final rereads and evidence publication. All 233 selected tests must start and
succeed without skips. Valid scientific FAIL remains a result; prerequisite
or evidence failure is INVALID. No automatic retry/resume or next-C execution.

The [original preregistration](c364-local-operator-preregistration.md) remains
fixed: three seeds, two learned arms,4096 Adam updates per seed/arm,24576
updates and41496 neural forwards,12 model owners and6 optimizers. No change
to populations, split boundaries, self-fed composition, retention, gates or
1000000-task amortization horizon. No parent weights/external dataset consumed.

The [R2 failure review](experiment-ledger-addendum-c364-r3-recovery.md) defines
the exact fixture corrections. R2 lossless transport, PowerShell UTF-8 setup,
raw retention,10-case probe and complete runtime identity are retained. Q1's
7010 checks remain historical. Q2 is THIS_ATTEMPT and externally pending;
author fixtures and source review do not grant native qualification.

## Preservation and review

All old noncontrol source at the anchor is immutable. Previous handoff archive:
72485 bytes, SHA256
`40f857852d90afbb126d7e8ce24595a9b14e154398f65acea65bf4cffb78f560`.
The authoritative handoff records exact independently reviewed remote HEAD/
tree and control-only activation. Native R3 is unexecuted until the user
runs that reviewed entry; logs are reviewed after completion before next work.
