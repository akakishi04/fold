# C353 acceptance: persisted typed session continuation

Accepted: 2026-12-10 Japan time.
Stage: **V5-F-SESSION-RESUME**. Revision: **C353-R0**.
Formal verdict: **ACCEPTED PASS (BOUNDED SESSION PERSISTENCE FIDELITY)**.
Scientific execution is valid. Gate F candidate = false; production adoption = false.
Next decision: retain the implemented experimental session reference and close C353.
At this acceptance there is no ACTIVE scientific experiment; C354 is NOT REGISTERED.

## Registered question and decision

The question was whether the complete current typed text-memory state could be
saved, restored in a fresh Python process and continued with the same actual
operations, state, answers and provenance, without historical text/Writer inference.
The new uninterrupted session was also compared with unchanged C352.World.

The persistence criterion passed for every registered case. All five C350 mean_ce
text seeds, three fixed memory stacks and all 120 C352 cases were retained; no
selection, additional training, semantic repair or numerical optimization was used.
Original semantic quality was reported separately from persistence fidelity.
The [preregistration](c353-session-resume-preregistration.md) and
[execution registration](c353-execution-registration.md) remain unchanged. Their
PREPARED authoring metadata is historical provenance, not current activation.

## Execution and publication identities

| Identity | Value |
| --- | --- |
| Reviewed source HEAD | `032b86ad1dbd4c1f0a3121276dffb748b8c3d46e` |
| Reviewed source tree | `b3c4d6bb5a333c8f532ef46bcd6692310a0ebc9a` |
| Scientific execution HEAD | `2e297b415bfbbd99d297666ab2a0fa6541bcff0b` |
| Scientific execution tree | `b79fcd7fc7083f148fc7c050a71431418c1c66e9` |
| Log publication HEAD | `c84ff1dddd0136efcc8e9b7644f0b86a27e4e6d1` |
| Publication tree | `a26db48776e03e3cc91f5655af3ec90afdfbd8ec` |
| Execution registration SHA256 | `e0fd53a7dd0d04c9fcea93b9bd1b8b29fe486788ebbcdad642c2507ab7e54b3c` |
| Science manifest SHA256 | `2c3d3b25f9c504389f9ab0acdbf95bc9e8ccdae2beb4f7f721c861b3a527f35c` |
| Cases SHA256 | `775a51d933a9a0aa988ad9fbbc882dc9b0b04baeb7bceb5bf4227378c7008ef9` |
| Full context SHA256; bytes | `e6c8f90212b190e2cc9f0fbfd2d2868379d3bf1b49d3b8701d06714bf7c0c1f6`; 3356293 |
| Candidate SHA256; bytes | `2ef1cedd7fb09e6da67e490cb916321fad186ac5abce7f7a94073a543c83f18b`; 230134 |
| Execution summary SHA256; bytes | `c93c19682e818e90fd27f79429f132c4c015a6ffaf68cbbae91bbfe122c53405`; 236885 |
| Final envelope SHA256; bytes | `bb431ac5fa8653af0d9816650e2695b1dcd9df97ec5fe7ed0603efb63be55dec`; 1454 |

Publication has exactly one parent, the scientific execution HEAD, and adds only
`docs/experiment-run-logs/c353/latest.log` and `latest.json`. Their Git blobs are
`49bc58122b4b59cf8bb6306e3e26eb82fe8a3e7d` and
`2dd0f6c7f0a9a6d0e36e91bc05512b3b70d725d1` respectively.
The [published log](experiment-run-logs/c353/latest.log) and
[metadata](experiment-run-logs/c353/latest.json) remain immutable evidence.

| Log representation | Bytes | SHA256 |
| --- | ---: | --- |
| Git LF, 170 lines | 261508 | `b18ccf389091b63f5fc982f3990eb47fd2c68d6ea20da9b4cd6b7f8435746017` |
| Original native CRLF | 261678 | `72ee2636a57cb68ffff2d89b65aa622b243e9eba7d3b0b433fde99fe1595bd50` |

The native log representation reconstructs to the publication metadata exactly.
All seven supervised exits are 0. Independent final uncached rereads precede its
PASS receipt; parent final rereads precede the summary/envelope and terminal
`scientific_status = "PASS"`, `run_execution_valid = true`.

