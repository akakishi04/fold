# C350 validation resumption after test-oracle R1 attribution

## Completed opportunity — 2026-12-09 Japan time

This one resumption opportunity is complete and must not be repeated.
Execution5ace50aa451bca94f37e4b6438285b66c8b591a6 produced publication
7b0aaea30269e3e08f89b59adda948e5ab2944c6. Full7010tests/251modules,all10fits,
saved reconstruction andseparatefreshverification completed;EOF run_execution_valid=true.
C350 is ACCEPTED VALID NEGATIVE:candidate_gate=false/eligible3,non-regression114/120,
strictinteriorgains/headroomsall0. See[acceptance](experiment-ledger-addendum-c350-c351.md)
andcurrenthandoff. The originalfailedValidate remainslocalSKIPPED;the registration
andREADY wording below is preserved as the historicalpre-commandcheckpoint.
It grants no furtherC350invocation andis supersededbythiscompletedoutcome.


Registered:2026-12-08 Japan time.
Operational registration:C350-VALIDATION-RESUMPTION-1.
Scientific revision:C350-R0. Test-oracle correction:C350-TEST-ORACLE-R1.
Stage:V5-B-QUERY-SWAP-AUX. C350 remains ACTIVE / NOT YET JUDGED.
C349 remains ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY);C348 remains ACCEPTED
VALID NEGATIVE/candidate_gate=false/eligible_seed_count=1;Gate F NOT PASSED.
C351 is NOT REGISTERED. No accepted C344..C349 experiment is rerun.

This is a same-C350 operational recovery, not a new scientific question or a
scientific verdict. The registration has passed independent committed review.
This separate documentation-only readiness checkpoint records that PASS. Its
feature commit is the new ExpectedHead after the final checks and main integration
specified below; native validation and science have not yet been executed.

## New evidence resolves the missing assertion attribution

The supplied module-249.log was read to EOF without newline normalization:
3664bytes, SHA256
faff6b23aab3ec42e4546844fa7101d7b4dcabe36ddca562ee942959719121b7.
It reports module249,tests_lm.test_v05_c350_query_swap_aux,70tests,
parent_pid35732,pid32856. Its progress has69success dots and1failure marker;
the final summary is70tests in90.050s,FAILED(failures=1).

The exact failed ID is:
tests_lm.test_v05_c350_query_swap_aux.C350ScienceTests.test_11_query_swap_updates_match_independent_reference.
The traceback matches source85e89127c2d983a7422b6aef36173a8306fb929d:
test line274 -> independent_first_updates line269 -> production optimize line312
-> monitored advance line263. The failed assertion is
`self.assertEqual(self.p.state_hash(model.state_dict()),hashes[len(checked)])`.
Actual and expected hashes are, respectively:

```text
3261ff6219f79fee23805b5c5cfe4f2efcaae564094e6f5ea1096ba977b11a69
8008f0e581805dd0cd5e8f79c5f607ba3527bc6147699c57e35c39caab921f5c
```

The subsequent recovery.check_module rejection is the all-module-tests-must-pass
gate reacting to that test failure, not a second independent scientific failure.
The earlier console transcript records AUTHORING_RUNTIME_PREFLIGHT_FAILED,
experiment_executed=False and execution_log_publish_attempted=False. The failed
Validate remains operational SKIPPED, with no completed scientific execution or
formal result. Do not manufacture docs/experiment-run-logs/c350/latest.* from
this pre-science module log. Preserve the original native attempt locally.

Independent read-only attribution review:PASS, no blockers for resumption
preparation. Receipt c350-resumption-r1-native-log-review.json:5304bytes,SHA256
8407fe1b372025f6993accd5a9b762d5a64ada36cd6caa42f6c3226b501ddb6c.
It verifies the full attachment, old source call sites, both hashes and the
replacement of this exact assertion by the reviewed test-oracle repair.

This establishes which assertion failed. The attachment does not bind the
failed process's full HEAD/plan/run UUID, CPU kernel or exact runtime versions,
nor disclose the update index or actual tensor/gradient/optimizer difference.
The earlier Linux AVX2/DEFAULT reproduction supports a rounding explanation but
does not measure the Windows numerical difference. Do not assign its update4,
32ULP or8.673617379884035e-19 difference to this Windows attempt. No hardware
fault, native success or scientific outcome follows from this attribution.

## Reviewed correction and unchanged scientific contract

