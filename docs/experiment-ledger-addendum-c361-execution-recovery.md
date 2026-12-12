# C361 R0 execution failure and R1 recovery

Recorded 2026-12-12 Japan time. Scope: **same C361 execution recovery**.
R0 is **INVALID EXECUTION / RETRY SAME C361**. Its scientific result remains
**NOT JUDGED**. R1 must receive independent review of its committed source
before a new user invocation is issued. The mutable handoff records readiness.

## Observed failure and preserved evidence

| Identity | Value |
| --- | --- |
| R0 reviewed source | `eb4c961bc790d8baf28ee53441f4b33c9412c8bc` |
| R0 execution HEAD | `2da8e70326fab601067cd9a29102fe0db383b13b` |
| R0 log publication | `c5b8f9ea0fa8ec009f01af8591be73f56c5a71db` |
| Native console bytes | 53982 |
| Native console SHA256 | `1ef2de5fea63655bdfd099e6a55e0cbe065d76b5c0a7d93b3e40e844fda18cf3` |
| Context SHA256 | `88074497788da798275547a183ba77a3eb5affdb7080cf1ffbb4f43182849e86` |

The public evidence is retained in the immutable publication commit:
[console](https://github.com/akakishi04/fold/blob/c5b8f9ea0fa8ec009f01af8591be73f56c5a71db/docs/experiment-run-logs/c361/latest.log)
and [metadata](https://github.com/akakishi04/fold/blob/c5b8f9ea0fa8ec009f01af8591be73f56c5a71db/docs/experiment-run-logs/c361/latest.json).
Independent audit verified their Git blobs, native CRLF size/hash, exact seven
test groups, record digests, success IDs and launcher/worker PID relationships.

All **83 current native tests** completed successfully in seven fresh workers:
8/14/22/9/11/6/13. These are observed successes within the failed R0 attempt.
They do not establish a completed lease closure, new GPU qualification, or a
scientific result, and are not substituted for R1's current checks.

The next GPU-prerequisite process exited 1 after 7.138241 seconds. It stopped
while constructing the first invented GPU adapter in library discovery:
`FrozenC361Adapter.__init__` → `validate_adapter` → `_check_runtime` →
`_precision_flags`. The exact exception was:

```text
AttributeError: module 'torch.backends.cudnn.rnn' has no attribute 'fp32_precision'
```

This occurred after CUDA initialization/device transfer but before discovery
model forwards, before the protected qualification fixtures, and before any
of the 36 learned-model jobs. No measurement phase, job receipt, completed
summary or scientific status appears in the log. The parent reported
`run_execution_valid = false`; log publication itself succeeded. Parent input
integrity hashing had already read the 14 retained inputs, so this is not a
claim of zero input-file reads. Learned-model restoration and scientific
measurement inference were not started.

## Root cause and narrow correction

The failure is reproducible with the real Torch 2.10 CPU package by explicitly
importing `torch.backends.cudnn.rnn`; GPU hardware is not needed to reproduce
the Python namespace collision. Torch's `CudnnModule` class owns the real
conv/rnn precision proxies. Importing the same-named `rnn` child module places
that module on the parent instance and hides the precision proxy. GPU GRU
`flatten_parameters()` performs this import during device transfer.

The original accessor failed after that import. If the import happened before
configuration, assigning `rnn.fp32_precision` could instead create an ordinary
Python attribute while leaving the real backend precision unchanged. The
recovery therefore corrects **both reads and writes**.

The adapter now resolves Torch 2.10's existing class-owned operator proxy,
checks its backend/operator identity, and uses its existing getter/setter.
It does not replace the actual RNN submodule, patch installed Torch files,
invent a fake precision attribute, ignore missing settings, or fall back to
another device. The same IEEE policy remains enforced before model forwards.

Source references: installed pinned Torch 2.10 source and the upstream
[cuDNN backend](https://github.com/pytorch/pytorch/blob/v2.10.0/torch/backends/cudnn/__init__.py)
and [RNN implementation](https://github.com/pytorch/pytorch/blob/v2.10.0/torch/nn/modules/rnn.py).
New CPU regressions use the real child-module import and independently inspect
actual backend state. They cover import before configuration, after configuration,
after model construction, and genuine backend precision drift before a forward.
Each runs in a fresh isolated process with bytecode writing disabled and a new,
unused bytecode prefix. No mocked RNN module or actual GPU is used in those
four reproduction tests. The earlier checks missed this real import ordering.

## Unchanged scientific contract

The original `c361-execution-registration.json`, scientific evidence module,
producer and preregistration remain byte-identical. R1's new execution manifest
embeds the **exact same scientific specification**, whose revision remains
`C361-R0`; the coordinator/attempt execution revision is `C361-R1`.

All 14 scientific inputs, nine owners, four pathways, 36 job order, numerical
thresholds, replay checks, precision policy, file layouts and resource budgets
remain fixed. The 9/6/9 nondeciding discovery and 21/14/9 protected prerequisite
budgets are also unchanged. Scientific measurement still has 3240 forwards,
2160 core calls, zero training, and an independent 81-comparison saved verifier.
No model result exists that could justify changing a gate or recipe.

All accepted/prepared noncontrol source through `d8ca896...` remains immutable.
Within the unaccepted R0 implementation, permitted edits are limited to the
precision accessor, coordinator, launcher and one added mock in the existing
orchestration fixture for the newly mandatory predecessor check. That fixture's
13 test IDs and assertions are unchanged; the predecessor check itself receives
new real-byte recovery tests. All other R0 source and scientific tests are
enforced unchanged. Q1 and installed runtime files are unchanged.

## One explicit R1 attempt, with R0 retained

R0's marker directory `runs/c361-attempts` and original run directory are kept.
R1 requires the exact R0 marker for the recorded execution HEAD. Its marker
identifies the prior run folder; that folder's native log and context must match
the published hashes, and it must contain no scientific job/summary output.
Links, changed evidence and unexpected attempt markers are rejected.

R1 reserves a new exclusive directory `runs/c361-r1-attempts`, a v2 marker bound
to execution revision and predecessor publication, and an output folder with
prefix `c361-frozen-precision-runtime-r1-`. Existing R1 reservations stop another
attempt even if the HEAD changes. No old directory is removed or reset.

The prior failure files are checked before reservation, then held under the
parent's native leases and independently rechecked under the verifier's leases.
The new context and final summary include their descriptors. R0 successes are
retained as historical observations; all R1 current checks execute afresh.

The same invocation runs current checks, the protected GPU prerequisite, all
36 frozen-model jobs, saved verification and text-log publication. It does not
return to the user between successful prerequisite phases. A finite scientific
threshold miss remains a valid negative; a broken prerequisite or evidence
boundary remains invalid. No automatic retry or next-C advancement is permitted.

Author tests are CPU fixtures and source/proof audits. Actual Windows/GPU R1
qualification and learned-model measurements remain pending the reviewed native
invocation. A log-transport-only failure is repaired from the retained log,
without repeating the experiment.
