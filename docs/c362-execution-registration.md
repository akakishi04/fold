# C362 execution registration

2026-12-13 Japan time. **PREPARED / NOT ACTIVE; scientific result NOT JUDGED.**
The authoritative review/activation state is the Formal state section of
`experiment-ledger-and-handoff.md`. This source document records the prepared
contract; it is not a native result or a claim that remote review has occurred.

## Source and inherited evidence

The machine-readable registration is `c362-execution-registration.json`.
Its canonical SHA256 is fixed in `tools/c362_execution.py`. It binds the pure
scientific specification, exact ordered current test IDs, cumulative additional
source paths since Q1, three prepared corpus descriptors, timeout and size caps.
The current invocation Git tree supplies exact blob pins for every source path;
the independently reviewed source must be its ancestor with identical noncontrol
bytes. Mutable control documents are checked afresh under native read leases.

Source anchor: `3944320523d3f7710d22d8438658639e4afce1b5`.
Every noncontrol blob at this anchor remains unchanged. The permanent C272 seal,
accepted historical tests, old dispatchers and publishers are not rewritten.
The byte-exact pre-C362 handoff archive is
`handoff-history/c361-before-c362-shared-basis-pilot.md`, 45102 bytes,
SHA256 `e5b8b4f1bbd1abea1099c0a97480954a13796ea8811f9fb8f4e960939ec190f6`.

C361 execution `10e520f75809e8247fe29eeaf43a483dfae1fbff`, publication
`5dc408b1a61682cb31d4c6577502dc4d4b54e6ba`, and acceptance
`142524a07e1b39009f0b3600069a079bcf51a407` remain accepted. The exact public log
and metadata are authenticated before parsing. They establish accepted parent
provenance and prepared-input identity; no C361 learned state or raw result is
loaded into C362. C360's fixed-core negative remains fixed.

Q1 certificate SHA256:
`c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5`, retained at
`runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json`.
Its 7010 historical and 80 shared tests are reused evidence. They are not rerun
or counted as current tests, GPU qualification, or a new scientific result.

## Native invocation and current checks

Use the unchanged versioned `tools/invoke_active_v2.ps1` dispatcher with the
exact activation HEAD. The dispatcher reads the unique ACTIVE C from Formal
state, parses the selected launcher, and chooses `tools/invoke_c362.ps1`.
The native environment stays on `feat/sft-target-loss` and
`.venv-py31315/Scripts/python.exe`, Windows/Python3.13.15/Torch2.10.0+cu130/
NumPy2.3.5, CPU float64 operations, two intra-op threads, unchanged float32
default dtype and the exact qualified runtime file inventory.

The launcher reserves one new attempt only after branch, tracked tree, exact
HEAD, ACTIVE/review state, runtime, Q1 certificate, parent publication and three
prepared inputs pass preflight. Stale/dirty/missing prerequisite skips occur
before scientific logging or publication. Existing C362 attempt directories
block another attempt. Reservation, execution and publication never retry.

One invocation performs these phases:

1. Each of four registered current test modules runs in a fresh process with
   exact planned/started/successful test IDs and zero failures, errors, skips,
   expected failures or unexpected successes.
2. One science worker constructs the six new paired owners, fits all six,
   saves/reloads midpoints, evaluates INITIAL/FINAL/fresh FINAL replay, evaluates
   the same trained shared FINAL owners in GEMM mode, and closes the evidence.
3. A fresh saved-only verifier reconstructs all results without a model, neural
   forward, backward or optimizer update. It independently holds and rereads
   source/runtime/input/output/proof files, then closes its verification proof.
4. The parent rereads its held files before emitting valid execution and the
   scientific PASS/FAIL. The existing publisher sends the console text plus
   metadata to `docs/experiment-run-logs/c362/latest.log` and `latest.json`.

The registered current modules are:

- `tests_lm.test_v05_c362_causal_byte_shared_basis`
- `tests_lm.test_v05_c362_shared_basis_science`
- `tests_lm.test_v05_c362_shared_basis_evidence`
- `tests_lm.test_v05_c362_execution`

