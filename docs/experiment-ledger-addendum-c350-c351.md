# C350 acceptance and the next saved-localization question

Date:2026-12-09 Japan time. Response mode:formal result.
Stage of accepted experiment:V5-B-QUERY-SWAP-AUX.

## Formal verdict

**C350 ACCEPTED VALID NEGATIVE.** The complete registered execution is valid;
the fixed query-swap auxiliary fails its preregistered capability conjunction.
candidate_gate=false,eligible_seed_count=3. This is a scientific FAIL with valid
execution, not a new execution error or permission to retry C350.

C349 remains ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY),C348 remains ACCEPTED VALID
NEGATIVE/candidate_gate=false/eligible1. Gate A/B PASSED,C/D PASSED in measured
scope,E PASSED,F NOT PASSED. No production adoption or broader gain is claimed.
C351 is not registered by this acceptance commit. Its source/preregistration and
independent post-authoring review must be separate before readiness or a command.

## Execution and publication identity

| Identity | Value |
| --- | --- |
| Scientific execution HEAD | 5ace50aa451bca94f37e4b6438285b66c8b591a6 |
| Log publication commit | 7b0aaea30269e3e08f89b59adda948e5ab2944c6 |
| Publication timestamp | 2026-12-09T02:09:04+09:00 |
| Reviewed source correction | 99c205b73a57527c90e33785790f7c907de685eb |
| Manifest | 47bcdee0a517733761b98f981b596ead5dc46aa729d67fa03ac41c5930c1229a |
| Run folder | runs/c350-query-swap-aux-86ca8651c96d4eefb5f79c8ec66b4625/ |
| Primary science/summary.json SHA256 | aab3c8e03228b60167ea8a7f06a13584bc7bafb5d5173ee92aa26b3914a44b95 |
| execution-envelope.json SHA256 | ee393709d7a641d3fd25a09ed4ebcf53ecd5bbeb7ecb835e2de519b567930cf3 |

Publication has the execution HEAD as its sole parent and adds only C350
latest.log/latest.json. All7OWN sources at execution/publication are byte-identical
to reviewed99c205:275084bytes. The accepted science test includes the reviewed R1
numerical-oracle correction and is now immutable accepted history.

The full public log was read through EOF. Git-normalized545968bytes/3933LF,
SHA256a9d109ec2361f94ca2fcc15c80b19d3d4f60764d085d5e795253d4c176808901,
restores549901Windowsbytes/SHA256
4f65c15b01867cbe161ce86f4fd5c206fca366ee9014beac34e0734a17c105dd,
exactly matching latest.json. EOF isrun_execution_valid=true after the science
and separate fresh verifier both exit0.

## Execution validity and repaired test

Full7010tests/251modules PASS in3967.401s;failures/errors/skips0. Actual loader
reconstruction finds7011raw candidates minus the sole inherited C204 exclusion,
7010unique selected IDs and exact6905-ID/249-module parent prefix. OWN105=70+35.
Every module begin/complete identity, test count, success-dot count and exit
reconciles;all254supervised exits are0. Reuse of numeric PID values across distinct
invocations is not a violation of fresh-process isolation.

Full ordered IDs SHA256:
c3610cee07be9d4a7d654b29a0b5e5cef6e812f547f37d203ad3e0046eebc6b6.
Parent ordered IDs SHA256:
e124ea0772891c263c292629de66e4fe57d7c24949a232607f8e5b09723fc681.
OWN ordered IDs SHA256:
d2f52d8211f40b1abde5fdcb212ea7c61e70d82beabc410cc11ba239bdeccc61.

The previously failing module249 now passes70/70 in157.015s, including the
repaired independent-update test. Module250 passes35/35 in32.090s. Historical
C341module231 passes32/32 in17.679s. These results establish successful validation
in this attempt;they do not quantify the previous Windows rounding difference
or identify the old C347 access-violation cause.

