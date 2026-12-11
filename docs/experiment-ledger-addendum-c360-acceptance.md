# C360 accepted fixed-core causal-byte comparison

Date: 2026-12-12 Japan time.
Formal verdict: **ACCEPTED VALID NEGATIVE**. Native scientific execution is
valid; three of the four preregistered conditions pass. The joint scientific
gate fails. This closes C360 and its fixed recipe; do not rerun it.

## Registered question and deciding result

Experiment `C360-v5f-causal-byte-core-comparison`, stage
`V5-F-CAUSAL-BYTE-CORE-COMPARISON`, revision `C360-R0` asks whether the fixed
two-step FOLD core improves causal byte prediction beyond both a same-width
GRU and a slightly larger parameter-count control. The
[preregistration](c360-causal-byte-core-preregistration.md),
[data contract](c360-data-contract.md) and
[execution contract](c360-execution-registration.md) remain unchanged.

| Arm | Trainable parameters | Pooled FINAL TEST byte NLL | Reduction from TRAIN-only unigram |
| --- | ---: | ---: | ---: |
| gru64 | 58499 | 2.0888412346951966 | 36.70608164073206% |
| core64 | 91971 | 2.0210520966379852 | 38.76015836928935% |
| gru88 | 93011 | 2.0256393771194054 | 38.62115931495268% |

The TRAIN-only unigram TEST NLL is **3.3002242377198847**. NLL uses natural
logarithms per byte, with EOS excluded; lower is better. Relative gain is
`1 - core_NLL / control_NLL`. The core improves **3.2452987298052405%** over
gru64 and **0.22646086629415883%** over gru88. The latter misses the fixed
1% minimum; the threshold is not changed after observing the result.

| Preregistered joint condition | Result |
| --- | --- |
| Every owner improves TRAIN_PROBE byte NLL by at least 0.05 | PASS, all 9 |
| Every owner beats unigram; every arm improves pooled TEST by at least 5% | PASS |
| Pooled core improves both controls by at least 1% | FAIL: 3.2453% over gru64; 0.2265% over gru88 |
| Every seed's core is no worse than either control | PASS, all 3 paired seeds |

### Per-seed comparison

| Seed | gru64 FINAL TEST | core64 FINAL TEST | gru88 FINAL TEST |
| --- | ---: | ---: | ---: |
| 360001 | 2.0949455570832276 | 2.018523928273366 | 2.020886636907821 |
| 360002 | 2.0903802376561855 | 2.0177775599385694 | 2.022557775106511 |
| 360003 | 2.0811979093461757 | 2.0268548017020205 | 2.0334737193438848 |

All nine owners learn: TRAIN_PROBE reductions range from
3.620357689168872 to 3.9869057848789407 nats/byte. A failed trainability
condition does not explain this result. The core's small advantage over the
wide control is consistent in sign across these three seeds, but the
registered engineering margin is not reached. No significance test or
population-level effect estimate was preregistered.

Each arm's pooled denominator is 24576 byte decisions: three seed repeats
of the same 8192 bytes from 16 bounded English article prefixes. These are
not 24576 independent held-out bytes or three independent datasets. C360
uses TEST article hash ranks 16:32 and excludes C359's observed ranks 0:16.
The different TEST blocks prevent treating the absolute C359/C360 NLL
difference as a regression or an improvement.

## Quality and resource interpretation

The core has 1040 fewer parameters than gru88. Near parameter counts and
equal training updates do not equalize computation, optimizer geometry or
elapsed time. All arms use CPU float64, two threads, the same paired sampled
windows and 512 Adam updates per seed. Fit order rotates across seeds.

| Arm | Mean update time per 512-step fit | Parameter bytes | Adam state bytes |
| --- | ---: | ---: | ---: |
| gru64 | 32.478485 seconds | 467992 | 936020 |
| core64 | 46.549628 seconds | 735768 | 1471624 |
| gru88 | 36.195437 seconds | 744088 | 1488212 |

Mean core update time is 28.6063% longer than gru88 and
43.3245% longer than gru64 under this measured scope.

