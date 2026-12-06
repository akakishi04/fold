# C348 acceptance and C349 saved smoothmax failure localization

Review date:2026-12-06 Japan time.

## Formal verdict

**C348 ACCEPTED VALID NEGATIVE.** The registered fixed-tau pair-smoothmax
comparison completed validly. Its candidate gate is false and eligible_seed_count
is1. A positive pooled improvement against hard pair-max does not satisfy the
fixed all-seed retention and two-control nonregression conditions.

C347 remains ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY);C346 and C344 remain
ACCEPTED VALID NEGATIVE. Gate A/B PASSED;C/D PASSED in measured scope;E PASSED;
F NOT PASSED. No production adoption or broader capability improvement.

## Execution identity and evidence scope

| Item | Verified value |
| --- | --- |
| Scientific execution HEAD | 4743cb7ff4a40b0266043aaabbbbed205b7403b8 |
| Published log commit | 325b023fd4e7aa3a23f928e8878b04d03fdd442b |
| Publication scope | Sole parent is execution HEAD;only C348 latest.log/latest.json |
| Publication timestamp | 2026-12-06T21:39:11+09:00 |
| Log Git blob | d21265201550359d3bcb5909ac2989131823d367 |
| Metadata Git blob | ba56efae56c84eda4e70fa0cc0b49aaa4234ddcc |
| Git LF log | 657524bytes /4126LF |
| Git LF SHA256 | 9f7e193bc0d821d195cde337ad55183995197e73c1d19dbc6b9301af425cd571 |
| Original Windows log | 661650bytes |
| Original SHA256 | 82a41cf966672b7848a1bc78113f2d83ca190b6e97bc2a35937ca401cf79ad0a |
| Run folder | runs/c348-pair-smoothmax-7e45e0d072164a6997a4a3aa6d220a44/ |
| Primary summary SHA256 | 013dc63776e33eec39fbbc4efda3a78b1bbfa53124f38240d6437d7df1d8bb91 |
| Execution envelope SHA256 | 6ea531b4578340f759632ecd15a308edfd79ae29a06d635dd90ba2cd2d75fc5f |
| Manifest | 305b1c3d486d012c0ac5647c39f9af1dc478b74a43170349faa69327826c2b4b |

Root and independent reviewers reconstructed CRLF bytes to the exact metadata
size/hash. All7OWN blobs remain identical to reviewed source
c31c304b9d24a90bc6db6c9f4bb7416bbc9cd0d4. No scientific source was changed by
the publication commit.

All15seed results,180normal summaries,10paired seed/control records,120normal
contrasts,180terminal objective records,120terminal contrasts and gate/work
records reconstruct the complete public validation-summary. Root and independent
reconstructions agree byte-for-byte and pass the pinned C348 check_summary:
287644canonical bytes/SHA256
c2ae79199d0ca6929390b63671e47b2089431703c84f9b193ee168c26a293242.

This independently checks published aggregate arithmetic and gate reconstruction.
It does not replay the user-native tensors. Full primary/envelope bytes,raw
evaluation/checkpoint files,individual module receipts and complete source/input
maps were not separately downloaded. Their byte and semantic checks remain
attributed to the pinned native verifier. Integrity fields are native attestations.

## Execution validity

Full6825tests/247isolated modules PASS in3634.299seconds (60minutes34seconds),
with failures/errors/skips0. The actual loader inventory independently reproduces
6825unique ordered IDs,247groups,OWN101 and the exact6724-ID/245-module parent
prefix. The sole inherited C204 exclusion is unchanged. All247module begin/end,
progress,unittest counts and process-topology records agree;all250supervised
process exits are0. OS PID integers may be reused between completed invocations.
The historically failing C341 module passes32tests in26.732seconds in this run;
the original C347 access-violation cause remains unknown.

Full ordered-ID SHA256:
c4491483c64ab4289549bedc30fcd69169f3fd65772c951921205123e53edd7f.
Parent ordered-ID SHA256:
28b5c7fc80732b94cdb32f94f241cc142dff3e9da0dc68fdba26ded270ffef58.

