# C350 verification baseline readiness

Status: QUALIFIED / ACCEPTED (C350-VERIFICATION-BASELINE-1).
Date: 2026-12-09 Japan time.

post_authoring_review = PASS
reviewed_source_head = 1eb7d84f5f0174d318b1c0107aa6d36bdb20043c

The user authorized the C350 strategy transition after confirming C351 was not
executed. The implementation, scientific pilot design and local software checks
were prepared before the native operation. The first native qualification is now
accepted below. Its first consumer, C352, has now completed and is accepted in
the final section. No new C350 cohort training or C351 diagnostic was performed.

## Accepted native qualification — 2026-12-09

**C350-VERIFICATION-BASELINE-1 QUALIFIED / ACCEPTED.** This is a reusable software
and evidence qualification, not a new scientific capability result. C350 remains
ACCEPTED VALID NEGATIVE and C351 remains DEFERRED UNEXECUTED / NOT JUDGED. At this
qualification acceptance C352 was PREPARED / NOT ACTIVE; its subsequent reviewed
activation and accepted execution are recorded in the final section below. Gate F remains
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

## First accepted consumer — C352

**C352 ACCEPTED PASS (BOUNDED FROZEN TEXT-TO-MEMORY PILOT)**, execution valid.
The [acceptance addendum](experiment-ledger-addendum-c352-acceptance.md) records
the scientific verdict, source/runtime protection, exact receipts, current work,
scope limits and documented reference contract. The authoritative current state
is [the handoff](experiment-ledger-and-handoff.md): C353 ACCEPTED PASS for bounded
session persistence, C354 ACCEPTED VALID NEGATIVE, C351 DEFERRED UNEXECUTED and Gate F
NOT PASSED. C353 and C354 are closed. The attempted command-kind replacement
failed its fixed gate; retain trusted typed operation selection.

| Identity | Value |
| --- | --- |
| Reviewed source HEAD | `12b3509ead504f142c587ecc3da8b1df21881e61` |
| Scientific execution HEAD | `e9de96d7eba43ee8057c3c6427b34b82fd4641ce` |
| C352 log publication HEAD | `ee1e83e2df66ee8a2242f0172f85bfe0ae203a75` |
| Sealed execution registration | `93dbc874069112a0153540bc9010e43bb3070b295f4262165ce16eb627e8958a` |
| Current ordered test-ID SHA256 | `3b72b24e928bc28e2040d01fe901cf0529c3bcc7f94c70e80d4f6578e1ae0fb7` |
| Accepted context SHA256 | `8d7c03ca5f11bf0a57e08337c5fdf6f82f2609911dbb7a63605791101f280407` |

The initial independent review of freshly fetched published source passed:

| Published-source readiness evidence | SHA256 |
| --- | --- |
| Independent core/test/registration/input-closure review | `6d82ca80d90b4daabd138192b2e6d0e2c098ac59a1b693aa7a3744eaa968063b` |
| Independent launcher/runtime/finalization review | `51cf8a0cad7d8be564e14798756df3d16cee279ab833533a76bd605a8c99436e` |
| Current 59 tests, source preservation, global state and pyflakes | `69fc4148df461d91b5f80a0c3397917e4e658264d4dfe8090f13080a6c9eb21d` |

That source review and the later native execution are separate evidence. Native
C352 executed **59 current tests in 2 modules**, unchanged science 30 plus
executor 29, with exact started/success IDs and no failures/errors/skips. It reused
**7010 historical plus 80 shared accepted test results without reexecution**.
All 2114 Q1 frozen files and the original three C352 consumer files are preserved;
exactly four preregistered additions were present. Source 2453 files, qualified
runtime, certificate and nine direct scientific inputs were checked/protected.
Six memory-side inputs were checked afresh; they were not in Q1's direct closure.

Full context reconstruction matches the published hash. The runtime inventory
has 18920 logical descriptors / 18919 unique paths, with a duplicated Python
executable path; all runtime identities match Q1. Independent final rereads cover
21397 files / 3787866039 bytes and parent rereads 21399 files / 3787869276 bytes.
The two native lock probes pass; four supervised child exits are 0. Saved-only
verification performs zero model forwards. Final summary/envelope follow the
uncached rereads and terminal execution validity is true.

| Current native timing | Seconds |
| --- | ---: |
| Baseline/runtime/direct protection | 230.037376 |
| Current C352 contracts | 57.592952 |
| Frozen connection phase | 52.511400 |
| Independent verifier supervised process | 65.433 |
| Parent cache/lease elapsed at final-reread progress | 411.528 |

The final interval is not complete launcher wall time, and nested phase times
must not be double-counted. Q1 and C352 measured different work; no controlled
speedup ratio is inferred. This first accepted consumer demonstrates actual
qualified evidence reuse with new contract and input checks kept explicit.

| Independent result acceptance review | SHA256 |
| --- | --- |
| Publication, receipts, candidate and envelope reconstruction | `4902d1c0c36561dcf86a59f48cfc0a3b44d772eb12a7f14313e2d581969978dc` |
| Runtime, source, direct inputs and lease reconciliation | `44c1930b7aa10232b1dbbfee10378e24534fbe1650766353fa00b3f583509eb6` |
| Scientific arithmetic, parent-task scope and closure decision | `468a20f1f6209aa32d132674b5dcd6964fdc6e642a5ee627749a6f3cb2783a3b` |

All reviews pass. Remote reviewers reconstructed public evidence, source/context
identities and arithmetic; raw native runtime binaries, checkpoint tensors and
three scientific output files were not downloaded for independent rehash/replay.
Their native integrity/lease checks remain bound to the reviewed executed source
and public completion records. No tests/science were rerun during acceptance.

## C352 metadata-EOL preflight recovery

The first invocation at `e9de96d7eba43ee8057c3c6427b34b82fd4641ce` stopped before claim with
`source byte/blob mismatch` on Q1 publication metadata
`docs/verification-run-logs/c350-baseline/latest.json`, reporting
C352_PREFLIGHT_FAILED, scientific_executed=False and execution_log_publish_attempted=False.

The guarded one-file recovery verified the exact HEAD/index blob and normalized
content, retained an exact backup under ignored runs/, and restored committed LF
bytes. It did not change source policy, expected hashes, Git settings, certificate
or scientific conditions. The mixed-EOL publisher behavior was reproduced, but
the original failed user-machine bytes were not independently captured. The later
successful native context binds this metadata specifically to the repaired LF
representation. This operational skip was not a scientific result or a new
qualification attempt. The immutable publication evidence is retained.

## Current next operation and stop boundary

The reusable baseline, C352 pilot and C353 persistence result are accepted. Retain
Q1's certificate and all complete native run folders, including C350, C352 and C353.
Do not rerun Q1 or accepted science, delete attempt markers, or invoke deferred
C351. Immutable designs and execution registrations retain their authoring provenance.

C353's typed session persistence and fresh-process continuation passed its fixed
[preregistration](c353-session-resume-preregistration.md) and
[execution registration](c353-execution-registration.md). Retain the experimental
reference API and its bounded contract, and close this validation series. No
further persistence experiment is registered. The user subsequently requested
C354 command-kind learning with a concrete interface decision. Its independent
source review and native result acceptance are recorded below. C354 is now
ACCEPTED VALID NEGATIVE; retain typed operation selection. C355 is prepared below for the next specific comparison.

C353 acceptance changes three existing mutable control files and adds
`docs/experiment-ledger-addendum-c353-acceptance.md`. Existing noncontrol sources,
tests, launchers and published logs stay unchanged. This new noncontrol document
must be explicitly pinned by any future Q1 consumer; the accepted C353 invocation
and its fourteen-addition source registration are not widened.

## C353 reviewed source history

C353 declares fourteen post-Q1 additive frozen paths, including the C352 acceptance
document, and pins those plus the original three C352 consumer files. All preexisting
noncontrol source and published evidence remains unchanged. The actual loader plan
contains 127 current tests in 4 modules: 30 affected C352 helper, 30 new session,
27 scientific saved-evidence and 40 executor contracts. The ordered test-ID SHA256
is `798fb6e4f6ad9953706db51f87f34dfec240a619ef1af6f68f5e9c332dae4db7`.

The same nine protected native inputs supply five text models and twelve memory
models. A separately supervised producer and consumer bind their closed outputs,
receipt/log hashes and distinct invocation tokens. A saved-only independent verifier
then reconstructs the evidence; it does not restore neural weights or run forwards.
No new training, qualification or accepted historical scientific replay is requested.
The final native source/runtime/certificate/input rereads and existing strict EOL
policy remain mandatory. Runtime identity is checked before claim; the complete
qualified runtime-file inventory is checked after claim under read leases.

Author-side combined software verification passed all 127 tests in 82.906 seconds,
with zero failures/errors/skips/expected failures/unexpected successes. Compile
and pyflakes checks passed for all six new Python files; Torch default dtype,
intra-op and inter-op thread settings were preserved. Actual PowerShell 7.5.4 AST
parsing passed for the unchanged versioned dispatcher, new C353 launcher and
unchanged publisher. The prepared handoff resolves zero ACTIVE experiment tokens.
These are Linux author-side software checks, not native Windows qualification or
a C353 scientific result.

Independent post-authoring review is **PASS** at source
`032b86ad1dbd4c1f0a3121276dffb748b8c3d46e`, tree
`b3c4d6bb5a333c8f532ef46bcd6692310a0ebc9a`. Both the original prepared source and the
corrected source were freshly cloned from the network. The original prepared
publication `5f060041461aaf149579ce66f50d98f941afb7f4` passed the complete 127-test
remote suite in 71.869 seconds, with zero failures, errors, skips, expected failures
or unexpected successes. Compile/pyflakes checks passed for all six new Python
files, and Torch dtype/thread settings were preserved.

The sole correction changes five added/three removed preregistration lines:
45000 counts snapshot-level numeric descriptor audits, each checking a two-value
vector against both read paths. It does not count individual scalar comparisons.
All code, tests, launchers, manifests and ordered IDs are byte-identical across
that correction, verified independently before review PASS. The complete suite
was not rerun for that documentation-only change.

| Independent published-source evidence | SHA256 |
| --- | --- |
| Runtime, launcher, receipts and finalization | `5bc9224d65b30dfe9d28cca6040292b633dfac0c5d1fdb1cb8393765f5dbd4e5` |
| Session, science, saved verifier and claim boundary | `09681a0ab25a70aab3cb2fc385cd0e0edac55eee43b080d2f4169cac07985c36` |
| Source/input closure and feature/main preservation | `6e844dcbce95e8098f7430adbd3340288e782a741d22feaf1787cce79a364c63` |
| Remote 127 tests, actual IDs, global state, compile and pyflakes | `0d894351d7f8fc9bb2e1992066847b18e27ba3f937992ec67b55118fcac838d1` |

All 2122 preexisting noncontrol blobs, including 2114 Q1 qualified frozen anchors,
are preserved. The feature tree has 2465 files: 2128 frozen, 334 controls and 3 original
unqualified C352 consumer files. The exact post-Q1 difference is 14 declared frozen
additions, and 17 consumer paths are pinned. All 183 repository module origins
observed after real Torch/lazy dependency imports are within protected tracked
source. Main has 2472 files: the exact feature tree plus its seven preserved extras.

The source review host uses LF bytes. Of Q1's frozen descriptors, 2102 describe the
native Windows CRLF representation. Review verified the frozen Git blobs and exact
uniform-CRLF reconstruction in memory; no repository file was normalized and no
raw-byte condition was waived. Native complete-descriptor/runtime/WinAPI/input
checks remain required. Native weights and scientific outputs were not loaded or
executed by this review.

The actual prepared dispatcher was observed to stop with zero ACTIVE matches,
`experiment_executed = False` and `execution_log_publish_attempted = False`.
The separate activation at `2e297b415bfbbd99d297666ab2a0fa6541bcff0b` changed only
README, handoff and this readiness document, preserving the complete reviewed
noncontrol blob map. That was the unique active invocation HEAD. Its native result
has since been accepted below, and the current handoff closes C353.

## C353 accepted consumer

Accepted: 2026-12-10 Japan time. **C353 ACCEPTED PASS (BOUNDED SESSION PERSISTENCE
FIDELITY)**, native execution valid. The complete
[acceptance report and reference contract](experiment-ledger-addendum-c353-acceptance.md)
record the deciding metrics, source/runtime closure, receipts, resource accounting,
remote-review limits and stopping decision.

| Identity | Value |
| --- | --- |
| Reviewed source HEAD | `032b86ad1dbd4c1f0a3121276dffb748b8c3d46e` |
| Scientific execution HEAD | `2e297b415bfbbd99d297666ab2a0fa6541bcff0b` |
| Log publication HEAD; sole parent is execution HEAD | `c84ff1dddd0136efcc8e9b7644f0b86a27e4e6d1` |
| Execution registration SHA256 | `e0fd53a7dd0d04c9fcea93b9bd1b8b29fe486788ebbcdad642c2507ab7e54b3c` |
| Accepted context SHA256 | `e6c8f90212b190e2cc9f0fbfd2d2868379d3bf1b49d3b8701d06714bf7c0c1f6` |
| Execution summary SHA256 | `c93c19682e818e90fd27f79429f132c4c015a6ffaf68cbbae91bbfe122c53405` |
| Final envelope SHA256 | `bb431ac5fa8653af0d9816650e2695b1dcd9df97ec5fe7ed0603efb63be55dec` |

The publication adds only `docs/experiment-run-logs/c353/latest.log` and `latest.json`.
The 261508-byte Git LF log reconstructs exactly to the 261678-byte native CRLF log,
SHA256 `72ee2636a57cb68ffff2d89b65aa622b243e9eba7d3b0b433fde99fe1595bd50`,
matching its metadata. The final native record is PASS with `run_execution_valid = true`.

All 1800 new uninterrupted sessions match unchanged C352.World. All 9000 saved
current states and restored continuations match, in all 750 registered groups.
The resumed paths contain 27000 state observations and 54000/54000 correct fresh
query decisions. Stale/foreign-owner guards pass. Every restore-only model-family
forward counter is zero; training and model checkpoint writes are zero, and frozen
fingerprints are unchanged. These are alternative cuts of 1800 fixed sessions,
not 9000 independent language samples. The broader C350 negative remains fixed.

All 127 current native tests in four modules pass with exact planned/started/success
IDs and no failure categories. The 7010 historical and 80 shared Q1 tests are reused
accepted evidence, not rerun. All seven supervised processes exit 0. The producer
and fresh consumer have distinct bound tokens and preserve the closed prepared outputs.

