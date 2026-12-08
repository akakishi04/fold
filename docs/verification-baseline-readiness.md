# C350 verification baseline readiness

Status: PREPARED / NOT YET QUALIFIED.
Date: 2026-12-09 Japan time.

post_authoring_review = PENDING
reviewed_source_head = PENDING

The user authorized the C350 strategy transition after confirming C351 was not
executed. The implementation, scientific pilot design and local software checks
are prepared. During this transition, no native qualification, new C350 cohort
training, C351 diagnostic or C352 native experiment has been run.

## Local source review and verification

These are **LOCAL AUTHOR / SOURCE REVIEW** results, not remote post-authoring
review or native qualification. The native runtime remains Windows Python
3.13.15 / Torch 2.10.0+cu130 / NumPy 2.3.5, CPU float64 / two threads. Author
checks used Linux Python 3.12.16 / Torch 2.10.0+cpu / NumPy 2.3.5 and actual
PowerShell 7.5.4, including forced CP932 standard streams.

| Prepared component | Locally committed review target | Verification |
| --- | --- | --- |
| Research decision, protocol and C351 deferral | `fc0d901` | Exact original C351 handoff archive; unchanged seven original OWN files and historical launchers; 11 historical handoff-consumer checks passed |
| C352 frozen connection pilot, including saved-provenance correction | `81ee5a9a58d69a286db131845d48dd4c751b00b9` | 30 normal + 30 CP932 tests passed; independent saved-record mutants rejected; 975 protected source files match |
| Verification boundary, initial native operation and dedicated publisher | `047d4f4638cdfc13f7ac6e8ef411b908f81ff8c7` | 70 current contracts passed in normal and CP932 modes; independent source review and publisher defect rechecks passed |
| Linked runtime-directory correction | `9f4def84e88d154b1d41ae62dcc5000fe154e228` | Changed boundary module: 27 normal + 27 CP932 tests passed; independent committed-source review and one focused skipped-link test passed |

The initial current contract inventory is 26 boundary + 22 execution + 17
publication + 5 transition tests, all derived from the real loaders. Root checks
at `047d4f4` took 40.245 s normally and 39.928 s with CP932; both had zero failures,
errors or skips. These author times are not native qualification times or a
measured acceleration of the old C350 workflow.

The final source correction rejects selected runtime symlink/junction directories
before directory traversal can silently omit their contents. Its focused author
checks reran the changed boundary module only, with zero failures, errors or
skips. The actual final loader inventory is **71 contracts**: 27 boundary + 22
execution + 17 publication + 5 transition. The ordered test-ID SHA256 is
`13876e1c574aef0688cd6092980f9d7cbe82883df48f233d43b1941ad224ae56`.
The evidence is the full 70-test run at `047d4f4` plus the focused final-source
27-test checks and independent one-test probe; a full final 71-test run has
**not** been performed. The native qualification will enumerate and execute its
current plan separately from the historical 7010-test plan.

The C352 reviewer independently checked actual adopted Writer classes, saved
records/provenance/lifecycle, numeric reconstruction, no model calls during saved
verification, and preservation of legitimate scientific negatives. The publisher
review found and verified repairs for ignored malformed terminal declarations,
destination links and unchecked effective push URLs. Production publishing has no
fixture transport bypass; its tests use disposable local Git repositories.

Local review receipts are content-addressed here so the evidence is attributable
even though intermediate author receipts are not experimental artifacts:

| Receipt | SHA256 |
| --- | --- |
| Root current-70 author checks | `547d386fe31e58455c19d3a2e42c7c230ef58ea58ba6fffc29e8d63771bb8df2` |
| Verification author checks | `47c3d60298db8f756bca2dfc84bac87576632c7f076c73b27c55de66f25fda93` |
| Independent verification source review | `53795b9669148f56d5a06608f29df73c6287c7d08ae2e5fefa5378ab1d259d20` |
| Independent corrected C352 review | `f081fea95ac2cdf0e96170c76327b6b8de0ff0f0b22aaf027f155936ec71a3ad` |
| Independent corrected publisher review | `29aa6009308da12685bc18e33cc6adc1b969116a76b60672e0d110f72a4c11e5` |
| Runtime-directory delta author checks | `59f8e4b04c74ebe0ebba9e67a30ccf0b6407d31ad4f125c8285547c7750ade6e` |
| Independent committed runtime-directory delta review | `10ce3ba22fea73004bbdca7cd95d7261777ea132661c8a67f8821ef023dd309e` |

No full 7010-test native qualification is claimed. Loader enumeration confirms
the historical 7010/251 identity without executing those test bodies. Accepted
C350 source/result identities and C351's original registration remain unchanged.

## Publication and next operational step

Automatic approval review rejected the attempted feature-branch push because
explicit authorization to publish this new payload to the GitHub destination had
not been established. No alternate publication route was attempted. Local
source preparation is complete. The completed payload is intended for the
existing `feat/sft-target-loss` and `main` branches in `akakishi04/fold`; GitHub
publication awaits the user's explicit approval. Local main integration and
remote publication are separate operations.

Before an execution command is issued, commit and publish the complete source,
fetch the remote bytes, complete independent source/contract review, and verify
that the final documentation-only readiness tree preserves the reviewed code.
The native qualification uses the dedicated operational launcher, not the active
C-series dispatcher. It executes the historical 7010/251 software inventory once
in the isolated C350 tree, verifies the 518 direct inputs and current runtime,
and separately runs the current contracts. C350 scientific training is not
repeated. C352 still needs its separately reviewed activation after qualification.

The authoritative state remains PREPARED / NOT YET QUALIFIED, with remote review
PENDING. No native execution command is released by this document. Current state:
docs/experiment-ledger-and-handoff.md.