## Deciding results

The 1800 sessions each supply five alternative restore cuts: HOT, COMMITTED,
REPLACED, RETRACTED and ENDED_SCOPE. Every restored case first queries its current
state and then completes the remaining lifecycle.

| Persistence criterion | Native result |
| --- | ---: |
| New uninterrupted session equals unchanged C352 reference | 1800/1800 |
| Serialized current state equals uninterrupted state | 9000/9000 |
| Restored current state and complete remaining suffix equal uninterrupted execution | 9000/9000 |
| Registered seed/stack/language/length/cut groups | 750/750, each 12/12 identical |
| Resumed state observations | 27000 complete |
| Resumed fresh query decisions | 54000/54000 semantically correct |
| Resumed stale-request probes | 36000, early rejection |
| Foreign-owner probes in restored sessions | 18000, early rejection |
| Model forwards during restore | 0 in all five families |
| New training steps / checkpoint weight writes | 0/0 |
| Frozen model fingerprints | Unchanged |

All five cuts contribute 1800 restore cases. Their remaining query totals are
18000, 14400, 10800, 7200 and 3600 respectively, summing to 54000. Every text seed
contributes 1800 restore cases and 10800 resumed decisions. The 750 groups are the
complete five lengths × two languages × five text seeds × three stacks × five cuts.
No seed, stack, cut or stratum was removed after observing results.

### Semantic quality, reported separately

| Arm and stratum | Exact trajectories | Correct fresh decisions | Correct write slots |
| --- | ---: | ---: | ---: |
| C352 reference, primary | 1440/1440 | 14400/14400 | 5760/5760 |
| C352 reference, original6 stress | 360/360 | 3600/3600 | 1440/1440 |
| New uninterrupted session, primary | 1440/1440 | 14400/14400 | 5760/5760 |
| New uninterrupted session, original6 stress | 360/360 | 3600/3600 | 1440/1440 |
| Restored suffixes, primary | 7200/7200 | 43200/43200 | 5760/5760 |
| Restored suffixes, original6 stress | 1800/1800 | 10800/10800 | 1440/1440 |

The restore cases are repeated alternatives from the same fixed 1800 sessions,
not 9000 independent language examples. Passing original6 on this fixed C352
subset does not repair C350's broader valid-negative result. C351 stays deferred.

## Actual work and retained storage

| Model family | Producer forwards / rows | Consumer forwards / rows | Restore-only forwards / rows |
| --- | ---: | ---: | ---: |
| Text | 4800/9600 | 3600/7200 | 0/0 |
| Writer | 14400/14400 | 7200/7200 | 0/0 |
| Coverage | 36000/36000 | 54000/54000 | 0/0 |
| Selector | 28800/28800 | 37800/37800 | 0/0 |
| Reader | 28800/28800 | 37800/37800 | 0/0 |

Total text work is 8400 forwards / 16800 rows / 554400 nonpadding tokens. The producer
counts both the reference's extraction shared across stacks and the new session's
independent extraction per stack. Consumer text calls process legitimate future
replacement observations; no earlier text is passed through a model at restore.
Producer fresh queries total 36000; producer stale probes total 28800. Each complete
saved verification includes 45000 snapshot-level numeric descriptor audits and
27000 typed checkpoint aggregate decodes, separately from model inference.

| Storage accounting | Bytes |
| --- | ---: |
| Sum of 9000 alternative checkpoint payloads | 16178220 |
| Retained raw UTF-8 text across those payloads | 302400 |
| Observation JSON fragments | 2077200 |
| Source-index JSON fragments | 2044620 |
| State JSON fragments | 5864400 |
| Provenance JSON fragments | 1342800 |
| Fixed-bank logical tensor bytes / JSON bytes | 496/1591 |
| Frozen models' logical state_dict tensor bytes, including buffers | 575028 |

Fragment totals overlap and must not be added as disjoint memory use. The 9000
payloads are alternative restore cases, not one application's resident state.
Logical tensor bytes exclude allocator residency, Python objects and other process
costs. Raw integrity byte reads, candidate-scan count and peak RAM/VRAM are not
measured; they are not reported as zero. There is no compression or speed advantage
criterion and no long-history performance claim.

