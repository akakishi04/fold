# Verification boundary v1

Status: implemented for author review; **not natively qualified**. This is an
operational change after accepted C350, outside the scientific C-series. It does
not execute C351 or register a passing scientific result. The authoritative
handoff determines whether the operational source is merely PREPARED or has
passed independent review and become READY.

Operation: `C350-VERIFICATION-BASELINE-1`.

## Purpose and claims

The accepted C350 result remains a valid negative scientific result under its
original execution identity. This boundary creates a separate, prospective
certificate for reusing historical **software evidence**. It never changes a
historical receipt to claim that its tests ran at a newer HEAD.

The initial qualification executes the complete accepted 7010-test inventory in
251 fresh module processes once, against the exact accepted C350 source tree and
its historical control documents. It separately executes all current shared
verification contracts against the current invocation source. It reconstructs
the saved immediate C350 scientific result without neural execution. C350 cohort
training is not rerun; historical test fixtures may perform their original toy
training as part of those unchanged software tests.

The new certificate distinguishes:

| Evidence | Identity and meaning |
| --- | --- |
| Accepted historical C350 run | Original scientific execution and published acceptance; negative scientific gate |
| Newly executed historical software checks | Accepted C350 source HEAD under the newly fingerprinted native runtime |
| Newly executed current contracts | Current invocation HEAD and its actual, enumerated shared contract tests |
| Direct input integrity | Bytes actually consumed by this qualification, held under native read leases |
| Cold ancestral artifacts | Retained historical evidence; no claim that all unused payloads were reread |
| Prepared C352 files | Reviewed/protected invocation source, explicitly unqualified as scientific or software baseline evidence |

A certificate is not sufficient to release a new objective, a changed serializer,
or a changed model. Each future consumer must check its current control state,
execute its own contracts and affected integration cases, hash its direct inputs,
and independently verify its deciding outputs.

## Fixed historical identity

| Field | Value |
| --- | --- |
| C350 execution HEAD | `5ace50aa451bca94f37e4b6438285b66c8b591a6` |
| C350 tree | `c788e84a1241f56fff269d34f63ab0fc3fe92288` |
| C350 publication HEAD | `7b0aaea30269e3e08f89b59adda948e5ab2944c6` |
| C350 acceptance HEAD | `8367f1da57962fa61a64d05ec6cfcf1f68669e93` |
| Primary summary SHA256 | `aab3c8e03228b60167ea8a7f06a13584bc7bafb5d5173ee92aa26b3914a44b95` |
| Execution envelope SHA256 | `ee393709d7a641d3fd25a09ed4ebcf53ecd5bbeb7ecb835e2de519b567930cf3` |
| Accepted ordered 7010 test IDs | `c3610cee07be9d4a7d654b29a0b5e5cef6e812f547f37d203ad3e0046eebc6b6` |
| Accepted 972-source map | `d89f6a685c8717bdf433e491889777fc21f200339cad8735cb72f8844f2ddeb4` |
| Accepted 507-file validation closure | `cd704a1bda9a7cf9a1d5e61cb3da7d11011653d9fbc916479d15bf12a4fc3b97` |

The native C350 folder is
`runs/c350-query-swap-aux-86ca8651c96d4eefb5f79c8ec66b4625`.
Its primary/envelope, actual original closed proof files and immediate science
outputs must still exist. The accepted verifier checks its original canonical
run-folder identity; moving those files into an arbitrary reconstructed folder
does not satisfy the original proof. This implementation does not offer a
relocation or archive-repair bypass.

The original runtime receipt registers Windows Python 3.13.15, Torch 2.10.0+cu130,
NumPy 2.3.5, CPU float64 and two threads. It did not record a full historical DLL
fingerprint. This boundary does not infer one retrospectively. The new native
qualification establishes its own strengthened runtime identity.

## Source and dependency boundary

`tools/verification_boundary.py` inventories every regular tracked file, its Git
blob, raw SHA256 and byte count. This includes historical tests, imported test
fixtures, helper modules, launchers and immutable documentation. The scientific
972-source map alone is not used as a test cache key: 83 of the accepted 251 test
module files are outside that scientific map.

The current snapshot has three explicit partitions:

1. `frozen`: conservative reusable baseline anchors.
2. `controls`: mutable handoff/protocol and publication namespaces, checked
   currently but never treated as an old test's current-state PASS.
3. `unqualified_consumer`: exactly the prepared C352 OWN3 listed in
   `NON_BASELINE_CONSUMER_FILES`. Their bytes are source-reviewed and held during
   qualification, but Q1 neither executes their contracts nor calls their science.

Only the three named C352 files get the third treatment. There is no wildcard
that exempts arbitrary future scientific source. Current contract plans contain
only the four named verification modules, and current worker/import audits reject
loading the unqualified C352 science or test module.

The historical snapshot has no mutable or unqualified partition: all its files
are the exact historical tree. A new local clone under the attempt directory
preserves the original `feat/sft-target-loss` branch name and control documents.
It uses the existing local object store; there is no network clone. Its checkout
sets `core.autocrlf=false`, verifies all blobs and bytes, and does not mount old
`runs/` artifacts inside the clone. The current checkout is not reset or modified.

