# C353 preregistration: persistent typed text-memory sessions

Stage: **V5-F-SESSION-RESUME**.
Experiment: **C353-v5f-session-resume**, revision **C353-R0**.
State at authoring: **PREPARED / NOT ACTIVE / NOT EXECUTED**.
The current authoritative handoff determines activation after independent review.

## Research decision and one question

The user explicitly requested continuing development after C352 acceptance.
Develop a reusable typed session and its strict checkpoint format. The question is:

> Can the frozen text-to-memory path persist its complete current state, restore
> it in a fresh Python process, and continue the registered lifecycle with the
> same state, actual operations, answers and provenance as uninterrupted execution,
> without processing earlier text through the neural models again?

A PASS would support this bounded experimental session interface across a process
boundary. A complete, valid mismatch would identify a concrete persistence or
continuation limitation. Neither result establishes a new language capability,
production durability or Gate F completion. No new training is requested.

### Why this step

C352 established the fixed connection between the frozen C350 value extractor
and the existing Writer/memory stack. Its World object is benchmark orchestration,
with fixed event times and diagnostic lists; it is not a persisted session API.
The existing RequestSession uses live object identity and callbacks. C224's
canonical export explicitly describes audit data and supplies no checkpoint loader.

Cost comparisons already exist in C224..C230. They include full-history replay,
ordinary retained state and checked-factor reuse; C230 closed the local numerical
optimization track. C353 does not repeat that comparison or choose another workload
to obtain a favorable speed result. Relevant decisions remain in
[C224](experiment-ledger-addendum-c224-c225.md),
[C225](experiment-ledger-addendum-c225-c226.md), and
[C230](experiment-ledger-addendum-c230-c231.md).

## Changed and held fixed

| Item | C353 treatment |
| --- | --- |
| New component | Typed incremental text-memory session, versioned state encoding and strict restoration |
| Intervention | Persist a current state and continue from its bytes in a separately launched consumer process |
| Comparator | Unchanged C352.World uninterrupted lifecycle; also compare the new session's uninterrupted execution with it |
| Text models | All five accepted C350 mean_ce seeds 350001..350005 |
| Memory models | The same three index-aligned stacks, twelve frozen models |
| Inputs | The same 120 C352 cases, 96 primary and 24 original6 stress |
| Trusted inputs | Known names/roles, operation, scope, source identity and observation time |
| Adapter | Full 256-class argmax; ASCII 48/49/50 to scalar -1/0/+1; other winners rejected without gold repair |
| Backend | Accepted reference H1/H2 bank and Coverage/Selector/Reader; no new numerical optimization |
| Training and checkpoint modification | None |

The accepted C350 valid negative and C352 bounded PASS remain unchanged. C351 is
DEFERRED UNEXECUTED / NOT JUDGED. Original6 does not become a new independent
language benchmark through reuse in this persistence experiment.

## Session and persistence boundary

The new reference module is `fold_lm/v05/text_memory_session.py`. It exposes
typed observation/mutation, commit, query, checkpoint and restore operations.
It uses actual predicted Writer classes, including wrong supported predictions;
targets never repair state. Known semantic operation rejections remain recorded.
Unknown runtime, numeric or malformed-output errors remain execution errors.

The checkpoint preserves the complete ChunkedMemoryState: memory/evidence
revision and evidence time, H2 storage epoch and reflected evidence clocks,
H2 aggregate W/b and factor records, hot records, tombstones and ended scopes.
Records retain factor/scope/relation, observed provenance kind and assumed=False, source identity,
provenance revision and time. Known names, frozen model fingerprints and the
fixed adapter/numerical bridge identity are also bound.

Retained observations and their index/digests are accounted for in the persisted
representation. A checkpoint may contain only evidence already observed at its
cut. Future text, expected decisions and benchmark answers are not checkpoint
inputs. Retaining or hashing raw evidence is distinct from passing that evidence
through the extractor/Writer again; no total-I/O-free claim is made.