Six C344-R1 cleanup checks,native lock protection,the registered loaded runtime,
parent semantics and958source/10189input registration pass. Deciding-path
dependency review found no missing new direct pin:55existing dependency blobs
are unchanged,exact inherited maps remain required,and actual model dependencies
fail closed if absent. This source-backed coverage is not a claim that the full
native map was downloaded.

Validate ran the real native objective preflight once and full regression once.
Execute reused both and ran each zero additional times. The discarded preflight
used24forwards/96rows/12backwards/zero updates,with unchanged model state.

| Reused evidence | SHA256 |
| --- | --- |
| Native preflight | faf8db1b664f8577fa7528b8b7dd0feab5dc29cb3cba9325ea8812514d2aeed6 |
| validation-receipt.json | be08dcb34b80150d606e75bd83c181c9f379e2917ce726b48a661e17b9a64fd9 |
| validation.log | 191a4505da46c1c4cda2eef674cf6bfdb35462768297360333f53ce7710b4f47 |
| Complete499-file closure | fdf893e6af9723d5792b8a854fbd8e2d10bf45979b464269a77b742db09bcf54 |

The copied outer transcript independently reconstructs the249480LFbytes of the
closed validation.log with that exact hash. All15fits reached2400updates before
cohort evaluation. Scientific work matches15models/optimizers,36000updates and
backwards,1728000trainingrows,41130forwards,2220480rowpresentations,
164520corecalls,82260querycalls,30state loads and one checkpoint bundle load/write.
Network calls0. Historical regression fixtures and preflight are separate work.

The scientific worker and separate fresh verifier each completed10189input and
499validation-file uncached rereads. Final execution_envelope_verified reports
958sources,10189inputs,6825tests,247modules,499validation outputs,507retained
outputs,then run_execution_valid=true. Scientific status FAIL is the capability
result;the persisted-training integrity record has status PASS.

Independent execution audit SHA256:
b9235c1078cc9b0c66d7137e243b9f19065bc8cdc8438625858db73b04fadfc5.
Independent scientific audit SHA256:
f93c6cfef626f1b31b1fee8f115d853afced3e698e3c20d9a585ec4b187013df.

## Deciding metrics

| Fixed candidate condition | Result |
| --- | --- |
| All five complete original-plus-interior gates | FAIL;1/5 |
| Every answer/pair nonregression versus hard pair-max | FAIL;102/120 inequalities pass |
| Every answer/pair nonregression versus ordinary mean CE | FAIL;98/120 inequalities pass |
| Four strict pooled interior gains versus hard pair-max | PASS;TRAIN +190answers/+192pairs,HOLDOUT +135/+93 |
| Eligible seeds | 1/5;348003 |

All three arms pass their full original-plus-interior gate in1/5seeds. The
smoothmax arm retains original2..6 in4/5seeds,but its interior gate passes only
348003. Fixed subgates include masked-dependence and both-order conditions;
pooled normal accuracy alone is not a substitute.

| Interior normal result | Mean CE | Hard pair-max | Pair-smoothmax |
| --- | ---: | ---: | ---: |
| TRAIN correct answers /2880 | 2812 | 2471 | 2661 |
| TRAIN both-query-correct pairs /1440 | 1373 | 1034 | 1226 |
| HOLDOUT correct answers /1440 | 1405 | 1155 | 1290 |
| HOLDOUT both-query-correct pairs /720 | 685 | 513 | 606 |

Smoothmax-minus-meanCE is -151answers/-147pairs on TRAIN and -115/-79 on
HOLDOUT. Smoothmax loses interior answers against ordinary CE in4seeds and ties
348003 in both splits. Hardmax has positive aggregate headroom at all4endpoints,
so the negative result is not caused by a perfect-control ceiling.

## Why the hardmax aggregate gain is insufficient

| Seed | Interior TRAIN smooth-minus-hardmax answers/pairs | Interior HOLDOUT answers/pairs |
| --- | ---: | ---: |
| 348001 | -16/-16 | -12/-8 |
| 348002 | -13/-13 | -9/-8 |
| 348003 | 0/0 | 0/0 |
| 348004 | +243/+241 | +180/+120 |
| 348005 | -24/-20 | -24/-11 |
| All5seeds | +190/+192 | +135/+93 |

