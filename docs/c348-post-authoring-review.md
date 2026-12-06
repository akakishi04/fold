# C348 post-authoring review

Date:2026-12-06 Japan time.
Status:post_authoring_review = PASS.
Reviewed source commit:c31c304b9d24a90bc6db6c9f4bb7416bbc9cd0d4.
Source tree:a193d87f1eacbc3ae5408c1e9212e0f2dbf0523c.
Acceptance-only parent:0331f737e34951496eaff8290b48b0d438071374.
Review status:committed-byte/static review PASS; runtime gate pending.

This review concerns C348 software and prospective registration. It is not a
C348 scientific result,not a Windows6825-test result,and not a Gate F pass.
All scientific source/test/runner/launcher/preregistration files were finished
before independent review. Acceptance and next-experiment source are separate.

## Independent committed-remote review

Independent reviewers re-fetched all7OWN files from the immutable remote commit
through EOF,263468bytes total,and verified complete byte counts,SHA256 andGit blobs
against immutable Git objects,payload and worktree. The commit's sole parent and
source tree also match. A reviewer who did not author the implementation audited
the science/runner/preregistration;an additional non-author reviewed both tests,
both launchers and the author evidence. No blocking findings remain.

The independent actual-loader pass confirms6826candidates,one inherited exclusion,
6825selectedIDs/247modules,exact6724-ID/245-group parent prefix,66+35OWN and both
ordered hashes. Independent final remote compile/free-name analysis reproduces
464codeobjects/3444LOAD_GLOBAL/undefined0. Real PowerShell AST errors0. Both101-test
complete logs/receipts and the EOF2-byte equivalence are independently reconciled.

Independent review record SHA256:
f3cccbf1e256f42f4bc005f5fb196bd28e05ae554fefb77b94aef11a7acd2a22.
Independent inventory record SHA256:
a7fe57b194e7fbefea0a4b055cdc0199cee2af18553592dbe376fa2c9eebd372.
No tests,nativepreflight,formaltraining or fullregression were rerun by these
independent reviewers. They constructed loaders and performed static/import/AST checks.

The direct/lazy/context/helper audit resolves55existing files,all unchanged since
acceptance,and actually passes runner bootstrap pin checks. C346/C348 comparison
finds20major architecture/schedule/token/pair/optimizer/gate/work helpers unchanged
at the AST level;make_model differs only in an experiment-label error string.
The complete native C347951-entry source_blobs map was NOT downloaded. Coverage is
source-backed:the unchanged accepted deciding path,exact map inheritance,explicit
pins and native actual-model checks that stop for any missing dependency. Presence
in the Git tree alone is not treated as proof of protection.

## Exact seven owned source files

Every entry is100644. Read each committed remote file through EOF and verify
its complete UTF-8 bytes, Git blob and SHA256. No parent source/test was edited.

| Path | Bytes | Git blob | SHA256 |
| --- | ---: | --- | --- |
| docs/experiment-ledger-addendum-c348-preregistration.md | 15710 | ef55288bc4a5f8f6e565561ef891ff1ba11c7748 | 41feaac97e6febcbcdf8bd2d63a83c5ccbc5a918310f3903e259be53c4314ee1 |
| fold_lm/v05_benchmarks/model_c348_pair_smoothmax.py | 59947 | 54f58f49874848e3f81a2a8252dd2470416785b0 | 8fcd964bc011c58e91a5c8e946d19fd099bb158c80b9ad47bb2c11c6aeda87c2 |
| tests_lm/test_v05_c348_execution.py | 70831 | d6e8484a35f62b4f556e7068a2371b90e816aa7d | 001ec9b3900124e1e65e7c54055bc5872afbe28b273f10bf6a74d1b5449c09ba |
| tests_lm/test_v05_c348_pair_smoothmax.py | 64829 | 9feda659b3d8540a6c234256b7643fa21311625a | 72bd6509a8245165453f3428993ff55d83463cabc9a6f03e2b134a06fb017dd9 |
| tools/c348_execution.py | 46118 | 4d364402c53854386a161dd7ab045ed89a271767 | 9653fbb0b4b1f13e38379c52e31217a4c2994b1e17a7fec53f5b56447b7b0035 |
| tools/invoke_c348.ps1 | 5067 | 24ad9e527b218606a91e7d3d5e79c7abe1cf12bc | 214632fab5ed47642508b2ba7e4ef33e507284725883d9c53cf65ca37a49a8fc |
| tools/run_c348.ps1 | 966 | 695c77b5acb195bd286ddf2eb07b941017253d1d | ca2adef7038263276d954ba9ed0bd1979bb3a1c4b7f21f66bd09a5bbe63a60ef |

