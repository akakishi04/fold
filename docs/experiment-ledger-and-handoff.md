# FOLD experiment ledger and handoff

Updated:2026-12-06 Japan time.
Conversation protocol:docs/experiment-conversation-handoff-protocol.md,Current response format v2.

## Formal state

Gate A/B PASSED;Gate C/D PASSED in measured scope;Gate E PASSED;Gate F NOT PASSED.
**C348 ACCEPTED VALID NEGATIVE.** Valid fixed-tau pair-smoothmax execution,
candidate_gate=false/eligible_seed_count=1. C347 remains ACCEPTED PASS
(DIAGNOSTIC INTEGRITY ONLY);C346/C344 remain ACCEPTED VALID NEGATIVE.
C345 remains accepted diagnostic evidence. No production adoption or broader capability gain.
**C349 NOT REGISTERED.** Acceptance checkpoint;no executable next-C command yet.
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

## Next question and registration boundary

ProposedC349:which joint correctness/collapse/support transitions account for
C348's aggregate hardmax recovery and residual meanCE regressions? Saved-only,
all15states/5seeds/6domains/2splits/3profiles/bothlanguages. Keep unchanged gate
localization and full16paircorrectness-by-collapse categories percomparison;
insideeach a4x4answer-kind transition matrix. Preserve allparentnormal/paired/
terminal objective records and negative subgates. No fitting,forward,gradient,
optimizer,state load,newcheckpoint,prompt repair,subset selection ornewthreshold.
PASS would mean diagnostic integrity only,not capability gain or training causality.

Acceptance and newsource registration must be separate commits. Nextsource/tests/
runner/PS/preregistration must pass realauthor checks and independent committed
remote-byte review before ACTIVE status or a usercommand. Reuse .venv-py31315:
Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5,CPUfloat64threads2. Expectedbranch:
feat/sft-target-loss;never usemain merge as executionExpectedHead. Use activev2
launcher after final readiness. Freezefeature while userexecutes.

## Inherited regression compatibility seals

C272 manifest:89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
Retain this permanent seal and immutable acceptance references. Do not edit
accepted/pinned source or tests to track mutable ACTIVE orlatestlog state.
