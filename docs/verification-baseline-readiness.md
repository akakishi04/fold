# C350 verification baseline readiness

Status: QUALIFIED / ACCEPTED (C350-VERIFICATION-BASELINE-1).
Date: 2026-12-09 Japan time.

post_authoring_review = PASS
reviewed_source_head = 1eb7d84f5f0174d318b1c0107aa6d36bdb20043c

The user authorized the C350 strategy transition after confirming C351 was not
executed. The implementation, scientific pilot design and local software checks
were prepared before the native operation. The first native qualification is now
accepted below. No new C350 cohort training, C351 diagnostic or C352 native
experiment has been run.

## Accepted native qualification — 2026-12-09

**C350-VERIFICATION-BASELINE-1 QUALIFIED / ACCEPTED.** This is a reusable software
and evidence qualification, not a new scientific capability result. C350 remains
ACCEPTED VALID NEGATIVE and C351 remains DEFERRED UNEXECUTED / NOT JUDGED. At this
qualification acceptance C352 was PREPARED / NOT ACTIVE; its subsequent reviewed
activation is recorded in the current-operation section below. Gate F remains
NOT PASSED.

| Identity | Value |
| --- | --- |
| Native invocation HEAD | `ddf81e1d1df34ab71fda7be17e700a4275839ad0` |
| Independently reviewed source | `1eb7d84f5f0174d318b1c0107aa6d36bdb20043c` |
| Log publication / sole parent | `8c1eddf87835877e32febc18376dd4d6f823fea3` / invocation HEAD |
| Qualified certificate SHA256 | `c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5` |
| Qualified certificate canonical bytes | 4509070 |
| Candidate SHA256 | `6f9b86e9b24a2857aa478597c9d90d8656408f4cac0fbdaedf90b21a3e43e856` |
| Local retained certificate | `runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json` |

The immutable publication adds only `docs/verification-run-logs/c350-baseline/latest.log`
and `latest.json`. Its metadata retains `NOT_YET_REVIEWED` as the publication-time
state; this acceptance does not rewrite that original evidence. The full exact
certificate record is in the published log and its canonical bytes reconstruct
the pinned certificate hash. The local file is retained for later consumers.

The Git LF log is 4867817 bytes / SHA256
`67b8ed891fcc2f3f705020a0a97fee9497e9dc5f85ee7d4950a3ecf8b8e0aebf`.
The reconstructed original CRLF log is 4870762 bytes / SHA256
`ad556149a3a092f53887b5082596ebd15a34fc4540627c8071563c98a6de8830`.
Both match the published metadata.

| Newly executed native scope | Tests | Modules | Result |
| --- | ---: | ---: | --- |
| Exact historical C350 source | 7010 | 251 | PASS |
| Current verification contracts | 80 | 4 | PASS |
| Separate timeout cleanup probes | 6 | 2 repeated probe families | PASS; six cleanup barriers |

For all 255 software modules, planned, started and successful test IDs match in
order, with zero failures, errors, skips, expected failures or unexpected
successes. All 255 module receipts and all 255 raw module logs were independently
reconstructed to their exact recorded SHA256. Two historical module logs contain
Git stderr LF warnings among CRLF Python lines; their mixed line endings were
reconstructed exactly. All 261 supervised process exits are accounted for and 0.
The historical ordered-ID digest remains
`c3610cee07be9d4a7d654b29a0b5e5cef6e812f547f37d203ad3e0046eebc6b6`;
the current digest is
`3dbb9b4bbfdefb4ebea779e7a97bee43ac3e76c5a79f25bb768895ac1583f86a`.

All 4865 source descriptors match their immutable Git trees, blobs and the
permitted LF/CRLF SHA256/size representation: historical2418 plus current
2114 frozen /330 controls /3 unqualified C352 files. The reviewed-source bridge
passes. The direct input closure contains518 files /691450657 bytes, including
the accepted507-file validation closure, original primary/envelope, six immediate
science outputs and three canonical data files.

The native runtime is Windows11 /Python3.13.15 /Torch2.10.0+cu130 /NumPy2.3.5,
with registered CPU/explicit float64/intra-op threads2, PowerShell7.6.10 and
Git2.44.0.windows.1. Actual default dtype=float32 and inter-op threads24 are
separately recorded; not every historical operation is claimed to use float64
or every kind of thread pool to have size2. The runtime inventory binds18920
files /3622473468 bytes, including the actual Torch `_ops.py`/`_classes.py` files.

