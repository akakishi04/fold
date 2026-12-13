# C363 acceptance — frozen Shared Basis article evaluation

2026-12-13 Japan time. Stage **V5-F-FROZEN-SHARED-BASIS-TEST**.
Experiment **C363-v5f-frozen-shared-basis-unscored-test**, revision **C363-R0**.

**ACCEPTED PASS within the registered pooled byte-loss margin.** Native
execution is valid. With the same six C362 FINAL states, Shared's pooled byte
loss is 0.795213% higher than dense on the 28 previously unscored TEST articles,
within the fixed 1% margin. The third seed is individually 1.049871% worse;
the prospective condition is pooled, not an all-seed condition. Close this
fixed comparison and the C362–C363 compression series without changing that gate.

## Evidence identity and validity

| Identity | Value |
| --- | --- |
| Reviewed source | `08073228a4016c37cae93967a2bba1a632718945` |
| Reviewed source tree | `f73c8408e379ead10c9c1989dd157ca96ae8eede` |
| Scientific execution | `4ed42fe142c8d253b6d89722235f7039643afa76` |
| Publication / sole parent | `34ceefc296f53eb0eda1eeb58f4ebd024303564f` / execution HEAD |
| Native console | 406299 bytes |
| Native console SHA256 | `bc667dbe5b1436e0a7a81d6782358cd130ced5a27f8baa58d5ebe9eaa0fd36eb` |
| Git LF console | 406110 bytes |
| Git LF console SHA256 | `62ac6e0eded2b315ce0115e7d34ad8f4719d8ab287f027013bcf7ef12e190dcc` |
| Execution summary SHA256 | `e873798836268371d1b31f19e18842a09a3ea05d730244553acb391a92e3b3b4` |
| Science receipt SHA256 | `90c0a90cc6add1c3c6ed10441675bd53288392684bb6e6d88c1ebb0f1f45a2e9` |
| Scientific summary SHA256 | `b16a6e704472fc30528b741cbb66350fcbfaf011a3660472c9b09bb537c327e2` |
| Candidate SHA256 | `7f6dcf7ba9b2d721b2098b97f9a996056d89456875e9b2e87bfe89001cd461fb` |
| Context SHA256 | `c132f743ce818168ae1010f3a349264d077d8581bdfc9c5ccc3e02a444938a42` |
| Parent binding | `10845b650c147abd15bf47d2f0d9e4e1facfe2d65bac0c6f470cf6c642937fe4` |
| Dataset binding | `0a0b3fdaaff43c203df5f1f81e9af7272366096d464c0522e413e56624b81311` |

Publication adds only `docs/experiment-run-logs/c363/latest.log` and
`latest.json`. The [preregistration](c363-frozen-shared-basis-test-preregistration.md),
[execution registration](c363-execution-registration.md), all accepted source,
input pins and thresholds remain unchanged. The native CRLF console was
reconstructed and authenticated before interpreting its records.

All **54 current native tests in four fresh modules (14/10/14/16)** pass.
Planned, started and successful ordered IDs agree exactly; failures, errors,
skips, expected failures and unexpected successes are zero. All six supervised
children exit zero: four test modules, the scientific worker and an independent
saved-only verifier. Worker/proof PID relations, invocation HEAD, context and
qualified runtime identity agree. Both native lock probes pass. Final uncached
rereads cover verifier21616 and parent21620 files before the valid summary.
Q1's frozen2114 and original consumer3 source blobs, all190 cumulative additions
and193 consumer pins are retained. Historical7010/shared80 are reused evidence.

Two independent public-evidence audits pass. They reconstruct all six child
logs and proof digests, candidate and verifier-log hashes, and all eight science
JSON files from published records. All descriptor sizes and hashes agree.
Independent aggregation of336 article-stage records reproduces the seed,
pooled, gate and resource results; maximum sum-rounding discrepancy is
2.84e-14. The saved-verifier proof is
`32d5b683fede9c43791bc45ec01494c7c2fce608ca6021d77690ebaf7eb41285`;
its log SHA256 is
`1a45a956f579ec3e6d925cc6d12587a5702cb871487cd25303383890ff8ae4c0`.

The remote audits do not reopen native learned tensors, raw logits or the
Windows runtime file bytes covered by18920 descriptors. The complete context object is not published;
its common digest and published bindings are authenticated, not independently
reconstructed in full. Numerical reconstruction from raw logits belongs to the
recorded native saved verifier. Acceptance authenticates that closed proof and
independently verifies reported arithmetic; it is not a second remote neural run.

## Deciding result

The only scientific condition is pooled PRIMARY Shared byte NLL ≤1.01 × dense.

| Seed | Dense TEST byte NLL | Shared TEST byte NLL | Shared increase |
| ---: | ---: | ---: | ---: |
| 362001 | 1.9575785831123338 | 1.9694964035132838 | 0.6088042% |
| 362002 | 1.9343236225374052 | 1.9484438266214947 | 0.7299815% |
| 362003 | 1.9284266411093607 | 1.9486726264660763 | 1.0498707% |
| Pooled | **1.9401096155863666** | **1.9555376188669515** | **0.7952130%** |

