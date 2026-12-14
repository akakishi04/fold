# C364 acceptance — learned local-operator consolidation

2026-12-14 Japan time. Stage **V5-B-NEXT-PRINCIPLE-CONSOLIDATION-PILOT**.

## Formal verdict

**C364 ACCEPTED VALID NEGATIVE.** Execution revision C364-R3 completed;
scientific revision C364-R0 and its original thresholds remain unchanged.
The scientific conjunction is FAIL: learning and eligible utilization succeed,
but dedicated operator quality and acquisition-cost repayment fail. Close this
fixed recipe; retain optimized exact computation. No same-C retry, larger
horizon, added seed, extended training or production promotion is authorized by
this result. The general formation/consolidation hypothesis remains unresolved.

## Exact evidence and validity

| Identity | Value |
| --- | --- |
| Scientific execution HEAD | `ce5806396a09f24c5058df5ecd0adf84d56d6c11` |
| Execution tree | `1b601d82efe4983493ce4d634fca881370a3d853` |
| Published log commit | `4e45e5a4ce496c696f4af3fa9b6af8d5762c20db` |
| Native console bytes | 356576 |
| Native console SHA256 | `f72cc2081aee0ca1e8587cc37ca06a6a0e3fc95f51b85beb115c2550218a2a7a` |
| R3 registration SHA256 | `f3ebf43b89d1c99e81227dce908728a31676226252557709f2419a4d43789874` |
| Scientific summary SHA256 | `5cc63465aeff3b268dc3db676162ab89123f4bf9e1c90738f54ae274f2f3b7a7` |
| Execution summary SHA256 | `f1297fa04b4d003d809e2d54693e3f54a071aafefe62050767167473b7f82083` |
| Dataset binding | `f0b1198446543e3ce122274ef9e7ac92a9b7c5b3d66ae561269f11153f284cf2` |

The root reviewer and an independent reviewer retrieved the exact publication.
It is a direct child of the execution commit and changes only the authorized
latest.log/latest.json pair. Native CRLF reconstruction matches both length and
SHA256. Independent review reconstructed all 21 closed child console logs and
worker proofs, exact ordered test IDs and process/context relationships. It
recomputed the qualification candidate
`c394950b526460cfc69cd51d08b8eb079deac75995d4de4ebea072c8069dd7c4`
and execution candidate
`821d956c1e0d3d945a34d553e14e77ac0ea4820115609d6f158a4b3c85ca7816`
from those records and matched the independent verifier references.

All **233 current tests in 17 modules** start and succeed, with zero skipped,
omitted, expected-failure or unexpected-success cases. The two R3 replacements
are exactly registered; the old R2 failures are preserved and not credited as
rerun. PowerShell 7.6.11 completes 10 actual shell cases / 56 captures. All
three native write/delete-exclusion probes and final lease rereads complete.
Qualification, saved verifier and parent closures reread 21931/21945/21949
files respectively. The exact 263 consumer pins and all six deciding scientific
modules are protected, including lazy executor imports. No protection gap was
found.

The science executes 24576 updates/backward calls, 41496 neural forwards,
12 independent model owners and six optimizers. A fresh saved-only verifier
constructs no model/optimizer and makes no backward or neural call; its
recomputed summary equals the producer and receipt. The public seven-file
scientific inventory plus receipt is consistent and bounded. Raw scientific
payloads remain on the native PC; the external audit verifies published proofs
of their native independent verification, rather than claiming to have obtained
or re-executed those raw payloads remotely.

### Runtime qualification acceptance

**C364-RUNTIME-Q2 ACCEPTED FOR THIS C364-R3 ATTEMPT ONLY.** Its complete runtime
SHA256 is `ce908901714ed8626a178eaf65f8b58b519ea29b2d54070671d126551cf01416`.
It is not a reusable qualification certificate and does not qualify another
consumer. Historical Q1 tests remain historical; no 7010-test rerun or new
runtime promotion is claimed. Native PENDING_EXTERNAL_REVIEW fields remain
untouched; this document records the subsequent external acceptance.

## Deciding measurements

| Registered condition | Observed result |
| --- | --- |
| Both arms learn, every seed | PASS, all six owners |
| Dedicated beats scale-preserving TRAIN mean | PASS, all three seeds |
| Eligible selected-motif calls use learned operator | PASS, 100% |
| Dedicated quality | FAIL, all 30 selected-motif strata |
| Dedicated amortized cost <=95% of both references | FAIL, all three seeds |

### Learning

Both arms have10423 independent parameters; tied width82 uses one transform
five times, dedicated width41 uses five distinct transforms. This is a
parameter-budget recipe comparison, not a clean causal ablation of sharing.

