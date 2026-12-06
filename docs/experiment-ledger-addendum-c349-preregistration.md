# C349 preregistration: saved smoothmax gate and joint error localization

Stage:V5-B-SAVED-SMOOTHMAX-LOCALIZATION.
Experiment:C349-v5b-saved-smoothmax-localization. Execution revision:C349-R0.
Registration date:2026-12-06 Japan time.

## One scientific question

Which jointly classified correctness,query-collapse and answer-support transitions
in the saved C348outputs account for smoothmax's aggregate recovery against hard
pair-max and its remaining regressions against ordinary meanCE?

C348is ACCEPTED VALID NEGATIVE:fixedtau1/rates.005/.0005/2400updates yielded
candidatefalse/eligible1. Pooled interior gains against hardmax came from a large
348004recovery;the other four seeds collectively worsened. Separate aggregate
support/collapse counts cannot identify their exact intersection with rescued or
regressed pairs. C349measures that joint distribution and localizes the unchanged
gate conditions. It does not choose an optimizer or revise the capability gate.

## Immutable identities and parent writer contract

Acceptance commit:8978ac70ca95ad7c04699de6064caf2cfbb22c58.
C348scientific execution:4743cb7ff4a40b0266043aaabbbbed205b7403b8.
C348log publication:325b023fd4e7aa3a23f928e8878b04d03fdd442b.
C348folder:runs/c348-pair-smoothmax-7e45e0d072164a6997a4a3aa6d220a44/.
Primary SHA256:013dc63776e33eec39fbbc4efda3a78b1bbfa53124f38240d6437d7df1d8bb91.
Envelope SHA256:6ea531b4578340f759632ecd15a308edfd79ae29a06d635dd90ba2cd2d75fc5f.
Parent executor blob:4d364402c53854386a161dd7ab045ed89a271767.
Parent benchmark blob:54f58f49874848e3f81a2a8252dd2470416785b0.
Parent manifest:305b1c3d486d012c0ac5647c39f9af1dc478b74a43170349faa69327826c2b4b.

Parent primary/envelope schemas arefold-c348-trained-v1 and
fold-c348-execution-envelope-v1. ScientificstatusFAIL is valid;scientific_execution_valid
is true,capability_gate_applicable=true,gate_f_candidate=false,production_adoption=false.
The child requires candidatefalse/eligible1 and exact subgates:fullcandidate1,
nonnegative102/120versushardmax,98/120versusmeanCE,strictinteriortrue.

The parent evaluations archive usesfold-c348-evaluations-v1 with15records keyed
byseed/arm,state_sha256,evaluation_policy,raw,receipts. Both evaluation and replay
retain the complete view tree;policy is native_before. Each record's state hash
binds the corresponding training trace's final_sha256. No trained-model state is
loaded by the child diagnostic.

Parent measurements.json is a DICTIONARY with exactlyscores,terminal,
terminal_contrasts. The explicit adapter validates these actual writer fields;
scores contains15seed/arm/score records,not an older bare measurement list.
Complete terminal records/contrasts must equal the parent validation-summary.
The score wrapper hasoriginal lengths2..6 andinterior;the unchanged C330numeric
adapter verifies every local/order coordinate and the parent pass/failure flags.
The raw saved evaluation independently reproduces these scores and all normal
support counts. Saved model predictions remain the original full256argmax.

C348parent saved semantic_recheck has4arguments(out,data_out,cx,read). C349own
run_diagnostic andsemantic_recheck have5arguments(out,parent_out,data_out,cx,read).
Both run underno_neural. The immediate C348reconstruction runs underno_neural;
older ancestor byte/proof validation does not rerun ancestor science.

## Cohort, variables and exposure

All5saved seeds348001..348005 andall3arms(mean_ce,pair_max,pair_smoothmax),
6domains(original2..6,interior4),2splits(TRAIN,HOLDOUT),3profiles andbothlanguages
remain included. Candidate ispair_smoothmax;controls arepair_max andmean_ce.
All15states are frozen. There are no fresh seeds,new fits,new prompts,parameter
updates,checkpoint choices,prediction filters,rate/temperature choices or exclusions.

