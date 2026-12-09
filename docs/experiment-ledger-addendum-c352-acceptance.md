# C352 acceptance: frozen text binding into correctable memory

Accepted: 2026-12-09 Japan time.
Stage: **V5-F-TEXT-MEMORY-CONNECTION**. Revision: **C352-R0**.
Formal verdict: **ACCEPTED PASS (BOUNDED FROZEN TEXT-TO-MEMORY PILOT)**.
Scientific execution is valid. Gate F candidate = false; production adoption = false.
Next decision: retain a documented experimental reference and close this pilot.
There is no ACTIVE scientific experiment; C353 is NOT REGISTERED.

## Registered question and decision

The fixed question was whether all five frozen C350 ordinary-CE models can supply
values from the registered raw two-fact text to the same frozen Writer/memory
backend used by the oracle-descriptor reference, while preserving the registered
memory lifecycle. The only changed input between arms is the semantic scalar
derived from text. Namespace role, operation, scope, source identity and time are
trusted inputs. No new training or correct-answer repair is introduced.

The criterion required exact oracle behavior across all cases and exact candidate
behavior across every primary trajectory. Original6 candidate stress was reported
separately. Both required conditions passed; all registered stress trajectories
also passed. The [scientific design](c352-text-memory-connection-design.md) and
[execution registration](c352-execution-registration.md) are unchanged.
Their PREPARED authoring metadata is historical provenance, not current activation.

## Execution and publication identities

| Identity | Value |
| --- | --- |
| Reviewed source HEAD | `12b3509ead504f142c587ecc3da8b1df21881e61` |
| Reviewed source tree | `41af0a67f8494784003f992d259d0f9691200ee3` |
| Scientific execution HEAD | `e9de96d7eba43ee8057c3c6427b34b82fd4641ce` |
| Scientific execution tree | `74ba43fbd9f306b4e00d922b35e57bbf736ef931` |
| Log publication HEAD | `ee1e83e2df66ee8a2242f0172f85bfe0ae203a75` |
| Publication tree | `9290907dce0b542b2a760105fb401e94bad6e410` |
| Registration SHA256 | `93dbc874069112a0153540bc9010e43bb3070b295f4262165ce16eb627e8958a` |
| Science manifest SHA256 | `31d40d49953318289bca73a82b8d426f28754b5dd6e406e2b7222b90e6af3b01` |
| Cases SHA256 | `775a51d933a9a0aa988ad9fbbc882dc9b0b04baeb7bceb5bf4227378c7008ef9` |
| Full context SHA256; bytes | `8d7c03ca5f11bf0a57e08337c5fdf6f82f2609911dbb7a63605791101f280407`; 3350435 |
| Candidate SHA256; bytes | `842c702038d0cdf1019dfe80eae1c25ba9b1be0f2847d6b5ae71cfc9964e95b9`; 41090 |
| Execution summary SHA256; bytes | `b18a0c0002f7105e8dfcc6e90a04c4eef804623bab1922e9f295b421d712ed1c`; 45608 |
| Final envelope SHA256; bytes | `290ab25e45675e157c02ca4670207ffd0c364b61220951e213cde119311ed0eb`; 1461 |

Publication has exactly one parent, the scientific execution HEAD, and adds only
`docs/experiment-run-logs/c352/latest.log` and `latest.json`. Their Git blobs are
`19f37a16570a5224cdfadb9fa9df3ed1ae24f3d2` and
`571f4bcc0dde0239472a7060799c3ac2995011c6` respectively.
The [published log](experiment-run-logs/c352/latest.log) is the remote evidence;
[publication metadata](experiment-run-logs/c352/latest.json) identifies execution.

| Log representation | Bytes | SHA256 |
| --- | ---: | --- |
| Git LF, 88 lines | 63355 | `ea0e0abfaa3322354bd3d60c30be8020cd1e376233f2ed299162c0816599585e` |
| Original native CRLF | 63443 | `06cf0a4d4a95058faf30e86bd98139773a0947afae373e2e09475c7ad9120f00` |

