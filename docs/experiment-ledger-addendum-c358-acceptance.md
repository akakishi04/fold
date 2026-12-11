# C358 acceptance — current command-core ablation

Date: 2026-12-11 Japan time.

## Formal verdict

**C358-R0 ACCEPTED VALID NEGATIVE (GROUPED COMMAND CORE ABLATION).**

The native execution is valid. The fixed six-condition scientific gate fails
all six conditions. The registered comparison is closed under its prospective
valid-FAIL rule. There is no retry, seed exclusion, additional fit, or C359
activation in this acceptance.

The full selector does not show an advantage over the core-free GRU under the
registered data, initialization and training recipe. One full-arm seed also
misses the TRAIN qualification, so transfer interpretation is explicitly
**fixed-recipe trainability-confounded**. This is not a general ranking of
architectures, a rejection of Shared Basis, or a Gate F pass.

[Preregistration](c358-command-core-ablation-preregistration.md),
[execution contract](c358-execution-registration.md),
[published console](https://github.com/akakishi04/fold/blob/08b046ccbacb5fcb57b3e0c1bbe5f7c619de3c3a/docs/experiment-run-logs/c358/latest.log),
[publication metadata](https://github.com/akakishi04/fold/blob/08b046ccbacb5fcb57b3e0c1bbe5f7c619de3c3a/docs/experiment-run-logs/c358/latest.json).

## Execution identity and validity

| Binding | Verified value |
| --- | --- |
| Scientific execution HEAD | 65a72fea7afe257ddf3b48bb88da86f5f2ae6743 |
| Scientific execution tree | 59bc5f8d811e656a38295e2f3ef0248694fe44d0 |
| Independently reviewed source | a0f60832357f18a1eb2e4f12808110e07470a894 |
| Published log commit | 08b046ccbacb5fcb57b3e0c1bbe5f7c619de3c3a |
| Native CRLF log bytes | 2329136 |
| Native CRLF log SHA256 | 4d827668ed5039f24cd6563ee1fc5d6f4fb7876a6c88c2e738eb413d75c5a3f0 |
| Git LF log bytes | 2328790 |
| Git LF log SHA256 | 49e36287d6e4e7ec93acb0f0e5bd87b11a94ec1c92894b98ad75806780f49067 |
| Execution summary SHA256 | b973203606c377256b7d62d514608f6afdb4db848e4d9490c4b90608ffaaa6c7 |
| Execution envelope SHA256 | 90126e03a646cbc2539596c64763f3a1f1bc320aa296c1702eb361bde221937a |
| Candidate SHA256 | 4576922ecc6955b67e261963fd5bf4e3a995757f0b503b012c17bc479558423a |
| Context SHA256 | cddc039c1ac5d22a1126b8283e9c7ff66d66f6591d914e4c4992cf7846b4de3d |
| Registration SHA256 | 675d5aef7f21e3aea6d4a6b7f5d3e083d4effde3014979018cd90f83d612e284 |
| Science manifest SHA256 | 40b719cdb52de155b437f18e641e5b71af4869d36cf0cdcbe8b2c458dd5db960 |
| Cases SHA256 | 772c789c985f3ab60fe24fd79b3f7bc3fab5a97b06b0a479176eca5856192e2f |
| Q1 certificate SHA256 | c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5 |

The publication is a direct child of the scientific execution HEAD and adds
only the two C358 publication files. Uniform CRLF reconstruction from the Git
LF blob reproduces the native byte count and digest exactly. No evidence
repair is required.

All **221 current tests in seven modules** passed: 30, 37, 24, 18, 37, 24 and
51. Ordered planned, started and successful IDs match, with zero failures,
errors, skips, expected failures and unexpected successes. The ordered-ID
digest is 8c1c2da679770cb6a79d185c5ee9d09b95c73693940d5796fb2fbdc5ceb6c076.
The 7010 historical and 80 shared checks are Q1 evidence reused by the native
consumer; they were not executed again.

All nine supervised children exited zero. All seven module receipts and all
nine child logs can be reconstructed to their exact published hashes.
Science, independent-verifier and candidate records also reconstruct exactly.
Both native lock probes passed. Final uncached reference counts are
21498/21498 for the independent verifier and 21500/21500 for the parent.
The 18920-entry runtime identity remains
15505b4d87633de82fafdb0889f50bed498031308e74a3fbbdd8f5e007af9122.

The 2552-path execution source map matches its Git tree, with 2205 frozen
paths, 344 controls, three original consumers and 94 consumer pins.
All 2194 accepted C357 noncontrol blobs remain unchanged. The reviewed-source
bridge changes only the allowed README, handoff and readiness controls.

Ten new owners completed 4000 Adam updates. No parent model was loaded or
trained. Each arm pair has identical surviving INITIAL weights and independent
storage. Direct and final-JSON-reload evaluation each produced 11520 decisions
in 180 forwards. Every decoded label matches and maximum raw-logit replay
difference is zero. Inactive head coordinates and unused-route parameters
remain unchanged. The separate saved verifier builds no model and performs
no neural forward. No memory session or memory write was executed.

## Deciding metrics

Primary FRESH_FRAME contains 256 texts evaluated for each of five paired seeds:
1280 decisions per arm, including 320 DO and 960 NOOP cases. The primary metric
is five-class macro recall. Its exact pooled numerator is
12 × correct DO + correct NOOP, with denominator 4800; it is not raw accuracy.

| Fixed condition | Full | GRU only / required comparison | Result |
| --- | ---: | ---: | --- |
| Every seed fits TRAIN at macro ≥95% and loss decreases | 4/5 seeds qualify | GRU 5/5; both arms must qualify every seed | FAIL |
| Primary macro gain ≥2 percentage points | 2258/4800 = 47.0417% | 2505/4800 = 52.1875%; difference −5.1458 pp | FAIL |
| False proposals on NOOP do not increase | 226/960 | 171/960 | FAIL |
| Correct DO does not decrease | 127/320 | 143/320 | FAIL |
| Correct DO/NOOP contrast pairs do not decrease | 242/960 | 312/960 | FAIL |
| Primary macro nonregression on ≥4 seeds | 2/5 | At least 4/5 | FAIL |

The required primary numerator gain was +96. The observed difference is −247.
Raw primary accuracy is 861/1280 (67.2656%) versus 932/1280 (72.8125%).
All-four-correct contrast quartets are 31/320 versus 50/320.

### Paired seeds

| Seed | Full TRAIN macro | GRU TRAIN macro | Full primary numerator / 960 | GRU primary numerator / 960 | Full − GRU, pp |
| --- | ---: | ---: | ---: | ---: | ---: |
| 358001 | 100% | 100% | 392 | 451 | −6.1458 |
| 358002 | 100% | 100% | 420 | 397 | +2.3958 |
| 358003 | 100% | 100% | 361 | 515 | −16.0417 |
| 358004 | 91.6667% | 100% | 609 | 601 | +0.8333 |
| 358005 | 100% | 100% | 476 | 541 | −6.7708 |

Full seed358004 has TRAIN 880/960 macro, below the fixed 912/960 threshold.
Its raw TRAIN accuracy is 198/256 and it proposes actions on 56/192 NOOP
training cases. The other nine owners have perfect TRAIN decisions. All
recorded final fit losses are below their first recorded losses. The failed
TRAIN qualification is a scientific limitation, not an integrity failure.
The seed remains in all registered results and is not retrained or discarded.

### Direction of primary errors

| Primary mode | Full correct / rows | GRU only correct / rows |
| --- | ---: | ---: |
| DO | 127/320 | 143/320 |
| NEGATED | 189/320 | 222/320 |
| QUOTED | 265/320 | 266/320 |
| QUESTION | 280/320 | 301/320 |

English raw accuracy is 376/640 versus 444/640, with 161 versus 106 false
NOOP proposals. Japanese raw accuracy is 485/640 versus 488/640, with 65
false proposals in each arm. These descriptive subgroups do not replace
the registered pooled metric or justify selecting favorable languages.

### Secondary and exposed results

| Split | Full macro | GRU only macro | Interpretation |
| --- | ---: | ---: | --- |
| DEV | 1042/1200 = 86.8333% | 909/1200 = 75.7500% | Descriptive final-step dev; no checkpoint selection |
| FRESH_PHRASE | 3358/4800 = 69.9583% | 2979/4800 = 62.0625% | Cold operation semantics plus wording; secondary |
| FRESH_BOTH | 1807/4800 = 37.6458% | 1810/4800 = 37.7083% | Cold frames and phrases; secondary |
| REGRESSION | 971/1200 = 80.9167% | 844/1200 = 70.3333% | Previously exposed diagnostic, not fresh holdout |

Full has some secondary macro advantages, accompanied by higher false-proposal
counts in those strata. They do not rescue the primary gate.
Absolute readiness is false: full has 3026/4160 correct decisions across
REGRESSION, FRESH_FRAME, FRESH_PHRASE and FRESH_BOTH. GRU only is also not
ready for autonomous memory operation.

## Resource evidence

| Quantity | Full | GRU only |
| --- | ---: | ---: |
| Allocated parameters per owner | 9323 | 5995 |
| Logical float64 parameter bytes per owner | 74584 | 47960 |
| Adam state tensor bytes per owner | 149280 | 95956 |
| Core parameters per owner | 3328 | 0 |
| Core calls per forward | 4 | 0 |
| Total recorded training time, five fits | 1055.587922 s | 247.636700 s |
| Total recorded direct evaluation time | 4.526973 s | 1.451227 s |

Both arms receive 400 updates per seed. Across the ten fits, work is
1024000 row presentations and 58528000 nonpadding byte tokens.
Full performs 8000 training core calls, plus 360 direct and 360 replay calls;
the comparator performs none.

These are CPU float64, two-thread, instrumented fixed-order records. Full
runs before GRU only within each pair. The times are not a controlled speed
benchmark and cannot establish a general speed multiplier. Process high-water
RSS includes previous owners, initialization, verification and retained
artifacts; it is not an isolated per-arm peak. No GPU was used.

## Interpretation and non-claims

The evidence does not support retaining the extra core on grounds of improved
unseen command-frame decisions under this recipe. The smaller control is a
useful reference, but is not adopted as an autonomous memory controller.

This comparison changes parameter capacity and compute as well as core
presence. It is neither parameter-matched nor compute-matched. Its full path
uses the uncompressed HighPrecisionFixedRoutingCore through
ShortByteLanguageModel; it does not directly compare the accepted
SharedBasisFixedRoutingCore compression candidate, hierarchy, Multi-Axis,
or a new nonlinear operator.

The corpus is a designed finite set of bilingual templates. Five repetitions
use the same texts; they are not five independent language samples. Good
TRAIN performance in nine owners does not establish broader generalization.
The missed full TRAIN qualification prevents a clean transfer ranking.
Capacity, optimization, representation and data coverage are not separately
identified causes.

C357's accepted negative, earlier Gate C results, the next-generation research
directions, and C352/C353's typed-memory reference remain intact.
Gate F remains NOT PASSED. There is no production adoption, automatic
operation authority, general-language claim or retrospective threshold change.

## Review evidence and retention

Three independent remote acceptance audits cover execution proof, scientific
metrics and source/claim boundaries. The reviewed public error inventories
permit arithmetic reconstruction of all 11520 decisions and all registered
gates; raw neural computation is not repeated.

Review receipt identities are recorded in
[readiness](verification-baseline-readiness.md#c358-accepted-consumer).

Remote review reconstructs published data, receipts, logs and Git identities.
It does not independently read the user's native installed binaries, attempt
marker, raw learned states, complete loss traces or raw logits. Their native
integrity is attested by the registered locked producer and independent verifier.
No tests, training, inference or native qualification were rerun to accept this
result. The full loss-decrease predicate is reconstructed as a published,
digest-bound claim; the 400-point native loss arrays remain local.

Retain:

- runs/c358-command-core-ablation-a9e2a9183d1b4afa9ec3db0f1ddc32a9/
- runs/c358-attempts/65a72fea7afe257ddf3b48bb88da86f5f2ae6743.json
- All six canonical science artifacts, proof files, candidate, summary and envelope.
- The existing Q1 certificate, C357-R0/R1 folders and earlier accepted evidence.

## Next decision

Close C358 and leave no scientific experiment active. Do not launch a modified
C358 or automatically create C359 to seek a passing result. Keep the typed and
independently confirmed memory path.

The next concrete deliverable is the
[post-C358 design decision](research-direction-after-c358.md): a finite real-language
learning/evaluation baseline and a fixed-structure comparison contract, separating
language learning, current-core usefulness and Shared Basis compression.
The [hypothesis review](https://github.com/akakishi04/fold/blob/eefc6311bb63e6df38ca284b0535c16db33b0a0a/docs/proposals/hypothesis-review-2026-12-11.md)
is integrated into main while feature references its immutable copy.
These are design/integration work, not a registered or executable C359.