The 3356293-byte native context reconstructs exactly. All 2114 qualified frozen
descriptors, the fourteen declared additions and seventeen consumer pins match.
The execution closure is 2465 source files: 2128 frozen, 334 controls and three
original unqualified C352 consumer files. Runtime identity matches Q1 and the
18920 logical descriptors resolve to 18919 unique paths. Both phases load the
same nine direct inputs totaling 8945459 bytes. Both native lock probes pass.
Independent final uncached rereading covers 21416 files /3915002216 unique bytes;
parent final rereading covers 21418 /3915005173. The extra verifier receipt and log
account for exactly two files /2957 bytes.

| Independent result acceptance review | SHA256 |
| --- | --- |
| Publication, receipts, candidate and envelope | `0f432bace12b4511450da8aa15c383225efa8ab29e76ac0f1bb0d123cecb6733` |
| Runtime, source, direct inputs and lease totals | `d984ecdf5dc94c8e1be3671b627ff9a2170d7e20dbc0c6fcff9c00446f4f59c2` |
| Scientific arithmetic, scope and stopping decision | `bc7bdcf9b838f5c3f0a057b674368aaa9ef2da488183035a7c154070f2fb3a72` |

All three reviews pass. They independently reconstruct the context, plan, validation
summary, module/science receipts and six child logs to their published hashes.
The verifier receipt reconstructs fully; its log has no standalone published hash,
so its CRLF span and exact byte delta are checked without claiming an independent
hash match. Native runtime binaries, model tensors and four large raw science
outputs were not downloaded for independent rehash/replay. Their checks remain
bound to the executed reviewed source and published native verification records.
No tests, models, qualification or scientific cohort were rerun during acceptance.

Retain `runs/c353-session-resume-9870a9a98b1a4f849d1b6834b9c3909b/` in full.
The experimental reference preserves current typed state, provenance, clocks,
retractions and ended scopes with a fresh request owner. It does not establish
durable latest-version enforcement, crash/fsync behavior, concurrency, long-history
cost advantage, production adoption or Gate F. C354 has since been accepted as a
valid negative below; C351 remains DEFERRED UNEXECUTED.

## C354 registered consumer

Prepared: 2026-12-10 Japan time. Stage **V5-F-TEXT-MEMORY-COMMANDS**; revision
**C354-R0**. The user explicitly requested development after C353 acceptance.
The new [preregistration](c354-text-memory-commands-preregistration.md) tests a
command-text-only learned operation selector, keeping C350 value extraction,
all memory models and the accepted C353 session unchanged.

The 128 authored commands have a prospective 64/64 compositional split. Five
fresh 9221-parameter models train for 400 updates each. Their actual five-class
predictions drive independent candidate sessions; oracle-kind sessions are a
separate comparator. The fixed registered cohort has 1800 pairs, 14400 learned
command decisions, 32400 post-step states, 64800 fresh queries and 64800 request
probes. Correct NOOP dispatch is required to preserve state and leases with no
downstream neural forward. Learned command-adapter persistence is not claimed.

The [execution registration](c354-execution-registration.md) seals the exact
manifest, 246 actual loader tests in eight modules and ordered test IDs. The
native plan has ten supervised phases: eight tests, one science worker and one
independent saved verifier. Historical 7010/shared 80 evidence is reused. Only
new CommandSelector parameters may enter an optimizer; all seventeen inherited
models remain frozen. Full selector checkpoints use canonical JSON, with strict
final-state replay. The saved-only verifier runs no neural forwards or training.

The source closure adds fourteen paths and preserves all 2132 existing noncontrol
blobs. All fifteen prior post-Q1 additions plus fourteen new paths are declared:
29 additions and 32 explicit consumer pins. The feature tree has 2482 files
(2143 frozen, 336 controls and three original unqualified consumer files). Main
retains its seven additional files. Q1 runtime/input/certificate leases, exact
source byte policy, unchanged dispatcher/publisher and final uncached rereads
remain required. The new schema publishes the saved verifier's standalone log
hash as well as its receipt hash.

Independent committed-source review passed before activation. C354's later
native execution is now accepted below as a valid negative; it is no longer
ACTIVE. No acceptance-only synchronization is requested. C350's negative,
C351's deferral, C352/C353's bounded acceptances and Gate F NOT PASSED remain fixed.

### C354 author-side checks

The complete author working-tree suite passed **246/246** in eight modules;
planned, started and successful test IDs are identical, with zero failures,
errors, skips, expected failures or unexpected successes. Torch default dtype
and intra/inter-op thread state are preserved. All eleven new Python files
compile with zero pyflakes findings. Actual PowerShell 7.5.4 AST parsing passes
for the unchanged dispatcher/publisher and the new C354 launcher. The prepared
Formal state has zero ACTIVE tokens. These synthetic software checks do not fit
the registered native command cohort or load native scientific weights.

| Author check | SHA256 |
| --- | --- |
| `author-current-audit.json` | `8019c842aaa188a172ef1aeeffd71d2a79c5d4371ef4bfe91fd68c7f24f5e450` |
| `author-current-audit.log` | `7f7346784c2401d7bed92a656df00c8aa86b5877a598a7f4e01137a48e6a5af1` |
| `author-powershell.json` | `17f5161404c577baefdce5aa27163d130d2d75b195a4693e8755fccedc51869b` |
| `author-closure-audit.json` | `649eea6b56a625569cc2112a722e4dde146654ca7c3f73c070f39a58c1be43c6` |

The separate closure audit verifies all 2114 Q1 frozen blobs and all 2132
preexisting noncontrol blobs, 29 additions/32 pins, 195 loaded repository origins,
and the seven unchanged main-only paths. Exact native Q1 descriptors reconstruct
from the allowed source EOL representations; Linux checkout bytes are not
represented as native raw-file evidence. The independent committed-remote
review described below completed the required separate review before activation.

### C354 committed-source review

Post-authoring review: **PASS**, 2026-12-10 Japan time.
Reviewed source HEAD: `a4156bad81e9a1aa1c4bbaccad4130e671694f68`.
Reviewed tree: `66947a3ae9268284e1dbf493d428d8dba71d82a9`.
Source was retrieved again from GitHub after publication and reviewed independently
across execution/protection, command learning/runtime/evidence, and closure/docs.
No blocker or source correction remained. The activation preserves this complete
noncontrol map and changes only README, the handoff and this readiness control.

The complete remote suite passed **246/246 in eight modules** with identical
planned/started/success IDs, zero failures/errors/skips/expected failures/unexpected
successes, and unchanged Torch default dtype and thread settings. All eleven new
Python files compile with zero pyflakes findings. Real PowerShell AST parsing
passes all three scripts. On the prepared commit, the unchanged dispatcher
returned ACTIVE_EXPERIMENT_UNRESOLVED with matches=0 and no scientific execution,
publication or run artifacts. The exact source snapshot succeeds with 2482 files
and all 195 loaded repository module origins protected. Main's complete feature
overlay and seven unchanged additional files are verified.

| Independent review/check | SHA256 |
| --- | --- |
| `remote-execution-review.json` | `de8a6aa4d8c4ce2a4cf9a8216f738ef6b648cd6354919ec6f138cc533de78260` |
| `remote-science-review.json` | `915fe1efefc257290669d5e4f1d5727c1abae309c8b6967001db610eb25d9728` |
| `remote-closure-review.json` | `346f73630196acf2b017c29265d37e2d5014e986a6c2e2eea1cb42a548cf4bcf` |
| `remote-current-audit.json` | `3220a19c735777289560d4fbcc24591c753ed904661888044ad4c73c9ebc26ae` |
| `remote-current-audit.log` | `7cd6f1b9e2ecbd20c78e9574818f4a21d671f19979c140bec0e869d31f9c654b` |
| `remote-powershell.json` | `17f5161404c577baefdce5aa27163d130d2d75b195a4693e8755fccedc51869b` |

The reviews check actual action adoption, independent comparator execution,
negative-result validity, strict data splits, source/parent bindings, current
loader IDs, training ownership, frozen model preservation, saved-only
reconstruction, worker receipts, native leases and final uncached rereads.
At that source-review stage this was software readiness, not a native C354
result. Registered command training and full trajectories were not run in the
author/reviewer environment. The later Windows invocation supplies native
weight/runtime checks, with result acceptance recorded below.
A later result must be retrieved from the published console evidence and judged
against the unchanged prospective gate. The subsequent C354 acceptance and C355 preparation are recorded below.

## C354 accepted consumer

Accepted 2026-12-10 Japan time: **C354 ACCEPTED VALID NEGATIVE**. Execution valid,
scientific gate FAIL. See the [acceptance and decision](experiment-ledger-addendum-c354-acceptance.md).
Invocation `64dac3f830a3d741f52554a90f7e84a621018dfe`; log publication `dace265c962764d72a2fb6bce7765218262e5c9c`.
Summary `19f04f4ac6001fe95de9c0c5b74c745df07e4c485a7b3d13703d9be53cd223c7`;
envelope `91ab77ff7795c66de317f67e8087db3bcb5c9e51e4c5a4e85e149beaddcd9e59`; context `b61c4e31ee088b99e799105442ad1a0a883c3988460f9641be6bb2923d670b60`.
The exact native 130161-byte CRLF log matches its metadata hash. Publication adds
only the two permitted logs and has the invocation as sole parent.

TRAIN is 320/320, HOLDOUT 314/320 (only 2/5 exact seeds), runtime commands 13920/14400,
and complete trajectory parity 1350/1800. Candidate fresh decisions 28530/32400
contrast with oracle 32400/32400. Primary exact paths 1080/1440 and original6
stress 270/360 remain separate. All six heldout errors are English, five affirmative
DO instructions and one negation; no exact failed text is inferred from aggregates.

Thirty true NOOP commands produce false mutating proposals and 90 downstream forwards.
Zero adopted MemoryOps does not mean unchanged history/index/generation: the
executed observation path publishes those effects even when writes are rejected.
That statement is a source/aggregate inference; raw per-step outputs were not
independently replayed. Each NOOP string appears at one fixed lifecycle position.
All actual-generation lease guards pass, while five of six scientific criteria fail.

All 246 native current tests in 8 modules pass with exact planned/started/success IDs
and zero failures/errors/skips/expected failures/unexpected successes. The 7010
historical and 80 shared tests are explicitly reused. Ten supervised exits are 0,
both native lock probes pass, and saved verification runs 0 neural forwards. Only
the five new selectors are trained: 15 total instances, 5 optimizers, 2000 updates.
All 17 inherited models remain frozen and fingerprint-identical.

The 2482 execution sources split 2143 frozen/336 controls/3 original consumers,
with 29 additions and 32 pins. Q1's 2114 frozen native descriptors and all prior 2132
noncontrol blobs reconcile. Complete context 3362099 bytes matches its published
hash; runtime identity remains Q1 with 18920 logical descriptors/18919 unique paths.
Nine direct inputs total 8945459 bytes; five bundles load 10 validated text states,
5 actual text models and 12 memory models with 0 forwards or parent replay.

Independent final rereads cover 21441 files/3950852368 unique bytes; parent rereads
21443/3950855900. The extra 3532 bytes exactly equal verifier receipt 551 plus log 2981,
both with explicitly published hashes. The attempt is source-checked and retained;
no standalone published attempt-marker hash is claimed.

| Independent acceptance review | SHA256 |
| --- | --- |
| `evidence-audit.json` | `47101620f4acf2b3fcdccd9a7d2cbbc9902d845e752a7b602a32cd0c1b8cd183` |
| `runtime-source-audit.json` | `df963850909b58a4c10a8fd5baafe14766bdc3795f2e2282e79179af3ab2d594` |
| `scientific-interpretation-review.json` | `749980fbc4ab4906c4c408a3d8846910a720b4ea538516c0a72375380db1f72a` |

All reviews pass. The evidence audit reconstructs 28 files, including eight module
receipts/logs, scientific receipt/log, candidate, summary/envelope, verifier
receipt/log and three scientific JSON outputs. Runtime review reconstructs the
complete context/source binding and final inventories. Native runtime binaries,
weights and five large science outputs remain native-only; their verification is
bound to reviewed source, artifact/proof hashes and native final rereads. No tests,
science, inference or qualification are rerun during acceptance.

Keep the full native C354 folder and all earlier evidence. The flat five-class
pilot closed at acceptance, retaining typed operation selection. C355 below turns
the previously named factored-intent/operation candidate into a specific next
comparison with supervision controls and fresh prospective confirmation. Do not
tune to the six exposed errors or select the two perfect seeds. C354 acceptance
remains unchanged. Its synchronization is combined with the next reviewed run.


## C355 reviewed source history

Stage **V5-F-FACTORED-COMMAND-SELECTION**, experiment
**C355-v5f-factored-command-selection**, revision **C355-R0**.
The user's development-continuation instruction remains in effect after closing
C354's failed pilot. This successor asks one named question about loss/decoding
structure and does not repeat a fixed experiment merely to obtain a PASS.

The [preregistration](c355-factored-command-selection-preregistration.md) compares
flat, flat plus mentioned-operation supervision, and factored intent/operation
prediction. Same paired initial states, training texts, sample weights, work and
fresh confirmation examples are fixed. Factored versus flat_aux is the primary
comparison; full selector correctness remains a separate flag. Memory integration,
NOOP lifecycle state preservation, Gate F and production adoption are not claims.

This selector-only worker has no inherited checkpoint/model input or memory
trajectory. It consumes C354's immutable tracked publication as accepted parent
history and the qualified Q1 certificate/source/runtime boundary. It never opens
or replays C350/C223/C352/C353 native scientific archives or C354's native weights.
The qualification's historical7010/shared80 software evidence is reused explicitly.
New current tests and all deciding dependencies are checked as registered.

Independent review of fresh committed remote bytes passed. C355 was activated
by a separate change to README, authoritative handoff and this readiness document
only. Every reviewed noncontrol blob remains fixed. No native scientific result
is implied. Combine C354 acceptance synchronization with the reviewed C355 invocation.


### C355 author-side checks

All **176 current tests in six modules** passed as one complete author suite,
with identical planned/started/successful IDs and zero failures/errors/skips/
expected failures/unexpected successes. Counts are 30 inherited selector,
37 new selector, 20 data, 29 saved evidence, 18 scientific orchestration and
42 executor contracts. The ordered ID SHA256 is
`3eccb323505420585457b89bbfe4419897d4a199c57e9db240627e7fe4052c5a`.
Actual current source bytes remained unchanged throughout the suite; Torch
thread settings and default dtype were preserved. All ten new Python files
compile and have zero pyflakes findings. The real PowerShell AST parser accepts
the unchanged dispatcher, new launcher and unchanged publisher with zero errors.
The prepared Formal state has zero ACTIVE scientific experiments.