These update timings include training and finite checks and exclude model
construction, checkpoint I/O and evaluation. They are observations from
this native run, not isolated hardware benchmarks or GPU speed estimates.
The small quality gain over gru88 does not establish an efficiency benefit.
Parameter and optimizer bytes are logical tensor storage, not total RAM.

All process-memory readings equal **1084960768 bytes**, the process-lifetime
high-water RSS including preceding work. They cannot identify an arm's
isolated peak. The final science memory sample precedes saved-only validation
and is not a measurement of the entire child's final peak. No GPU execution
or VRAM measurement occurred.

TEST EOS loss worsens from INITIAL to FINAL for eight of nine owners,
including all three core owners. The one exception is gru88 seed 360002.
EOS denotes the end of a fixed excerpt, not a natural article ending. It is
nondeciding in this byte-only gate and supplies no learned-stopping claim.

The result supports preserving the simple and capacity-control GRUs as
comparison references. It does not support adopting this fixed core recipe
as the default language path. Shared Basis, self-forming structure,
hierarchy, compression and alternative credit assignment were not tested.
Gate F remains NOT PASSED; memory-update authority and production adoption
remain unchanged.

## Native execution and complete local evidence

All **156/156 current checks** pass in five fresh modules
(44/29/20/28/35). Planned, started and successful test IDs match exactly;
failure, error, skip, expected-failure and unexpected-success counts are
zero. All seven supervised children exit zero: five test processes, science
and the independent saved verifier. Historical Q1 7010/shared 80 checks are
reused evidence and were not rerun for this acceptance.

The measured scope is 27 model constructions, 9 optimizers, 4608 optimizer
updates/backwards/training forwards, 5418 total neural forwards and 3612
actual core calls. Initial and final evaluation contain 443232 target
decisions; final replay contains 221616. Training contains 36864 windows,
4441344 byte targets, 2166 EOS targets and 275082 padded positions.

All 27 FINAL split replays have identical labels and raw-logit hashes,
zero maximum drift and unchanged saved state. The independent saved
verifier constructs no model and runs zero neural forwards/core calls.
All nine step-256 checkpoint reloads preserve the same owner, optimizer,
RNG and next sampled batch. The complete 69 scientific output files total
**996018963 bytes**, including 54 raw-logit files totaling **918376704 bytes**,
within the registered 1536 MiB science bound.

Recorded parent phase durations are 203.618519 seconds for baseline/source/
runtime/data, 103.152323 for current contracts and 437.349661 for science.
The science receipt records 420.433126 seconds; the independent verifier
records 75.334325 seconds. These timers have different scopes and do not
constitute one full launcher wall-clock measurement.

## Immutable execution identities

| Identity | Value |
| --- | --- |
| Reviewed source HEAD | `60687c73124954fc52642736ddef195ff8db39f5` |
| Execution HEAD | `5b8c7dc9f8aa53e3dabfd86b0c2e53d53e892e1a` |
| Log publication | `93d333981392096de44eab7ae79cdcc75dcf5535` |
| Registration SHA256 | `235be4b76b1c86fcf8de2333b46490ba5722ca644a26a4b5271a6ff9a623bfc7` |
| Specification SHA256 | `97583f0af3334caacb2047c5a8e87655c79f1d7c0a6a189252b349442cd9982d` |
| Prepared manifest SHA256 | `715268f2866d3e05183b160efb351e0edfcc375accdca2f02e249ed1d4770f21` |
| Ordered 156 test IDs SHA256 | `a1ce965d7ff095780903af01cc0d1e44eda423bd1f90b5494f5c41da1de97975` |
| Execution summary SHA256 | `79e11e11ad8b80f5cf80bb448e1134869f77866ab8a93f9ae01c0f04c292b863` |
| Evidence envelope SHA256 | `72a054b89c82d83a6c381631f006c6b170c23b311a45b1751d7ce0f1530768ec` |
| Candidate SHA256 | `4243276bc69708d8c19fa3d4c74ec8de24a0df5ea6b7b543e3a9cb71e3baede3` |
| Context SHA256 | `7a69f5b792284773c37c3834c10cc0098d3cb8b187f0d4bb8e5cdbd88f83d0e4` |
| Full science receipt SHA256 | `71f82d5cedab4f915c83b100d4ea1fdc3d7164f65e2103aaa253e14f096a9d63` |
| Native CRLF console SHA256 | `d43713e30a79419004ad920a091838b84e7f2c1babe712cd14605a007642673f` |