Uniform LF or CRLF worktree representations may match the same Git blob. Raw
SHA256 is still recorded and must remain identical for later reuse. A line-ending
conversion after qualification therefore invalidates a reusable raw-byte anchor.
Symlinks/junctions, untracked executable source in project import namespaces and
loaded repository modules outside tracked protection are rejected.

Future consumer changes to the explicit unqualified OWN3 require exact current
Git blob pins and execution of that consumer's current contracts. Disjoint new
files require both exact declared path additions and their current blob pins.
Changing a frozen helper, existing package initializer, fixture or shared runner
requires requalification or a separately reviewed successor boundary. It cannot
be made safe by adding its old name to an additions list.

## Current contracts and proof format

`CURRENT_TEST_MODULES` is the literal selection:

- `tests_lm.test_verification_boundary`
- `tests_lm.test_verification_baseline`
- `tests_lm.test_verification_publication`
- `tests_lm.test_verification_transition`

The runtime builds the real loaders, derives ordered test IDs and rejects empty,
duplicate or foreign-module inventories. No current test count is hardcoded.
The historical plan must exactly match the accepted 7010-ID digest and 251
modules. The existing single preregistered C204 exclusion is preserved; no other
historical test is excluded or changed.

Every selected module gets a new ordinary interpreter, an exclusive log and a
closed JSON receipt. Actual started IDs and actual successful IDs must equal the
planned IDs in order. Failures, errors, skips, expected failures and unexpected
successes must all be zero. Setup failures, partial execution, a native crash or
an omitted receipt stop the qualification.

Each receipt and its single begin/complete log markers bind the scope, source
HEAD, invocation HEAD, plan digest, module/index and process IDs. A launcher PID
must equal the worker PID, or the worker's direct parent PID for one Windows venv
redirector hop. An unrelated process is rejected. Closed receipt/log hashes are
included in the certificate. Current and historical success sequences remain
separate; their counts are not merged into a misleading current-HEAD result.

Workers use `-I -B -X faulthandler` and a fresh unused `pycache_prefix` before
imports. This excludes ambient user/PYTHONPATH entries and prevents reading a
stale project bytecode cache. Streams use UTF-8 explicitly. The per-module limit
is 1800 seconds; stage workers have a 3600-second limit. A timeout kills the worker
tree, preserves the log and fails. There is no automatic retry or process-pooling
fallback.

## Runtime identity and cost

The native launcher requires PowerShell Core 7.3 or later and the project's
`.venv-py31315/Scripts/python.exe`. Runtime identity records Python build/ABI,
executable/prefix, Windows build, architecture, Torch/NumPy builds and backend
configuration, deterministic mode, thread settings, numeric precision and
encoding, a small numerical-environment allowlist and a PATH hash. It does not
dump arbitrary environment variables or credentials.

The fingerprint hashes **actual installed bytes**, not merely package RECORD
claims: the interpreter and base files, stdlib, extension DLL directory, all
regular venv files including site packages, Scripts and `pyvenv.cfg`, PowerShell installation, Git
executable and its bin/exec-path helper directories. Ordinary source-backed
bytecode caches are excluded because isolated workers use a fresh cache prefix.
Sourceless bytecode is hashed: a fresh prefix alone does not prevent it loading.
Nonproject import search
paths outside these Python roots are rejected. This is an explicit runtime
boundary, not a full Windows installation or kernel-image hash.

The full fingerprint runs in the qualification parent and in the fresh verifier.
It does **not** rescan the runtime once per each of the 251 historical modules.
Parent native read leases keep these source/runtime bytes fixed across workers;
workers bind the same lightweight interpreter/configuration identity. Final
uncached reference rereads complete each held session.

An analogous author-environment metadata scan counted 15,595 site-package files
with 1,057,465,469 payload bytes and 2,052,639 canonical metadata bytes; stdlib 747
files/16,423,127 bytes; PowerShell 627 files/192,473,406 bytes. These are Linux
author-environment counts, not a native Windows measurement or a predicted
runtime. The CUDA native installation may be substantially larger. Native logs
record actual runtime file count, payload bytes, metadata bytes and elapsed
fingerprinting time. The certificate is bounded at 8 MiB to fit within the
publisher's 10 MiB text-log budget; exceeding that bound fails qualification.

## Direct inputs and historical proof verification

The initial direct closure contains **518 files**:

- Original C350 primary summary and execution envelope: 2.
- Original closed validation proof closure: 507 (505 regression proof files,
  validation receipt and closed validation log).
- Immediate C350 science outputs: 6.
- Canonical dataset and original/interior prompts from C329: 3.

The original accepted C350 verifier reconstructs and checks the 507-file proof
closure and its saved native preflight receipt. It receives the historical source
HEAD and the original native folder. It is not asked to rebuild recursive parent
snapshots or execute ancestor semantic verifiers. The exact raw data-file hashes
come from the fixed-hash C350 primary's accepted input map; semantic JSON digests
are not substituted for raw file hashes.