Each arm used the same mixed45exposure per logical TRAIN row acrossallprofiles:

| Domain | Presentations per logical TRAIN row |
| --- | ---: |
| original2 | 200 |
| original3 | 200 |
| original4 | 50 |
| original5 | 50 |
| original6 | 0 |
| interior4 | 100 |

TRAIN is a value partition. Original6TRAINnames/prompts were not fitted.
All HOLDOUT values and all masked views were unfitted. These counts describe
logical-row exposure acrossallprofiles,not the repetition count of each literal
prompt. C349replaces inherited historical exposure labels with these actual
C348semantics while retaining the same numeric scorer.

Scorer profile namestripled/shared_prefix2/shared_suffix2 are opaque slots.
Their original input profiles arerepeat/shared_prefix/shared_suffix;interior
profiles areu_dominant/balanced/v_dominant. Both labels are retained in gate rows.

## Unchanged gate localization

All90state/domain records are decoded:6480local cells and3240both-order cells.
Local thresholds remainaccuracy.90,query-pair accuracy.80,evidence-drop.35,
query-drop.35;both-order threshold.80. No tolerance or threshold search is added.

Each local cell retains its four numeric criteria,pass/failure flags and exclusive
pass/normal_binding_only/mask_only/mixed pattern. Both-order failures stay separate.
Each recorded deficit ismax(0,threshold-value),a descriptive distance only.
Matched candidate-versus-control comparisons contain4320local and2160order
transitions. All successes and failures remain;gate-cell rescue is not answer rescue.
All15parent seed flags and per-domain failure counts must be exactly reproduced.
The public report includes all failed local/order coordinates and their values.

## One disjoint joint partition

The normal archive contains77760individual answers and38880canonical query pairs.
Pairing uses exact language,entities,values,fact order,query targets and row IDs;
it must cover every row once within each profile/state/domain/split. Distinct
queries have distinct targets. Arbitrary adjacent rows are not a pairing rule.
Cross-arm matching additionally fixesseed/domain/split/profile and bothrowIDs.

Across2controls,there are51840matched answer transitions and25920pair transitions,
reported in120seed/control/domain/split comparisons. Each comparison includes
all16cells ofthiscross-product,including zero-count cells:

| Axis | Exhaustive categories |
| --- | --- |
| Pair correctness | CC,CW,WC,WW |
| Pair same-answer behavior | distinct_to_distinct,distinct_to_same,same_to_distinct,same_to_same |

The first correctness letter iscontrol,the secondcandidate. C meansbothqueries
correct;W meansnotbothcorrect and includes one-correct pairs. Same meansbothquery
predictions coincide withinthatpair. It does not imply a single constant prediction
acrossdifferentpairs. Distinct predictions are not necessarily correct.

Insideeachofthe1920jointcells is a complete4x4individual-answer support transition
matrix,including zeros. Its row iscontrolkind and columncandidatekind:

| Kind | Meaning |
| --- | --- |
| correct | Original argmax equals requested target |
| wrong_observed | Argmax equals the other supplied value |
| absent_digit | Argmax is another catalog value0..3,absent from the supplied pair |
| outside_catalog | Argmax is outside that four-value catalog |

Classification uses unchanged C337audit_logits on finite CPUfloat64 saved logits,
including exact first-index argmax ties. An independent category classifier must
agree. No candidates are removed and no predictions are corrected. Observations
retain exact pair metadata,predictions,per-query losses,correctness,kinds andcollapse.

Each joint cell records pair/answercounts,control/candidatecorrect counts,answer
rescue/regression/gain,pairgain and matched terminal losses. Complete disjoint
joint counts reproduce all120parent contrasts,all180normal support reports and
the margins forbothcorrect andsameanswerpairs. The partition answers the overlap
question directly;separate correctness/collapse partitions are not added together.

