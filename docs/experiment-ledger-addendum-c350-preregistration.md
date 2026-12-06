# C350 preregistration: fixed query-swap auxiliary with full-vocabulary CE

Stage:V5-B-QUERY-SWAP-AUX.
Experiment:C350-v5b-query-swap-aux. Execution revision:C350-R0;cleanup:C344-R1.
Registration date:2026-12-07 Japan time.

## One scientific question

Does ordinary full256 mean cross-entropy plus one fixed query-swap auxiliary
objective improve complete query-pair binding over ordinary mean CE while
retaining every original domain under the same model,input and update budgets?

C349 is ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY). It jointly localizes C348's
valid-negative result:against ordinary CE,76of84interior HOLDOUT pair regressions
coincide with distinct-to-same answers. The126individual answer regressions divide
into60wrong supplied values and66absent catalog values. This motivates testing
query-dependent assignment while retaining unrestricted full-class supervision.
The diagnostic does not prove the underlying optimizer or representation cause.

This is a new paired intervention,not a selected continuation or retuning of
C348's trained states. C348candidatefalse/eligible1 remains accepted evidence.

## Immutable parent identities and semantics

Acceptance commit:91db3b0019aff5c132bad915f89b327729baf06b.
C349scientific execution:83399cf3643c2ba9c69daf2e81934162066f0c79.
C349log publication:1aa4982969f88342b58bf819744f7d48c1c5baba.
Parentfolder:runs/c349-saved-smoothmax-localization-57424d12dcda474ba7f98644b244ac74/.
ParentprimarySHA256:cf58f870cf0448f431f1b5831af413bcea86b5354495579d9f23e3e1bd438c4f.
ParentenvelopeSHA256:a023a250adaa2dbf4ad7e597593e43beb54bcfedea6f7e38783394530e136a9b.
Parentexecutorblob:61382982340a1f30d8e9fb497a8b4c4616b90509.
Parentbenchmarkblob:03471f324cce275043241f582c40d914938e0d75.
Parentmanifest:7abbb846a4882a74433010a3583b1812dcfef3da641fcf82f207b710047cc186.

The immediate parent is the saved diagnostic,not the trained C348 artifact schema.
Its primary/envelope schemas arefold-c349-diagnostic-v1 and
fold-c349-execution-envelope-v1. Require statusPASS,diagnostic_execution_valid=true,
capability_gate_applicable=false,gate_f_candidate=false andproduction_adoption=false.
Its validation summary embeds C348's trained summary underparent_validation_summary.
Validate that real writer field with the pinned C349 check_summary,and retain
C348candidatefalse/eligible1. Do not read a nonexistent flat C349candidate result.

C349semantic_recheck has5arguments(out,C348out,data_out,cx,read). Reconstruct the
immediate saved diagnostic under no_neural;verify older ancestor bytes/proofs
without rerunning their scientific experiments. The training bridge reaches the
accepted C332base throughC349.parent()(C348).previous().source().base().
Training helpers C346/C344 and mixed45 C342input policy retain immutable blobs;
C345supplies canonical terminal pairing. Existing C348/C349 scientific outputs
and their gates remain unchanged.

Use the actual C349verify_validation to validate all503parent validation files,
including501regressionproofs(3+2*249),closedvalidation.log and receipt. Bind its
receipt/proofs/runtime/HEAD/folder/source/input maps to the C349envelope. Parent
full regression ran1time inValidate and0inExecute;the child must not rerun it.
Retain all509parentoutputs:4science files,primary,envelope and503validationfiles.

## Paired cohort and the only intervention

Fresh modelseeds350001..350005 and orderseeds350101..350105 are fixed in order.
Two arms per seed:mean_ce(control) andquery_swap(candidate). The two models have
equal initial tensors and separate storage. All10models are fitted before any
full-cohort evaluation. No model/checkpoint/seed is selected by an observed result.

For each canonical TRAINpair,targets a and b are distinct and correspond to the
two different queries about the same facts. Letz0,z1be their unchanged256logits.

```text
gap = (z0[a] - z0[b]) + (z1[b] - z1[a])
query_swap_aux = mean_over_24_pairs(softplus(-gap))
mean_ce = mean_over_48_queries(full256_cross_entropy)
control objective = mean_ce
candidate objective = mean_ce + query_swap_aux
```