Restoration is data-only and versioned. Unknown/missing/duplicate keys, invalid
types, nonfinite values, noncanonical representations, incompatible bindings and
invalid state relations are rejected. No pickle, arbitrary class import,
callable, request closure or live owner is deserialized.
This typed interface supports observed records only; hypothesis persistence is
outside the registered contract. Limits are 1 MiB per checkpoint, 64 retained
observations, 4096 UTF-8 bytes per raw observation, 512 bytes per source identifier,
and two distinct known names of at most 64 UTF-8 bytes each.

Existing typed constructors are used, with additional validation of H2 aggregate
semantics. The loader recomputes W/b from the H2 factor descriptors and fixed
relation registry and compares them with the stored tensors. Comparing only
bank.read with bank.full_reference would be insufficient because both can consume
the same corrupted stored aggregate. The full symbolic/numerical state remains
independently checkable from the records.

The caller must provide the expected checkpoint digest and expected model/bridge
binding. The digest comes from the separately protected checkpoint descriptor,
not an untrusted self-hash inside a payload. An older snapshot can only be rejected
as stale relative to a trusted expected identity; this is not an anti-rollback
service with an external durable latest-version registry.

Each restoration creates a fresh RequestSession owner. Old live request objects
are not persisted or silently rebound. Cross-owner rejection is checked through
actual live probes and software contracts, before Coverage/Selector/provider/
Reader or bank work. A request object is not transported between processes.
Per-session generation may restart with the new owner; no globally monotonic
cross-process generation claim is made.

## Fixed cohort and interruption points

The 120 cases retain lengths 2..5 primary and length 6 stress, English/Japanese,
both fact orders and six ordered distinct pairs from values0/1/2, with repeat names.
All five text seeds pair with all three registered memory stacks: 1800 sessions.
Each is checkpointed at all five cuts:

| Cut | State that must survive | Remaining continuation |
| --- | --- | --- |
| HOT | Uncommitted H1 records and their observed provenance | Commit, replace, retract, end scope |
| COMMITTED | H2 factors, aggregate and storage epoch | Replace, retract, end scope |
| REPLACED | Adopted new values and provenance | Retract, end scope |
| RETRACTED | Beta tombstone/MISSING behavior | End scope |
| ENDED_SCOPE | Ended project scope/OUT_OF_SCOPE behavior | Fresh current queries |

There are exactly **9000 restoration boundary cases**. Every restored case first
queries its current state and then executes the remaining suffix. Checking only
an immediate readback would not demonstrate continuation after replacement or
withdrawal. No seed, stack, length or cut is selected after observing results.

## Separate producer and consumer

The producer executes the unchanged reference and the new uninterrupted session,
and writes closed baseline and checkpoint artifacts. The executor protects those
bytes after the producer exits. A separately launched Python consumer then loads
the same frozen model inputs and reconstructs sessions from checkpoint bytes.

The acting consumer uses checkpoint state, declared future events and model
bindings. It does not use uninterrupted baseline answers or a producer prediction
cache to choose actions. Reference records are read for scoring only after the
resumed actions have completed. One consumer handles the complete checkpoint
bundle; 9000 operating-system processes are neither needed nor requested.

Neural model restoration is separate from session restoration. Reloading the
fixed model weights in the fresh consumer is required and accounted for. The
session restore operation itself must call no text or Writer model and must not
replay previous observations. New replacement observations after a cut still
require normal text extraction and Writer operations.

## Deciding criterion and classification

The C353 scientific criterion is **persistence fidelity**, not a newly selected
semantic-accuracy gate. All registered cases must be complete, with:

- New uninterrupted session parity with the unchanged C352 reference.
- Restored current state and every remaining suffix state matching their
  uninterrupted counterparts, including H1/H2 placement, all clocks/epochs,
  tombstones, ended scopes, actual operation outcomes and provenance/export.
