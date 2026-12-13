# C363 execution registration

2026-12-13 Japan time. **PREPARED / NOT ACTIVE; scientific result NOT JUDGED.**
The Formal state section of `experiment-ledger-and-handoff.md` records the
authoritative review and activation state. This immutable document describes
the prepared contract, not a completed native experiment.

## Source identity and accepted parent

Machine registration: `c363-execution-registration.json`. Its canonical digest
is pinned in `tools/c363_execution.py`. It fixes the scientific specification,
exact ordered current test IDs, cumulative Q1 additions, direct input bytes,
worker timeout, output cap and accepted parent. Current invocation-tree blobs
pin every source path; an independently reviewed ancestor must have identical
noncontrol bytes. Mutable controls are checked under current native read leases.

Source anchor / C362 acceptance:
`6c308c1a339c86028aec97a2543109b250b02f9d`.
Every noncontrol blob at this anchor remains unchanged. The byte-exact prior
handoff is `handoff-history/c362-before-frozen-test.md`, 49117 bytes,
SHA256 `b3fe89835385614b63e5fbb922e42362c95eaa8e75671aa26c858c45e7c80ef4`.
The permanent C272 seal, accepted tests, old dispatchers and publishers remain
unchanged. C351 stays DEFERRED UNEXECUTED / NOT JUDGED; Gate F remains NOT PASSED.

C362 execution `084e25ccf46c39ec4bec99316f7d835a34e78e52`, publication
`1a3427aa60d3db633cc3fbeff96db53a76200374`, log and metadata are authenticated
before interpretation. Execution summary SHA256:
`f2ceef9d0f0cbca31c501ddcaeb49d24f19973824b441dd9932b8aebca88380e`.
Parent science receipt and scientific summary are separately bound. This
child consumes the six accepted FINAL states, not the midpoint checkpoints.
No old experiment is rerun or silently counted as current verification.

The same Q1 certificate is retained at
`runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json`:
SHA256 `c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5`.
Its 7010 historical and80 shared tests are reused evidence. C362's56 current
tests are accepted parent evidence, not rerun or added to C363's current count.

## One native invocation

Use unchanged `tools/invoke_active_v2.ps1` with the exact activation HEAD.
The user block parses the dispatcher using PowerShell AST; the dispatcher
resolves the unique ACTIVE C and parses `tools/invoke_c363.ps1` before calling it.

Branch: `feat/sft-target-loss`. Interpreter:
`.venv-py31315/Scripts/python.exe`, qualified Windows/Python3.13.15/
Torch2.10.0+cu130/NumPy2.3.5, deterministic CPU operations, two intra-op threads,
global default float32, all model arithmetic explicit CPU float64. The runtime
file inventory must match Q1. No GPU/training qualification is inferred.

Preflight checks exact branch/HEAD/tracked tree, ACTIVE/review state, preserved
source, runtime, Q1, accepted parent publication and all three input descriptors
before logging or publication. Reservation requires a fresh C363 attempt and
exclusive directory. Stale, dirty, missing or prior-attempt states stop before
science; no automatic retry or replacement of partial evidence occurs.

The single command then runs four current test modules in fresh processes,
one full frozen science worker, and one fresh saved-only verifier. The parent
performs final uncached rereads before declaring execution valid. Publication
uses the existing console-log path `docs/experiment-run-logs/c363/latest.*`.
The user is not asked to return after a software-only success.

Current modules: **54 tests /4 modules (14/10/14/16)**, with exact ordered IDs in the JSON registration:

- `tests_lm.test_v05_c363_frozen_inputs`
- `tests_lm.test_v05_c363_frozen_science`
- `tests_lm.test_v05_c363_frozen_evidence`
- `tests_lm.test_v05_c363_execution`

The real unittest loader supplies IDs and counts; planned=started=success is
required, with zero failures/errors/skips/expected failures/unexpected successes.
Invented fixtures test full producer→saved verification→receipt closure,
scientifically valid FAIL, malformed bindings and rejected execution. No author
neural work observes the registered TEST population or real parent weights.

## Three direct inputs and complete dependencies

