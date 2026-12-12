# C361 — frozen precision and runtime bridge

Registration date: 2026-12-12 Japan time. Revision **C361-R0**.
Stage **V5-F-FROZEN-PRECISION-RUNTIME**. Experiment
**C361-v5f-frozen-precision-runtime**. The authoritative activation/review state
is in `experiment-ledger-and-handoff.md`; this document alone authorizes no run.

## Question and resulting decision

For exactly the nine accepted C360 FINAL models and the same exposed TEST
bytes, how much numerical change and measured runtime/memory cost results
from a checked float64 adapter, CPU float32, and GPU float32?

Passing all numerical comparisons makes the measured float32 paths eligible
for a later implementation decision. Timing and memory determine whether a
path is useful for this small workload; neither is a pass gate. A finite
numerical miss leaves the high-precision reference in place and identifies
which conversion/backend comparison failed. No training recipe, architecture,
threshold, seed, cohort, or accepted verdict changes in this experiment.

C360 remains **ACCEPTED VALID NEGATIVE**, with its fixed core comparison
closed. C351 remains deferred and unexecuted. This is a new measurement of
frozen models, not a repeat of C360 learning and not a Gate F capability claim.

## Fixed inputs and paths

Accepted C360 scientific execution:
`5b8c7dc9f8aa53e3dabfd86b0c2e53d53e892e1a`.
Publication: `93d333981392096de44eab7ae79cdcc75dcf5535`.
Acceptance: `0aaa39e65e267ba0f3a46e04cd8b5423f6077cf3`.

The machine-readable `c361-execution-registration.json` pins the accepted
public receipt/summary, both publication blobs, and all 14 direct inputs:
three prepared dataset files, `models.json`, `evaluations.json`, and the nine
FINAL TEST raw logits. They must already exist in the retained native checkout.
There is no download, data preparation, refit, artifact reconstruction, or
fallback to a different parent. The authenticated FINAL-only loader validates
all nine owners on every model-file read and selects exactly one for a job.

Seeds are 360001, 360002 and 360003; arms are gru64, core64 and gru88. Every
owner is evaluated through these four paths:

| Path | Parameters and execution |
| --- | --- |
| original_cpu64 | Immutable accepted original implementation, CPU float64 |
| adapter_cpu64 | New checked adapter, CPU float64 |
| adapter_cpu32 | One CPU cast of the same FINAL state, CPU float32 |
| adapter_cuda32 | The identical CPU-cast float32 state copied to CUDA device 0 |

No AMP, TF32, compile, graph capture, quantization, mixed dtype, or CPU fallback
is permitted. Actual GPU identity and precision settings are recorded. GRU
hidden state resets at every window. The core retains its accepted two route-0
calls and zero initial working state. The original validator requires its
trainable parameter flags; those flags are preserved honestly while every
forward runs under eval/inference mode. Adapters have frozen parameters. All
paths have zero optimizer construction, backward, update, and fit calls.

## Work and process budget

The workload is the exact exposed C360 TEST selection: 16 documents, 8192 byte
targets, 16 EOS targets, 8208 total targets, 80 windows of length 128 and batch
size 8. A complete pass requires ten model forwards. This TEST is no longer
unseen; the result measures numerical preservation on these bytes.

Each of the 36 owner/path jobs has its own fresh process, restored model and
memory counters. Path order rotates by owner ordinal modulo four, as explicitly
listed in the JSON registration. A job performs nine complete passes:

1. First-use (cold) captured inference.
2. Captured repeated inference on the same restored instance.
3. Two uncaptured warmup passes.
4. Five uncaptured timed passes, all individually retained.

This is **36 model constructions/restores, 36 physical parent model-file reads,
324 authenticated FINAL owner records, 324 complete passes, 3240 model forwards,
and 2160 core calls**. The replay checks repeated inference, not fresh model
reconstruction. Both saved passes have all logits and targets in fixed order;
saved-only verification performs zero model constructions or forwards.

The 72 raw logit files total **918376704 bytes**. Each job also writes exactly
one bounded receipt: 36 directories and 108 science files. The science-output
budget is 2 GiB. Complete argmax-flip details are retained locally in a separate
verifier artifact; the public log carries compact metrics and its descriptor.
Source/runtime inventories and text logs are additional local evidence.

The current software suites are enumerated by actual unittest loaders, with
exact IDs in the JSON registration. They are part of the same invocation and
do not constitute a separate user handoff. The native GPU prerequisite uses
invented inputs only: three arms, nine constructed models, 21 forwards and
14 core calls; it reads no learned parent file or corpus. Its counts are
separate from the 36 scientific jobs. Before that protected prerequisite, a
nondeciding library-discovery prelude constructs nine invented models and runs
nine forwards / six core calls across CPU64, CPU32 and GPU32. Its numerical
outputs are discarded; only the loaded-image inventory is used to establish
leases before the separate deciding fixtures begin. Each supervised worker has a fixed
1800-second deadline, with progress heartbeats and no automatic retry.

## Numerical decision, fixed before native measurements

The independent verifier reconstructs **81 comparisons**: nine owners times
five cross-path comparisons plus four same-path replays. Cross-path comparisons
are accepted parent → original, original → adapter64, adapter64 → CPU32,
adapter64 → GPU32, and CPU32 → GPU32.

| Comparison | Elementwise requirements | Absolute byte/EOS NLL difference |
| --- | --- | --- |
| float64 reference comparisons | max absolute error ≤ 1e-12 | ≤ 1e-12 / 1e-12 |
| float32 cross-path comparisons | max absolute error ≤ 1e-3 **and** every error ≤ 1e-4 + 1e-4 × abs(reference) | ≤ 1e-4 / 1e-3 |
| float64 repeated inference | max absolute error ≤ 1e-12; identical argmax labels | ≤ 1e-12 / 1e-12 |
| float32 repeated inference | max absolute error ≤ 1e-6; identical argmax labels | ≤ 1e-6 / 1e-6 |

