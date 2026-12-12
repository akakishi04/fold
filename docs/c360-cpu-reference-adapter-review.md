# C360 frozen CPU reference adapter: software preparation

2026-12-12 (Japan time). Stage: **V5-F support / operational transition**.
Status: **PREPARED / SOFTWARE REVIEW PASS / STANDALONE NATIVE CHECK WITHDRAWN**.
No scientific experiment is ACTIVE; C361 is not registered.

Workflow update, 2026-12-12 (Japan time): the user rejected standalone
software-test-only rounds. The previously issued 14-case native command is
withdrawn; its result remains unreported. Continue preparing the full
precision/runtime experiment without waiting for that isolated check. Required
native current tests belong inside the reviewed end-to-end invocation, followed
by registered measurement and evidence publication when prerequisites pass.
The earlier software review below remains historical preparation evidence.

## Implemented boundary

The [separate adapter](../fold_lm/v05/c360_cpu_reference.py) accepts one
`FinalOwner` from the [prepared parent loader](../fold_lm/v05_benchmarks/c360_final_parent.py).
It validates identity, the canonical state bytes/digest, full native parameter
schema and finite float64 values before constructing an independent CPU owner.
It copies every tensor, disables parameter gradients and training mode, and
executes forwards in inference mode. The original C360 model, core, writer,
evidence validator and accepted tests remain unchanged.

| Contract | Implementation |
| --- | --- |
| Owners | Native GRU64, Core64 and GRU88 shapes; registered seeds 360001..360003 |
| Arithmetic | CPU float64 only; original GRU, normalization, decoder and core operation order |
| Core64 | Zero local working state at every position; exactly two route-zero updates |
| Causality | GRU continuation API retained; returned hidden stops at the last non-PAD input |
| Evaluation | Original window128 packer; right padding; batch size 1..8; hidden reset for each independent window |
| Export | Only valid-target logits, labels and ordered window IDs |
| State checks | Constructor and evaluation-boundary full fingerprint; per-forward frozen-parameter/topology/finite checks |
| Work counters | Successful forwards and core calls for this instance; not a complete execution budget |

`FinalOwner` is constructible. Its byte digest does not authenticate the
seed/arm association or establish that it came from the native parent artifact.
A future scientific consumer must bind the complete nine-owner result of the
authenticated loader, direct input descriptors, parent leases, source and runtime.
This component does not provide that execution authority or protection.

PyTorch parameters remain Python-accessible. Gradient freezing prevents normal
training, not arbitrary caller writes. `assert_parent_state()` detects finite
state changes; the evaluator runs it before use and in `finally`. A consumer
must exhaust or explicitly close the evaluation generator, and must include
construction, copies, validation, fingerprinting and all additional reads/forwards
in its cost report. The adapter is not a kernel-only benchmark.

## Current software evidence

At parent source `2affd1e6b109ce63e3aa30f4a4835237a6fdd794`, the user reported
completion of the previously issued eight loader tests. No native console log
was supplied or published for that small software command. This report is kept
separate from independently observed evidence.

An independent reviewer refetched the exact remote loader/test/evidence bytes,
verified their Git blob identities, and ran the actual eight-case suite:
**8/8 PASS in 3.824 seconds**, Linux x86_64 / Python 3.12.16 / NumPy 2.3.5.
The review found no blocker within the prepared, authenticated-snapshot scope.
It did not qualify native filesystem leasing, GPU execution or scientific use.

The [new adapter fixtures](../tests_lm/test_v05_c360_cpu_reference.py) ran
**14/14 PASS in 7.817 seconds** under the existing author environment:
Linux / Python 3.12.16 / Torch 2.10.0+cpu / NumPy 2.3.5, two CPU threads.
The suite restores the prior thread setting. Pyflakes reported zero findings
for the new adapter and test file. The independent review below separately
checks committed remote bytes and executes the combined 22-case suite.

