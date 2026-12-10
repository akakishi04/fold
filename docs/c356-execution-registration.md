# C356-R0 execution registration

**V5-F-COMMAND-FRAME-TRANSFER** · **C356-v5f-command-frame-transfer**.
The [preregistration](c356-command-frame-transfer-preregistration.md) fixes
the question, rows, objective, work and decision. The registration confers
no execution authority by itself. Only the unique reviewed C356 state in the
[handoff](experiment-ledger-and-handoff.md) permits an invocation.

## Immutable identities

| Binding | Value |
| --- | --- |
| Feature source before C356 | `a9225d8813e2a15b7b8c60412af4836111414651` |
| Science manifest SHA256 | `82031b82616b80572fa11a7834ac9f1b323daa8d2fbf1d337557fd172250ea1c` |
| Cases SHA256 | `c8da3fee0ab0c734cf5ce4b711cb05a44f6f2299517432bb421c6d9cf8a7d5cc` |
| Execution registration SHA256 | `62c896fc53cafedb5378991d9d1ab45048ba6f4f100420ebc337e9f8af48dfad` |
| Ordered current test IDs SHA256 | `02177fffaed5a9e310cb38c9ad5f5dc3504dc49e0834269663d891410cfbf258` |
| C355 invocation | `4732587f660c159b748e8a7d4e58447b8f882285` |
| C355 log publication | `dba2917677e4cc25f1e560da3f7dda37cbe1dc9f` |
| C355 acceptance | `25e71993f4bc6e00804bc7a9095f4109574123d1` |
| C355 summary SHA256 | `419360b99c51f5865a6eabf32dbdfbb84df24c15c0a08525c5815a3e038e2d3b` |
| C355 envelope SHA256 | `ac1e83a4d0ebf25e15bbce5980b2abf4f1e1e29e4dbf353e91298b2d134e3e3b` |
| Q1 local certificate SHA256 | `c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5` |

The [runner](../tools/c356_execution.py) binds the published C355 log and
metadata blobs, their ancestry and the accepted valid negative. C355 scores
motivate the hypothesis. No scientific weight files are inputs. Retain the
qualified Windows environment, the complete Q1 directory and in particular
`runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json`.
Recheck Q1 runtime, source and protected artifacts. Reuse accepted evidence
for 7010 historical and 80 shared checks. No qualification or historical
science is rerun. Current tests below run afresh.

## Source and tests

The 2517-path feature inventory comprises 2174 frozen paths (2114 from Q1
and 60 additions), 340 mutable controls and three original consumer paths.
All 63 consumer paths are pinned. Additions include the C355 acceptance,
the three explicit confirmation paths and the thirteen new C356 files.
The entire execution tree remains protected, including inherited and lazily
imported local dependencies. Confirmation software is outside the scientific
call path. The reviewed-source bridge only permits control changes.

| Current unittest module under `tests_lm` in worker order | Tests |
| --- | ---: |
| `test_v05_c354_memory_command_selector` | 30 |
| `test_v05_c355_factored_command_selector` | 37 |
| `test_v05_c355_command_data` | 20 |
| `test_v05_c355_command_evidence` | 29 |
| `test_v05_c355_factored_commands_science` | 18 |
| `test_v05_c356_frame_transfer_selector` | 15 |
| `test_v05_c356_command_data` | 14 |
| `test_v05_c356_command_evidence` | 33 |
| `test_v05_c356_command_frame_transfer_science` | 19 |
| `test_v05_c356_execution` | 45 |
| **Total** | **260** |

Require the actual loader sequence, all identities, successful terminal
receipts and matching logs. No exclusions or skips. Ten supervised module
workers precede one science worker and one independent saved-evidence
verifier. Timeouts are 1800 seconds per module and 3600 per science or
verification phase. Preserve child exit proofs and context bindings.

## Run and recovery

Use PowerShell 7 on `feat/sft-target-loss`. Parse
[the dispatcher](../tools/invoke_active_v2.ps1) first and pass the exact
activated feature SHA as `-ExpectedHead`. The dispatcher resolves and parses
[the C356 launcher](../tools/invoke_c356.ps1). Branch, expected HEAD,
tracked state, active review, source, parent evidence, Q1, runtime and fresh
attempt guards precede formal execution. A skipped preflight launches no
science and attempts no log publication. Retain a claimed attempt under
`runs/c356-attempts/` and its unique `runs/c356-command-frame-transfer-<id>/`
directory. Do not delete a marker or repeat a claimed run.

Training policy `paired-new-command-frame-transfer-selectors-only-v1` restricts
Adam to ten fresh paired selectors. Keep all six scientific JSON files
locally, including the plan, dataset, training receipts, selector states,
evaluations and validation summary. Reconstruct decisions from logits,
compare final and reloaded results, check all work and reconstruct gates.
The independent verifier checks the saved candidate without neural execution
before the final summary and envelope. No parent model, session or memory
dispatcher is involved.

An execution-valid comparative FAIL is a scientific result. Incomplete
evidence or broken protection requires same-C investigation. After entering
formal execution the launcher attempts to publish only the text log and
metadata under `docs/experiment-run-logs/c356/`. Keep all other outputs local.
A transport failure calls for recovery of the existing evidence. Independently
verify the remote publication before accepting any result or opening a new C.
