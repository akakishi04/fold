# C354 acceptance — bounded command selector valid negative

Accepted: 2026-12-10 Japan time.
Stage: **V5-F-TEXT-MEMORY-COMMANDS**. Experiment: **C354-v5f-text-memory-commands**.
Revision: **C354-R0**.

## Formal verdict and decision

**C354 — ACCEPTED VALID NEGATIVE.** The native execution is valid, and the fixed
scientific gate is FAIL. This is not an execution recovery or a reason to rerun
the same registered fit. Close the flat five-class command-selector pilot and
retain the explicitly typed operation interface as the experimental reference.
Keep the learned selector and its failed evidence for research; do not promote it
to authoritative operation selection. No production behavior is changed.

C353/C352 remain ACCEPTED PASS in their bounded scopes. C350 remains ACCEPTED
VALID NEGATIVE. C351 remains DEFERRED UNEXECUTED / NOT JUDGED. **Gate F remains
NOT PASSED. C355 is NOT REGISTERED.** There is no ACTIVE scientific experiment
after this acceptance.

The immutable [preregistration](c354-text-memory-commands-preregistration.md),
[execution registration](c354-execution-registration.md), [console log](experiment-run-logs/c354/latest.log)
and [publication metadata](experiment-run-logs/c354/latest.json) retain their original bytes.

## Exact evidence identities

| Item | Identity |
| --- | --- |
| Independently reviewed source | `a4156bad81e9a1aa1c4bbaccad4130e671694f68` |
| Scientific execution HEAD | `64dac3f830a3d741f52554a90f7e84a621018dfe` |
| Log publication; sole parent is execution HEAD | `dace265c962764d72a2fb6bce7765218262e5c9c` |
| Execution tree | `44c3191773f3c6b8898d1eafdb350f699c472cc9` |
| Execution registration SHA256 | `62845a3716cabb5e664c1e028e67ef6aab9cda71ca78cd156ecd6cf9d5402d7d` |
| Execution summary SHA256 | `19f04f4ac6001fe95de9c0c5b74c745df07e4c485a7b3d13703d9be53cd223c7` |
| Scientific validation-summary SHA256 | `78e4d8c353c77df3432324d55fffd686be64c784339385fb9b5b5f5d53e6a562` |
| Candidate SHA256 | `578e40aa24b8b86841eaa7de0932e9a3896836cda17e680ef9812eae5f18f523` |
| Final envelope SHA256 | `91ab77ff7795c66de317f67e8087db3bcb5c9e51e4c5a4e85e149beaddcd9e59` |
| Context SHA256 | `b61c4e31ee088b99e799105442ad1a0a883c3988460f9641be6bb2923d670b60` |

The publication adds exactly the two C354 log files. Its Git LF log is 129867
bytes, SHA256 `b05b535268b3dc1928f31f277db4fb44e04b7b0152c86ee167392f1230c35c6e`.
Uniform CRLF reconstruction matches the native 130161 bytes and metadata SHA256
`a331f846a1da3f34f2477995132e474f57099ed12db67c0f9ff9d1e724ff334f`.
The terminal records are scientific_status=FAIL and run_execution_valid=true.

## Deciding scientific measurements

| Selector seed | TRAIN | HOLDOUT | Runtime command decisions | Complete candidate/oracle trajectories |
| --- | ---: | ---: | ---: | ---: |
| 354001 | 64/64 | 62/64 | 2760/2880 | 270/360 |
| 354002 | 64/64 | 62/64 | 2700/2880 | 180/360 |
| 354003 | 64/64 | 64/64 | 2880/2880 | 360/360 |
| 354004 | 64/64 | 64/64 | 2880/2880 | 360/360 |
| 354005 | 64/64 | 62/64 | 2700/2880 | 180/360 |

All 320 TRAIN decisions are correct. HOLDOUT is **314/320 (98.125%)**; only
**2/5 seeds** achieve the required 64/64. The class-average HOLDOUT accuracy is
94.9167%, reported descriptively rather than substituted for the registered gate.
All six held-out errors are English: EN 154/160, JA 160/160. Five are affirmative
DO instructions and one is NEGATED; QUOTED and QUESTION are each 80/80.

| True command class | HOLDOUT correct | Wrong prediction counts |
| --- | ---: | --- |
| ASSERT | 17/20 | REPLACE 2; NOOP 1 |
| REPLACE | 18/20 | ASSERT 1; NOOP 1 |
| RETRACT | 20/20 | None |
| END_SCOPE | 20/20 | None |
| NOOP | 239/240 | REPLACE 1 |

These are six seed-by-command errors, not six identified distinct command strings.
The public summary contains confusion matrices and aggregates, not per-row logits;
this acceptance does not guess exact misclassified text or an internal cause.

