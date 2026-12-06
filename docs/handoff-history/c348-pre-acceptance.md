# FOLD experiment ledger and handoff

Updated:2026-12-06 Japan time.
Conversation protocol:docs/experiment-conversation-handoff-protocol.md,Current response format v2.

## Formal state

Gate A/B PASSED; Gate C/D PASSED in measured scope; Gate E PASSED; Gate F NOT PASSED.
**C347 ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY).** The full native Validate,
saved loss/correctness decomposition and fresh verifier completed validly.
C346 remains ACCEPTED VALID NEGATIVE,candidate_gate=false/eligible_seed_count=0.
C345 remains accepted diagnostic evidence;C344 remains ACCEPTED VALID NEGATIVE.
No production adoption or broader capability improvement.
**C348 ACTIVE / NOT YET JUDGED.** Fixed-tau pair-smoothmax training comparison.
C349 NOT REGISTERED. Do not rerun accepted C344/C345/C346/C347.

## Latest accepted evidence

Acceptance report:docs/experiment-ledger-addendum-c347-c348.md.
Scientific execution HEAD:1adf3afc65e17496492fce28ed251c55e7b3490a.
Log publication:275fef68c150e1e407c170792bf5ce009208638e;sole parent is execution,
only docs/experiment-run-logs/c347/latest.log and latest.json added.
Original Windows1186680bytes/SHA256
94c3fe7128eea54e9a0778962d6082542d453bc1684af922de8fd2de0f80ca50.
Git LF1183394bytes/3286LF reconstructs the metadata bytes/hash exactly.
Manifest:8e85821c7d4e69c49cd0695ccb5126a7dbb8b5cc0f5b9ca77f5fb0cd98a0aee3.
All7OWN blobs remain identical to reviewed source3f34750492c065ca9185517bd2e9e8f8b8865464.

Full6724tests/245modules PASS2527.110s;failure/error/skip0;all248phase exits0.
The exact6724 ordered-ID plan and6652-ID inherited prefix match their registered
hashes;all245module begin/complete/count/process-topology records agree. OS PID
integers may be reused between modules;identity is bound per indexed invocation.
Full ordered-ID SHA28b5c7fc80732b94cdb32f94f241cc142dff3e9da0dc68fdba26ded270ffef58.
Inherited SHA39ced3110d4a2d9288390401f53000fc322e4541a17ea47384553e7767425394.
No new exclusion;the inherited C204 test33 exclusion remains fixed.

Six C344-R1 cleanup checks,registered native runtime,native locks,parent semantics,
951source/9681input protection and final uncached rereads passed. Successful
validation receipt/log/495-file closure are reused;Execute runs no second suite.
Receipt SHA bce94a4a3444ff05753cee4fddd73b9d4a6b75a472cb5fd0f3a50c6acfca61fd.
Closed validation.log SHA8a95b5705901866e28c4fd0f2d7867d39d1447f01da266f7f461eb274c203f67.
Closure SHAa2ed4659d2c474d2bd237dfd27eaf8b88da432029c22306061c56baa286bcb09.
All9681inputs and495validation files receive final uncached rereads;fresh
verification confirms501retained outputs and run_execution_valid=true.

Root and independent public-summary reconstruction passed the pinned check_summary:
1121632canonical bytes/SHA256
2cfb41fa5f85a95ed196089114f2c097efa82d27d2efc8a99ff5921e49a7345e.
The reconstructed parent summary SHA16768a9a7994d8f9e6c4f7202a886c1bbf77422364e0a05f8c0a00b52d488325
matches C347's published source fingerprint. Individual module JSONs,raw tensors,
full observations,source/input maps,primary and envelope were not downloaded;
their raw-byte/semantic verification remains attributed to the pinned native verifier.
Do not describe the published-summary reconstruction as a replay of native tensors.

## C347 scientific result and interpretation

All15saved states,5seeds,3arms,6domains,2splits,3profiles,bothlanguages,
77760normal answers/38880pairs,51840matched answers/25920matchedpairs,
180terminal summaries/120contrasts and120decompositions are complete.
Each answer/pair/collapse partition has480groups;each separately conserves its
whole denominator and parent loss/counts. Never add the three overlapping families.
Scientific training/forward/backward/optimizer/state-load/new-checkpoint/network0.

