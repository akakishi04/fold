# FOLD experiment ledger and handoff

Updated: 2026-12-09 Japan time.
Conversation protocol: docs/experiment-conversation-handoff-protocol.md, Current response format v3.
Current mode: Operational transition. The user confirmed C351 has not been run and authorized the strategy change.

## Formal state

Gate A/B PASSED; Gate C/D PASSED in measured scope; Gate E PASSED; Gate F NOT PASSED.
**C350 ACCEPTED VALID NEGATIVE.** Execution valid; candidate gate false; eligible seeds 3/5.
C349 remains ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY); C348 remains ACCEPTED VALID NEGATIVE.
C347/C345 diagnostic acceptances and C346/C344 valid negatives remain fixed.
**C351 DEFERRED UNEXECUTED / NOT JUDGED.** No scientific result or invalid attempt is implied by deferral.
**C352 PREPARED / NOT ACTIVE.** Frozen text-to-memory connection pilot; no qualified native execution yet.
There is no active scientific experiment. Do not run the previous C351 command or rerun accepted C344..C350.

## Operational state

**C350-VERIFICATION-BASELINE-1 QUALIFIED / ACCEPTED**
post_authoring_review = PASS
reviewed_source_head = 1eb7d84f5f0174d318b1c0107aa6d36bdb20043c
qualification_acceptance = ACCEPTED
accepted_certificate_sha256 = c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5
qualification_invocation_head = ddf81e1d1df34ab71fda7be17e700a4275839ad0
qualification_log_publication_head = 8c1eddf87835877e32febc18376dd4d6f823fea3

The native one-time software/evidence qualification completed and its published
certificate, all255 module receipts/logs, source maps, runtime/direct-input
bindings, independent verifier and final rereads passed independent review.
Historical7010/251 and current80/4 tests passed with exact planned started/success
IDs and zero failures/errors/skips. Separate native cleanup probes passed6/6.
All261 supervised processes exited0. This is not a scientific capability verdict.

Retain certificate
`runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json`,
canonical4509070bytes with the pinned SHA above. Publication metadata's
NOT_YET_REVIEWED value is preserved as its original publication-time state; this
handoff and docs/verification-baseline-readiness.md record the subsequent acceptance.

The initial da5eced preflight skip and R1 correction remain recorded in the
readiness history. That skip created no qualification attempt; the later ddf81e1
native execution is the accepted run. Do not repeat Q1 or delete its retained
attempt. Original C350 scientific training, C351 and C352 were not executed.

Runtime: Windows11/Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5, registered
CPU/explicit float64/intra-op threads2. Inventory18920files/3622473468bytes;
directclosure518files/691450657bytes. The historical software phase took
5435.221585s, current222.007190s; cache/lease lifetime6262.397s is not purehash
or complete launcher walltime. No speedup is inferred from initial qualification.

Next decision: continue with the approved C352 frozen text-to-memory connection
pilot. Prepare the additive native executor/launcher/current contracts and exact
baseline/input/source registration, then independently review published bytes
before a separate ACTIVE control commit. C352 remains PREPARED / NOT ACTIVE at
this acceptance. No new training, changed scientific gate or automatic activation
is implied. Qualification evidence and review receipt hashes are in
docs/verification-baseline-readiness.md.

## Latest accepted evidence — C350

Acceptance:docs/experiment-ledger-addendum-c350-c351.md.
Stage:V5-B-QUERY-SWAP-AUX. Scientific executionHEAD:
5ace50aa451bca94f37e4b6438285b66c8b591a6.
Log publication:7b0aaea30269e3e08f89b59adda948e5ab2944c6;sole parent is execution;
onlydocs/experiment-run-logs/c350/latest.log/latest.json added.
Publicationtimestamp:2026-12-09T02:09:04+09:00.
OriginalWindows549901bytes/SHA256
4f65c15b01867cbe161ce86f4fd5c206fca366ee9014beac34e0734a17c105dd.
GitLF545968bytes/3933LF/SHA256
 a9d109ec2361f94ca2fcc15c80b19d3d4f60764d085d5e795253d4c176808901