The author tests use small synthetic fits or marked zero-fit toy evidence, never
the registered 64-TRAIN scientific fit. They exercise exact sample weighting,
loss-selected head rows, actual optimizer/forward work, immutable unused head
rows, complete saved tensors/logits, final JSON reload, comparative/absolute
verdict separation, native-fixture rejection and closed worker/publisher ordering.
The parameter inventory explicitly distinguishes all allocated backbone plus
selected-head coordinates from nonzero-gradient activity or compute savings.

| Author check | SHA256 |
| --- | --- |
| `author-current-audit.json` | `d07bc48310dc6c49762f3f520d62435742f900d72933723535bd93c2bd08a56a` |
| `author-current-audit.log` | `c22b8acf72c7307367a92ecbd872c6f5182500653db2881463bfee1e86b87592` |
| `author-powershell.json` | `bed03a5fdb9984ff0d5a23f82848b442dd18636368154320f09110d53308f78f` |

These are author software checks, not a native C355 result. The separately
performed review of freshly retrieved committed bytes is recorded below.


### C355 independent committed-source review and activation

Reviewed source HEAD: `013773e520d108b0dfd663424c18d5876068fe7b`.
Reviewed feature tree: `16f8f5f8eb87a0e619de0a5b63732b399a009e08`.
Prepared main integration: `4317460b8362f3511b8d0705eb736beb6797dd88`.
The prepared remote feature was freshly cloned after publication; reviews read
those committed bytes rather than an in-memory authoring copy. Independent science,
runtime and closure reviews all report PASS, with no source corrections required.

All 176 current tests in six modules also passed on that clean remote HEAD in
39.067 seconds. Planned, started and successful ID sequences are identical, with
zero failures, errors, skips, expected failures or unexpected successes. The ten
new Python files compile and pass pyflakes with zero findings; source hashes and
Torch process settings stay unchanged. Actual PowerShell 7.5.4 AST parsing accepts
dispatcher, C355 launcher and publisher. The prepared dispatcher exits 0 with
ACTIVE_EXPERIMENT_UNRESOLVED, experiment_executed=False and
execution_log_publish_attempted=False, creating no run directory.

Source closure is 2498 feature files: 2157 frozen, 338 mutable controls and three
original unqualified consumers. All 2147 prior noncontrol blobs and all 2114 Q1
frozen blobs remain exact; 43 post-Q1 additions and three original consumers form
46 distinct pins. Main preserves all feature blobs plus its seven existing extra
files (2505 total). Every imported repository module is tracked and protected,
including actual lazy/direct scientific dependencies. The complete loader produces
the registered 176 IDs; source-string/count contracts and free-name bindings were
independently checked. Historical 7010/251 and shared 80/4 evidence is reused,
never represented as newly executed tests.

Review confirms C354's tracked accepted-negative identity and writer semantics,
zero inherited scientific weight inputs, exact model/optimizer ownership and
work accounting, final JSON reload, saved-only zero-model/zero-forward verification,
source/runtime/certificate leases, final uncached rereads and guarded publication.
The scientific gate and absolute-readiness flag remain separate. The registered
64-TRAIN fits, native Windows locking and qualified native runtime were not executed
here. Small synthetic software fits and marked zero-fit evidence do not constitute
a scientific C355 result. No parent science or qualification was rerun.

| Remote check / independent review | SHA256 |
| --- | --- |
| `remote-science-review.json` | `0b3ef9cae044d3bd4935644b2a68952b877cfb080f22aac62dc1ac08259f4f5a` |
| `remote-runtime-review.json` | `b68625daacebc8d6c7528af9f4a5cdd9ba598ba6565d68e5821b9d53ea028694` |
| `remote-closure-review.json` | `d70493140872fd626b43dea003b2981fde642a23d7a349f79aa1bffb985e6b65` |
| `remote-current-audit.json` | `3ca6c0b3c1b39a8da247165b8f25464730780e03495d67bb765e723a505c0079` |
| `remote-current-audit.log` | `2bd1cfeb3bb3467e0c80ff86639071f58468dda7eb14241803f27ea12e7c0d09` |
| `remote-powershell.json` | `bed03a5fdb9984ff0d5a23f82848b442dd18636368154320f09110d53308f78f` |
| `remote-dispatch-skip.json` | `7b7e682ba026d78cfec962b8441ea251d390f91f17a116fb164c7aff7f620df8` |

The controls-only activation names this reviewed source HEAD in the authoritative
Formal state. Native preflight verifies its ancestry and exact noncontrol bridge
before reserving an attempt or opening a formal log. At activation C355 was awaiting a native verdict; C354 remains accepted negative, C351 remains deferred, and Gate F remains
not passed. A valid comparative FAIL does not cause an automatic retry. Invalid
execution retains its attempt and is inspected as the same C; publication recovery
does not repeat science. The next research decision is made from the fixed
comparative result, absolute readiness and component evidence.


## C355 accepted consumer

**ACCEPTED VALID NEGATIVE.** See the [decision and error breakdown](experiment-ledger-addendum-c355-acceptance.md).
The log publication `dba2917677e4cc25f1e560da3f7dda37cbe1dc9f` is a direct child of
`4732587f660c159b748e8a7d4e58447b8f882285`. The exact 1147299-byte CRLF log
matches native metadata. The runtime and proof audits reconstruct 2498 execution
sources and the 3365169-byte context. Both native lock probes pass. The six
test workers cover 176 exact successful IDs. Science and saved verification
bring the supervised process count to eight, all exit zero. Historical and
shared evidence is reused. Final uncached rereads cover 21442/3770437898 and
21444/3770442350 files/bytes. The difference of 4452 bytes matches the verifier
receipt and log. All 15 owners completed 400 updates and all saved final model
replays report zero logit drift. The independent verifier uses zero model calls.

The evidence audit reconstructs 24 files. The scientific audit independently
reconstructs 3840 final decisions from the registered dataset and published
per-seed errors, verifying 54 aggregates and 1242 subgroups. Full logits,
model states, loss traces and native runtime binaries remain on the native
host. Verification of those private bytes relies on the reviewed native path,
bound receipts and final rereads. There was no independent scientific rerun.

| Independent review | SHA256 |
| --- | --- |
| `evidence-audit.json` | `7e1e2108fc1b17e274ae4a618405a17b6cf22c9347ce184ce5f9ebd7fd3ac8b6` |
| `runtime-source-audit.json` | `88b18dc0d1feb671b57ceeeba471eadd339588a3675642092a49062d65d081d0` |
| `scientific-interpretation-review.json` | `e0d8dfb42dade376b904898503841a6ffe6229f95a409e424d22c662b1b4c266` |


## Typed memory proposal review

The [bounded integration](confirmed-memory-commands.md) adds one adapter, one
test module and one document after C355 acceptance. The 77 software contracts
passed. A separate deterministic check under toy models exercised 11520
unapproved offers derived from public C355 decisions at six session cuts.
It observed zero downstream calls and no session changes. No registered
scientific model was fitted or loaded. The C356 addition map includes all three paths and the C355 acceptance.

## C356 author-side checks

The [registered comparison](c356-execution-registration.md) starts from
`a9225d8813e2a15b7b8c60412af4836111414651`. Thirteen new files are added to the
feature branch. Only README, the handoff and this record change in place.
The consumer list has 60 post-Q1 additions and three original files.

The author software suite passed 260/260 tests in ten modules in loader order,
without skips, expected failures or unexpected successes. Compilation and
pyflakes passed for all ten new Python files. Torch thread and dtype settings
were preserved. PowerShell 7.5.4 parsed the dispatcher, launcher and publisher
without errors. The ordered test ID SHA256 is
`02177fffaed5a9e310cb38c9ad5f5dc3504dc49e0834269663d891410cfbf258`.

These checks use software fixtures. Native training, accepted Q1 verification
workloads and historical scientific runs were not executed. Activation
requires a separate review of the committed remote source.

## C356 independent review and activation

The three independent reviews passed on the freshly retrieved prepared
feature commit `e25c9e10a4d9d91a80799ea129a012e0d737d203`, tree `5594700539a65a88c8fcb2ad3f1bd94cfed16394`.
The corresponding prepared main merge is `81c26bdb0a51e067234ac8647ea9e0d81e441964`.
The activation changes only README, this record and the handoff.

All 260 tests in ten modules passed again in 52.487 seconds on
the clean remote checkout. The planned, started and successful IDs matched
in order. There were no exclusions, skips, errors, failures or unexpected
outcomes. The ten added Python files compiled and passed pyflakes. PowerShell
7.5.4 parsed all three scripts. The prepared dispatcher exited successfully
with zero active matches and without scientific execution or publication.

The checks covered the fixed data placement and labels, nonpadding work,
paired initialization, Adam ownership, decoding and metric arithmetic,
execution and verification order, source dependencies, parent evidence
and loader identity. Synthetic optimizer updates and gate checks passed.
The earlier 2164 noncontrol blobs are unchanged. The feature tree has
2517 paths and main has the same files plus seven pre-existing extras.

A separate checkout using uniform Git CRLF conversion matched 2102 of 2114
Q1 frozen byte descriptors. Twelve original files required LF. In a disposable
simulation, reconstructing the recorded mix before a fast-forward from the
C355 publication preserved all 2114 descriptors and passed source reuse,
including the 63 consumer pins. Keep the qualified checkout on Windows.
Changing line endings globally could invalidate it.

| Review receipt | SHA256 |
| --- | --- |
| Science review | `2ea6092f7a9fd4fb1173ac266c5cc8521cbf46623a67ff44e1507179ad1c22d9` |
| Runtime review | `e6626d951bef669504ae143ec6c3f6e483afcdb8b7096d102fe288fcc5c51007` |
| Closure review | `84032271e27e36153a198cc1e6a061dc1506fadfac23ce1292b47fae76b5bd88` |
| Current tests | `9a72b2e20873d0f07ff46b97df6d251b611b01d4752db5eecb5c944128414375` |
| Source inventory | `486d2dd81d68b3999127d087b055903a74ba8a11291a7a808563e3a90a05910a` |
| PowerShell parse | `bb56c23a549440e0f5ad2d7590c4893deeec41e35caa9f09f081c523d825e4b8` |
| Simulated update | `15ac9458be958eb6f78999ab3972d49816bd1927800f0911749e7a68f66432ec` |

These checks establish source readiness only. Native Windows runtime identity,
locking, registered model fitting, evaluation and publication remain for the
qualified invocation. No earlier scientific experiment or Q1 workload was
rerun. Gate F remains open and C351 remains deferred.

## C356 accepted consumer

[Accepted valid negative](experiment-ledger-addendum-c356-acceptance.md).
The ten current modules passed all 260 planned tests in order. The twelve
supervised children exited zero. The two native lock probes passed. The
2517-entry source map includes all 2114 frozen Q1 files, 60 additions, three
original consumer files and 340 controls. The 63 consumer pins match.
The 3371409-byte native context was reconstructed. The independent verifier
reread 21469 files / 3768404867 bytes and the parent reread 21471 files /
3768407866 bytes. Their difference matches the verifier receipt and log.

Independent reviews reproduced the public bindings, per-process evidence,
final decisions and registered gates. The three raw files for training,
model states and evaluations remain native only. The remote review did not
rerun inference, fitting, qualification or historical tests.

| Acceptance audit | Receipt SHA256 |
| --- | --- |
| source | `a6af85fdae7fc88b1b2a7f0266d2bf00834cef728840444a1b7d1a79b780b329` |
| science | `e92e93d3adfd5a3f58e817449ac82f651952c172cff93e00f31a61cb4b6f9dfa` |
| evidence | `e6d11a74f948a14645c5d0c456a0300307d943f2bcf257ab962d815940275971` |

## C357 author checks

[Registration](c357-execution-registration.md) starts from the C356
acceptance `a621c9c8588b2814ebe3c1577542b52d16704636`. Only the three
controls change in place. The thirteen additions include the scientific
contract and execution registration. The 14 actual modules yielded
355/355 successful tests in order. Source bytes and Torch settings were
preserved. All ten new Python files compiled and passed pyflakes.
PowerShell 7.5.4 parsed the dispatcher, launcher and publisher without
errors. A synthetic check exercised 45 selector instances, 15 Adam owners,
two steps per toy fit and exact repeated rows and reloads. No registered
data were fitted or scored by a trained model. Author checks do not
authorize native execution.

## C357 independent review and activation

The science, runtime and source closure reviews passed on the freshly
retrieved feature commit `0d2cd2755eea7067a0fbda72e2fd0aea43c5442a`,
tree `673d11a5601cb22d456f0c48211cb8b83b330d7f`. The corresponding prepared main
merge is `dc1091fd72d515eb0e1f5dc23f4de61d1bad0bae`. The activation only
changes README, the handoff and this record.

Remote checks passed 355/355 tests in 14 actual modules in
108.742 seconds. Planned, started and successful IDs
matched in order. There were no exclusions, skips, errors, failures or
unexpected results. The ten new Python files compiled with zero pyflakes
findings. PowerShell 7.5.4 parsed the dispatcher, launcher and publisher.
The prepared dispatcher had no active match, attempted no publication and
started no experiment. Synthetic two-step fits checked the complete 45
instance order, 15 Adam owners, ordered input hashes, duplicate rows and
exact reload on toy texts.

The source inventory binds 2533 feature files including 2188 frozen,
342 mutable controls and three original consumers. All 2178 prior
noncontrol blobs are unchanged. In a disposable checkout the C356 native
source byte representation was reconstructed before a single fast-forward
from its publication to the reviewed commit. All 2114 Q1 descriptors and
77 consumer pins passed. Keep the existing qualified checkout and its line
endings. Main preserves the feature contents plus seven existing extras.

| Review receipt | SHA256 |
| --- | --- |
| Science review | `4dd9d02fdfde17c5a377aa227ceadc465a0178d0de54ee0ff98290bd84949d28` |
| Runtime review | `b2a8f4131679a79ab75cff8cb5d8d34b100074ebbfe04a371d1e78abe206eaeb` |
| Closure review | `0e21ac6c403d7635597e9426e44a1a139cba84ae834d15082a109a1b9b9f3c35` |
| Current tests | `7d096efbb4c00b1e8134fae8ad3a4975d6c887a561f28af06e5bdaa1b54662a4` |
| Source inventory | `0dff6decded37bdbc35654b9e82de00a5aa55765e5bb70735baf34272678b47f` |
| PowerShell parse | `a0f652af59ad9b6a6f2df78fa314f510022f313018d84dabf0976e2734d38208` |
| Simulated update | `3d3410fad38701d52f80d1697c14d25166d7e5bb8683ed4dc18c25e1a1f42c8c` |
| Synthetic check | `a17fda14af3ff8eda5ab14f59725fc786c33d7fd7bf6e3bbfeead6f6a5d9dce6` |

