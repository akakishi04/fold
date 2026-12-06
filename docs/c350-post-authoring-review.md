# C350 post-authoring review

Review date:2026-12-07 Japan time.
Target source commit:2c6514c4d768c215da5bad41f5ef03c9c253595c.
Target tree:af11f8fa54122a12b69cb6fdf68a8ce03c50a965.
Sole parent:91db3b0019aff5c132bad915f89b327729baf06b(C349acceptance-only).
Scope:only7newOWN files;no accepted source/test edits.

post_authoring_review = PASS
post_authoring_review_target = 2c6514c4d768c215da5bad41f5ef03c9c253595c
Review status:committed-byte/static review PASS;runtime gate pending.

## Independent remote-byte evidence

The independent reviewer did not author C350 benchmark/tests/runner/launchers or
preregistration. All7remote source files were fetched throughEOF at the immutable
source commit:270568bytes. RemoteUTF8 content,Gitblob,size,SHA256,payload andlocal
worktree were compared. Manifest was recomputed from the committed benchmark:
47bcdee0a517733761b98f981b596ead5dc46aa729d67fa03ac41c5930c1229a.
Independent review receiptSHA:afe6a0d4e195e418cb4b984212fd350e752ef928547e91b1b44f97b4659cdef5.

| Path | Bytes | Git blob | SHA256 |
| --- | ---: | --- | --- |
| fold_lm/v05_benchmarks/model_c350_query_swap_aux.py | 60723 | b4de8f1b0e1a0bfb35da54ecc325ec8229a15ee3 | 76dc2219d1af5240501582f81ec98bf1609323b1e0425f1705a45abbb60d1e6f |
| tools/c350_execution.py | 46139 | f6bd6fa24b0a7f641ae3cdf1982346d1fdcc2660 | 06dad1b4970e62c68290cf41e6bd74ef70873297ac35a557ee21379d1980a7e1 |
| tests_lm/test_v05_c350_query_swap_aux.py | 69506 | b6105f750c3360a5c065d1c77a75257bbe2c7796 | 7bfb2d45c87dede3d3a75089c7af7e0fafc4eefde223c2ab43851a3bd52f9105 |
| tests_lm/test_v05_c350_execution.py | 70862 | 0736ee27e51ea33ec7b27af60557a17ee8255c7a | 617bdaf94ba49fa8073c3ec430d7a07b0255feceb405b6af0964ddfdd14f468b |
| tools/run_c350.ps1 | 966 | 437a7e4a1d8440df0559ff5ed0a5194c092f1351 | 617c8f76decf5b8e7855092e5e7f2aa4f952350e755b139aba4b8f96556af386 |
| tools/invoke_c350.ps1 | 5067 | afc6316b33644afb1d54c994ef66a03dcd8971ce | f64dc7a8badc98494c1940165293f3ba9c5dde58d6b86d81e3b8714bd832cefd |
| docs/experiment-ledger-addendum-c350-preregistration.md | 17305 | 78de0d4b6dd5bd8b3fc37a651dd98d025d95df61 | 45ed1e0663b7e45a73322cfad04910ec968a95b0bf501e28dff11d8807585115 |

## Executed author QA and exact tested-byte scope

Author runtime:Python3.12.16,Torch2.10.0+cpu,NumPy2.3.5. These are actual author
checks,not the registered Windows Python3.13.15/Torch2.10.0+cu130 execution.
The CP932check substitutes default text-open encoding inside the author Python
process;it is not a full Windows operating-system emulation.

CompleteOWN105=70science+35execution:

| Check | Result | Seconds | Receipt SHA256 |
| --- | --- | ---: | --- |
| Normal | 105/105PASS | 82.841927 | 382f70ed5cfdf6df7ac9c401e17583ad7ef4135ad65050d8c4411904224792d2 |
| CP932default text-open | 105/105PASS | 83.246878 | 72000dc39a10e58806d733687289c64bb51cc8ea85ad34286e8918a7b6d49263 |

For both runs requested=started=success105unique IDs;failures/errors/skips/
expectedfailures/unexpectedsuccesses0. All observed source bytes stayed fixed
within each complete run. Both logs are20912bytes:
normalSHA bbd817db06c65cf5ae02b225a101caa33e12f1750684abbbd7ff341fc2dc2be0;
CP932SHA 3f5f5e16bb4696e2c03d48aaf45eb9e1a1ba629c074d9dad5432d504b8a36380.

