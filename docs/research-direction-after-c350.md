# Research direction after C350

Decision date: 2026-12-09 Japan time.

This records the user-approved research priority after reviewing C350 and the
value of the proposed C351 diagnostic. The current execution authority remains
the [conversation protocol](experiment-conversation-handoff-protocol.md) and
[ledger and handoff](experiment-ledger-and-handoff.md). This document does not
activate a run or revise an accepted scientific verdict.

## Decision and preserved state

Prioritize a qualified, reusable verification boundary and a small connection
between the existing text value extractor and correctable memory. Further loss
variants require a specific decision they can change and an informative primary
measurement. Creating another C number is no longer the automatic consequence
of accepting a result.

| Item | State and meaning |
| --- | --- |
| C350 | **ACCEPTED VALID NEGATIVE**; execution valid, candidate gate false, eligible seeds 3/5 |
| C351 | **DEFERRED UNEXECUTED / NOT JUDGED**; prepared and reviewed source is retained, but no native C351 result is accepted |
| C350-VERIFICATION-BASELINE-1 | Operational qualification outside the C-series; its own reviewed readiness and receipt control execution |
| C352 memory pilot | **PREPARED / NOT ACTIVE**; qualification and independent final review must precede activation |
| Historical Gates | A/B PASSED; C/D PASSED in measured scope; E PASSED; **F NOT PASSED** |

C351 deferral is a priority decision, not PASS, VALID NEGATIVE, INVALID EXECUTION,
or evidence that its scientific question was answered. Keep its source,
preregistration, author review and exact previous handoff. Do not consume the
number for a different experiment or run its old command after deferral.

## What C350 actually establishes

The accepted [C350 report](experiment-ledger-addendum-c350-c351.md) and
[published console log](experiment-run-logs/c350/latest.log) are the evidence.
Scientific execution was `5ace50aa451bca94f37e4b6438285b66c8b591a6`; log publication
was `7b0aaea30269e3e08f89b59adda948e5ab2944c6`. The Git LF log is 545968 bytes with
SHA256 `a9d109ec2361f94ca2fcc15c80b19d3d4f60764d085d5e795253d4c176808901`.

There are 120 normal aggregates: 5 seeds x 2 arms x 6 domains x 2 splits. These
are not the finer local/order gate cells and are not the 120 nonnegative
inequalities, which use 5 seeds x 6 domains x 2 splits x 2 metrics.

| Observed quantity | C350 result |
| --- | ---: |
| Perfect non-original6 normal aggregates | 100/100 |
| Perfect original6 normal aggregates | 10/20 |
| Perfect normal aggregates overall | 110/120 |
| Nonperfect normal aggregates | 10; all original6, each with 2–6 wrong answers |
| Candidate/control complete gates | 3/5 and 2/5 |
| Nonnegative answer/pair inequalities | 114/120 |
| Strict pooled interior gains | All four endpoints zero |
| Control interior headroom | All four endpoints zero |

For original6, ordinary CE to query-swap changes pooled TRAIN answers from
2865 to 2871/2880 and complete query pairs from 1425 to 1431/1440. HOLDOUT changes
1427 to 1434/1440 answers and 707 to 714/720 complete pairs. These gains coexist
with answer and pair regressions of -3 on seed350001/TRAIN, -4 on
seed350001/HOLDOUT, and -2 on seed350004/TRAIN. Those three coordinates account
for the six failed nonnegative inequalities. The two failed candidate full-gate
states also remain failures.

Across both arms there are 43 wrong answers in 51840 normal answers, and 43
not-both-correct pairs in 25920 pairs. Each such pair has exactly one correct
answer. There are 28 wrong_observed, 15 absent_digit and zero outside_catalog
errors. Within-pair equal-prediction counts total 28. In particular,
seed350001/query_swap/original6/HOLDOUT has 284/288 correct answers, 140/144
complete pairs, absent_digit=4, wrong_observed=0 and collapsed_pairs=0.

The full public summary was independently reconstructed from the published
records and checked against the accepted writer/scorer. Its canonical bytes
have SHA256 `ac91e84d02f88d9d711e968a04f77bdffc0a0b582720618c481b9e7f13ef1aec`.
This arithmetic audit is not an independent replay of the user's raw tensors.
Native integrity claims retain the evidence boundary stated in the acceptance.

## Cause limits and decision value

For this fixed recorded control cohort, strict positive interior answer/pair
improvements are impossible because every comparator answer is already correct.
That is a limitation of the current endpoint for this cohort. It neither changes
C350's preregistered verdict nor establishes perfect performance for all future
seeds, inputs or tasks. The separate nonregression/full-gate failures are real.

Original6 has zero fitting exposure, including the value partition named TRAIN.
Its TRAIN label does not mean that those names or prompts were fitted.
Absent_digit means a value in the known 0–3 catalog that is absent from the two
supplied facts. It does not measure hidden representation collapse, capacity
limits or a particular optimizer defect. The example above has no measured
within-pair output collapse. Query-swap compares the two supplied target values;
a positive assignment gap cannot ensure correct unrestricted 256-class argmax
or rule out a higher absent-value logit. Full-class CE remains in C350.

