# FOLD experiment ledger and handoff

Updated:2026-12-06 Japan time.
Conversation protocol:docs/experiment-conversation-handoff-protocol.md,Current response format v2.

## Formal state

Gate A/B PASSED;Gate C/D PASSED in measured scope;Gate E PASSED;Gate F NOT PASSED.
**C348 ACCEPTED VALID NEGATIVE.** Valid fixed-tau pair-smoothmax execution,
candidate_gate=false/eligible_seed_count=1. C347 remains ACCEPTED PASS
(DIAGNOSTIC INTEGRITY ONLY);C346/C344 remain ACCEPTED VALID NEGATIVE.
C345 remains accepted diagnostic evidence. No production adoption or broader capability gain.
**C349 ACTIVE / NOT YET JUDGED.** Saved smoothmax gate and joint error localization.
C350 NOT REGISTERED. Do not rerun accepted C344..C348.

## Latest accepted evidence

Acceptance:docs/experiment-ledger-addendum-c348-c349.md.
Scientific execution HEAD:4743cb7ff4a40b0266043aaabbbbed205b7403b8.
Log publication:325b023fd4e7aa3a23f928e8878b04d03fdd442b;sole parent is execution,
only docs/experiment-run-logs/c348/latest.log and latest.json added.
Original Windows661650bytes/SHA256
82a41cf966672b7848a1bc78113f2d83ca190b6e97bc2a35937ca401cf79ad0a.
Git LF657524bytes/4126LF reconstructs metadata exactly;LF SHA256
9f7e193bc0d821d195cde337ad55183995197e73c1d19dbc6b9301af425cd571.
Manifest:305b1c3d486d012c0ac5647c39f9af1dc478b74a43170349faa69327826c2b4b.
All7OWN blobs equal reviewed sourcec31c304b9d24a90bc6db6c9f4bb7416bbc9cd0d4.

Full6825tests/247modules PASS3634.299s;failures/errors/skips0;all250supervised exits0.
Actual selected IDs unique;6724parent IDs/245groups exact ordered prefix;OWN101.
No new exclusion;sole inherited C204 exclusion unchanged. Module process identity
is checked per invocation;OS PID integers can be reused. C341module23132PASS.
Full ordered-ID SHA:c4491483c64ab4289549bedc30fcd69169f3fd65772c951921205123e53edd7f.
Parent SHA:28b5c7fc80732b94cdb32f94f241cc142dff3e9da0dc68fdba26ded270ffef58.

Sixcleanupchecks,native locks,registered runtime,parent semantics,958sources/
10189inputs,499validation files and507retained outputs pass. Validate ran native
preflight once and full suite once;Execute reused each with0additional executions.
Both science and fresh verifier completed10189input/499validation uncached rereads;
run_execution_valid=true. All15fits2400updates,36000totalupdates,41130forwards,
2220480rows;network0. Diagnostic/test/preflight accounting remains separate.

Validation receipt:be08dcb34b80150d606e75bd83c181c9f379e2917ce726b48a661e17b9a64fd9.
Closed249480LFbyte validation.log SHA:
191a4505da46c1c4cda2eef674cf6bfdb35462768297360333f53ce7710b4f47.
499-file closure:fdf893e6af9723d5792b8a854fbd8e2d10bf45979b464269a77b742db09bcf54.
Native preflight:faf8db1b664f8577fa7528b8b7dd0feab5dc29cb3cba9325ea8812514d2aeed6.

Root and independent full public-summary reconstructions pass pinned check_summary:
287644canonical bytes/SHA256
c2ae79199d0ca6929390b63671e47b2089431703c84f9b193ee168c26a293242.
This checks public arithmetic/gates,not a raw-tensor replay. Full native primary/
envelope,raw artifacts,individual module receipts and source/input maps were not
separately downloaded;their verification is attributed to the pinned native verifier.
Independent execution audit SHA:
b9235c1078cc9b0c66d7137e243b9f19065bc8cdc8438625858db73b04fadfc5.

## C348 deciding metrics and interpretation

Candidatefullpass1/5;nonnegative102/120vsmax and98/120vsmeanCE;strict interior
all4positive;finalfalse/eligible1. All candidate threshold/scorer conditions remain
fixed;Gate F NOT PASSED. Smoothmax retention4/5,interior1/5.

