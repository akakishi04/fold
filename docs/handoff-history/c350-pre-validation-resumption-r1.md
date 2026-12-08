# FOLD experiment ledger and handoff

Updated:2026-12-08 Japan time.
Conversation protocol:docs/experiment-conversation-handoff-protocol.md,Current response format v2.

## Formal state

Gate A/B PASSED;Gate C/D PASSED in measured scope;Gate E PASSED;Gate F NOT PASSED.
**C349 ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY).** Saved joint localization
completed with no training or capability change. C348 remains ACCEPTED VALID
NEGATIVE,candidate_gate=false/eligible_seed_count=1. C347 remains accepted
diagnostic evidence;C346/C344 remain ACCEPTED VALID NEGATIVE;C345 diagnostic.
**C350 ACTIVE / NOT YET JUDGED.** Fixed query-swap auxiliary versus ordinary CE.
C351 NOT REGISTERED. Do not rerun accepted C344..C349. No production adoption
or broader gain.
**C350 operational execution: HOLD — native failure attribution pending.**
No new native validation resumption or execution ExpectedHead is registered.
The earlier 85e89127c2d983a7422b6aef36173a8306fb929d command is historical and
must not be retried. This documentation checkpoint is not readiness/activation.

## Current C350 oracle repair and remaining evidence

Recovery: C350-TEST-ORACLE-R1. Scientific C350-R0 configuration is unchanged.
Source correction:99c205b73a57527c90e33785790f7c907de685eb.
Tree:73963e472d09c21cc7b74f1687dd45f82dfd5c7f.
Record:docs/c350-test-oracle-recovery-r1.md.
Review:docs/c350-test-oracle-review-r1.md.
post_authoring_review = PASS
post_authoring_review_target = 99c205b73a57527c90e33785790f7c907de685eb
Independent remote source-review receipt SHA256: a8a38daccfa61028975196cc5dd16b76a3b99884a193c7caaeeafa84d089f328.
This PASS covers the repaired source bytes, not native Windows execution.

User excerpts show native Validate stopped in regression, a70-test module had
one hash assertion failure in90.050s, formal science did not execute, and formal
log publication was not attempted. The issued ExpectedHead was85e89127...;
actual local attempt HEAD/folder/complete module/plan identity is not yet bound.
The missing FAIL header and assertion call site are still required to identify
which test compared3261ff62... against8008f0e5.... Preserve the failed run files.

Separately, the unchanged original test_11 was reproduced failing on AVX2 and
DEFAULT but passing AVX512. Scalar logaddexp and vector softplus yield small
FP64 rounding differences; exact model-state SHA comparison was inappropriate
for their independent arithmetic equivalence. At update4 the reproduced AVX2
weight difference was8.673617379884035e-19. The user's exact hashes were not
reproduced, so native cause attribution remains unconfirmed.

The repair changes only the unaccepted C350 science test among OWN7. Candidate
FP64 uses atol1e-15/rtol1e-13; all structures/metadata/finiteness are checked.
Loss, gradients before/after clipping, norm, weights and full AdamW state are
compared at every one of4updates. CE and non-FP64/counters/config stay exact.
A one-ULP test and seven rejecting mutations check the numerical oracle.
Production learning and source/checkpoint/input SHA checks are unchanged.

Normal105/105PASS83.115171s;CP932105/105PASS82.452675s;all requested IDs started/
succeeded with no failure/error/skip/xfail/unexpected success. Targeted actual
10/11 tests PASS on AVX512/AVX2/DEFAULT2/2each; these omit unrelated full-fit
class setup and are not Windows verification. Static/free-name/pyflakes/actual
7010-ID251-module loader and PowerShell7.5.4 parsing pass. OWN7 total275084bytes,
science test74022bytes/SHA256b5749baf15e91fc7a5835c1bda68e357eab3805e4925f942ba393a0a780d7ec7.
Other6OWNfiles,manifest,all IDs/counts,inherited pins andscientific gates remain
unchanged. The repaired OWN test has a new sourceblob bound at the sourceHEAD.