The next decision does not require another loss decomposition of the same
terminal states. C341 already showed how a single HOLDOUT error can fail a
local gate; C343 separated new answer regressions from persistent failed cells;
C345/C347 separated terminal loss from exact-answer quality; C349 resolved
specific correctness/collapse intersections without establishing an internal
cause. Their [accepted reports](experiment-ledger-addendum-c349-c350.md) and
linked predecessor reports remain part of the evidence, not a reason to repeat
the same diagnostic after every result.

Reopen a loss or residual-coordinate experiment only when its answer changes a
named choice, its measurement has useful headroom or another prespecified
discriminating endpoint, and its expected value justifies its cost. Preserve
all current regression domains. A future primary endpoint or harder challenge
must be registered prospectively; weak baseline seeds or favorable failed
coordinates must not be selected after observing their outcomes.

## First priority: qualify a verification boundary

`C350-VERIFICATION-BASELINE-1` is an operational task. It qualifies a fixed
historical baseline and a current verification boundary; it is not C351, C352,
a replay of C350's scientific training, or a new capability result.

The qualification design runs the historical 7010-test plan once in an isolated
source view at the exact C350 execution commit, with its original branch/handoff
and its already registered C204 exclusion. Current boundary contract tests run
at the current invocation commit in separate workers. Preserve both source
identities in the receipt. Do not rewrite historical files or claim the old
suite was run against new source. This initial qualification still has the cost
of a full historical suite; the intended saving is to avoid recursively running
it for every later change whose dependency and runtime boundary remains valid.

The reusable certificate must state which immutable evidence is reused, which
changed code and direct dependencies are newly tested, how the test IDs and
runtime are bound, and what invalidates reuse. A fingerprint mismatch or an
uncovered changed dependency stops qualification. Prior accepted evidence is
preserved; a new operational failure is not a retroactive scientific failure.
Historical test fixtures have their own work and may perform numerical/neural
operations; no accepted scientific fit is rerun by this qualification.

See [verification transition review](verification-transition-review.md) for the
non-authoritative proposal and compatibility hazards. The implemented boundary
and its reviewed operation plan determine the exact new test inventory.

## Second priority: C352 text-to-memory pilot

Prepare an exploratory **V5-F memory integration pilot** using the frozen C350
ordinary-CE extractor. The narrow question is whether its extracted values can
be passed through the existing frozen memory path while separating extraction,
writer and memory-lifecycle errors against an oracle-descriptor comparator.
The pilot does not promote C350's query-swap candidate or change Gate F history.

The [prepared C352 design](c352-text-memory-connection-design.md) uses all five
C350 mean_ce seeds and all three fixed memory
stacks, without a best-seed or best-checkpoint choice. The model emits unrestricted
full256 argmax bytes from the two-fact text. An explicit adapter maps ASCII byte
codes 48/49/50 (digit characters 0/1/2) to semantic values -1/0/+1 and builds the
trusted five-dimensional descriptor for the frozen Writer. Other argmax bytes,
including digit3, are rejected and counted as failures in this three-value pilot;
targets must not repair runtime values. The namespace, operation, scope and
source metadata are trusted pilot inputs, not learned language understanding.

The primary cohort is 96 trajectories: original lengths2–5 x English/Japanese
x both fact orders x six distinct value pairs, using the repeat-name profile.
An additional 24 original6 trajectories are reported separately as stress
coverage and are never described as solved by the primary result. This is an
exploratory integration scope informed by C350, not a new independent claim of
unseen-language or arbitrary-name generalization.

Each trajectory has an initial and a replacement snapshot. Both names are
queried in one two-row forward for every write regardless of a later read query:
480 extraction rows per C350 model, 2400 rows in 1200 forwards across all five.
Current-state reads precede replacement extraction; a future replacement is
never predicted or cached before that observation arrives. Later reads use
memory. The candidate and
oracle-descriptor comparator share the same frozen backend. Report extraction
rejections/errors separately from Writer, hot/committed-memory, replacement,
retraction, ended-scope and stale-lease outcomes. Keep stress failures visible.
No new training, truth-based output repair or production adoption is implied.

This is a component-level route toward the [V5-F roadmap](development-roadmap-v0.5.md),
whose gate also requires correction/retraction semantics, coverage distinctions,
separate numerical and Writer accuracy, and total memory cost versus a full
history baseline. A trusted metadata adapter plus a frozen value extractor does
not implement a general natural-language MemoryOp Writer. It does not establish
memory compression, cost superiority or Gate F completion.

Qualification must complete and committed source must pass independent review
before a separate C352 activation. Until then C352 stays PREPARED / NOT ACTIVE;
C351 stays deferred. An operational PASS authorizes only the reviewed next step,
not an automatic capability verdict.

## Choice after a result

Choose and record one of four paths: continue the scientific series with a
decision-relevant question; close/defer that series; integrate a bounded proven
component; or perform an operational repair/qualification. A valid negative
can support any of these choices. Preserve the verdict, evidence and claim
boundary whichever path is chosen. The existence of a prepared next C number
does not make its execution mandatory.
