# FOLD experiment ledger and handoff

Updated:2026-12-09 Japan time.
Conversation protocol:docs/experiment-conversation-handoff-protocol.md,Current response format v2.

## Formal state

Gate A/B PASSED;Gate C/D PASSED in measured scope;Gate E PASSED;Gate F NOT PASSED.
**C350 ACCEPTED VALID NEGATIVE.** Execution valid;candidate_gate=false/eligible3.
C349 remains ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY);C348 remains ACCEPTED VALID
NEGATIVE/candidate_gate=false/eligible1. C347/C345diagnostic acceptance and
C346/C344valid negatives remain fixed. No production adoption or broader gain.
**C351 ACTIVE / NOT YET JUDGED.** Saved-only query-swap localization.
C351 post-authoring review is PASS; native validation and diagnosis remain pending.
Do not rerun accepted C344..C350. C350-VALIDATION-RESUMPTION-1 is complete andconsumed.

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

## Active experiment — C351

Experiment: C351-v5b-saved-query-swap-localization.
Stage: V5-B-SAVED-QUERY-SWAP-LOCALIZATION; execution revision C351-R0.
Question: which unchanged local/both-order gate coordinates explain C350's
remaining original6 failures, and which matched normal answers/pairs are rescued
or regressed by query_swap versus ordinary meanCE?

Preregistration: docs/experiment-ledger-addendum-c351-preregistration.md.
Independent review: docs/c351-post-authoring-review.md.
C350 acceptance commit: 8367f1da57962fa61a64d05ec6cfcf1f68669e93.
Reviewed C351 source commit: de988c6f1025c0180cedfa522820a5b1d3aec6ac.
post_authoring_review = PASS
post_authoring_review_target = de988c6f1025c0180cedfa522820a5b1d3aec6ac
Independent remote review receipt SHA256:
5ff68da647ab44abc0e64df22bc34e720b234fe8c075655ea38c4a17ade3364e.
Manifest: 2156c4393ac49a85d764f3681c6d4d8d5d6d0ea45de7820186b82c587868eb1a.

This readiness changes documentation only; all7 reviewed OWN files remain exact,
204392 bytes. The final documentation-only readiness commit is the execution
ExpectedHead supplied in the reviewed user command. Source commit and main merge
are different roles and must not replace that execution identity.

## C351 scope, workload and fixed diagnostic gate

Retain all10 saved states /5 seeds /2 arms /6 domains /2 splits /3 profiles /
both languages, including all successes and failures. Original6 is a reporting
focus and has zero training exposure even for its TRAIN-labeled value partition.
Canonical data, prompts, full256 argmax, pair metadata, all thresholds and all
accepted parent summary/subgate fields remain fixed.

Saved work:4320 local/2160 both-order cells;2160/1080 matched gate transitions;
51840 normal answers/25920 pairs;25920/12960 matched answer/pair transitions;
120 support summaries,60 comparisons,120 terminal records with all4 objectives,
60 terminal contrasts. Complete support4x4 and collapse2x2 margins include zero
cells; per-pair records retain joint context. No new joint loss matrix.

Own training/forward/backward/optimizer/state-install/checkpoint/network counts
are all0. Parent saved checkpoint reading and historical software fixtures have
separate accounting. PASS requires complete deterministic reconstruction and
protected evidence; it cannot promote C350, relax a gate or establish a unique
training/optimizer/capacity cause. Gate F remains NOT PASSED.

Native full regression:7082 tests/253 modules exactly once in Validate.
OWN72=40 science+32 execution; exact C3507010/251 prefix; sole C204 exclusion.
Full ordered-ID SHA256:
fce85c49d29476f4ba1f348795f2ad77ed43d30750dde7dbdf766c98205b4c3c.
Parent ID:c3610cee07be9d4a7d654b29a0b5e5cef6e812f547f37d203ad3e0046eebc6b6.
OWN ID:649bfac31380e3208b51185170d00cc6f37d7bb6811933cde943888fee5bc803.

Sources979=972+7;inputs11741=11219+515+7;proofs509;validation closure511;
retained outputs517=4 science+primary+envelope+511. The actual parent validation
checker binds all507 parent proof/validation files and native-preflight receipt;
C351 executes no new neural preflight. Full regression is reused in Execute with
zero additional suites. Both science and fresh verifier finish all11741/511
uncached final rereads. Preserve all515 C350,509 C349,507 C348 and ancestor files.

Four science outputs: diagnostic-plan.json, gate-localization.json,
normal-transitions.json, validation-summary.json. Primary/envelope schemas:
fold-c351-diagnostic-v1 /fold-c351-execution-envelope-v1.
diagnostic_execution_valid=true,capability_gate_applicable=false,
gate_f_candidate=false,production_adoption=false are required for valid PASS.

## C351 reviewed execution path and stop

Branch:feat/sft-target-loss. Runtime:Windows .venv-py31315/Python3.13.15,
Torch2.10.0+cu130/NumPy2.3.5,CPUfloat64/2threads,PowerShellCore>=7.3.
Route:tools/invoke_active_v2.ps1 -> tools/invoke_c351.ps1 -> tools/run_c351.ps1
-> tools/c351_execution.py. New run folder:
runs/c351-saved-query-swap-localization-<new32hex>/.

The command parses the dispatcher before invocation; the dispatcher parses the
selected launcher; the launcher parses itself/runner and checks branch, clean
tracked tree, ExpectedHead and unique ACTIVE before formal logging/publication.
Validate runs cleanup/lock/runtime/parent checks and the complete regression,
closes validation.log, then exclusively creates validation-receipt.json.
Validate failure stays local SKIPPED, with no formal run or publisher invocation.

Progress includes regression_module_begin/regression_progress out of7082,
validated_regression_reused, saved_query_swap_gate_support_localization,
saved_diagnostic_reconstruction, final_uncached_input_recheck,
execution_envelope_verified, run_execution_valid=true and execution_log_publish.
Saved-only diagnosis still follows a substantial full historical regression.

The published evidence is docs/experiment-run-logs/c351/latest.log/latest.json.
Raw data, tensors, checkpoints and proof files stay local/ignored. Distinguish
execution HEAD from the later publication commit. Freeze feature during the
user's run and publication. Error/SKIPPED/interruption/uncertain completion means
stop and inspect existing evidence; no automatic or unreviewed manual retry.
Publication-only failure means recover the existing log, not repeat science.
No C352 registration until C351 formal judgment. Never rerun accepted C350.

Final72 normal and72 CP932 author checks passed on exact reviewed OWN bytes;
static/import/free globals, actual7082-ID inventory and actual PowerShell source
parse passed. These are author checks, not completed native validation. The
final committed readiness must pass11 historical handoff consumers and actual
C351 guard/source checks, then the exact command must parse before handoff.

The acceptance handoff is preserved byte-for-byte in
docs/handoff-history/c351-pre-activation.md:8145 bytes,
SHA256 a8c6c88fc6c1d36c00fa7551f4ad06b85696987b21bb9eb60d089684b04d9eee.

## Inherited regression compatibility seals

C272 manifest:89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
Retainthispermanentsealandimmutableacceptancereferences. Nevereditaccepted/pinned
sourceorteststotrackmutableACTIVEorlatestlogstate.