| File | Bytes | SHA256 |
| --- | ---: | --- |
| data/c360-wikitext-byte-v1/archive.zip | 4721645 | ef7edb566e3e2b2d31b29c1fdb0c89a4cc683597484c3dc2517919c615435a11 |
| runs/c362-shared-basis-byte-pilot-28b27c44fccd4fc28ee92c11bc856714/science/models.json | 25255880 | eb9ae2073011c41f40f5f1d95197359b0698053a67f9b26260dd9982f1e1daac |
| runs/c362-shared-basis-byte-pilot-28b27c44fccd4fc28ee92c11bc856714/science/receipt.json | 162903 | 709c9b988f6e9917b9eba931325eef020a75ca1bef3c143b317a1cb69900a1bd |

The input loader authenticates both parent artifacts before parsing either,
and authenticates the archive before source parsing. FINAL state selection
follows the original writer semantics, including reversed FINAL arm order at
seed362002. The complete source and prefix duplicate audits are mechanical
input validation. Missing data never triggers a download, fit or fallback.

Source protection covers all deciding direct/lazy imports, including:

- New C363 contract, inputs, producer, evidence, executor, launcher, tests and
  registration/design documents.
- Accepted C362 `causal_byte_shared_basis.py`, pure contract and saved evidence
  helpers, and their `causal_byte_core_ablation.py`, byte baseline, modules and
  tensor codec dependencies.
- C359/C360 corpus parsing, selection, duplicate audit and window helpers.
- Verification boundary/baseline, unchanged dispatcher and publisher, package
  initializers, tracked source and imported runtime binaries.

The invocation tree and full final read inventory protect these files; the
cumulative additions list does not replace transitive dependency coverage.

## Frozen guard, evidence closure and resource accounting

Science work is exactly12 wrappers /12 parent restores /6 unique accepted
parent states, PRIMARY6 then fresh REPLAY6. Each owner has18 TEST forwards and
36 route calls:216 forwards /432 calls total. Construction performs no neural
work. The guard checks CPU64/materialized/no-grad evaluation, owner/parameter
storage, restored state hashes, parameter version/state invariance, route
ordering and actual call counts. Optimizers, TrainingSession, backward, Torch
checkpoint loading/saving, GPU, GEMM and memory sessions are denied.

Outputs are17 payloads:5 JSON files plus12 raw logit files. Manifest, summary
and receipt give20 science files. Receipt closes19 descriptors and is itself
held separately. Every raw file is14364×259 little-endian float64; total raw
bytes357146496. All science files fit768 MiB, each public summary/receipt/proof
fits1 MiB, and each supervised child console fits16 MiB.

Saved verification constructs no model and makes no neural calls. It rebuilds
input/parent bindings, authenticates all raw bytes before numeric interpretation,
recomputes all byte/EOS/article metrics and six replay comparisons, and derives
the single pooled PRIMARY quality gate. A valid gate miss returns FAIL and
still closes/publishes evidence. Integrity failures preserve the attempt and
require same-C diagnosis; they do not become a valid negative or next-C permit.

The verifier and parent independently protect and finally reread source,
runtime, inputs, output/proof/log files. Complete-line JSON transport prevents
supervisor heartbeats from splitting proof records. The source/context/PID/
receipt/candidate/final-summary chain remains explicit.

Costs include all owner construction and restores, raw output, measured
evaluation time, process RSS scope and producer/coordinator intervals. The
first saved verifier is inside producer receipt time; current tests and fresh
saved verification remain separate coordinator phases. No per-arm RAM or
throughput superiority follows from total resource snapshots.

## Review and stop boundary

All source/tests/launcher/registration are published while PREPARED. Independent
post-authoring review fetches those exact remote bytes and checks imports/free
names, real loader IDs, parent schema/semantics, counts, closure, dependencies,
PowerShell AST and call/CLI ordering. A fix requires another remote review.
Only after PASS may a control-only commit activate C363 and publish its exact
execution HEAD. The author checks do not qualify Windows runtime behavior.

After native completion, review published metadata/logs before selecting any
next scientific action. C363 will exhaust the original TEST60 frontier. Keep
all local artifacts and do not execute C351 or another experiment automatically.
