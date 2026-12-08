# C350 test-oracle recovery R1: source correction and evidence boundary

Date: 2026-12-08 Japan time.
Stage: V5-B-QUERY-SWAP-AUX. Operational correction within the unaccepted C350.
Scientific experiment/revision remain C350-v5b-query-swap-aux / C350-R0.
Recovery identifier: C350-TEST-ORACLE-R1.

## Status at this source checkpoint

C349 remains ACCEPTED PASS (DIAGNOSTIC INTEGRITY ONLY), C350 remains ACTIVE /
NOT YET JUDGED, C351 is not registered, and Gate F remains NOT PASSED.
This source checkpoint does not register a new execution ExpectedHead or authorize
another native Validate. Independent committed-byte review and a separate
resumption decision are required before a new command is issued.

The demonstrated defect below can be corrected independently of identifying the
user's exact failed test. Its correction must not be reported as confirmation of
the cause of that Windows attempt while the FAIL line/call site remain missing.

## User-native failure: supplied evidence only

The command previously issued used ExpectedHead
85e89127c2d983a7422b6aef36173a8306fb929d. The later excerpts report:

- runtime_validation failed while supervising the regression child;
- invocation_skipped = AUTHORING_RUNTIME_PREFLIGHT_FAILED;
- experiment_executed = False;
- execution_log_publish_attempted = False;
- Ran 70 tests in 90.050s; FAILED (failures=1);
- a string equality assertion compared these SHA256 values:

```text
actual:   3261ff6219f79fee23805b5c5cfe4f2efcaae564094e6f5ea1096ba977b11a69
expected: 8008f0e581805dd0cd5e8f79c5f607ba3527bc6147699c57e35c39caab921f5c
```

The full failure header and assertion call site, native run directory, original
validation/module/plan files, and independently bound local attempt HEAD have
not been provided. The issued ExpectedHead is historical command context, not
independent proof of the failed native process's identity. Do not infer all
prior regression modules/IDs passed from this excerpt alone.

This is a local failed pre-science Validate, operational SKIPPED. It is neither
a scientific negative nor a completed scientific INVALID publication. No C350
latest.log/json is fabricated. The last remote check found no published C350 log.
The original failed run directory and its validation.log, regression.log,
regression-plan.json and all module-###.log/json must be preserved unchanged.

## Independently reproduced defect

The existing C350ScienceTests.test_11_query_swap_updates_match_independent_reference
compares four small synthetic AdamW updates. Production query_swap_pair computes
vector F.softplus(-gap), while its independent oracle computes scalar
logaddexp(0,-gap). These are mathematically equivalent here but can differ in
floating-point arithmetic. The old helper required exact model-state SHA256
identity between those independently computed values.

With the unchanged original source, Linux Python3.12.16/Torch2.10.0+cpu, two
threads, the actual old helper passes on AVX512 but fails on AVX2 and DEFAULT.
Ordinary CE passes all four updates on all three kernels. query_swap fails at
update4 on AVX2/DEFAULT; only read.query.weight[1,1] differs after that update.

AVX2 reproduction:

| Quantity | Observed value |
| --- | --- |
| Maximum loss difference | 0 |
| Maximum gradient / clipped-gradient difference | 2.7755575615628914e-17 |
| Actual weight | 0.00012781700252407872 |
| Independent-reference weight | 0.00012781700252407786 |
| Absolute weight difference | 8.673617379884035e-19 (32 ULP at this value) |
| Actual model-state SHA256 | 6434106e99c788ec25b1b8e571f428ad052f6fbb4d3145cb58c40f8a82b5d7ac |
| Reference model-state SHA256 | e54fc983ab9eb49a75ece2210ebf052b7e8243c3b8ce9e5dbf69fb97ac84baa8 |

The user's two SHA256 values were not reproduced. This establishes a concrete
oracle defect, not the Windows failure's exact attribution or a hardware fault.
The CPU kernel controls were author diagnostics only; the registered native
runtime and user CPU configuration are not changed by this repair.

## Narrow correction and stronger checks

Only tests_lm/test_v05_c350_query_swap_aux.py changes among OWN7. The independent
scalar reference remains independent. For the candidate's FP64 values, compare
atol=1e-15 and rtol=1e-13; this is the existing C344 gradient-oracle convention,
not a tolerance selected by accepting the user's observed hashes. These are
software numerical-oracle bounds, not scientific gate or artifact tolerances.

At each of four updates, the repaired test checks selected loss, preclip gradient,
clip norm, postclip gradient, model parameters and the complete AdamW state.
Snapshots are deep copies. Tensor keys, shape, dtype and device must agree, and
both sides must be finite. Ordinary CE uses zero tolerance; non-FP64 tensors,
optimizer counters, options and other scalar metadata remain exact.