After those complete runs,only two preregistration prose passages were clarified:
metadata/targets are validated before optimizer/forward while generatedlogits are
validated afterforward/beforeloss;all10fits finishfirst,then eachstate undergoes
evaluation/reload/replay. Neither clarification changes executablecode,tests,
manifest,counts,scientificconditions or lifecycle. All6executable/test/launcher
files remain byte-identical to both complete105-test receipts. The final
preregistration is17305bytes/SHA45ed1e0663b7e45a73322cfad04910ec968a95b0bf501e28dff11d8807585115.
The original preregistration bytes,original QA receipts and exact2-passage change
were preserved and reconciled separately;do not claim the finaldocument was
byte-identical to the initial105-test snapshot. No needless full test repeat was
performed for these prose-only corrections.
Finalization receiptSHA:
c7ff8ff0e865cdc6e1134acff4c66514a3eb33b4590241af4aed97e7835d4b5f.
The final7files were then checked by the static/inventory pass below and by the
independent committed-byte review.

Finalcompile/import/pyflakes PASS for all4newPythonfiles. Bytecode inspection
covers465codeobjects and3558LOAD_GLOBAL instructions,undefinedbindings0.
FinalstaticreceiptSHA:
97255c006d2b7889454ed47c38f4fe6b91c367d40380fc8980f20a6194c5c0ea.
ActualPowerShell7.5.4ParseFile checksdispatcher/invoke/runner with0errors;
receiptSHA1777defdf9994aa883c8004b92b6ea62b9e2848a48f474eb53ef49edc7034674.
The realPowerShellfixture confirms a Validatefailure invokes neither runner nor
publisher. The actualGitfixture confirmsC350ACTIVE and branch/HEAD/dirtyguards.

Separate authorcomponentruns also pass:science70in84.175794s,receipt
2a744c72ad7a33a395bf97ce9ad814a6eaf0437c2c7ac2644b8e5e73aba1b200;
runner35in3.318010s,receipt
21af06c7b111f002b38d1a5a5bc9ec08e7b06eedc8ee3acf6f06e39002399d94.
These are software/runtime-fixture checks,not C350scientific evidence.

## Author defects resolved before publication

The first runner authorcheck caught the inherited bareACTIVE number348 in the
new Python/PowerShellguards and one corresponding newtestsource assertion.
They were correctedto350,and all35runnerchecks plus bothcomplete105rootruns
passed on the corrected bytes. Initial andintermediate authorlogs remain.
No acceptedfilechanged andno user-nativeC350attemptoccurred.
The two subsequent proseclarifications above were separately reviewed;their
scope and changedbyteidentity areexplicit rather than silently rewriting receipts.

## Actual regression inventory

The real loader constructs7011rawcandidates,minus the sole inherited exclusion:
tests_lm.test_v05_c204_live_v2_mixed_channel_loop.C204Tests.test_33_active_dispatcher_resolves_current_formal_state.
Result7010unique orderedtests/251modules;C3496905IDs/249groups formtheexactprefix;
OWN105=70+35. Every raw module was imported and its actualsuite compared with its
selected IDs. No new exclusion and no mutable-ACTIVE requirement in acceptedtests.

FullID SHA:c3610cee07be9d4a7d654b29a0b5e5cef6e812f547f37d203ad3e0046eebc6b6.
ParentID SHA:e124ea0772891c263c292629de66e4fe57d7c24949a232607f8e5b09723fc681.
OWNID SHA:d2f52d8211f40b1abde5fdcb212ea7c61e70d82beabc410cc11ba239bdeccc61.
This is inventoryverification,not a claimthe full7010nativeWindows suite ran here.

## Scientific contract review

Twoarms(mean_ce,query_swap) andfivefreshmodelseeds350001..350005/orders350101..350105;
10independently stored models,equalinitwithinseed,2400updates/model,identicalmixed45
inputs andrates.005/.0005. All10fits precedeevaluation;perstateevaluation andsaved
reload/replay precedethe nextstate. Native_before/full256argmax remainunchanged.

TRAINcanonicalquerypairgap=(z0[y0]-z0[y1])+(z1[y1]-z1[y0]);aux=mean softplus(-gap).
Candidate=ordinaryfull256meanCE+aux,lambda1/tau1,nomarginorhalfscale. Botharms
computeall4reductions(meanCE,hardmax,aux,combined) without extra neuralforward.
Metadata/targets areverified beforeoptimizercreation andeachforward. Stableloss,
finite-differencegradients,jointrow/targetswap,rowshiftinvariance,identicallogit
opposinggradients andpositive-gap-but-wrong examples arecovered.