Auxiliary coefficientlambda_aux=1.0 andtemperaturetau_nat=1.0 are fixed once.
No positive margin,half-gap scaling,temperature/weight search or rate compensation.
The gap is the correct joint assignment score minus the swapped assignment score.
All four reductions(mean_ce,pair_max,query_swap_aux,query_swap) are computed for
both arms;only the selected backward objective differs. Hard pair-max is a
descriptive reduction here,not another fitted comparator.

Use stable torch.nn.functional.softplus. Validate CPUint64 targets and canonical
pair metadata before optimizer creation and before every training forward. After
that forward,validate the generated finite CPUfloat64 full256logits before loss
and backward. Preserve target/pair order when selecting TRAINrows.
Terminal pairing is reconstructed from exact row metadata rather than assuming
arbitrary adjacent evaluation rows form pairs.

The auxiliary is unchanged by independent rowwise logit offsets and simultaneous
pair-row/target permutation. Identical query logits give gap0 andauxlog2;the
auxiliary has opposing rowwise target/other gradients at that point. Finite
precision may underflow very small softplus/gradient values at extreme gaps;
there is no universal useful-gradient guarantee.

The fixed bounds are0<=aux<=2meanCE andmeanCE<=query_swap<=3meanCE;ordinary
meanCE<=pair_max<=2meanCE also holds. Check these with the registered scale-aware
1e-12tolerance. Do not assertaux<=pair_max,which need not hold.

Positive gap alone does not imply both unrestricted argmax answers are correct:
one query's large positive margin can offset the other's wrong assignment,and
an absent-value logit can dominate both. Retain full256CE and unchanged full256
first-index argmax. There is no supplied-value filter,inference-time pairwise
assignment,output repair,new prompt or target-based action selection.
HOLDOUT targets are used only for scoring,never training or model selection.

## Held constant and actual exposure

The native model remains14256parameters with3328coreparameters,64slots,
max_tokens64,CPUfloat64 and2threads. Use native_before readout,unchangedscorers,
one continuous AdamW per model,ordered noncore/core groups at.005/.0005,
betas.9/.999,eps1e-8,weight_decay0 andglobalgradientclip1.

Every model receives the same192logical TRAINrows,1200eventcycle repeated twice,
2400updates,48rows/24pairs per update,115200training row presentations and
3168000nonpadding training tokens. FIT_RNG614000 is fixed. Both arms share exact
canonical banks,schedules,family/length masks,tokens,targets and pair metadata.
The immutable C342mixed45 selector and balanced length allocation are reused.

| Domain | Presentations per logical TRAINrow across all profiles |
| --- | ---: |
| original2 | 200 |
| original3 | 200 |
| original4 | 50 |
| original5 | 50 |
| original6 | 0 |
| interior4 | 100 |

TRAIN labels a value partition;original6names/prompts are never fitted.
All masked views and all HOLDOUT values are unfitted. Counts describe logical
row presentations across profiles,not repeats of every literal prompt.
All three profiles and both languages remain. No accepted parent global is patched.

Pairwise equality proofs include initial and core state fingerprints,canonical
banks,events,family and length masks,actual token-and-target streams,metadata,
exposure and first preupdate common losses. Preserve the optimizer state across
the1200step cycle boundary. Record all2400preupdate values of all4reductions,
selectedloss,preclipgradientnorm andbothgrouprates for each state. Preupdate
histories do not directly measure final-checkpoint loss or exact clipping counts.

The intervention also changes loss scale,gradient magnitudes and curvature.
Equal model forwards,inputs and update counts are not equal measured FLOPs or
wall-clock time. A future gain supports this objective intervention in this
fixed cohort;it does not isolate a unique internal query-discrimination mechanism.

## Evaluation and fixed capability gate

Finish all10fits first. Then,for each final state,load and evaluate the same
114views,reload that state,and replay its evaluation before moving to the next
state. Require exact argmax equality and the inherited1e-9logit
replay criterion. Every domainoriginal2..6 andinterior4,TRAIN/HOLDOUT,all profiles,
languages,fact orders,normal/evidence-masked/query-masked views remain covered.

Unchanged numeric gates:accuracy.90,query-pair accuracy.80,evidence-drop.35,
query-drop.35,both-order.80. The new candidate gate is the conjunction of:

