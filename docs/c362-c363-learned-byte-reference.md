# C362/C363 learned byte reference

2026-12-13 Japan time. Stage **V5-F reference infrastructure**, following the
accepted C362 learning and C363 frozen-article comparisons. This document
specifies an implemented, opt-in software component. Current source-review
readiness is recorded in [the authoritative handoff](experiment-ledger-and-handoff.md)
and [verification readiness](verification-baseline-readiness.md).

## Purpose and evidence boundary

The component turns the accepted six FINAL states into explicitly selected,
reusable text-scoring owners. It preserves the existing CPU float64 model,
window/batch semantics and byte/EOS metric calculation. It does not choose a
winning seed or adopt Shared as the default.

[C362](experiment-ledger-addendum-c362-acceptance.md) established a bounded
learning/capacity/known-DEV result. [C363](experiment-ledger-addendum-c363-acceptance.md)
accepted the same frozen models on28 previously unscored articles: pooled
Shared loss0.795213% higher than dense within the registered1% margin. All
three seed losses were higher, and the third was1.049871% higher. Neither
result proves better quality, faster inference, statistical noninferiority,
standard adoption or Gate F.

This new facade has author-side invented-fixture verification and its own
published-source review. It has not been run with native learned weights in
the author environment. C363's native proof concerns the unchanged underlying
model/evaluation path; it does not retroactively qualify this new API or its
performance. There is no new C registration or additional software-only native
invocation associated with this integration.

## Public entrypoints

| Module | Public API | Role |
| --- | --- | --- |
| `fold_lm.v05_benchmarks.c362_final_reference` | `load_final_bundle(root)` | Authenticate accepted native models and receipt; load all six FINAL states |
| Same | `FinalByteBundle.select(seed, arm)` | Explicit selection, no default or automatic model choice |
| Same | `FinalByteOwner.state_record()`, `.configuration()`, `.provenance_record()` | Validated, newly decoded copies of immutable stored JSON |
| Same | `validate_owner(owner, allow_fixture=False)` | Revalidate type, canonical bytes, provenance and exact native pins |
| Same | `fixture_final_bundle(models, configuration)` | Explicit invented-state software fixture boundary |
| `fold_lm.v05.frozen_byte_reference` | `FrozenByteReference(owner)` | Authenticate and restore exactly one native owner |
| Same | `.from_repository(root, seed=..., arm=...)` | Convenience native load/selection/construction |
| Same | `.from_fixture(owner)` | Explicit fixture constructor, not native authorization |
| Same | `.score_documents(documents)` | Evaluate caller-supplied bounded UTF-8 documents using the retained owner |

`arm` is exactly `dense` or `shared`; `seed` is exactly362001,362002 or362003.
No other owner, INITIAL state or step256 midpoint checkpoint is substituted.

The typed loader uses the unchanged `c363_frozen_inputs.load_parent`. It reads
only the accepted C362 `science/models.json` and `science/receipt.json` under
`runs/c362-shared-basis-byte-pilot-28b27c44fccd4fc28ee92c11bc856714/`.
No corpus/archive is needed to load a model. Both native files are authenticated
before parsing, using their existing byte/hash pins and writer-specific schema.
The loader also pins the public parent binding and all six FINAL state hashes.

| Parent identity | Value |
| --- | --- |
| C362 acceptance | `6c308c1a339c86028aec97a2543109b250b02f9d` |
| C363 acceptance | `0fa01052768e3dc5dc14be48a361c799b184120b` |
| Models file | 25255880 bytes; SHA256 `eb9ae2073011c41f40f5f1d95197359b0698053a67f9b26260dd9982f1e1daac` |
| C362 receipt | 162903 bytes; SHA256 `709c9b988f6e9917b9eba931325eef020a75ca1bef3c143b317a1cb69900a1bd` |
| Parent binding | `10845b650c147abd15bf47d2f0d9e4e1facfe2d65bac0c6f470cf6c642937fe4` |
| C363 scientific summary | `b16a6e704472fc30528b741cbb66350fcbfaf011a3660472c9b09bb537c327e2` |

`FinalByteOwner` and `FinalByteBundle` are frozen dataclasses containing immutable
JSON bytes. Dataclass construction alone grants no authority. Native use checks
exact pinned bytes/digests, configuration, complete state shape/dtype, finite
values, PAD zeros and owner identity. A caller-resealed fixture cannot become
a native accepted owner by changing a flag. Decoded objects are fresh copies.
Typed provenance is data identity, not a Q1 runtime certificate, file lease,
scientific acceptance, authorization to update memory or a Python security sandbox.

## Retained-owner scoring contract

The facade constructs exactly one unchanged `CausalByteSharedBasis` and restores
one selected FINAL state. Repeated calls reuse that same object; they do not
reconstruct, retrain or reload it. Every call checks parent state before and
after evaluation, including changes made through tensor `.data`, along with
owner identity, configuration, CPU/float64 placement, evaluation mode, absence
of accumulated gradients and work counters. A flag marks evaluation incomplete
before the first neural call and clears only after the complete result is built
and the final state/RNG checks pass. Unaccounted or failed partial neural work
prevents further reuse even if an exception occurs before a counter increments.
Invalid input before evaluation leaves reuse available. Calls on the same facade
must not overlap.

The wrapper is not an `nn.Module` and exposes no `fit`, `train`, optimizer or
backward API. The underlying accepted model retains its original `requires_grad`
flags because its validator requires them. Scoring runs in `torch.inference_mode()`
and evaluation mode with zero optimizer/backward/update work. Private Python
attributes are not a tamper-proof security boundary.