InteriorHOLDOUT defaultpairmax->halfrate has answers1188->1018/1440 and
bothquerypairs516->396/720. Answer transitions CC907/CW281/WC111/WW141:
meanCE contributions +.060945250132,+.460033000013,-.347198290402,-.381059276607,
summing -.207279316865. MeanCE .993879073->.786599756.
Pair transitions CC342/CW174/WC54/WW150:pairmax contributions
+.021340692473,+.652246298397,-.410440123555,-.813570690653,
summing -.550423823338. Pairmax1.774960732->1.224536909.
CW means correct under control,wrong under candidate;WC is the reverse.
PairW includes one-correct pairs. CE reductions within still-wrong answers and
rescues offset losses in regressed/still-correct groups while exact accuracy falls.

Seed346002 supplies meanCE -.478537907314 andpairmax -.901799674203 to the five-seed
mean;the other four seeds' means are +.339073238066/+.439219813581. Keep all five;
this is sensitivity explanation,not an exclusion or a revised gate. Seed346001
also has both losses lower with47fewer answers/36fewer completepairs,so the mismatch
is not solely an aggregation effect. Collapse196->285pairs(new151,resolved62,
persistent134);do not infer joint overlap with pair-regression from separate partitions.
Half-rate remains worse than ordinaryCE in interior answers in all5seeds/bothsplits.

C347 explains the arithmetic discrepancy,not optimizer causality or temporal
learned/forgotten events. It does not prove hardmax gradient starvation,clipping,
convergence,capacity limits,calibration or an optimal rate. C346's negative verdict
and all scientific subgates remain unchanged. Gate F remains NOT PASSED.

## Preserve accepted artifacts and historical failures

C347 folder:runs/c347-saved-loss-transition-6662846d93544098aa659c15d4bc0320/.
Primaryscience/summary.json:
35964790f9984e595ca2dcf2c69d9b6805c1aedff66f716022be26b59c451605.
Envelope:9db39d0445522afccf3c5701e167a5a466632fc854e89c4edae59f4b6f0f0f5e.
Schemas:fold-c347-diagnostic-v1/fold-c347-execution-envelope-v1;PASS/valid;
capability_gate_applicable=false,gate_f_candidate=false,production_adoption=false.
Preserve501outputs:4science+primary+envelope+495validation/proofs.
The495include493regression proofs(3+245JSON/logpairs) AND validation-receipt.json/log.
C346's497outputs and earlier required ancestors remain retained through the input map.

The original C347 Validate atadd330b861020cb903d63208e4c1f444e82328f1 remains operational
SKIPPED with an access violation. R1 remains UNRESOLVED;R2 remains operational
NON_REPRODUCED. Their folders and reports are preserved,not relabeled as this run.
The original AV component remains unknown;this full success does not prove its repair.
The one opportunity in docs/c347-validation-resumption.md is consumed;do not repeat it.
Detailed investigation and diagnostic contracts remain in their existing documents.
Pre-acceptance handoff archived exactly atdocs/handoff-history/c347-pre-acceptance.md,
23696bytes/SHA256d612098d5765eee7bf1954943822ff612aabbba5e9b5bd350adfa9c58a88407a.

## C348 registration and reviewed source

Experiment:C348-v5b-pair-smoothmax. Stage:V5-B-PAIR-SMOOTHMAX.
Acceptance commit:0331f737e34951496eaff8290b48b0d438071374.
Reviewed source commit:c31c304b9d24a90bc6db6c9f4bb7416bbc9cd0d4.
post_authoring_review = PASS
post_authoring_review_target = c31c304b9d24a90bc6db6c9f4bb7416bbc9cd0d4
Review status:committed-byte/static review PASS; runtime gate pending.
Review:docs/c348-post-authoring-review.md.
Preregistration:docs/experiment-ledger-addendum-c348-preregistration.md.
Manifest:305b1c3d486d012c0ac5647c39f9af1dc478b74a43170349faa69327826c2b4b.