These are source and software checks. Native runtime identity, locking,
registered training, actual evaluation and publication require the Windows
invocation. No historical science or qualification was repeated. Neither
a Gate F decision nor authorization to apply proposals follows.

## C357-R0 invalid attempt and R1 preparation

The earlier C357 checks refer to R0. See the [failure and repair record](experiment-ledger-addendum-c357-execution-recovery.md).
R1 preserves Q1 and C356 and adds the recovery document to the protected set.
The two R0 publication files are checked as current controls. R1 retains the
original attempt, requires its native log and claims its own directory.
The current 364 tests include nine additional regression checks covering
position effects, exact equality, saved call layout and recovery. No earlier
accepted test or source changed. R1 review is recorded separately.

## C357-R1 independent review

Reviewed the freshly fetched feature commit `1009778579a543f0fd1045c207371bda9d26c72b`
with tree `81e18bdc11413c46efd89e736251af887e610e98`. Prepared main commit
`ba9d16a056febc3caee517b22f45defc32146094` includes the R0 publication.
Science, execution and source closure each passed independent review.
Activation changes only README, the handoff and this review record.

The author and remote checks both passed 364/364 tests. The remote check
took 113.122 seconds. The fourteen actual loaders matched
the planned, started and successful IDs in order. There were no exclusions,
skips, errors or failures. All ten Python files compiled with no pyflakes
findings. The three PowerShell scripts parsed. The prepared dispatcher
found no active experiment and attempted no execution or publication.

The R1 stress case used the synthetic input that reproduced the R0 error
under Linux AVX2 with three threads. Duplicate outputs and strict reload
were exactly equal. The two-thread check also passed. No registered fit
was performed. Native Windows runtime, actual local R0 marker and log,
locking and a full new R1 run remain subject to native verification.

The 2536-file source inventory preserves all 2178 noncontrol blobs from
the C356 acceptance. The simulated update from R0 publication checked
all 2114 Q1 descriptors and 78 pins. A synthetic local marker and restored
native log passed the R0 retention check in a disposable copy.

| Review receipt | SHA256 |
| --- | --- |
| Science | `1f62f3261456ec0e9e38c8513acbc10d9e2b4fd750c8a5dc02f9eb597a3ee4a3` |
| Runtime | `1e2499ea914904197714eb8055e91ce4d5d60277a7c537803dd3c58934af705a` |
| Closure review | `8853f56e2cf658894ac5f43241f9dd76125cac3dc51dd457bd9e0d609a1224f1` |
| Ordered tests | `2342d8e7b8d03aeee613b2c67e379b7c1fc348ef7d3a44e3304360594a3372e9` |
| Source inventory | `bb668c89dcb139c4e210010df129b41ee261413ba4333886bb29c31ad706cf97` |
| PowerShell | `a0f652af59ad9b6a6f2df78fa314f510022f313018d84dabf0976e2734d38208` |
| Simulated synchronization | `001c2b0e38b12e123cdb4911f671ec67c7edfbef0338e3b7d764fe6a6bed8e86` |
| Two-thread synthetic test | `6d82361b389ca90a695eb8ee9fa454a30bc7fb456c73d0833e57fd000d44a1f1` |
| AVX2 stress test | `7ea981c72cd73e45821f0079a4f2c6c3980f35ad2357a7b782ff16a978a7e568` |


## C357-R1 accepted consumer

2026-12-11 Japan time. [ACCEPTED VALID NEGATIVE](experiment-ledger-addendum-c357-acceptance.md).
This result supersedes the waiting-for-native-verification state above.
R0 remains an invalid historical attempt; the R1 source review is unchanged.

Execution `220405fcd8baa02192ab04dd28e46799284cb147` published at
`eef9b6862d56cd829fcde69dca3127f229bf5918`. The publication has the execution
as its sole parent and changes only C357 latest.log and latest.json.
The exact 1,142,825-byte native CRLF console matches metadata:
`153cbb364e46bae69fc5bee17a2f73e75ffa71b756d2684d842dc70f74d2e6fe`.
Terminal scientific status FAIL is execution-valid.

All 364 tests in the fourteen registered modules passed in exact loader
order. The module counts are 30, 37, 20, 29, 18, 15, 14, 33, 19, 17, 17,
39, 24 and 52. Ordered test-ID SHA256 is
`954229db7c4dcc033864cc8a865693f6729ac280be8eec226550b118cfe0c924`.
Every module receipt and closed native child log reconstructs to its
published hash. The science receipt/log, independent verifier receipt/log,
candidate, execution summary and final envelope reconstruct exactly.
All sixteen supervised exits are zero; the two native lock probes pass.
Historical 7,010 and shared 80 tests are reused qualification evidence.

The 2,536-entry source inventory contains 2,189 frozen files, 344 controls
and three original consumers. All 78 consumer pins match, all 2,114 frozen
Q1 files remain preserved, and all 2,178 C356 noncontrol blobs are unchanged.
The dependency audit covers direct and lazy repository-local imports and
the fixed locking helper. The native context was reconstructed from Git,
Q1 descriptors and matching LF/CRLF variants, with SHA256
`5936409934eff4e66b403b96472d6846e7e041d8638785a9fbec50d54d5fbfda`.
All 31 runtime identity markers agree with Q1 identity
`15505b4d87633de82fafdb0889f50bed498031308e74a3fbbdd8f5e007af9122`.
The independent final reread covers 21,496 files / 3,773,819,360 unique
bytes; the parent's final reread covers 21,500 / 3,773,873,345.

Fifteen fresh owners perform 6,000 optimizer steps and 768,000 training
row presentations. Direct and final JSON reload each cover 4,800 rows in
60 forwards, with zero maximum logit drift. The saved verifier performs
zero model constructions and zero neural forwards. No prior weights,
memory session or memory operation are used.

Public final decisions reconstruct from 502 error entries and the known
correct complement. All 54 full distributions, 1,242 subgroup tables,
paired transitions and five gates match. Plan, dataset and scientific
validation summary reconstruct byte-for-byte. Only two gates pass; the
preregistered narrow allocation series is closed. The current work is
the [next evaluation design](command-understanding-evaluation-after-c357.md).

| Independent acceptance audit | Receipt SHA256 |
| --- | --- |
| Source and protection | `a0bf165e5d2e5a13dd8445d56fc216e1b5d451655013877ae9d868ed226f7be5` |
| Scientific reconstruction | `e23c6269b38ab3fb5b551341ee1111039b9d242dff6c1c3422ef641eb278e18c` |
| Execution evidence | `0793c74870424a297b59e0248fca0556457c2cadba9138b7845aad8b3f3f1dbe` |

These reviews inspect public records and reconstructible source/evidence.
Native training records, raw learned states and logits stay local; actual
fit, duplicate-output equality and reload rely on reviewed native evidence.
Auxiliary mention counts were checked for range and pooling, not fully
reconstructed. Native binaries/physical files and locks were not reopened
remotely. R0 metadata, public log and retention source were checked, but
its original local marker body was not downloaded. The review ran no
registered science, native qualification, neural inference or test suite.
Its loader inspection enumerated the original 364 IDs without running them.

The documentation closure was checked in a clean author checkout with
PowerShell 7.5.4. The unchanged versioned dispatcher parsed and returned
ACTIVE_EXPERIMENT_UNRESOLVED with matches=0, experiment_executed=False and
execution_log_publish_attempted=False. No files were created and the tracked
tree stayed clean. The console SHA256 is
`b751a6f511829c55d7868fc703dbde0422d3119078bbb2eba3d5bfe307a2a6cb`.
These are control-flow checks in the Linux author runtime, not another
native scientific execution. The deciding tables, identities and 23 new
or changed document links were checked against the reconstructed evidence.

## C358 prepared consumer — 2026-12-11

**C358 PREPARED / NOT ACTIVE.** No scientific invocation or outcome exists.
The [preregistration](c358-command-core-ablation-preregistration.md) and
[execution contract](c358-execution-registration.md) define the new
V5-F grouped-command core ablation. Independent review of re-fetched
committed source is pending; authoring checks are not remote review.

C357 remains accepted valid negative. The new runner verifies its accepted
publication and preserves all 2194 accepted noncontrol blobs. Its Q1 closure
has 2552 tracked paths, 2205 frozen files, 344 controls, three original
consumers and 94 consumer pins. Fourteen new paths implement C358.
It reuses Q1's 7010 historical and 80 shared checks; no native qualification
or accepted scientific cohort is rerun.

The planned current loader has 221 tests in seven modules: 30, 37, 24,
18, 37, 24 and 51. All planned IDs must pass without skips or exclusions.
The native operation uses seven test children, one scientific producer
and a separate saved-only verifier. Synthetic authoring fixtures replace
every command text, forbid fitting, and cannot be accepted as native science.

The scientific budget is ten new fitted owners, 4000 Adam updates,
1024000 row presentations and 58528000 nonpadding training tokens.
Direct and final JSON reload each use 180 forwards and 11520 decisions.
Common initial tensors are exactly paired; actual stored parameter counts
are 9323 versus 5995. Work and logical/serialized storage are recorded
per arm. Process RSS is lifetime high water and never an isolated arm peak.
No parent checkpoint, memory session or actual memory write is used.

## C358 post-authoring review passed — 2026-12-11

**C358 ACTIVE / NOT YET JUDGED.** This supersedes the preparation state
above. No native scientific result is claimed.

c358_post_authoring_review = PASS
c358_reviewed_source_head = `a0f60832357f18a1eb2e4f12808110e07470a894`

The GitHub-committed preparation was fetched again into a clean checkout.
Its exact tree is `180ec6545a27a87d465366c4132fe0eb458d8397`. Three independent
post-authoring reviews pass with no remaining findings: scientific
contract, source/protection and execution/proof. The activation changes
only README, authoritative handoff and this readiness record; all reviewed
scientific code, tests, registrations and launchers remain byte-identical.

| Review receipt | SHA256 |
| --- | --- |
| Source and protection | `ab79d13ea9230045cd52766783b887ae2bab0ebca91091edb7bfd9b128567649` |
| Scientific contract | `2bbd6b557e1f8ae70f76f53979114be7c0e729bc3f64cfbd20ee19c8befd9c5d` |
| Execution and proof | `8182a0d2fbf3476c8dd75e2e9c65bab56e14cd7fb692e0fdf289b7cbf16546d2` |
| Complete remote software suite | `8c1e68ec79acdbf7d3228a9b9b24147a32d754cc4bd2c1693ee6a3a7218469fb` |

The complete remote-source software run passed **221/221 tests in seven
separate module processes** in 199.648 seconds. Counts were 30, 37, 24, 18,
37, 24 and 51. Actual planned, started and successful IDs agree in order;
failures, errors, skips, expected failures and unexpected successes are
all zero. Ordered-ID SHA256:
`8c1c2da679770cb6a79d185c5ee9d09b95c73693940d5796fb2fbdc5ceb6c076`.
These are author-environment software checks, distinct from the current
native checks that the user invocation will run.

All 11 new Python files compile and have zero Pyflakes findings.
The closure protects 32 loaded repository files and 35 recursive import
files, including lazy helpers. The 2552-path tree, 94 consumer pins,
2194 unchanged accepted noncontrol blobs and all 2114 Q1 frozen native
byte descriptors reconcile. A disposable Windows byte projection
preserves 2531 existing descriptors and projects 21 new/changed paths.
Actual source-reuse, accepted-parent and clean-tree checks pass on it.
The accepted baseline JSON keeps its repaired LF representation.

Actual PowerShell 7.5.4 ParseFile checks pass for the unchanged dispatcher,
new C358 launcher and unchanged publisher. The actual PREPARED dispatcher
returns ACTIVE_EXPERIMENT_UNRESOLVED, matches=0, experiment_executed=False
and execution_log_publish_attempted=False, without changing the checkout.
That console SHA256 is `fa9a4d22013ae9d5fe552d82a0e60a69ce5cc1b288817dc90475a6ea1572df55`.

Scientific review confirms common INITIAL copies before either fit,
independent storage, TRAIN-only token inputs, held-out primary frame
families and secondary cold-semantic diagnostics. Independent synthetic
prediction arithmetic checks the +96/4800 versus +95 boundary, TRAIN
912/960 versus 911 threshold, seed-specific quartets and secondary exclusion.
Saved evidence enforces per-arm states, unchanged inactive parameters,
complete work, exact labels and bounded raw-logit replay. Poor finite
TRAIN fit stays a valid negative with a trainability limitation.

Execution review confirms ten trainable new owners, thirty total
constructions, ten optimizers and 4000 updates, with owner and effective
optimizer guards. Reservation precedes formal logging; stale/preflight
skips cannot publish. Child logs close before hashing, process exit status
is verified, and protected final uncached rereads precede valid artifacts.
The all-wrong synthetic inventory and a conservative native-overhead
calculation fit the existing 6 MiB summary and 10 MiB console limits.

No registered C358 fit or registered-text neural inference, parent
scientific run, Q1 requalification or production mutation was performed
by these reviews. Native Windows runtime, physical read leases and the
retained local certificate are checked again at invocation. RSS remains
process-lifetime high water; this review establishes no per-arm peak RAM,
speed superiority, Gate F result or general language capability.


## C358 accepted consumer

2026-12-11 Japan time. **C358-R0 ACCEPTED VALID NEGATIVE.** This supersedes
the ACTIVE state in the historical preparation/review entries above.
The native execution is valid and all six scientific conditions fail.
The registered comparison is closed. No scientific experiment is ACTIVE
and C359 is not registered.

[Accepted result and exact metrics](experiment-ledger-addendum-c358-acceptance.md),
[post-C358 research decision](research-direction-after-c358.md).

