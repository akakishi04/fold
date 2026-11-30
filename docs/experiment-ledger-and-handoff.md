# FOLD experiment ledger and handoff

Updated: 2026-11-30 Japan time.
Conversation protocol:docs/experiment-conversation-handoff-protocol.md,Current response format v2.

## Formal state

Gate A/B PASSED; Gate C/D PASSED in measured scope; Gate E PASSED; Gate F NOT PASSED.
**C346 ACCEPTED VALID NEGATIVE.** Valid C346-R0 execution,candidate_gate=false/eligible_seed_count=0.
C346 attempt01 remains INVALID;documentation recovery1 preserved the original scientific conditions.
C345 remains ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY);C344 remains ACCEPTED VALID NEGATIVE.
No production adoption or broader capability improvement.
**C347 ACTIVE / NOT YET JUDGED.** Saved-only loss/correctness-transition diagnostic.
C348 NOT REGISTERED. Do not rerun accepted C344/C345/C346.

## Latest accepted evidence

Report:docs/experiment-ledger-addendum-c346-c347.md.
Scientific execution:622e623faa0c3c698a18033eb8b4bca554088918.
Publication:426c52f9f33f2465e8b1cd1879182558b443f660;soleparent execution,onlylatest.log/json.
Original Windows620183bytes/SHA256ede8f82041571f5481eeaa1dfbbc22c395ad71df0d67b73cd2decf118a2ee338.
Git LF615757bytes/4426LF reconstructs original exactly.
Manifest:8dad5562249bf21517bb8487c5c6970ac75b55405252dbbf5c3512d797d46d64.
All7OWN blobs remain identical to sourcebe76c4c53c36105638e59e059af241078758b628.

Full6652tests/243modules PASS3340.151s;failures/errors/skips0;all246process exits0.
Actual full ID plan and all243module begin/complete/count/topology records match.
FullID SHA39ced3110d4a2d9288390401f53000fc322e4541a17ea47384553e7767425394.
Parent6578IDs exactorderedprefix/SHA2c40afb18970b97273869cf98ac1580d84c2df3050b20b07f3da9f53331cee2a.
Sixcleanupchecks PASS with C344-R1implementation receipt bound tothisC346HEAD.
Native locks,parentsemantics,objectivepreflight,944sources/9177inputs passed.
All15fits reached2400updates beforeevaluation;all15saved states evaluated/replayed.
Scientific WORK36000updates/backwards,1728000trainingrows,41130forwards,
2220480totalrows,164520corecalls,82260querycalls,15optimizers,30stateloads,
1checkpointbundleload/1newbundlewrite/network0.
All9177finaluncachedrereads and separatefreshverifier complete;run_execution_valid=true.

Public validation-summary reconstructed and checked with pinnedC346check_summary.
Canonical reconstructedSHA16768a9a7994d8f9e6c4f7202a886c1bbf77422364e0a05f8c0a00b52d488325.
Integrityflags/rawsemanticreplay/individualsuccessfulIDproofs are nativeverifier attestations.
Reviewers did not fetch user-native tensors,fullprimary/envelope,source/inputmaps or moduleJSONs.
Do not claim independent reconstruction of unpublished primary/envelope bytes.

## Scientific result and interpretation

Full original+interior gates:meanCE2/5,defaultpairmax1/5,half-ratepairmax0/5.
Half-ratecandidate interior0/5 andoriginal6gate0/5;eligible0/5.
Nonnegativeanswer/pair inequalities68/120vdefaultpairmax,64/120vmeanCE;bothfail.
Fourstrictinterior gainsvdefault:TRAINanswers-217/pairs-209,HOLDOUTanswers-170/pairs-120.
Positiveprimaryheadroom:TRAIN409answers/404pairs,HOLDOUT252answers/204pairs;notaceilingfailure.