Independent reconstruction matches the metadata bytes and digest exactly.
All four supervised child exits are 0. The final sequence is independent uncached
reread, saved-verifier PASS, parent uncached reread, summary, envelope, terminal
`scientific_status = "PASS"` and `run_execution_valid = true`.

## Current tests and accepted evidence reuse

| Evidence | Tests | Modules | Attribution |
| --- | ---: | ---: | --- |
| Current C352 science contracts | 30 | 1 | Newly executed native worker |
| Current C352 executor contracts | 29 | 1 | Newly executed native worker |
| Q1 historical C350 software plan | 7010 | 251 | Accepted evidence reused; not reexecuted |
| Q1 shared verification contracts | 80 | 4 | Accepted evidence reused; not reexecuted |

For all 59 current tests, ordered planned/started/success IDs agree, with zero
failures, errors, skips, expected failures or unexpected successes. The IDs digest
is `3b72b24e928bc28e2040d01fe901cf0529c3bcc7f94c70e80d4f6578e1ae0fb7`.
Plan SHA256 is `882ac861231ae3829c9734b343802a8e791b4c2de33a3909188cc6197475d863`;
current evidence SHA256 is `b27c8bf9065f54dcc4eaadf7eeb7cc02b148b8f31776818d2ab68efed2f85d1b`.
Both current module receipts and child logs reconstruct to their published hashes.
Removing exactly 16 parent heartbeat records restores the original child streams.
Do not report 7149 freshly executed tests.

The accepted Q1 certificate is 4509070 canonical bytes, SHA256
`c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5`, retained at
`runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json`.
Its invocation was `ddf81e1d1df34ab71fda7be17e700a4275839ad0`, publication
`8c1eddf87835877e32febc18376dd4d6f823fea3`. C352 did not rerun qualification,
historical C350 training or the deferred C351 diagnostic.

## Source, runtime and input boundary

The executed source closure has **2453 files**: 2118 frozen, 332 controls and
3 original unqualified C352 consumer files. All Q1 frozen 2114 files and the
original 3 consumer files are unchanged. Exactly 4 preregistered additions were
present: executor, launcher, executor tests and execution registration.
Every noncontrol blob from the independently reviewed source to the invocation
matches; the complete native context reconstructs to its published SHA256.

| Native descriptor group | SHA256 |
| --- | --- |
| Frozen source | `c59eeed520a91c0df6cee6c9279e11bbe1dd437242e638b7965cd6ccaca81cfe` |
| Mutable controls | `cc36a0babdb1154f4d953dec95d073103f50de54578f45138ff1a4ba145cea52` |
| Unqualified consumer | `9a007292e23955b49051e3d1ab738935710134b90121112eb51252cb69f75485` |
| Full tracked blob map / loader source closure | `ad266e088d608d948cb917b7aad8cfaed1c4b32f73486562cb8fcb4352a27b87` |
| Qualified runtime identity | `15505b4d87633de82fafdb0889f50bed498031308e74a3fbbdd8f5e007af9122` |

Native runtime: Windows/Python 3.13.15/Torch 2.10.0+cu130/NumPy 2.3.5, CPU,
intra-op threads 2, default dtype float32 and inter-op threads 24. Explicit text
models and numerical banks use float64; learned memory models use float32.
Runtime identity and full inventory match Q1. Its 18920 logical descriptors map
to 18919 unique paths: the Python executable is listed under two labels.

The **9 direct scientific inputs total 8945459 bytes**, excluding the certificate.
Three C350 files (summary, trained models, training traces) match Q1's accepted
input records. Six newly consumed memory-side files (C216..C219 checkpoint bundles,
C219 summary and C223 summary) match accepted parent hashes and sizes. Exact paths
and digests are retained in the execution summary/registration. Public parent
summary bytes were also reconstructed. Q1 did not previously attest these six
as its own direct inputs; C352 checks them afresh.

Loader receipts account for 5 bundles, all 10 C350 states checked, 5 selected
mean_ce models restored and all 12 memory models restored, with restoration
forwards 0 and parent science reruns 0. Protected loader code uses CPU,
`weights_only=True`, strict state loading and fixed seeds/config/fingerprints.
Text input/output contracts are [2,64]/[2,256]; Writer output is [1,6].

