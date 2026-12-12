# C361 R1 execution failure and R2 recovery

Recorded 2026-12-12 Japan time. Stage **V5-F-FROZEN-PRECISION-RUNTIME**.
This is **same C361 execution recovery**, revision **C361-R2**. R1 is
**INVALID EXECUTION / RETRY SAME C361** and its scientific result remains
**NOT JUDGED**. The mutable handoff records review and activation status.

## Authenticated R1 failure

| Identity | Value |
| --- | --- |
| R1 reviewed source | `11e923f6da2e38322abac7b74004d1c5867ae666` |
| R1 execution HEAD | `bcd9dfb94758a8e244bdb08db24f6ac28166733e` |
| R1 publication | `3d6e0758b52e2c90dcaa16ffd04367ce0615dca4` |
| Native console bytes | 15634 |
| Native console SHA256 | `2fab7f07399b194fa5ffa1c6bea781d57304a4dea6098ad2858579216471d1c0` |
| Reported context SHA256 | `a288b646adebea751d468e3d385ce1ce6ed41aa6c6684d31d30b1822db47a8c5` |

The immutable [console](https://github.com/akakishi04/fold/blob/3d6e0758b52e2c90dcaa16ffd04367ce0615dca4/docs/experiment-run-logs/c361/latest.log)
and [metadata](https://github.com/akakishi04/fold/blob/3d6e0758b52e2c90dcaa16ffd04367ce0615dca4/docs/experiment-run-logs/c361/latest.json)
were fetched independently. Their Git blobs, restored native CRLF bytes/hash,
execution/review bridge, exact failed IDs, input descriptors and prior recovery
descriptors agree. The native context itself was not remotely reopened.

The first current module ran its four registered real-import recovery tests.
All four failed, zero succeeded, and the remaining 93 registered tests were
not executed. Suite time was 38.141 seconds; its `module-00.log` worker exited
1 after 48.260261 seconds. Each failure reached the same final child assertion:

```python
assert not torch.cuda.is_initialized()
```

The preceding scenario-specific precision/readback/drift/model checks had
completed, but the whole tests remain FAIL. No worker success proof, GPU
prerequisite, learned-model job, scientific summary or numerical result was
produced. The parent reported `run_execution_valid = false`. Its initial input
integrity hashing had already read all 14 scientific inputs. R0's 83 observed
native successes remain observations within that earlier invalid attempt.

## Cause: metadata querying initialized CUDA on a CPU path

`configure_runtime("cpu")` unconditionally queried
`torch.backends.cudnn.version()` while constructing returned runtime metadata.
In the pinned Torch 2.10 implementation, a cold `version()` calls `_init()`,
which checks CUDA availability and device capabilities. Capability lookup calls
`get_device_properties()`, which calls `_lazy_init()`. Thus a metadata query
can initialize CUDA even without a GPU model or tensor.

The author CPU-only package has no cuDNN backend and returns from the other
branch. Earlier adapter tests also configured the runtime in `setUpClass()`
before their mocked no-probe assertion; on the native package that warmed
the version cache. The new fresh-process R1 tests correctly exposed the
production CPU-isolation defect. The author and reviewer missed this dependency
side effect; it is not a scientific negative or a reason to remove the assertion.

Source basis: installed pinned Torch 2.10
`torch/backends/cudnn/__init__.py` (`version`, `_init`) and
`torch/cuda/__init__.py` (`get_device_capability`, `get_device_properties`,
`_lazy_init`). Upstream references are the
[cuDNN backend](https://github.com/pytorch/pytorch/blob/v2.10.0/torch/backends/cudnn/__init__.py)
and [CUDA module](https://github.com/pytorch/pytorch/blob/v2.10.0/torch/cuda/__init__.py).

## Narrow repair and regression evidence

CPU configuration now returns `cudnn_version: null`, explicitly meaning **not
queried on this CPU path**. It does not invent a version or infer that CUDA is
unavailable. The GPU path queries the real version after its explicit precision
policy, CUDA initialization and runtime checks; exceptions still propagate.
R1's class-owned precision accessor and all strict IEEE checks remain in place.
CPU references can still be used in a process whose CUDA runtime was previously
initialized by an explicit GPU configuration.

Five fresh isolated subprocess tests cover the first/repeated CPU call without
cuDNN/CUDA queries, CPU use after explicit mocked CUDA setup, GPU metadata query
ordering, unavailable CUDA, and propagation of a GPU cuDNN metadata failure.
They install boundary guards before the first runtime configuration and use
actual Torch precision settings/readback. The first test failed against the
unmodified R1 production source and passed after repair. No real GPU was used
for these author fixtures. The existing four real-import tests are unchanged.

The repair also exposed a fixture dependency: the existing mocked-GPU test's
real cold `cudnn.version()` could call its mocked `get_device_properties()` a
second time. That failure was reproduced before correction. A single explicit
cuDNN version mock now completes that invented GPU boundary. Its 22 test IDs
and assertions are unchanged. No production prewarming was introduced.

## Both failed attempts are retained

R0's publication is authenticated from its immutable `c5b8f9e...` Git objects,
including exact registered blobs and native SHA256. Current `latest.*` now
belongs to R1 and is authenticated against `3d6e0758...`. R0's native marker,
log and context are separately read and held under native leases; their actual
descriptors must equal the descriptors in the authenticated R1 console.

R1's v2 marker identifies its old folder and is bound to execution revision,
HEAD and R0 predecessor. Its native log and context must match their registered
hashes. The R1 context must bind the same R0 recovery descriptors. Missing,
changed or linked files, unexpected markers, completed first-module proof,
later test output, GPU prerequisite output or learned-model output are rejected.

R2 uses `runs/c361-r2-attempts` and output prefix
`c361-frozen-precision-runtime-r2-`. Its exclusive v2 marker is bound to
`C361-R2` and the invalid R1 publication. Both old attempts remain in place.
The retained identities are checked before reservation, leased in the parent,
and rechecked independently under the saved verifier's leases. No old marker
is removed, no failed directory is reused, and no automatic retry is permitted.

## Unchanged science and complete invocation

The original R0 and R1 registration files remain byte-identical. R2's new
execution registration embeds the exact original scientific specification,
revision `C361-R0`, SHA256
`450412ee1dd7b8cc43ca55581c027cde6b238c121fbe3a0cbab3b871306cd070`.
All 14 inputs, nine owners, four pathways, 36-job order, thresholds, replay
criteria, strict precision policy, GPU prerequisite workloads, timeout and
2 GiB science-output limit are fixed. Science producers/evidence, Q1 and all
accepted/prepared source remain unchanged.

Permitted unaccepted source changes are the adapter, coordinator, launcher and
three fixture-boundary updates: the mocked-GPU version dependency, integrated
orchestration retainer mock, and historical R1 reservation/preflight adapters.
The latter retain their original IDs/assertions against explicitly frozen R1
fixture constants; new R2 tests exercise the actual R2 reservation and lineage.
Every other R0/R1 noncontrol file remains protected unchanged.

The current registration contains **113 tests in 11 modules**, counts
5/4/8/14/22/9/11/6/13/10/11. All run afresh; no R0/R1 test observations are
substituted for current execution. Its canonical registration SHA256 is
`1bd5a9452660a7be2eef4c25bfd8dda0b7532d0a9176c064ab8671993092d921`.

The single invocation performs all registered current tests, protected GPU
prerequisite, 36 frozen-model measurements, independent saved verification
(81 comparisons), and text-log publication. Measurement has 3240 forwards,
2160 core calls and zero training updates. Success between phases requires no
additional user command. A finite numerical miss remains a valid negative;
broken prerequisites or evidence invalidate the attempt. Native R2/GPU science
remains unexecuted until the reviewed native invocation runs.

## Author validation and review boundary

The combined 113-test author suite passed in 85.823 seconds on Linux /
Python 3.12.16 / Torch 2.10.0+cpu / NumPy 2.3.5. The actual loader's 11 groups
and all IDs match registration. Seven changed/new Python files plus the two
inline child scripts have zero Pyflakes findings. PowerShell 7.5.4 parsed the
launcher, versioned dispatcher and publisher. Draft independent source review
found no blocker. Final review must refetch the committed remote source; its
PASS and exact reviewed HEAD are recorded only in the mutable handoff. None of
these author fixtures is native GPU qualification or learned-model science.
