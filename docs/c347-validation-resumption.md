# C347 validation resumption after the completed R2 diagnostic

Registered:2026-11-30 Japan time.
Operational registration:C347-VALIDATION-RESUMPTION-1.
Scientific execution revision remains C347-R0; this was not a new C or a new
scientific design. At registration, C347 was ACTIVE / NOT YET JUDGED, C346 was
ACCEPTED VALID NEGATIVE, C348 was NOT REGISTERED, and Gate F was NOT PASSED.
The completed outcome below supersedes that historical operational state.

## Completed opportunity — 2026-12-06

This single resumption opportunity is complete and must not be repeated.
Execution1adf3afc65e17496492fce28ed251c55e7b3490a produced the formal log publication
275fef68c150e1e407c170792bf5ce009208638e. Full6724tests/245modules,Validate receipt
reuse,saved diagnostic and fresh verification completed. C347 is ACCEPTED PASS
for diagnostic integrity only;C346's negative capability result remains fixed.
See [the acceptance record](experiment-ledger-addendum-c347-c348.md) and current
handoff for the decision and successor boundary. The registration below records
the conditions of this completed attempt,not a new permission to rerun it.

## Decision and evidence boundary

Register one fresh full native Validate invocation, followed by scientific
Execute only if that same invocation's complete validation succeeds. This is
a separately reviewed resumption decision after the R2 report, not an automatic
retry granted by the probe. No further repetition of the32-test probe is needed.

R2 completed32/32 tests in17.365s with worker/redirector/monitor exits0, complete
debugger coverage, natural cleanup, no dump and no intervention/finalization
errors. Its exact evidence and independent audit are recorded in
[the R2 result](c347-native-probe-r2.md). Attachment report(2).json is35808bytes,
SHA2566b7dfe29692af1ca3b3d2069ba9c66dc7660adb00aac096d49651afcec563566,
from probeHEAD4e4dc642e59e84a208da17eabddd85897732a919 and
runs/c347-native-probe-71ec63c157c34cf699e82bdd8244858d/.

The observer directly recorded terminal exit0 before HANDLE signaling, then
confirmed the same HANDLE's normal exit before and after cleanup. Its corrected
handling worked on the actual condition. This closes that diagnostic-observer
blocker for this resumption; it does not identify or repair the original AV.
The original faulty component remains unknown. R1 stays UNRESOLVED. The original
failed native Validate stays operational SKIPPED, with no scientific verdict.

No probe is a full validation receipt. The previous6258 completed tests and either
probe's32 tests must not be combined, replayed as receipts, or used to skip a
prefix or resume at module231. A new complete proof chain must come from this
new attempt, at its own fixed HEAD and canonical folder.

## Fixed scientific and execution contract

All seven OWN files remain byte-identical to independently reviewed source
3f34750492c065ca9185517bd2e9e8f8b8865464. The original
[preregistration](experiment-ledger-addendum-c347-preregistration.md) and
[post-authoring review](c347-post-authoring-review.md) remain authoritative.
This registration changes operational documentation only. It changes no accepted
C341 source/test, launcher, runner, registry, test exclusion, dependency version,
source pin, manifest, data, seed, arm, threshold or scientific gate.

| Contract | Unchanged requirement |
| --- | --- |
| Stage | V5-B-SAVED-LOSS-TRANSITION |
| Scientific revision / cleanup implementation | C347-R0 / C344-R1 |
| Manifest | 8e85821c7d4e69c49cd0695ccb5126a7dbb8b5cc0f5b9ca77f5fb0cd98a0aee3 |
| Native runtime | Windows, registered .venv-py31315, Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5, CPUfloat64/threads2 |
| Full regression | 6724 selected tests /245 modules;72 OWN=40science+32execution |
| Inherited prefix | Exact6652 selected IDs /243 modules |
| Sole inherited exclusion | tests_lm.test_v05_c204_live_v2_mixed_channel_loop.C204Tests.test_33_active_dispatcher_resolves_current_formal_state |
| Source/input protection | 951sources /9681inputs, including all497 accepted C346 outputs |
| Validation closure / final retention | 495validation/proof files /501 successor contract outputs |
| Parent | Accepted trained C346 FAIL with valid execution; not C345 or C346 attempt01 |

Full ordered ID SHA256:
28b5c7fc80732b94cdb32f94f241cc142dff3e9da0dc68fdba26ded270ffef58.
Inherited ordered ID SHA256:
39ced3110d4a2d9288390401f53000fc322e4541a17ea47384553e7767425394.

The scientific question remains which matched correctness groups account for
lower terminal loss alongside worse exact answers/both-query-correct pairs in
C346's half-rate arm. Use all15 saved states,5 seeds346001..346005,3arms,6domains,
2splits,3profiles,both languages and all120 comparison coordinates. Retain77760
normal answers/38880pairs and51840matched answers/25920matched pairs. The same
canonical full256 argmax/CE, exhaustive partitions,180terminal records and120
contrasts must reconcile. There is no new training, model forward/backward,
optimizer update, model-state load, new checkpoint or network call in science.
Historical regression fixtures retain their own registered workload.