| Protected closure | Unique files | Unique bytes |
| --- | ---: | ---: |
| Certificate + source + runtime + direct inputs | 21382 | 3763041503 |
| Independent verifier final reread | 21397 | 3787866039 |
| Parent final reread | 21399 | 3787869276 |

Base-to-independent increments are context 3350435, candidate 41090, current-test
files 34502 and science files 21398509 bytes. The parent's additional independent
receipt/log are 550 + 2687 bytes. Counts, native stream bytes, reference bytes
(exactly twice stream bytes), duplicate references and cache hits all reconcile.
Both native lock probes report compatible reads, denied writes/deletes and release
after close. The saved-only verifier uses **0 model forwards** and confirms
saved reconstruction. Its receipt SHA256 is
`264746039b749e47cc6dc09098a3cbac4a96678ff51eccac52301af26f351236`.

## Deciding metrics and work

| Arm / stratum | Exact trajectories | Correct fresh decisions | Rejected writes |
| --- | ---: | ---: | ---: |
| Oracle / primary | 288/288 | 2880/2880 | 0 |
| Mean CE / primary | 1440/1440 | 14400/14400 | 0 |
| Oracle / original6 stress | 72/72 | 720/720 | 0 |
| Mean CE / original6 stress | 360/360 | 3600/3600 | 0 |
| Total | 2160/2160 | 21600/21600 | 0 |

Every one of 180 seed/stack/language/length/arm cells has exact trajectories 12/12
and correct decisions 120/120. Each of the five candidate seeds has primary 288/288
and stress 72/72. The exact trajectory criterion additionally requires all four
adopted Writer classes, all eight stale-request rejections, numerical reference
agreement and observed provenance/export consistency. An aggregate average hides
no failing cell here.

| Measured model forwards | Calls | Rows |
| --- | ---: | ---: |
| Text | 1200 | 2400 |
| Writer | 8640 | 8640 |
| Coverage | 21600 | 21600 |
| Selector | 17280 | 17280 |
| Reader | 17280 | 17280 |

Each trajectory has 8 readable fresh decisions and 2 beta suppressions: MISSING
after retraction and OUT_OF_SCOPE after scope end. These suppressions explain the
4320 fewer Selector/Reader calls. All 17280 stale requests reject before downstream
work. Text nonpadding tokens are 79200. Text forwards outside writes, new training
steps and frozen-model modifications are 0. Warm raw replay bytes = 0 applies to
this registered query path, not all filesystem I/O or a long-history benchmark.

## Fixed reference interface

| Boundary | Accepted experimental contract |
| --- | --- |
| Observation | Raw two-fact text; two externally known names in alpha/beta order; source identity |
| Trusted fields | Namespace role, operation kind, global/project scope, source identity, observation time |
| Extraction | Initial and replacement write boundaries only; both names in a two-row batch; 64-slot UTF-8 BOS/PAD/EOS encoding; full 256-class argmax |
| Adapter | ASCII 48/49/50 -> semantic scalar -1/0/+1; other winners rejected, including digit 3; no gold repair |
| Models | All C350 mean_ce seeds 350001..350005; 3 fixed index-aligned Writer/Coverage/Selector/Reader stacks, 12 memory models |
| Supported fixture | Repeated a/b or 甲/乙 names; values 0/1/2; both fact orders; lengths 2..5 primary and 6 stress |
| Memory sequence | HOT -> COMMITTED -> REPLACED -> beta RETRACTED/MISSING -> project ENDED_SCOPE/OUT_OF_SCOPE |
| Query path | Actual adopted Writer classes populate memory; later Coverage/Selector/Reader and numeric-bank queries use that state |
| Adoption level | Documented experimental reference; no production deployment or Gate F promotion |

The main supported claim is an actual connection: frozen text predictions drive
the frozen Writer's actions and the correctable memory lifecycle, with no new
training. The operation selection and metadata remain externally supplied.
This is not a general natural-language MemoryOp parser or arbitrary entity discovery.
The three fixed stacks do not cover all 81 memory seed combinations.

## Relationship to C350 and confounds