## Loss arithmetic and interpretation

All180parent terminal summaries retain ordinarymeanCE,hardpairmax andnormalized
smoothpairmax,taufixed1nat. C349reuses the same stable parent smoothmax computation.
Each joint cell records control/candidatesums andmeans,delta sum/mean/min/max,and
signed delta contribution divided by the FULL comparison's query-pair denominator.
MeanCEaveraged overpairs equals the meanoveranswers because everypair has2queries.

Forpairmax,the delta ismax(candidatequeryCEs)-max(controlqueryCEs),notmax ofquery
deltas. Every loss partition separately conserves its parent objective means and
deltas;the3different objective columns are not added together. Arithmetic uses
math.fsum andtheaccepted scale-aware1e-12 conservation tolerance. Counts,coordinates,
parentterminal/contrastrecords and loss evaluation remain exact where specified.
Empty cells havezero sums/contributions andnull means/extrema;they are not omitted.

All5seed contributions remain visible. A large348004contribution is a descriptive
decomposition,not an exclusion,robustness estimate or revised gate. Learned/forgotten
events,optimizer instability,clipping,gradient starvation,capacity and convergence
cannot be inferred causally from terminal cross-arm classifications. A mask-only
failure does not prove a shortcut. No broad capability or independent-sample claim.

## Diagnostic gate and work

PASS meanscompletecoverage,unchangedparentsemantics,exactcountconservation,
lossconservation,protectedprovenance and deterministic saved reconstruction.
There is no desired-sign or capability gate. C348candidatefalse/eligible1 and
every fullpass/nonnegative/strict/headroom component remainunchanged. GateF stays
NOT PASSED;productionadoptionfalse. Invalid integrity meansretry SAME C349 after
a reviewed minimal repair;C350isnotregistered.

| Scientific accounting | Fixed count |
| --- | ---: |
| Saved checkpoint records | 15 |
| State/domain records | 90 |
| Local/order cells | 6480/3240 |
| Matched local/order transitions | 4320/2160 |
| Normal answers/querypairs | 77760/38880 |
| Matched answers/querypairs | 51840/25920 |
| Normal support/terminal summaries | 180/180 |
| Terminal contrasts/joint comparisons | 120/120 |
| Explicit joint cells | 1920 |
| Evaluation bundle/trace JSON/measurement JSON loads per ownpass | 1/1/1 |
| Training/forward/backward/optimizer/state-load/checkpoint-write/network | 0 |

Parent reconstruction,historical software-test fixtures and repeated verifier
passes are counted separately fromoneown diagnostic pass. Reading evaluations.pt
loads saved tensors,not trained model weights. No neural training preflight is
introduced forC349.

Four exclusively created science files:
diagnostic-plan.json,gate-localization.json,normal-joint-transitions.json,
validation-summary.json. Primaryschemafold-c349-diagnostic-v1 usesdiagnostic_execution_valid,
capability_gate_applicable=false,statusPASS. Executionenvelopeschema is
fold-c349-execution-envelope-v1. Primary/envelope staylocal;consoletextonlyis published.

## Protection, regression and native lifecycle

Own7files addtoC348958sources:965sourcepins. Protectedinputs10703=10189inherited
+507parentoutputs+7OWN. Exactparentmaps are reconstructed andcompared;all source
blobs and protected bytes must agree. Everydirect/lazy deciding repository helper,
including C330localizer,C337support,C345terminal,C347arithmetic,C348parent and
theiractual model/contextdependencies,must beprotected. No unpinned fallback.

Preserveall507parentoutputs:6science+primary+envelope+499validationfiles.
Those499include497regressionproofs(3+2*247),closedvalidation.log andreceipt.
Use the REAL C348verify_validation to validate completeproofs,runtime,source/input
maps,runfolder,HEAD,manifest and structured nativepreflightreceipt. Bind its
nativepreflightdigesttoC348envelope;require1executioninValidate/0inExecute forboth
preflightandregression. Do not rerun either accepted C348preflight orfullsuite.