Manifest SHA256:305b1c3d486d012c0ac5647c39f9af1dc478b74a43170349faa69327826c2b4b.
The committed benchmark independently recomputes this seal. New source code,
preregistration,protection counts,loss definition,seeds,rates,gate and workload
must agree; final readiness changes documentation only and retains these7blobs.

## Executed author checks and inventory

| Check | Observed result |
| --- | --- |
| Full owned suite,normal |101/101 PASS,157.210523s|
| Full owned suite,CP932-default-text-open simulation |101/101 PASS,164.028784s|
| Requested/started/success IDs |Exact ordered equality in both runs|
| Failures/errors/skips/expected failures/unexpected successes |0 in both runs|
| New science/execution split |66/35|
| Actual complete selected inventory |6825unique IDs/247modules|
| Raw source-loader candidates |6826,minus the sole inherited C204 exclusion|
| Exact inherited prefix |6724IDs/245modules|
| Four Python compile/import/pyflakes |PASS|
| Recursive free-name binding audit |464code objects/3444global loads,undefined0|
| PowerShell7.5.4 actual ParseFile |v2dispatcher/invoke/runner,errors0|
| Executed PowerShell Validate-failure fixture |SKIPPED,no scientific runner or publisher|

Measured author runtime:Python3.12.16/Torch2.10.0+cpu/NumPy2.3.5. The user's
registered environment remains Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5 under
.venv-py31315. Author checks include toy updates and actual architecture preflight;
they do not perform the formal15-state cohort or full native regression.

OWN ordered-ID SHA256:49847cb92eee52a5d68a16cfb38b281855bc55cc9d04733d73ed13f8f439ac04.
Full ordered-ID SHA256:c4491483c64ab4289549bedc30fcd69169f3fd65772c951921205123e53edd7f.
Parent SHA256:28b5c7fc80732b94cdb32f94f241cc142dff3e9da0dc68fdba26ded270ffef58.
Sole inherited exclusion:
tests_lm.test_v05_c204_live_v2_mixed_channel_loop.C204Tests.test_33_active_dispatcher_resolves_current_formal_state.
No new exclusion or skip. Every actual raw module was loaded to construct the
inventory without running its inherited test cases. Counts are not source-string guesses.

Author receipt SHA256:

- normal:af3011a7f2742451af68ddfcc06ed08a28c18ccc74f54e061b15b7b848f5ca92
- CP932:2a7193a173a76228f90b5423177306d9519404fd65492e2ea4929dcbcc04d3e0
- final static:18eb65453e5da0a9f21aabb4d3737529e6513158b204bda1702701a24f370298
- PowerShell parser:b0f86188ef8266e7672e79b5070aa88e6c907cfd3778115775091abd8d98c6b7

Full owned logs:normal SHA256b7dddba07086dae3e1240653900a8686323b86f4454d1480c3061faf395440aa;
CP932 SHA256c8343d86fff441c0a810f0446b1259e9c2dc3024eddc1c136b7db207966caf99.
A temporary author-tool transport outage hid live completion of both original
processes. Both subsequently completed and their full receipts,all101successful
IDs,source hashes and complete logs were recovered and reconciled. A duplicate
normal check was stopped with exit130 after complete evidence became available;
that cancelled run is not used as a PASS. No scientific attempt or code change
was caused by this author-tool interruption.

Before publication,git diff --check found2extra trailing LF bytes in the science
module. Removing only those bytes changed59949bytes/SHA256
5c481c42899cd0c56e00cadb56818831689da8dbc25079bdf50a2d9c4a98d19a
to the final59947bytes/SHA256 in the table. Both AST including source positions
and the complete recursively marshalled compiled code are identical. Compiled
SHA256:c997ae6e79b34506edcae842ea11baab257d8bfb18ead60aa9afcedfbd75d5af.
All other6files are byte-identical to the executed normal/CP932 tests. Final
compile/import/pyflakes/free-globals/inventory checks were rerun on the normalized
source. This formatting change is not presented as a new functional test run.

