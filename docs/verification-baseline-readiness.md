# C350 verification baseline readiness

Status: READY / NOT YET QUALIFIED.
Date: 2026-12-09 Japan time.

post_authoring_review = PASS
reviewed_source_head = 1eb7d84f5f0174d318b1c0107aa6d36bdb20043c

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

The earlier runtime-directory correction rejects selected runtime symlink/junction directories
before directory traversal can silently omit their contents. Its focused author
checks reran the changed boundary module only, with zero failures, errors or
skips. That source's loader inventory was **71 contracts**: 27 boundary + 22
execution + 17 publication + 5 transition. The ordered test-ID SHA256 is
`13876e1c574aef0688cd6092980f9d7cbe82883df48f233d43b1941ad224ae56`.
Before publication, the evidence was the full 70-test run at `047d4f4` plus the
focused final-source 27-test checks and independent one-test probe. A full
71-test selection was subsequently executed against the published source during
the independent remote review recorded below. These are author-environment
checks; native qualification will execute its current plan separately from the
historical 7010-test plan.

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

## Publication identity

The user explicitly authorized another publication attempt on 2026-12-09.
The terminal Git push failed during credential acquisition and changed neither
branch. The connected GitHub app successfully published the approved 21-file
payload to both existing branches, with expected-parent checks and no force.

| Snapshot | Local preparation commit | Published commit | Exact tree |
| --- | --- | --- | --- |
| Feature source | `392c89a11a762be90ec9d0d27a79800014392dab` | `c8bb9cf7bd1edbe3c867c7f680cd8d675bffac90` | `7d2069eaa1e5907370dc78dfdc798e4cbfe78823` |
| Main integration | `efef35e86c8513e28fe02f052ae002c3a24f73ed` | `526bb8fa9c2ab8ec7235a08565b957fbd03d8858` | `c17464f27a5b6dfa9b1e3480b5096d9da4322ede` |

The connector assigned new commit identities; the Git trees exactly match their
local prepared counterparts. Main retains its seven pre-existing additional
files. Earlier local-review target commits above remain local evidence identities
and must not replace the published review target or the final invocation HEAD.

## Initial independent post-authoring remote review

Review target: `c8bb9cf7bd1edbe3c867c7f680cd8d675bffac90`.
Tree: `7d2069eaa1e5907370dc78dfdc798e4cbfe78823`.
The source was cloned afresh over the network after publication. All 21 changed
files, 365162 bytes, exactly match the prepared payload. The two PowerShell
sources were also independently fetched through the GitHub connector at the
immutable published commit and compared byte-for-byte with the clone.

| Review component | Result and evidence boundary |
| --- | --- |
| Verification boundary and runner | PASS; all 71 current contracts started and succeeded once in exact planned order; 43.540093 seconds in the Linux author runtime; failures/errors/skips/expected failures/unexpected successes all zero |
| Historical inventory | 7010 tests / 251 modules and accepted ordered-ID digest confirmed by loader enumeration; historical test bodies not run during author review |
| Source/import audit | 2114 frozen files + 330 mutable controls + 3 unqualified C352 files checked; fixed five helper blobs verified; zero unbound globals in the two verification modules and four current test modules |
| Operational launcher and publisher | PASS; actual PowerShell 7.5.4 AST parse returned zero errors; preflight, attempt retention, terminal declarations, encoding, destination and publication scope reviewed |
| Prepared C352 software | PASS within prepared scope; own 30 software tests passed in 1.640 seconds, exact 975-entry scientific pin map checked, compilation and pyflakes passed; native activation remains pending |

Initial published-source ordered-ID SHA256:
`13876e1c574aef0688cd6092980f9d7cbe82883df48f233d43b1941ad224ae56`.

