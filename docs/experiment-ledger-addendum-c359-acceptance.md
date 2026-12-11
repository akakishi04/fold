# C359 accepted causal-byte learning baseline

Date: 2026-12-11 Japan time.
Formal verdict: **ACCEPTED PASS**. Native scientific execution is valid and all
three preregistered conditions pass. This closes C359; do not rerun it.

## Registered question and result

Experiment `C359-v5f-causal-byte-baseline`, stage
`V5-F-CAUSAL-BYTE-BASELINE`, revision `C359-R0` tests whether a small causal
GRU learns held-out English byte prediction beyond a TRAIN-only unigram.
The [preregistration](c359-causal-byte-baseline-preregistration.md),
[data contract](c359-data-contract.md) and
[execution contract](c359-execution-registration.md) remain unchanged.

| Seed | INITIAL TRAIN_PROBE NLL | FINAL TRAIN_PROBE NLL | Gain | FINAL DEV NLL | FINAL TEST NLL |
| --- | ---: | ---: | ---: | ---: | ---: |
| 359001 | 5.7604544109485385 | 1.969052327262781 | 3.7914020836857576 | 1.9844297998092832 | 1.9773061358175694 |
| 359002 | 5.6647225884139045 | 1.95145777232838 | 3.7132648160855246 | 1.9760502652701386 | 1.977019640784384 |
| 359003 | 5.628661981858376 | 1.9414789847216987 | 3.687182997136677 | 1.9728465417604208 | 1.969930398664189 |

NLL is natural-log loss per byte; lower is better. EOS is excluded from the
primary byte metric. Pooled FINAL TEST NLL is **1.9747520584220475**,
or **2.848965001670760 bits/byte**, against the TRAIN-only unigram
**3.2398006669236894** (4.674044355639563 bits/byte): a **39.047112417038066%**
relative reduction. The registered 5% cutoff is 3.0778106335775046.
All seeds improve TRAIN_PROBE by at least 0.05 nats; pooled TEST beats the
unigram by at least 5%; every seed beats the unigram. All three gates pass.

The pooled TEST denominator is 24576 byte decisions over three repeats of
8192 unique bytes from 16 selected articles. It is not 24576 independent
held-out bytes or three independent datasets. No significance test was
registered. The data comprise bounded English article prefixes, not broad
language competence. The exact corpus and selection remain in the contract.

## EOS diagnostic and claim boundary

TEST EOS NLL becomes worse from INITIAL to FINAL for all seeds:
5.355894461929 to 6.381073333952; 6.207012520569 to 6.490271180445;
5.912390250667 to 6.444732225952. All remain below the unigram EOS NLL
7.618312044918. EOS marks the end of a fixed excerpt, not a natural article
ending. This diagnostic does not overturn the byte-only registered gates,
but does not establish learned stopping or coherent complete generation.

C359 establishes a trainable language-loss control. It evaluates no FOLD
core, Shared Basis, hierarchy, dynamic routing, compression or alternative
credit assignment. Gate F remains NOT PASSED. There is no production
adoption or automatic memory-update authorization. Typed, independently
confirmed memory operations remain the reference.

## Native execution and resources

All **115/115 current checks** pass in five modules (34/19/16/19/27), with
planned, started and successful IDs identical and no bad counters. All seven
supervised children exit zero. Q1 historical 7010 and shared 80 checks are
reused qualification evidence; they were not rerun for acceptance.

Three newly fitted 58499-parameter owners use three Adam optimizers and
512 updates per seed. Nine model constructions and 1806 neural forwards
include 1536 training forwards/backwards/updates, 90 INITIAL, 90 FINAL and
90 saved-state replay forwards. Initial plus final evaluations contain
147744 target decisions; replay contains 73872. The independent saved verifier
constructs no model and performs no neural forward.

The fixed sampler uses 12288 windows, 1483008 byte targets, 702 EOS targets
and 89154 padded positions. All nine final split replays have identical
labels, identical raw-logit hashes, zero maximum drift and unchanged state.
Each owner stores 467992 logical parameter bytes and 936020 logical Adam
state bytes. Eighteen raw-logit files total 306125568 bytes; all scientific
outputs total 324856274 bytes, within the registered 512 MiB bound.

Training-update timings are 41.6495396, 37.7278750 and 35.8883220 seconds.
Native source/runtime/data preflight is 251.612817 seconds, current contracts
202.829101 seconds, and science 197.027415 seconds. The final parent
hash-progress completion is 768.816 seconds after that timer began, not a
measurement of the entire launcher/data-preparation interval. The independent
child is approximately 108.351 seconds. Process-lifetime peak RSS is
1086451712 bytes; it is cumulative and must not be reported as isolated model
RAM. Parameter/state sizes are logical sizes, not total process memory.

## Immutable execution identities