| Registered criterion or diagnostic | Candidate | Oracle-kind comparator |
| --- | ---: | ---: |
| Runtime command choices | 13920/14400 (96.6667%) | 14400/14400 |
| Complete state/action/answer/provenance trajectories | 1350/1800 (75%) | Reference |
| Matching post-step states / operations / answer-probe records | 13140/16200 for each | Reference |
| Fresh query decisions | 28530/32400 (88.0556%) | 32400/32400 |
| Primary exact semantic trajectories | 1080/1440 | 1440/1440 |
| Original6 stress exact semantic trajectories | 270/360 | 360/360 |
| Primary fresh decisions | 22824/25920 | 25920/25920 |
| Original6 stress fresh decisions | 5706/6480 | 6480/6480 |
| Wrong mutating proposals on true NOOP | 30/7200 | 0/7200 |
| Applied MemoryOps during true NOOP | 0 | 0 |
| Downstream forwards during true NOOP dispatch | 90 | 0 |
| Actual-generation request guard trajectories | 1800/1800 | 1800/1800 |

The 150 registered seed/stack/language/length groups contain 12 trajectories each.
There are 105 groups with 12/12 equality, 15 with 6/12 and 30 with 0/12. All Japanese
groups are exact in this cohort; that is not a general Japanese-language claim.
The candidate has 32400 lease probes, split 17700 stale and 14700 current; the
oracle has 32400 probes, split 18000 stale and 14400 current. Both guard checks use actual generation changes, so a correct
freshness guard can coexist with a scientifically wrong command/state.

Only freshness_guards passes. The five failed criteria are all-seed heldout
correctness, all-runtime command correctness, full trajectory parity, zero false
mutation proposals on NOOP, and zero downstream forwards on NOOP. No threshold,
cohort, seed selection, checkpoint choice or scientific condition is changed.

## What the NOOP measurements mean

`noop_actual_mutations` counts adopted MemoryOps, not every observable session
change. Direct heldout evaluation records one NOOP-to-REPLACE error. Runtime
aggregates separately record thirty false mutating proposals and 90 downstream
calls; they do not publish a runtime confusion matrix. The executed dispatch
allows at most three downstream calls per false-NOOP dispatch: one value extractor
and two Writers for ASSERT/REPLACE, and zero for RETRACT/END_SCOPE. Thus 90 calls
across 30 false proposals implies that all thirty entered `observe()`, with thirty
extractor and sixty Writer calls. This is an inference from source and aggregates.
The reviewed C353 `observe()` retains the offered observation, rebuilds its source
index, updates work counters and publishes a generation even when both proposed
writes are semantically rejected. The same source/aggregate inference therefore
implies observation/index/generation effects for these thirty wrong dispatches.
Zero adopted MemoryOps is not evidence of an unchanged checkpoint or valid old
request lease. The native per-step raw trajectory file was not independently
inspected, and exact runtime prediction classes/texts are not asserted here.

The fixed schedule assigns each of the 24 NOOP strings per language to one of
four lifecycle positions. It covers all 64 heldout strings but does not test
every NOOP string in every lifecycle state. The observed absence of adopted
factor mutations cannot be generalized to arbitrary state/command combinations.
Correctly predicted NOOP remains checked for a complete unchanged snapshot and
zero downstream inference by the saved evidence validator.

## Interpretation and retained interface

The five-class model fits the authored TRAIN set but is not reliable enough on
known-phrase/known-frame heldout compositions to replace the trusted operation
kind. A small number of command errors propagates through later state, provenance
and answers, which is why a 98.125% command score coexists with 75% complete paths.
The independent oracle-kind arm is exact on the same frozen value/memory cohort.
This localizes the newly observed integration deficit to the new command-choice
path, without claiming a particular representation, capacity or optimizer defect.

Preserve the C352/C353 typed reference: caller-authorized operation, known two-role
namespace, source/time/scope metadata, unchanged value prompts, frozen models,
correctable memory and persistence semantics. The learned selector remains an
experimental failed candidate. It is not installed as an automatic mutation
authority, and C354 does not weaken the reference's explicit operation contract.

No general-language, unseen-verb, arbitrary-name, automatic metadata/authorization,
command-adapter persistence, long-history cost, compression/speed advantage,
production-adoption or Gate F claim follows. The cases reuse a small command
fixture across 5 seed pairs and 3 memory stacks; 1800 paths are not 1800 independent
language samples. The original6 subset does not reverse C350's broader negative.

## Native execution validity and protection

All **246 current tests in 8 modules** pass, with exact planned/started/successful
ID sequences and no failures, errors, skips, expected failures or unexpected
successes. Their ordered ID SHA256 is
`fa25c70b0436c16d2bfa148431a540e74a860c45e67a34c55b2ec804435223cf`.
The accepted 7010 historical and 80 shared tests are reused without reexecution.
All ten supervised processes exit 0: eight current modules, one scientific worker
and one fresh saved-only verifier. Both native read-lock probes pass.