## Scientific and data-contract audit

C348 changes only the selected pair reduction at matched rates:meanCE,hardmax,
normalized smoothmax tau1nat. All3losses are computed in every arm and retained
in each preupdate trace,180terminal summaries and120contrasts. Stable logsumexp,
symmetry,tie weights,independent scalar formula/softmax derivative,finite difference,
large-loss-gap behavior and ordinaryCE/hardmax reference equality are exercised.
No temperature/rate search,selection,seed omission,loss-sign acceptance or hidden
loss scaling. Finite precision may underflow tiny gradients;no guaranteed useful
nonzero gradient or unique optimizer-cause attribution is claimed.

Fresh348001..348005/order348101..348105;all3arms rates.005/.0005,onecontinuous
AdamW,clip1,2400updates/commonmixed45data/exposure/initialization,architecture,
full256scoring,all15fits before evaluation/replay. Model storage is independent.
Keep the complete5-seed capability gate,240retention inequalities and4strict
pooled interior improvements versus hardmax. Zero headroom remains valid negative.

Immediate parent C347 is diagnosticPASS with nested C346negative0eligible. Verify
its real check_summary and5-argument saved reconstruction(c347,c346,data,cx,read)
inside no_neural. C348 training is outside;own saved reconstruction takes4args
inside. C345 terminal helpers and C344/C346 training helpers retain their schema
roles. Saved logits represent full-class final decisions,not repaired outputs.

## Runtime, protection and lifecycle audit

C347's real verify_validation binds495files,including receipt/log in addition to
493proofs. Retain all501parent outputs exactly once. Child958source/10189input
counts come from the sealed manifest. Runtime checks protect direct and lazy
repository modules and actual model class files,not just context imports.

Validate executes one real-architecture native preflight BEFORE the full suite.
Its structured receipt binds fixedconfig,5schedule fingerprints,15identities,
12arm/cycle/family/language probes,3zero-step optimizer configs,unchanged discarded
model state,measured24forwards/96rows/96corecalls/48querycalls/12backwards/0updates
and actual source-map digest. The saved-value checker runs no models/tensor ops.
Fullregression then runs once. The UTF-8 transcript closes before its bytes/hash
are bound into an exclusively written validation receipt. Failed Validate keeps
local logs and creates neither successful receipt nor scientific publication.

Execute verifies identicalHEAD/folder/manifest/runtime/maps,cleanup receipt,
preflight record,full ordered regression and499-file closure under independent
leases;native preflight and full regression both execute0additional times.
The scientific worker and fresh verifier reconstruct saved outputs and reread
all10189inputs/499validation files uncached. Child trained PASS/FAIL is bound to
candidate_gate independently of scientific_execution_valid. All507retained files
are enumerated,not confused with input10189. Windows numericPID reuse is allowed
only with correct per-index launcher/worker/completion evidence.

Actual-call fixtures cover parent495closure/runtime and byte tampering,all501
parent outputs,5distinct semantic ABI roles,preflight-before-regression ordering,
preflight failure blocking regression/training,stale receipt refusal,worker and
fresh verification for both capabilityFAIL andPASS,exclusive writes and no retry.
All registration thresholds,manifest/counts,CLI modes/arguments,PowerShell paths,
UTF-8 output and C348 publication identities were reviewed from final bytes.

## Readiness boundary

Archive the exact8799-byte accepted-C347 handoff in
docs/handoff-history/c348-pre-activation.md,SHA256
8d70b1b801cc92e3fe989f4792e8f65a7af9e3d841630fa3a37bf9ec336556d5.
Keep the permanent C272seal89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.

This readiness changes only the current handoff,its exact pre-activation archive
and this review record. All7reviewed OWN blobs remain fixed. The final clean
readiness commit is checked by the actual guard and eleven historical consumers
before command delivery;their final HEAD-bound evidence is recorded in the main
integration note after those checks complete.

Final command delivery additionally requires a clean feature readiness commit,
actual C348guard and all11C272..C282 handoff consumers on those final bytes,
unchanged reviewedOWN7,and AST parsing of the exact user command. Integrate that
readiness into existing main without replacing its six extra files or historical
note. The main merge is not the user's scientific ExpectedHead. Freeze the feature
branch during the user run. C349 remains unregistered;GateF remains NOT PASSED.