| Identity | Verified value |
| --- | --- |
| Reviewed source | `a0f60832357f18a1eb2e4f12808110e07470a894` |
| Scientific execution HEAD | `65a72fea7afe257ddf3b48bb88da86f5f2ae6743` |
| Scientific execution tree | `59bc5f8d811e656a38295e2f3ef0248694fe44d0` |
| Log publication | `08b046ccbacb5fcb57b3e0c1bbe5f7c619de3c3a` |
| Native CRLF console SHA256 | `4d827668ed5039f24cd6563ee1fc5d6f4fb7876a6c88c2e738eb413d75c5a3f0` |
| Git LF console SHA256 | `49e36287d6e4e7ec93acb0f0e5bd87b11a94ec1c92894b98ad75806780f49067` |
| Execution summary SHA256 | `b973203606c377256b7d62d514608f6afdb4db848e4d9490c4b90608ffaaa6c7` |
| Execution envelope SHA256 | `90126e03a646cbc2539596c64763f3a1f1bc320aa296c1702eb361bde221937a` |
| Candidate SHA256 | `4576922ecc6955b67e261963fd5bf4e3a995757f0b503b012c17bc479558423a` |
| Context SHA256 | `cddc039c1ac5d22a1126b8283e9c7ff66d66f6591d914e4c4992cf7846b4de3d` |

The publication is the direct child of the execution HEAD and adds only
the two C358 public log files. Reconstructing uniform CRLF from the Git LF
console recovers the exact native 2329136 bytes and SHA256; the LF blob has
2328790 bytes. This is an accounted-for newline representation, not a
source/evidence repair.

All **221/221 current native tests** pass in seven module processes:
30, 37, 24, 18, 37, 24 and 51. Ordered planned, started and successful
test IDs agree; failures, errors, skips, expected failures and unexpected
successes are zero. Ordered-ID SHA256 remains
`8c1c2da679770cb6a79d185c5ee9d09b95c73693940d5796fb2fbdc5ceb6c076`.
Historical 7010 and shared 80 checks are reused Q1 evidence, not rerun tests.

All nine supervised children exit zero. The seven module receipts, nine
child CRLF logs, science receipt, independent-verifier receipt, candidate,
summary and envelope reconstruct to the published digests.
Both native lock probes pass. Final uncached reference reads are
21498/21498 for the independent verifier and 21500/21500 for the parent,
before the final source guard and valid summary/envelope publication.
Runtime identity has 18920 entries and SHA256
`15505b4d87633de82fafdb0889f50bed498031308e74a3fbbdd8f5e007af9122`.

The 2552 source pins match the execution Git tree: 2205 frozen, 344 controls,
three original unqualified consumers and 94 consumer pins. The 2205 frozen
paths consist of Q1's unchanged 2114 plus 91 explicit additions. All 2194
accepted C357 noncontrol blobs are unchanged. Reviewed source to activation
changes only README, authoritative handoff and this readiness control.
The two new acceptance/decision documents must be covered by explicit
ADDITIONS in any future qualified consumer; this documentation HEAD is
not a new C358 execution authorization.

Ten new owners, thirty total constructions, ten optimizers and 4000 updates
are accounted for. Surviving INITIAL weights are copied exactly before
either fit, with independent storage. Direct and final-JSON-reload each
have 180 forwards and 11520 decisions; decoded labels match exactly and
maximum raw-logit replay difference is zero. Inactive head coordinates
and unused routes remain unchanged. Saved-only verification has no model
construction or neural forward. No parent checkpoint, memory session or
memory write is used.

Three independent acceptance reviews pass:

| Review | Receipt bytes | SHA256 |
| --- | ---: | --- |
| Execution/proof: proof-audit.json | 1374 | `53a7f35c5dc080a8ab411120b2bef895d8b2c329fcc0b7ee82317e3d5cb2491d` |
| Scientific metrics: science-review.json | 6779 | `623059ba69f5c4aaa7d748995c6727d562439316feef4677b806ca1d17fcdc8b` |
| Source/claim boundary: source-review.json | 3568 | `00a2e7890efcc5879e36cd4285632e408cae84795cc604c40f10495d058ab8e5` |

The science review independently rendered 1152 data rows from source
constants, matched the registered cases hash, reconstructed all 11520
decisions from the complete public error inventory, and checked 72 metric
sets and the six deciding gates. Primary macro is full 2258/4800 versus
GRU-only 2505/4800, a difference of -247/4800; full has more false proposals,
fewer correct DO decisions and fewer correct contrast pairs. Only two of
five seeds are nonregressing. Full seed358004 has TRAIN macro 880/960,
below the fixed 912/960 threshold. The outcome is a valid negative with
a fixed-recipe trainability confound, not an invalid execution.

Remote review does not reread native raw learned states, raw logits,
complete loss traces, runtime/DLL bytes, read leases or the original attempt
marker. It reconstructs the published records and verifies the producer
and verifier source; those local bytes rely on the registered native proof.
The loss-decrease flags are digest-bound public claims; the failed TRAIN
macro alone establishes that gate's failure. Auxiliary mentioned-operation
accuracy was checked for pooling consistency, not raw-logit reconstruction.
No tests, neural inference, fitting, Q1 qualification or native scientific
replay were rerun for acceptance.

Full uses uncompressed HighPrecisionFixedRoutingCore, not
SharedBasisFixedRoutingCore. Parameter counts and compute differ.
The designed finite bilingual templates and repeated seeds do not establish
general language ability. Instrumented fixed-order CPU times are not an
isolated speed benchmark; cumulative process RSS is not per-arm RAM.
Gate F remains NOT PASSED. The typed, independently confirmed memory
reference remains; no production adoption or automatic write is authorized.
Retain the native C358 folder, attempt marker, Q1 and prior accepted evidence.

## C359 prepared consumer — 2026-12-11

**C359 PREPARED / NOT ACTIVE.** No registered scientific fit, neural evaluation
or result exists. The [preregistration](c359-causal-byte-baseline-preregistration.md),
[data contract](c359-data-contract.md) and
[execution contract](c359-execution-registration.md) define the first bounded
real-language causal-byte learning control after accepted C358.

The new model is a CPU float64 GRU baseline with 58499 parameters, not a
FOLD-core or Shared Basis comparison. Three seeds each have 512 updates,
an exact midpoint JSON continuation and fixed final-step selection.
All fitted states freeze before held-out evaluation. The separate saved
verifier rebuilds NLL from all local raw logits with no model or forward.

The 4721645-byte source archive was acquired once and verified during data
authoring. The prepared manifest is 263658 bytes with SHA256
`18bd139d355dffcdb056805b3b7933e34d678df00f073d270562719e5ff230b3`.
Original article splits, bounded prefixes, title removal, target alignment,
cross-split duplicate checks and source metadata are fixed. This is a data
preparation check, not a scientific or native runtime qualification result.
Dataset bodies stay ignored and local; software checks use invented examples.

Fifteen explicit new source/test/launcher/registration paths extend C358's
91 additions and two acceptance/decision documents. All 2210 accepted C358
noncontrol blobs remain unchanged. The planned qualified closure has 2571
tracked paths, 2222 frozen paths, 346 controls, three original unqualified
consumers and 111 consumer pins. Direct and lazy dependencies are protected.

The native operation performs bounded data preparation before its exclusive
scientific reservation. It reuses Q1's 7010 historical / 80 shared checks
and runs five current contract modules, one science process and one separate
saved verifier. Native runtime bytes, actual CPU/dtype ownership, current
source, all three prepared input files and complete saved outputs are checked.
Final uncached rereads precede valid summary/envelope publication.

Independent review of the re-fetched committed source is pending. Authoring
checks are not a substitute for that review or for native execution.


## C359 reviewed consumer — 2026-12-11

**C359 ACTIVE / NOT YET JUDGED.** This entry supersedes the historical
PREPARED state above. All post-authoring gates pass for the exact remote
source below; no C359 scientific result or native execution is asserted.

| Identity | Reviewed value |
| --- | --- |
| Re-fetched reviewed source HEAD | `9460e74c85dd53bc699f593cd509b3fda883650f` |
| Reviewed source tree | `65b2a143f147c3f8ebd3807156f86353b9c7a1b2` |
| Execution registration SHA256 | `cfcaede49d803d1f0d024368f9e00e62a5700032f40a2c77a2e313e66573b39b` |
| Scientific specification SHA256 | `4fe04d5a70c893d40f5a916c2391b00773b4f889af4d56540ba6dc416aa2afb7` |
| Prepared data manifest SHA256 | `18bd139d355dffcdb056805b3b7933e34d678df00f073d270562719e5ff230b3` |
| Ordered current test-ID SHA256 | `c37edea9b31952747a913f3ce41f87e56cc358a2afd68ae92e81a90ca3a11467` |

Three authoring-nonparticipant reviews read the actual re-fetched committed
files. Their final receipts bind the same HEAD/tree and contain no unresolved
blocking findings:

| Review | Receipt bytes | SHA256 |
| --- | ---: | --- |
| Execution/proof: proof-review.json | 24658 | `e0fa5eba2767093d845ea51de4aeacac7b5ca5f1537ef2ad1222d9bec437743f` |
| Scientific semantics: science-review.json | 8070 | `600aec19fd08df5f2df0de701d11be0e5776d5eba84b92aaf0067b12b4d36df4` |
| Data/source closure: source-review.json | 7047 | `f4bbe8b37d0ee8b997cb5f0ad8c34e472654ce54244214c45a7453c0480ff7f1` |

The science review found one prospective reporting mismatch: the initial
preregistration promised separately reported reload times, while the actual
producer times training updates, direct evaluation/writing/hashing and replay
forwards/comparison. Before activation, a documentation-only correction makes
checkpoint I/O and JSON read/restore explicitly included only in total native
science-phase time. Final HEAD above was independently re-reviewed; code,
tests, workload, gates and both specification/registration seals are unchanged.

The author integration check also caught duplicate optimizer post-hook
notifications when an outer native step guard wrapped PyTorch's existing
profile wrapper. The actual Adam update was single, but the redundant event
counter could corrupt continuation verification. The committed implementation
checks the real per-parameter Adam step scalars and records one completed
update. Synthetic outer-guard and fresh-object continuation tests cover it.

All **115/115 current software tests** pass in **five fresh processes** on
that exact reviewed remote HEAD, with planned/started/successful IDs identical
in order and zero failures, errors, skips, expected failures or unexpected
successes. The actual consumer loader and registration seal were checked
against the observed receipts:

| Actual module | Tests | Ordered-ID SHA256 |
| --- | ---: | --- |
| `tests_lm.test_v05_c359_wikitext_data` | 34 | `746b6c76118d067fcfa5b0f3d433b7616035e69af7f79239abdc4f13ffccab2b` |
| `tests_lm.test_v05_c359_causal_byte_baseline` | 19 | `87c70620ad8127006f427ade83aa3ae2d58e1bedf98adf2c3925deb6052678aa` |
| `tests_lm.test_v05_c359_causal_byte_science` | 16 | `ffe21bfe2b0e8eedf69e88c85120819a7ad37318a2dc2a03ee25ff4ecd2975e9` |
| `tests_lm.test_v05_c359_byte_evidence` | 19 | `557aa86dcc8de6dfc0cdca393a70c3511e4ed52e39d593f9254b5c4d667077de` |
| `tests_lm.test_v05_c359_execution` | 27 | `53ef70098b35e9c7a429792231784793591ad5e956ed0fa6a1bc2966d4968f43` |

The combined software receipt is 15084 bytes, SHA256
`64363a99e79fe665bbad47e1e76f1fe8c5fd246bee2ede78a4741eb9e8954e1c`.
These author checks use Linux/Python 3.12.16/Torch 2.10.0+cpu/NumPy 2.3.5,
not the native Windows qualification environment. Native execution runs the
same five current contract modules again under its own qualified runtime.
Historical 7010/shared 80 remain reused Q1 evidence, not executed tests here.

All 11 new Python files compile from UTF-8 bytes and Pyflakes reports no
findings. Static receipt SHA256:
`4f30948f201bf63e5759fdb2143492060a18d9c1b8167942e47e813aa3fc7ab9`.
Actual PowerShell 7.5.4 AST parsing of the new launcher, existing versioned
dispatcher and existing publisher has zero errors; parse receipt SHA256:
`543b42ec4a2d1a0371802de76f25711237717908b05cf15fe2ccd8e59c74baac`.
The proof reviewer additionally checked 23 invented proof cases (3 valid,
20 malformed cases rejected); these are not counted as native/current tests.

The source reviewer independently rebuilt 720 original articles, all 75600
cross-split source pairs, all 4352 selected-prefix pairs and every target/window
hash. The three prepared cache files are byte-identical to the author cache.
No registered corpus was used for model construction, fitting or neural
inference. Duplicate checks establish the registered mechanical criterion,
not general semantic independence; this corpus is bounded English only.

A separate disposable CRLF checkout matched 2102 Q1 frozen raw-byte entries
without changes; the remaining 12 were projected to their certificate-exact
LF bytes. It retained the same Git tree and clean tracked status, and passed
the actual source/accepted-parent guards. Loaded
repository module origins and lazy dependencies are all protected. The feature
closure is **2571 paths = 2222 frozen + 346 controls + 3 original consumers**,
with **108 additions and 111 explicit consumer pins**. All **2210 accepted
C358 noncontrol blobs** remain unchanged. PREPARED was correctly refused by
the actual active guard. No user's checkout or certificate was rewritten by
that projection; native runtime/DLL bytes and read leases remain invocation
checks.

The fixed scientific workload is three new 58499-parameter owners, three Adam
optimizers and 1536 actual updates. Nine total model constructions and 1806
neural forwards include INITIAL, FINAL and JSON reload replay. The fixed
sampler implies 1483008 byte targets, 702 EOS targets and 89154 padded positions
across 12288 training windows. Every FINAL state freezes before evaluation.
All 18 raw-logit files total 306125568 bytes and remain local. The independent
saved verifier reconstructs every NLL/gate without constructing a model or
running a neural forward.

Activation is limited to README, the authoritative handoff and this readiness
control. All fifteen reviewed new source/test/launcher/registration paths must
remain identical across the reviewed-source bridge. The qualified native
launcher prepares data before reserving one attempt, runs five test children,
one science child and one saved-verifier child, then completes protected final
uncached rereads before valid publication. Scientific PASS/valid FAIL/invalid
execution are still undecided. Gate F remains NOT PASSED; no core, Shared
Basis, broad language or automatic memory-write claim follows from readiness.


## C359 accepted consumer — 2026-12-11

**C359 ACCEPTED PASS.** This supersedes the historical ACTIVE state above.
The [acceptance addendum](experiment-ledger-addendum-c359-acceptance.md) fixes
the full metrics, identities, workload, EOS diagnostic and evidence limits.
Execution HEAD `cd75b6d27847f46c8f6abf08916a13caedcd9bc1` published at
`7507e869fa50b6942ebc41077b882b8d6337ff69`; only its two log files changed.
All three scientific conditions pass: each seed learns, pooled TEST improves
39.0471% over TRAIN-only unigram, and every seed beats the unigram.