The execution closure has 2482 files: 2143 frozen, 336 mutable controls and three
original unqualified consumer files. Its 29 explicit post-Q1 additions and 32 pins
cover the declared new consumer. All 2114 Q1 frozen anchors and 2132 pre-C354
noncontrol blobs remain protected. Exact native source descriptors reconstruct
under the unchanged uniform LF/CRLF policy; Linux raw bytes are not substituted
for native evidence. The complete 3362099-byte context matches its published hash.

Q1 runtime identity remains
`15505b4d87633de82fafdb0889f50bed498031308e74a3fbbdd8f5e007af9122`, with 18920 logical
file descriptors and 18919 unique paths. The same nine direct scientific inputs
total 8945459 bytes. The loader opens five bundles, validates ten text states,
loads five text and twelve memory models, and performs zero forwards or parent
scientific reruns. All seventeen inherited model fingerprints remain unchanged.
Fifteen new selector instances comprise five initial audits, five training models
and five final-state replay models. Exactly five new owners/optimizers perform
2000 updates, 128000 row presentations and 5688000 nonpadding tokens. Inherited
training and Torch checkpoint writes are zero. All 640 direct evaluation rows
replay with zero reported maximum logit drift; native saved verification uses
zero neural forwards.

| Final uncached protection reread | Files | Unique bytes |
| --- | ---: | ---: |
| Independent verifier | 21441 | 3950852368 |
| Parent finalization | 21443 | 3950855900 |

The extra two files total 3532 bytes and exactly match the independently reconstructed
verifier receipt and standalone log. Both hashes are explicitly published in C354.
The attempt marker's expected contents are checked by the reviewed native source
and retained. It has no standalone published digest and is outside the final lease
inventory; no independent raw-file hash verification is claimed.

## Work, storage and independent review limits

Training takes 228.401918 seconds; the registered candidate/oracle routes take
683.743989 seconds. The parent scientific phase is 972.784776 seconds, current
tests 200.117444 seconds, initial protection 127.702360 seconds and supervised
independent verification 136.357 seconds. These intervals have different scopes;
inner and outer intervals must not be added as complete launcher wall time.

Eight scientific outputs total 183194605 bytes. Initial/final selector JSON uses
1867712 bytes and detailed route evidence 181016441 bytes. The 368840 logical bytes
of five retained final selector parameter sets are not total process residency.
Raw histories/indexes and evidence are not omitted from saved accounting. Peak
RAM/VRAM, candidate scans and raw integrity I/O were not measured; no cost advantage
is inferred.

| Independent acceptance review | SHA256 |
| --- | --- |
| `evidence-audit.json` | `47101620f4acf2b3fcdccd9a7d2cbbc9902d845e752a7b602a32cd0c1b8cd183` |
| `runtime-source-audit.json` | `df963850909b58a4c10a8fd5baafe14766bdc3795f2e2282e79179af3ab2d594` |
| `scientific-interpretation-review.json` | `749980fbc4ab4906c4c408a3d8846910a720b4ea538516c0a72375380db1f72a` |

All three independent acceptance reviews pass. Reviewers reconstruct/hash-match
the test plan and receipts, all eight test logs, scientific receipt/log, candidate,
summary/envelope, independent verifier receipt/log, source/context and three
scientific JSON outputs (plan, dataset, validation summary). The evidence review
reconstructs 28 files. Five large scientific outputs (training traces, selector
states, per-command evaluations, trajectories and components), native runtime
binaries and native model tensors were not downloaded or rerun here. Their
native integrity and saved-only reconstruction remain bound to the reviewed
execution source, exact publication/proof hashes and final protected rereads.
No tests, scientific training, model inference or qualification are rerun for
acceptance.

## Next decision and stop boundary

**Close this flat five-class pilot; retain typed operation selection.** The result
answers its bounded deployment decision negatively. Do not select the two good
seeds, increase updates until this fixture passes, relax the gate, or automatically
register C355.

The named next design candidate is to represent **whether an operation is requested**
separately from **which operation is mentioned**. It is a hypothesis, not a tested
remedy. A future comparison must distinguish a factored output structure from
additional supervision on verbs inside NOOP examples: those are different changes.
It must also use prospective template/composition confirmation beyond these exposed
six errors, test NOOP across lifecycle states, and score observations/index/generation
as well as adopted factors. C354 remains the frozen negative comparison. This acceptance does not
register a new experiment or implement that candidate.

Retain the entire native folder
`runs/c354-text-memory-commands-992a0d7007c04abf9380efd39ea91abb/`, including all eight
scientific outputs, selector states, context, phase receipts/logs, candidate,
verifier evidence, summary and envelope. Separately retain the attempt marker at
`runs/c354-attempts/64dac3f830a3d741f52554a90f7e84a621018dfe.json`.
Keep all earlier native evidence.
The acceptance changes three mutable controls and adds this document only; all
previous noncontrol sources, tests, launchers, registrations and logs stay byte-exact.
Main also receives the two published C354 log files while retaining its seven extras.

There is no user-side rerun or acceptance-only synchronization task. Synchronize
once with a later reviewed executable preparation. The unchanged active dispatcher
must resolve zero ACTIVE experiments after this acceptance.