Operational HOLD is an instruction in this handoff, not a new launcher predicate.
Do not run invoke_active_v2 with this source/status/main commit as ExpectedHead.
After the missing native evidence is checked, register a separately reviewed
one-attempt resumption at a new readinessHEAD. That attempt must use a new UUID
folder and one complete7010test Validate; no prefix reuse or receipt splicing.
Error/SKIPPED stops again. C351 remains unregistered.

The previous authoritative handoff is retained byte-for-byte at
 docs/handoff-history/c350-pre-oracle-recovery.md:15883bytes/SHA256
c43e4d28ce4d41460319345da7d4a4c9f99f9aa24e8e31f6c964f257c5c388a6.

## Latest accepted evidence

Acceptance:docs/experiment-ledger-addendum-c349-c350.md.
Scientific execution HEAD:83399cf3643c2ba9c69daf2e81934162066f0c79.
Log publication:1aa4982969f88342b58bf819744f7d48c1c5baba;sole parent is execution,
only docs/experiment-run-logs/c349/latest.log and latest.json added.
Publication commit timestamp:2026-12-07T05:59:43+09:00.
Original Windows4084256bytes/SHA256
439bdc7c332691e0941638accef84249555f5c1f004c16ecce3fcc0cceb4bb2a.
GitLF4079267bytes/4989LF reconstructs metadata exactly;LFSHA256
868fa65bec5f8146a109c6cd87dea1cb5ac90ed82d374ee4eadb3efedbc60f73.
Manifest:7abbb846a4882a74433010a3583b1812dcfef3da641fcf82f207b710047cc186.
All7OWN blobs equal reviewed source92a8d237f1d95d13bcceee616672018e7c9392d3.

Full6905tests/249modules PASS3968.009s;failures/errors/skips0;all252supervised
exits0. Actual IDs unique;6825parent IDs/247groups exactorderedprefix;OWN80=48+32.
Sole inherited C204 exclusion unchanged. C341module23132PASS20.612s;this doesnot
identify the old access-violation cause. PID integers can be reused per invocation.
Full ordered-ID SHA:e124ea0772891c263c292629de66e4fe57d7c24949a232607f8e5b09723fc681.
Parent SHA:c4491483c64ab4289549bedc30fcd69169f3fd65772c951921205123e53edd7f.
OWN SHA:bd20b20ce41793df55d09fd870a7ddd7cc619e79ca8c3ae40091d9fa063cb5e6.

Sixcleanupchecks,nativelocks,registeredruntime,parentsemantics,965sources/
10703inputs,503validationfiles and509retainedoutputs pass. Existing58direct/lazy/
context/runnerhelperblobs unchanged. Validatefullsuiteonce;Executereusedwith0extra.
C349hasno ownneuralpreflight;C348proof/preflightattestations verifiedwithout rerun.
Bothscience andfreshverifier finish10703input/503validationuncachedrereads;
run_execution_valid=true atEOF afterbothchildexits0.

Validation receipt:015658a4d3268b1a24a164ba30fc123e8d36d9ab3e7414c898332d46fec398e9.
Closed242071LFbyte validation.log SHA:
0bdd291b243463079814924741b050f08f79a53764f6a7aa4f0b27b04a6c6f80.
503-file closure:ddc4a2af634e81a717a53bb65da15ab101f50c73c6b660e1c641ab9e5a549395.
Root/independent publicsummary reconstructions agree2994667canonicalbytes andpass
pinnedcheck_summary;SHA:b2fad4924843ba5562f6bf9d834e53a4db03330ee439a16f73805acfbf1bf421.
EmbeddedC348summary287644bytes/SHA
c2ae79199d0ca6929390b63671e47b2089431703c84f9b193ee168c26a293242.
All845publishedfailedcoordinates independentlyreconciled. Successfulindividual
gatecoordinatesremaininnativeartifact;publicnormal-supportcoordinates areseparate.