Corrected source:99c205b73a57527c90e33785790f7c907de685eb.
Source tree:73963e472d09c21cc7b74f1687dd45f82dfd5c7f.
The source and review records remain authoritative historical evidence:
[recovery](c350-test-oracle-recovery-r1.md) and
[independent review](c350-test-oracle-review-r1.md).
Their missing-attribution/HOLD passages describe the checkpoint before this
attachment; this registration and its reviewed readiness supersede that state.
Neither historical document is rewritten to imply evidence was available earlier.

The correction changes only the unaccepted C350 science test among OWN7. Its
FP64 independent candidate comparison uses atol1e-15/rtol1e-13 with mandatory
finite values and exact structure/shape/dtype/device. Each of4updates compares
loss, gradients before/after clipping, norm, parameters and full AdamW state.
CE and non-FP64/counters/configuration retain exact comparison. One-ULP acceptance
and seven rejecting mutations test the comparator. Exact source/input/checkpoint
SHA checks and scientific argmax/replay checks are unchanged.

The committed review records105/105 normal PASS,105/105 CP932 default-open
simulation PASS, actual test_10/11 PASS under AVX512/AVX2/DEFAULT, compile/import/
pyflakes/free-global and actual loader/PowerShell checks. Those are author checks,
not native Windows validation. This documentation-only resumption reuses that
source review by exact OWN7 identity; it does not claim new execution of those
suites or fresh access to the earlier temporary receipt files.

All7OWN files remain byte-identical to99c205b73a57527c90e33785790f7c907de685eb.
The total is275084bytes; repaired science test74022bytes,SHA256
b5749baf15e91fc7a5835c1bda68e357eab3805e4925f942ba393a0a780d7ec7.
No production source, runner, launcher, dispatcher, registry, source/input pin,
manifest, environment, test ID/exclusion, accepted parent or scientific condition
changes in this registration.

| Contract | Fixed value |
| --- | --- |
| Manifest | 47bcdee0a517733761b98f981b596ead5dc46aa729d67fa03ac41c5930c1229a |
| Runtime | Windows .venv-py31315;Python3.13.15/Torch2.10.0+cu130/NumPy2.3.5;CPUfloat64/threads2;PowerShell Core>=7.3 |
| Full regression | 7010selected tests/251modules;OWN105=70science+35execution |
| Inherited prefix | Exact6905IDs/249modules |
| Sole exclusion | tests_lm.test_v05_c204_live_v2_mixed_channel_loop.C204Tests.test_33_active_dispatcher_resolves_current_formal_state |
| Source/input protection | 972sources/11219inputs;all509accepted C349 outputs preserved |
| Validation closure/retention | 507validation/proof files;515final outputs |
| Scientific workload | 5paired seeds/2arms/10models;2400updates each;24000total;1152000TRAIN rows |
| Intervention | Ordinary full256 mean CE versus CE+mean24softplus(-query-swap gap);coefficient1/temperature1 |
| Fixed gates | All5candidate complete gates,120non-regression inequalities,and4strict pooled interior gains |

Full ordered ID SHA256:
c3610cee07be9d4a7d654b29a0b5e5cef6e812f547f37d203ad3e0046eebc6b6.
Inherited ordered ID SHA256:
e124ea0772891c263c292629de66e4fe57d7c24949a232607f8e5b09723fc681.
OWN ordered ID SHA256:
d2f52d8211f40b1abde5fdcb212ea7c61e70d82beabc410cc11ba239bdeccc61.
The original [preregistration](experiment-ledger-addendum-c350-preregistration.md)
continues to fix data,seeds,precision,rates,masks,training order,workload,gates,
saved replay and claim boundaries. Gate F remains NOT PASSED.

## One fresh full Validate, then conditional Execute

The reviewed readiness permits one fresh invocation through the unchanged route:
tools/invoke_active_v2.ps1 -> tools/invoke_c350.ps1 -> tools/run_c350.ps1 ->
tools/c350_execution.py. The short user block parses the v2 dispatcher with actual
PowerShell; the dispatcher also parses the selected experiment launcher.
Use the feature readiness HEAD, not the original85e89127 command, source99c205,
registration commit, HOLD checkpoint6eddfdd or main merge.

1. Guards require feat/sft-target-loss, a clean tracked tree, exact readiness HEAD,
   PowerShell Core>=7.3 and the unique authoritative C350 ACTIVE state.
2. The launcher creates a new runs/c350-query-swap-aux-<new32hex>/ folder. Keep
   every old failed folder, validation.log, regression.log, plan and module record.
   Never select an old folder or splice/reuse a successful module prefix.
