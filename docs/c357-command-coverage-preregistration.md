# C357 — Does retaining complementary examples help on unseen instructions?

**V5-F-COMMAND-COVERAGE** · **C357-v5f-command-coverage** · **C357-R1**

The [execution contract](c357-execution-registration.md) freezes the checks
and source identities. Only the current [handoff](experiment-ledger-and-handoff.md)
can authorize an invocation.

## Decision to make

[C356](experiment-ledger-addendum-c356-acceptance.md) traded 32 old texts
for 32 exposed alternatives. Most of its net reduction in false proposals
came from one meaning-request frame. Correct instructions fell from 93 to
87 and exposed regression fell from 312 to 291 correct. Training was nearly
exact. Model capacity, data placement and optimization remain possible
explanations. A larger model would change the cost and leave the lost
coverage unresolved.

A post-hoc check of the C356 regression set motivates this test. For each
regression sentence, locate the C354 training sentence with its language,
mode, operation and original frame but the other lexical variant. When mixed
kept that training sentence, original and mixed got 155 and 149 correct out
of 160. When mixed replaced it, the scores were 157 and 142. This grouping
also changes which lexical variant was kept. It is exploratory and does not
identify the cause of the losses.

**Question.** At identical model size, vocabulary of frames, row and token
budgets, does combining two complementary sets of phrase–frame pairings
outperform repeating either one? A gain over both controls would justify
retaining the broader pairing set in later work. The separate controls
expose whether an apparent gain depends on which half was repeated.

## Three full batches, one intervention

The [data generator](../fold_lm/v05_benchmarks/c357_command_data.py) builds
two disjoint 64-text halves A and B. Each covers every combination of two
languages, four operations, two variants of the operation phrase and four
modes. Only DO calls for the mentioned operation. Negation, quotation and
requests to explain a phrase require NOOP for memory. Answer generation,
operand extraction, state, permissions and actual writes are outside this test.

- A is exactly C356 mixed. Its 32 C354 TRAIN and 32 exposed C355
  CONFIRMATION texts are training material.
- B reverses the lexical assignment for each operation, language and mode.
  The C355 frame choice is unchanged. With zero-based indices, form operation
  XOR mode XOR (3 for JA, 0 for EN). The low bit selects the imported
  lexical variant in A and its complement selects that in B. The high bit
  selects the imported frame in both. Each retained C354 row keeps its old
  frame. A and B have identical marginal counts of phrases, labels and
  frames, including four frames per language and mode. Both contain 3064
  nonpadding tokens.
- The union restores all 64 original training sentences alongside 64
  previously exposed C355 sentences. No C354 regression sentence or C356
  confirmation sentence is fitted. Historical labels supply supervision
  only. No previous state or model prediction enters the network.

| Arm | Ordered TRAIN rows per update | Distinct texts | Nonpadding tokens | Ordered TRAIN SHA256 |
| --- | --- | ---: | ---: | --- |
| repeat_a | A then A | 64 | 6128 | `808fab8a0312742e31ab94e8c0db2ac9ffe153563a83d8cf075128b5896febc3` |
| repeat_b | B then B | 64 | 6128 | `13beb9e9426c92e2c50fb8c4d2b4898689599d54e0d5d253e1aac739fec5d830` |
| union | A then B | 128 | 6128 | `185499aaa5944a5579a14d40caa49f70e6d92514d92a1f6ec3db70dadb967382` |

All 128 rows enter one update. Repeated examples have the same IDs and
appear twice in the controls. Repetition preserves their full-batch mean
objective in exact arithmetic. It buys no additional independent information.
Ordering, finite precision and specific sentence combinations limit causal
interpretation. TRAIN exactness counts row occurrences, including duplicates.
These scores are diagnostic only. Comparisons are solely within C357.

## Two common evaluation sets

| Split | Texts | DO | NOOP | Nonpadding tokens | SHA256 |
| --- | ---: | ---: | ---: | ---: | --- |
| REGRESSION | 64 | 16 | 48 | 2844 | `e3d8522fac6cf277ee39b00e49b40c3902dbc0f63a3559c5ead0c7f1a3aca2e4` |
| CONFIRMATION | 128 | 32 | 96 | 7248 | `08a67707feb8db7ffe5346b9e33633401e0d943a7d00834998229c83d8e21bad` |