Within the same test ID, negative checks reject a material 1e-10 change, sign
reversal, NaN, infinity, dtype/shape differences and a missing key. A one-ULP
FP64 change is accepted by the numeric comparator but rejected by its exact
mode, while the unchanged state_hash still distinguishes those bytes.

No hash rounding, allowlist of observed hashes, test exclusion, loss rewrite,
seed/rate/cohort change or relaxed scientific gate is introduced. Production
training, checkpoint/source/input SHA verification, exact argmax replay and the
registered 1e-9 logit replay threshold remain unchanged. Accepted C349/ancestor
files and the permanent C272 seal remain unchanged.

## Inventory and scope

OWN105 = science70 + execution35; full7010 tests /251 modules. All existing test
IDs remain in their original order, with the exact6905-ID/249-module parent
prefix and only the pre-existing C204 exclusion. The real loader confirms this.

- Full ID SHA256: c3610cee07be9d4a7d654b29a0b5e5cef6e812f547f37d203ad3e0046eebc6b6.
- Parent ID SHA256: e124ea0772891c263c292629de66e4fe57d7c24949a232607f8e5b09723fc681.
- OWN ID SHA256: d2f52d8211f40b1abde5fdcb212ea7c61e70d82beabc410cc11ba239bdeccc61.
- Manifest SHA256: 47bcdee0a517733761b98f981b596ead5dc46aa729d67fa03ac41c5930c1229a.
- Sources972, inputs11219, validation507, retained515 remain unchanged.

The test source is 74022 bytes, SHA256
b5749baf15e91fc7a5835c1bda68e357eab3805e4925f942ba393a0a780d7ec7.
The six other OWN files remain byte-identical to the original reviewed source.

## Author verification

Complete OWN suite: normal105/105 PASS in 83.115171s; CP932 default
text-open simulation105/105 PASS in 82.452675s. Both have zero
failures/errors/skips/expected-failures/unexpected-successes, with all requested
IDs started and successful. Both receipts bind the same final OWN7 bytes.

Independent focused execution of the actual test_10 and test_11 on AVX512,
AVX2 and DEFAULT:2/2 PASS each. This uses canonical inputs and a manually built
fixture without unrelated full-fit class setup. The old failure reproduction and
its receipts remain separate and unchanged. No native Windows suite or registered
C350 scientific run is claimed by any of these author checks.

Compile/import,pyflakes,free-global enumeration and actual full loader passed.
Source-string assertions, inherited pins and actual PowerShell parsing are also
covered by the complete105 tests and the original unchanged launcher sources.

| Receipt | SHA256 |
| --- | --- |
| normal: c350-oracle-r1-normal-author-review.json | 71ae0ddb9c890accad780f2a0ecbce707962f1e4d183203377280493c0d6c3c2 |
| cp932: c350-oracle-r1-cp932-author-review.json | 6c7f6132aaed1f625eb3ac2be4d5b17e94350e2d64adfa17b75006062fac644a |
| static: c350-oracle-r1-static-author-review.json | bb07e562458c8754fc13272daf120b64ced53f187a3ee8d68f42a572399bcd04 |
| avx512: c350-oracle-repair-avx512.json | 282adeae3d4b16707628cca36ba33af9c49871fa528783bd2c30c0b411840e5a |
| avx2: c350-oracle-repair-avx2.json | afdbc97f4f48a514ef88ce91c63b68c293ac493b64c7545d9361120b4360f310 |
| default: c350-oracle-repair-default.json | e9be640e51ad1abeb7d8e5bfc26ad4f085fa158923fb568b3a5facef016a3255 |
| original avx512 reproduction: c350-hash-reference-avx512.json | debd6312cd248245e05d20954258742155c3bf161b9f7c9f0f92473f948acead |
| original avx2 reproduction: c350-hash-reference-avx2.json | 6d7e90439be93bbce41262b3c0a9dbade97e42f8952d382830c25db9b43806c9 |
| original default reproduction: c350-hash-reference-default.json | 83e3a4c564774bf3f209016b4a2669036c860ea1d9d1763ae6ae28fa3d41c22e |
| actual PowerShell 7.5.4 parsing: c350-oracle-r1-powershell-parse.json | b66f9b6ab468d0181598dd3fe3b5fbd81535ead4b54056d3d3fe7b7a10af674e |

## Remaining evidence and resumption boundary

Obtain the original FAIL: test_... header and its assertion traceback, preferably
the complete failed module log and validation/plan identity. Match this to the
historical source before declaring the Windows cause confirmed.

After an explicit, reviewed same-C resumption registration, a new UUID attempt
must execute one complete native Validate. No passed-prefix receipt reuse,
partial-suite restart or mixing evidence across attempts is permitted. Execute
may only reuse that same successful attempt's validation closure. Preserve both
old and new attempts; stop again on error/SKIPPED. C351 remains unregistered.

The source/checkpoint/integrity hash comparisons remain byte exact. Only this
independent arithmetic oracle's numeric equivalence check is repaired.
