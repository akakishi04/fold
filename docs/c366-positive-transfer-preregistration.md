# C366 — Structured positive transfer on fresh factor-graph tasks

2026-12-26 Japan time · C366-R0 · V5-B-NEXT-PRINCIPLE-STRUCTURED-POSITIVE-TRANSFER

[Research decision](research-direction-after-c365.md) · [Execution registration](c366-execution-registration.md) · [Authoritative status](experiment-ledger-and-handoff.md)

## Question and estimand

Can a fixed, positive transfer operator for the selected local graph meet **all**
existing numerical quality and coverage limits and reduce projected complete-task
cost by at least 5% versus the registered exact implementation in every data seed?

This is a prospective comparison of fixed numerical algorithms. The [C365
diagnosis](experiment-ledger-addendum-c365-acceptance.md) motivated the choice
of per-step transfer, and its exposed outputs are excluded from the new
population. Neither candidate has a trained parameter. No claim about learned
formation, general reasoning capacity, production adoption or Gate F follows
from the result. C364's learning and dedicated-versus-tied questions remain
closed. This experiment has its own comparators and no learning gates.

## Local interface

Use the [original ordered graph and feature definitions](../fold_lm/v05_benchmarks/c364_factor_graph.py).
A local input has 8 unary fields, 18 couplings and 8 incoming log weights.
Only `ring_chords` uses the approximation. The other two motifs always use the
exact path. This routing is specified in advance. Any approximation failure
on the selected motif remains a failure, with no switch to exact computation.

Let \(x=(s_0,s_1,s_2)\) be the internal input spins, \(b=(s_8,s_9,s_{10})\)
the boundary spins, and \(r=(s_3,\ldots,s_7)\) the remaining internal spins.
Each spin is \(-1\) or \(+1\), in binary order 000 through 111 with bit 0
mapped to \(-1\). Write \(q(x)\) for the incoming log table and \(\theta\)
for the other 26 features. For each fixed pair \((b,x)\), separate the
energy without the incoming term into a constant \(C\), five effective fields
\(H_i\), and five cyclic couplings \(J_i\) on the hidden ring 3–4–5–6–7–3.
All edges with two fixed endpoints go into \(C\). An edge with one fixed
endpoint contributes its coupling times that spin to the other endpoint's
effective field. Each original term is counted once.

The exact transfer and its action are

\[
 K_\theta(b,x)=\sum_r \exp\left(C+\sum_i H_i r_i+\sum_i J_i r_i r_{i+1}\right),
 \qquad F(q)_b=\log\sum_x K_\theta(b,x)\exp q(x).
\]

Both candidates approximate the first expression. Each then uses the complete
second expression in stable log arithmetic, with all 64 entries rebuilt per
local call. Each candidate receives only its current local features and incoming
table. The exterior and the exact reference are withheld from local prediction.

## Two fixed approximations

Indices below wrap around the five hidden spins. Let \(m_i=\tanh H_i\),
\(t_i=\tanh J_i\) and \(A_i=1+t_i m_i m_{i+1}\).
The first candidate, `cluster1`, keeps independent-spin and isolated-edge factors.

\[
 \log \widehat K_1=C+\sum_i\log(2\cosh H_i)
       +\sum_i\log\cosh J_i+\sum_i\log A_i .
\]

For `cluster2`, define
\(B_i=A_i+A_{i+1}-1+t_i t_{i+1}m_i m_{i+2}\).
This is the expectation of two consecutive edge factors under independent
spins. The shared spin squares to one. Use

\[
 \log\widehat K_2=\log\widehat K_1
       +\sum_i\log\frac{B_i}{A_iA_{i+1}}
       +\log\left(1+\prod_i t_i\prod_i(1-m_i^2)\right).
\]

The last contribution is a fixed loop approximation. It recovers the
zero-effective-field cycle correction. At arbitrary fields no exactness is
assumed. Because \(|J_i|\leq 0.5\), every individual edge factor
\(1+t_i r_i r_{i+1}\) is strictly positive. Its expectation and the two-edge
expectation are positive. The absolute loop product is less than one.
Reject nonfinite inputs or outputs. The local data bounds are \(|h|\leq0.6\)
and \(|J|\leq0.5\). The incoming table after step one may exceed its initial
range and must not be clipped.

For any of these fixed positive kernels, multiplying positive inputs by a
common factor multiplies every output by that factor. The map in log coordinates
is monotone and commutes with adding a constant. If two inputs differ by at
most \(d\) entrywise, the shifted inputs \(q-d\) and \(q+d\) bound the second
input, hence the output difference is at most \(d\). The same argument bounds
the local output error by the largest log-kernel entry error at fixed input.
Over several steps, new local errors may add. These identities guarantee no
particular accuracy or speed on new tasks. C364 already restored the incoming
scale exactly. The change tested here is the structured response to the entire
input table at **each** step.