InteriorTRAINanswers:2824/2880meanCE,2471defaultpairmax,2254halfrate.
InteriorHOLDOUTanswers:1395/1440meanCE,1188defaultpairmax,1018halfrate.
InteriorTRAINbothquerypairs:1384/1440,1036,827;HOLDOUT683/720,516,396.
Half-rate answersworsein4/5seedseachsplit vdefault;346002improvespartlyfromseveredeterioration.
Default346002HOLDOUT all6domains108/288answers and0/144bothquerypairs.
Half-rateinterioranswersbelowmeanCEfor all5seedseachsplit.
Original6pooledanswersimprovevdefault butfailthefixedretentiongate andremainbelowmeanCE.

InteriorHOLDOUT meanCE loss .993879073->.786599756 andpairmax1.774960732->1.224536909
(defaultpairmax->halfrate),despite170feweranswers/120fewerbothquerypairs.
346001interiorHOLDOUTalsohaslowerbothlossesbut47feweranswers/36fewerpairs.
TRAINinteriorbothlossesincreaseinaggregate. Lossandexactcorrectnessarenotinterchangeable.
Lossmeansarewithin-domain/split,notwholemixtureexposureweightedtrainingobjectives.
No provenconvergence,undertraining,clippingcause,gradientstarvation,capacitylimit oroptimalrate.
Nohalf-rateCEarm,so noobjective-by-ratefactorialclaim. DonotpoolC344/C346aspairedcohorts.

## Preserve accepted C346 artifacts

Folder:runs/c346-pair-max-rate-68993e9eaa4e410886dbe0d24a3def3c/.
Primaryscience/summary.json:d06fa2a06287696424ac58e3d56e7262282caca81b028f61709f609ab728e816.
Envelope:b8b57583363d61aca10d947c891de0d8b3d8b2319e659652cacf101a334e3c3d.
Trainedprimaryschema:fold-c346-trained-v1;executionenvelope:fold-c346-execution-envelope-v1.
Keep497outputs:6science+primary+envelope+489proofs(3+243JSON/logpairs).
Do not substitute C345diagnostic schema or C346attempt01 identity.

## C347 preflight interruption — 2026-11-29

Status remains ACTIVE / NOT YET JUDGED. Native Validate stopped during inherited
regression; scientific Execute did not start. This is an operational SKIPPED
attempt, not a scientific negative or a published INVALID scientific execution.
Investigation:docs/c347-preflight-native-crash-investigation.md.

The user supplied module-231.log,regression-plan.json and a completed collector report for
runs/c347-saved-loss-transition-e2d5ca1308da480aa6c5c3045d552a6a/.
Their bytes/SHA256 and independent audit are recorded in the investigation note.
The log has32 planned tests and27 success dots,then Windows access violation.
Its full Python stack confirms test_28_reporting_emits_every_failure_in_both_arms
line228 -> run_diagnostic line266 -> analyze/<genexpr> line202. The later report's
regression.log confirms module exit3221225477/0xC0000005,launcherPID96372 and
runtimePID100756 with parent96372. Enclosing regression exits1/PID31596.
The faulty native component remains unknown.

The plan records the original registered HEAD add330b861020cb903d63208e4c1f444e82328f1
and the unchanged C347 manifest. Strict JSON,245unique modules/6724unique ordered IDs,
the full ordered ID hash,the6652-ID parent prefix hash and all32 module231 IDs
against that commit's source passed independent verification. Plan counts do not
attest execution success;these records do not prove every runtime source
byte or the exact native Python patch version.

report.json427737bytes/SHA256
1d1fd4f8f048e683529c428c1b3e09ff403ce443fab9a71ed2aaf3a88d0c95cf.
Its retained regression178253bytes/validation204598bytes reconstruct their raw
hashes. Both logs corroborate231completed modules(indices0..230)/6258tests with
exit0,then module231's interrupted test28. Individual module JSONs were not fetched.
Cleanup6checks,native lock probe and951sources/9681inputs registration counts pass;
full regression/final rereads/scientific Execute do not complete.
Windows events:NO_MATCHING_EVENTS,queried0,error=null,no truncation,for original
module-logmtime2026-11-28T08:06:24.257120Z +/-600s. No DLL/offset evidence exists.
Collection COMPLETE is not diagnosis complete. CollectorHEAD11de3c5b is distinct
from attemptHEADadd330b8;collector source hashes match reviewed CRLF checkout bytes.
Collector git_status=OK means HEAD lookup success,not clean-tree verification.

