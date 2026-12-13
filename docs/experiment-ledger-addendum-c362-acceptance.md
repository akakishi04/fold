# C362 acceptance — shared-basis byte-learning pilot

2026-12-13 Japan time. Stage **V5-F-SHARED-BASIS-BYTE-PILOT**.
Experiment **C362-v5f-shared-basis-byte-pilot**, revision **C362-R0**.

**ACCEPTED PASS, within the registered TRAIN/known-DEV pilot.** Native execution
is valid and all three prospective conditions pass. The capacity reduction
comes with a small observed increase in byte loss, not better language quality
or an established speed improvement. This fixed comparison is closed.

## Evidence identity and validity

| Identity | Value |
| --- | --- |
| Reviewed source | `46afb3d9958dbf41299978845b19293867b081ca` |
| Scientific execution | `084e25ccf46c39ec4bec99316f7d835a34e78e52` |
| Publication / sole parent | `1a3427aa60d3db633cc3fbeff96db53a76200374` / execution HEAD |
| Native console | 681901 bytes |
| Native console SHA256 | `f05537d121a7a3ae1a48c79915fcc17f10e9f08ecd7331b943c6f0085f20daeb` |
| Git LF console | 681611 bytes |
| Git LF console SHA256 | `ce154a28c12d0532a8edbfaa3ff2f3aaa9f6c20a49c203f4f8ba52069a2a2133` |
| Execution summary SHA256 | `f2ceef9d0f0cbca31c501ddcaeb49d24f19973824b441dd9932b8aebca88380e` |
| Science receipt SHA256 | `709c9b988f6e9917b9eba931325eef020a75ca1bef3c143b317a1cb69900a1bd` |
| Scientific summary SHA256 | `111549465332e0ef908d21c12b8a66941ef2ab481981372db23e6b4d3a74557a` |
| Candidate SHA256 | `d61724f85bef8a804bcf4cb73556f94e71a4468c3f8a44a71a184e9712255fcd` |

Publication adds only `docs/experiment-run-logs/c362/latest.log` and
`latest.json`. The [original preregistration](c362-shared-basis-byte-preregistration.md),
[execution registration](c362-execution-registration.md), all scientific source,
thresholds and prior evidence remain unchanged. The native log was reconstructed
with its CRLF bytes and authenticated before parsing.

All **56 current tests in four fresh modules (24/8/12/12)** pass. Registered,
started and successful ordered IDs match with zero failures, errors, skips,
expected failures and unexpected successes. All six supervised children exit0:
four test modules, one science worker and one independent saved verifier. Their
launcher/worker parent PID relations, invocation HEAD, context and qualified
runtime identities agree. Historical7010/shared80 remain reused Q1 evidence.

Two independent public-evidence audits pass. They authenticate the log and
canonical receipt/summary/proof chain, reconstruct all six child logs and the
candidate hash, independently aggregate672 article metric records across42
evaluations, and check the fixed gates/resources. Both native lease probes pass.
Verifier21635 and parent21639 held files receive complete final uncached rereads
before the final valid execution declaration.

The public audits do not reopen native raw logits, learned tensors, article
input files or all18920 Windows runtime files. They do not independently
recompute the complete context object, which is not published in full. They
authenticate its common digest and published source/input/parent/Q1 bindings.
Raw-logit numerical reconstruction was performed by the recorded native saved
verifier; remote acceptance authenticates that closed evidence and its reported
arithmetic, rather than claiming a second remote raw-logit computation.

## Deciding results

| Fixed condition | Requirement | Observed | Verdict |
| --- | --- | --- | --- |
| Learning in all six owners | INITIAL−FINAL TRAIN_PROBE byte NLL ≥0.05 | Minimum3.89708605703927 | PASS |
| Complete parameter bytes | Shared/dense ≤0.90 | 0.8916402116402117 | PASS |
| Pooled known-DEV byte NLL | Shared/dense ≤1.01 | 1.0036592472035186 | PASS |

| Seed | Dense DEV byte NLL | Shared DEV byte NLL | Shared increase |
| ---: | ---: | ---: | ---: |
| 362001 | 1.900156103647328 | 1.9080882206280632 | 0.4174455% |
| 362002 | 1.8805919962165474 | 1.8905451129929676 | 0.5292544% |
| 362003 | 1.8817239077665278 | 1.8845590588682966 | 0.1506678% |
| Pooled | **1.8874906692101343** | **1.8943974641631092** | **0.3659247%** |

The pooled denominator24576 counts the same8192 DEV bytes under three seeds;
it is not24576 independent text bytes. Both arms have identical INITIAL outputs
per seed. All six learning improvements exceed the fixed threshold. Every
seed's FINAL Shared byte loss is slightly worse than dense, within the registered
pooled1% engineering margin. This is not a statistical noninferiority claim.