The immediate C350 semantic checker reads the saved science outputs and these
three data files inside the accepted `no_neural` guard. Its reconstructed summary
must equal the saved primary summary. Candidate 3/5, nonregression 114/120,
strict-interior gains zero and the ceiling observation remain the accepted
negative result. No weights are installed for a new evaluation and no cohort fit
is invoked. Scientific outputs, direct inputs and helper dependencies are checked
before use and remain under native read leases.

The certificate also records the old 11219-input map's identity, but does not hash
all 11219 cold payloads again. Any future calculation that actually consumes an
additional historical artifact must add it to that calculation's direct closure
and verify its bytes before use.

## Lifecycle, failures and independent verification

The dedicated entrypoint is `tools/invoke_verification_baseline.ps1`. Existing
scientific dispatchers and `publish_experiment_log.ps1` remain unchanged.

Before a formal log or attempt is created, preflight requires:

- The expected current HEAD, correct branch and clean tracked tree.
- One authoritative Formal state section with no scientific ACTIVE entry.
- One Operational state section containing the exact READY qualification token,
  `post_authoring_review = PASS` and an ancestor `reviewed_source_head`.
- All noncontrol tracked blobs unchanged since that independent source review.
- The registered native tools/interpreter and accepted C350 files available.
- No existing same-qualification/same-HEAD attempt marker.
- No already published Q1 log awaiting review, including after a HEAD change.

`PREPARED` or review `PENDING` is not executable. Historical ACTIVE illustrations
outside Formal state do not select an experiment. The eventual user command must
bind the final reviewed readiness HEAD; this document does not supply one.

After successful preflight, an exclusive marker under
`runs/verification-attempts/c350-baseline-<InvocationHead>.json` records the chosen
unique folder. Power loss before publication leaves this marker behind, so
repeating an old command cannot silently start a second attempt. The marker,
folder, logs and partial artifacts are preserved. Recovery requires review; there
is no delete-and-retry or automatic resume path.

The qualification folder is `runs/verification-c350-baseline-<32hex>/`. Its formal
`qualification.log` is published only after the pipeline closes. Executed failures
are published too; preflight SKIPPED invocations do not call the publisher. The
separate operational publisher copies only console text and its small metadata
record to `docs/verification-run-logs/c350-baseline/latest.*`. A published reported
PASS still awaits independent acceptance; it is not scientific adoption.

After both test scopes complete, the runner writes a CANDIDATE certificate. A new
verifier process independently checks source maps, the full current runtime,
direct byte closure, all current closed module proofs, current loader IDs, native
cleanup proof and a fresh saved C350 reconstruction. Its receipt binds the exact
candidate digest and its process identity. Final input/source/runtime rereads
must succeed before a QUALIFIED certificate is written or a PASS token emitted.

The successful log includes the full inspectable
`qualification_certificate_record = {...}` once, plus the local file path/SHA256.
No model tensors or raw datasets are published. Failure has no qualified
certificate or PASS claim. Future acceptance must review this exact certificate
and pin its immutable SHA256; mutable `latest.log` is not a reuse key.

## Consumer API

The shared call is:

```python
certificate = load_verified_baseline(
    root,
    certificate_path,
    expected_certificate_sha256,
    expected_head=current_invocation_head,
    allowed_additions=registered_new_paths,
    consumer_source_pins=registered_current_consumer_blobs,
    hash_file=held_native_cache.sha,
)
verify_direct_inputs(root, current_direct_descriptors, held_native_cache.sha)
```

The consumer supplies a reviewed certificate hash and exact current unqualified/
new source pins. Runtime bytes are always checked currently through `hash_file`;
the API does not accept an arbitrary old runtime dictionary as current evidence.
Held native leases must cover deciding work and the final rereads. The default
plain hash function supports a point-in-time read-only audit, not an ongoing
locked scientific execution claim. Software tests mock runtime collection
explicitly; there is no production author-platform fallback.

The consumer guards its own current registered operation separately. It does not
require the old qualification's READY token after qualification has been accepted.
It records its actually executed current tests and explicitly references inherited
baseline evidence. Changes to runtime binaries/configuration, frozen source,
unknown dependency closure, unexpected native faults or archive corruption require
investigation and a named new qualification; no silent fallback promotes a
partial result.

## Measurement and limits

The original published C350 log reports 3967.401 seconds for its full historical
regression. Three input-cache lifetimes total 7477.106 seconds, including tests,
training and reconstruction; those lifetimes are not hash CPU time. Each original
11219-file session had 22,697,109,086 unique bytes and 45,394,218,172 reference-read
bytes. The latter includes two reference passes. It is not unique storage or
physical disk I/O. See the accepted [C350 console log](experiment-run-logs/c350/latest.log)
and [transition review](verification-transition-review.md).

A tenfold improvement remains an unmeasured target. Removing regression alone
does not imply a tenfold speedup for C350's whole training workflow. This first
qualification still pays for the full historical suite once and a conservative
runtime fingerprint. Later current-scope runs can measure the value of the
evidence boundary on the same native machine. Stage times and actual hashing
byte counters must remain separate from native test-body times and total wall
time. Author fixtures, source inspection and PowerShell parsing are not native
qualification, a scientific rerun or a speed measurement.