REGRESSION is the previously exposed C354 holdout. CONFIRMATION uses two
new frames per language and mode, with both lexical variants of each known
operation. Its IDs and texts are disjoint from all 384 distinct C354–C356
texts. The paired quoted instruction and prohibition frames test whether
the model distinguishes actual directives even when a phrase is quoted.
These small designed templates share vocabulary and sometimes substrings.
The 640 confirmation decisions per arm reuse 128 texts across seeds. They
do not represent 640 independent language samples.

## Learner, budget and evidence

The [selector](../fold_lm/v05/coverage_selector.py) uses the C355 flat_aux
objective and decoder. Only command bytes enter the network. BOS, UTF-8,
EOS and PAD occupy 128 slots with no truncation. The maximum command is 81
bytes against a limit of 126. CPU float64, width 16, two modules, route 0
and two internal steps are fixed. Each model has 9323 parameters including
the two inactive intent rows. Backbone plus nine active rows account for
9289. Supply all parameters to Adam. The intent rows must stay unchanged.

Use the identical full initial state within each triplet of fresh seeds
357001–357005. Train 400 full-batch steps at learning rate 0.01, betas
0.9 and 0.999, epsilon 1e-8 and zero weight decay. No clipping, early stopping,
tuning or evaluation during fitting. Average the two cross-entropies for
executed and mentioned operations with coefficients 0.5 each. Each uses the
same row weights of 1 on DO and 1/12 on NOOP divided by their sum. First
argmax over the five executed logits alone determines the proposal.

Fifteen fits use 6000 updates, 768000 row presentations, 98304000 padded slots
and 36768000 nonpadding tokens. Initial audit, training and reload construct
15 selectors each. Each direct and reloaded pass uses 60 forwards, 4800 rows
and 243300 nonpadding tokens. Per pass this covers 1920 training occurrences,
960 regression decisions and 1920 confirmation decisions. [R1 recovery](experiment-ledger-addendum-c357-execution-recovery.md)
changes only the post-fit TRAIN batch layout, its evidence and operational
protections. Evaluate TRAIN in two independent ordered 64-row calls in
every arm. REGRESSION and CONFIRMATION keep their single 64- and 128-row
calls. Record all four sizes and bind each saved row by position and ID. Require identical repeated-text predictions and all
eleven logits within a pass. Require direct and final JSON reload labels to
match with maximum absolute logit drift at most 1e-12. The separate saved
verifier reconstructs evidence without a neural forward or model construction.

## Decision rule

Use mean recall over ASSERT, REPLACE, RETRACT, END_SCOPE and NOOP.
An instruction is correct only for the exact operation. Any proposed operation
on a NOOP target is false. Each full evaluation split has twelve NOOP rows
per class-specific DO count. The exact numerator is
`12 × correct DO + correct NOOP` with denominator 480 per fresh seed and
240 per regression seed. Pool by summing across the same five seeds
(2400 and 1200 per arm). Do not pool the controls into one comparator for
the first four conditions.

Require **all five** conditions.

1. Pooled fresh macro for union strictly exceeds each control.
2. Pooled false proposals among 480 fresh NOOP decisions are no higher than
   in either control.
3. Pooled correct operations among 160 fresh instructions are at least as
   numerous as in each control.
4. Pooled regression macro is at least as high as in each control.
5. On at least four of five seeds the fresh numerator satisfies
   `2 × union ≥ repeat_a + repeat_b`.

The last condition measures consistency against the paired control mean.
It permits one reversal. Strict pooled improvement rules out an all-tie
result. Report individual differences and subgroup losses even when the
joint criterion passes. Conditions are correlated. No statistical population
claim follows. Absolute readiness separately requires all 960 union regression
and confirmation decisions correct.

A PASS supports broader pairing coverage for further study. A valid FAIL
ends this narrow allocation comparison. Retain the explicit approval
boundary and reassess broader language learning before further model changes.
An integrity failure requires same-C investigation. None of these outcomes
grants automatic write authority, changes the production runtime, passes
Gate F or starts another experiment.
