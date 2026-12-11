# C360 native execution registration

Revision: **C360-R0**. Stage: **V5-F-CAUSAL-BYTE-CORE-COMPARISON**.
Experiment: **C360-v5f-causal-byte-core-comparison**.

The [scientific preregistration](c360-causal-byte-core-preregistration.md)
and [data contract](c360-data-contract.md) fix the question, architecture,
comparison arms, input bytes and deciding conditions. This document fixes
native execution and proof collection. A scientific run requires the
handoff's unique C360 ACTIVE entry and an independent post-authoring review
PASS. Prepared source alone does not authorize the scientific attempt.

## Reused evidence and immutable source

| Identity | Fixed value |
| --- | --- |
| Q1 invocation | `ddf81e1d1df34ab71fda7be17e700a4275839ad0` |
| Q1 reviewed source | `1eb7d84f5f0174d318b1c0107aa6d36bdb20043c` |
| Q1 publication | `8c1eddf87835877e32febc18376dd4d6f823fea3` |
| Q1 certificate SHA256 | `c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5` |
| Accepted C359 documentation HEAD | `672a7573b7b3d04bb7deff17beab4c59cf831d85` |
| Accepted C359 scientific HEAD | `cd75b6d27847f46c8f6abf08916a13caedcd9bc1` |
| C359 publication | `7507e869fa50b6942ebc41077b882b8d6337ff69` |
| C359 summary SHA256 | `2652a134af61c0da407fa0b5b77d6e61539a956884646ec43aef057f3462496c` |
| C359 envelope SHA256 | `c28ec00a8037c7fcf9562610da4a0af191c55792b5287e77d5afa112ddc3fa83` |

The certificate remains
`runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json`.
Q1's 7010 historical checks and 80 shared checks are reused evidence. They
are not tests executed at C360. The qualified runtime and complete current
source are checked again by the parent and fresh verifier. All 2227 accepted
C359 noncontrol blobs remain unchanged. The immutable C359 publication and
metadata establish accepted-parent identity; no C359 model or native run
archive is loaded or fitted again. C351 remains deferred and unexecuted.

The explicit additive inventory consists of C359's 108 additions, its two
acceptance/research-decision documents, and the 15 paths enumerated by
`c360_execution.NEW_PATHS`: 125 additions in total. The three original
unqualified consumer paths remain separate, giving 128 consumer source pins.
Direct and lazy repository-local dependencies include the preserved
`fold_lm/v05/modules.py` core and C359 data helpers; both are protected in the
complete source snapshot. Arbitrary discovered files cannot retrospectively
be declared registered additions. Frozen helpers, initializers, historical
tests and earlier launchers are not edited.

`registration()` embeds the exact science specification, input paths, own
paths, selected test modules, work budget, timeouts and claim boundaries.
Its canonical digest is
`235be4b76b1c86fcf8de2333b46490ba5722ca644a26a4b5271a6ff9a623bfc7`
and must equal the literal `REGISTRATION_SHA` before preflight or worker execution. The source HEAD and every source blob are
held separately in `context.json`, whose digest binds workers and receipts.

## Qualified native environment

The native branch is `feat/sft-target-loss`, with
`.venv-py31315/Scripts/python.exe`: Python 3.13.15, Torch 2.10.0+cu130,
NumPy 2.3.5, CPU float64, two threads and deterministic algorithms.
PowerShell Core 7.3 or later is required, subject to exact qualified runtime
identity. There is no package installation, GPU fallback or precision
fallback. Actual parameter and output CPU/float64 placement is checked.
Torch's global default dtype stays float32 for the existing core's constructor
and Adam scalar counters; core parameters are converted to float64 before
any forward or fit, as specified in the model contract.

Workers run with `-I -B -X faulthandler`, explicit UTF-8 streams and fresh
unused `pycache_prefix` paths. Each current module, the scientific producer
and the independent saved verifier gets its own interpreter process: seven
supervised child processes. PID or the single Windows venv redirector
relationship binds each worker to its launcher. Module timeout is 1800 seconds;
science and independent verification each have a 7200-second timeout.
Timeout kills the supervised tree and preserves evidence. No failure causes
automatic retraining or retry.

## Preflight, bounded data preparation and exclusive attempt

The unchanged `invoke_active_v2.ps1` resolves C360 from the authoritative
Formal state and invokes `invoke_c360.ps1`. The standard command parses the
dispatcher with the actual PowerShell AST parser; the dispatcher parses the
selected launcher. The selected launcher parses itself and the unchanged
publisher before calling Python.

