# C347 acceptance and the C348 fixed smooth-pair objective question

Review date:2026-12-06 Japan time.

## Formal verdict

**C347 ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY).**
The registered full native validation, saved-only loss/correctness-transition
diagnostic and separate fresh verifier completed. This establishes complete
coverage, arithmetic conservation and protected execution under C347's contract.
C346 remains ACCEPTED VALID NEGATIVE,candidate_gate=false/eligible_seed_count=0.
Gate F remains NOT PASSED;no production adoption or broader capability improvement.

The original failed C347 Validate remains operational SKIPPED. Native probe R1
remains UNRESOLVED;R2 remains operational NON_REPRODUCED. Neither their outcomes
nor the original unknown AV cause is rewritten by this successful new attempt.
The single opportunity in c347-validation-resumption.md is consumed.

## Execution identity and evidence scope

| Item | Verified value |
| --- | --- |
| Scientific execution HEAD | 1adf3afc65e17496492fce28ed251c55e7b3490a |
| Log publication commit | 275fef68c150e1e407c170792bf5ce009208638e |
| Publication scope | Sole parent is execution HEAD;only C347 latest.log/latest.json |
| Log Git blob | 87c086c8c682cb5ce7eaf08254d4970d4ec7c70e |
| Metadata Git blob | 627d78926c2a5b5ac7f687b1f8899cf4af2d085d |
| Git LF log | 1183394bytes /3286LF |
| Git LF SHA256 | 64e6a28bbf6e64020551be34fed16b22a4eb803dda8f052fc848f51e1b4dc456 |
| Original Windows log | 1186680bytes |
| Original SHA256 | 94c3fe7128eea54e9a0778962d6082542d453bc1684af922de8fd2de0f80ca50 |
| Run folder | runs/c347-saved-loss-transition-6662846d93544098aa659c15d4bc0320/ |
| Primary summary SHA256 | 35964790f9984e595ca2dcf2c69d9b6805c1aedff66f716022be26b59c451605 |
| Execution envelope SHA256 | 9db39d0445522afccf3c5701e167a5a466632fc854e89c4edae59f4b6f0f0f5e |
| Manifest | 8e85821c7d4e69c49cd0695ccb5126a7dbb8b5cc0f5b9ca77f5fb0cd98a0aee3 |

Root and independent review reconstructed CRLF bytes to the exact metadata hash
and size, checked strict JSON, and compared all seven OWN blobs with reviewed
source3f34750492c065ca9185517bd2e9e8f8b8865464. They are unchanged.

The publicly emitted180parent terminal summaries,120parent contrasts and120
decompositions, WORK and provenance reconstruct the complete C347 validation
summary together with the already published C346 summary. The real pinned
check_summary accepts that reconstruction. Its canonical1121632bytes hash to
2cfb41fa5f85a95ed196089114f2c097efa82d27d2efc8a99ff5921e49a7345e.
The nested C346 summary digest is
16768a9a7994d8f9e6c4f7202a886c1bbf77422364e0a05f8c0a00b52d488325,
which agrees with C347's published source fingerprint and previous acceptance.

This is independent reconstruction of published aggregate arithmetic. It is not
independent replay of user-native tensors or a reconstruction of unexposed primary
and envelope bytes. Raw evaluations,full observations/decomposition files,individual
module receipts,complete source/input maps and the native validation receipt were
not separately fetched. Their complete byte/semantic verification is attributed
to the pinned native verifier. diagnostic_complete and inherited replay/integrity
flags are preserved as verifier attestations,not invented raw measurements.

## Execution validity

Full6724tests/245isolated modules PASS in2527.110seconds (about42minutes7seconds),
failure/error/skip0. Independent actual suite construction matches6724unique IDs,
245groups and the exact6652-ID/243-module parent prefix;no test cases were rerun
for this inventory audit. All245 ordered module begin/complete markers,unittest
counts/OK records,progress and process topology agree. All248 supervised exits
(245modules,regression,science,freshverify) are0. OS PID integers are reused across
some completed modules;do not claim245 globally unique native PID values.