Three independent acceptance audits have no blocking findings:

| Audit | Bytes | SHA256 |
| --- | ---: | --- |
| Public proof | 21754 | `58978c2cd25d5a351c3cf4d7fd80a825e4e2a9e56606aeb583f1b0855ac2bc9c` |
| Scientific arithmetic | 286982 | `5b3328d839ba828686a5845026acbdb300d2bffc21e3b8d2bb96807e1bba0c24` |
| Source and claim boundary | 30285 | `a37a670cc3adbd708da3517df8deedf404de32e32c22166f717a93755d4a8fcd` |

The proof audit reconstructs exact summary, envelope, candidate, full context,
five current-test receipts, all seven child logs, independent receipt,
science plan, artifact manifest and validation summary. Actual loader IDs
match all 115 registered/started/successful IDs; no bad counters occur. All
seven children exit zero. Public CRLF log hash and byte count match metadata.
The science receipt's exact payload is not publicly reconstructible because
its `seconds` field is unpublished; its hash is bound by the candidate and
native closed proof. Its 81852-byte inferred size is not a raw remote read.

The arithmetic audit reconstructs 336 public document rows in 21 metric
groups and all gates, and independently computes the unigram from an exact
hash-matching author cache. Native raw learned states, checkpoints, losses,
logits, runtime binaries, Win32 leases and attempt reservation were not
remotely reopened. No real neural rerun, test rerun or Q1 qualification is
claimed by acceptance. Historical 7010/shared 80 remain reused evidence.

Both native lock probes pass. Independent final rereads cover 21537/21537
paths; parent covers 21539/21539. The difference is exactly the independent
receipt and its log, 4272 bytes. Source closure remains 2571 paths, 2222 frozen,
346 controls, three original consumers, 108 additions and 111 pins. All
2210 accepted C358 noncontrol blobs remain identical. Q1 CRLF projection
matches 2102 entries and the remaining 12 match LF certificate bytes.

All nine final split replays match labels and raw hashes with zero drift.
C359 is a bounded English byte-learning baseline, not a core/Shared Basis
comparison. EOS loss worsens from INITIAL and is explicitly nondeciding.
Gate F is not passed. Retain native C359 folder, marker and complete local
artifacts. The next fixed-core comparison is a separate design decision;
this acceptance commit activates no experiment.


## C360 prepared consumer — 2026-12-11

**C360 PREPARED / NOT ACTIVE.** No scientific fit, neural evaluation or result
exists. The [preregistration](c360-causal-byte-core-preregistration.md),
[data contract](c360-data-contract.md) and
[execution registration](c360-execution-registration.md) fix a three-arm
causal-byte comparison after accepted C359. The 15 additive paths preserve
all2227 accepted C359 noncontrol blobs. The planned closure is2590 tracked
paths,2239 frozen,348 controls,3 original consumers,125 additions and128 pins.

The three arms are gru64/core64/gru88, with58499/91971/93011 parameters.
Three seeds use nine independent512-update fits, paired windows, candidate/
base initial backbone equality, rotated fit order and all final states frozen
before evaluation. The new primary TEST block excludes all16 exposed C359
TEST articles. Mechanical author preparation yields the fixed302128-byte
manifest SHA256
`715268f2866d3e05183b160efb351e0edfcc375accdca2f02e249ed1d4770f21`.
It does not constitute native qualification or neural evaluation.

The science specification SHA256 is
`97583f0af3334caacb2047c5a8e87655c79f1d7c0a6a189252b349442cd9982d`;
execution registration SHA256 is
`235be4b76b1c86fcf8de2333b46490ba5722ca644a26a4b5271a6ff9a623bfc7`.
Actual model/optimizer/core counters, complete raw logits, separate saved
reconstruction, seven child processes, protected byte leases and final
uncached rereads retain the prior execution guarantees. Publishing the full
science receipt including duration makes that canonical record reconstructible
from public output. Raw weights/checkpoints/logits remain local.

Selected current tests use only invented fixtures. Q1 historical7010/shared80
are reused, not rerun. Independent reviews and selected software verification
of the re-fetched committed source are pending. PREPARED is correctly nonactive;
only the three mutable controls may activate after review. Gate F remains
NOT PASSED. A valid quality result will be reported with measured cost and
will not establish Shared Basis, broad language or memory mutation authority.


## C360 reviewed consumer — 2026-12-11

**C360 ACTIVE / NOT YET JUDGED.** This supersedes the historical PREPARED state
above. All post-authoring gates pass for the final remote source below.
No registered-corpus scientific fit, neural evaluation or native C360 result
is asserted. Native execution still checks the qualified Windows runtime.

| Identity | Reviewed value |
| --- | --- |
| Re-fetched reviewed source HEAD | `60687c73124954fc52642736ddef195ff8db39f5` |
| Reviewed source tree | `90fc2ace3782bfdbf202aaa268aba47c1db1c310` |
| Registration SHA256 | `235be4b76b1c86fcf8de2333b46490ba5722ca644a26a4b5271a6ff9a623bfc7` |
| Science specification SHA256 | `97583f0af3334caacb2047c5a8e87655c79f1d7c0a6a189252b349442cd9982d` |
| Prepared data manifest SHA256 | `715268f2866d3e05183b160efb351e0edfcc375accdca2f02e249ed1d4770f21` |
| Ordered current test-ID SHA256 | `a1ce965d7ff095780903af01cc0d1e44eda423bd1f90b5494f5c41da1de97975` |

Three authoring-nonparticipant reviewers inspected the actual re-fetched
committed bytes. Their final receipts bind the same HEAD/tree and have no
unresolved blocking finding:

| Review | Receipt bytes | SHA256 |
| --- | ---: | --- |
| Execution and public proof | 27179 | `6cb6a372e1dab48b2d9af7a95f78e9e9ee0edfc912cf1e01a050b84465a4a551` |
| Scientific semantics | 13759 | `49d3d5fd9fe519db8189c3a83ac5b2acbca3034a6d40bbaaf1104442c8b94e39` |
| Data and source closure | 11285 | `26eb0603b1b51d0204d4a3d0b9b03c8db4d44e5721915f8b7dd44a17705e9d3e` |

The proof reviewer independently checks 59 invented execution/proof cases,
including malformed receipt/marker/runtime/PID/work claims and injected final
uncached-reread failures. Failed parent reread leaves no final summary/envelope;
failed verifier reread leaves no PASS receipt. The science reviewer checks
22 scientific/source semantics, 128 independent nine-owner gate scenarios,
four independent logaddexp/byte-EOS examples and 18 semantic corruptions.
These separate review checks are not counted as native/current software tests.

Three review findings were resolved before activation. First, the complete
1536 MiB output bound now includes manifest and summary along with all 67
payloads, with exact-boundary/one-byte-over tests. Second, documents state
actual sequential verifier/parent leases and RSS sampling before saved-only
reconstruction; they do not promise a complete science/verifier RSS peak.
Third, a deterministic invented relay probe demonstrated that a parent
heartbeat could split a long child JSON record. The C360 child now emits only
a compact canonical receipt byte-count/hash marker. After the child relay
closes and closed-proof validation succeeds, the parent emits the sole full
`c360_science_receipt_record`. The complete receipt, including its duration,
remains publicly reconstructible. Child/proof failures emit no full record.
Immutable shared helpers were not changed. Scientific recipes, data selection,
gates and specification/registration seals remain unchanged across these fixes.

All **156/156 current software tests** pass in **five fresh processes** on
this exact final HEAD, with planned/started/success IDs equal in order and
zero failures, errors, skips, expected failures or unexpected successes:

| Actual module | Tests | Ordered-ID SHA256 |
| --- | ---: | --- |
| `tests_lm.test_v05_c360_wikitext_data` | 44 | `d3f5c7aa09247116c345283a9f5d1bc9badbd6970f43b8271db34bd717f83482` |
| `tests_lm.test_v05_c360_causal_byte_core` | 29 | `cf2bbe94c5fddcdd6c3a4005f43b91e190959bce81b5552a5a24f116bc224aac` |
| `tests_lm.test_v05_c360_causal_byte_science` | 20 | `4775926d09af67256b12b78f93e90c323bf58cb6b3efbb453e82c53147c6eb69` |
| `tests_lm.test_v05_c360_core_evidence` | 28 | `7c0e6abff61e0589c0a127df00eeede20c749e5ca3d593f24831578a4ab05955` |
| `tests_lm.test_v05_c360_execution` | 35 | `3343ce9e6605f800d5be5d2ffacbb7fc0aeef8baebbe81335528628cc5ca6df7` |

Combined software receipt: 20185 bytes, SHA256
`bc51a5bb70e88935dc8ed37499da7837c0aee20f5e8d349edd9164a2f59cd21d`.
Actual consumer loader and registration seal match those observed receipts.
The author environment is Linux/Python 3.12.16/Torch 2.10.0+cpu/NumPy 2.3.5,
not native Windows qualification. Native runs the same current modules again.
Historical 7010/shared 80 remain reused Q1 evidence.

All 11 new Python files pass strict UTF-8, compilation and Pyflakes with zero
findings. Static receipt SHA256:
`5879cd39b2e0f61233171dae72086c3b1d0220dbde9e653dcdbf3102567443a4`.
Actual PowerShell 7.5.4 AST parsing of new launcher, existing dispatcher and
publisher has zero errors. Parse receipt SHA256:
`1d870fe3e8b27c62e5c88886763feda538086217e1d0fef2ab592a769d76e0ac`.

The source reviewer independently reconstructs all 720 original articles,
75600 source pairs, 4352 selected-prefix pairs and all target/window hashes.
All three prepared files match the author cache byte-for-byte. C359's exact
16 observed TEST IDs equal ranks0:16; C360 uses ranks16:32 with zero overlap.
TRAIN, DEV and TRAIN_PROBE bytes are unchanged apart from collection IDs.
No registered-corpus model was constructed, fitted or run forward in review.
Exact/near-duplicate criteria do not establish general semantic independence.

A disposable source projection matches 2102 Q1 frozen entries under CRLF,
with the remaining 12 matching certificate-exact LF bytes. The index tree
and tracked status remain unchanged. The actual source reuse, accepted-parent,
registration, direct-input and tree guards pass, and PREPARED is correctly
refused by the active guard. No native user checkout or certificate is changed.
All loaded repository origins and direct/lazy dependencies are protected,
including immutable core and inherited C359 parsing helpers. Closure is
**2590 paths = 2239 frozen + 348 controls + 3 original consumers**, with
**125 additions and 128 explicit pins**. All **2227 accepted C359 noncontrol
blobs** remain unchanged. Native runtime/DLL bytes and Win32 leases remain
invocation checks.

The fixed workload is nine new owners, nine optimizers and 4608 updates;
27 constructions and 5418 total neural forwards include INITIAL, FINAL and
replay. Actual immutable-core calls total 3612. The paired sampler implies
4441344 byte targets, 2166 EOS targets and 275082 padded positions across
36864 training windows. All nine FINAL states freeze before evaluation.
The 54 raw-logit files total 918376704 bytes and stay local. The independent
saved verifier performs no model construction or forward.

Activation changes only README, the authoritative handoff and this readiness
control. All 15 reviewed implementation/test/launcher/registration paths remain
identical through the reviewed-source bridge. Bounded data preparation precedes
exclusive attempt reservation; seven native child processes and final protected
uncached rereads precede valid publication. Retain all native evidence and
attempt markers. Scientific PASS, valid FAIL and invalid execution are still
undecided. Gate F remains NOT PASSED; no Shared Basis, broad language,
production adoption or automatic memory-write authority follows from readiness.


## C360 accepted consumer — 2026-12-12

**C360 ACCEPTED VALID NEGATIVE.** This supersedes the historical ACTIVE state
above. The [acceptance addendum](experiment-ledger-addendum-c360-acceptance.md)
fixes metrics, identities, resource scopes and evidence limits. Scientific
execution HEAD `5b8c7dc9f8aa53e3dabfd86b0c2e53d53e892e1a` published at
`93d333981392096de44eab7ae79cdcc75dcf5535`; only the two C360 log files changed.
Three of four scientific conditions pass. Core pooled TEST byte NLL improves
3.2452987298% over gru64 and 0.2264608663% over gru88; the registered 1% minimum
over both controls is not met. The fixed comparison is closed.

Three independent acceptance audits pass with no blocking findings:

| Audit | Receipt bytes | SHA256 |
| --- | ---: | --- |
| Public execution proof, 68 checks | 9375 | `bb4fa6c5754d17918c3d860139b60bc0552cdbab034df137f5304bfb691193ce` |
| Scientific arithmetic, 29 grouped checks | 13343 | `57959356218cd750ebae86ac91e9efe356fac7bf46d5792c5eb3fb8c58357a61` |
| Source and claim boundary, 22 checks | 30207 | `25998fa529af3b13eb7deddf8373caed6eafe974be0fa00b84d12dffd2e0ea47` |

The arithmetic audit reconstructs 57 public metric blocks and 912 document
records, with maximum aggregate NLL-sum difference 7.275957614183426e-12.
It independently reproduces all four gates, the SHA-based training sampler,
all 22 work fields, 27 replay descriptors and all science output byte totals.
The public unigram aggregates were checked; its counts were not independently
recomputed from the unavailable native corpus during this acceptance.

The proof audit reconstructs the exact summary, envelope, candidate,
3394831-byte complete context, 228846-byte full science receipt including its
`seconds` field, independent receipt, five test receipts and all seven
process-local child logs. The full science receipt is emitted exactly once
after child exit. Actual loader enumeration matches all 156 ordered test IDs;
it does not rerun the tests. This C360 publication contains the full science
receipt, unlike the partial public receipt boundary of C359.

Both native lease probes pass. Independent final uncached rereads cover
21598 files / 4768112020 bytes; parent closure covers
21600 files / 4768116009 bytes. The two-file, 3989-byte difference equals
the independent receipt and log. Final parent closure precedes the valid
summary/envelope and terminal valid status. Source reconstruction reproduces
all three native aggregate hashes, preserving Q1 descriptors and the
historical LF baseline metadata exception.

Execution source closure contains 2590 paths: 2239 frozen, 348 controls and
three original consumers. All 2227 accepted C359 noncontrol blobs remain
unchanged. There are 125 additions and 128 explicit pins; conservative
static/lazy traversal covers 38 protected local Python modules with no
unprotected deciding dependency. Q1 runtime metadata has 18920 logical
entries / 18919 unique paths and the qualified runtime identity remains
`15505b4d87633de82fafdb0889f50bed498031308e74a3fbbdd8f5e007af9122`.