InteriorTRAIN answers/pairs:meanCE2812/1373,hardmax2471/1034,smoothmax2661/1226
(outof2880answers/1440pairs). HOLDOUT:1405/685,1155/513,1290/606(outof1440/720).
Smooth-minus-hardmax:TRAIN+190/+192,HOLDOUT+135/+93;againstmeanCE:-151/-147,-115/-79.
Seed348004alone contributes+243/+241TRAIN,+180/+120HOLDOUT;otherfour total
-53/-49,-45/-27. All5remain included;this decomposition is not an exclusion.
MeanCEbeats smoothmax interior answers in4seeds,ties348003inbothsplits.

Hardmax348004fails72local+36order cells ineachof6domains. InteriorHOLDOUT72answers,
0bothpairs,144collapsedpairs;sameseedsmoothmax252/120/19,meanCE275/131/11.
Same-answer within each pair does not establish one constant prediction globally.
PooledHOLDOUTcollapsedpairs:meanCE33,hardmax205,smoothmax103;absentdigitanswers2/158/76;
wrongobservedanswers33/127/74. Separate aggregate counts do not establish exact
joint overlap with rescues/regressions. Loss signs never rescue failed accuracy gates.

The supported result is a negative for fixedtau1/rates.005/.0005/2400updates and
this5seedcohort. No all-temperature claim,optimizer-cause,capacity,convergence,
gradient-starvation,clipping or temporal-forgetting claim. Do not reseed or tune
after seeing results. Cross-C cohorts are not paired objective-by-rate evidence.

## Preserve accepted artifacts and historical failures

C348folder:runs/c348-pair-smoothmax-7e45e0d072164a6997a4a3aa6d220a44/.
Primaryscience/summary.json:
013dc63776e33eec39fbbc4efda3a78b1bbfa53124f38240d6437d7df1d8bb91.
Envelope:6ea531b4578340f759632ecd15a308edfd79ae29a06d635dd90ba2cd2d75fc5f.
Schemas:fold-c348-trained-v1/fold-c348-execution-envelope-v1;scientificstatusFAIL,
scientific_execution_valid=true,capability_gate_applicable=true,
gate_f_candidate=false,production_adoption=false.
Preserve507=6science+primary+envelope+499validation/proofs. Those499include497
regression proofs AND validation-receipt.json/log. Preserve all501C347outputs and
inherited ancestors;do not delete or rerun accepted parents.

C347execution1adf3afc65e17496492fce28ed251c55e7b3490a,publication275fef68c150e1e407c170792bf5ce009208638e,
accepted diagnostic at0331f737e34951496eaff8290b48b0d438071374.
C347folder:runs/c347-saved-loss-transition-6662846d93544098aa659c15d4bc0320/.
Primary35964790f9984e595ca2dcf2c69d9b6805c1aedff66f716022be26b59c451605;
envelope9db39d0445522afccf3c5701e167a5a466632fc854e89c4edae59f4b6f0f0f5e.
Original C347failedValidate remainsSKIPPED;R1UNRESOLVED;R2operationalNON_REPRODUCED.
Original AVcause remainsunknown;fullsuccess doesnotprove repair. One registered
C347resumption opportunity consumed. Detailed accepted history:c347-c348 addendum.

Pre-acceptance handoff archived exactly atdocs/handoff-history/c348-pre-acceptance.md,
15932bytes/SHA399224f3470bfd54751f9e59e825436589612235ca7b364beddde2f76dbc439c.

## C349 reviewed registration and readiness

Experiment:C349-v5b-saved-smoothmax-localization.
Stage:V5-B-SAVED-SMOOTHMAX-LOCALIZATION. Revision:C349-R0;cleanup:C344-R1.
Acceptance commit:8978ac70ca95ad7c04699de6064caf2cfbb22c58.
Reviewed source:92a8d237f1d95d13bcceee616672018e7c9392d3.
Source tree:321c31859cbef45283179e28178da1f6463d0d25;only7newOWN files.
post_authoring_review = PASS
post_authoring_review_target = 92a8d237f1d95d13bcceee616672018e7c9392d3
Review status:committed-byte/static review PASS; runtime gate pending.
Review:docs/c349-post-authoring-review.md.
Preregistration:docs/experiment-ledger-addendum-c349-preregistration.md.
Manifest:7abbb846a4882a74433010a3583b1812dcfef3da641fcf82f207b710047cc186.

