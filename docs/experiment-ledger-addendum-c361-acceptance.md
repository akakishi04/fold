# C361 acceptance — frozen precision and runtime fidelity

2026-12-12 Japan time. Stage **V5-F-FROZEN-PRECISION-RUNTIME**.
Execution revision **C361-R2**; unchanged scientific specification **C361-R0**.

## Formal verdict

**C361 ACCEPTED PASS (FROZEN NUMERICAL COMPATIBILITY).** Native execution is
valid. All 81 registered comparisons pass for the nine saved C360 FINAL owners
and the same exposed TEST bytes. This closes the registered precision/runtime
comparison. R0 and R1 remain historical **INVALID ATTEMPTS / NOT JUDGED**.

This result supports bounded use of the measured inference paths as experimental
references. It does not accept a new language capability, GPU training,
Shared Basis compression, a new architecture, production adoption or Gate F.
C360 remains ACCEPTED VALID NEGATIVE; its fixed-core comparison remains closed.

## Evidence identities

| Item | Identity |
| --- | --- |
| Reviewed source | `f2cdc5caf836b65aba784d7fcd9ad93da1af82ba` |
| Scientific execution | `10e520f75809e8247fe29eeaf43a483dfae1fbff` |
| Execution source tree | `43ba1e4097f6e328a652d8e0d6bd3bdb7b759d92` |
| Log publication | `5dc408b1a61682cb31d4c6577502dc4d4b54e6ba` |
| Native console bytes / SHA256 | 615476 / `7a4526f9c2d022df3356d4ae9783043b8cd17d3cb06c20f92560d97eb6d08f08` |
| Execution summary SHA256 | `b7d97f8c2c68af14ae995350752c6bef481dc737908d1c70e4144523fb4dd0b3` |
| Context SHA256 | `7aa70ecafd2b6424766db2c4918bd0e77e6bba31f607aaaa24e40f31b092f1e7` |
| Reconstructed candidate SHA256 | `a3794cbf5c8da62622a75c550ef957fd31d2aad68eb3e21d22c78f5fa4e5947a` |
| Independent verifier proof SHA256 | `158334c7e67f1fa332861c23f0c6b9a7e4ae2a5dc3efc4431b65d0c24c60b457` |
| Verifier console SHA256 | `786cb95d18ce22cc881abe9f26db61c401342f6a6c3dc9e9f9f5fcfe5dfe00bd` |
| R2 registration SHA256 | `1bd5a9452660a7be2eef4c25bfd8dda0b7532d0a9176c064ab8671993092d921` |
| Scientific specification SHA256 | `450412ee1dd7b8cc43ca55581c027cde6b238c121fbe3a0cbab3b871306cd070` |