Diagnostic PASS, if subsequently established, means complete arithmetic and
evidence integrity. It does not promote C346's candidate_gate=false/eligible0,
prove an optimizer cause, select a learning rate or pass a capability gate.

## One fresh Validate, then conditional Execute

Use the existing registered route:
tools/invoke_active_v2.ps1 -> tools/invoke_c347.ps1 -> tools/run_c347.ps1 ->
tools/c347_execution.py. The generic protocol's legacy-dispatcher example does
not replace C347's explicitly registered v2 entry. Parse the v2 dispatcher in
the short user block; its own checks also parse the selected C347 launcher.

The existing launcher creates a fresh
runs/c347-saved-loss-transition-<new32hex>/ directory. Preserve the original
e2d5ca1308da480aa6c5c3045d552a6a attempt and both probe folders unchanged.
Do not choose a prior folder, delete failed evidence or change the environment.

1. Guards require PowerShell Core>=7.3, feat/sft-target-loss, clean tracked tree,
   exact reviewed readiness HEAD and unique C347 ACTIVE state.
2. Validate checks the manifest, OWN compile/import, actual loaded native runtime,
   six cleanup cases, native locks, parent semantics and source/input protection.
   It runs all6724 tests in245 fresh module processes exactly once, verifies all
   proofs and completes all9681 final uncached input rereads.
3. Only after closing validation.log and passing guards does it exclusively write
   validation-receipt.json, bound to this HEAD/folder/runtime/source/input maps,
   parent/cleanup/full regression and exact closed-log bytes.
4. Execute may then start automatically through the existing launcher. It verifies
   the495-file validation/proof closure under separate leases and reuses the
   complete successful regression; it runs the suite zero additional times.
5. Saved-only diagnosis, saved semantic reconstruction, final uncached rereads and
   a separate fresh-process verifier must all complete. Existing publication
   behavior then retains the formal attempted execution log and metadata.

Per-module fresh processes were already present in the original failed attempt;
they are not a new repair. The formal route does not attach ProcDump. Ten-second
process heartbeats report liveness but do not impose an overall timeout. Existing
scoped cleanup and all failure gates remain unchanged.

## Stop and evidence retention

This registration authorizes one new full validation opportunity. There is no
automatic retry loop. The unchanged launcher does not enforce a persistent
one-invocation-per-HEAD lock after a failed Validate: manually invoking it again
would create another folder. Therefore do not manually repeat the command after
any failure, stale state, interruption or uncertain completion; review the
retained evidence and register any further action separately.

On AUTHORING_RUNTIME_PREFLIGHT_FAILED, experiment_executed=False and
execution_log_publish_attempted=False, scientific Execute did not start and no
new GitHub latest.log/json is expected. Keep the newly emitted run_folder and
its validation.log, regression.log, plan and completed/failed module records.
Supply the last console output and new validation.log for review. The existing
collector accepts an explicit new run-folder, but its targeted native/event
analysis remains module231/C341-specific; use it unchanged only if that same
module fails. A different failing module needs its own actual log.

If Execute starts and fails, preserve the attempted execution and published
log for same-C validity review. If only publication/push fails, recover the
retained log/local log commit; never rerun science to repair transport. Normal
completion is reviewed from docs/experiment-run-logs/c347/latest.json and
latest.log, distinguishing execution_head from publication commit.

No rerun of accepted C344/C345/C346 and no C348 registration follows this
operational decision. Do not move the feature branch during the user's run.

## Committed review and readiness

validation_resumption_post_authoring_review = PASS
validation_resumption_post_authoring_review_target = b8c86329bc5d84034d75ac912d9c7057ebf5a0e7

The independent reviewer fetched all three committed documents from the remote
repository through EOF and independently verified UTF-8 bytes, Git blobs and
SHA256 against both the API and Git objects. The exact three-file diff, sole
parent4e4dc642e59e84a208da17eabddd85897732a919 and
tree9d508b673b68321f738bba45b61a0681aa7c7e17 agree. R2 evidence, the original
SKIPPED/R1 UNRESOLVED boundaries and the one-opportunity resumption have no
blocking findings. The existing formal dispatcher/launcher/runner/executor
match the registered ordering, receipt reuse and failure/publication boundaries.

OWN7 is byte-identical across the original reviewed science, R2 readiness and
resumption source commits. Accepted C341, both dispatchers, publisher, R2
controller, registry, source pins, manifest, environment, exclusion, scientific
conditions and formal logs are unchanged. The eight preserved handoff sections
retain exact bytes, including Formal state and the permanent compatibility seal.
This PASS is a committed documentation/contract review, not native validation
or a scientific result.

The final documentation-only readiness checkpoint changes only this document
and the handoff to record that review. Use that new feature readiness HEAD as
ExpectedHead, never the old R2 probe HEAD, original failed attempt, review source
commit or main merge commit. All reviewed operational/scientific code stays fixed.

On the final committed readiness bytes, run the required eleven C272..C282 handoff
consumers, check the actual C347 guard, preserve the permanent legacy seal, and
parse the exact user command with actual PowerShell. These narrow author checks
are not a native full regression or scientific result. Integrate the reviewed
documentation into the existing main branch before issuing the command.