Independent reviewer fetched all7remote files throughEOF:209495bytes,exactGit
blob/SHA256/worktree/authorreceipt equality. Seal,actualtestinventory,380codeobjects/
2691global-load bindings,Python/PowerShell,parentwriter/ABI,sourceprotection,
receipt/lifecycle/reporting andjoint scientific semantics allPASS;no blocker.
Independent review receiptSHA:
a39fd24613da13a6b20ab7a801ccb4ef9a84ccc2f7184c676fd0784d270e8431.
All58existing direct/lazy/context/runner helpers retain acceptedblobs. Fullnative
source maps were not separatelydownloaded;coverage relies on the unchanged pinned
chain,exact map reconstruction andfail-closed actual dependency checks.

Only the finaldocumentation readinessHEAD containing this PASS is execution
ExpectedHead. Sourcecommit andmainmerge aredifferent identities. OWN7remain
byte-identical. Before theusercommand,the11historicalhandoff consumers andactual
C349guard mustpass onthecommittedreadinessHEAD. Do notadvance featurewhileuserexecutes.
Acceptancehandoff archived exactly atdocs/handoff-history/c349-pre-activation.md:
7792bytes/SHA2562e6a67462bce4c4f49e34c6413e698a008533e3fb3203c4e7bf281406f8223f4.

## C349 author verification and actual inventory

Complete80/80normalPASS63.100844s and80/80CP932-default-text-open simulationPASS
66.491001s;requested=started=success80uniqueIDs,allfailure/error/skip/xfail/unexpected
success counts0. ActualauthorPython3.12.16/Torch2.10.0+cpu/NumPy2.3.5.
All4ownedPythonfiles compile/import/pyflakesPASS;380codeobjects/2691global loads,
undefined0. ActualPowerShell7.5.4 parsesdispatcher/invoke/runner with0errors;
realPowerShellfixture provesValidatefailure callsneitherrunnernorpublisher.
Final7files areexactlythose tested;no subsequent source normalization or edits.

Normal receiptSHA3563e36f1236b1e7175b03adabd62928ce2f5968a5e68ae568bf7755e47606fe.
CP932 receiptSHA69486b0e5c89a4f8bdf64067a0ffb925a57c0606eb70ecada911bbe6f72891e5.
Static receiptSHA9020ef373df9408bd49bd0bdaf7d052bd27476a3340394c56f24a12a6908d06f.
These author checks do not replace registeredWindowsValidate orC349native science.
Draftauthor metadata/negativefixture defects were corrected beforefinalcompleteQA;
no user-native C349attempt hasoccurred.

Actual loader:6906rawcandidates minussoleinheritedC204exclusion =6905uniquetests/
249modules;OWN80=48science+32execution. Parent6825IDs/247groups exactorderedprefix.
FullID SHA:e124ea0772891c263c292629de66e4fe57d7c24949a232607f8e5b09723fc681.
ParentID SHA:c4491483c64ab4289549bedc30fcd69169f3fd65772c951921205123e53edd7f.
OwnID SHA:bd20b20ce41793df55d09fd870a7ddd7cc619e79ca8c3ae40091d9fa063cb5e6.
No acceptedtest edit,newexclusion orscientificconditionchange.

## C349 one question and fixed diagnostic

Which joint correctness,query-collapse andanswer-support transitions accountfor
C348's aggregatehardmaxrecovery andresidualordinaryCEregressions? Saved-onlyall15
states/5seeds348001..348005/3arms/6domains/2splits/3profiles/bothlanguages.
Candidatepair_smoothmax;controlspair_max andmean_ce. No newtraining,seeds,prompts,
rate/tau search,checkpoint selection,predictionrepair orsubgroup filtering.

UnchangedC330numericgates:accuracy.90,pair.80,evidence/querydrop.35,bothorder.80.
Local6480/order3240cells,matched4320/2160gatetransitions. Replaceonlyhistorical
exposurelabels withidenticalC348mixed45exposureperlogicalTRAINrow:
original2/3=200,original4/5=50,original6=0,interior4=100acrossallprofiles.
Original6TRAINnames/prompts andeverymasked/HOLDOUTview wereunfitted.