Independent reviewers fetched all7remote files through EOF:263468bytes with
exact blob/SHA256 equality. Actual6825/247inventory,6724parent prefix,seal,Python
bindings,PowerShell,science/parent/receipt/gate contracts and author101+101evidence
passed;no blocker. Review receipt SHA256:
f3cccbf1e256f42f4bc005f5fb196bd28e05ae554fefb77b94aef11a7acd2a22.
The full951-entry native source map was not downloaded;direct/model pin coverage
is audited through the unchanged accepted deciding path,exact map inheritance
and native actual-model checks that stop on any missing dependency.

Use only the final documentation-only feature readiness HEAD containing this PASS
as ExpectedHead. The reviewed source SHA and main merge are distinct identities.
The user block must parse tools/invoke_active_v2.ps1, whose selected C348 launcher
parses its runner before execution. No scientific run is authorized from an
unreviewed source-only registration. Freeze feat/sft-target-loss during execution.

Author checks:101/101 normal PASS157.210523s and101/101 CP932-default-text-open
simulation PASS164.028784s;all requested/started/success IDs equal,all failure/error/
skip/expected-failure/unexpected-success counts0. Runtime actually measured:
Python3.12.16/Torch2.10.0+cpu/NumPy2.3.5;PowerShell7.5.4. Four owned Python files
compile/import/pyflakes and464code-object/3444global-load audit PASS,undefined0.
Dispatcher/invoke/runner PowerShell AST parse errors0;real launcher fixture proves
Validate failure calls neither scientific runner nor publisher. Final science
source differs from tested bytes only by removing2trailing newline bytes;AST with
locations and compiled code are identical,then final static checks passed again.
These are author software checks,not the registered Windows full regression or
formal15-model scientific training. The first QA observers lost transport;both
original complete receipts/logs were recovered and reconciled. A duplicate check
was cancelled after recovery and is not used as successful evidence.

Actual inventory:6826raw candidates minus the sole inherited C204 exclusion gives
6825selected unique IDs/247modules;OWN66science+35execution=101. Parent6724IDs/
245groups are the exact ordered prefix. Full ordered-ID SHA256:
c4491483c64ab4289549bedc30fcd69169f3fd65772c951921205123e53edd7f.
Parent ordered-ID SHA256:
28b5c7fc80732b94cdb32f94f241cc142dff3e9da0dc68fdba26ded270ffef58.
No new exclusion or accepted source/test change. Keep the permanent legacy seal.

## C348 one question, change and fixed gate

At identical rates/budget,does fixed normalized within-pair smoothmax improve
interior answers/both-query correctness with complete retention against hardmax
and ordinary meanCE? Arms:mean_ce,pair_max,pair_smoothmax. Candidate pair loss is
tau*(logsumexp([a/tau,b/tau])-log2),tau=1nat prospectively fixed. Stable logsumexp;
all3reductions computed in all arms. Every arm uses .005/.0005 noncore/core rates.
Fresh348001..348005/order348101..348105;no warm start,tau/rate search or reseeding.
Same independent equal initialization,canonical mixed45 tokens/targets/pairs,
192TRAIN/96HOLDOUT,threeprofiles/bothlanguages,2400updates/1200cycle twice,
48rows/24pairs,14256parameters/core3328,64slots,AdamW andclip1. One continuous
optimizer/model;all15fits before full evaluation/replay. Production unchanged.

Per logical TRAIN-row exposure:original2/3=200,original4/5=50,original6=0,interior4=100.
Eachmodel115200rows/3168000nonpaddingtokens. Masked/HOLDOUT never fitted;original6
TRAIN denotes a value partition,not fitting those prompts. Fresh seeds do not
make an independent external task family. Same tokens/updates do not imply equal
measured FLOPs/time. Smoothmax changes weighting and curvature;finite precision
may underflow tiny weights. No unique gradient-starvation or optimizer-cause claim.

Gate:all5candidate full original2..6+interior4;EACHseed/domain/split answer AND
both-query gains nonnegative vs EACHcontrol(120inequalities each,240total);
strictly positive pooled interior TRAIN/HOLDOUT answer AND pair gains vs hardmax
(all4endpoints). Same accuracy.90,pair.80,evidence/querydrop.35,bothorder.80 scorers.
Zero headroom/strict tie remains valid negative;no threshold or subgroup relaxation.
Report every subgate,headroom,rescue/regression/support/collapse count,180terminal
summaries/120contrasts,77760normalanswers/38880pairs. MeanCE/hardmax/smoothmax loss
signs are descriptive and never rescue a failed correctness gate. Preupdate traces
are not final-checkpoint full-set losses or exact clipping counts. Gate F NOT PASSED.