Sources: immutable [console](https://github.com/akakishi04/fold/blob/5dc408b1a61682cb31d4c6577502dc4d4b54e6ba/docs/experiment-run-logs/c361/latest.log),
[metadata](https://github.com/akakishi04/fold/blob/5dc408b1a61682cb31d4c6577502dc4d4b54e6ba/docs/experiment-run-logs/c361/latest.json),
[scientific preregistration](c361-frozen-precision-runtime-preregistration.md),
[R2 execution registration](c361-r2-execution-registration.json) and
[R2 recovery](experiment-ledger-addendum-c361-r2-execution-recovery.md).

## Valid execution and independent acceptance

Two independent acceptance audits passed: public execution/protection closure,
and numerical/resource reconstruction from the published records. Root also
recomputed native log normalization/hash, canonical summary hash and the main
metric aggregates. No scientific test or fit was repeated for acceptance.

| Independent audit record | Bytes | SHA256 |
| --- | ---: | --- |
| Execution and protection closure | 21330 | `9b79a3b61adc4e3a09aa83e8c50a5d39ec8aa3c71795e791f744581d5ca8ac57` |
| Numerical and resource audit | 103257 | `2231b9ae53996c50e42353433bbd01e47dfcad0334961e63419a76c685ae71c5` |

All **113 native current tests** pass in 11 fresh modules, counts
**5/4/8/14/22/9/11/6/13/10/11**. Exact registered, started and successful IDs
match; failures, errors, skips, expected failures and unexpected successes are
all zero.
The 7010 historical / 80 shared Q1 tests remain reused evidence, not new GPU
executions. All **49 supervised child processes** exit zero: 11 test modules,
one GPU prerequisite, 36 jobs and one independent saved verifier. All canonical
worker digests and native redirected-child PID relations reconcile.

The public log permits reconstruction of all 49 child logs after removing the
63 inserted parent heartbeats. The complete candidate, including the 108 output
descriptors and worker-log digests, reproduces its registered SHA256. The saved
verifier's console and proof also reproduce their final summary hashes.
Its numerical summary equals the parent's numerical result exactly.

Native lock probes pass in parent, GPU prerequisite and independent verifier.
The prerequisite separates nondeciding discovery (9 forwards / 6 core calls /
9 model constructions) from protected qualification (21 / 14 / 9). Its 140
loaded images are sealed; all jobs report the same observed image inventory.
Final uncached rereads cover GPU **140**, verifier **21833**, and parent
**21838** files before their corresponding success records. The parent holds
comparison-details output before closing its final reread boundary.

The reviewed source bridge changes only mutable handoff before execution;
publication then changes only C361 latest.log/latest.json. Source closure has
2624 paths: 2269 frozen, 352 controls and three original consumers, with
155 additions / 158 explicit pins. Q1 and accepted ancestors remain immutable.
Both failed native attempt lineages are preserved and bound to their prior
publications, native context/log hashes and canonical marker identities.

## Numerical results

Each comparison covers 8208 target positions and 259 logits per position.
All absolute and mixed-tolerance violation counts are zero, and **all argmax
flip counts are zero**. Cross-precision argmax agreement is an observation,
not an extra gate invented after the run.

| Comparison | Count | Maximum absolute logit difference | Maximum absolute byte NLL difference | Maximum absolute EOS NLL difference | Argmax flips |
| --- | ---: | ---: | ---: | ---: | ---: |
| Accepted parent → original CPU64 | 9 | 0 | 0 | 0 | 0 |
| Original CPU64 → adapter CPU64 | 9 | 0 | 0 | 0 | 0 |
| Adapter CPU64 → CPU32 | 9 | 7.06987063737e-06 | 1.29334098986e-08 | 4.55448375902e-07 | 0 |
| Adapter CPU64 → GPU32 | 9 | 8.46819796312e-05 | 1.24674735869e-07 | 3.65857360052e-06 | 0 |
| CPU32 → GPU32 | 9 | 8.47578048706e-05 | 1.30130898057e-07 | 3.72797322257e-06 | 0 |
| Same-backend replay | 36 | 0 | 0 | 0 | 0 |

The fixed float32 gate requires maximum absolute logit difference <= 1e-3,
every element within 1e-4 + 1e-4 * absolute reference, byte NLL difference <=
1e-4 and EOS NLL difference <= 1e-3. Float64 comparisons retain 1e-12 bounds.
The largest observed logit difference is 8.475780487060547e-5; maximum byte/EOS
NLL differences are 1.3013089805724576e-7 and 3.727973222567016e-6.

Every same-backend replay has zero drift and equal raw-output SHA256. All 36
CPU64 cold/replay files (18 jobs) match their corresponding nine accepted C360
FINAL TEST output hashes. For each owner, CPU32 and GPU32 independently perform
one CPU cast per fresh job and produce identical cast-state fingerprints.
All state fingerprints remain unchanged across inference. The all-empty flip
and large-margin detail record can also be reconstructed from public metrics;
its canonical hash matches the saved detail descriptor.

## Timing and resource interpretation

The measured hardware is NVIDIA GeForce RTX 4070 Ti SUPER; runtime is
Windows 11 / Python 3.13.15 / Torch 2.10.0+cu130 / CUDA 13.0 / cuDNN 91200.
CPU intra-op threads are fixed at two. IEEE precision, deterministic algorithms,
no autocast and the registered cuBLAS workspace are preserved.

A timed pass evaluates the same 16 documents, 8192 byte targets plus 16 EOS,
80 windows of length at most 128 and ten batches of eight. The following
milliseconds are **the median of the three seed-level warm medians**; each
job median comes from five synchronized measured passes after two warmups.
Finite/runtime guards and valid-target selection are included. This is not
bare kernel latency or an online first-token measurement.

| Arm | Original CPU64 ms | Adapter CPU64 ms | CPU32 ms | GPU32 ms |
| --- | ---: | ---: | ---: | ---: |
| gru64 | 152.303 | 172.967 | 118.963 | 29.073 |
| core64 | 232.888 | 299.763 | 213.097 | 52.114 |
| gru88 | 185.667 | 193.901 | 162.197 | 36.997 |

Paired ratios compare the CPU32 and GPU32 warm medians of the **same seed and
arm**, then summarize the three ratios. Consequently their median need not
equal a division of the two independently summarized time columns above.

| Arm | Paired CPU32/GPU32 median speedup | Range across three seeds |
| --- | ---: | ---: |
| gru64 | 4.091802x | 2.221352–4.659478x |
| core64 | 3.785691x | 3.627582–4.183672x |
| gru88 | 4.493478x | 3.870034–5.527230x |

Initial use has a different result. The following seconds run from inside
`run_job`, before runtime setup, through the first complete inference pass;
they include model/input authentication, loading, restoration, casting and
transfer. Process launch/import are outside this interval, and saved-output
encoding/write are counted separately. Values again summarize three seeds.

| Arm | CPU32 first inference s | GPU32 first inference s |
| --- | ---: | ---: |
| gru64 | 1.481298 | 1.883903 |
| core64 | 1.671457 | 2.095036 |
| gru88 | 1.700999 | 2.135566 |

GPU is faster in the warmed repeated workload, while the first-use medians
are slower. OS/driver/filesystem caches were not reset, so these fresh processes
are not an untouched-machine cold start. The full supervised run took
**925.8145165 seconds** (15 min 25.8 s), including protection and validation.
Most process wall time is outside the warm neural intervals; no end-to-end
fourfold acceleration is established.

Float32 parameter storage is exactly half float64: gru64 **233996**, core64
**367884**, gru88 **372044** bytes. Those figures exclude runtime and outputs.
GPU allocator peaks are **55.4902 / 55.6196 / 57.9058 MiB**, respectively, with
reserved peaks **74 / 74 / 78 MiB**. These are PyTorch allocator counters, not
complete GPU memory or the cost of the driver/context. Device free-memory
snapshots are device-wide and cannot be assigned wholly to this process.
Process RSS includes imports, JSON decode, an owner and captured logits;
it is not isolated model memory or training memory.

Measurement work is 36 constructions/restorations, 324 full passes,
3240 forwards and 2160 core calls. Optimizers, backward calls, fits and updates
are all zero. The 72 raw logits total 918376704 bytes; 36 receipts add 224595
bytes, so 108 science outputs total **918601299 bytes**, below 2 GiB. The saved
verifier logically scans 2142878976 logit bytes across 81 comparisons, excluding
integrity hashing, and performs zero model construction or neural forward.

## Scientific interpretation and next decision

Close this frozen precision/runtime comparison and integrate its bounded
inference reference contract. Retain original CPU64 as the high-precision
oracle. For this fixed small workload, CPU32 has lower first-complete-pass
medians than GPU32. GPU32 is eligible for repeated inference with the model
and inputs already resident on the device at the measured shape. These are finite-scope
implementation choices, not universal hardware rankings or a generic GPU
qualification certificate.

The core's C360 quality verdict is unchanged. Its small improvement over the
capacity control did not meet the registered 1% gate. Faster GPU execution does
not make the fixed core the standard language path: its paired warm cost is
still about 1.284x gru88 on CPU32 and 1.379x on GPU32. Retain it as a comparison
owner. The observed TEST text is exposed; this is numerical fidelity, not a new
held-out quality test. Gate F remains NOT PASSED and C351 remains deferred.

No new C is registered by acceptance. A GPU-training bridge would need its own
consequential training workload, gradient/optimizer/trajectory criteria and
reviewed complete experiment. Zero-update inference evidence cannot qualify
training. Do not create that run solely because it is the next experiment
number. The separate reference-integration record fixes the reusable entry
points and operating limits without another user test-only round.

## Retain and scope of independent verification

Retain the complete native folder
`runs/c361-frozen-precision-runtime-r2-099feb2c661145a0beed7c3199cf6416/` and marker
`runs/c361-r2-attempts/10e520f75809e8247fe29eeaf43a483dfae1fbff.json`.
Keep both failed attempt directories, C360 inputs/evidence, Q1 and accepted
sources. Do not rerun the old C361 command or reconstruct missing learned state.

Acceptance independently authenticates public bytes, digests, all record
bindings, reported gate arithmetic and the source enforcing native closure.
It does not reopen the user's native context, checkpoint, raw logits, runtime
binaries or leases. Raw-logit numerical recomputation was performed by the
recorded native saved verifier. The public proof supports this scoped PASS;
it does not claim an independent remote neural replay.