The positive aggregate is supplied by348004. The other four seeds together give
-53answers/-49pairs on TRAIN and -45/-27 on HOLDOUT. This is an exact descriptive
decomposition,not a seed exclusion or a replacement gate. All5remain in the result.

The348004hardmax model fails all72local and36order cells in each of the6domains.
Its interior HOLDOUT has72/288correct answers,0/144both-correct pairs and
144/144same-answer pairs. The same-seed smoothmax has252/288answers,120/144pairs
and19same-answer pairs;meanCE has275/288,131/144and11. Same-answer predictions
within each query pair do not establish one constant prediction across all pairs.

| Interior HOLDOUT diagnostic count | Mean CE | Hard pair-max | Pair-smoothmax |
| --- | ---: | ---: | ---: |
| Same-answer query pairs /720 | 33 | 205 | 103 |
| Wrong supplied-value answers /1440 | 33 | 127 | 74 |
| Absent-digit answers /1440 | 2 | 158 | 76 |
| Outside-catalog answers /1440 | 0 | 0 | 0 |

The supplied-value category means the other supplied value was selected. An
absent digit is a catalog digit missing from that prompt's supplied values.
These are unmodified full256argmax outputs. Current aggregate collapse/support
counts do not identify their exact intersection with pair rescues/regressions.

Mean terminal losses also remain descriptive. Interior HOLDOUT meanCE is
0.090227596/0.945345665/0.260316496 for meanCE/hardmax/smoothmax,respectively;
The meanCE numbers are equally weighted across the five seeds in this split.
The formal gate uses the exact accepted correctness records,not loss signs.

## Interpretation and boundaries

At fixed tau1nat,identical rates0.005/0.0005 and2400updates,smoothmax provides a
large recovery relative to one severely degraded hardmax model but does not
deliver reliable all-seed improvement or preserve ordinaryCE's interior answers.
The data do not support adopting it. They do not establish that every temperature
is ineffective or identify optimizer instability,gradient starvation,capacity,
clipping,convergence or a causal memory mechanism. Do not select a new tau/rate
from these outcomes or replace the bad seed.

C348uses fresh seeds different fromC344/C346. Cross-experiment aggregate
differences are not paired objective-by-rate comparisons or an independent task
family. Loss and correctness changes are terminal cross-arm measurements,not
temporal learned/forgotten events.

## Preservation and repository update

The exact previous handoff is archived asdocs/handoff-history/c348-pre-acceptance.md:
15932bytes/SHA256399224f3470bfd54751f9e59e825436589612235ca7b364beddde2f76dbc439c.
Keep all507native C348contract outputs:6science,primary,envelope and499validation
files. The499include497regression proofs plus validation-receipt.json and the
closed validation.log. Preserve all501parent C347outputs and earlier inherited
inputs. The prior C347failedValidate/R1/R2history and original unknownAVcause
remain unchanged. Preserve the permanent C272compatibilityseal.

## Next one scientific question — not registration

**Which joint correctness,query-collapse and answer-support transitions in saved
C348outputs account for the aggregate recovery against hardmax and remaining
regressions against ordinary CE?**

ProposedC349is a saved-only diagnostic of all15fixed states,all5seeds,6domains,
2splits,3profiles and bothlanguages. It reconstructs unchanged gate cells and
matches canonical query pairs against bothcontrols. Each of120comparisons has
all16joint pair-correctness-by-collapse categories,including empty categories;
each category carries its complete4x4individual-answer support-kind matrix.
Every joint partition must reproduce parent gains/rescues/regressions,normal
support/collapse counts and all3terminal objective totals. Exact joint counts
resolve the overlap that separate aggregate partitions cannot establish.

No fitting,forward,gradient,optimizer,state loading,new checkpoint,prompt change,
prediction repair,seed filtering,temperature/rate choice or desired-sign gate.
PASS means diagnostic integrity only and preserves C348false/eligible1 with
every subgate. Localization does not identify the training mechanism.

This acceptance commit does not registerC349. Its source/tests/runner/launchers
and preregistration are committed separately,then require author checks and
independent review of complete committed remote bytes before activation.
