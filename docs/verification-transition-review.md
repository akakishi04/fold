# Verification transition review

Review date: 2026-12-09 Japan time.
Status: **proposal and compatibility review; not an authoritative protocol or
execution handoff**. The approved priority is recorded in
[research direction after C350](research-direction-after-c350.md). Operational
activation, test inventory and execution identity belong in the implemented
boundary plan and [authoritative handoff](experiment-ledger-and-handoff.md).

## Proposed protocol change

After recording a formal scientific verdict, choose explicitly among continuation,
closure/deferral, bounded integration, and operational work. Only scientific
continuation requires a new one-question C registration. This replaces mandatory
automatic next-C preparation while retaining execution validity, preregistration,
source protection, independent review and honest negative results.

Execution recovery preserves the same scientific contract when that run remains
the chosen work. A later explicit priority decision may defer an unexecuted run;
deferral is not a result. C351 is **DEFERRED UNEXECUTED / NOT JUDGED**. C350 remains
ACCEPTED VALID NEGATIVE. C352 is **PREPARED / NOT ACTIVE** pending qualification
and independent review. No code below should manufacture an ACTIVE C merely to
satisfy an old dispatcher.

`C350-VERIFICATION-BASELINE-1` belongs to an operational namespace outside the
C-series. Its PASS/FAIL describes verification qualification, not scientific
capability or Gate F. Preserve the accepted historical verdicts and artifacts.

## Minimal verification boundary

One qualification runs the exact historical C350 7010-test plan in an isolated
source view at `5ace50aa451bca94f37e4b6438285b66c8b591a6`. Keep its original
handoff/branch and sole registered C204 exclusion. Run new boundary contract
tests separately at the current invocation commit. The receipt must distinguish
historical test source, current harness source, accepted evidence, runtime and
actual executed test IDs. No historical tests, accepted source or old count
contract are edited to make the new view pass.

After qualification, run the current changed-path and deciding-dependency tests
plus the boundary checks needed to validate reuse. Source/runtime/dependency or
schema changes outside that certificate invalidate reuse and require an explicit
qualification decision. A reused result is labelled reused. A test failure or
missing evidence is never turned into a skip, an invented PASS, or a retroactive
failure of a different accepted experiment. The initial historical suite is not
described as a lightweight run; the saving is prospective.

## Existing integration hazards

| Existing contract | Consequence for the transition |
| --- | --- |
| `invoke_active.ps1` is pinned to Git blob `86b5606a5b212b12f416abedac0923da634f88e3` and original CRLF SHA256 `57a0f1ffa3a9370b5261ec5bf1e9eb3d778dc84f19f35c51e21174f61735a95b` | Preserve the file; accepted C268 onward tests verify it. |
| `invoke_active_v2.ps1` LF SHA256 is pinned to `68faee42a7870d407e38cfb95c75f0f4fc51dbd41cfa972af423825eaa85ab10` | Preserve v2 too. C268–C278 tests include its exact digest. |
| Both dispatchers resolve only `C### ACTIVE / NOT YET JUDGED` or `C### ACTIVE / INVALID ATTEMPT RECOVERY` inside `## Formal state` | A deferred/prepared/operational handoff must have no matching scientific ACTIVE token. The old entries should skip before execution or publication. |
| `publish_experiment_log.ps1` requires `^C\d{3}$`, schema `fold-experiment-run-log-v1`, and `docs/experiment-run-logs/c###/latest.*` | Use a dedicated verification publisher and namespace. Do not broaden the accepted experiment publisher's contract or label an operation C350. |
| Historical C272 consumer reads its manifest seal from the current handoff; C273–C278 also retain this compatibility requirement | Preserve seal `89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604` in a historical compatibility section outside Formal state. |
| C273–C282 lifecycle consumers use immutable acceptance addenda when their own C is not ACTIVE | Preserve those accepted addenda and their seals. An operational state does not require a new exclusion. |
| C204 `test_33_active_dispatcher_resolves_current_formal_state` hardcodes C204 | Keep the already registered historical exclusion exactly; do not add exclusions or edit that accepted test. |
| C348/C350/C351 executor `test_26` requires the permanent C272 seal outside Formal state | Retain the historical section when shortening the handoff. |