Secondary DEV EOS NLL is dense6.906443252675573 and shared7.132741270455715,
an increase of3.2766%. EOS was not a deciding gate and each seed has only16
fixed-excerpt endings. Preserve this diagnostic without rewriting the byte
gate or calling quality identical. Averaging the three seeds per article,
Shared has higher byte loss on11 articles and lower loss on5.

Paired INITIAL logits have zero difference in all six comparisons. All12
saved FINAL replays have zero difference. The six Shared materialized/GEMM
comparisons have maximum absolute difference8.881784197001252e-15, below1e-10.
All24 comparisons have zero argmax flips. Initial effective routed weights
also agree exactly. Model state remains unchanged during these evaluations.

## Capacity, time and complete work

| Resource | Dense | Shared |
| --- | ---: | ---: |
| Complete parameters | 108675 | 96899 |
| Parameter tensors | 28 | 26 |
| Float64 parameter logical bytes | 869400 | 775192 |
| Adam logical bytes, including step scalars | 1738912 | 1550488 |
| Actual midpoint JSON bytes, three seeds combined | 20944180 | 18598612 |
| Mean512-update loop seconds | 52.446852700202726 | 52.630007000504214 |

Parameter capacity falls10.83598%, Adam logical capacity10.83574%, and midpoint
JSON size11.19914%. These are different measures; the JSON includes optimizer,
history and identity fields. Midpoint files are step256, not FINAL weights.

Mean update time is0.3492% longer for Shared. Paired seed ratios are1.00251,
1.01850 and0.99001. There is no established training speed gain. The six paired
GEMM/materialized evaluation-time ratios have median1.12095: GEMM is about12.1%
longer in this one-pass diagnostic. These measurements include guards and
packing/selection according to the saved scopes; they are not pure kernel or
repeat-controlled throughput benchmarks.

| Measured interval | Seconds |
| --- | ---: |
| Four current test children, combined | 136.991472 |
| Science producer through work snapshot | 357.3295953000197 |
| Science producer through receipt construction | 372.26268079999136 |
| Whole science child | 388.791963 |
| Independent saved-verifier child | 85.622257 |
| Coordinator run | 897.5340978999739 |

These are nested/different intervals and must not be summed indiscriminately.
Coordinator duration excludes reservation preflight and log publication; it is
not the user's complete wall time. Validation overhead remains material and
is recorded separately from the actual learning/measurement time.

Native science completes12 model wrappers (six trained plus six replay), six
optimizers,3072 updates/backwards/training forwards,420 evaluation forwards,
3492 total forwards and6984 core calls. Each trained owner receives512 updates;
the six midpoint reloads reuse their model and optimizer. Parent learned owners,
TEST neural evaluations and memory sessions are all0.

The42 raw logit files total714292992 bytes. The54 manifested payloads total
806511918 bytes; manifest, summary and receipt bring57 science files to
806836743 bytes, within the fixed1536 MiB cap. The Windows PeakWorkingSetSize
snapshot is1085771776 bytes (about1.0112 GiB), including all owners and producer
IO through the work snapshot. It is not per-arm RAM, GPU VRAM or the final peak
of the independent verifier. No GPU-training qualification follows.

## Interpretation and next work

The result establishes a bounded capacity/known-DEV tradeoff for this two-route,
rank8, CPU64 recipe. It does not establish Shared Basis superiority, better
speed, an isolated causal effect of sharing, unseen-language quality, production
adoption or Gate F. Independent lowrank and ordinary-GRU controls are absent.
C360's fixed-core negative, C361's frozen numerical PASS and deferred C351 remain.

Close this C362 comparison without extra seeds, rank changes, longer training
or retries. The next concrete deliverable is a prospectively registered frozen
comparison on all28 remaining project-unscored TEST articles, using these same
six FINAL states. This acceptance does not register or activate that experiment;
its design/source review and activation belong to a separate subsequent commit.

Retain `runs/c362-shared-basis-byte-pilot-28b27c44fccd4fc28ee92c11bc856714/` and
`runs/c362-attempts/084e25ccf46c39ec4bec99316f7d835a34e78e52.json`, all earlier
valid/invalid attempts and Q1. A future consumer must use FINAL rows from
`science/models.json` (25255880 bytes,
SHA256 `eb9ae2073011c41f40f5f1d95197359b0698053a67f9b26260dd9982f1e1daac`),
not the step256 checkpoints. Parent state selection is by seed/arm/stage;
seed362002's FINAL writer order is shared then dense. Authenticate exact bytes
before parsing and preserve every accepted source/input dependency.
