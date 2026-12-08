# C350 test-oracle R1 review and operational HOLD checkpoint

Date:2026-12-08 Japan time. This is a recovery-status document, not a native
validation resumption, readiness registration or scientific acceptance.

## Reviewed source identity

Source:99c205b73a57527c90e33785790f7c907de685eb.
Sole parent:85e89127c2d983a7422b6aef36173a8306fb929d.
Tree:73963e472d09c21cc7b74f1687dd45f82dfd5c7f.
Only changed paths are the unaccepted C350 science test and
 docs/c350-test-oracle-recovery-r1.md. All accepted parent code/tests are intact.

An independent non-author retrieved all7OWN files and the recovery record from
this committed remote source through EOF. The275084OWN bytes and9360document
bytes match local Git objects, worktree bytes and the publication payload by
Gitblob andSHA256. Only1OWN file changes; the other6remain byte-identical.
Independent source-review status:PASS.
Independent source-review receipt SHA256:a8a38daccfa61028975196cc5dd16b76a3b99884a193c7caaeeafa84d089f328.

## Corrected invariant

The old test required SHA256 identity after mathematically equivalent independent
scalar logaddexp and vector softplus arithmetic. The unchanged old test_11 fails
on author AVX2/DEFAULT and passes on AVX512. A reproduced update4 weight differs
by8.673617379884035e-19, despite zero loss difference; gradient differences are
at most2.7755575615628914e-17. This is evidence of an oracle defect.

The repaired candidate FP64 comparator uses atol1e-15/rtol1e-13, the existing
C344 independent-gradient test convention. It checks loss, gradients on each side
of clipping, norm, parameters and the complete AdamW state after each of4updates.
Structures/shape/dtype/device and finite values are mandatory. Ordinary CE,
non-FP64 values,counters and configuration metadata stay exact. One-ULP and
seven negative mutations verify the comparison boundary within the same test ID.
The independent reference formula remains independent.

The scientific benchmark, runner, launchers, preregistration, manifest, source/
input/checkpoint hash checks, seeds, data, objective, gates and replay rules are
unchanged. In particular the original exact argmax and1e-9logit replay checks
remain in effect. No test is dropped or marked expected-failure.

## Executed author checks and their limits

- Full OWN normal:105PASS,83.115171s.
- Full OWN CP932 default-open simulation:105PASS,82.452675s.
- Both requested/started/success lists are identical;all failure/error/skip/xfail/
  unexpected-success counts are0.
- Compile/import/pyflakes/free-global review:470codeobjects,3606global loads,
  undefined0.
- Actual loader:7010selected unique IDs/251modules;exact6905-ID/249-module parent
  prefix;OWN70+35;sole inherited C204 exclusion. All ordered ID hashes unchanged.
- Actual PowerShell7.5.4 parses dispatcher/invoke/runner without errors.
- Independent actual test_10/11 execution with canonical manually built fixture:
  AVX5122/2PASS,AVX22/2PASS,DEFAULT2/2PASS;unrelated full-fit class setup omitted.

Author runtime is Linux Python3.12.16/Torch2.10.0+cpu/NumPy2.3.5. CP932 simulation
and CPU-kernel selection are not Windows emulation. No registered C350 scientific
run or complete native Windows regression was executed here.

| Author receipt | SHA256 |
| --- | --- |
| c350-oracle-r1-normal-author-review.json | 71ae0ddb9c890accad780f2a0ecbce707962f1e4d183203377280493c0d6c3c2 |
| c350-oracle-r1-cp932-author-review.json | 6c7f6132aaed1f625eb3ac2be4d5b17e94350e2d64adfa17b75006062fac644a |
| c350-oracle-r1-static-author-review.json | bb07e562458c8754fc13272daf120b64ced53f187a3ee8d68f42a572399bcd04 |
| c350-oracle-r1-powershell-parse.json | b66f9b6ab468d0181598dd3fe3b5fbd81535ead4b54056d3d3fe7b7a10af674e |

## Native evidence still missing

The user supplied a70-test/one-failure fragment and two differing hashes,
3261ff6219f79fee23805b5c5cfe4f2efcaae564094e6f5ea1096ba977b11a69 versus
8008f0e581805dd0cd5e8f79c5f607ba3527bc6147699c57e35c39caab921f5c.
The FAIL header/assertion call site and full attempt identity are not available.
Those exact hashes have not been reproduced. The historical command used85e89127...,
but its issue does not independently bind the actual failed local process.

Do not claim this oracle was conclusively the cause of that Windows attempt.
Do not claim the model training failed scientifically, the hardware is faulty,
or native validation now passes. The failed pre-science Validate remains local
SKIPPED/no formal publication, and C350 remains NOT YET JUDGED.

## HOLD checkpoint and next permitted action

This documentation checkpoint archives the preceding15883byte handoff exactly,
records the independent review and current evidence boundary, and preserves all
reviewed OWN7 source bytes. The original readiness/review remains historical.
No new execution ExpectedHead or resumption command is issued by this checkpoint.

Obtain the original FAIL: test_... header and assertion traceback from the saved
failed module log, ideally with validation/plan identity. This is a read-only
inspection of existing evidence and requires no experiment rerun. If it matches
the repaired defect, register a separately reviewed one-attempt full Validate at
a new readinessHEAD. If it identifies another assertion, investigate that first.
Preserve the original run directory;never combine receipts from different runs.

The HOLD is an operational instruction,not a newly implemented launcher predicate.
Neither this source/status commit nor its main merge is an executionExpectedHead.
Final handoff compatibility checks may exercise the existing guard but do not
lift this HOLD. Their receipt is bound into the main integration record.
C349 remains accepted;C351 remains unregistered;GateF remains NOT PASSED.