C341 scientific/test blobs match accepted C346 execution exactly. Its published
log records this same module32/32 PASS21.943s. Existing per-module fresh-process
isolation is already active. Neither fact establishes that this native crash is
fixed or identifies CPython,PyTorch,NumPy,CPU/RAM or a specific source defect.

Existing-evidence collection and both registered diagnostics are complete;do not
request the same logs or repeat the probes. The R1/R2 outcomes are recorded below
and in docs/c347-native-probe-r2.md. The diagnostic-only hold on full Validate
is superseded only by the separately reviewed one-opportunity registration in
docs/c347-validation-resumption.md. No automatic repetitions,environment upgrade,
test exclusion or accepted C341 edit. Probe success is not a repair or formal
regression result;the new resumption requires its own committed review/readiness.
The registered source/manifest/counts below are unchanged;the attempt's plan HEAD
is add330b8,not the later collector/documentation branch tip.
C348 remains NOT REGISTERED;diagnostic collection does not alter formal logs.

## C347 native probe R1 observation — 2026-11-30

Contract:docs/c347-native-probe-r1.md;full audit:docs/c347-native-probe-r2.md.
User report(1).json35256bytes/SHA256
a6ef0a96983f993ea9810ad594a6b799f2bac72f7e7e271f861b7bb70d499eb3.
ProbeHEAD02c51229f77bc3f4d962bdca4ff3c5393010d3fe;
folder runs/c347-native-probe-3eda30225add4e109477c4089f181c3a/.
Root/independent audit reconcile embedded3file hashes,original/derived plan,
exact32ordered successfulIDs,receipt/markers and6source claims viaCRLF checkout.
All32tests PASS21.971s,includingtest28;failures/errors/skips0.
RuntimePID104440/redirector51592. ProcDump exit event records runtime exit0;
the156-byteASCIIbanner+UTF16LEbody is preserved exactly. Dumps0;no AVrecurrence
recorded. Registered Python/distribution metadata observed,not loaded-module
version attestation. The original access violation's component remains unknown.

R1status remains UNRESOLVED,debugger_coverage_complete=false,worker_exit missing.
Controller rejected debugger loss before HANDLE signaling;cleanup goterror5;
redirector0xE0000347 is the controller STOP_CODE,not originalAV. The sequence
strongly supports an observer shutdown race. Do not rewrite R1NON_REPRODUCED.
Its own finalguard/oldplanreread were bypassed;module_child finalguard completed.
This32-test diagnostic is not a continuation of the failed6724-test validation,
and it does not authorize science. Original/R1folders and formal logs stay intact.

Historical R1author69/69fixtures PASS9.657s. The actualmulti-poll terminal
shutdown interval was missing from those fixtures;R2adds targeted coverage.
native_probe_post_authoring_review = PASS
native_probe_post_authoring_review_target = 10082830b55184c30b8d8997b6afce0b295dc0a5

## C347 operational native probe R2

Contract:docs/c347-native-probe-r2.md. Operational revision:C347-NATIVE-PROBE-R2.
Launcher:tools/invoke_c347_native_probe.ps1 with explicit ProcDump EULA acceptance.
Controller:tools/c347_native_probe.py;only its operational observer's terminal
status/cleanup/evidence retention changes. The parser,pinned ProcDump bytes,
registered runtime and original32IDs remain unchanged.
Query raw GetExitCodeProcess separately from HANDLE signaling. Only terminal
status permits bounded shutdown settling;STILL_ACTIVE/no-dump detach stillfails.
Require matching final native exit,wait natural completion before forcedcleanup,
record intervention provenance and postcleanup exit,and attempt finalsource/plan
checks even after errors. Forcedcleanup or unresolved evidence cannot mean success.