All four native lock probes pass. Final uncached rereads cover518/518 history,
518/518 verify-history,24818/24818 independent-verifier and24303/24303 qualification
files. The independent verifier binds candidate bytes and the same invocation
HEAD, with launcher75028 /worker78384 /parent75028, redirected-child relation.
Its PASS and the parent final rereads precede the single certificate and terminal
PASS/validity declarations.

Saved C350 reconstruction has no neural forward or ancestor semantic rerun and
matches accepted summary SHA256
`ac91e84d02f88d9d711e968a04f77bdffc0a0b582720618c481b9e7f13ef1aec`.
C350's scientific FAIL/gate false is preserved. Historical software tests may
perform numerical/neural operations; they are not a rerun of C350 cohort training.

| Measured phase | Seconds |
| --- | ---: |
| Historical software tests | 5435.221585 |
| Current software tests | 222.007190 |
| Runtime fingerprint | 273.539861 |
| Historical evidence and direct inputs | 68.244231 |
| Source protection | 45.369004 |
| Independent verifier process | 195.952 |
| Qualification cache/lease lifetime | 6262.397 |

The cache/lease lifetime includes child execution and waiting. It is neither hash
CPU time nor a complete launcher wall-clock measurement. This initial qualification
does not demonstrate a speedup. Future consumers must separately measure the cost
of current checks and declared baseline reuse.

| Independent acceptance review | SHA256 |
| --- | --- |
| Publication/certificate/source/module evidence audit | `8ac11693efaf8adfaa7552044e400afdba66631fbffbc91e40f578f252ea4444` |
| Runtime/direct-input/saved-semantics/final-order audit | `1d6b3b03e68ac671a8170ef6bbd6f84754c448a7bf7b87b0810c4050cc4abe8d` |

Both reviews pass with no blocker. Remote reviewers reconstructed the public
records and repository source identities; they did not independently download
and hash the user's raw tensors, datasets or installed runtime binaries. Their
byte/lease integrity is attested by the reviewed native execution and verifier.
No tests, training or native qualification were rerun during this acceptance.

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
to the reviewed R1 source. At that R1 READY publication, native qualification was still unexecuted/unaccepted.

## Current next operation and stop boundary

The first native qualification is accepted. Do not invoke the Q1 launcher again,
delete its attempt marker or replace its retained evidence. Its published log and
local certificate remain the immutable baseline for registered consumers.

C352's additive executor, launcher,29 new contracts and execution registration are
published at `12b3509ead504f142c587ecc3da8b1df21881e61` and have passed independent review of freshly fetched
remote bytes. The unchanged30 prepared science contracts and new29 contracts
form the current59-test/2-module plan. The old7010 historical and80 shared tests
are reused evidence and are not claimed as freshly executed C352 tests.

| Published-source readiness evidence | SHA256 |
| --- | --- |
| Independent core/test/registration/input-closure review | `6d82ca80d90b4daabd138192b2e6d0e2c098ac59a1b693aa7a3744eaa968063b` |
| Independent launcher/runtime/finalization review | `51cf8a0cad7d8be564e14798756df3d16cee279ab833533a76bd605a8c99436e` |
| Current59 tests, source preservation, global state and pyflakes | `69fc4148df461d91b5f80a0c3397917e4e658264d4dfe8090f13080a6c9eb21d` |
| Sealed execution registration | `93dbc874069112a0153540bc9010e43bb3070b295f4262165ce16eb627e8958a` |
| Ordered current test IDs | `3b72b24e928bc28e2040d01fe901cf0529c3bcc7f94c70e80d4f6578e1ae0fb7` |

All2114 Q1 frozen files and the original three unqualified C352 files remain
unchanged. Exactly four new paths are allowed, and the consumer must provide the
exact seven-source pin map. All tracked source, the current qualified runtime,
the certificate and nine actually consumed scientific inputs are protected during
the new deciding work. Six memory-side inputs are newly consumed and individually
bound to accepted hashes; Q1 did not previously attest those six direct inputs.

A separate mutable-control commit activates C352 while retaining every reviewed
noncontrol blob. The authoritative Formal section contains the sole C352 ACTIVE
state and the exact reviewed source HEAD. The unchanged versioned dispatcher
selects the new dedicated launcher. No native C352 run has been performed by the
author checks or source reviews. C351 remains deferred unexecuted and Gate F
remains NOT PASSED. The scientific design and work are fixed in
`c352-text-memory-connection-design.md` and `c352-execution-registration.md`.

C352 preflight failure skips before formal logging and publication. An attempted
run is retained, including failures; no automatic retry, input repair, historical
retraining or requalification is authorized. A valid scientific negative and an
invalid execution are distinct. Judge the next published C352 log before deciding
whether further research is warranted; do not automatically register C353.