1. All five query_swapmodels pass the complete original2..6 plusinterior4gate.
2. For every seed,each of6domains andeachsplit,both normal correct-answer gain
   and both-query-correct pair gain are nonnegative versus paired ordinaryCE.
   This is120inequalities over60comparisons,with no averaging away a regression.
3. Pooled interior TRAINanswer,TRAINpair,HOLDOUTanswer andHOLDOUTpair gains versus
   ordinaryCE are each strictly positive:all four endpoints must improve.

Report all four baseline headroom counts. A zero-headroom endpoint or a strict
tie remains a valid negative. Do not add seeds,drop the strongest control,select
subgroups,relax gates or retune the loss after observing outcomes. All five seeds
remain included even if a single model dominates an aggregate.

Loss/auxiliary/gap signs are descriptive and never override accuracy,dependence
or both-order gates. Gate F andproduction adoption remainfalse in this bounded
experiment;even candidatePASS is not proof of broader language generalization.

## Terminal support and loss accounting

From the saved normal logits,report120state/domain/split normal/support/collapse
summaries and120terminal records withall4objectivecolumns. The complete inventory
is51840answers/25920canonical pairs. Comparecandidateagainstcontrol in60records,
retaining answer/pair rescues,regressions and gains plusall4lossmean deltas.

Canonical pairing keeps language,entities,values,fact permutation,query targets
and row IDs. Mean CE is equally weighted over queries;the other reductions are
equally weighted over pairs within each domain/split. All pairs have two queries.
Do not pool unequal domains without specifying weights or use training-exposure
weighting for terminal metrics. No additional forward is needed for this arithmetic.

Support kinds remaincorrect,wrong_observed,absent_digit,outside_catalog under the
unchanged full256argmax. Same-answer collapse is defined within each query pair,
not as one constant answer across the whole dataset. Lower auxiliary or CE can
coexist with worse argmax correctness;no terminal loss criterion selects states.

## Scientific workload and output contract

| Scientific accounting | Fixed count |
| --- | ---: |
| Fitted/evaluated/checkpointed models | 10/10/10 |
| Optimizer creations | 10 |
| Updates/backwards/optimizer steps | 24000/24000/24000 |
| Training rows | 1152000 |
| Model forward calls | 27420 |
| All row presentations | 1480320 |
| Core forward/query projection calls | 109680/54840 |
| State loads | 20 |
| Checkpoint bundle loads/new checkpoint writes | 1/1 |
| Network calls | 0 |
| Raw saved logit payload bytes | 672399360 |

Historical software-test fixtures and the discarded native preflight are separate
from the registered scientific workload. Raw logit payload excludes checkpoint,
trace,metadata and serialization overhead;it is not a total disk/RAM estimate.

Six exclusively created science files:experiment-plan.json,training-traces.json,
trained-models.pt,evaluations.pt,measurements.json,validation-summary.json.
measurements.json is a dictionary withscores,terminal,terminal_contrasts.
The evaluation archive usesfold-c350-evaluations-v1 andall10seed/arm identities,
raw views and replay receipts bound to corresponding final training-state hashes.
Primaryschemafold-c350-trained-v1;envelopefold-c350-execution-envelope-v1.
Primary/envelope retain complete source/input identities,manifest,runtime,work,
parent hashes,validation/proof binding and reconstruction flags. A scientific
FAIL can be a valid negative;integrity failure cannot be accepted as evidence.

## Registered native preflight and execution lifecycle

Nativeenvironment stays.venv-py31315 Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5,
CPUfloat64threads2;PowerShellCore7.3ornewer. Branchfeat/sft-target-loss.
Do not replace the registered environment with another globally installed Python.

Validate first checksguards,compile/import,loadedruntime,six C344-R1 native
cleanup probes,locks,parentproofs/savedsemantics andactualdirectdependencies.
It then runs the native objective preflight ONCE before the full regression.
The preflight validates all5schedules/pairs/exposures/streams before probing a
discarded model. The two zero-step optimizer configurations and
2arms*2cycles*2families probes each include anEnglish andJapanese canonical pair.
Measured totals:16forwards/64rows/8backwards/0updates. Require unchanged discarded
model state,finite gradients,nonzero query gradient,native readout agreement,
fullsourcecoverage and structured receipt. No native preflight is rerun in Execute.

