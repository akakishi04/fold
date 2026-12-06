# FOLD experiment ledger and handoff

Updated:2026-12-07 Japan time.
Conversation protocol:docs/experiment-conversation-handoff-protocol.md,Current response format v2.

## Formal state

Gate A/B PASSED;Gate C/D PASSED in measured scope;Gate E PASSED;Gate F NOT PASSED.
**C349 ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY).** Saved joint localization
completed with no training or capability change. C348 remains ACCEPTED VALID
NEGATIVE,candidate_gate=false/eligible_seed_count=1. C347 remains accepted
diagnostic evidence;C346/C344 remain ACCEPTED VALID NEGATIVE;C345 diagnostic.
**C350 NOT REGISTERED.** No execution command is available from this acceptance
commit. Do not rerun accepted C344..C349. No production adoption or broader gain.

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

## Next question — pending separate registration

TestordinarymeanCE versusmeanCE+fixedquery-swapauxiliaryobjective onfivefresh
pairedseeds. ForTRAINtargets a,b, gap=(z0[a]-z0[b])+(z1[b]-z1[a]);auxiliaryis
mean softplus(-gap),coefficient1/temperature1,nomargin/search. Preservefull256CE,
normalargmax,architecture,mixed45exposure,2400updates/rates/scorers. Noextra forward.
Positivegapdoesnotguaranteebothanswerscorrect orsupportpreservation;retainCE.
Objectivealsochangesgradientscale/curvature;no uniquemechanismclaim.
C350mustremainNOTREGISTERED untilseparatesource/preregistration,authorQA and
independentcommittedremote-byte review. RegistrationExpectedHeadwillbethenew
readinesscommit,notC349execution/logcommitormainmerge.

## Inherited regression compatibility seals

C272 manifest:89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
Retainthispermanentsealandimmutableacceptancereferences. Nevereditaccepted/pinned
sourceorteststotrackmutableACTIVEorlatestlogstate.
