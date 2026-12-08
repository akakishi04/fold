# C351 post-authoring review

Review date: 2026-12-09 Japan time.
Target source commit: de988c6f1025c0180cedfa522820a5b1d3aec6ac.
Target tree: 36b456c0e9b29e8f5558978c880f6ae3a337a5be.
Sole parent: 8367f1da57962fa61a64d05ec6cfcf1f68669e93, the separate C350 acceptance commit.
Scope: seven new C351 OWN files; no accepted source or test edits.

post_authoring_review = PASS
post_authoring_review_target = de988c6f1025c0180cedfa522820a5b1d3aec6ac

This is committed-byte and author software review. Native Windows validation and
the C351 diagnostic have not run. C351 remains NOT YET JUDGED.

## Independent committed-byte review

A reviewer who authored none of the seven C351 files retrieved all seven files
from the immutable remote source commit through EOF. The complete 204392 bytes
were matched to Git blobs, byte counts, SHA256, the publication payload and the
final author-tested worktree. Manifest recomputation agrees with:
2156c4393ac49a85d764f3681c6d4d8d5d6d0ea45de7820186b82c587868eb1a.

The independent review covers parent writer semantics, both saved reconstruction
ABIs, loader dispatch, production call order, source-string assertions, Python
bindings, actual module/test inventories, PowerShell guards, proof accounting,
source protection and the unchanged scientific interpretation boundary.

| Path | Bytes | Git blob | SHA256 |
| --- | ---: | --- | --- |
| fold_lm/v05_benchmarks/model_c351_saved_query_swap_localization.py | 39646 | 731021d3fceadceca0ad6ee2f7a242b779f5dbfb | 26c2c756f2c5626a5bf91c10f3e7472e4e940de45abb8d2ee8c3d0967490b9d7 |
| tools/c351_execution.py | 45704 | 263893293e90dbc8a19e04c7c5b4680a9a98dc5d | e57c331e1826a3c133dbe1dd0dc56b809a4c77a291990ece6443be70e13256cd |
| tests_lm/test_v05_c351_saved_query_swap_localization.py | 31286 | 4ef15b9ac83f99d32026c22446ca42270174117e | 480f642f8b90ab22fbdf769d4de506e24d6f5a001c8eaea5ea6a2bd82154de3f |
| tests_lm/test_v05_c351_execution.py | 66846 | ac7f704e59f032b38afa249afac76f2e3deda660 | 5ce77a30a53cdd058c07557fd0f88e8804673c04bd0e0a3720be12374bb0bc79 |
| tools/run_c351.ps1 | 966 | 85abbf0ab054f0ba27361163ee091bcd6aafe9d3 | 40116024df40ddb69f5292e501c921d2ed336cc7e7e0a086a27c7d9962f489cf |
| tools/invoke_c351.ps1 | 5113 | 71c5d9871451e7bf6b4b41196afac3692be23236 | 270529cc3deb2d9eef6f45d22209b12cca894a239efd89d8ab751cb274971871 |
| docs/experiment-ledger-addendum-c351-preregistration.md | 14831 | b7f6836d1b7831a8cffe932910702fd6805b1044 | fc4dfc862ed331ed70ea4d50af02e1dbe5f0abd531f9429ed01141f2d77fb2a4 |

## Author QA on the final seven files

Author runtime is Python 3.12.16, Torch 2.10.0+cpu, NumPy 2.3.5. The CP932 check
substitutes the default encoding of text opens inside this Python process; it is
not a complete Windows emulator. The required native runtime remains Windows
.venv-py31315, Python 3.13.15, Torch 2.10.0+cu130, NumPy 2.3.5, CPU float64,
two threads and PowerShell Core >=7.3.

| Final combined check | Result | Seconds |
| --- | --- | ---: |
| Normal | 72/72 PASS | 54.160709 |
| CP932 default text-open | 72/72 PASS | 48.818016 |

Both runs have zero failures, errors, skips, expected failures and unexpected
successes. Requested, started and successful IDs are identical. All seven file
snapshots are identical before/after both runs and to the reviewed source commit.
OWN72 comprises 40 science tests and 32 executor tests.

