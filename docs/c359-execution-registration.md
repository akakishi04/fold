# C359 native execution registration

Revision: **C359-R0**. Stage: **V5-F-CAUSAL-BYTE-BASELINE**.
Experiment: **C359-v5f-causal-byte-baseline**.

The [scientific preregistration](c359-causal-byte-baseline-preregistration.md)
and [data contract](c359-data-contract.md) fix the question and input bytes.
This contract specifies the native execution, current software checks and
saved-evidence verification. Scientific activation requires the authoritative
handoff's unique C359 ACTIVE entry and independent post-authoring review PASS.
Prepared source alone does not authorize a scientific run.

## Reused evidence and preserved source

| Identity | Fixed value |
| --- | --- |
| Q1 invocation | `ddf81e1d1df34ab71fda7be17e700a4275839ad0` |
| Q1 reviewed source | `1eb7d84f5f0174d318b1c0107aa6d36bdb20043c` |
| Q1 publication | `8c1eddf87835877e32febc18376dd4d6f823fea3` |
| Q1 certificate SHA256 | `c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5` |
| Accepted C358 documentation HEAD | `5bbbb3d9ea4987c19f3d46ac27ad935394377916` |
| Accepted C358 scientific HEAD | `65a72fea7afe257ddf3b48bb88da86f5f2ae6743` |
| C358 publication | `08b046ccbacb5fcb57b3e0c1bbe5f7c619de3c3a` |
| C358 summary SHA256 | `b973203606c377256b7d62d514608f6afdb4db848e4d9490c4b90608ffaaa6c7` |
| C358 envelope SHA256 | `90126e03a646cbc2539596c64763f3a1f1bc320aa296c1702eb361bde221937a` |

The retained certificate is
`runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json`.
Q1's 7010 historical checks and 80 shared checks are **reused evidence**, not
tests executed at C359. The complete qualified runtime bytes and current source
are revalidated in the parent and fresh verifier. All 2210 noncontrol blobs at
accepted C358 are preserved. The parent acceptance adapter reads the immutable
tracked C358 log and metadata, not the parent's native model or run archive.
C358 remains a valid negative; C351 stays deferred and unexecuted.

The explicit additions are C358's 91 additions, its two accepted-result and
research-decision documents, and the 15 paths in `c359_execution.NEW_PATHS`.
Every direct/lazy repository dependency must be in the complete source snapshot
and the appropriate frozen or explicit-consumer pins. The current caller cannot
discover arbitrary additions and retrospectively call them registered.
Frozen helpers, package initializers and historical tests are unchanged.

`registration()` embeds the complete science specification, dataset manifest
digest, input paths, own paths, current modules, budget, timeout and claims.
Its canonical SHA256 must equal the fixed `REGISTRATION_SHA` literal before
preflight or worker execution. The current source HEAD and all source blobs
are separately held in `context.json`. Scientific records bind that map's
canonical digest rather than repeating thousands of pins in every artifact.

## Native environment

Use the qualified Windows checkout on `feat/sft-target-loss` and its
`.venv-py31315/Scripts/python.exe`: Python 3.13.15, Torch 2.10.0+cu130,
NumPy 2.3.5, CPU float64, two threads and deterministic algorithms.
PowerShell Core 7.3 or later is required, subject to the exact qualified
installation identity. No package installation, GPU fallback or implicit
precision change occurs. Both parameter and output tensors are checked for
actual CPU/float64 placement; the runtime declaration alone is insufficient.

Workers use `-I -B -X faulthandler`, explicit UTF-8 streams and fresh unused
`pycache_prefix` paths. Every current test module, the scientific producer and
the independent verifier get separate ordinary interpreter processes.
PID or the single Windows venv redirector relation binds workers to launchers.
Each module has an 1800-second limit; science and verification have 7200-second
limits. Timeout kills the supervised process tree and retains its evidence.
No timeout, crash or scientific failure causes an automatic retry.

## One user invocation, with data preparation before science reservation

The unchanged `invoke_active_v2.ps1` resolves the authoritative ACTIVE entry
and invokes the reviewed `invoke_c359.ps1`. Both dispatcher and selected
launcher must pass PowerShell AST parsing. The new launcher also parses the
unchanged publisher before invoking Python.

Before formal logging or an exclusive scientific attempt, preflight checks
ExpectedHead, branch, clean tracked tree, registered source, accepted parent,
Q1 runtime identity and the reviewed-source bridge. Only README, handoff and
readiness can differ from the independently reviewed source at activation.

Preflight then calls the bounded data preparer for
`data/c359-wikitext-byte-v1`. Its archive, normalized documents and manifest
stay in the ignored data directory. The exact three files `archive.zip`,
`documents.json`, and `manifest.json` become scientific direct inputs.
The data contract fixes URL/version, transport byte ceiling, archive and member
hashes, parsing, deterministic document selection and cross-split audit.
Matching cached bytes can be reused. Bad or partial bytes cannot be silently
replaced with a different corpus, split, encoding or content version.