Six C344-R1 cleanup cases and native lock checks pass. The pinned native runtime
checker enforces Windows/Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5,deterministic
algorithms,CPUfloat64 and2threads. These versions are source-enforced attestations,
not a separately printed runtime dictionary in the public log.

Native objective preflight runs once inValidate:5schedule validations,16forwards,
64rows,8backwards,0updates and2zero-step optimizer configurations. Its public JSON
independently passes the saved preflight checker;digest
762c223d40b9a5afc67a67ffac7876773c4dd75fb5269831d1d1b745f4733faa
matches Execute reuse. Full regression also runs once inValidate;Execute runs
zero additional full suites andzero additional native preflights.

Closed validation.log reconstructs exactly255673LFbytes/SHA256
cb63ccf92e33d330af334f10706ee7d7a886773af812dc74a881c5b4a0bebdd2.
Receipt SHA256:c2d68f8a516c5a868465b6a3ec270cfff0fac7e457700da8dbb304c65d45c7b2.
507-file closure SHA256:cd704a1bda9a7cf9a1d5e61cb3da7d11011653d9fbc916479d15bf12a4fc3b97.
All972sources/11219inputs and507validation files remain protected. Both science
and fresh verifier finish uncached rereads of all11219inputs and507validation
files. Immediate C349 saved semantics and509parent outputs are verified with
zero ancestor scientific reruns.

Preserve all515C350outputs:6science files,primary,envelope and507validation/proof
files. The507closure contains505proofs(3+2*251),receipt andclosedlog. Preserve
C349509,C348507 and every ancestor input. The one C350-VALIDATION-RESUMPTION-1
opportunity is consumed;old failed Validate evidence remains local andunchanged.

## Deciding metrics

| Registered condition | Measured result | Decision |
| --- | --- | --- |
| All5candidate models pass complete gates | 3/5 | FAIL |
| Every seed/domain/split answer andpair gain nonnegative | 114/120 inequalities | FAIL |
| Pooled interior TRAIN answer/pair gains strictly positive | 0/0 | FAIL |
| Pooled interior HOLDOUT answer/pair gains strictly positive | 0/0 | FAIL |
| Interior control headroom at each of4endpoints | 0 | ceiling=true |

Ordinary CE complete-gate passes2/5;query_swap3/5. Candidate full passes are
350002,350003,350005;control full passes350001,350003. All normal errors and
all local/order gate failures occur inoriginal6. Normal views oforiginal2..5
andinterior4 are perfect in both arms across the full cohort.

The six failed non-regression inequalities are the two endpoints at each of:

| Seed | Domain/split | Answer gain | Pair gain |
| --- | --- | ---: | ---: |
| 350001 | original6/TRAIN | -3 | -3 |
| 350001 | original6/HOLDOUT | -4 | -4 |
| 350004 | original6/TRAIN | -2 | -2 |

All other inequalities are nonnegative. Pooled gains cannot override these
registered per-seed failures.

| Original6 count | Ordinary CE | Query-swap |
| --- | ---: | ---: |
| TRAIN correct answers | 2865/2880 | 2871/2880 |
| TRAIN both-query-correct pairs | 1425/1440 | 1431/1440 |
| HOLDOUT correct answers | 1427/1440 | 1434/1440 |
| HOLDOUT both-query-correct pairs | 707/720 | 714/720 |
| TRAIN collapsed pairs | 15 | 9 |
| HOLDOUT collapsed pairs | 2 | 2 |
| HOLDOUT wrong-observed answers | 2 | 2 |
| HOLDOUT absent-digit answers | 11 | 4 |

TRAIN15answer/pair rescues minus9regressions gives+6/+6. HOLDOUT13rescues minus
6regressions gives+7/+7. Every remaining original6error is in a one-correct pair;
there are no zero-correct pairs or outside-catalog outputs in these normal views.
Marginal collapse/support counts do not establish their joint overlap on each
rescued/regressed case.