Fullnativeprimary/envelope,tensors,individualmoduleproofs andsource/inputmaps were
notseparatelydownloaded. Their checks are attributed to the pinnednativeverifier;
publicarithmetic verification isnotrawtensorreplay. LaterPCshutdowncause andcurrent
localartifacthealthremainuninspected. Attachedvalidation.logwasexactacceptedC347,
not a new C349 attempt. Preserve local runs;no rerun is needed.
Independent executionauditSHA:
ce6c47b86d34d92932d4f09e90bc13803347f454c14cc1b8f399b5427325c007.
Independent scientificauditSHA:
5cca870f9da9da5d262d3e9083ceb06cba908b80351099f66cdd388b493f8194.

## C349 deciding findings and interpretation

All15savedstates/5seeds/3arms/6domains/2splits/3profiles/bothlanguages retained.
Local6480/order3240cells,matched4320/2160;normal77760answers/38880pairs,
matched51840/25920. All120comparisons have16jointcells includingzeros=1920.
Eachcellcontains4x4supporttransitions andall3terminalobjectivecontributions.
Exactcounts andregistered1e-12lossconservation pass;180normal/terminalrecords and
120terminalcontrasts preserved. No childtraining/forward/backward/update/model
stateinstall/newcheckpoint/network. Oneevaluation/trace/measurementloadperownpass.

Failedlocal/ordercells:meanCE28/11,hardmax474/236,smoothmax66/30;total568/277.
No mask-onlylocalfailure;normal-only/mixedcounts13/15,8/466,11/55respectively.
C348candidatefalse/eligible1 andallsubgates unchanged;GateFNOTPASSED.

Interior smooth-minus-hardmax TRAINanswers+190/pairs+192,HOLDOUT+135/+93.
HOLDOUT143pairrescues include141same-to-distinct,50regressionsinclude46distinct-to-same.
Seed348004alone contributes+180answers/+120pairsHOLDOUT;otherfour-45/-27.
This isdescriptive decomposition,notseedselection.

AgainstordinaryCE,TRAIN20answerrescues/171regressions=-151;6pairrescues/
153regressions=-147. Of153pairregressions148change distinct-to-same.
HOLDOUT11answerrescues/126regressions=-115;5pairrescues/84regressions=-79.
Of84pairregressions76change distinct-to-same,contributing-99answers. The126answer
regressionsare60wrong_observed+66absent_digit;outside_catalog0. Keepfull256decoding.

Jointcounts resolveoverlap,nottrainingcausality. Nooptimizer,gradient-starvation,
capacity,convergence,clipping,temporalforgetting orbroadergeneralizationclaim.
Sameanswerswithinapairarenotoneglobalconstant;distinctanswerscanbothbewrong.

## Preserve accepted artifacts and historical failures

C349folder:runs/c349-saved-smoothmax-localization-57424d12dcda474ba7f98644b244ac74/.
Primaryscience/summary.json:
cf58f870cf0448f431f1b5831af413bcea86b5354495579d9f23e3e1bd438c4f.
Envelope:a023a250adaa2dbf4ad7e597593e43beb54bcfedea6f7e38783394530e136a9b.
Schemas:fold-c349-diagnostic-v1/fold-c349-execution-envelope-v1;statusPASS,
diagnostic_execution_valid=true,capability_gate_applicable=false,GateFfalse.
Preserve509=4science+primary+envelope+503validation;503=501proofs(3+2*249)+receipt/log.

C348execution4743cb7ff4a40b0266043aaabbbbed205b7403b8,publication325b023fd4e7aa3a23f928e8878b04d03fdd442b,
acceptedat8978ac70ca95ad7c04699de6064caf2cfbb22c58.
Folder:runs/c348-pair-smoothmax-7e45e0d072164a6997a4a3aa6d220a44/.
Primary013dc63776e33eec39fbbc4efda3a78b1bbfa53124f38240d6437d7df1d8bb91;
envelope6ea531b4578340f759632ecd15a308edfd79ae29a06d635dd90ba2cd2d75fc5f.
Preserve507outputs,including499validation/preflightproofs. All15fits2400updates,
36000total;candidatefalse/eligible1. Details:c348-c349addendum.