All four new Python files compile and import; pyflakes passes. Recursive bytecode
inspection covers 364 code objects and 2648 LOAD_GLOBAL instructions with
zero undefined global bindings. Actual PowerShell 7.5.4 ParseFile accepts the
unchanged dispatcher and both new launchers with zero errors. The executable
PowerShell fixture confirms failed Validate invokes neither runner nor publisher.

The tests use canonical handwritten synthetic logits with real saved scoring,
support classification, all four objectives, localization, persisted writes and
reconstruction. The synthetic training-history fixture stubs only its invented
trace validator; this limitation is explicit in its source. Production-order,
receipt/proof, tampering, final reread, loader and no_neural checks are included.
They do not claim a native C351 experiment or replay of the user's raw tensors.

Before these final runs, one redundant newline at the science file's EOF was
removed after the publication whitespace check. Its AST including locations was
unchanged. Earlier author receipts remain separate; the table above refers only
to the final 39646-byte science source and final seven-file snapshot. The initial
runner authoring also corrected inherited bare C349 ACTIVE tokens before its
passing component checks. No accepted file was changed in either case.

## Exact regression inventory

The actual inherited build_plan chain and every raw module loader produce 7083
unique raw IDs. Removing the sole inherited exclusion leaves 7082 tests in 253
modules, with the accepted C350 7010 IDs / 251 modules as the exact ordered prefix:

tests_lm.test_v05_c204_live_v2_mixed_channel_loop.C204Tests.test_33_active_dispatcher_resolves_current_formal_state.

No additional exclusion, skip, xfail or accepted-test edit is introduced.

| ID inventory | SHA256 |
| --- | --- |
| Full 7082 | fce85c49d29476f4ba1f348795f2ad77ed43d30750dde7dbdf766c98205b4c3c |
| Parent 7010 | c3610cee07be9d4a7d654b29a0b5e5cef6e812f547f37d203ad3e0046eebc6b6 |
| OWN72 | 649bfac31380e3208b51185170d00cc6f37d7bb6811933cde943888fee5bc803 |

This verifies inventory; the full native 7082-test suite is still pending.

## Parent contract and scientific scope

C350 execution is 5ace50aa451bca94f37e4b6438285b66c8b591a6, publication
7b0aaea30269e3e08f89b59adda948e5ab2944c6. Its primary/envelope use trained C350
schemas, status FAIL with scientific_execution_valid=true and
capability_gate_applicable=true. C351 preserves candidate_gate=false, eligible3,
all three failed gate components, nonnegative114/120, all four strict gains and
headrooms zero, and strict_interior_ceiling=true. Its own diagnostic schema is
distinct, with capability_gate_applicable=false.

The immediate parent's semantic_recheck has four arguments
(out,data_out,cx,read); C351 run_diagnostic and semantic_recheck have five
(out,parent_out,data_out,cx,read). C350.previous() resolves C332, source() resolves
C329 and base() resolves C324. The actual C350 measurements dictionary, trace,
ten evaluation records, evaluation/replay receipts and saved raw views are read
through their real writer contracts, not a similarly named ancestor schema.

All ten states, five seeds, two arms, six domains, both value partitions, three
profiles and both languages remain. The child localizes 4320 local and 2160
both-order gate cells; compares 2160/1080 gate transitions; retains 51840 normal
answers / 25920 pairs and 25920/12960 matched answer/pair transitions. It preserves
120 parent normal summaries, 120 terminal records with all four objectives and
60 terminal contrasts. Support 4x4 and collapse 2x2 tables are separate margins;
the per-pair records preserve their joined context. Pair-W includes one-correct
pairs; collapse means equal predictions within that pair. Full256 first-index
argmax remains unchanged, with no output filtering or target-based repair.

Original6 has zero fit exposure, including its TRAIN value partition. The child
updates only exposure annotations to the actual mixed45 schedule, without
mutating accepted globals or numerical gates. No new loss matrix, fit, neural
forward/backward, optimizer update, model-state installation, checkpoint or
network call is introduced. Parent saved checkpoint reading for trace/hash
verification remains under no_neural and is separately accounted from own work.

## Source protection and lifecycle