These tests construct freshly initialized models with `fixture=True`, using
native dimensions and invented byte sequences. They cover all nine seed/arm
identities; parameter preservation; logits and continuation hidden; suffix
causality; last-valid hidden under padding; observed two-call local core reset;
multi-batch target ordering/masking and hidden reset; independent storage and
RNG preservation; frozen inference; serialization/replay; malformed owner,
tensor, input, hidden and runtime-state rejection; and state-mutation detection.
Reference comparisons use `rtol=0, atol=1e-12`. Same-backend restored replay and
unchanged-prefix cases also pass exact comparison in this environment.
This is a fixture tolerance, not a float32/GPU compatibility threshold.

No native learned C360 tensor, registered corpus or saved logits were read.
Optimizer construction, backward, updates and fitting were all zero. No accepted
science or Q1 suite was rerun. The Linux checks do not substitute for the retained
Windows Python 3.13.15 / Torch 2.10.0+cu130 environment; its new 14-case adapter
check has not yet been reported.

## Post-authoring review

adapter_post_authoring_review = PASS
adapter_reviewed_source_head = 06040e916ba71e1fbdab6e0efa713a596cce9c79

A reviewer who authored neither implementation nor tests independently cloned the
remote repository and checked out this exact source HEAD. Actual unittest loader
enumeration found 8 loader cases and 14 adapter cases. Their combined execution
passed **22/22 in 12.266 seconds**, under Linux x86_64 / Python 3.12.16 /
Torch 2.10.0+cpu / NumPy 2.3.5. There were no failures, errors or skips.
Pyflakes reported zero findings for the adapter, its fixtures, the parent loader
and its fixtures, and the three called implementation dependencies. Import also
succeeded while `torch.nn.Module.__init__` was patched to reject construction.

| Reviewed file | Git blob | SHA256 |
| --- | --- | --- |
| `fold_lm/v05/c360_cpu_reference.py` | `35cc284270ea54e0143ffa8413dd7329c7084f40` | `ba9429b6a1f7507227cdb35bf7a3eb621b4f7ad563b772f890da3c7a58342540` |
| `tests_lm/test_v05_c360_cpu_reference.py` | `8e017a64b6a544703e294b4ecead4a2dd3038230` | `1fb17349dd96502ebedd50ae606ac7fff3cf4984d7cb71a966bdfba9b09635e0` |

The review compared the actual forward, packer, core and parent-writer semantics;
checked input/state ownership, generator cleanup, provenance boundaries and the
repository import closure; and found no blocker within this software scope.
Remote comparison showed exactly the two new code/test paths, this document and
the handoff. Accepted source/tests were unchanged, and the independent checkout
was clean after checks. At that point, this PASS permitted the proposed native 14-case software
check, not native learned-model evaluation or scientific activation. The later
user workflow decision above withdraws that standalone handoff without changing
the review's historical observations.
The subsequent review/handoff publication changes documentation only.

## Remaining work before a scientific precision/runtime run

1. Include the necessary native software fixtures in the full experiment's
   reviewed prerequisite phase; do not issue them as a separate user round.
2. Implement separate CPU float32 and GPU float32 execution/validation paths.
3. Fix numerical tolerances, measured workload, replay/warmup/timing budgets,
   output descriptors and runtime/GPU protection before observing native outputs.
4. Protect every deciding repository dependency and direct input. This adapter's
   current call path uses `c360_final_parent.py`, `c360_core_evidence.py`,
   `causal_byte_core_ablation.py`, `modules.py` and their package initializers;
   it does not call the evidence module's lazy corpus/specification helper.
5. Complete the full precision/runtime consumer's independent implementation
   review and a separately registered execution contract/launcher. Keep [the bridge design](runtime-precision-bridge-design-after-c360.md)
   unregistered until those conditions are complete.

There is no numerical result for native learned weights, speed result, GPU
qualification, architecture superiority, or Gate F/G advancement from these checks.