## Population and fixed work

Use CPU NumPy float64. Generate data only after attempt-local readiness. The
new domain is `c366-native-v1` with three distinct data seeds 366001, 366002,
366003. The deterministic case identifier binds domain, seed, split, motif,
depth, exterior template and index. The [data implementation](../fold_lm/v05_benchmarks/c366_structured_operator_data.py)
records features, exterior and permutation provenance through content hashes.
The separate invented fixture uses seed 910366 and one case per cell.

| Per seed | Motifs | Depth | Exterior | Cases per cell | Cases |
| --- | ---: | --- | --- | ---: | ---: |
| TEST | 3 | 1, 2, 4 | pair_cycle, triple, concentrated | 64 | 1,728 |
| RETENTION | 3 | 1 | unary | 64 | 192 |

The three motifs are ring_chords, ladder_diagonals and hub_branches. All
5,760 cases are paired among exact, cluster1 and cluster2. Each arm feeds
its **own** preceding eight entries through the recorded port permutation.
The common exterior enters only the final query. No C364 or C365 raw file,
model, external dataset, training update or post-test adjustment is permitted.

| Measured quantity | Producer, three passes | Fresh verifier, one replay |
| --- | ---: | ---: |
| Complete tasks and terminal queries | 51,840 | 17,280 |
| Local calls in tasks | 114,048 | 38,016 |
| Exact local calls in tasks | 88,704 | 29,568 |
| Numerical kernel constructions per candidate | 12,672 | 4,224 |
| Additional conditional exact calls for scoring | 8,448 | 8,448 |

The verifier regenerates cases and replays primary trajectories, checks the
saved repeats and recomputes quality, cost arithmetic and the decision.
Recorded wall times remain original producer observations. The verifier cannot
reproduce a historical time by remeasuring it. Repeats are for timing and
consistency only. They do not increase the number of independent quality cases.

## Fixed quality and cost requirements

Preserve the [original error definitions](../fold_lm/v05_benchmarks/c364_local_operator_evidence.py).
For each candidate use 30 separate selected-motif strata across the three
seeds. The unselected motifs cannot dilute quality errors. For each case use
the largest absolute error among its three final probabilities and the absolute
logZ error relative to the full exact trajectory. For each local call use the
maximum error across all eight entries relative to the exact operator on **that
candidate's actual incoming state**. Pool these local maxima over calls in the
stratum. Compute p95 by NumPy's linear 0.95 quantile.

| Quantity | Requirement |
| --- | --- |
| Maximum marginal error per case | mean ≤ 0.02, p95 ≤ 0.05, maximum ≤ 0.10 |
| Absolute logZ error | p95 ≤ 0.35, maximum ≤ 1.00 |
| Complete local log table error | p95 ≤ 0.20, maximum ≤ 0.60 |
| Use on eligible calls | 100% |
| Amortized complete-task cost relative to exact | ≤ 0.95 in every seed |

The exact reference expands the same factors and uses the frozen min-fill plan
compiler and NumPy execution. Plans belong to each arm. Static setup includes
compiling three plans for exact or two plans and the fixed sign map for each
candidate. The sign map stores 26 × 6 × 64 float64 entries (79,872 bytes per
candidate). Each numeric kernel accounts for 512 bytes per row before
intermediate arrays. These are payload sizes, not a peak memory estimate.

Run adjacent arms in cyclic order offset by case index within seed plus seed
index plus pass index modulo three. Each arm occupies every position for each
case across three passes. Include validation, copies, dispatch, port ordering,
kernel construction, contraction or exact execution, insertion and the final
query inside complete-task timing. Keep shared data generation, detached
oracle scoring, proof work, serialization and the fresh verifier outside.
Use all three TEST passes, with 5,184 observations per arm and seed. Include
all three motifs equally. Exclude RETENTION from the cost estimate. Report
each pass and the pooled mean. Never select the fastest run.

For each seed and arm, estimate \(T(H)=t_{\rm setup}+H\bar t_{\rm TEST}\)
at \(H=1,000,000\) tasks. This is an extrapolation. The comparison is specific
to these instrumented implementations on the registered CPU runtime. It makes
no claim against every possible exact implementation.

## Decision before seeing results

Evaluate both candidates in full. If cluster1 satisfies every requirement,
select cluster1. Otherwise select cluster2 only if it satisfies every
requirement. Otherwise retain exact. A qualifying candidate yields PASS in
this numerical comparison only. A valid negative yields FAIL. Data or proof
inconsistency, omitted calls, nonfinite values, incorrect routing or disagreement
with saved reconstruction invalidates execution. Retain the failed attempt.
No automatic repeat or following experiment is authorized by this registration.