Full ID SHA256:28b5c7fc80732b94cdb32f94f241cc142dff3e9da0dc68fdba26ded270ffef58.
Parent ID SHA256:39ced3110d4a2d9288390401f53000fc322e4541a17ea47384553e7767425394.
The sole inherited C204 test33 exclusion remains unchanged. The formerly failing
C341 module completes its32tests in this full attempt;the successful probe is
not substituted for its fresh module proof.

Six C344-R1 cleanup cases pass with the receipt bound to this execution HEAD.
Native lock probe,registered loaded-runtime checks,parent/source reconstruction
and951source/9681input contracts pass. The deciding path includes the owned C347
benchmark/executor,protected C346/C345 helpers and their pinned ancestor chain;
no newly uncovered direct repository dependency was found.

Validate ran the complete suite once and closed its log before writing the bound
receipt. Execute reused the495-file closure and ran the suite zero further times:

| Reused evidence | SHA256 |
| --- | --- |
| validation-receipt.json | bce94a4a3444ff05753cee4fddd73b9d4a6b75a472cb5fd0f3a50c6acfca61fd |
| validation.log | 8a95b5705901866e28c4fd0f2d7867d39d1447f01da266f7f461eb274c203f67 |
| Complete495-file closure | a2ed4659d2c474d2bd237dfd27eaf8b88da432029c22306061c56baa286bcb09 |

The closed validation.log can independently be recovered from the copied outer
transcript:212891LFbytes with the exact published log hash above. The scientific
worker and fresh verifier both completed their9681input and495validation-output
uncached rereads. Final execution_envelope_verified reports6724tests,245modules,
951sources,9681inputs,495validation outputs and501retained outputs, followed by
run_execution_valid=true.

## Deciding diagnostic coverage

All15fixed C346 states,5seeds346001..346005,3arms,6domains,2splits,3profiles and both
languages were included. Normal coverage is77760answers/38880querypairs;matched
coverage is51840answers/25920pairs across both controls. All180terminal records,
120contrasts and120decompositions reconcile. Each answer-correctness,pair-correctness
and collapse partition has480explicit groups,including empty groups.

Every partition separately reproduces the full parent counts and loss deltas.
The three families overlap and must not be added together. Scientific work is
saved-only:training/model-forward/gradient/optimizer/model-state-load/new-checkpoint/
network calls are all0. Historical regression fixture work is separate.

## What accounts for lower loss with fewer correct answers

Interior HOLDOUT,default pair-max to half-rate pair-max:

- Correct answers1188 to1018 out of1440:111rescued minus281regressed = -170.
- Both-query-correct pairs516 to396 out of720:54rescued minus174regressed = -120.
- Mean CE0.993879073 to0.786599756:delta -0.207279316865.
- Pair-max1.774960732 to1.224536909:delta -0.550423823338.

The first transition letter is the control's correctness;the second is the
candidate's. C means correct. Answer W means wrong;pair W means not-both-correct
and includes one-correct pairs.

| Answer transition | Count | Contribution to whole1440-answer mean-CE delta |
| --- | ---: | ---: |
| CC:correct in both | 907 | +0.060945250132 |
| CW:regressed | 281 | +0.460033000013 |
| WC:rescued | 111 | -0.347198290402 |
| WW:wrong in both | 141 | -0.381059276607 |
| Complete partition | 1440 | **-0.207279316865** |

These are signed loss-sum changes divided by the full1440answer denominator,
not averages within each group. Still-wrong answers and rescued answers supply
enough loss reduction to outweigh increased loss in the other groups even
though more answers regress than are rescued. Lower CE need not change which
of256classes wins;an answer can become less wrong while remaining incorrect.

| Pair transition | Count | Contribution to whole720-pair pair-max delta |
| --- | ---: | ---: |
| CC | 342 | +0.021340692473 |
| CW | 174 | +0.652246298397 |
| WC | 54 | -0.410440123555 |
| WW | 150 | -0.813570690653 |
| Complete partition | 720 | **-0.550423823338** |

Pair-max changes compare the maximum query CE within each arm separately;they
are not maxima of the two query-wise CE changes.

## Seed variation and comparison with ordinary CE