A data acquisition/preparation failure ends as **C359_PREFLIGHT_SKIPPED**:
no scientific fit, attempt reservation, formal execution log or log publication.
After preparation the source is checked again. Only successful preflight can
create the exclusive `runs/c359-attempts/` directory and its HEAD-named marker.
Even a crash after creating that directory but before writing the marker blocks
an automatic second attempt across later HEADs.

The unique scientific folder is
`runs/c359-causal-byte-baseline-<32 hex characters>/`.
The marker binds that folder, invocation HEAD, revision and certificate digest.
Links/junctions and noncanonical attempt paths are rejected.

## Current software contracts

The current loader consists of these five modules:

- `tests_lm.test_v05_c359_wikitext_data`
- `tests_lm.test_v05_c359_causal_byte_baseline`
- `tests_lm.test_v05_c359_causal_byte_science`
- `tests_lm.test_v05_c359_byte_evidence`
- `tests_lm.test_v05_c359_execution`

The actual loaders enumerate ordered IDs. Empty, duplicate or foreign-module
tests are rejected. Planned, started and successful IDs must be identical in
order, with zero failures, errors, skips, expected failures or unexpected
successes. A module count is not substituted for execution evidence.
Each module writes a closed receipt and log bound to source, context, plan,
module/index and process identity. Synthetic tests use invented byte windows
or complete replacement corpus fixtures. They are not registered-data fits.

One integration contract exercises the real native dtype/ownership/Adam guard
with invented bytes, one update, JSON checkpoint/reload and a second update.
It preserves the same model and optimizer identities and checks observed work;
it does not bypass the native guard with a fixture configuration.

## Scientific ownership and work

There are three logical fitted owners, seeds 359001, 359002 and 359003.
Each fits exactly 512 Adam updates, batch size 8 and a 128-position window.
The midpoint at step 256 is saved and reloaded into the same model/optimizer,
with source/data/configuration, optimizer moments, step, RNG and next sampler
indices checked before continuing. No additional fit is created by resume.

The native observer accounts for nine model constructions: three fitted owners,
three INITIAL evaluation owners and three final-JSON replay owners. There are
exactly three Adam optimizers, 1536 training forwards, 1536 backwards and 1536
updates. Every optimizer must own the complete parameter set of one registered
fresh owner; group edits and effective Adam settings are checked at each step.
The observed direct/replay forward total must equal the saved work summary.
Parameters and Adam moment tensors must be finite CPU float64; Adam scalar
step counters retain their registered CPU representation.

The only model inputs are observed token IDs and the explicit causal hidden
state where tested. No parent model, external weight file or memory session is
loaded. `torch.load` and `torch.save` are forbidden in this science scope;
registered finite tensor JSON provides the new-owner checkpoint ABI.
All fits complete and final states freeze before held-out evaluation.

## Saved artifacts and independent verification

The science directory contains the fixed plan, model records, training records,
evaluation records, three midpoint checkpoints, 18 raw-logit files, the artifact
manifest and validation summary. Raw logits are bounded local little-endian
float64 files; no raw text corpus or logits are expanded into the public log.

`artifacts-manifest.json` binds the 25 deciding science files by safe basename,
exact byte count and SHA256. The manifest and final validation summary are also
hashed by the execution consumer. Unexpected files, duplicate names, changed
bytes and missing files are rejected. The parent retains native read leases on
its deciding source/runtime/data and all closed outputs while the fresh verifier
checks them again.

The independent `c359_byte_evidence.validate_saved` path reconstructs target
locations, loss masks, deterministic training schedule, saved checkpoint state,
unigram counts, byte NLL, replay differences, work and fixed deciding conditions.
Its source imports no model and performs no neural forward or fit. A surrounding
guard rejects model construction/calls, optimizer construction, backward and
Torch checkpoint I/O. Native runtime fingerprinting still imports the registered
numeric libraries; it does not turn the saved verifier into a model execution.

All closed receipts and logs must agree with context and candidate digests.
The separate verifier completes its final uncached read before its PASS receipt.
The parent repeats closed-proof checks and completes its own final uncached
read before the last active/source guard and valid summary/envelope publication.
A failed final reread leaves no valid final envelope.

## Publication, validity and interpretation

Public science and execution summaries each have a 1 MiB bound. The unchanged
publisher accepts only a nonempty UTF-8 execution log of at most 10 MiB under
`runs/`, verifies execution HEAD and a clean tracked tree, then publishes only
`docs/experiment-run-logs/c359/latest.log` and `latest.json` in a dedicated log
commit. Scientific execution HEAD and later log-publication HEAD remain distinct.

A finite, correctly executed failure of a scientific threshold is a **valid
negative**. A source/runtime/input/proof/nonfinite/replay failure is an invalid
execution requiring same-C review. A transport failure after a local log commit
does not authorize retraining. Retain the attempt marker, local science files,
closed proofs and Q1 certificate in either case.

C359 evaluates bounded English byte-language learning by a core-free baseline.
It does not compare FOLD core, Shared Basis or alternative architectures,
establish general language ability, pass Gate F, adopt production behavior,
or grant automatic memory mutation authority.
