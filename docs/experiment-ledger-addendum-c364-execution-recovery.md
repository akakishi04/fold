# C364 R0 invalid execution — runtime-fingerprint recovery

2026-12-14 Japan time. **C364 INVALID EXECUTION; scientific result NOT JUDGED.**
Recovery remains C364. No new scientific condition or C365 is registered.
The current operational diagnostic state is authoritative in the handoff.

## Authenticated failed attempt

| Field | Value |
| --- | --- |
| Scientific execution HEAD | `71ef4589757814b3bd99d5a7e6568faf05751459` |
| Publication commit / recovery source anchor | `9d30523bd4a961d75aef0cf00d81e81a0f70af57` |
| Publication tree | `7be301ca916b3bad877d30d52cfddee8a1d39c1a` |
| Native console bytes | 9352 |
| Native console SHA256 | `9a04b9c69d45649001d1125f98493d48f93ad78407a5e5599320ffab192ab013` |
| Git-normalized LF console bytes | 9283 |
| Git-normalized SHA256 | `bc6afa0c828a9fd26a9e8a29b11f2eb0b19b3108a57b14130b04769b10c472b6` |
| Runtime error | `ValueError: qualified runtime changed` |
| Failure boundary | `verification_boundary.load_verified_baseline`, full runtime comparison |

Remote publication contains only the two C364 console/metadata files. Exact
CRLF reconstruction matches the published byte count and SHA256. There is no
evidence of transport corruption. The log reports `run_execution_valid = false`.
Its last hash-progress sample is244.365seconds; that is not a complete run-time
measurement or a scientific result.

The source path reaches this comparison before constructing the current test
groups, launching any current test worker or entering the scientific writer.
The console has no C364 context, phase, worker or scientific-summary records.
Thus **zero current test workers and zero scientific fitting/evaluation workers
started**. Prior author test/review successes retain their author-only meaning.
No native quality result, valid negative or model failure is inferred.

## Established cause and missing detail

Reservation compares the qualified runtime identity. The later held baseline
check compares that identity plus runtime roots, tool paths/versions and actual
installed-file bytes. The latter comparison failed. The published console does
not contain the observed fingerprint or a field/file diff, so the particular
changed component is currently unknown.

Independent source comparison with accepted C362/C363/Q1 finds no new C364
model import or dtype/thread mutation before this boundary. Repository paths
are excluded from runtime-search-path identity by the unchanged helper. These
findings do not establish which installed component changed; do not attribute
the failure to PowerShell, Git, Torch or an automatic update without a diff.

The accepted Q1 certificate remains at
`runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json`,
SHA256 `c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5`.
Its independently reconstructed reference inventory has18920files and
3622473468bytes, file-set digest
`e1b30610ae218578708a6376f8beec9092438a335a04f9d3221493483cb1ee78`.
It records Git2.44.0.windows.1, PowerShell7.6.10, Torch defaultfloat32,
two intra-op and24 inter-op threads. These are the expected values, not a new
observation of the failing machine.

## Minimal operational diagnostic

Additive source only:

- `tools/c364_runtime_diagnostic.py`
- `tools/invoke_c364_runtime_diagnostic.ps1`
- `tests_lm/test_c364_runtime_diagnostic.py`
- This recovery document and the archived prior handoff.

All noncontrol source at the failed publication remains unchanged, including
the entire C364 scientific recipe/registration, R0 executor/launcher, accepted
verification helpers and publisher. The prior handoff is archived byte-for-byte
at `handoff-history/c364-before-runtime-diagnostic.md`,63096bytes,
SHA256 `239a4a550218c8fcd8ce8d9e58fd795c3deb04c00080fdea4e96ab533e4d0c96`.
No original local attempt, model, console or certificate is removed or overwritten; prior Git evidence remains preserved.

The dedicated operational launcher is distinct from the scientific dispatcher.
Preflight requires the exact branch/HEAD/clean tracked tree, preserved source,
reviewed diagnostic control, Windows isolation and the authenticated accepted
certificate/publication. It deliberately does not require runtime equality:
that mismatch is what it must observe. Preflight completes before the new
diagnostic console is created or published. It reserves a separate exclusive
`runs/c364-runtime-diagnostic-<UUID>` directory; the original C364 attempt is
untouched. There is no automatic retry or automatic scientific continuation.

The diagnostic uses the unchanged runtime identity and inventory collectors.
Identity and inventory are attempted independently: a version/identity exception
is reported and cannot prevent collection of useful inventory differences.
Collector failure cannot yield a complete match. The collector's usual
in-process thread/determinism setup is retained; no installed package/tool,
qualification record or persistent runtime configuration is changed.

Differences cover top-level schema/scope, identity fields, roots/tools/versions,
file additions/removals and common-file size/hash changes. Complete counts,
component digests and bounded detailed differences are printed; the complete
observed inventory and report remain local. Any console detail truncation is
explicit. Hash progress is emitted during collection. This is a point-in-time
diagnosis, not a held qualification proof or a newly certified environment.

`observed-runtime.json` and `report.json` have a combined32MiB cap. Console
detail is capped at1000rows/8MiB, retaining complete difference counts and an
explicit truncation flag. The console identifies the diagnostic output folder.

The diagnostic reports MATCH, MISMATCH or incomplete collection separately from
execution validity. **Even MATCH does not start science, reopen the original
attempt or qualify the environment.** It never constructs a scientific model,
fits, evaluates registered data, runs the74 current checks, or replays the7010
historical checks. Scientific result stays NOT_JUDGED.

## Publication and review

Console is explicitly labeled `C364-RUNTIME-DIFF-DIAGNOSTIC-ONLY`, with
`scientific_executed = False`, `runtime_modified = False` and
`qualification_certificate_modified = False`. The unchanged publisher writes
the new console and publication metadata to C364 `latest.log/latest.json`.
The previous failed scientific console remains permanently available at commit
`9d30523...`, which is pinned above and by the diagnostic. A later diagnostic
publication is not a replacement scientific result or acceptance of R0.

Implementation and targeted invented tests are completed on the author side.
All16 diagnostic tests pass; both new Python files have zero pyflakes findings,
and the launcher passes PowerShell AST parsing. Tests include actual immutable
failure-publication authentication, same-size hash changes, collector errors,
type/metadata drift, output limits and exclusive reservation. No native scan,
historical/current scientific tests or scientific population is used by them.
Before handoff, independent review must fetch exact published diagnostic bytes
and confirm diff completeness, collection-error handling, no science path,
source/Q1/failed-log authentication, exclusive reservation, CLI/PowerShell
ordering, publication labels and clean stop. Activation changes only mutable
controls after that review. No unqualified science command is handed out.

The native diagnostic is necessary because the remote failure log omits the
observed runtime. This is the actual-failure recovery exception in conversation
protocol0.2c/0.3, not a new series of software-only success rounds.

## Decision after the diagnostic

Retrieve and audit the new publication, compare expected/observed differences,
then decide the smallest concrete recovery. A known restorable installation
change can be considered only after identifying its exact bytes and impact.
If the installed environment is intentionally different, use an explicitly
reviewed new qualification boundary; never replace the certificate hash or
filter changed files to make the old check pass.

Do not edit the runtime blindly, delete caches/packages speculatively, rerun Q1
without a reason, or rerun the blocked R0 command. A later same-C scientific
recovery needs its own reviewed invocation/attempt handling and complete
unchanged scientific workload. Seeds, samples, models, comparators, thresholds
and gates remain fixed. Gate F and all previous accepted results are unchanged.