Observed ratio **1.0079521296923843** passes the fixed maximum1.01. Remaining
margin is0.204787 percentage points. Seed362003 exceeds1% individually; that
does not fail the registered pooled condition, and must not be reported as
an all-seed1% success. All three seeds have higher Shared byte loss.

Each owner sees14336 byte targets plus28 EOS: the same28 article prefixes,
each512 UTF-8 bytes. The pooled denominator43008 is14336 ×3 seeds, not43008
independent text bytes. Dense pooled byte-loss sum is83440.23434713845;
Shared is84103.76191222985. Bits per byte are2.7989865211874445 and
2.821244425011163 respectively.

The increase is widespread rather than confined to one article. Shared has
higher byte loss on20/28,22/28 and26/28 articles across the three seeds, or68/84
paired article-seed comparisons. Averaging the seeds for each article gives
26/28 higher-loss articles, with10/28 more than1% higher. These are descriptive
analyses, not additional gates or independent significance tests.

Secondary EOS NLL is dense7.052929666605469 and shared7.203721988455297,
an increase of2.13801%. Each seed has only28 fixed-excerpt endings. EOS was
ungated and describes the artificial end of each excerpt, not natural article
termination. Preserve it without changing the deciding byte criterion.

All six PRIMARY/fresh-REPLAY comparisons have maximum difference0 and zero
argmax flips. Their raw-logit hashes and metrics match. All12 restores and
post-evaluation state hashes equal the exact accepted parent FINAL state.
Replay tolerance1e-12 is an execution-validity condition, not another science gate.

## Capacity, work and measured cost

The complete parameter reduction is inherited from accepted C362:
108675 dense →96899 Shared, or **10.83598% fewer parameters**. Float64 logical
parameter bytes are869400 and775192; parameter tensors28 and26. C363 does
not retrain, change rank or remeasure a new architecture. Its contribution is
the frozen-parent result on a separate, previously unscored article block.

| Work / artifact | Observed |
| --- | ---: |
| Fresh owners / exact FINAL restores | 12 /12 |
| Unique accepted parent models | 6 |
| Evaluation forwards / core calls | 216 /432 |
| Optimizers / backwards / updates / training forwards | 0 /0 /0 /0 |
| GEMM comparisons / GPU jobs / memory sessions | 0 /0 /0 |
| Raw logits,12 files | 357146496 bytes |
| Payloads,17 files | 357176769 bytes |
| Complete science,20 files | 357355888 bytes |

Each full owner evaluation has140 windows and18 batches. All source/parent
restoration and evaluation are CPU float64 materialized, with batch8/window128,
two routes, rank8 and two internal steps. The original default dtype isfloat32,
intra-op threads2 and deterministic execution. The native saved verifier uses
zero model constructions, neural forwards, backwards and optimizer updates.

| Measured interval | Seconds |
| --- | ---: |
| All12 owner constructions | 0.14549610007088631 |
| All12 FINAL restores and identity checks | 4.155613699811511 |
| Producer through work snapshot | 24.99962359998608 |
| Producer through receipt construction | 36.409831499971915 |
| Whole science child | 57.301128 |
| Independent saved-verifier child | 107.044408 |
| Four current-test children, combined | 90.898813 |
| Coordinator run | 492.2711707999697 |

These intervals are nested or have different scopes; do not add them all.
Coordinator time is about8.20 minutes and excludes reservation preflight/log
publication. The small single-pass guarded measurements establish no speed
advantage. The Windows process-lifetime high-water RSS through the producer
work snapshot is1096605696 bytes (1.021294 GiB), including owners and IO.
It is not per-arm RAM, GPU VRAM or the final peak of the independent verifier.

## Interpretation, closure and next concrete work

C362 and C363 support a narrow capacity/quality exchange: roughly10.84% less
parameter capacity with observed pooled byte loss increases0.366% on known DEV
and0.795% on this TEST block. They do not show improved language quality, speed,
an isolated causal benefit of basis sharing, statistical noninferiority or
production readiness. Independent lowrank controls are absent. C360's fixed-core
negative and C361's numerical compatibility result remain unchanged; Gate F is
NOT PASSED and C351 remains DEFERRED UNEXECUTED / NOT JUDGED.

The original TEST population is exhausted: C359 scored ranks[0:16), C360 scored
[16:32), C361 reused that block, C362 scored no TEST, and C363 scored[32:60).
None of these60 articles is now an unseen frontier for selecting later models.
No extra seed, changed rank, longer training or retry is requested here.

The next deliverable is actual **opt-in typed FINAL loading and a reusable,
bounded document-scoring API** around the unchanged C362 model. Explicit
seed/arm choice must retain both dense and Shared, authenticate FINAL provenance,
reuse one restored owner across calls, preserve inference-only state and expose
byte/EOS metrics and work counts. Author checks use invented inputs/states;
published-source independent review precedes readiness. This is reference
software integration, not standard Shared adoption, a new scientific PASS or
a software-only native handoff. This acceptance commit registers no C364.

Retain the entire native folder
`runs/c363-frozen-shared-basis-test-51b02a5b1ddb457890704dc7cae25002/`
and `runs/c363-attempts/4ed42fe142c8d253b6d89722235f7039643afa76.json`.
Retain C362's models/receipt, all earlier valid/invalid attempts, Q1 and the
permanent C272 seal. Actual native weights and raw artifacts remain local.