reconstructs metadata exactly. EOF run_execution_valid=true afterscience/freshverifyexit0.
Reviewedsource99c205b73a57527c90e33785790f7c907de685eb;all7OWN275084bytes exact.
Manifest47bcdee0a517733761b98f981b596ead5dc46aa729d67fa03ac41c5930c1229a.

Full7010tests/251modules PASS3967.401s;failure/error/skip0,all254supervisedexits0.
Actual7011rawminussoleC204exclusion=7010unique;6905-ID/249-moduleparentprefixexact;
OWN105=70+35. OrderedfullID SHA:
c3610cee07be9d4a7d654b29a0b5e5cef6e812f547f37d203ad3e0046eebc6b6.
ParentIDe124ea0772891c263c292629de66e4fe57d7c24949a232607f8e5b09723fc681;
OWNIDd2f52d8211f40b1abde5fdcb212ea7c61e70d82beabc410cc11ba239bdeccc61.
Repairedmodule24970PASS157.015s;runner25035PASS32.090s;C341module23132PASS17.679s.
The earlierWindowsnumericdifference andoldC347AVcause arestillunmeasured/unknown.

Sixcleanupcases/native locks/registeredruntime checks pass. Source-enforcedWindows
.venv-py31315/Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5,CPUfloat64/2threads;
the publiclog doesnotprinta standalonefullruntime dictionary.
Nativepreflightonce(5schedules,16forwards,64rows,8backwards,0updates)andfullsuiteonce
inValidate;Execute reusesbothwith0additionalexecutions. Preflightdigest:
762c223d40b9a5afc67a67ffac7876773c4dd75fb5269831d1d1b745f4733faa.
Closedvalidation255673LFbytes/SHA:
cb63ccf92e33d330af334f10706ee7d7a886773af812dc74a881c5b4a0bebdd2.
Receiptc2d68f8a516c5a868465b6a3ec270cfff0fac7e457700da8dbb304c65d45c7b2;
507closurecd704a1bda9a7cf9a1d5e61cb3da7d11011653d9fbc916479d15bf12a4fc3b97.
All972sources/11219inputs,507validationfiles and515retainedoutputs verified;
science andfreshverifier bothfinishall11219/507uncachedrereads. ParentC349saved
semantics509files and6905tests checkedwithoutancestor science reruns.

## C350 deciding findings and interpretation

Candidatecompletegates3/5,eligible3;ordinaryCEcompletegates2/5.
Non-regression114/120. StrictinteriorTRAINanswer/pair andHOLDOUTanswer/pair gainsall0;
all4controlheadrooms0,ceiling=true. All3registeredconjunctsfail. Keepvalidnegative;
zeroheadroomwasexplicitlypreregistered,notpermissiontoreseed/filter/relaxgates.

Every normalerror andlocal/ordergatefailure isoriginal6. Botharmsareperfecton
normaloriginal2..5andinterior4. Original6TRAINanswers2865/2880->2871/2880,
pairs1425/1440->1431/1440;HOLDOUTanswers1427/1440->1434/1440,pairs707/720->714/720.
TRAIN15rescues/9regressions=+6/+6;HOLDOUT13/6=+7/+7answers/pairs.
Seed350001declinesoriginal6TRAIN-3/-3,HOLDOUT-4/-4;350004TRAIN-2/-2;
theseareexactly6failedinequalities. Pooledgainsdonotoverridethosefailures.

Failedoriginal6local/ordercells:350001query_swap4/1;350002mean_ce6/1;
350004mean_ce4/1,query_swap4/0;350005mean_ce4/2. Otherstate/domainfailures0.
TRAINcollapsedpairs15->9;HOLDOUT2->2. HOLDOUTwrong_observed2->2,absent_digit11->4,
outside_catalog0. Marginalsdo notidentifytheirjointoverlapwithrescues/regressions.
Publiccountsdo notidentifyexactfailedprofile/language/split/mask/ordercoordinates.

