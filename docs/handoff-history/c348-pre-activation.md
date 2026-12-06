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
C348 NOT REGISTERED. Do not rerun accepted C344/C345/C346/C347.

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

## Next one scientific question — not registration

C348 candidate:does a prospectively fixed smooth within-query-pair maximum improve
interior answer/both-query correctness with full retention versus hardpairmax and
ordinary meanCE at the same rates and budget?
Three fresh matched arms:mean_ce,pair_max,pair_smoothmax;tau=1nat,normalized
logsumexp of the two full256query CEs. All use noncore/core rates .005/.0005,
2400updates,common initialization/data/order/exposure/architecture/clipping.
Fresh seeds348001..348005/orderseeds348101..348105;no tau search or seed selection.
The intervention changes the objective surface and weighting;it is not a proof
that winner-only weighting caused C344/C346 failures. Retain ordinaryCE as a strong
control and the existing complete correctness/retention gates. No extra saved-only
diagnostic is required before testing this bounded hypothesis.
Source/tests/runner/launchers/preregistration and independent committed-byte review
must be completed before activation or any user execution command.

## Inherited regression compatibility seals

Append-only historical provenance,not current ACTIVE state. Retain this section whenever
the handoff is rewritten while the inherited pinned tests remain in the regression.
The accepted C273 preflight recovery and docs/experiment-authoring-runtime-gate.md
(Mutable handoff lifecycle rule) require this specific legacy marker permanently.
C273..C278 also assert it. Do not delete it during later acceptance or activation edits.
C272manifest seal:89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.


## Historical context and stop

Earlier C344/C345/C346 acceptance and preflight recovery records remain immutable.
The C344-bounded cross-experiment synthesis is historical;subsequent addenda update it.
Do not rerun accepted ancestors. C348 is not yet registered in this acceptance commit.
Preserve the permanent compatibility seal and recheck all11 C272..C282 handoff
consumers plus the actual new guard on final activation. Freeze the experiment
branch during any user run. Publication failures require transport repair,not science rerun.