Before formal logging or reserving science, preflight verifies ExpectedHead,
branch, clean tracked tree, registered source, accepted parent, Q1 runtime
identity and the reviewed-source bridge. Only README, handoff and readiness
may differ from the independently reviewed source at activation.

The bounded preparer then creates or validates
`data/c360-wikitext-byte-v1/{archive.zip,documents.json,manifest.json}`.
With no explicit archive, it first checks the sibling C359 cache for the exact
registered archive. A valid parent archive is copied without modifying that
cache. A discovered corrupt or linked parent archive fails closed. If the
parent cache is absent, only the registered bounded URL/version is eligible.
No alternate dataset or unbounded acquisition is permitted. The new TEST
selection is ranks 16 through 31 inclusive of the original TEST article hash
ordering; the 16 C359 TEST articles are explicitly excluded. Titles are not
model inputs. The data contract specifies every parsing, duplicate-audit,
selection and UTF-8 boundary rule.

All three prepared files become direct scientific inputs. They are hashed
and locked before semantic parsing. The code rechecks source after data
preparation and before an exclusive attempt. A download, cache or preparation
failure ends as **C360_PREFLIGHT_SKIPPED** with no fit, scientific attempt
reservation, formal execution log or publication attempt.

Successful preflight may create the exclusive `runs/c360-attempts/` directory
and its HEAD-named marker exactly once. An existing directory blocks another
attempt even if a crash prevented the marker from being completed or a later
HEAD is supplied. The marker binds revision, HEAD, certificate digest and the
unique folder `runs/c360-causal-byte-core-comparison-<32 hex characters>/`.
Links, junctions and noncanonical attempt paths are rejected.

## Current software contracts

The selected modules, in exact loader order, are:

- `tests_lm.test_v05_c360_wikitext_data`
- `tests_lm.test_v05_c360_causal_byte_core`
- `tests_lm.test_v05_c360_causal_byte_science`
- `tests_lm.test_v05_c360_core_evidence`
- `tests_lm.test_v05_c360_execution`

Each actual loader enumerates its ordered IDs. Empty, duplicate and
foreign-module suites are rejected. Planned, started and successful IDs must
match in order; failures, errors, skips, expected failures and unexpected
successes must all be zero. Counts are computed from the real loaders, not
substituted for evidence that those tests executed. Each module writes a
closed receipt and log bound to context, source, plan, index and process.

Fixtures use invented bytes or entirely replaced synthetic corpus records.
They do not fit or evaluate registered corpus neural models. Native guard
integration exercises actual float64 model/optimizer ownership, a synthetic
update, finite JSON checkpoint/reload into the same owner, and the next
update. Additional contracts verify paired initial tensors in independent
storage, three distinct optimizer owners, controls with zero core calls,
candidate core calls observed at the immutable core's actual forward, and
rejection of an unowned core. Authoring results are not native qualification.

## Scientific owners, work and actual observation

| Arm | Independent trainable parameters | Parameter tensors | Core calls per model forward |
| --- | ---: | ---: | ---: |
| `gru64` | 58499 | 9 | 0 |
| `core64` | 91971 | 22 | 2 |
| `gru88` | 93011 | 9 | 0 |

Each of seeds 360001, 360002 and 360003 creates all three owners before that
seed's first fit. The candidate and `gru64` common initial backbone tensors
are explicitly copied and independently stored. The wide control shares the
seed but has different shapes. Fit order rotates across seeds; canonical
saved record and evaluation order remains seeds × registered arm order.
All arms for one seed receive the same deterministic sampled byte windows.
Each of the nine owners receives 512 Adam updates at batch size 8 and window
128. Width, learning rate, optimizer, clipping and all budgets remain fixed.

The step256 JSON checkpoint is reloaded into the same model and optimizer.
Source, data, configuration, parameters, Adam moments and scalar step, RNG,
next sampler indices and observed work must match. Resume is not another fit.
Actual Adam continuation steps are checked against each owner's update count.
All nine final states are saved and reread before any INITIAL/FINAL evaluation.

The native observer records 27 model constructions: nine fitted owners, nine
INITIAL owners and nine final-state replay owners. There are nine Adam
optimizers and exactly 4608 training forwards, backwards and updates. Each
constructed owner performs 30 evaluation/replay forwards across the three
splits, totaling 810 evaluation forwards and **5418 neural forwards**.

