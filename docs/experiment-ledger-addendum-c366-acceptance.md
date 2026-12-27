# C366 acceptance — structured positive transfer

2026-12-27 Japan time · V5-B · scientific revision C366-R0 · preflight C366-P2

**ACCEPTED PASS** within the [registered comparison](c366-positive-transfer-preregistration.md).
Both fixed candidates satisfy every condition. The registered priority selects
`cluster1` as the comparison point for ring_chords. Close this comparison.
Keep exact elimination as the accuracy reference and retain the measurements
for the more accurate `cluster2`. C364 remains an accepted valid negative.
C365 remains a completed diagnosis. Gate F remains unpassed.

## Execution and evidence

| Identity | Value |
| --- | --- |
| Reviewed source | `39edccd8377dcc7d176838d91f23c7e34f13e59f` |
| [Scientific execution](https://github.com/akakishi04/fold/commit/5d7d85b707dfd60be5b46aba5e09f6ad59e17d29) | `5d7d85b707dfd60be5b46aba5e09f6ad59e17d29` |
| Execution tree | `029d53d207f036c8d464e31c6e8db904d111f6e9` |
| [Publication](https://github.com/akakishi04/fold/commit/fa17a71b2dbae9202375c48e043cd3f46c6649fe) | `fa17a71b2dbae9202375c48e043cd3f46c6649fe` |
| [Native log](experiment-run-logs/c366/latest.log), [metadata](experiment-run-logs/c366/latest.json) | 305371 bytes, SHA256 `410576dda933ea62486a695d622d98c8692d3b6acfd5e74211b425416dc669c2` |
| Registration SHA256 | `0f772ba24982f3e2bab12c4e991355d4d3305b11d2fb9da6797fd9d1a78cc39f` |
| Runtime readiness SHA256 | `8224b6c663ee36d78fa15b110275f7cc6e5935f805eb5b73946392736c0a62bf` |
| Dataset SHA256 | `dd6a51fa2a25612f24f5f419d1f4c26c29e88d82d10b24273c185e1dd06efe86` |
| Scientific summary SHA256 | `9ea4df1955d70364a9dd577de1b0cbd3b7191b8fce946c4fb6e2771d780d76a9` |
| Science receipt SHA256 | `59ac843c65a7fa1765b398082a9910f100e18debcb0ba60acdcc5cf837aea5ba` |
| Execution candidate SHA256 | `d12035abb0bf662f1f3cca40fa3a649649e67ef7fbfe2d0edf92b63f1371043a` |
| Execution summary SHA256 | `56b50af6e084367f9afcfa0ed7a1208ce7ec9cd07643de0f04bd999780b3cffa` |

The publication is the direct child of execution and changes only the two
authorized files. The 304976-byte Git log expands by 395 CR bytes to the
native byte count and checksum. External review reconstructed all 14 child
logs and proof digests, the qualification candidate, readiness and execution
candidate. All processes returned zero. The 154 started and successful test
IDs in ten modules match the ordered [registration](c366-execution-registration.json)
without skips or exclusions. The PowerShell 7.6.11 interface, isolated
publication and launcher probes passed with 56 captured subprocesses.
The three native lock probes passed. The final uncached file checks covered
21954 / 21966 / 21970 files for qualification, saved verification and parent.

**C366-OPERATOR-RUNTIME-2 is accepted only for this attempt.** The P2 identity,
inventory and full runtime match the [reviewed PATH change](c366-runtime-boundary.md).
Earlier preflights ended before reservation. Preserve both stops. Preserve
the original PENDING_EXTERNAL_REVIEW fields and all prior certificates.
There is no reusable qualification. The historical baseline and the previous
C365 suite were not rerun. The source bridge preserves 2114 baseline blobs
and covers all 298 consumer pins including the five C366 science modules
and their three C364 helper modules. There were no parent input files.

The six native science files including the receipt total 34147133 bytes.
The producer, receipt, saved verifier and final summary agree. The producer
ran 51840 tasks / 114048 local calls with 88704 exact calls and 12672 builds
per candidate. Maximum repeat difference was zero. The fresh verifier
regenerated and replayed 17280 primaries / 38016 local calls, including 29568
exact calls and 4224 builds per candidate, at tolerance 1e-12. Each process
also made 8448 conditional oracle calls outside timing and recorded zero
neural work. Peak working set reported through measurement was 735764480
bytes. The execution summary reports 1436.44 s elapsed and 30.11 s of science.
Those wall times include different operations from the TEST estimator below.

External review checked the published proofs, work totals, all 60 reported
quality rows and all six cost rows. Individual task records and runtime
inventories stay on the native machine. The native saved verifier checks
quantiles from those records. External review did not remeasure wall times
or independently generate fresh observations from the private files.

## Deciding measurements

There are 5760 distinct paired cases across three seeds. For each candidate
1920 are selected-motif cases, split into 30 strata of 64 each, including
three RETENTION strata. Both arms cover every one of their 4224 eligible
primary calls. The 7680 control trajectories across the two candidates stay
exact. The table reports the maximum **over strata** for each statistic.
The maxima can occur in different strata. Marginal error uses probability
units, with the worst of the three outputs per case.

| Statistic | Limit | cluster1 | cluster2 |
| --- | ---: | ---: | ---: |
| Marginal mean | 0.02 | 0.004737 | 0.000926 |
| Marginal p95 | 0.05 | 0.012960 | 0.003249 |
| Marginal maximum | 0.10 | 0.027728 | 0.006819 |
| Absolute logZ p95 | 0.35 | 0.076238 | 0.027311 |
| Absolute logZ maximum | 1.00 | 0.123105 | 0.044618 |
| Local table p95 | 0.20 | 0.071734 | 0.019334 |
| Local table maximum | 0.60 | 0.142063 | 0.046013 |
| Passing strata | 30 | 30 | 30 |

The cost gate compares setup plus one million times the measured mean.
Use all three complete TEST passes including the two control motifs, 5184
observations per arm per seed. RETENTION is excluded. Means below are
microseconds per task before setup. The ratios include setup.

| Seed | Exact µs | cluster1 µs | cluster2 µs | cluster1 ratio | cluster2 ratio |
| --- | ---: | ---: | ---: | ---: | ---: |
| 366001 | 634.367 | 469.182 | 491.486 | 0.739608 | 0.774766 |
| 366002 | 552.960 | 451.376 | 475.023 | 0.816291 | 0.859055 |
| 366003 | 588.691 | 483.224 | 510.433 | 0.820844 | 0.867065 |

Each candidate clears 0.95 on all three seeds. The estimated reduction
is 17.92–26.04% for cluster1 and 13.29–22.52% for cluster2. One million
tasks is an extrapolation. On seed 366001 the exact pass totals were
0.9513, 0.9834 and 1.3539 seconds. The third contributes to the unusually
large saving there. All passes were retained. As a sensitivity check the
largest individual inference ratios across the nine passes were 0.844036
and 0.885548. This check does not change the decision rule.

## Interpretation and next work

Both candidates passed all nine depth-four strata, where C365's full
last-step repair had left joint errors in every stratum for both learned
arms. These experiments have different populations and methods. C366 shows
that a fixed structured map can meet the bounds while using its own prior
outputs. It cannot isolate which design change caused the improvement.

Cluster2 has lower error in all 210 paired stratum statistics and costs
4.75–5.63% more than cluster1, depending on seed. This observation concerns
summary statistics. It establishes no per-example ordering. Static sign maps
use 79872 bytes per candidate in addition to two exact plans. No learned
parameters, architecture formation, online update, language result,
production adoption or 12B-scale performance follows from this comparison.

Integrate cluster1 as an explicit numerical comparator. Before investing in
a learned substitute, check how much of the advantage comes from compiling
the small topology itself. Build an independent compact exact control on
the same eight-state interface, test against exhaustive summation and
min-fill, and use only invented inputs for development. Preserve the
original measured baseline and all C366 results. No new experiment is
registered by this acceptance and no native rerun is requested.