The one reviewed invocation measured the corrected observer. It was not a
repeat-until-pass procedure. Newignoredfolder;oldattempt/R1report unchanged;
copiedplan onlycommit_sha rebound. No science/fullregression/exclusion/environment
change/acceptedC341edit. All outcomes stop for review;C348 remains unregistered.
Author85/85fixtures PASS8.352s:controller41,unchangedparser32,unchangedbootstrap12.
Actual Python3.12.14/PowerShell7.5.4;modified2Python AST/compile/pyflakes/global
binding checks PASS. NativeWindows/C341/science were not run by the authors.
native_probe_r2_post_authoring_review = PASS
native_probe_r2_post_authoring_review_target = 062b23155cf5266f6cd5e51fd2f3deb7e49df97e
Independent reviewer fetched all6changed remote files toEOF and verified every
blob/SHA256. Both changedPython files passAST/compile/pyflakes and71+107scope
binding audit0unboundglobals. Actual loaded suites confirm85uniqueIDs without
fixture/science execution;unchangedlauncher actualPowerShell7.5.4ASTerrors0.
Terminal/HANDLE proof,live-detach rejection,cleanup provenance,finalguards and
historical/scientific preservation have no blocking findings.
The R2readiness/probeHEAD was4e4dc642e59e84a208da17eabddd85897732a919;
source reviewtarget andmainmergeHEAD are distinct. Onlythishandoff andR2contract
changed inreadiness;reviewedcontroller/testblobs remainfixed.

R2 report(2).json35808bytes/SHA256
6b7dfe29692af1ca3b3d2069ba9c66dc7660adb00aac096d49651afcec563566.
Folder:runs/c347-native-probe-71ec63c157c34cf699e82bdd8244858d/.
Operational NON_REPRODUCED:32/32 PASS17.365s,failures/errors/skips0,oneinvocation.
Runtime34876/redirector32948/monitor34780 all exit0;debuggercoveragecomplete;
nodump,noforcedintervention,nofinalizationerror;allcleanupwaits natural.
Firstmonitoringloss records rawexit0 with HANDLEpending;the sameHANDLE then
signals0 beforecleanup and is reread0 afterward. The observer handles the
actualshutdown interval. Root/independent audits reconcile exact3embeddedhashes,
32IDs/receipt/markers,original/derivedplan and6CRLFsourceclaims. Finalsource and
originalplanpreservation bothOK. R1remainsUNRESOLVED;originalAVcauseunknown.
No science,fullvalidationreceipt,formalpublication or automaticretry occurred.

## C347 one fresh full validation resumption

Registration:docs/c347-validation-resumption.md,C347-VALIDATION-RESUMPTION-1.
This is a new operational decision after the R2report review. It registers one
fresh full Validate and allows Execute only after that same validation passes.
Do not repeat the probe or splice the old6258tests/probe32tests into newproofs.
Preserve all oldfolders;use the existing launcher's new32hexUUID directory.
All OWN7/scientific sources and C347-R0 stayfixed;no new environment,exclusion,
seed,arm,threshold,manifest or gate. Full6724tests/245modules,951sources/9681inputs,
495validationproofs/501retained outputs remain required. C348isnotregistered.
validation_resumption_post_authoring_review = PASS
validation_resumption_post_authoring_review_target = b8c86329bc5d84034d75ac912d9c7057ebf5a0e7
Independent remote review fetched all3changed docs toEOF and verified exact
bytes/blobs/hashes,one-opportunity scope,actualv2Validate/Execute/failure route,
unchangedOWN7/scientific contracts and8preservedhandoff sections;no blocker.
ThisPASSis documentation/contract review,not a nativevalidation/scientificresult.
Use only the final documentation-only feature readiness HEAD containingthisPASS for
tools/invoke_active_v2.ps1,after final11consumer/actualguard/PowerShellAST checks.
Any new failure stops this opportunity;the unchanged launcher has no persistent
failed-Validate repeat lock,so do not manually invoke it again without review.
Validatefailure is local-only SKIPPED:no new GitHub latest.log/json. Preserve the
newrun_folder/validation.log/regression.log/failedmodulelog for review. After
ValidatePASS,Execute reuses its fullproof once andpublisher retains theattempt.
Transportfailure needs log recovery,not a scientific rerun. Freeze thefeature
branch during this run;integrate reviewed docs into main before the command.

## C347 operational evidence collector