Aux<=2meanCE andcandidate<=3meanCE withinregisteredscale-aware1e-12tolerance;
meanCE<=hardmax<=2meanCE. Auxiliarypositivegap neither guarantees bothcorrect
nor support preservation. Full256CE remains;no constraineddecoding/targetleak.
Loss changesgradientscale/curvature aswellas assignment pressure;no uniquely
identified training mechanism or optimal coefficient isclaimed.

Fixedgate:all5candidatecompletegates,all120perseed/domain/split answer/pair
nonregressions againstmeanCE,andall4strictpooledinterioranswer/pairgains.
Strict ties/zeroheadroom remainvalidnegative;no seedfiltering/search/gaterelaxation.
All120normal/terminalrecords and60contrasts conservethe canonical51840answers/
25920pairs. No loss/gap sign overrides a correctnessgate.

## Parent ABI, protection and lifecycle

C349is the immediate diagnosticPASS parent,embeddingC348false/eligible1.
Requireactualprimary/envelopeschemas,writerfields,manifest,work and source/input
maps. Its5-argument savedreconstruction receivesC349out,C348out,dataout,cx,read.
The bridgeC349.parent()(C348).previous().source().base() provides the unchanged
nativecontext. C350training/reconstruction use6/4argumentsrespectively. Older
ancestorbyte/proof checks do notrerunancestor science.

The realC349verify_validation validatesall503parentvalidationfiles,including501
regressionproofs plusreceipt/log,then4science+primary/envelope bringtheparentto509.
Sources972=965+7;inputs11219=10703+509+7. Completeparentmaps and all sourceblobs
remainrequired;everydirect/lazy repositorydecidinghelper mustbepinned,andactual
native model/contextdependency checks failclosed. The reviewer resolved62deciding/
context/runnerfiles:60existinghelpers retain inheritedblobs,plus2OWNPythonfiles.
Full native map materialization is not claimed in this source review.

Validate:guards/compile/import/runtime/sixcleanup/locks/parentsemantics,then
nativeobjectivepreflightonceandfull7010suiteonce. Nativepreflight coversall5
schedules then2arms*2cycles*2families withEnglish/Japanesepairs:16forwards/64rows/
8backwards/0updates,2zero-stepoptimizers,discardedmodelunchanged. Purestructured
receiptverifierbindslambda/tau/configuration/measuredwork/sourceidentity.
Execute reuses bothwith0freshpreflights/fullregressions. Validationproof505plus
closedlog/receipt=507;retention515=6science+primary+envelope+507.
Science andfreshverifierbothfinaluncachedreread11219inputs/507validationoutputs.
No unlockedfallback,eviction,automaticretry orpartialsuccess. Parent/datasemantics
andsavedreconstruction rununder no_neural;newtrainingruns onlyinitsregisteredphase.

Scientificwork:10models/optimizers,24000steps/backwards,1152000TRAINrows,
27420forwards/1480320allrows,109680corecalls/54840querycalls,20stateloads,
1checkpointbundleload/write,network0. Rawlogitpayload672399360bytes isnot totalRAM/disk.
All progress/resultrecords useC350labels. The publisher keeps its10MiBcap.
Independent fixed-output serializer audit includes379complete resultrecords,
nativepreflight and120trainingprogressrecords;conservative total563605CRLFbytes
leaves9922155bytes forvalidation/operationaltext. The previousC349closedvalidation
logwas242071LFbytes. This isnotaboundonarbitraryheartbeat/traceback/validation
text;no arbitrarily stalled duration is guaranteed tofitanyfinitecap. The audit
uses explicitlysynthetic numericvalues forsize only,not scientific evidence.
VolumeauditSHA007382e4c1e17fa0d41381c2bc234f74854703aa0a0f8bb5904b71763b831b6e.

## Readiness gate

This review doesnot claimregistered WindowsValidate or C350sciencehasrun.
The readinesscommit changes onlythisreview,currenthandoff andanexactarchiveof
its8128-byte acceptanceversion(SHAbbb09c58d93435af2342afb228d873d2490ba41030b001e50da38caaf432a8d0).
All7OWNfiles remainbyte-identical tosource2c6514c4d768c215da5bad41f5ef03c9c253595c.
Beforeusercommand,on thecommittedreadinessHEAD runall11historicalhandoffconsumers
andtheactualC350guard;verifyOWN7blobsagain. Recordthatreceiptin mainintegrationnote.
PreserveC272seal andallacceptednativeartifacts. Do notadvancefeaturewhileuserexecutes.