Normal77760answers/38880canonicalquerypairs;matched51840answers/25920pairs.
All180normal/terminal summaries and120contrasts exactlybindC348. Eachcomparison
hasall16pair-correctness(CC/CW/WC/WW)-by-collapse(distinct/sameineacharm)cells:
1920total,includingzeros. Eachcellcontainsfull4x4support-kindtransitionmatrix
(correct,wrong_observed,absent_digit,outside_catalog) andall3terminalobjective
lossstatistics withwhole-comparison denominators. Eachjointpartition isdisjoint;
countsandlosscontributions conserveallparentnormal/contrast/support/collapsevalues.
PairWincludesone-correct;collapsedwithinpairdoesnotmeanoneglobalconstantanswer.

C348measurements isdictscores/terminal/terminal_contrasts;explicitadapterchecks
actualwriterfields,notolderlistshape. Fullsavedrawscores,traceidentities,replay,
normalcountsandstateflagsarereconciled. Outputsretainatomicpairmetadata andjoint
matches. Bothnormalandfailedgatecoordinatesarepublished;all845parentfailedcells
(568local/277order) areincluded. All5seedsstay;348004contributionisdescriptive.

PASSmeansdiagnosticintegrityonly;C348candidatefalse/eligible1andallsubgatesremain
unchanged. No causaloptimizer,gradientstarvation,capacity,convergence,clipping,
temporalforgetting,externalgeneralization orcapabilitygainclaim. GateFNOTPASSED.

## C349 execution, retention and next stop

Nativeenvironment stays.venv-py31315:Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5,
CPUfloat64threads2;PowerShellCore7.3+. Branchfeat/sft-target-loss.
Routeinvoke_active_v2 -> invoke_c349 -> run_c349 -> c349_execution.
Runprefix:runs/c349-saved-smoothmax-localization-<id>/.

ImmediateparentC348trainednegative uses4argsemantic_recheck(out,data_out,cx,read).
Childrun_diagnostic/semantic_recheck use5args(out,parent_out,data_out,cx,read).
Allsavedanalysis/reconstruction/reporters inside no_neural;no childnative training
preflight. ActualC348verify_validation binds all499parentvalidationfiles andnative
preflightreceipt/envelope1Validate/0Executecounters. Never rerunacceptedC348.

Sources965=958+7;inputs10703=10189+507parentoutputs+7OWN. Validateperformsguards,
compile/import,runtime,sixcleanup,locks,parentproofs/savedsemantics/dependencies,
thenfull6905tests/249isolatedmodulesonce. It closesvalidation.log beforeexclusive
receipt. Validatefailure islocalSKIPPED,experiment_executed=False,publish_attempted=False.
Executeverifiesandreuses503-fileclosure,0additionalfullsuites;separatefreshverifier
reconstructssavedresults. Bothfinalpaths uncachedreread10703inputs/503validationfiles.

Ownvalidation503=501proofs(3+2*249)+receipt/log;successorretains509=503+4science+
primary/envelope. Parent507andallancestorsremainrequired;noeviction/unlockedfallback.
ScientificWORK15records90domains,allgate/jointcountsabove;oneevaluationbundle,
onetraceJSON,onemeasurementJSONloadperowndiagnostic/reconstructionpass.
Training/forward/backward/optimizer/modelstateload/newcheckpoint/network0 inchild
science;parentreconstruction,historicalfixturesandrepeatedpassesareseparate.
Fouroutputs:diagnostic-plan.json,gate-localization.json,normal-joint-transitions.json,
validation-summary.json. Primaryfold-c349-diagnostic-v1;envelopefold-c349-execution-envelope-v1.

Publisherfixedreportbound6282386CRLFbytesleaves4203374before10MiBcapforvalidation/
operationaltext;thisdoesnotboundarbitrarilystalledheartbeats. Preserveexistingruns.
UserblockAST-parsesdispatcher;dispatcherparseslauncher;launcherparsesrunner.
StaleHEAD/wrongbranch/dirtytree/nonuniqueACTIVE staysSKIPPEDwithoutformalpublication.
Error/SKIPPEDstopswithoutautomaticretry. Publish-onlyfailure istransportrepair,
notpermissiontore-executetheacceptedresult. Completion+push -> remoteC349logreview.
C350 remainsNOT REGISTERED untilC349formaljudgment. Freezefeatureduringexecution.

## Inherited regression compatibility seals

C272 manifest:89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
Retain this permanent seal and immutable acceptance references. Do not edit
accepted/pinned source or tests to track mutable ACTIVE orlatestlog state.