Contract:docs/c347-preflight-evidence-collection.md.
tools/collect_c347_preflight_failure.py packages the exact existing failure's
module/regression/validation logs,plan identity and existing Windows events into
one local runs/c347-preflight-capture-<new-id>/report.json for attachment.
It uses stdlib only and a read-only PowerShell event helper;no science/tests,
dependency changes,original-log writes,formal publisher or Git writes.
No automatic retry. Capture completion does not mean a repair or scientific PASS.

Author23collector checks passed,including actual PowerShell AST and event fixtures.
collector_post_authoring_review = PASS
collector_post_authoring_review_target = 8c669fe73adfeefe1e3cec1d38b677b247eb1cef
The independent reviewer fetched all six changed files from that remote commit to
EOF,verified blob identities,and found zero unbound Python globals. The full C347
scientific runtime remains pending. This checkpoint enables the collector only;
do not use its HEAD as a newly authorized scientific retry HEAD.
This standalone tooling does not change OWN7,manifest,6724tests/245modules or the
registered scientific launcher. The collection command is separate from invoke_active.

## C347 registration and independent review

Experiment:C347-v5b-saved-loss-transition.
Stage:V5-B-SAVED-LOSS-TRANSITION.
Acceptance commit:c0597bbc24ca3db2761763b65cfe8521af7d1b2e.
Reviewed source commit:3f34750492c065ca9185517bd2e9e8f8b8865464.
post_authoring_review = PASS
post_authoring_review_target = 3f34750492c065ca9185517bd2e9e8f8b8865464
Review status:committed-byte/static review PASS; runtime gate pending.
Review:docs/c347-post-authoring-review.md.
Preregistration:docs/experiment-ledger-addendum-c347-preregistration.md.
Manifest:8e85821c7d4e69c49cd0695ccb5126a7dbb8b5cc0f5b9ca77f5fb0cd98a0aee3.

For the newly registered resumption,use its documentation-only readiness HEAD
that contains the separate resumption review PASS as ExpectedHead on
feat/sft-target-loss. Do not use the old probe/activation or source-only registration,
C346 execution/publication/acceptance or main merge HEAD. The short user block
must parse tools/invoke_active_v2.ps1 before invoking it; the dispatcher parses
the selected C347 launcher. All seven OWN blobs remain identical to reviewed source.

Author tests:72/72 normal PASS43.184146s and72/72 CP932-default-text-open simulation
PASS43.333929s; failure/error/skip/expected-failure/unexpected-success all0.
Actual loader:6725 raw candidates,6724 selected IDs/245modules; OWN40science+32execution.
Full ordered ID SHA:28b5c7fc80732b94cdb32f94f241cc142dff3e9da0dc68fdba26ded270ffef58.
Parent6652IDs/243groups are the exact ordered prefix, SHA
39ced3110d4a2d9288390401f53000fc322e4541a17ea47384553e7767425394.
Sole exclusion remains the inherited C204 test33; no new exclusion or parent edits.
Four Python files compile/import/pyflakes PASS;324code objects/2271global loads,
undefined globals0. Actual PowerShell7.5.4 parsed dispatcher/invoke/runner,errors0;
an executed fixture proves native Validate failure calls neither runner nor publisher.
These are software checks. Native Windows full regression and C347 diagnostic
remain pending; do not treat author fixtures as a formal C347 result.

## C347 one question and fixed scientific boundary

Which matched correctness groups account for lower terminal loss coexisting with
worse exact answers or both-query-correct pairs under C346's half-rate policy?
Use all15saved states, all5seeds346001..346005,3arms,6domains,2splits,3profiles and
both languages. Compare pair_max_half_rate with both pair_max and mean_ce across
all120 coordinates. Full256 first-index argmax and canonical metadata pairs remain fixed.

Retain77760 normal answers/38880pairs and51840matched answers/25920matched pairs.
For each comparison decompose answer correctness(CC/CW/WC/WW),both-query correctness
and same-answer-collapse transitions. Each partition has480explicit groups in total.
Pair W includes one-correct pairs; distinct predictions do not imply correct answers.
Groups retain signed loss sums/means/extrema and contributions using the full
comparison denominator. Empty groups have zero sums/contributions and null means/extrema.
Each partition separately reproduces parent losses and exact rescue/regression counts.
Never add the three overlapping partition families or call them independent samples.