At each length and text seed, C352 has **48 unique extraction prompts**, each
presented twice across initial/replacement observations (96 presentations).
They are a strict subset of C350's **864 normal prompts per length, seed and arm**.
The subset ratio is `(1/3 entity pairs) x (6/12 ordered distinct value pairs)
x (1/3 name profiles) = 1/18`; both languages, fact orders and queried roles remain.
Only repeat names and values 0..2 are used. C350 also has additional entity pairs,
shared-prefix/shared-suffix names and value 3. The published audit enumerated the
actual parent and child renderers and confirmed exact prompt containment.

Thus 2160 trajectories are structured fixture/model repetitions, not 2160
independent novel language examples. The original6 stress PASS is a connection
result in this subdomain; it does not rerun or recover C350's full local/ablation/
nonregression/strict-improvement gates. C350 remains ACCEPTED VALID NEGATIVE.
For original6, even the value partition named TRAIN had zero fitting exposure in
C350. That fact does not make C352 an independent benchmark after C350 evaluation.
This comparison cannot identify which excluded value/entity/profile caused the
broader failures. No new optimizer/capacity/generalization cause is inferred.

There is no representative long-history workload or matched full-history baseline,
no complete raw-text/index/provenance/state/peak-memory cost comparison, no measured
cost superiority, no free-form operation/scope learning and no production adoption.
Gate F remains NOT PASSED; C351 remains DEFERRED UNEXECUTED / NOT JUDGED.

## Measured timing scopes

| Measured interval | Seconds | Scope |
| --- | ---: | --- |
| Baseline/runtime/direct protection | 230.037376 | Current integrity/protection work |
| Current C352 contracts | 57.592952 | Two native test modules, including supervision |
| Frozen connection phase | 52.511400 | Science subprocess phase |
| Science worker computation | 42.274140 | Inner science worker; nested in preceding phase |
| Independent saved verifier worker | 54.810528 | Saved verification and its checks |
| Independent verifier supervised process | 65.433 | Includes worker startup/cleanup; overlaps preceding row |
| Parent cache/lease elapsed at final-reread progress | 411.528 | Measured protection interval, about 6 min 51.5 s |

Nested intervals must not be added as disjoint work. The final-reread elapsed
interval excludes preflight/publication and is not the complete launcher wall time.
The initial Q1 qualification's 6262.397-second cache/lease lifetime covered a
different workload, including historical tests. C352 demonstrates explicit reuse
of those 7090 test results; this is not a controlled speedup ratio.

## Retained artifacts and independent review limits

Retain the complete local run folder
`runs/c352-text-memory-connection-302c55158759447ab6e78c7d4a956789/`, including all
contexts, receipts/logs, current-test evidence, candidate, summary and envelope.
The five scientific outputs are:

| File | Bytes | SHA256 |
| --- | ---: | --- |
| `connection-plan.json` | 18155 | `31d40d49953318289bca73a82b8d426f28754b5dd6e406e2b7222b90e6af3b01` |
| `text-bindings.json` | 379442 | `771600bf2a95ce6225d7c52bb8cb5179c4e0ad00d8dbc83de729362b8ae4b3f3` |
| `lifecycle-results.json` | 20931770 | `2b50c61a2eb3f5ddf26108d105537cfe5127d6dae0d3458606c72392e6cff360` |
| `component-fingerprints.json` | 2934 | `c4a45416682cdf05ec66969e0e3bc7cd0d8af0e8d9c48603cb21cfaece620a4e` |
| `validation-summary.json` | 31200 | `255c1f7969988cc2d49faf96e7ca5e245d2f507a82ad73e763fee1367af45ccd` |

Their total 21363501 serialized bytes is output size, not total memory footprint.
The plan and validation-summary bytes were reconstructed directly. Text bindings,
lifecycle results and component fingerprints remain native-local; their descriptor
bindings and saved-verifier attestations were checked, not independently replayed
from raw remote copies. Runtime binaries and checkpoint tensors were not downloaded
and rehashed remotely. Native byte/lease checks are attested by protected executed
source and the published completion records.