Original6haszeroTRAINexposure,includingitsTRAIN-labeledvaluepartition. Itsprompts
werenotfitted. Auxiliaryalsochangesgradientscale/curvature;noisolatedoptimizer,
capacity,querybinding orconvergencecause. No cross-cohortmechanismclaimagainstC348.
No capabilitypromotion,checkpointselection,outputfilteringorproductionadoption.

All10states/120normalreports/5pairedrows/60normalcontrasts/120terminalrecords/
60terminalcontrastsretain51840answers/25920pairs andall4objectivecolumns.
Rootandindependentreviewerreconstructidentical194188canonicalbytes,check_summaryPASS,
SHAac91e84d02f88d9d711e968a04f77bdffc0a0b582720618c481b9e7f13ef1aec.
Reintroducedpaired_conditions_valid/all_replays/native_before areenforcedwriter
invariantsfromvalidnativeattestation,notseparatelyemittedsummaryfields.
Rawprimary/envelope/maps/moduleproofJSON/tensors werenotseparatelydownloaded;
publicarithmeticverificationisnotrawtensorreplay. Nativeverificationattestsbindings.
IndependentexecutionauditSHA6fc22f9c5d26d23952fffe98b3bc3234cc374fea1d5373ba2c1d19b1bc30066b;
independentscienceauditSHAab5d9f1d799b24b67bb6bd707ce67feb1745e63bada1d4582b351f7c1727b7b1.

## Preserve accepted artifacts and historical failures

C350folder:runs/c350-query-swap-aux-86ca8651c96d4eefb5f79c8ec66b4625/.
Primaryscience/summary.jsonSHAaab3c8e03228b60167ea8a7f06a13584bc7bafb5d5173ee92aa26b3914a44b95.
EnvelopeSHAee393709d7a641d3fd25a09ed4ebcf53ecd5bbeb7ecb835e2de519b567930cf3.
Schemasfold-c350-trained-v1/fold-c350-execution-envelope-v1;statusFAIL,
scientific_execution_valid=true,capability_gate_applicable=true,GateF/productionfalse.
Retain515=6science+primary+envelope+507validation;507=505proofs(3+2*251)+receipt/log.
Scienceoutputs:experiment-plan.json,training-traces.json,trained-models.pt,
evaluations.pt,measurements.json(dictscores/terminal/terminal_contrasts),validation-summary.json.
All10fits2400updateseach,24000total,1152000trainingrows. DonotrerunacceptedC350.

C349execution83399cf3643c2ba9c69daf2e81934162066f0c79,
publication1aa4982969f88342b58bf819744f7d48c1c5baba;preserve509outputs.
C349folder:runs/c349-saved-smoothmax-localization-57424d12dcda474ba7f98644b244ac74/.
Primarycf58f870cf0448f431f1b5831af413bcea86b5354495579d9f23e3e1bd438c4f;
envelopea023a250adaa2dbf4ad7e597593e43beb54bcfedea6f7e38783394530e136a9b.
C348execution4743cb7ff4a40b0266043aaabbbbed205b7403b8,
publication325b023fd4e7aa3a23f928e8878b04d03fdd442b;preserve507outputs.
C347execution1adf3afc65e17496492fce28ed251c55e7b3490a,
publication275fef68c150e1e407c170792bf5ce009208638e;preserve501outputsandancestors.
No acceptedparent reruns orartifactdeletion. OriginalC350failedValidate stayslocal
SKIPPED/noformalpublication;C350test-oracleR1/resumptionhistory remainsrecorded.
C347originalAVcauseunknown,R1UNRESOLVED,R2NON_REPRODUCED;no retrospectivehardwareclaim.

Preacceptancehandoffarchivedexactlyatdocs/handoff-history/c350-pre-acceptance.md,
20927bytes/SHA04c765aa73b68b24eda466fa0c237f753bcf082154fc991882bc8097251afc4c.
OlderC350pre-resumption/pre-oracle/pre-activationarchivesremainunchanged.

## Research decision after C350

Adopted decision: docs/research-direction-after-c350.md.
Verification contract: docs/verification-boundary-v1.md.
C352 prepared scientific design: docs/c352-text-memory-connection-design.md.