| Remote-review receipt | SHA256 |
| --- | --- |
| Root publication byte audit | `c55b78719e9165254c9ccf56dd33b156ea68d46e98578172dcd8ac7b2dfd95fb` |
| Independent verification review | `bf7857dc867b6cdc12aea231405d29286703672b3177f3362c84ab3601dd42e3` |
| Full current-71 execution result | `7090c073aca3a18f370b047908b2f15476af36a17e73628aa0f6a3f80f07df34` |
| Full current-71 console log | `f50d8d6214ae9dd48d3ec205c0601348d598e062bc2fa488b15e9a8ee6f8610e` |
| Independent launcher/publication review | `cb748b4423042e9b355dde044fcd2a1626f0901fbf02d7a4fbcfba809d4de7e0` |
| Independent prepared-C352 review | `e744ab6c7283d15f90e36effda8c7fd83645197aadd0a175388a779a0d841b1d` |

The C352 review separates its 975-entry inherited scientific pin map from
incidental historical imports. A focused software call trace found no deciding
C193 phase-0 or old necessity-model execution. C352's future executor must still
enforce the broader tracked-source/import protection required by its prepared
design. Q1 excludes C352 science and its contract tests; this is not C352 native
qualification or automatic permission to activate it.

No native Windows qualification, retained-parent replay, C350 cohort training,
C351 diagnostic or C352 native experiment was performed by these reviews.
Those reviews found no blocker to releasing the initial operational launcher.
The subsequent preflight report below exposed missing integration coverage.

## Operational preflight recovery R1

The user invoked the initial READY head
`da5eced5c77cff8ca24c056fe85e7577157de189` from `M:\asobiba\fold`.
Preflight stopped in `verification_boundary.source_snapshot` with
`loaded repository module outside tracked source protection: M:\asobiba\fold\_ops.py`.
The launcher reported `QUALIFICATION_PREFLIGHT_FAILED`,
`qualification_executed = False`, and
`qualification_log_publish_attempted = False`.

This is an operational preflight failure, before `claim_attempt`, not a scientific
invalid result or an executed qualification. The reserve call did not create an
attempt marker, qualification folder or formal log. No cleanup or historical
science rerun is needed. The accepted C350 evidence and Q1's unqualified state
are preserved.

The defect was independently reproduced with Linux Torch 2.10.0+cpu. Torch's
virtual `torch.ops` and `torch.classes` namespaces inherit display labels
`_ops.py` and `_classes.py` from their classes; neither has its own file origin.
The old module audit queried inherited/dynamic attributes and resolved those
labels against the working directory, inventing repository-local source paths.
The actual `torch._ops` and `torch._classes` implementation files remain covered
by the runtime inventory.

The correction shares explicit module file-origin extraction between the source
snapshot and the unqualified-consumer import audit. It checks the module's own
metadata and each file-located import specification without invoking dynamic
module attributes. Both locations remain checked when they disagree. Actual
relative, ignored, missing and untracked repository origins remain subject to
the source boundary; no Torch-name or filename exception was added.

Earlier fixture tests snapshotted temporary roots while retaining the working
directory of the real repository, and the independent root snapshot ran before
Torch was imported. The new regression coverage imports actual Torch and makes
the fixture repository the working directory before snapshotting it. Companion
tests cover real ignored imports, spec-only and conflicting origins, dynamic
namespace labels, unqualified C352 imports, and reserve failure before claim.

The corrected six-file source was published through the connected GitHub app at
`1eb7d84f5f0174d318b1c0107aa6d36bdb20043c`, tree
`5737a1f2c43876b09a72547d5e5800c241af1d91`, with parent
`da5eced5c77cff8ca24c056fe85e7577157de189`. Main integration was
`7cf14c6089a80150c794fe23a613cddd92e279ad`, tree
`d78c521b6ccf46928b8051a0735bfbbb79e13117`. Both updates used expected-parent
checks without force. All feature files match main, and main's seven pre-existing
additional files are preserved.

Local author verification at `56de9816d6eae8abc6123f1ec4cd2137c6c28867` used
exactly the same Git tree. The changed boundary and runner modules passed all
58 tests with CP932 standard streams in 33.493 seconds. A real Torch import
followed by a source snapshot with cwd at the repository root passed; all four
changed Python files passed pyflakes.

