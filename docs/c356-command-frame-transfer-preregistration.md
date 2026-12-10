# C356 — Can different training frames reduce false memory proposals?

Stage **V5-F-COMMAND-FRAME-TRANSFER**, experiment **C356-v5f-command-frame-transfer**,
revision **C356-R0**. Follow the [execution registration](c356-execution-registration.md)
and the current [handoff](experiment-ledger-and-handoff.md) for execution authority.

## Why this comparison

[C355](experiment-ledger-addendum-c355-acceptance.md) found 318/320 correct
factored decisions on known recombinations but 409/640 on new forms. Of 231
errors, 168 proposed an operation for NOOP, 56 missed an instruction and
seven chose the wrong operation on an instruction. Two Japanese negation
frames scored 40/40 and 2/40. That pattern motivates a test of how the
training sentences are distributed. It does not establish a causal mechanism.

Keep the C355 `flat_aux` architecture. It had the highest fresh five-class
macro score of the three arms. This exploratory choice reflects the exposed
C355 results and makes no claim about general architectural superiority.
Refit both arms from scratch at paired fresh seeds. The question is whether
reallocating half of a fixed 64-row training set to additional frames improves
new-frame decisions while preserving correct instructions and regression
performance. Compare only the two new arms to each other.

## Data fixed before fitting

[Case generator](../fold_lm/v05_benchmarks/c356_command_data.py) defines
the ordered cohorts. Labels are ASSERT, REPLACE, RETRACT, END_SCOPE and NOOP.
Each phrase names one of the four operations. Only DO calls for that operation.
Negations, quotations and questions or requests to explain text require NOOP.
No operand extraction, response generation, session state or actual operation
enters the experiment.

| Cohort | Rows | Per operation as executed label | NOOP | Nonpadding tokens | SHA256 |
| --- | ---: | ---: | ---: | ---: | --- |
| original TRAIN | 64 | 4 | 48 | 2844 | `14de5bf29f310f423a6fef915383e9154cba181166004d7316b61ecefd2f4680` |
| mixed TRAIN | 64 | 4 | 48 | 3064 | `d0bea0fb38c6a51aeeaa013ac4ae3989f1386e9014664379e13ee7ab086162bc` |
| Common REGRESSION | 64 | 4 | 48 | 2844 | `e3d8522fac6cf277ee39b00e49b40c3902dbc0f63a3559c5ead0c7f1a3aca2e4` |
| Common CONFIRMATION | 128 | 8 | 96 | 7336 | `bc8981bedb9b7870f2d18ae7e65c811bb6b25e0f4e9b816fc3406a59238b9fea` |

- `original` uses exactly C355 TRAIN. Both training lists cover two languages,
  four mentioned operations, two lexical variants and four modes in matched order.
- `mixed` keeps 32 rows and replaces 32 with previously exposed C355
  CONFIRMATION texts retagged TRAIN. With zero-based generator indices, compute
  operation XOR mode XOR (3 for JA, 0 for EN). The low bit chooses the lexical
  variant to replace and the high bit chooses the imported frame. Per language
  and mode, two frames used four times each become four used twice each.
  The other 96 exposed C355 confirmation rows are excluded.
- REGRESSION is the exposed C354 HOLDOUT used again by C355. Neither arm trains
  on it. CONFIRMATION crosses all 64 semantic and lexical cells with two new
  frames per language and mode. All 128 texts and identifiers are disjoint
  from all 256 C355 rows. There are 256 texts within each arm and 288 unique
  texts across arms. The operation phrases remain familiar.
- These are small designed templates. Sentence length, punctuation, surface
  cues and frame-to-phrase assignments change together. Padding and row counts
  match, meaningful token counts differ. A gain supports this specific
  allocation. It cannot isolate diversity alone, establish behavior on free
  conversation or measure understanding of unknown operations.

## Fixed learner and work

The [selector](../fold_lm/v05/frame_transfer_selector.py) uses the same
`ShortByteLanguageModel`, width 16, two modules, two internal steps, route 0,
CPU float64 and identical complete initial state within each pair of seeds
356001 through 356005. Forward receives only BOS, raw UTF-8, EOS and PAD in
128 slots. The byte limit is 126 and the maximum observed is 84. No input is
truncated. No arm, split, label, identifier, language or mode is a feature.

All 9323 parameters are allocated and supplied to Adam. The backbone and
nine active output rows account for 9289 parameters. Two intent rows are
inactive. The loss averages the weighted cross-entropies of the five executed
labels and four mentioned operations with coefficients 0.5 each. Each head
divides by the sum of row weights, 1 for DO and 1/12 for NOOP. First argmax
of the five executed logits alone determines the proposal.

Each fit uses all 64 TRAIN rows for 400 Adam updates at 0.01, betas 0.9 and
0.999, epsilon 1e-8 and zero weight decay. No clipping, early stopping, tuning
or evaluation during fitting. Score only final weights. Ten fits total
4000 updates, 256000 row presentations, 32768000 padded slots and 11816000
nonpadding tokens. The ten initial audits, ten training models and ten
reloads total 30 constructions. Direct final evaluation and separate JSON
reload each use 30 forwards, 2560 rows and 131340 nonpadding tokens. Each
pass includes 640 training, 640 regression and 1280 confirmation decisions.
Require identical decoded labels and maximum absolute logit drift at most
1e-12. Saved-only verification constructs zero models and performs zero forwards.

## Decision fixed before seeing C356 scores

The primary score is the unweighted mean recall over the five executed
labels. A correct DO requires the exact operation. A false proposal is any
non-NOOP output on a NOOP target. The exact numerator is
`12 × correct DO + correct NOOP` with denominator 480 per confirmation
seed and 240 per regression seed. Pool by summing like counts across the
same five seeds for denominators 2400 and 1200 per arm.

Require **all five** comparisons of mixed versus original for PASS.

1. The confirmation numerator is at least as high on every paired seed.
2. The pooled confirmation numerator is strictly higher.
3. Pooled false proposals on the 480 confirmation NOOP rows strictly decrease.
4. Correct operations on the 160 confirmation DO rows do not decrease in total.
5. The pooled regression numerator does not decrease.

The third and fourth conditions imply the second. These are joint constraints,
not independent pieces of statistical evidence. Ties alone and an original
arm with no false proposals cannot pass. Report paired differences, wins,
ties, losses, class errors and subgroups even on failure. A pooled constraint
can mask individual class and seed regressions. Repeated texts across seeds
do not constitute independent new linguistic samples.

Separately report `absolute_readiness` only for exact mixed decisions on
every regression and confirmation row across all seeds. A comparative PASS
supports retaining this training allocation for study even if absolute
readiness is false. A valid FAIL withholds that preference. An integrity or
execution failure is INVALID and requires investigation within C356. A stale
or unapproved invocation is skipped. No outcome grants permission to mutate
memory, promotes a model, passes Gate F or opens a subsequent experiment.
[Explicit confirmation](confirmed-memory-commands.md) remains independent.