All 156 current native checks pass in five fresh modules (44/29/20/28/35)
with exact planned/started/success IDs and zero bad counters. All seven
supervised children exit zero. Historical 7010/shared 80 remain reused
qualification evidence. The saved verifier constructs no models and performs
no neural forwards. All 27 FINAL replay raw hashes, labels and saved states
match with zero logit drift. No scientific model, native test or Q1
qualification is rerun for acceptance.

The 69 local scientific outputs total 996018963 bytes, including 918376704
raw-logit bytes, below the 1536 MiB bound. Mean update-loop seconds are
32.478485 / 46.549628 / 36.195437 for gru64 / core64 / gru88. The core costs
28.6063% more update time than the capacity control in this CPU float64 run.
Cumulative RSS does not support per-arm memory comparisons. GPU execution,
compression, structural growth, Gate F and production adoption remain
unestablished. Native tensors/raw logits/runtime binaries/lease behavior and
the marker were not independently reopened remotely; their reviewed native
closed proof is explicitly the acceptance boundary.

Retain the complete C360 native folder and attempt marker specified in the
addendum, Q1 and all earlier accepted/invalid evidence. No scientific
experiment is active and no new C is registered by this acceptance.


## C361 accepted consumer — 2026-12-12

**C361-R2 ACCEPTED PASS (FROZEN NUMERICAL COMPATIBILITY).** Stage
**V5-F-FROZEN-PRECISION-RUNTIME**. This supersedes R2's activation/recovery
state; R0 and R1 remain invalid historical attempts. The unchanged scientific
specification is C361-R0. The [acceptance addendum](experiment-ledger-addendum-c361-acceptance.md)
records identities, complete deciding tables and inference/resource limits.
The frozen comparison is closed; this acceptance registers no new C.

| Evidence | Identity |
| --- | --- |
| Independently reviewed R2 source | `f2cdc5caf836b65aba784d7fcd9ad93da1af82ba` |
| Reviewed source tree | `da49ed9d092f05a47b25228207446d235779c522` |
| Native scientific execution | `10e520f75809e8247fe29eeaf43a483dfae1fbff` |
| Immutable publication | `5dc408b1a61682cb31d4c6577502dc4d4b54e6ba` |
| Native console bytes / SHA256 | 615476 / `7a4526f9c2d022df3356d4ae9783043b8cd17d3cb06c20f92560d97eb6d08f08` |
| Canonical execution summary SHA256 | `b7d97f8c2c68af14ae995350752c6bef481dc737908d1c70e4144523fb4dd0b3` |
| R2 registration SHA256 | `1bd5a9452660a7be2eef4c25bfd8dda0b7532d0a9176c064ab8671993092d921` |
| Unchanged scientific specification SHA256 | `450412ee1dd7b8cc43ca55581c027cde6b238c121fbe3a0cbab3b871306cd070` |

The source-to-execution bridge changes only mutable handoff. Execution-to-
publication changes only C361 latest.log/latest.json. Independent review retains
the 2624-path source closure: 2269 frozen files, 352 controls and three original
consumers, with 155 additions / 158 explicit pins. All 2114 Q1 frozen blobs
remain unchanged. Both failed-attempt lineages are preserved and authenticated.

Two independent public-evidence audits pass with no remaining blocker:

| Audit | Bytes | SHA256 |
| --- | ---: | --- |
| Execution/protection closure | 21330 | `9b79a3b61adc4e3a09aa83e8c50a5d39ec8aa3c71795e791f744581d5ca8ac57` |
| Numerical/resource reconstruction | 103257 | `2231b9ae53996c50e42353433bbd01e47dfcad0334961e63419a76c685ae71c5` |

All **113 current native tests** pass in 11 fresh modules, counts
5/4/8/14/22/9/11/6/13/10/11. Registered, started and successful ID sequences
are identical, with zero failures, errors, skips, expected failures and
unexpected successes. All **49 worker proofs and exit-code-0 records** reconcile:
11 test modules, one protected GPU prerequisite, 36 jobs and one saved verifier.
Native venv redirected-child PID relationships are authenticated. Reconstruction
of all child logs, removing 63 inserted parent heartbeats, reproduces worker-log
descriptors, complete candidate SHA256 and verifier console/proof identities.

All three native lease probes pass. GPU prerequisite discovery has 9 forwards /
6 core calls / 9 constructions; its separate protected phase has 21 / 14 / 9.
The 140-image loaded-runtime inventory is sealed and all 36 jobs report the
same observed inventory. GPU final uncached rereads cover 140 files, saved
verifier closure 21833 and parent closure 21838. CPU jobs leave the cuDNN
version field null/unqueried; GPU jobs query it after explicit initialization.
The parent holds the comparison-details output before its final closure.

The numerical auditor reconstructs all 36 resource rows from job receipts,
matches all 36 cold/replay hash pairs and all 36 CPU64 raw outputs against the
nine C360 accepted parent descriptors. All 81 comparison identities and their
order match the fixed specification; reported metric gates pass on independent
arithmetic. All mixed/absolute violation counts, argmax flips and replay drift
are zero. The all-empty flip-detail artifact can be reconstructed exactly:
12953 bytes, SHA256
`98dee19568d5c3ae1a9d5bd58632f7ce3a42c766b6c14c803081adf357ff1904`.

The learned measurement has 36 jobs, 324 passes, 3240 forwards, 2160 core calls
and zero training updates. Its 108 output payloads total 918601299 bytes.
The saved verifier constructs no model and performs no forward. The native
summary is valid PASS, not just successful log transport or software checks.
The 7010 historical / 80 shared Q1 tests remain reused evidence; C361 does not
qualify every Q1 path on GPU. R2 reran its own registered 113 tests without
reusing R0's successful modules as current evidence.

This acceptance independently authenticates public bytes, hashes, complete
record bindings, reported numerical arithmetic and the native closure source.
It does not reopen native raw logits, checkpoints, contexts, runtime files or
leases and does not claim an independent remote neural replay. Raw numerical
recomputation belongs to the recorded native saved verifier. The fixed TEST
data are already exposed; no new unseen-quality or GPU-training result follows.

Retain the complete R2 native folder and marker in the acceptance addendum,
both earlier invalid attempts, C360 parent artifacts, Q1 and accepted sources.
The result supports a bounded inference reference and the measured distinction
between first-complete-pass and preloaded repeated execution. Gate F remains
NOT PASSED, C351 remains deferred and the fixed core is not adopted as default.

## C362 prepared consumer — 2026-12-13

**PREPARED / NOT ACTIVE; scientific result NOT JUDGED.** C361's R2 frozen
numerical result is already accepted. Its published bytes and the three inherited
prepared corpus descriptors were authenticated again during this preparation.
No accepted C360/C361 source, test, metric, threshold, log or raw artifact changed.

C362 asks about a two-route Shared Basis parameterization in a fixed causal-byte
training pilot on TRAIN and known DEV. The new model, producer, saved-only
verifier, execution coordinator and PowerShell entry point are complete.
The [preregistration](c362-shared-basis-byte-preregistration.md),
[execution contract](c362-execution-registration.md), and exact JSON registration
keep scientific criteria, input identities, work budget and result scope fixed.

Author Python3.12.16 / Torch2.10.0+cpu / NumPy2.3.5 ran **56 tests in four modules,
all PASS, 22.345 seconds**: owner24, science8, saved evidence12, execution12.
The full fixture pipeline uses invented text and shortened explicit fixture
budgets. It checks paired initial functions, both active routes, full gradients,
same-owner midpoint reload, fresh replay, actual saved raw logits and stable
saved-only reconstruction. Independently manufactured payloads test valid
negative results and corrupt evidence without invoking the producer or Torch.
The execution tests also exercise a real native-shaped Shared owner and Adam
on two synthetic updates with a test-only shortened midpoint, verifying that
the ownership guards survive JSON checkpoint reload. None fits or evaluates
the registered corpus. Nine new Python files have no pyflakes findings.

Author PowerShell7.5.4 parsed the new C362 launcher, unchanged dispatcher v2 and
unchanged publisher: three AST checks PASS. Full native leases, qualified
Windows runtime, registered corpus learning, resource measurements and the
fresh saved-verifier process remain for the single native invocation.

The canonical execution registration SHA256 is
`227a75c01bd73e7812eb977a4ca3a90c8cee65a38893df31f3ece1cc4d232052`;
scientific specification SHA256 is
`877dec7dbc731a337de9fbddea85f8e418d52f4c7934f473299f01ba85eeebd9`.
The registration enumerates56 exact current test IDs,15 new paths and174
cumulative additions beyond the2114 frozen Q1 paths. The three original Q1
unqualified consumers are pinned explicitly as well. The new invocation holds
all tracked deciding dependencies, including lazy C359/C360 data helpers, plus
qualified runtime, native inputs, proof and output bytes. Historical7010/shared80
remain reused Q1 evidence and add no newly executed tests.

Independent post-authoring review must use the exact committed remote source.
Activation occurs only in a later control-document commit after review PASS;
the immutable scientific source remains byte-identical across that transition.
No native C362 command has been issued or executed during preparation. The
authoritative current review/activation identity is in Formal state of the
handoff; this section retains the prepared-state verification boundary.

## C362 independent source review and activation — 2026-12-13

**Post-authoring review PASS; C362 ACTIVE / NOT YET JUDGED.**
Final reviewed source HEAD `46afb3d9958dbf41299978845b19293867b081ca`,
tree `a2f4626563ca1b81a08a1b4a3df3d380d4dd74c1`.
The implementation was published first at
`824bf738f60783faaf2eb4c80cd998aba995ba20`, tree
`e9b4258928cc4ce991786afb75e8103066750750`. The subsequent review clarification
changes only one preregistration paragraph: the numerical reconstruction module
is Torch-independent; its worker uses Torch for runtime authentication and API
denial guards, with zero model construction/training/forward. All2642 other
blobs, code, tests, registration and scientific criteria are unchanged. Each
reviewer retrieved the final remote change before extending their PASS.

Three complementary independent audits cover the complete scientific and native
execution preparation. Each excludes the reviewer's own authored files:

| Independent scope | Executed invented-fixture checks | Outcome |
| --- | --- | --- |
| Model, pure contract, producer, saved evidence, scientific registration | Model24 + science8 + evidence12 =44,22.274 seconds;7 Python files pyflakes0 | PASS |
| Model, producer, coordinator, launcher, source/input/proof/lease closure | Model24 + science8 + execution12 =44,4.104 seconds;7 Python files pyflakes0;3 PowerShell AST checks | PASS |
| Producer, evidence, coordinator/launcher, fixed contract and source/runtime/proof transport | Science8 + evidence12 + execution12 =32 in separate processes;7 Python files pyflakes0;3 PowerShell AST checks | PASS |

The overlapping reviewer checks are not added to the registered current56
native tests. No reviewer ran the registered corpus fit. Source audit verified
all2276 noncontrol anchor blobs, Q1 frozen2114 and original consumer3 unchanged,
174 exact cumulative additions,177 explicit consumer pins,15 new paths, and the
actual24/8/12/12 loader ID sequences. Direct and lazy repository dependencies
remain covered by the full current source inventory. No undefined Python names
or mistaken source-string/count assertions were found in reviewed files.

The Q1 certificate was independently reconstructed from its public record:
4509070 canonical bytes with the accepted SHA256. Actual `accepted_parent()`
authenticates C361's public log/metadata, exact native615476-byte log, summary,
execution identity and the three prepared-input descriptor identities. Actual
native data/cache/runtime files were not available to these remote audits; the
one native invocation authenticates them currently under leases.

The audits confirm paired initial functions, independent ownership, both
routes, complete Adam updates, same-owner midpoint reload, six fresh FINAL
replays and same-trained-owner GEMM checks. Saved numerical conditions are
execution requirements; a miss of one of the three scientific gates is a
valid FAIL with normal publication. Module/output/verifier failures cannot emit
a valid completion. Parent and fresh verifier close their held-file final
rereads before valid summary. Preflight skips occur before logging/publication,
and a preserved attempt blocks automatic retry.

The third audit additionally transported a split-written200041-byte UTF-8 JSON
with Japanese text, emoji and explicit CRLF through the actual author PowerShell
pipeline/Tee while simulating the parent Windows newline translation. Heartbeats
did not split or change the one JSON record; one extra blank line was harmless.
This checks the recorded text-transport mechanism, not Windows native execution.

The prepared source's unchanged dispatcher was also run in author PowerShell
7.5.4: `ACTIVE_EXPERIMENT_UNRESOLVED / matches=0`, `experiment_executed=False`,
`execution_log_publish_attempted=False`, exit0. This establishes its prepared
state stop boundary only. The present activation edits mutable control documents
only; noncontrol equality to the independently reviewed source is mandatory.
Windows native execution and C362 scientific results remain NOT JUDGED.

## C362 accepted consumer — 2026-12-13

**ACCEPTED PASS within the fixed TRAIN/known-DEV pilot; native execution valid.**
Execution084e25ccf46c39ec4bec99316f7d835a34e78e52, publication
1a3427aa60d3db633cc3fbeff96db53a76200374 (sole parent=execution, two log files).
The [acceptance record](experiment-ledger-addendum-c362-acceptance.md) retains
exact identities, numerical/resource tables and public-audit limits.

All56 current native tests in four fresh modules pass with exact registered,
started and successful IDs and zero bad counters. All six children exit0 with
valid launcher/worker-parent relationships. Native lock probes2/2 pass;
verifier21635/parent21639 complete final uncached rereads before valid summary.
The preserved Q1 frozen2114/consumer3 source blobs and174 registered additions
remain intact. Historical7010/shared80 are reused, not repeated qualification.

Two independent public audits reconstruct the681901-byte native console and its
SHA f05537d121a7a3ae1a48c79915fcc17f10e9f08ecd7331b943c6f0085f20daeb.
All six child logs, worker-proof canonical hashes, candidate d61724f85bef8a804bcf4cb73556f94e71a4468c3f8a44a71a184e9712255fcd,
receipt709c9b988f6e9917b9eba931325eef020a75ca1bef3c143b317a1cb69900a1bd,
and execution summaryf2ceef9d0f0cbca31c501ddcaeb49d24f19973824b441dd9932b8aebca88380e
are independently reconstructed. Scientific summary and672 article metric rows
reproduce all seed/pooled/gate/resource arithmetic. Native raw logits/weights,
complete context bytes and runtime files were not remotely re-read; their
recorded native verifier/source/runtime/input bindings are authenticated.