Trace final-state hashes bind the saved logits; there is no trajectory/norm audit.
Cross-arm terminal changes are not temporal learned/forgotten events. No new fitting,
forward,backward,optimizer update,model-state load,new checkpoint or network call.
Archive deserialization is measured separately:1evaluation bundle/1trace JSON per
child computation or reconstruction pass. Parent validation and separate reconstruction
passes are additional reads; historical regression fixtures may perform their own work.

PASS means complete diagnostic integrity only, with all180parent terminal records
and120contrasts bound. C346 candidate_gate=false/eligible0 and all subgates remain
unchanged. No desired-sign gate, rate selection, causal optimizer/convergence/
undertraining/calibration claim or capability promotion. Gate F remains NOT PASSED.

## C347 native Validate, Execute and retention

Reuse .venv-py31315:Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5,CPUfloat64/threads2.
No environment upgrade. Run prefix:runs/c347-saved-loss-transition-<id>/.
Execution revision:C347-R0;accepted timeout cleanup implementation:C344-R1.
The parent is trained C346 with FAIL/valid execution, not diagnostic C345 or INVALID attempt01.

Validate is operational and precedes formal logging/publication. It performs owned
compile/import,native runtime,six cleanup cases,locked parent/source reconstruction,
all6724tests/245isolated modules,complete proof verification and9681uncached input rereads.
It closes validation.log before writing validation-receipt.json. The receipt binds
canonical run folder,HEAD,manifest,source/input maps,runtime,parent,cleanup,compile/import,
full regression and closed transcript bytes. Failed Validate prints
AUTHORING_RUNTIME_PREFLIGHT_FAILED/experiment_executed=False/publish_attempted=False;
it does not replace latest.log/json. Branch/tree/HEAD/ACTIVE guards are checked again.

Execute copies the successful validation text into the formal log, verifies the
bound validation/proof set under leases, performs the diagnostic and saved reconstruction,
and completes final rereads. The complete regression runs once in Validate,zero times
in Execute. The separate fresh verifier repeats all proof/byte/semantic bindings.
Formal output reports the reused receipt/log/closure hashes. No automatic retry.

Protection:951sources=944+7;9681inputs=9177+497parent outputs+7.
Preserve all497C346 outputs. C347 has493regression proof files(3+245JSON/log pairs),
plus validation-receipt.json/validation.log:495separately leased validation outputs.
The successor-retained contract is501files:495validation/proofs+4science+primary+envelope.
Auxiliary process transcripts and the outer console log are outside that required count.
Four science outputs:audit-plan.json,normal-pair-observations.json,
loss-transition-decomposition.json,validation-summary.json.
Primary:fold-c347-diagnostic-v1;envelope:fold-c347-execution-envelope-v1.

## Inherited regression compatibility seals

Append-only historical provenance,not current ACTIVE state. Retain this section whenever
the handoff is rewritten while the inherited pinned tests remain in the regression.
The accepted C273 preflight recovery and docs/experiment-authoring-runtime-gate.md
(Mutable handoff lifecycle rule) require this specific legacy marker permanently.
C273..C278 also assert it. Do not delete it during later acceptance or activation edits.
C272manifest seal:89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.


## Historical context and stop

docs/handoff-history/c347-pre-activation.md preserves the exact accepted-C346,
unregistered-C347 handoff. Earlier attempt01/recovery archives remain unchanged.
docs/cross-experiment-evidence-synthesis-2026-11-22.md and its JSON index remain
historical C344-bounded snapshots; C345/C346 acceptance addenda provide subsequent evidence.

Before delivering the launcher, verify the final activation's eleven C272..C282
handoff consumers and the actual C347 guard; retain the permanent legacy seal.
Freeze feat/sft-target-loss while the user runs C347. On completion fetch remote
docs/experiment-run-logs/c347/latest.json and latest.log; distinguish scientific
execution HEAD from log publication. On a preflight SKIPPED repair C347 only.
On execution integrity failure preserve the attempt and retry SAME C347 only.
Transport failure does not justify a scientific rerun. C348 is not registered.