Sources: `tools/invoke_active.ps1`, `tools/invoke_active_v2.ps1`,
`tools/publish_experiment_log.ps1`; the source-contract tests in C268–C278;
the lifecycle consumers in C272–C282; and the permanent-seal tests in the C348,
C350 and C351 executor modules. These are observed dependencies, not speculative
reasons to rerun every old experiment.

## Minimum control-plane changes

1. Archive the current handoff exactly, then record C351 deferred, C352 prepared,
   and the operational qualification as distinct states. Preserve acceptance
   links, artifact identities and the C272 compatibility section.
2. Add a dedicated verification launcher. A new versioned dispatcher is optional
   if a shared entry point is useful; neither existing dispatcher is edited.
   Resolve the exact operation from an operational section, reject ambiguity and
   verify branch, clean tracked tree, ExpectedHead and runtime before creating a
   formal attempt log. Parse the entry and selected launcher with PowerShell's
   AST parser before invocation.
3. Add `publish_verification_log.ps1` with a distinct operation ID, schema and
   publication directory. Keep branch/origin/head/clean-index checks, strict
   UTF-8 text, nonempty/size checks, exact staged-path allowlisting, source-vs-log
   commit distinction and preserved local commit on push failure. A transport
   failure must not restart tests or scientific work.
4. Publish only the bounded operational text log and metadata. The metadata
   identifies the operation and invocation commit; the receipt separately binds
   the historical source and current boundary. Raw native artifacts and generated
   fixtures remain outside Git. Update the documentation exception explicitly
   rather than silently reusing the C-series log exception.
5. Accept the operational receipt before C352 activation. Do not use the
   operational result to mark C351 executed, C350 positive, or Gate F passed.

## Focused transition checks

Use the actual serializers, loader and PowerShell parser. Do not infer counts
from source literals or satisfy a guard by rewriting its expected value.

| Check | Required observation |
| --- | --- |
| Legacy/v2 and experiment publisher preservation | Their committed bytes are unchanged. |
| Deferred-only handoff | Both old dispatchers and the direct C351 launcher skip; runner and publisher markers remain absent. |
| Handoff compatibility | The 11 named C272–C282 historical consumers pass with the permanent C272 seal; immutable acceptance addenda remain available. |
| State errors | Missing/duplicate operational state, stale head, wrong branch, dirty tracked tree, prepared scientific C or wrong operation all stop before execution/publication. |
| Parse failures | The entry and selected launcher fail closed before running child code. |
| Historical baseline identity | Test source stays at exact C350 execution, the registered historical IDs/exclusion are unchanged, and current contract tests have a separate identity. |
| Evidence reuse | Source/runtime/dependency/proof mutation or absent coverage rejects the certificate; unchanged qualified evidence is explicitly reused. |
| Publisher boundaries | Empty/oversize/invalid UTF-8/outside-runs logs, unsafe IDs, changed head, unexpected origin, dirty index or extra staged paths are rejected. |
| Publication recovery | An existing publication is detected and not overwritten; push failure retains local evidence without rerunning the operation. |
| Outcome scope | Operational PASS/FAIL remains separate from scientific verdicts and C352 readiness. |

The 11 historical handoff consumers are C272/C273 `test_24_manifest_seal_and_dispatcher_pins`,
C274–C280 `test_24_manifest_lifecycle_and_legacy_compatibility`, C281
`test_32_lifecycle_seal_and_own_test_inventory`, and C282
`test_32_lifecycle_and_own_test_inventory`, in their respective accepted test
classes. Cheap source checks and these focused cases support author review;
they do not claim that the operational qualification or C352 scientific pilot
has run. Independently re-read committed remote bytes before handing off a new
execution command.