| Identity | Value |
| --- | --- |
| Reviewed source HEAD | `9460e74c85dd53bc699f593cd509b3fda883650f` |
| Execution HEAD | `cd75b6d27847f46c8f6abf08916a13caedcd9bc1` |
| Log publication | `7507e869fa50b6942ebc41077b882b8d6337ff69` |
| Registration SHA256 | `cfcaede49d803d1f0d024368f9e00e62a5700032f40a2c77a2e313e66573b39b` |
| Specification SHA256 | `4fe04d5a70c893d40f5a916c2391b00773b4f889af4d56540ba6dc416aa2afb7` |
| Prepared manifest SHA256 | `18bd139d355dffcdb056805b3b7933e34d678df00f073d270562719e5ff230b3` |
| Ordered 115 test IDs SHA256 | `c37edea9b31952747a913f3ce41f87e56cc358a2afd68ae92e81a90ca3a11467` |
| Execution summary SHA256 | `2652a134af61c0da407fa0b5b77d6e61539a956884646ec43aef057f3462496c` |
| Evidence envelope SHA256 | `c28ec00a8037c7fcf9562610da4a0af191c55792b5287e77d5afa112ddc3fa83` |
| Candidate SHA256 | `28954849ff6719ee3f908e0d982e522c078cf0e47f272190edc3f3bb0201d438` |
| Context SHA256 | `5151e5f9856c25e584fc11cd6bd8a3304c8a2927f12859bcb4ae5e20b799d0af` |
| Science validation summary SHA256 | `0a1beca0cabbc8605ab4ae8e2ce766840337d7d382a4cef248069dd024036560` |
| Native CRLF console SHA256 | `aaf73a5d3a2e9a1b3bccec867587cd39b938ddd5b48f3dc44abcb3d6fc7ee482` |

The publication changes only `docs/experiment-run-logs/c359/latest.log` and
`latest.json`. Its LF log is 128058 bytes; uniform CRLF reconstruction is
128251 bytes and matches publication metadata exactly.

## Independent acceptance and limits

Three nonauthor acceptance reviews pass with no blocking findings:

| Audit | Receipt bytes | SHA256 |
| --- | ---: | --- |
| Public execution proof, 55 checks | 21754 | `58978c2cd25d5a351c3cf4d7fd80a825e4e2a9e56606aeb583f1b0855ac2bc9c` |
| Scientific arithmetic, 2073 checks | 286982 | `5b3328d839ba828686a5845026acbdb300d2bffc21e3b8d2bb96807e1bba0c24` |
| Remote source and claim boundary | 30285 | `a37a670cc3adbd708da3517df8deedf404de32e32c22166f717a93755d4a8fcd` |

Public per-document records reconstruct 336 rows in 21 metric groups; maximum
arithmetic difference is 7.275957614183426e-12. The unigram is independently
recomputed from the exact-hash author corpus cache. That cache is not the
native user's cache. These are arithmetic checks, not neural reruns.

The audits reconstruct exact canonical summary, envelope, candidate, full
3387988-byte context, independent receipt, science plan, artifact manifest,
validation summary, five test receipts and all seven child logs. Actual
loader enumeration matches all 115 ordered IDs. The science receipt's full
payload cannot be reconstructed because its monotonic `seconds` is not
public; its SHA256
`9cc911b9fca26723e837b7a40833c2fff9e2083217f2f447f38b539f7e1a4216`
is bound by the candidate and registered native closed proof. Its 81852-byte
size is inferred from complete accounting, not remotely reopened.

Runtime inventory has 18920 entries and 18919 unique paths. Source closure
contains 2571 paths: 2222 frozen, 346 controls and three original consumers;
108 additions and 111 explicit pins protect direct/lazy dependencies. All
2210 accepted C358 noncontrol blobs remain identical. The Q1 CRLF projection
matches 2102 certificate entries, with the remaining 12 matching LF bytes.
Both native lock probes pass. Independent final uncached rereads cover
21537/21537 paths; parent rereads cover 21539/21539. The two-file, 4272-byte
difference equals the independent receipt (574) and log (3698).

The native learned states, checkpoints, loss traces, raw logits, runtime
binaries, actual Win32 leases and attempt marker were not remotely reopened.
Acceptance relies on the registered native closed proof plus independently
checked public evidence. No remote raw neural replay, new qualification,
scientific fit or test rerun is claimed by acceptance.

Retain native folder
`runs/c359-causal-byte-baseline-7818e278c6de4562951b4c2e734fe03d/`
and marker
`runs/c359-attempts/cd75b6d27847f46c8f6abf08916a13caedcd9bc1.json`,
all local raw evidence, Q1 and earlier accepted/invalid evidence.

## Decision

Close this accepted baseline. The next research decision is recorded separately
in [research-direction-after-c359.md](research-direction-after-c359.md):
prepare one fixed-core comparison with a capacity control and fresh held-out
articles. The acceptance itself does not register or activate C360.