### Timing boundaries

| Interval | Seconds |
| --- | ---: |
| Baseline/runtime/direct protection | 126.305722 |
| Current 127 native contracts, supervised | 132.492587 |
| Producer and fresh consumer, supervised | 441.110742 |
| Independent saved verifier, supervised | 139.057 |
| Producer measured computation | 136.4716759 |
| Consumer measured computation | 139.7173811 |
| Checkpoint serialization, summed | 41.296593 |
| Session restore, summed | 41.5408918 |
| Continuation suffix work, summed | 97.8878138 |
| Parent lease/cache elapsed at last reread progress | 846.329 |

These intervals overlap. Serialization is included in producer computation;
restore and suffix work are included in consumer computation. The final parent
interval is not complete launcher/reservation/publication wall time. No timing
comparison with C352 or a full-history competitor is inferred.

## Native execution validity and evidence reuse

Current native tests are 127 in four fresh workers: unchanged C352 science 30,
new session 30, C353 scientific evidence 27 and executor 40. The ordered test-ID
digest is `798fb6e4f6ad9953706db51f87f34dfec240a619ef1af6f68f5e9c332dae4db7`;
plan SHA256 is `ce95d8a0f573c77a072ce5b10b6c79fc7fd4352373ed5dacd255be5eb37da60b`.
All current contracts completed successfully. The native executor checks exact
planned/started/success IDs with zero failure/error/skip/expected-failure/
unexpected-success categories. Q1's 7010 historical / 251 module and 80 shared / 4
module tests are accepted evidence reused without execution here.

The accepted Q1 certificate remains 4509070 canonical bytes, SHA256
`c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5`.
Its native invocation is `ddf81e1d1df34ab71fda7be17e700a4275839ad0`.
C352's accepted summary/envelope are reconstructed from pinned tracked publication
records. C353 does not reopen the C352 run archive or rerun qualification/training;
its registered new reference-comparator work is explicitly counted above.

The executed source closure is 2465 files: 2128 frozen, 334 controls and 3 original
unqualified C352 files. All 2114 Q1 frozen descriptors remain exact; the post-Q1
frozen difference is the declared 14 additions, with 17 explicit consumer pins.
Every noncontrol blob matches the independently reviewed source. The complete
native context reconstructs to its published digest, including source descriptors,
direct inputs, runtime and accepted parent identity.

Runtime identity is
`15505b4d87633de82fafdb0889f50bed498031308e74a3fbbdd8f5e007af9122`, matching Q1:
Windows/Python 3.13.15/Torch 2.10.0+cu130/NumPy 2.3.5, intra-op threads 2, default dtype
float32; text/bank use explicit float64 and learned memory models float32.
Runtime inventory contains 18920 logical descriptors / 18919 unique paths because
the executable is listed twice. The same nine direct inputs total 8945459 bytes.
Both producer and consumer load five text and twelve memory models from five
bundles, validate all ten C350 text states, and perform zero forwards during loading.

Prepare and resume use separate supervised launches and distinct bound tokens.
Producer receipt SHA256 is
`cbb3ef9848730075148fbe8f3e25dc04e2a81dccf95416288beccb627ac4fe73`;
consumer receipt SHA256 is
`0fba5dba680c16348b09fcf9599236b6be11df7c51ee02cfb90031a6d84e9758`.
Prepared outputs are closed/protected before consumer launch and stay unchanged.
The saved-only verifier reports zero model forwards. Both native lock probes PASS.
Its final uncached reread covers 21416 files / 3915002216 unique bytes; the parent
adds verifier receipt/log and rereads 21418 files / 3915005173 unique bytes before
valid finalization. Repeated reference-byte totals are not additional unique data.

## Retained artifacts and independent acceptance review

Retain the entire native folder
`runs/c353-session-resume-9870a9a98b1a4f849d1b6834b9c3909b/`, including context,
attempt marker, current-test plan/evidence/receipts/logs, prepare/resume proofs,
candidate, independent-verifier record/log, final summary and envelope.