C349Validate performsguard/compile/import/runtime/sixcleanup/locks,parentproofs
andsavedsemantics,actualdependencychecks,thencomplete registeredregression ONCE.
It closesvalidation.log beforeexclusivevalidation-receipt.json creation. A failure
islocalSKIPPED,experiment_executed=False,publish_attempted=False.

Execute verifiesandreusesitsownreceipt/proofs underseparateleases with0additional
fullregression executions. Savedanalysis andreconstruction runinside no_neural.
Finaluncachedrereads coverall10703inputs and503ownvalidationfiles. A separatefresh
verifier rechecksallbindings,savedreconstruction andbothuncachedsets.

Fullmodulecount249. Ownvalidationclosure503=501proofs(3+2*249)+receipt/log.
Finalretention509=503validation+4science+primary+envelope. Auxiliaryworker/outer
transcripts areseparate. No automaticretry,leaseeviction or unlockedfallback.
The sealedtestinventory andmanifest are recorded below. Authorreviewevidence
is recorded separately aftersourcepublication andbeforeactivation.

## User environment, launch and stop

Branchfeat/sft-target-loss;PowerShellCore7.3+ andexisting.venv-py31315.
Registered nativePython3.13.15/Torch2.10.0+cu130/NumPy2.3.5,CPUfloat64threads2.
Runprefixruns/c349-saved-smoothmax-localization-<id>/.
Routeinvoke_active_v2.ps1 -> invoke_c349.ps1 -> run_c349.ps1 -> c349_execution.py.

Theuserblockmust AST-parse thedispatcher. Dispatcher parses selectedlauncher;
launcher parsesitselfandrunner. Branch/trackedtree/ExpectedHead/uniqueACTIVE
guards runbeforeformal logging/publication andagainafterValidate. A stale/wrong/
dirtyinvocation isSKIPPED anddoesnotpublish. FeatureexecutionHEADmustremainfrozen
whileuserruns. Source-onlypreregistration andmainmerge arenotexecutionExpectedHead.

Onlyafterownauthorchecks andindependentcompletecommittedremote-byte review PASS
willadocumentationreadinesscommit activateC349 andbeprovidedasthefixedExpectedHead.
FormaluserWindowsValidate remainspendinguntiltheuserexecutes. AuthorLinuxchecks
arenotclaimedastheWindowsfullsuite ornative diagnosticrun.

Expectedprogress:parentvalidation/hashprogress,regressionmodule progress,
validated_regression_reuse,saved_smoothmax_gate_joint_support_localization,
saved_diagnostic_reconstruction,final_uncached_input_recheck,failedgate/joint
reports,execution_envelope_verified,run_execution_valid=true,logpublish.
Preserveexistingruns. Anyerror/SKIPPEDstops;publisher-onlyfailure istransportrepair,
not permissiontoretrainor re-executethe accepted diagnostic. Aftercompletionand
logpush,theusercanreplyonlywiththecompletionnotification. C350awaitsC349judgment.

## Sealed authoring inventory

Manifest:7abbb846a4882a74433010a3583b1812dcfef3da641fcf82f207b710047cc186.
Actualregisteredloader:6905uniqueorderedtests/249modules. OWN80=48science+32execution.
Parent6825IDs/247groupsaretheexactorderedprefix. Raw6906minussoleinheritedC204
exclusion;nonewexclusion.
FullorderedIDSHA256:e124ea0772891c263c292629de66e4fe57d7c24949a232607f8e5b09723fc681.
ParentIDSHA256:c4491483c64ab4289549bedc30fcd69169f3fd65772c951921205123e53edd7f.
OwnIDSHA256:bd20b20ce41793df55d09fd870a7ddd7cc619e79ca8c3ae40091d9fa063cb5e6.

Theacceptancecommitcontainsnoscientificsourcechanges. ThisOWN7sourcecommit
requiresindependentremote-bytereviewandaseparatedocumentationreadinesscommit
beforetheuserreceivesanexecutioncommand.