A fresh network clone of the published source then received an independent
review by a reviewer who authored neither the correction nor its tests. All
**80 current contracts** passed: 32 boundary + 26 execution + 17 publication +
5 transition. Ordered started IDs and successful IDs exactly match the actual
loader plan, with zero failures, errors, skips, expected failures or unexpected
successes. The ordered-ID SHA256 is
`3dbb9b4bbfdefb4ebea779e7a97bee43ac3e76c5a79f25bb768895ac1583f86a`.
The execution loop took 18.506575 seconds, excluding separately completed
historical loader enumeration; this is not comparable to earlier differently
scoped author times and is not a native speedup measurement.

The independent review also passed the actual Torch/cwd=root source snapshot
and unqualified-import audit, covering 2114 frozen + 330 controls + 3 unqualified
files. UTF-8/AST/import/free-name and pyflakes checks found zero unbound globals.
All 2441 unchanged parent paths, all 1180 historical Python/PowerShell files and
the five fixed helper blobs retain their identities. Historical 7010/251 was
enumerated only; its test bodies were not run by these author reviews.

A secondary reviewer independently fetched the boundary and launcher through
the GitHub connector and confirmed byte equality with the fresh clone. Actual
PowerShell 7.5.4 AST parsing found zero errors in launcher and publisher. The
unchanged preflight/reserve/claim/log-publication order and preserved formal
science state were checked separately. That reviewer authored four new tests
and does not claim independent review of those tests; the primary reviewer
owns their independent inspection and full current-contract execution.

| Recovery R1 evidence | SHA256 |
| --- | --- |
| Local changed-58 CP932 author receipt | `0fa8c760f89ac827d2fcecb38c8643d1a254c7a38dc4b71aba3ea7775d7eb6c8` |
| Local changed-58 CP932 console log | `f6d186a9721f3baa31e1f938bc7bc41a13ab38cb1f6f301c4714c7c5e2c154ff` |
| Published-byte and main-preservation audit | `d8a40f5569e81c4ef7b9a8d7e2d89c3b0daae8e64de3964c610807b53832447a` |
| Independent published-source review | `6f963dada559bf59ae4d9e79c10b1ff8014f4d84d354dbf891f839b52ecb82f3` |
| Full current-80 execution result | `974e50131a0afee0e1cc12a37f778b9c0af9053db929d36fdc00cb8efd2dd372` |
| Full current-80 console log | `dcc61891883e3ad11fa7cb7a12e45e292aa836d3cee1b7f8bbcbf2fd7c664149` |
| Independent launcher/publication review | `3a2d5cca17ff0cc5ab0f7107662a0d8b4db1387f86449e6125442a8d7d22e981` |

The R1 source review passed with no blocker. This READY publication changes only
the two mutable control documents; every noncontrol blob must remain identical
to the reviewed R1 source. Native qualification remains unexecuted/unaccepted.

## Authorized next operation and stop boundary

The operation is **C350-VERIFICATION-BASELINE-1 READY / NOT YET QUALIFIED**.
The final invocation HEAD is the published documentation-only descendant that
contains this READY state. It must preserve every noncontrol blob from the
reviewed source; the launcher checks that bridge before creating an attempt.
Use that exact final HEAD, not the source-review commit, as ExpectedHead.

Use the dedicated `tools/invoke_verification_baseline.ps1` entrypoint on
`feat/sft-target-loss` in the user's existing `M:\asobiba\fold` checkout.
The invocation block parses the launcher before running it. The operation
executes the historical 7010/251 software inventory once in the isolated C350
tree, verifies 518 direct inputs and the current runtime, and separately executes
the current contracts derived from their actual loaders. C350 scientific training is not repeated.

Preflight checks the registered Windows Python3.13.15 / Torch2.10.0+cu130 /
NumPy2.3.5 runtime, PowerShell Core >=7.3, exact HEAD/branch/clean tracked tree,
review bridge and original retained parent artifacts. Missing evidence is a stop;
no automatic download, regeneration or scientific rerun repairs it.

Executed failure/interruption retains the existing attempt and evidence. Do not
retry automatically. Log-only publication failure is recovered by publishing the
existing log commit, without repeating qualification. After a reported PASS,
review the published certificate before accepting the qualification.

C351 remains deferred unexecuted, C352 remains PREPARED / NOT ACTIVE, and Gate F
remains NOT PASSED. C352 requires separately reviewed activation after this
qualification has been accepted. Source review is not qualification acceptance.