## C348 native Validate, Execute and retention

Reuse .venv-py31315:Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5,CPUfloat64/threads2.
Run prefix:runs/c348-pair-smoothmax-<id>/. Revision:C348-R0;cleanup:C344-R1.
Immediateparent=C347diagnosticPASS,nestedC346negative0eligible;keep all501outputs.
The parent's5-argument saved reconstruction is inside no_neural;C348preflight and
training outside;C3484-argument saved reconstruction inside. Protect all direct/
lazy repository helpers and actual model-class dependencies;no unpinned fallback.

Validate precedes formal logging/publication:compile/import,registered runtime,
sixcleanupchecks,locks/source/input/parent semantics,one real-architecture objective
preflight,then full6825tests/247isolated modules once. Preflight checks5schedules,
3zero-step optimizer configs and12arm/cycle/family probes:24forwards/96rows,
96corecalls/48querycalls/12backwards/0updates,on1discarded unchanged model.
The closed validation.log and exclusive validation-receipt.json bind exactfolder,
HEAD,manifest,maps,runtime,parent,preflight record,fullregression/proofs and hashes.
A Validate failure stays local SKIPPED,experiment_executed=False,publish_attempted=False.

Execute rechecks controls,verifies and leases the499-file validation closure,
reuses native preflight/fullregression (both additional executions0),then performs
15-modeltraining,evaluation/replay,savedreconstruction and final uncachedrereads.
A separate fresh verifier repeats saved proof/byte/semantic bindings. Source958;
inputs10189=9681+501parentoutputs+7OWN;separatevalidationclosure499=497proofs+receipt/log.
Bothfinalpaths reread all10189inputs/499validationoutputs;no eviction or unlockedfallback.
Successor retains507=499validation/proofs+6science+primary+envelope. Auxiliary
process/outerconsole transcripts are separate. Never rerun an accepted parent.

ScientificWORK:15models/optimizers,36000updates/backwards,1728000trainingrows,
41130forwards/2220480rowpresentations,164520corecalls/82260querycalls,30stateloads,
1checkpointbundleload/write,network0. Rawlogits1008599040bytes. Preflight,parentchecks
and historical regression fixtures have separate accounting. Scienceoutputs:
experiment-plan.json,training-traces.json,trained-models.pt,evaluations.pt,
measurements.json,validation-summary.json. Primaryfold-c348-trained-v1 distinguishes
PASS/FAIL capability from scientific_execution_valid=true;GateF/productionfalse.

## Inherited regression compatibility seals

Append-only historical provenance,not current ACTIVE state. Retain this section whenever
the handoff is rewritten while the inherited pinned tests remain in the regression.
The accepted C273 preflight recovery and docs/experiment-authoring-runtime-gate.md
(Mutable handoff lifecycle rule) require this specific legacy marker permanently.
C273..C278 also assert it. Do not delete it during later acceptance or activation edits.
C272manifest seal:89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.


## Historical context and stop

Earlier C344/C345/C346/C347 acceptance and preflight recovery records remain immutable.
The C344-bounded cross-experiment synthesis is historical;subsequent addenda update it.
The exact8799-byte accepted-C347 handoff is archived at
docs/handoff-history/c348-pre-activation.md,SHA256
8d70b1b801cc92e3fe989f4792e8f65a7af9e3d841630fa3a37bf9ec336556d5.
Before delivering a command,recheck all11C272..C282 handoff consumers and the actual
C348guard on the final readiness commit. Preserve the permanent compatibility seal.
Freeze the experiment branch during the user run. Fetch remote C348latest.json/log
on completion;execution HEAD differs from publication commit. A preflight failure
is local-only SKIPPED and stays on C348. A later integrity failure is INVALID/
RETRY SAME C348,without changing its scientific conditions. Preserve the attempt;
no automatic retry. Transport failure needs existing-log recovery,not science rerun.
A valid capability FAIL is accepted negative. C349 is not registered.