C347execution1adf3afc65e17496492fce28ed251c55e7b3490a,publication275fef68c150e1e407c170792bf5ce009208638e,
acceptedat0331f737e34951496eaff8290b48b0d438071374;preserve501outputs andancestors.
OriginalfailedValidate staysSKIPPED;R1UNRESOLVED;R2operationalNON_REPRODUCED.
OriginalAVcauseunknown;oneC347resumptionopportunityconsumed. Noacceptedparentreruns.

Pre-acceptancehandoffarchivedexactlyatdocs/handoff-history/c349-pre-acceptance.md,
14606bytes/SHA2f4649f8161e27342243da171811f7345789ba8b4768fa2dc833fda1dd3a8dc4.

## Historical C350 original registration and readiness

Experiment:C350-v5b-query-swap-aux. Stage:V5-B-QUERY-SWAP-AUX.
Executionrevision:C350-R0;timeoutcleanup:C344-R1.
Acceptancecommit:91db3b0019aff5c132bad915f89b327729baf06b.
Reviewedsource:2c6514c4d768c215da5bad41f5ef03c9c253595c.
Sourcetree:af11f8fa54122a12b69cb6fdf68a8ce03c50a965;only7newOWNfiles.
Original source-review status:PASS.
Original source-review target:2c6514c4d768c215da5bad41f5ef03c9c253595c
This section records the original pre-command checkpoint;current recovery is above.
Original review status:committed-byte/static review PASS;runtime gate was pending.
Review:docs/c350-post-authoring-review.md.
Preregistration:docs/experiment-ledger-addendum-c350-preregistration.md.
Manifest:47bcdee0a517733761b98f981b596ead5dc46aa729d67fa03ac41c5930c1229a.

Independentnon-authorfetchedall7remotefilesthroughEOF:270568bytes;exactGitblob/
SHA256/worktree/finalpayloadidentity. Recomputedseal,actualinventory,freeglobals,
Python/PowerShell,parentwriter/ABI,protection,receipts,lifecycleandscientificmath
reviewed. ReviewreceiptSHA:afe6a0d4e195e418cb4b984212fd350e752ef928547e91b1b44f97b4659cdef5.
No acceptedsource/test changes atoriginalregistration. The laterValidatefailed
before science;current operationalHOLD supersedes theoriginalreadiness.

Acceptancehandoffarchivedexactlyatdocs/handoff-history/c350-pre-activation.md,
8128bytes/SHA256bbb09c58d93435af2342afb228d873d2490ba41030b001e50da38caaf432a8d0.
Theoriginalreadinesschangedonlydocumentation;its7OWNwereidenticaltotheoriginal
reviewedsourcecommit. That historicalidentitydoesnotcover thelateroracle repair.
Beforeusercommand,the11historicalhandoffconsumersandactualC350guardmustpasson
committedreadinessHEAD. Recordfinalreceiptinmainintegrationnote. Sourcecommitand
mainmerge aredifferentfromexecutionExpectedHead. Freezefeatureduringuserexecution.

## Historical C350 original author verification and unchanged inventory

Complete105/105normalPASS82.841927s and105/105CP932-default-text-open simulation
PASS83.246878s;requested=started=success105uniqueIDs;allfailure/error/skip/xfail/
unexpectedsuccess0. AuthorPython3.12.16/Torch2.10.0+cpu/NumPy2.3.5;notnativeWindows.
Normalreceipt382f70ed5cfdf6df7ac9c401e17583ad7ef4135ad65050d8c4411904224792d2;
CP932receipt72000dc39a10e58806d733687289c64bb51cc8ea85ad34286e8918a7b6d49263.