- Matching actual current answers, coverage/suppression and numerical reference
  agreement under the unchanged 1e-10 tolerance.
- Fresh requests executing normally; foreign/stale request probes rejected before
  downstream work.
- No neural forward or previous-text semantic replay during restoration.
- Unchanged frozen model fingerprints and complete registered work accounting.

Report original C352 semantic quality separately for primary and original6 stress.
A well-formed wrong prediction must remain visible in both the original and
resumed results. Fidelity may hold while semantic accuracy fails; that outcome
must not be presented as language capability. No observation-dependent repair,
filtering, automatic retry or gate relaxation is allowed.

A complete consistent fidelity mismatch is a valid negative. Missing/corrupt
artifacts, source/runtime/protection drift, invalid receipts, malformed states,
unexpected exceptions or incomplete execution are INVALID / RETRY SAME C353.
Contract-test mutants test rejection of malformed data; they are not scientific
prediction errors. Native attempts remain retained after any outcome.

## Accounting and artifacts

The producer uses actual text extraction independently for the new session,
whereas the unchanged C352 reference shares extraction across its three stacks.
This deliberate instrumentation difference is counted, not treated as a speed
comparison. Expected text work is 4800 producer forwards/9600 rows and 3600
consumer future-observation forwards/7200 rows: 8400 forwards/16800 rows total.
Restoration itself has zero neural forwards.

The full workload has 9000 checkpoint cases and 27000 resumed state observations,
with 54000 fresh resumed query decisions. The implementation's sealed manifest
records the complete work inventory, including reference/uninterrupted work,
semantic rejections, stale/foreign probes and actual per-family forward hooks.
Downstream Writer/Selector/Reader counts may depend on real semantic rejections
and suppression; counts must reconcile with actual saved actions.
Each complete saved verification also performs 45000 snapshot-level numeric
descriptor audits and 27000 typed checkpoint aggregate decodes. Each numeric
audit checks a two-value vector against both read paths; 45000 counts snapshots,
not individual scalar comparisons. These are validation work, separate from
the producer/consumer's neural forwards and current query decisions.

Retain the six science outputs under the unique native run folder:

1. `resume-plan.json`
2. `baseline-results.json`
3. `session-checkpoints.json`
4. `prepared-components.json`
5. `resumed-results.json`
6. `validation-summary.json`

The first four are closed producer outputs and remain unchanged in the consumer.
All are inventoried by actual byte count and SHA256. The saved-only verifier reads
these artifacts and reconstructs the state/action/metric relationships without
neural model restoration, neural weight checkpoint loading or forward calls.

Report checkpoint bytes, retained raw/index/provenance bytes, frozen-model
identity/parameter storage accounting, serialization and restore durations and
continuation work with explicit boundaries. State checkpoint bytes are not total
application/model memory. Diagnostic exports and validation work remain visible.
No favorable timing/storage ratio is required for PASS. This is not a cold/warm
long-history benchmark, peak-process-memory measurement or compression claim.

## Execution and stopping boundary

The additive [execution registration](c353-execution-registration.md) binds Q1
reuse, the exact current tests, all post-Q1 source additions, direct inputs and
the supervised producer/consumer/verifier sequence. Historical 7010/shared 80 tests
are not rerun. Current test IDs/counts derive from real loaders.

Publish source with C353 PREPARED / NOT ACTIVE, independently review freshly
retrieved committed bytes, then activate through a separate mutable-control
commit only after PASS. Preserve all existing accepted source/tests/launchers,
published logs, certificates and local attempts. The unchanged versioned
dispatcher resolves the authoritative ACTIVE experiment.

After the native run, retrieve the published console evidence before judging
C353. A fidelity PASS supports retaining this narrow session API and format;
it does not automatically register another persistence diagnostic or C354.
No arbitrary-language, learned metadata, concurrency, crash/fsync durability,
distributed ownership, total-cost superiority, Gate F or production claim follows.