Global default dtype must befloat32, Torch intra-op threads2 and deterministic
algorithms enabled. The API checks these at construction and each call; it does
not silently change global settings. The model's explicit arithmetic remains
CPU float64, materialized Shared weights, window128/batch8 with the accepted
rank8/two-route configuration. It does not select GPU, precision conversion or
GEMM automatically. Full runtime/Q1 qualification remains a formal consumer's
responsibility.

The inherited constructor preserves **CPU Torch RNG** through its existing
fork/restore mechanism. It calls `torch.manual_seed`, which can affect accelerator
seeds; all-device RNG preservation is not promised. The new wrapper does not
call accelerator RNG APIs or initialize CUDA. Scoring checks CPU Torch RNG
invariance. This contract is suitable for explicitly managed CPU experiments;
it is not a claim that construction has no process-wide accelerator side effects.

### Input and windows

`documents` is an explicit list of dictionaries with exactly `id` and `text`.
The API validates and snapshots the complete input before any forward.

| Bound | Limit |
| --- | ---: |
| Documents per call | 1–64 |
| Nonempty text per document | ≤8192 UTF-8 bytes |
| Total text per call | ≤65536 UTF-8 bytes |
| Nonempty, unique document ID | ≤128 UTF-8 bytes; no NUL/CR/LF |

These are the new facade's software input limits. C362/C363 native quality
evidence used512-byte excerpts; it does not validate quality at these larger limits.

Non-UTF-8-encodable text, duplicate IDs, empty text and excess limits are rejected.
Text is not normalized or silently truncated. ID limits also bound metadata
arrays used by the existing metric implementation. No repository corpus is
opened or selected implicitly.

The accepted `c360_wikitext_data.make_windows` handles the exact supplied UTF-8
bytes plus one EOS per excerpt. All documents' windows are concatenated before
batching, preserving the accepted global batch/padding behavior. Hidden state
resets for every window and every call; this is not long-context continuation
or a persistent memory session. Every byte and EOS target is scored exactly once
with all259 classes. EOS measures the supplied excerpt ending, not natural
article completion or a generation stopping capability.

### Result and cost scopes

Results are JSON-compatible copies with schema
`fold-frozen-byte-reference-score-v1` and `software_score_only=True`. They contain:

- Explicit seed/arm, native-or-fixture flag, parent binding, FINAL-state hash,
  configuration and provenance.
- Per-document UTF-8 sizes/hashes, combined document/window/label hashes,
  article/byte/EOS/target/window/batch counts.
- The existing byte NLL, bits/byte, EOS NLL and per-document metric breakdown.
- Observed forwards/core calls, zero new model restores/constructions per score,
  and zero training/optimizer/backward/memory work.
- Initial source authentication/construction/restore cost, scored-call evaluation,
  metric, state-verification and total wall times, each with its own scope.
- Exact full-class float64 output-buffer bytes.

The output buffer is preallocated at `targets ×259 ×8` bytes, at most135923200
bytes for65536 bytes plus64 EOS. This is only the raw-logit array; input windows,
model state, provenance, metric temporaries and process RSS are additional.
The API does not claim total resident-memory bounds or a RAM advantage. Raw
logits are discarded after metric calculation and are neither returned nor
persisted. The API performs no file writes, download, fit, generation, memory
mutation or registered-corpus selection.

Initial owner-load costs and per-call costs are separate. Constructor/restore
cost is reported again as owner metadata, not charged as another actual
construction in every call. Timing fields naturally vary; source/input identity,
counts and metric fields are deterministic under the checked runtime. No
scientific PASS/FAIL gate is computed or inferred from this output.

## Usage shape for a later consumer

This example documents an API, not a new native experiment or required user
action. The caller chooses data and runtime settings explicitly. Arbitrary
text scores are not automatically unseen scientific evidence.

```python
from pathlib import Path
import torch
from fold_lm.v05.frozen_byte_reference import FrozenByteReference

# Explicit caller policy; the reference does not change these settings itself.
torch.set_default_dtype(torch.float32)
torch.set_num_threads(2)
torch.use_deterministic_algorithms(True)

reference = FrozenByteReference.from_repository(
    Path(r"M:\asobiba\fold"), seed=362001, arm="dense"
)
first = reference.score_documents([
    {"id": "caller-example-1", "text": "A short caller-supplied excerpt."}
])
second = reference.score_documents([
    {"id": "caller-example-2", "text": "The same restored model is reused."}
])
```

Fixture usage must call `fixture_final_bundle` and `from_fixture` explicitly;
its results remain `test_fixture=True`. There is no native fallback when files,
hashes, configuration or runtime settings disagree.

## Verification and future consumer obligations

Focused invented-state tests compare the facade's actual evaluation and metric
outputs with the unchanged accepted implementation, including multi-byte text,
multiple windows, document boundaries, padding and EOS. Other checks cover
native/fixture forgery rejection, full parent selection, state/gradient/mode
mutation, same-owner reuse, CPU RNG, invalid bounds and result-copy independence.
Exact counts and independent remote-source review are recorded in readiness.
These tests do not reread real native weights or run neural scoring on any
registered corpus split.

New modules list direct dependency paths for review. This listing is not a
replacement for a future experiment's complete dependency closure, source pins,
registered input policy, protected native runtime, saved numerical evidence and
prospective question. Existing C362/C363 registrations and Q1 are not rewritten
to include this later software. Accepted model/source/tests remain byte-identical.

C363's acceptance handoff is archived byte-exact at
`handoff-history/c363-before-learned-byte-reference.md`:53155 bytes, SHA256
`f4186440cb398b9d3849203b6c8a1fbc9a182c613f16bb6b2881c53c4c3600dc`.
Its source is acceptance commit0fa01052768e3dc5dc14be48a361c799b184120b;
software integration is a separate subsequent commit.