Atoriginalregistration,the6executable/test/launcherfileswereexactlythoseQAbytes.
That historicalidentitydoesnotcover thelateroracle repair. Onlytwo
preregprosepassageswereclarifiedafterQA:metadata/targetsversuslogitvalidation
ordering,andper-stateevaluation/replayafterallfits. Finaldoc17305bytes/SHA
45ed1e0663b7e45a73322cfad04910ec968a95b0bf501e28dff11d8807585115.
Separatefinalizationreceiptc7ff8ff0e865cdc6e1134acff4c66514a3eb33b4590241af4aed97e7835d4b5f
preservesoriginaldoc/QA andprovesnoexecutable/manifestchange;finalstaticandremote
reviewbindthefinal7files. Do notmisstatethefinaldocasunchangedsinceinitialQA.

All4newPythonfilescompile/import/pyflakesPASS;465codeobjects/3558global-loads,
undefined0. Staticreceipt97255c006d2b7889454ed47c38f4fe6b91c367d40380fc8980f20a6194c5c0ea.
ActualPowerShell7.5.4parsesdispatcher/invoke/runner0errors;realPSfixtureproves
Validatefailurecallsneitherrunnernorpublisher. ActualGitguardfixturepasses350.
Initialauthorstale348ACTIVEtokensandnewsourceassertionwerefixedbeforepublication,
followedbycomplete35runnerand105+105rootPASS. At that original pre-commandcheckpoint,no user-nativeC350attempthadoccurred.
This is historical;the subsequent nativeValidatefailed asrecordedabove.

Actualraw7011minussoleinheritedC204exclusion=7010uniquetests/251modules.
OWN105=70science+35execution;parent6905IDs/249groups exactorderedprefix.
FullID SHA:c3610cee07be9d4a7d654b29a0b5e5cef6e812f547f37d203ad3e0046eebc6b6.
ParentID SHA:e124ea0772891c263c292629de66e4fe57d7c24949a232607f8e5b09723fc681.
OWNID SHA:d2f52d8211f40b1abde5fdcb212ea7c61e70d82beabc410cc11ba239bdeccc61.
No newexclusion oracceptedtestedit;fullnative7010success hasnotbeenestablished.

## C350 one question and fixed intervention

Doesfull256ordinarymeanCEplusfixedquery-swapauxiliaryimprovecompletequerypair
bindingagainstordinaryCEwhileretainingeveryoriginaldomain? Fresh5pairedseeds
350001..350005/orders350101..350105;armsmean_ce/controlandquery_swap/candidate.
10independentmodelstates,equalinitwithinseed;FIT_RNG614000. Noacceptedmodelreuse.

TRAINcanonicalpairtargets a,b:gap=(z0[a]-z0[b])+(z1[b]-z1[a]);aux=mean24softplus(-gap).
Candidate=mean48full256CE+aux;control=mean48CE. Coefficient1/temperature1,nopositive
margin,halfscale,searchorratecompensation. Botharmscomputeall4reductionsmeanCE,
hardmax,aux,combined;onlyselectedbackwarddiffers. Noextraneuralforward.

Metadata/targetsvalidatedbeforeoptimizerandeachforward;finiteCPUfloat64full256
logitsvalidatedafterforward/beforeloss. Auxiliarygapinvarianttoindependentrowlogit
shiftsandjointrow/targetswap. Positivegapcanstillhavewrongargmax/absentvalues;
retainfull256CE/normalfirst-indexargmax,nooutputfilterorpairwiseinferenceassignment.
HOLDOUTtargetsonlyscore. Auxiliaryalsochangesgradientscale/curvature;nounique
mechanism,optimalcoefficient,convergence,capacityorexternalgeneralizationclaim.

Fixed14256parameters/3328core/64slots/max64tokens/native_before;CPUfloat64threads2.
Eachmodel2400updates(1200cycle twice),115200TRAINrows,3168000nonpaddingtokens,
48rows24pairs/step,identicalmixed45streams/masks/schedules. Rates.005/.0005,
continuousAdamWbetas.9/.999eps1e-8decay0clip1,nonewarchitectureorprompts.
PerlogicalTRAINrowexposureoriginal2/3=200,4/5=50,6=0,interior4=100acrossprofiles.
Original6TRAINnames/promptsunfitted;allmasked/HOLDOUTunfitted. No parentglobalmutation.