| Seed | Dedicated FINAL DEV loss | Tied FINAL DEV loss | Dedicated / TRAIN-mean loss |
| --- | ---: | ---: | ---: |
| 364001 | 0.0522425373 | 0.0389004072 | 0.4115584952 |
| 364002 | 0.0640165222 | 0.0454014161 | 0.5043120972 |
| 364003 | 0.0720340482 | 0.0440498400 | 0.5674729066 |

The TRAIN-mean DEV loss is0.1269383037585886. Dedicated improves over its
initial/mean response but is less accurate than tied on all three DEV seeds.
Learning alone does not establish an adequate replacement for exact computation.

### Quality

| Dedicated metric | Limit | Observed | Failing strata /30 |
| --- | ---: | --- | ---: |
| Mean marginal error | <=0.02 | Non-concentrated0.0352667–0.0506207 | 21 |
| p95 marginal error | <=0.05 | Worst0.1082970 | 21 |
| Maximum marginal error | <=0.10 | Worst0.1798625 | 15 |
| p95 absolute logZ error | <=0.35 | 0.3279373–1.1966800 | 28 |
| Maximum absolute logZ error | <=1.00 | Worst1.4375446 | 8 |
| p95 local complete-table error | <=0.20 | 0.5453897–0.8737894 | 30 |
| Maximum local complete-table error | <=0.60 | 0.6951164–1.3442418 | 30 |

All 30 tied strata also fail their full quality conjunction. Dedicated fails
already at depth1: TEST local p95 is0.5952598–0.8737894, while depth1 RETENTION
is0.5453897/0.6053275/0.6173931. Thus the negative cannot be attributed solely
to repeated composition. Depth4 TEST logZ p95 reaches0.6468891–1.1966800.

Concentrated exteriors produce tiny marginal errors (~4–7e-6) while local tables
remain wrong: their imposed +/-6 log factors dominate the query. They do not
provide evidence for accurate operator computation. Registered complete-table
and logZ checks prevent that effect from becoming a false quality PASS.

### Complete-task cost

| Seed | Dedicated/exact inference | Dedicated/exact at1M tasks | Dedicated/tied at1M tasks |
| --- | ---: | ---: | ---: |
| 364001 | 1.2697332 | 1.3597378 | 0.9989770 |
| 364002 | 1.2804101 | 1.3642431 | 0.9943933 |
| 364003 | 1.2787907 | 1.3677400 | 1.0110087 |

The fixed requirement is<=0.95 against both references. Dedicated is about
27–28% slower than exact even before acquisition and36–37% more costly at the
extrapolated horizon. Its setup is greater and its measured inference rates
exceed the required limiting ratios against both references; increasing the
horizon alone cannot attain the registered5% saving. One million tasks were
not executed: each seed/arm measured1728 TEST tasks, plus registered retention
and replay. This concerns CPUfloat64 instrumented complete tasks, including
native forward checks, not GPU throughput or a kernel-only optimum.

## Interpretation, limits and next concrete work

This result rejects the registered generic neural replacement recipe at its
quality/cost requirements. It does not reject every learned operator, determine
why particular interaction components are missed, prove a novel calculation
principle, establish learned structural formation, imply12B-class language
ability or pass Gate F. Full matching, motif selection and graph interface were
supplied. Independent parameter count was matched but width/arithmetic were not.

Close this fixed comparison and retain exact computation. The next concrete
scientific deliverable is a separately registered **saved-trajectory error
localization**: decompose the8-entry boundary tables into scalar/unary/pair/
triple components, separate newly injected local error from inherited incoming
error, and ask which final-step component corrections can recover the existing
query thresholds. It uses exposed C364 evidence, not a fresh generalization
population; oracle repairs are explanatory counterfactuals and cannot become
model outputs or adoption claims. No additional training, model forward or
same-recipe rerun is needed. Its implementation and review belong to a separate
commit after this acceptance, with its own current execution boundary.

The old R0/R1/R2 invalid attempts, all source, gates and native records remain
unchanged. C351 is still DEFERRED UNEXECUTED / NOT JUDGED. Gate F remains NOT
PASSED. Native diagnostic output must be reviewed before selecting a new learner.

## References

- [Exact accepted publication](https://github.com/akakishi04/fold/commit/4e45e5a4ce496c696f4af3fa9b6af8d5762c20db)
- [Exact console evidence](https://github.com/akakishi04/fold/blob/4e45e5a4ce496c696f4af3fa9b6af8d5762c20db/docs/experiment-run-logs/c364/latest.log)
- [Frozen scientific registration](c364-local-operator-preregistration.md)
- [Frozen R3 execution registration](c364-r3-execution-registration.md)
- [Formation/consolidation proposal](proposals/computation-formation-and-consolidation-2026-12-13.md)