| Seed/arm | Failed original6 local cells | Failed order cells |
| --- | ---: | ---: |
| 350001/query_swap | 4 | 1 |
| 350002/mean_ce | 6 | 1 |
| 350004/mean_ce | 4 | 1 |
| 350004/query_swap | 4 | 0 |
| 350005/mean_ce | 4 | 2 |

These public totals do not identify the exact profile/language/split/mask criterion
or order coordinate. Normal accuracy alone does not establish the complete gates.

## Scientific interpretation and claim limits

The fixed auxiliary does not satisfy C350's complete improvement-and-preservation
criterion. Pooled original6 correctness improves while some seeds regress.
Interior is already perfect for the fresh ordinary-CE cohort, so no strictly
positive answer/pair gain is possible at the four preregistered endpoints.
The original registration explicitly treats zero headroom as a valid negative;
do not change the comparator,seed set,threshold or scientific verdict afterward.

Original6 has zero training exposure, even for its value partition labeledTRAIN.
Do not describe its TRAIN names/prompts as fitted. Both languages,allprofiles,
normal/masked views andall5seeds remain relevant. Differences from C348's cohort
are not a controlled cross-experiment seed or architecture effect.

The auxiliary changes gradient direction,scale andcurvature. The observed results
do not isolate an optimizer,capacity,query-binding or convergence cause. Lower
terminal losses or positive query-swap gaps never replace full256argmax correctness
or dependence/order gates. No output filtering,checkpoint selection or production
adoption follows from this result. Gate F remains NOT PASSED.

## Independent scientific reconciliation and evidence boundary

All10seed results,120normal/support records,5paired comparisons,60normal contrasts,
120terminal records withall4objectives and60terminal contrasts are present in
the fixed public report. They retain51840normal answers/25920canonical pairs.
Root and an independent reviewer reconstruct identical194188canonical bytes,
SHA256ac91e84d02f88d9d711e968a04f77bdffc0a0b582720618c481b9e7f13ef1aec,
and pass the pinned C350check_summary plus independent count/gate/loss arithmetic.

The reconstructed integrity fields paired_conditions_valid=True,all_replays=True,
evaluation_policy=native_before are required writer/verifier invariants supplied
from the valid native attestation. They are not separately emitted summary fields.
Full native primary/envelope,maps,individual proof JSON andtensors/checkpoints
were not separately downloaded. Source-enforced successful native verification
attests those bindings;public arithmetic reconciliation is not raw tensor replay.

Independent execution audit:114269bytes,SHA256
6fc22f9c5d26d23952fffe98b3bc3234cc374fea1d5373ba2c1d19b1bc30066b.
Independent scientific audit:9028bytes,SHA256
ab5d9f1d799b24b67bb6bd707ce67feb1745e63bada1d4582b351f7c1727b7b1.
Root scientific audit:16175bytes,SHA256
ad2100341c579c99372ab3d36009012a52fc0050542c61aedbfe8a8a8a33697f.
No author/native test,training orneural replay was rerun for acceptance.

## Next one-question design — not registration by this commit

Prepare C351 saved query-swap localization:which unchanged local/order gate
coordinates and matched normal-answer support transitions account for C350's
remaining original6failures and mixed per-seed gains?

Use all10saved evaluation records acrossall6domains/2splits/3profiles/bothlanguages.
Reconstruct every fixed local/order gate,identify failed criteria andcoordinates,
and reconcile candidate/control normal rescues/regressions with exhaustive
correctness,support andsame/different-answer transitions. Preserve C350's complete
summary andfour-objective terminal projection. No new training,forward,backward,
state installation,checkpoint,coefficient search or capability promotion.

Source/preregistration,author quality checks,independent committed remote review
and a later readiness checkpoint must precede any C351command. Acceptance and
new registration remain separate commits. Until then C351 is NOT REGISTERED.

The prior handoff is archived exactly atdocs/handoff-history/c350-pre-acceptance.md,
20927bytes/SHA25604c765aa73b68b24eda466fa0c237f753bcf082154fc991882bc8097251afc4c.
Permanent C272seal:
89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