The independent verifier log has a reproducible derived CRLF SHA256
`cd9402a0f2fd8359d908e6066fd9637f9b4bcc58b28b88e280180700ac49ce16` but no separately
published expected standalone digest. Its receipt is bound by the exact final
envelope; the log completion marker and the 3237-byte receipt/log closure increment
are independently consistent. This distinction is preserved in acceptance.

| Independent acceptance review | SHA256 |
| --- | --- |
| Publication, receipts, candidate and envelope reconstruction | `4902d1c0c36561dcf86a59f48cfc0a3b44d772eb12a7f14313e2d581969978dc` |
| Runtime, source, direct inputs and lease reconciliation | `44c1930b7aa10232b1dbbfee10378e24534fbe1650766353fa00b3f583509eb6` |
| Scientific arithmetic, parent-task scope and closure decision | `468a20f1f6209aa32d132674b5dcd6964fdc6e642a5ee627749a6f3cb2783a3b` |

All three reviews passed with no blocker. They independently reconstructed public
records/source and scientific arithmetic. No test bodies, model restoration,
training, qualification or scientific forward were rerun during acceptance.
Intermediate reviewer receipts are content-addressed above; original scientific
evidence remains in the native outputs and immutable publication.

## Earlier preflight skip and guarded metadata repair

The first invocation at the same execution HEAD stopped before claim with a
source-byte/blob mismatch on `docs/verification-run-logs/c350-baseline/latest.json`.
It reported C352_PREFLIGHT_FAILED, scientific_executed=False and
execution_log_publish_attempted=False. This was an operational skip, not a
scientific negative or a claimed C352 run.

The strict source check accepts exact Git bytes or uniform CRLF. A reproduced
Windows publisher shape mixes internal CRLF with a final literal LF, which Git
normalization can treat as clean but that check rejects. The guarded recovery
required exact branch/HEAD/index blob/clean tracked state and exact equality after
CRLF normalization, backed up the original bytes under ignored runs/, then
restored only that metadata file to the committed LF bytes and refreshed its
index state. The verifier, source pins, Git settings, certificate and scientific
conditions were not changed. The failed native bytes were not independently
captured; do not claim the reproduced mixed-byte digest was observed on the user machine.

The successful native context reconstructs only with that metadata represented
as LF, binding its post-repair bytes. The other new source/control files and Q1
log match their permitted native CRLF representations. No second qualification
or historical scientific rerun was required or performed.

## Closure, concrete integration and future decision boundary

The user-approved post-C350 priorities are complete: a qualified reusable evidence
boundary and a bounded frozen text-to-memory connection. Integrate the reference
interface, supported scope, output identities and limitations recorded above into
the authoritative handoff and README, then close this pilot. Current exact scores
are at their ceiling in every cell. Repeating this cohort, or changing loss solely
to improve this same endpoint, has no useful decision value.

Future research is reopened only for a named decision:

| Decision | Required preparation before a new experiment |
| --- | --- |
| Carry the memory route into an application-scale evaluation | Representative workload; matched full-history baseline; raw text/index/provenance/state accounting; timing boundary; prospective decision threshold |
| Replace trusted metadata with learned extraction | Defined application need for names/operations/scope; independent evaluation inputs; separate extraction, lifecycle and numerical criteria |
| Widen the supported input contract | Concrete wider scope; all existing regression domains retained; prospective tests without favorable seed or failed-coordinate selection |

These are reopening criteria, not a C353 registration or an instruction to train.
C351 remains deferred and its number remains reserved. Gate F remains NOT PASSED.
There is no next scientific execution command. The no-ACTIVE handoff makes the
unchanged dispatcher skip before logging or publication; keep all attempt markers.

This acceptance modifies README, handoff and verification readiness, and adds this
document. Every pre-existing noncontrol blob and original log stays unchanged.
This new document is a noncontrol source-tree addition under the existing boundary;
it was not part of the accepted C352 invocation. Any future consumer must explicitly
declare and pin it together with the four original C352 additions and its own delta.
Do not weaken Q1/source checks or retrofit the C352 registration to accept a later tree.
Main integration preserves its seven pre-existing additional files and receives the
same acceptance documents plus the already-published C352 log blobs.