All 972 inherited source registrations were reconstructed and resolved against
the exact accepted C350 tree. Every current source byte matches its accepted
blob. The 159 resolved dependency records cover 68 unique paths, including C330,
C347, the complete C350 helper bridge, canonical pairing/support, data/scorer
context and C324 templates. Actual C324.check_dependencies and C351.helpers pin
checks pass. The reconstructed map fingerprint is
d89f6a685c8717bdf433e491889777fc21f200339cad8735cb72f8844f2ddeb4,
also matching the accepted public C350 native-preflight source-map fingerprint.
This is static registration/tree/import proof joined to public attestation; the
raw Windows map was not downloaded or replayed here.

Sources979=972+7. Inputs11741=11219+515 parent outputs+7. The actual parent
verify_validation binds all507 parent validation/proof files, including the
closed log, receipt and native-preflight digest. C351 creates no new neural
preflight. It runs the full7082/253 native regression exactly once in Validate,
closes its validation log and exclusively creates its receipt. Execute verifies
and reuses the511-file closure with zero additional full suites, then performs
saved diagnosis/reconstruction and a separate fresh-process verifier. Both
science and verifier finish all11741 input and511 validation uncached rereads.

Proof files509=3+2*253; validation closure511=509+receipt/log; retained outputs
517=4 science+primary+envelope+511. All515 C350 outputs and earlier accepted
artifacts remain. Six accepted C344-R1 cleanup cases and native locks remain
required. No unlocked fallback, partial-success acceptance or ancestor science
rerun is introduced.

Science outputs are diagnostic-plan.json, gate-localization.json,
normal-transitions.json and validation-summary.json. The fixed publisher keeps
its10MiB cap. Actual reporter inventory is548 summary records plus22 accepted
local and5 both-order failures,575 total. A conservative fixed-schema CRLF
serialization budget is856312 bytes; the synthetic stress fixture emitted
1148 records /961196 bytes. The prior C350 non-science overhead is317528 CRLF
bytes, a reference rather than an unconditional C351 transcript bound. Raw
matched pairs and complete cell arrays are not dumped to console. The fresh
verifier does not repeat the reporter. Arbitrarily prolonged heartbeat/error
output is not guaranteed to fit a finite publisher cap.

## Review receipts

| Evidence | Bytes | SHA256 |
| --- | ---: | --- |
| Final 72 normal author tests | 28703 | e4ff7b1481e6c54cd503deeed97fae972a9d224e370c35f587b9f3198fe40c15 |
| Final 72 CP932 default-open author tests | 28702 | 1bf53e9bd78399fd801bb6a89f57566f831480381b37b47b7ed1f001122bb1a5 |
| Final compile/import/free globals/full loader inventory | 2724 | 988f8a1b391e55cbcdd29b0a7da6e9ed32596796ee50068ac2dd52937c9eadf0 |
| Actual PowerShell source parser | 497 | 7662bfaf5195632938e29c8c00802e2c384aed7057f4df7ff66dfa00af15e64f |
| Independent committed-remote source review | 58828 | 5ff68da647ab44abc0e64df22bc34e720b234fe8c075655ea38c4a17ade3364e |
| Inherited registration/dependency proof | 433871 | cbda51a12104ca59de2d8f7f8d7e9a0536c366a3525dfc13f52fd9e17b325cd0 |
| Console serializer volume audit | 5745 | 687c8cfb118851a39ebde1ed1e5cf9828bcbb401699a5c558efd534c604efb2d |

## Readiness and interpretation boundary

The later readiness commit changes documentation only, preserving all seven
reviewed OWN blobs. The acceptance handoff is archived exactly. Before issuing
the execution command, verify all eleven historical handoff consumers, the
actual C351 guard and unchanged OWN blobs on that final committed HEAD, and
parse the exact user command. Main integration preserves all feature mode/blob
entries, six main-only files and the complete prior integration-note suffix.

Execute from feat/sft-target-loss through invoke_active_v2.ps1 at the reviewed
documentation-only readiness HEAD. Freeze this branch during user execution and
publication. C351 PASS can establish diagnostic integrity only; it cannot change
the accepted C350 negative, pass Gate F or identify a unique causal mechanism.
No C352 registration precedes formal C351 judgment. Error, SKIPPED, interruption
or uncertain completion means stop and inspect existing evidence; no automatic
retry. A publication-only failure requires recovering the existing log.

Permanent C272 manifest seal: 89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.
