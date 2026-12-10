# C358-R0 execution registration

**V5-F-COMMAND-CORE-ABLATION** · **C358-v5f-command-core-ablation**.

The [scientific preregistration](c358-command-core-ablation-preregistration.md)
fixes the two arms, corpus, costs and decision rule. The
[current handoff](experiment-ledger-and-handoff.md) alone authorizes an
invocation. Preparation has no scientific verdict.

## Seals and accepted evidence

| Binding | Value |
| --- | --- |
| Science manifest SHA256 | `40b719cdb52de155b437f18e641e5b71af4869d36cf0cdcbe8b2c458dd5db960` |
| Cases SHA256 | `772c789c985f3ab60fe24fd79b3f7bc3fab5a97b06b0a479176eca5856192e2f` |
| Registration SHA256 | `675d5aef7f21e3aea6d4a6b7f5d3e083d4effde3014979018cd90f83d612e284` |
| Ordered current test IDs SHA256 | `8c1c2da679770cb6a79d185c5ee9d09b95c73693940d5796fb2fbdc5ceb6c076` |
| C357 native invocation | `220405fcd8baa02192ab04dd28e46799284cb147` |
| C357 publication | `eef9b6862d56cd829fcde69dca3127f229bf5918` |
| C357 acceptance | `4e2067e88730c4957fe3212b79523d081e42bee2` |
| C357 summary SHA256 | `205eaa2ec1e6a7341f15952dc71648adcb573600b8e179e10755492420aa0e80` |
| C357 envelope SHA256 | `836e94acee91f5edf9103282b557fc7cccf57054710e70af3575d52f8ac84c22` |
| Q1 certificate SHA256 | `c9f87e7913736da810ea651604ebe87510a8d39e8b40a8942a9aac7ca84d63f5` |

The [runner](../tools/c358_execution.py) verifies the accepted C357
publication blobs, native log metadata, summary/envelope identities,
ancestry and terminal valid FAIL. It reads no C357 checkpoint, raw
scientific archive or attempt marker. Preserve those historical local
artifacts, but they are not direct C358 inputs.

Retain the qualified Windows checkout and its `.venv-py31315` environment.
Q1 is read from
`runs/verification-c350-baseline-9da01b66d24f48a785fa7abbb693f88b/qualification-certificate.json`.
Recheck current native runtime and protected source identities. Reuse
the accepted 7010 historical and 80 shared software tests as prior
evidence; neither qualification nor historical science is rerun.

## Source protection

The feature tree contains 2552 tracked paths: 2205 frozen paths
(2114 Q1 plus 91 explicit additions), 344 mutable controls and the
three original unqualified consumers. There are 94 current consumer
pins. All 2194 noncontrol blobs in the accepted C357 tree must remain
identical. This additional equality check freezes accepted post-Q1
additions as well as Q1; dynamically pinning altered accepted source
would not suffice.

All fourteen C358 additions, including independent frame templates,
data, evidence, scientific producer, five test modules, executor,
launcher and both registrations, enter that closure. Repository-local
direct and lazy helper imports are protected. Controls remain covered
by each execution tree and the independent-review bridge.

Source authoring precedes a remote commit. Re-fetch that committed
tree and complete independent post-authoring review before activation.
Only README, readiness and the handoff may change between the reviewed
source and activation. The versioned dispatcher remains unchanged.
Historical source, tests, logs and registrations remain immutable.

## Current software workers

The actual unittest loader fixes every test ID in the order below.
No skips, exclusions, expected failures or unexpected successes are allowed.

| Module in actual worker order | Tests |
| --- | ---: |
| `tests_lm.test_v05_c354_memory_command_selector` | 30 |
| `tests_lm.test_v05_c355_factored_command_selector` | 37 |
| `tests_lm.test_v05_c358_core_ablation_selector` | 24 |
| `tests_lm.test_v05_c358_command_data` | 18 |
| `tests_lm.test_v05_c358_command_evidence` | 37 |
| `tests_lm.test_v05_c358_command_core_ablation_science` | 24 |
| `tests_lm.test_v05_c358_execution` | 51 |
| **Total** | **221** |

The first two modules cover the directly reused byte-input, flat_aux
objective and decoder contracts. The five new modules cover the core-free
path, corpus/exposure/contrasts, saved integrity and exact gates,
production orchestration/JSON reload, and native execution/proof boundaries.
Old unrelated allocation/frame-transfer suites are not silently counted
as current tests. Their accepted evidence remains distinct.

Software tests use tiny artificial strings or explicitly labeled zero-fit
lookup fixtures. They do not fit or score the registered C358 command corpus.
The fixture output is rejected by default native verification. The complete
all-wrong synthetic decision inventory must fit the publication limits,
with explicit space reserved for native proof and progress text.

Seven current test processes precede one science process and one separate
saved-evidence verifier: nine supervised processes total. Test timeouts are
1800 seconds per module; science and verification timeouts are 7200 seconds
each. Record current test plans, started/success IDs, child identities,
closed-log hashes, protected context and all actual process exits.

## Native invocation and retention

Use PowerShell 7.3 or newer on `feat/sft-target-loss`. The user-facing block
parses [the dispatcher](../tools/invoke_active_v2.ps1), then invokes it with
the exact activated feature HEAD. The dispatcher resolves and parses the
[C358 launcher](../tools/invoke_c358.ps1). The launcher checks itself and
the unchanged publisher, then reserves the native attempt.

Check branch, tracked tree, ExpectedHead, unique active experiment, passed
independent source review, accepted parent, Q1 certificate, native runtime
and source closure before opening the formal log. A preflight skip starts
no science and attempts no publication. The attempt namespace is
`runs/c358-attempts/`; the run directory is
`runs/c358-command-core-ablation-<id>/`. Create the parent directory before
the new run directory. The claim is exclusive across execution HEAD changes;
a partial attempt cannot be erased or automatically replaced.

The `paired-new-command-core-ablation-only-v1` training policy admits only
the ten prepaired new training owners and ten optimizers. It verifies
4000 actual updates, owner order, parameter count per arm and
30 total initial/training/reload constructions. Existing models and
external scientific weights cannot be loaded or trained. Common INITIAL
copies between the new pair are explicitly allowed and checked before
fitting; they are not parent-checkpoint loading.

Keep these six canonical files in the local science directory:

- `command-plan.json`
- `command-dataset.json`
- `selector-training.json`
- `selector-models.json`
- `command-evaluations.json`
- `validation-summary.json`

The producer records all 18 post-fit batches per owner and actual
resource/work counters, saves full initial/final states and raw logits,
then strictly reloads the final JSON states. Require unchanged states,
matching decoded labels and maximum logit drift at most 1e-12.
The independent verifier reconstructs saved metrics, resource records
and joint decisions without models, tensors, fitting or neural inference.
Fresh final protected rereads precede the final summary and envelope.

Poor finite scientific performance, including a missed TRAIN qualification,
is a valid FAIL. An evidence, source or execution failure is not a
scientific negative: retain it and investigate the same C358. No automatic
retry or next-C launch occurs.

After formal execution begins, publish only the console text and metadata:
`docs/experiment-run-logs/c358/latest.log` and `latest.json`, using the
unchanged log publisher on the feature branch. Raw data, trained states
and generated evidence stay local and ignored by Git. The public summary
must remain below 6 MiB and the complete log at most 10 MiB. If transport
fails, recover the existing log publication without rerunning science.
Independently verify the remote publication before accepting a result.