| Scientific output | Bytes | SHA256 |
| --- | ---: | --- |
| resume-plan.json | 18104 | `2c3d3b25f9c504389f9ab0acdbf95bc9e8ccdae2beb4f7f721c861b3a527f35c` |
| baseline-results.json | 49464885 | `e9380c1b6588faa0531778233acd357e17c671339fa276b8e53394717ce40dd2` |
| session-checkpoints.json | 26207872 | `c7d41e0611ccc7dcd2f902da90c48bdf9b9188c469a382f0a854780b805a0fc5` |
| prepared-components.json | 31461 | `9e234f70eed3b86e1fd9c38266d623cf6d678860feb2908a9e6b508c924fd738` |
| resumed-results.json | 71782792 | `3409b2f3ea74965d13d77450c13415663221c00b031de3fe7e7681c84cdf2c86` |
| validation-summary.json | 209460 | `d38ffeac96b7f961eb598b529ce2bd0e1e11de073dcc8eb8544a483c6c517b66` |

The six outputs total 147714574 bytes. These include diagnostic/reference records
and must not be described as model or live-session memory. Raw run outputs and
weights remain local; only console evidence and publication metadata are mirrored.

| Independent acceptance audit | SHA256 |
| --- | --- |
| Publication, receipts, candidate and envelope | `0f432bace12b4511450da8aa15c383225efa8ab29e76ac0f1bb0d123cecb6733` |
| Runtime, source, direct inputs and lease totals | `d984ecdf5dc94c8e1be3671b627ff9a2170d7e20dbc0c6fcff9c00446f4f59c2` |
| Scientific arithmetic, scope and next decision | `bc7bdcf9b838f5c3f0a057b674368aaa9ef2da488183035a7c154070f2fb3a72` |

Remote reviewers reconstruct the public evidence and verify arithmetic, source
identity and native receipt bindings. They do not independently rehash the user's
runtime binaries/model tensors or replay the four raw local science outputs.
The plan and validation summary reconstruct exactly from published information.
All four module receipts, both scientific receipts, their six child logs and the
candidate/envelope reconstruct to their published hashes. The verifier receipt
reconstructs fully; its log has no separately published hash, so that log's CRLF
span is checked against the native stream format and the exact parent-only
two-file/2957-byte delta, not against an independent standalone hash. Those
native checks remain bound to the reviewed execution source, protected reads,
saved-verifier completion and public output descriptors. Acceptance review runs
no models, historical science or new scientific cohort.

## Accepted reference contract and stopping decision

Retain `fold_lm/v05/text_memory_session.py` as the bounded experimental reference.
Its supported operations are typed observation, commit, retraction, scope end,
query, canonical checkpoint and restoration under trusted expected identity.
It preserves complete current H1/H2 state, clocks, factor/provenance records,
tombstones, ended scopes, known names, fixed model/adapter/bridge bindings and
retained raw observations/index. H2 aggregates are checked against factor records.

The contract remains two known roles, fixed namespace/scope semantics and the
registered frozen models. Operation/source/time metadata is trusted. Hypothesis
persistence and arbitrary-language/learned-metadata expansion were not tested.
The caller supplies an external expected checkpoint digest and binding. Restore
creates a fresh in-process RequestSession owner; no live lease is transported
between processes and no durable latest-version/anti-rollback service is claimed.

This PASS establishes registered session persistence fidelity. It does not
establish crash/fsync durability, concurrency, distributed ownership, long-history
cost advantage, production adoption, general language capability or Gate F.
C350's valid negative, C352's bounded PASS and C351's deferred status stay fixed.

Integrate this accepted reference contract into README/handoff/readiness and close
the C353 validation series. Do not automatically repeat the saturated endpoint,
register C354, rerun C353/Q1 or delete retained attempts. A later development step
must name a concrete new application contract or design decision before adding
another experiment; C224..C230 already covered earlier cost/replay comparisons.

Acceptance changes only three existing mutable controls and this new acceptance
document. All existing noncontrol blobs, publication logs and accepted registrations
remain unchanged. This new noncontrol path is a post-run addition: any future Q1
consumer must explicitly pin it in its own addition set. Never widen the accepted
C353 registration or describe the later acceptance tree as its invocation tree.