The immutable core's forward is independently hooked: exactly 3072 training
core calls plus 180 INITIAL, 180 FINAL and 180 replay calls, totaling **3612**.
Per-instance observed calls must equal twice the candidate's observed model
forwards and zero for controls. Core work is not inferred only from a declared
iteration count. No unrelated core instance can execute in the science scope.

Every optimizer must own all parameters of exactly one registered seed/arm
owner. Foreign, omitted, mixed, duplicated or edited ownership is rejected;
effective Adam settings and finite CPU float64 moment tensors are checked at
every update. There is one optimizer per seed/arm and no parent model loading.
`torch.load` and `torch.save` are forbidden; the finite tensor JSON ABI is used.
No memory session executes. Wall time and resource costs are reported by arm;
parameter proximity does not imply equal FLOPs, time or memory cost.

## Closed artifacts, public receipt and saved-only verification

The science directory has four main JSON records, nine midpoint JSON
checkpoints and 54 local raw-logit files. The artifact manifest binds those
67 payload files by safe basename, exact byte count and SHA256. Including
manifest and validation summary, there are 69 scientific outputs. Raw logits
are little-endian float64, totaling 918376704 bytes. The complete science output
budget is 1536 MiB. The byte corpus and logits remain local.

The consumer checks every output hash, exact size and complete directory
inventory. Unexpected or duplicate names, missing bytes and changed content
fail closed. The complete 1536 MiB limit is checked over all 69 output
descriptors, including the manifest and validation summary.

The parent retains native read leases on deciding source, runtime, prepared
data, context and candidate throughout the fresh verifier. The verifier
acquires its own leases on closed test/science proof files and outputs before
saved reconstruction. After the verifier closes, the parent acquires those
closed-file leases and repeats proof validation before its final uncached
reread.

After closing `science-receipt.json`, the worker emits only the compact,
unique `c360_science_receipt_closed` record with its canonical byte length and
SHA256. The parent and independent verifier bind this marker to the closed
receipt. After the child process and its console relay have closed, and only
after science-proof validation succeeds, the parent emits the complete receipt
once as `c360_science_receipt_record`. That full line therefore has no concurrent
worker-heartbeat writer. It includes elapsed seconds, identity, observed work,
output descriptors and the validation summary; the candidate proof binds its
canonical digest. A child or proof failure emits no full receipt record. This
makes the complete receipt reconstructible from the published log. Raw
checkpoints, weights and logits remain local, so receipt publication does not
imply those raw files were reopened remotely during later acceptance.

`c360_core_evidence.validate_saved` reconstructs targets, masks, training
schedule, checkpoint states, byte NLL, unigram, per-document metrics, replay
claims, work counts and all four deciding conditions from closed saved bytes.
That module imports no model and performs no neural work. A surrounding guard
rejects model construction, model calls, optimizer construction, backward and
Torch checkpoint I/O. Runtime fingerprinting still imports registered numeric
libraries; this is not an additional fit or inference.

The verifier completes its final uncached reread before its PASS receipt.
The parent repeats closed-proof validation and completes its final uncached
reread before the last source/ACTIVE guard and valid summary/envelope
publication. A failed reread cannot leave a valid final execution envelope.

## Publication, validity and claims

Public science and execution summaries each have a 1 MiB limit. The unchanged
publisher accepts a nonempty UTF-8 console log of at most 10 MiB under `runs/`,
checks execution HEAD and clean tracked state, and publishes only
`docs/experiment-run-logs/c360/latest.log` and `latest.json` in a dedicated log
commit. Scientific execution HEAD and later publication commit remain distinct.
The publisher runs only after the formal logging pipeline closes, including
an executed scientific failure; preflight skips do not invoke it.

A finite, correctly executed failure of any fixed scientific threshold is a
valid negative. Source, runtime, input, nonfinite, replay or proof failures
are invalid execution and require same-C review. A publication transport
failure does not authorize another fit. Preserve the attempt marker, complete
native science directory, closed receipts and Q1 certificate in every case.

C360 compares this fixed core under this small English byte-language task.
A PASS supports a bounded quality improvement over both registered controls,
with separately reported cost. It does not establish parameter-exact or
compute-matched superiority, general language understanding, automatic
stopping, Shared Basis, hierarchical reasoning, Gate F completion, production
adoption or authority for automatic memory mutation.