Validate runs the complete7010tests/251modules ONCE,including all105OWN tests,
then performs the final uncached11219input rereads. Close validation.log before
exclusive validation-receipt.json creation. AnyValidatefailure stayslocalSKIPPED,
experiment_executed=False,publish_attempted=False;stopwithoutautomaticretry.

Execute rechecks branch/tree/HEAD/ACTIVE,independently verifies and reuses the
507-file validation closure and nativepreflight receipt under separate leases,
with0additional fullsuites ornativepreflights. Trainall10models beforeevaluation,
persist/replay,then reconstruct saved semantics underno_neural. A separate fresh
verifier repeats byte/semantic verification. Both final paths uncachedreread all
11219inputs and507validationfiles. Reports cannot mutate outputs. No unlocked
fallback,eviction,retry,partial-success acceptance or ancestor scientific rerun.

Sources972=965parent+7OWN. Protectedinputs11219=10703inherited+509parentoutputs+7OWN.
Exact parent maps are reconstructed and compared. All directly/lazily invoked
repository-local deciding helpers must already be in the inherited pinned map or
be explicitly added;the actual model/context dependency audit fails closed.

Ownproofs505=3+2*251;validationclosure507=505+receipt/log.
Successor retains515=6science+primary+envelope+507validation/proofs. Preserve all
509C349outputs,507C348outputs and every protected ancestor. The later PCshutdown
does not authorize deleting or regenerating any accepted input;Validate verifies
the surviving local files before the new scientific run.

## Actual test inventory, author checks and activation

OWN105=70science+35execution. Full7010/251modules with exact6905-ID/249-module
parent ordered prefix. Raw7011minus the sole inherited exclusion:
tests_lm.test_v05_c204_live_v2_mixed_channel_loop.C204Tests.test_33_active_dispatcher_resolves_current_formal_state.
No new exclusion or accepted source/test modification.

Full ordered-ID SHA256:c3610cee07be9d4a7d654b29a0b5e5cef6e812f547f37d203ad3e0046eebc6b6.
Parent ordered-ID SHA256:e124ea0772891c263c292629de66e4fe57d7c24949a232607f8e5b09723fc681.
OWN ordered-ID SHA256:d2f52d8211f40b1abde5fdcb212ea7c61e70d82beabc410cc11ba239bdeccc61.
Manifest SHA256:47bcdee0a517733761b98f981b596ead5dc46aa729d67fa03ac41c5930c1229a.

Before activation,execute all105OWN author tests normally and with CP932default
text-open simulation;compile/import/pyflakes and enumerate freeglobal bindings;
construct the real full loader and compare every module/test ID;parse dispatcher,
launcher andrunner with actualPowerShell. Verify exact parentwriter/ABI/loader
dispatch,source-string assertions,semantic call order anddirectdependency pins.

After the separate source commit,an independent non-author must fetch every
committed OWN file throughEOF and reconcile exactblob/size/SHA256 with author
receipts. Recompute the manifest from those bytes. Activation is a later
documentation-only readiness commit retaining byte-identical OWN7files. On that
committed readinessHEAD run the11historicalhandoff consumers andactualC350guard.
Only afterPASS may the user receive the fixed ExpectedHeadcommand.

The registered scientific ExpectedHead is the final readinesscommit,not the
acceptance/source commit ormainmerge. Routeinvoke_active_v2->invoke_c350->run_c350
->c350_execution;runprefixruns/c350-query-swap-aux-<id>/.
Dispatcher parses the selected launcher;launcher parses itself andrunner;the
user block parses dispatcher before invocation. StaleHEAD/wrongbranch/dirtytree/
nonuniqueACTIVE staysSKIPPED before formal logging/publication.

## Stop and reporting boundaries

Publish console text only todocs/experiment-run-logs/c350/latest.log/latest.json.
Keep native science,weights,data andproofs local/ignored. Completeandpush->remote
formalreview. Error/SKIPPED stops;noautomaticretry. A logtransportfailure requires
repairing the existing log publication,not repeating science. Freezefeaturewhile
the user runs. C351 isNOTREGISTERED untilC350formaljudgment.

Preserve permanentC272manifestseal:
89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