Every argmax change, reference top-two margin and row maximum error is recorded.
Cross-precision argmax changes are diagnostic, because near ties can change
labels with tiny errors. There is no cross-precision zero-flip gate. All NLL
metrics are recomputed from the complete saved logits using float64 NumPy.
Absolute/mean/RMS error and violating-element counts are also reported.

All 81 comparisons must pass for numerical compatibility PASS. A finite
threshold or replay-label miss yields **valid scientific FAIL / VALID
NEGATIVE**, with complete measurement evidence. Missing files, nonfinite data,
wrong shape/order, changed state, source/input/runtime mismatch, failed native
prerequisite, bad process proof or incorrect work counts are **INVALID**.
No failing case is omitted and no threshold is adjusted after seeing results.

## Timing, memory and interpretation limits

Warm timing includes the checked model forward, valid-target selection and
finite/runtime guards; it excludes raw-logit D2H encoding and file writes.
GPU wall-clock timing synchronizes the device; CUDA events are reported
separately. The five repeated wall-clock values and their median are retained.
Cold measurements include runtime setup, parent JSON authentication/decoding,
data loading, construction/casting, batch transfer and the first inference;
first-saved-output time additionally includes its transfer and durable write.
Detailed component costs are retained in each receipt.

Cold means first use in a fresh process. Driver/filesystem/device caches are
not reset: the GPU prerequisite and earlier jobs have run. This is not a
machine-cold benchmark, a kernel-only benchmark, a latency distribution, or an
equal-compute comparison between architectures. Checked adapter overhead is
part of the measured implementation. CPU/GPU advantages are empirical, and a
small model can fail to benefit from a GPU.

Fresh-process peak/current RAM is measured with native Windows process
counters. GPU reports distinguish Torch allocated/reserved bytes and their
peaks from device-wide free/total snapshots. Device-wide changes also include
other programs and cannot be attributed entirely to this job. No complete
per-process VRAM claim is made under WDDM. Parameter storage, tensor transfer,
JSON load/decode and process lifetime costs remain visible.

Transfer byte counts cover explicit full tensor payloads: parameters, packed
inputs/targets, labels, two raw outputs, and three full GPU state fingerprint
reads (constructor plus pre/post measurement). Scalar guards synchronize too;
these counters do not claim to capture all driver traffic or allocation cost.

## Protection and native runtime boundary

The accepted Q1 CPU certificate is reused at its fixed hash; its 7010 historical
and 80 shared tests are not rerun or represented as current tests. The original
Q1 environment identity remains unchanged in the parent process. Its full
installed runtime file inventory is rehashed and leased for this attempt.

Fresh C361 children have exactly one explicit qualified-base environment
delta: `CUBLAS_WORKSPACE_CONFIG=:4096:8`. They validate that declared identity
before configuring their path. This is a new registered child policy, not an
inherited Q1 GPU qualification. IEEE fp32 flags, determinism, disabled autocast,
device identity and actual settings are recorded separately.

Before learned-model work, the fresh GPU prerequisite loads its CPU/GPU library
paths using the explicitly counted, nondeciding invented prelude and enumerates
stable native loaded images, including `nvcuda.dll`. It then acquires native
read leases before constructing the separate deciding fixture models. Unknown
images after those protected forwards cause failure; lease closure rereads all
images before the prerequisite can return PASS. The parent reauthenticates
those files and holds native read leases throughout all jobs. Every job checks
its actual loaded images against that sealed set;
an unexpected image is rejected, not added retrospectively. The CUDA driver's
reported supported API version is distinguished from a display-driver version.

All tracked source, including direct and lazy local imports, is pinned and
protected. Noncontrol files through source anchor
`d8ca896d19c26f0d2f99e654ae1820ab8ab8a93a` remain immutable. Additive source
paths are listed explicitly relative to the Q1 evidence cut. Inputs, certificate,
context, receipts and raw science outputs are held by native read leases. A
fresh independent verifier rechecks source/runtime/input/output identities and
reconstructs numerical decisions from saved arrays, without neural inference.
Lease closure includes uncached final rereads. Source is reviewed again from
committed remote bytes before the mutable handoff activates C361.

## Single invocation and stopping rules

The standard versioned active dispatcher checks exact HEAD/branch/clean tree
and selects `invoke_c361.ps1`. Before an attempt/log is created, the launcher
checks reviewed activation, native environment, retained inputs and the parent
publication. An operational preflight skip publishes no scientific log.

A reserved invocation then performs source/runtime sealing, all current tests,
the GPU prerequisite, all 36 jobs, independent saved-only verification and text
log publication. Success of a prerequisite advances directly within this same
invocation. Execution failure preserves the attempt and publishes its failure
log; finite scientific FAIL also publishes the valid completed evidence.

There is no automatic retry, implicit next experiment, restoration of missing
artifacts, or requalification of the accepted baseline. A log-transport failure
is repaired by publishing the retained log, without repeating scientific work.
User completion is followed by remote log review and a formal result/decision.

## Authoring boundary

Author checks use invented data and states on Linux CPU. They include true
original/adapter parity, serialization/cast boundaries, complete saved-evidence
fixtures, a full-size invented CPU32 job and integrated supervisor failure paths.
They do not execute the registered learned models or claim native CUDA results.
The previously unreported standalone CPU-reference native suite is included
in this invocation. Native tests, real GPU prerequisite and C361 science remain
unexecuted until the reviewed launcher runs on the user's Windows environment.