The next priority is qualification of a reusable verification baseline, followed
by a bounded connection of the frozen C350 text reader to the existing corrected
memory stack. Another paired-loss intervention is not automatically registered.
Future work must state the decision it can change, available evaluation headroom,
and cost. The accepted C350 gate and verdict are not relaxed. Original6 remains
an unresolved generalization stress condition, not a prerequisite added to Gate F.

## Deferred C351

C351-v5b-saved-query-swap-localization remains a saved-only diagnostic design.
Its original source/preregistration commit is de988c6f1025c0180cedfa522820a5b1d3aec6ac;
reviewed readiness HEAD was 44dc0bee1f55cdb6ff83d76290649d6eba6665cf.
Original registration: docs/experiment-ledger-addendum-c351-preregistration.md.
Original independent review: docs/c351-post-authoring-review.md.
The user confirmed it has not been executed. It is deferred for research priority,
not labeled PASS, FAIL or INVALID. Its number is reserved and will not be reused.

All original seven source/launcher/preregistration files remain unchanged.
The original complete handoff is preserved byte-for-byte at
`docs/handoff-history/c351-pre-strategy-transition.md`: 13634 bytes,
SHA256 `93ace6146599ee670dc3df5496fb8732851add5140012a5d077691d0669a78ab`.
The older pre-activation archive remains unchanged. To resume C351, explicitly
reactivate its unchanged scientific conditions and review a new invocation HEAD.

Both existing active dispatchers reject the no-ACTIVE state before logging.
The direct C351 launcher also rejects deferral; an old ExpectedHead is stale.
Do not edit historical dispatcher/test/source hashes to force an old command.

## Prepared C352 connection pilot

Stage: V5-F, text-derived semantic value to corrected memory. The code and design
are prepared; execution is NOT ACTIVE and there is no native capability result.
Use all five C350 ordinary-CE checkpoints without selecting successful seeds.
Compare oracle descriptors with descriptors derived from full256-byte argmax;
keep the same frozen memory Writer/Reader/Selector/Coverage stack and backend.
Trusted namespace, operation, scope and revision metadata remain explicit.

Write-time extraction must be independent of the future question. Unsupported
predictions are rejected and counted; gold values do not repair candidate values.
Later queries use the actual memory state. No new training, changed scientific
C350 gate, arbitrary-ID discovery, general language claim or Gate F promotion.
Exact prepared fixture/workload, direct input identities and boundaries are in
the C352 design; they require a separately reviewed activation after qualification.

## Operational execution and publication boundary

Branch: feat/sft-target-loss. Native qualification runtime: Windows,
.venv-py31315/Python3.13.15, Torch2.10.0+cu130, NumPy2.3.5,
CPU float64 / two threads; PowerShell Core >= 7.3.

Reviewed route: tools/invoke_verification_baseline.ps1 ->
tools/verification_baseline.py -> separate module processes -> fresh verifier.
Run folder: runs/verification-c350-baseline-<new32hex>/.
Publication: docs/verification-run-logs/c350-baseline/latest.log and latest.json,
using tools/publish_verification_log.ps1. Preserve execution HEAD separately from
the publication commit; publication alone does not mean qualification acceptance.

Preflight checks the exact reviewed source, final ExpectedHead, clean tracked tree,
operational READY/review status, no active C, runtime and required parent evidence.
Preflight SKIPPED is not a qualification run and publishes no formal log. Once a
qualification attempt starts, retain and publish its text log on success/failure;
a crash or power interruption must be inspected before any recovery. Do not retry
automatically. Publication failure is recovered from existing log/commit, not by
repeating tests. Do not change the execution branch during native qualification.

A successful future certificate is a candidate until remote review accepts it.
It binds the runtime, historical snapshot, current implementation closure and exact
test IDs; it never serializes old PASS results as current executions. Its routine
reuse checks direct deciding inputs and invalidation triggers. New core/runtime
changes or unknown dependency impact require explicit requalification.

## Inherited regression compatibility seals

C272 manifest:89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
Retainthispermanentsealandimmutableacceptancereferences. Nevereditaccepted/pinned
sourceorteststotrackmutableACTIVEorlatestlogstate.