3. Validate checks source/manifest, compile/import, actual native runtime, six
   cleanup cases, native locks, accepted parent proofs/semantics and protection.
   It runs the native objective preflight exactly once, then the entire7010-test/
   251-module regression exactly once in fresh module child processes.
4. Only complete success, final uncached input rereads, a closed validation.log
   and passing guards allow exclusive validation-receipt.json creation, bound to
   this HEAD/folder/runtime/source/input maps and complete proofs.
5. Execute then verifies and reuses that507-file closure. It performs zero extra
   full regressions and zero extra native objective preflights. The original
   ten-model training, saved evaluation/replay/reconstruction, final protected
   rereads and separate fresh-process verifier must all finish.
6. The unchanged formal execution publisher then retains the attempted execution
   log and metadata. Scientific execution HEAD and log publication commit remain
   distinct. Review the remote latest.json/latest.log before a scientific verdict.

Ten-second worker heartbeats indicate liveness and do not impose an overall
timeout. Regression prints module/completed/total progress; science prints
seed/arm completion. Full validation and training both take time; a successful
author unit suite is not a substitute for this native execution chain.

## Stop, preserve evidence, and freeze the execution branch

This is one operationally registered opportunity, not an automatic retry loop.
The unchanged launcher has no persistent one-invocation-per-HEAD lock following
failed Validate; a second manual invocation would create another UUID. Therefore
do not repeat the command after error, SKIPPED, interruption or uncertain
completion. Inspect retained evidence and separately review any further action.

AUTHORING_RUNTIME_PREFLIGHT_FAILED with experiment_executed=False and
execution_log_publish_attempted=False means no science and no formal GitHub log
publication. Preserve the new run_folder and provide its final console output,
validation.log and actual failing module log. An Execute failure is reviewed as
the preserved attempted execution. A publication-only failure is repaired by
recovering/pushing the existing log or local log commit, never rerunning science.
Do not change the environment or delete accepted artifacts to make a run pass.

Freeze feat/sft-target-loss at the issued readiness HEAD throughout the user's
run and publication. C350 remains NOT YET JUDGED;C351 remains unregistered.

## Historical handoff and committed review boundary

The complete preceding HOLD handoff is archived without changes at
docs/handoff-history/c350-pre-validation-resumption-r1.md:
19928bytes,SHA256d7c405b742594cb21a94ec96c567e8043dc04af09950467244c55da700aaa685.
Its historical HOLD and all earlier execution commands are not current readiness.
The C272 permanent compatibility seal remains
89fd059a478b2190ecd03f8277aae2bafc7fcb12517897f56b4bd6cc89258604.

validation_resumption_post_authoring_review = PASS
validation_resumption_post_authoring_review_target = 7d560565401efaf8bc4ab335ad91750a22719ab8

An independent non-author fetched all3committed registration documents through
EOF from that fixed remote ref:51617bytes. API blobs, independently computed Git
blobs/SHA256, publication payload, Git objects and worktree bytes match. The sole
parent6eddfdd255e203e436fd1e93e0d98d5d5b622944,tree
05cb4a7395ab87c8e75857a6db463ef199b9129d and exact three-path diff agree.
The reviewer checked attachment attribution, evidence limits, one-opportunity
contract and unchanged runtime/receipt ordering, with no blocking findings.

All7OWN files remain exact reviewed99c205 bytes. The19928-byte archive is exact;
eight retained handoff sections are unchanged, and historical original-readiness
prose has only the recorded stale-HOLD reference correction. Formal scientific
state and permanent C272 seal remain intact. No native validation or science was
executed in this review. The preceding source/recovery review documents are intact.
Independent registration-review receipt c350-resumption-r1-registration-review.json:
10585bytes,SHA256da4c4e2869ed65a1caf97fcc5375d83559d2e31ff25a5f03faba86006cb654c7.

This final readiness checkpoint changes only this document and the handoff to
record review PASS and permit the one registered opportunity. Use its new feature
commit as ExpectedHead, never the registration/review target or main merge.
Before issuing that command, run the eleven historical handoff consumers, check
the actual C350 guard and exact OWN7 identity on these committed readiness bytes,
and parse the exact user command with actual PowerShell. Bind the resulting
receipt in the main integration note. Integrate into existing main while retaining
all six main-only files and the entire preceding79929-byte integration note as an
exact suffix. These checks are author readiness checks, not native full validation.