Three prospective gates pass: all six learn (minimum improvement3.897086),
parameter ratio0.8916402, DEV loss ratio1.0036592. All24 numerical comparisons
pass, with initial/replay differences0, GEMM maximum8.8818e-15, and zero argmax
flips. Scientific work is12 owners/6 optimizers/3072 updates/3492 forwards/
6984 core calls. No learned parent/TEST neural evaluation/memory session is used.
No speed, unseen-quality, GPU-training, production-adoption or Gate F claim follows.
The C362 comparison is closed; the next concrete work is prepared separately.

## C363 reviewed frozen-parent consumer — 2026-12-13

C362 acceptance6c308c1a339c86028aec97a2543109b250b02f9d is the unchanged source
anchor. This section records the historical source review and activation; native
acceptance is recorded in the following section. Exact scientific
contract is in c363-frozen-shared-basis-test-preregistration.md and machine
registration in c363-execution-registration.json.

Registration SHA256dbfee247ab60c41d487f4d3bfbef9882a831f3538a9a5aa193d882cd2ec7a9a8;
scientific specification SHA2563c38781978c9345b0597ec2b72982bdfd792f957048997332585c166bbcaa29d.
There are54 current tests across4 modules (14/10/14/16),190 cumulative additive
source paths and193 consumer pins including Q1's3 preserved nonbaseline paths.
Q1's2114 frozen source paths and7010 historical/80 shared test evidence remain
unchanged. Accepted C362's56 tests are parent evidence, not current work.

The registered inputs are the original archive and exact C362 models/receipt.
Input loader selects FINAL6 after512 updates, authenticating both raw parent
files before parsing either. Midpoint checkpoints and replacement fits are
not inputs. It enforces original writer order, complete float64 state schema,
finite values and exact state digests. C362's public receipt was mechanically
parsed successfully in authoring; actual native parent weight bytes remain on
the user's machine and have not been opened in authoring.

The implemented dataset builder mechanically reconstructs all28 unscored TEST
articles,14336 byte targets/28 EOS/140 windows/18 batches, with all fixed hashes
matching. Full-source75600 and selected-prefix6080 cross-split duplicate pairs
pass. Native dataset binding0a0b3fdaaff43c203df5f1f81e9af7272366096d464c0522e413e56624b81311.
That author work imports no Torch and performs no neural evaluation.

Invented fixtures cover full producer and independently built saved bytes,
PRIMARY6/fresh REPLAY6, twelve restores, exact state invariance, zero fit,
all raw classes/target order, valid gate FAIL closure, malformed input/raw/
owner/work/receipt rejection, fresh saved verifier ordering, no retry, proof
transport and PowerShell parsing. Author runtime is Linux/Python3.12.16/
Torch2.10.0+cpu/NumPy2.3.5; it does not qualify Windows execution.

The aggregate author run completes all54 registered tests in6.338s with zero
failures/errors/skips. UTF-8/NUL/AST/compile checks pass for all9 new Python
files. PowerShell7.5.4 parses the new launcher and its non-Windows guard skips
without scientific execution or publication. Registration and real-loader ID
matching pass; accepted parent public bytes/summary/receipt are authenticated.

Independent post-authoring review is PASS on exact remote-fetched source
08073228a4016c37cae93967a2bba1a632718945,
treef73c8408e379ead10c9c1989dd157ca96ae8eede. This activation changes controls
only; source, tests, registration and scientific conditions remain identical. The native launcher will perform its own current checks,
full frozen measurement, independent saved-only verification and publication
in a single invocation. Gate F and production adoption remain unapproved.


### Independent review record and resolved finding

Initial complete source publicationcad74ff5e8cba95e02041621ef75e823b663d722 was
retrieved into three separate review checkouts. Reviewers inspected code they
did not author: producer/saved evidence/science contract, input/execution/PS,
and data/parent/source closure/documentation. Their overlapping suites cover
all54 current IDs; overlapping test runs are not added as extra test cases.

The closure review found that two test subprocesses used plain Python -c and
could inherit outside paths or cached bytecode. The fix publication0807322
changes only three current test files: both import/saved-only subprocesses now
use-I/-B/fresh unused-X pycache_prefix, explicit repository argv/cwd and child
flag assertions; the transport fixture also uses a fresh prefix. No measured
condition, parent/data pin, production source, registration or test ID changed.
All reviewers re-fetched the fixed remote bytes. The final input14+execution16+
changed evidence1 run passes31/31 in5.235s; the independent closure reviewer also
reruns the two flagged tests successfully. Unchanged science10/evidence14
previously passed24/24 on byte-identical production/helper code. All9 Python
files have zero pyflakes findings; launcher/dispatcher/publisher ASTs pass.

Final remote review confirms2661 tracked blobs, unchanged Q1 frozen2114,
190 exact cumulative additions and193 consumer pins. Direct/lazy dependencies,
including the locked hash implementation, are covered. Public C362 identities,
original archive bytes, exact28-article reconstruction, full/prefix duplicate
audits, writer-specific FINAL selection, CPU64/inference/no-fit semantics,
raw/authentication/numerical verification, valid FAIL closure and proof/PID/
read-lease/last-reread ordering all pass review. No unresolved blocking findings.

At source-review time the scientific C363 status was NOT JUDGED. Native
Windows/Q1 execution, real C362 FINAL weights and registered TEST neural
evaluation were not run by the author/reviewers. The subsequent native
completion and independent public acceptance are recorded below.


## C363 accepted consumer — 2026-12-13

**ACCEPTED PASS within the fixed pooled frozen-parent byte-loss margin.** Native
execution4ed42fe142c8d253b6d89722235f7039643afa76 is valid; publication
34ceefc296f53eb0eda1eeb58f4ebd024303564f has that sole parent and changes only
C363 latest.log/latest.json. The [acceptance record](experiment-ledger-addendum-c363-acceptance.md)
contains complete numerical/resource tables, evidence identities and limits.

All54 current native IDs (14/10/14/16) exactly match planned/started/successful
ordered IDs with no bad counters. All six children exit0 with valid PID/parent,
HEAD/context/runtime bindings and canonical proofs. Both lock probes pass.
Verifier21616/parent21620 final uncached rereads complete before valid summary.
Q1 frozen2114 and original consumer3 remain unchanged, with190 exact cumulative
additions and193 consumer pins. Historical7010/shared80 remain reused evidence.

Two independent public-evidence audits reconstruct the406299-byte native
console, SHA256bc667dbe5b1436e0a7a81d6782358cd130ced5a27f8baa58d5ebe9eaa0fd36eb,
all six child logs, candidate and saved-verifier proof/log, and all eight science
JSONs with matching sizes/digests. Receipt SHA256
90c0a90cc6add1c3c6ed10441675bd53288392684bb6e6d88c1ebb0f1f45a2e9;
execution summarye873798836268371d1b31f19e18842a09a3ea05d730244553acb391a92e3b3b4.
All336 article-stage metrics reproduce pooled/seed/resource arithmetic. Native
raw logits, learned states, runtime file bytes covered by18920 descriptors and
full context were not remotely reopened. Their native saved-verifier/source/runtime/input proof is
authenticated; remote arithmetic is independently checked.

The sole pooled gate passes at1.0079521296923843 <=1.01. All three Shared seed
losses are higher; seed362003 has1.049871% higher loss, so this is not an
all-seed1% result. Seed-averaged loss rises on26/28 articles. Six fresh replay
comparisons have zero drift/flips and all restored parent states remain exact.
Twelve constructions/restores,216 forwards/432 core calls, zero training,
357355888 bytes across20 science files agree. Twenty-eight TEST articles now
exhaust the original60-article TEST population together with C359/C360.

C362–C363's fixed comparison is closed. No standard Shared adoption, inference
speed gain, GPU training, statistical noninferiority or Gate F claim follows.
The next actual deliverable is a reusable opt-in typed FINAL loader and bounded
text-scoring facade, prepared and reviewed separately from this acceptance.
No C364 or software-only native handoff is registered by acceptance.


## Learned byte reference author preparation after C363 — 2026-12-13

C363 acceptance0fa01052768e3dc5dc14be48a361c799b184120b is the unchanged parent
for this additive software integration. No C364 or native invocation is
registered. At initial source publication independent post-publication review
was **PENDING**; the repaired source is accepted as software-ready below.

The two new production modules are `c362_final_reference.py` in benchmarks and
`frozen_byte_reference.py` in v05. The first authenticates typed C362 FINAL
owners against the existing input loader and published native pins. The second
retains one unchanged CPU64 model for repeated bounded caller-text scoring.
They add no corpus selection, fit, checkpoint IO, memory mutation or formal gate.

Author checks use Linux/Python3.12.16/Torch2.10.0+cpu/NumPy2.3.5. The combined
fresh isolated/no-bytecode process passes all26 new tests (13 typed+13 runtime)
in5.578s, with zero failures/errors/skips. All four new Python files have zero
pyflakes findings. Native learned weights and registered-corpus neural inputs
are not used, and historical suites/Q1 are not rerun.

Invented nonconstant states exercise dense and Shared: all259 output columns
and byte/EOS metrics match the unchanged accepted implementation with the same
global windows/batches/padding. Tests cover explicit FINAL/native/fixture
identity, malformed/resealed state/provenance, immutable copies, single-owner
reuse, full-state mutation including tensor.data, child-module train mode,
gradients/dtype/identity/runtime changes, interrupted forwarding and reuse
refusal, oversized/non-UTF8/duplicate input rejected before forwarding, and
inference-only work without optimizer/checkpoint/file IO. Import probes use
fresh-I/-B/unused-X pycache paths and do not import Torch or read model/corpus.

The new API guarantees CPU Torch RNG preservation only. Its unchanged model
constructor uses torch.manual_seed and may affect accelerator seeds. This
boundary and the512-byte native quality scope versus larger software input
bounds are explicit in the [reference contract](c362-c363-learned-byte-reference.md).

Public-source independent review must inspect code not authored by that reviewer,
verify exact published bytes, source/dependency closure and unchanged accepted
files, and rerun the focused invented tests before software readiness is recorded.
New API software readiness is not native qualification or scientific acceptance.


### Independent review finding during reference preparation

The first complete software publication is
f1a89f7a3c75a03eac36fdbca36aa57f47821577, tree
54652da465460dcd5598750f2914ae807455706d. Two independent reviewers retrieve
that exact remote source into separate checkouts. A concrete interrupted-call
finding keeps its software readiness PENDING: GRU/core work can execute and
raise before the inherited forward/core counters increment. Counter equality
alone then permits reuse, contradicting the partial-failure contract.

The repair adds an incomplete-evaluation flag before the first neural call,
cleared only after evaluation, metrics, final state/RNG checks and result
construction all succeed. A raised first GRU call with both counters still0
must prevent the next score. Invalid input before evaluation must remain
reusable. This changes only the new facade and its existing interrupted-call
test plus documentation; all accepted source, C363 metrics and conditions stay
unchanged. Final review must re-fetch the repair before recording PASS.


## Learned byte reference integration — independent source review PASS

2026-12-13 Japan time. **INTEGRATED / OPT-IN SOFTWARE REFERENCE**.
Reviewed repaired source6a15fc9f3014c4957fc941b0a9f2ba97bc8c39cf;
treee6a73c387ba04a88ca8913a112c9591052979b2a;
parentf1a89f7a3c75a03eac36fdbca36aa57f47821577. Two independent reviewers
actually re-fetch this remote commit into separate detached checkouts and
confirm the exact HEAD/tree. This readiness update changes controls only;
all reviewed code/tests/contracts/archive remain byte-identical.

| Independent scope | Original exact-source checks | Repair checks | Result |
| --- | --- | --- | --- |
| Typed/native pins, source/provenance/dependencies, runtime boundaries and docs | 26 focused tests pass in4.031s; four new Python files pyflakes0 | Three interruption/input/reuse tests pass in1.315s; independent GRU-before-counter failure probe passes in1.019617s | PASS |
| Unauthored runtime facade/tests, input/metrics/state/cost semantics and docs | 13 runtime tests pass in2.599s; two Python files pyflakes0 | Three focused tests pass in3.693s; independent core-before-counter failure probe passes; pyflakes0 | PASS |

The author repair also reruns all13 runtime tests in2.598s with no failures,
errors or skips. Typed13 are byte-identical to the original combined author26
pass in5.578s. Repeated/overlapping checks are not counted as additional test
cases or native evidence. The repair adds a subcase to an existing test and
keeps26 distinct new test IDs. No historical suite or Q1 rerun is performed.

Both independent probes perform actual invented GRU/core work, raise before
inherited counters increment, observe counters(0,0), then confirm the next
score is refused before another forward. Input rejection before neural entry
remains reusable, and successful scores reuse the same owner. The incomplete
flag clears only after the complete result and final checks succeed.

Source/provenance audit confirms2308 accepted noncontrol blobs unchanged,
including accepted model, prior tests, C362/C363 registration and evidence.
Only README/handoff/readiness are modified preexisting controls; all other
initial integration paths are additive. The repair changes only the new
facade/test, its API contract and readiness. Native parent binding, all six
FINAL-state pins and C363 summary SHA match the public accepted records.
Direct dependency lists3/5 and13 transitive repository modules are tracked
noncontrol source. A future formal consumer must still protect its complete
actual dependency closure; this integration does not amend old registries.

The53155-byte acceptance handoff archive has SHA256
f4186440cb398b9d3849203b6c8a1fbc9a182c613f16bb6b2881c53c4c3600dc
and exactly matches acceptance0fa01052768e3dc5dc14be48a361c799b184120b.
On the clean first source publicationf1a89f7, unchanged invoke_active_v2.ps1
returns ACTIVE_EXPERIMENT_UNRESOLVED/matches=0, experiment_executed=False,
execution_log_publish_attempted=False and exit0 in author PowerShell7.5.4.
The repair and this control-only readiness update retain zero ACTIVE markers;
no native science or log publication is invoked by that control check.

The completed deliverable is the typed FINAL loader and retained-owner text
scorer documented in [the API contract](c362-c363-learned-byte-reference.md).
There are no unresolved blocking findings and no additional user-side software
execution requirement. Native learned-model execution of the new API remains
unmeasured. No Shared standard adoption, speed claim, statistical noninferiority,
new C364, GPU-training qualification or Gate F PASS follows. The next research
candidate and its unresolved controls are recorded in
[the post-C363 decision](research-direction-after-c363.md).