The publication is a direct child of the scientific execution commit and
changes only `docs/experiment-run-logs/c360/latest.log` and `latest.json`.
The Git LF log is 514549 bytes; uniform CRLF reconstruction is 514834 bytes
and matches publication metadata exactly. Reviewed source to execution
changes only README, handoff and readiness controls.

## Independent acceptance and limits

Three independent acceptance audits pass with no blocking findings:

| Audit | Receipt bytes | SHA256 |
| --- | ---: | --- |
| Public execution proof, 68 checks | 9375 | `bb4fa6c5754d17918c3d860139b60bc0552cdbab034df137f5304bfb691193ce` |
| Scientific arithmetic, 29 grouped checks | 13343 | `57959356218cd750ebae86ac91e9efe356fac7bf46d5792c5eb3fb8c58357a61` |
| Source and claim boundary, 22 checks | 30207 | `25998fa529af3b13eb7deddf8373caed6eafe974be0fa00b84d12dffd2e0ea47` |

The arithmetic audit reconstructs 57 public metric blocks and 912 document
records, with maximum aggregate NLL-sum difference 7.275957614183426e-12.
It independently reproduces all four gates, the SHA-based training sampler,
all 22 work fields, 27 replay descriptors and all science output byte totals.
The public unigram aggregates were checked; its counts were not independently
recomputed from the unavailable native corpus during this acceptance.

The proof audit reconstructs the exact summary, envelope, candidate,
3394831-byte complete context, 228846-byte full science receipt including its
`seconds` field, independent receipt, five test receipts and all seven
process-local child logs. The full science receipt is emitted exactly once
after child exit. Actual loader enumeration matches all 156 ordered test IDs;
it does not rerun the tests. This C360 publication contains the full science
receipt, unlike the partial public receipt boundary of C359.

Both native lease probes pass. Independent final uncached rereads cover
21598 files / 4768112020 bytes; parent closure covers
21600 files / 4768116009 bytes. The two-file, 3989-byte difference equals
the independent receipt and log. Final parent closure precedes the valid
summary/envelope and terminal valid status. Source reconstruction reproduces
all three native aggregate hashes, preserving Q1 descriptors and the
historical LF baseline metadata exception.

Execution source closure contains 2590 paths: 2239 frozen, 348 controls and
three original consumers. All 2227 accepted C359 noncontrol blobs remain
unchanged. There are 125 additions and 128 explicit pins; conservative
static/lazy traversal covers 38 protected local Python modules with no
unprotected deciding dependency. Q1 runtime metadata has 18920 logical
entries / 18919 unique paths and the qualified runtime identity remains
`15505b4d87633de82fafdb0889f50bed498031308e74a3fbbdd8f5e007af9122`.


Native learned states, checkpoint tensors, loss traces, raw logits, runtime
binaries, actual Win32 leases and the attempt marker were not remotely
reopened. Acceptance combines the registered native closed proof with
independent checks of the public evidence. No remote neural replay, new
runtime qualification, scientific fit or current-test rerun is claimed by
acceptance.

Retain the entire native folder
`runs/c360-causal-byte-core-comparison-82cbf729ed194a38b4ae467d5e647aec/`
and marker
`runs/c360-attempts/5b8c7dc9f8aa53e3dabfd86b0c2e53d53e892e1a.json`,
all local raw evidence, Q1 and earlier accepted/invalid attempts.

## Decision

Close the fixed two-step core comparison as a valid negative. Preserve the
observed 0.2265% gain and its additional update cost together; do not add
seeds, updates or widths to seek a passing C360 result. This acceptance
activates no experiment. Subsequent integration and design decisions are
recorded separately from this immutable result.