| Seed | InteriorHOLDOUT answer gain | Both-query pair gain | Mean-CE delta | Pair-max delta |
| --- | ---: | ---: | ---: | ---: |
| 346001 | -47 | -36 | -0.214796515 | -0.692954307 |
| 346002 | +48 | +38 | -2.392689537 | -4.508998371 |
| 346003 | -26 | -25 | +0.300316041 | +0.565307544 |
| 346004 | -124 | -80 | +0.771527970 | +0.943294305 |
| 346005 | -21 | -17 | +0.499245456 | +0.941231712 |

Seed346002 contributes -0.478537907/-0.901799674 to the five-seed mean loss deltas.
The other four seeds' means are +0.339073238/+0.439219814. All five remain in every
formal aggregate;this shows sensitivity to one large recovery,not a new exclusion.
Seed346001 independently has lower both losses with47fewer answers/36fewer complete
pairs,so the mismatch is not merely caused by pooling different seeds.

HOLDOUT collapsed pairs increase196 to285:151new collapses,62resolved and134persistent.
Ordinary CE has32collapsed pairs. The published collapse and pair-correctness
partitions are separate;their aggregate counts do not establish one-to-one overlap.

Against ordinary CE,the half-rate arm has fewer interior correct answers in
all5seeds on both TRAIN and HOLDOUT. HOLDOUT totals are1395 versus1018 answers and
683 versus396both-query pairs. Candidate-minus-ordinary losses are +0.679230016
meanCE and +1.030197249pairmax. Ordinary CE remains an essential control.

## Interpretation and non-claims

C347 answers the registered arithmetic question. It does not identify the
optimization mechanism that produced the terminal states. These are matched
cross-arm terminal comparisons,not temporal learned/forgotten events or evidence
of convergence,undertraining,gradient starvation,causal clipping,calibration or
capacity limits. No learning rate is selected from this diagnostic. C346's
complete negative gate and all subgates remain unchanged.

The successful full regression establishes this attempt's validity. It does not
identify the original access violation's component or prove it cannot recur.

## Repository update and preservation

The exact pre-acceptance handoff is archived at
docs/handoff-history/c347-pre-acceptance.md:23696bytes/SHA256
d612098d5765eee7bf1954943822ff612aabbba5e9b5bd350adfa9c58a88407a.
Keep the permanent C272 compatibility seal when accepting or activating a child.
All501native C347 contract outputs remain required:4science,primary,envelope and
495validation/proofs. Those495include493regression proofs plus the closed
validation.log and validation-receipt.json. Keep inherited C346 and earlier outputs.

## Next one scientific question — not registration

**Does a prospectively fixed smooth within-query-pair maximum improve interior
answer/both-query correctness with complete retention versus hardpairmax and
ordinary meanCE at the same rates and training budget?**

Proposed C348 has3fresh paired arms:mean_ce,pair_max,pair_smoothmax. For query
losses a,b,the candidate pair loss is tau*(logsumexp([a/tau,b/tau])-log(2)),with
tau fixed to1nat. Every arm uses default noncore/core rates0.005/0.0005 and the
same2400updates,initialization,data/order/exposure,architecture and clipping.
Fresh seeds348001..348005/orderseeds348101..348105 avoid treating C346's inspected
states as an unseen confirming cohort. They do not create an independent task
family or untouched external benchmark.

For unequal query losses,hardmax directs the pair-loss derivative to its larger
member. Smoothmax varies the relative weights continuously. The change also
alters the objective surface and curvature;C347 does not prove that winner-only
weighting caused the earlier failures. Finite precision can make a very small
weight effectively zero,so this is not an unconditional gradient-nonstarvation
guarantee. Tau1is one prospectively fixed candidate,not an optimized value.

Retain the complete correctness/retention gate,ordinaryCE control,all5seeds and
all strata. No temperature search,learning-rate change,seed replacement,intermediate
checkpoint selection or loss-sign-based acceptance. An additional saved-margin
diagnostic is not a prerequisite for this bounded prospective experiment.

This acceptance commit does not register C348. Its source/tests/runner/launchers/
preregistration must be committed separately,pass author checks and independent
review of complete remote bytes,then activate before a command is supplied.