## C350 fixed gate, workload and interpretation

Scorerthresholdsremainaccuracy.90,pair.80,evidence/querydrop.35,bothorder.80.
All5candidatecompletegatesmustpass;everyseed*6domains*2splits requiresnonnegative
normalanswerANDpairgainvsmeanCE=120inequalities. PooledinteriorTRAIN/HOLDOUT
answerANDpairgainmustallbestrictlypositive(4endpoints). Reportheadroom;stricttie/
zeroheadroomstaysvalidnegative,noreseed/filter/relaxation. Loss/gapsignsnever
rescuefailedgates. GateF/productionfalseinthisboundedexperiment.

All10fitsfinishfirst;eachsavedstateevaluation/reload/replaythenfollows114views,
exactargmaxandinherited1e-9logitreplay. All120normal/support/terminalrecords,
51840normalanswers/25920pairs and60contrastsretainall4objectivecolumns. Correct,
wrong_observed,absent_digit,outside_catalogandwithinpaircollapsecountsremain.

ScientificWORK10models/optimizers,24000steps/backwards/updates,1152000TRAINrows,
27420forwards/1480320allrows,109680core/54840querycalls,20stateloads,1bundleload/
checkpointwrite,network0. Rawlogitpayload672399360bytes,not totaldisk/RAM. Author
fixtures,nativepreflight andverificationreconstruction areseparateaccounting.

## C350 execution, retention and stop

Nativeenvironmentstays.venv-py31315:Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5,
CPUfloat64threads2;PowerShellCore7.3+. Branchfeat/sft-target-loss.
Routeinvoke_active_v2->invoke_c350->run_c350->c350_execution.
Runprefix:runs/c350-query-swap-aux-<id>/.

ImmediateC349schemafold-c349-diagnostic-v1/fold-c349-execution-envelope-v1,
diagnosticPASSembeddingC348false/eligible1. Parentsemantic_recheck(out,C348out,
dataout,cx,read)5argsunder no_neural. CorrectnativebridgeC349.parent().previous().
source().base();actualC349verify_validation bindsall503parentproof/receipt/logfiles
plus4science+primary/envelope=509. Never rerunacceptedparent science.

Sources972=965+7;inputs11219=10703+509+7. Fullinheritedmaps/bytesrequired;all
actualdirect/lazydependencies mustbepinned,nounprotectedfallback. Validateguards,
compile/import/runtime/sixcleanup/locks/parentproofs/semantics precedenativeobjective
preflightONCEthenfull7010suiteONCE. Preflightall5schedules and2arms*2cycles*2families
withEnglish/Japanesepairs=16forwards64rows8backwards0updates,2zero-stepoptimizers,
discardedstateunchanged. Structuredreceiptboundtoexactsource/manifest/config.

Validatecloseslogbeforeexclusiveboundreceipt;failurelocalSKIPPED/noformalpublish.
Executeverifies/reuses507validationclosurewith0extraFullsuites/nativepreflights.
Aftertrain/persist/replay,savedsemanticreconstructionunder no_neuralandseparate
freshverifier;bothfinalpathsuncachedreread11219inputs/507validationfiles.
Ownproof505=3+2*251;retention515=507+6science+primary/envelope. PreserveallC349509,
C348507andancestors. Noautomaticretry/eviction/unlockedfallback.

Sixoutputs:experiment-plan.json,training-traces.json,trained-models.pt,evaluations.pt,
measurements.json(dictscores/terminal/terminal_contrasts),validation-summary.json.
Primaryfold-c350-trained-v1;envelopefold-c350-execution-envelope-v1.
Error/SKIPPEDstops;publish-onlyfailuremeansrecoverexistinglog,notrerunscience.
Complete+push->remoteC350formalreview. C351NOTREGISTEREDuntilC350judgment.

## Inherited regression compatibility seals

C272 manifest:89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
Retainthispermanentsealandimmutableacceptancereferences. Nevereditaccepted/pinned
sourceorteststotrackmutableACTIVEorlatestlogstate.