The JSON registration enumerates their exact IDs, rather than inferring a PASS
from the module count. Invented fixtures exercise the full saved pipeline and
proof transport; fixture results cannot pass the native scientific verifier.
No author-side fitting or neural evaluation uses the registered corpus.

## Deciding dependencies and direct inputs

New model, producer, pure contract, saved verifier, coordinator, launcher,
tests and registration documents are explicit cumulative additions. Existing
dependencies are protected by the unchanged source tree and current snapshot:

- `fold_lm/v05/modules.py`, including dense and Shared Basis core arithmetic.
- `fold_lm/v05/causal_byte_core_ablation.py` tensor codecs and its imports.
- `fold_lm/v05_benchmarks/c360_wikitext_data.py` and its lazy/inherited
  `c359_wikitext_data.py` dependency for source-authenticated data and windows.
- `tools/verification_boundary.py`, `verification_baseline.py`, the versioned
  dispatcher, and existing publication path, with their direct imports.
- Package initializers, tests, tracked executable source and imported runtime
  binaries remain in the full current inventory and final read protection.

Exactly three native direct inputs are used; no parent model checkpoint is a
scientific input:

| File in `data/c360-wikitext-byte-v1/` | Bytes | SHA256 |
| --- | ---: | --- |
| archive.zip | 4721645 | ef7edb566e3e2b2d31b29c1fdb0c89a4cc683597484c3dc2517919c615435a11 |
| documents.json | 345022 | 082c6565c865da36d9cec68f1893b9cd7449eb17c9afd0d57091d1bd6be7046a |
| manifest.json | 302128 | 715268f2866d3e05183b160efb351e0edfcc375accdca2f02e249ed1d4770f21 |

The source-authenticated loader mechanically verifies the complete bundle.
Only TRAIN, TRAIN_PROBE and DEV are selected for model work. TEST has no neural
or selection use. Missing prepared input is a preflight stop, not an invitation
to silently fetch a different corpus or regenerate learned evidence.

## Evidence closure, costs and failure behavior

The science folder contains 54 manifested payloads, the manifest, deterministic
summary and receipt: 57 files. The receipt closes 56 files and is itself held
separately by the parent/verifier. Raw logits use full 259-class little-endian
float64 arrays; all 42 files total714292992 bytes. The complete science folder
is capped at1536 MiB, public summary/receipt/proof at1 MiB each, and each worker
console at16 MiB. The worker timeout is fixed in the JSON registration.

Actual work is observed independently around model construction, both route
calls, forward/backward, full-parameter Adam ownership and each update. The
native science budget is12 model wrappers,6 optimizers,3072 updates,3492
forwards and6984 core calls. Trained dense owners have40 evaluation forwards;
trained shared owners have60 including20 GEMM forwards; each fresh replay
owner has20. Saved verification adds no neural work.

All file/state hashes, checkpoint prefix, per-update sampling, full parameters,
Adam moments and scalar counters, targets, raw logits and comparison conditions
are verified. Numerical consistency failures are execution invalidity. A valid
miss of one of the three learning/capacity/DEV gates is a scientific FAIL and
still completes publication; it is not an exception or a retry request.

Resource output separates complete parameter/Adam logical bytes, actual JSON
and raw file bytes, per-fit construction/update/checkpoint times,42 evaluation
timings, process RSS scope, science time and coordinator elapsed time. Evaluation
time includes validation, packing and selected outputs, not just a kernel.
No GPU work or GPU-training qualification is inferred from CPU measurements.

Progress reports identify each current module, then seed/arm/update every64
steps, followed by saved verification and log publication. On any execution
failure preserve the entire attempt and return to same-C repair. If science
closed but publication failed, repair publication without rerunning science.
Completion reporting triggers remote evidence review and the next concrete
project work under the existing handoff protocol; another 'proceed' is not a
required phase.
