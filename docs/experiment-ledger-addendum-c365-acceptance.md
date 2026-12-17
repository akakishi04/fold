# C365 acceptance — saved local-operator error diagnosis

2026-12-18 Japan time. Stage **V5-B-NEXT-PRINCIPLE-CONSOLIDATION-DIAGNOSIS**.

## Formal verdict and decision

**C365 ACCEPTED VALID DIAGNOSTIC COMPLETE.** The registered saved-data analysis
and independent saved verification completed. This is a diagnostic outcome,
not a new learned-model capability PASS. C364 remains ACCEPTED VALID NEGATIVE;
its fixed recipe is closed and exact computation remains the reference.

Close this bounded diagnostic. The next concrete work is a structured local
operator prototype and a prospective comparison addressing both unary response
and accumulated mass error, with an explicit cost feasibility check before
registration. Do not extend the final-repair mask study or tune the old recipe
until it passes. A new candidate must use its own unseen evaluation population.

## Evidence and execution validity

| Identity | Value |
| --- | --- |
| Scientific execution HEAD | `4813191e0c942e10abadc0140666163b5face9a7` |
| Execution tree | `e5a5fb4e0f4470cbc51a4256574ef36b7fef85ab` |
| Published log commit | `55c1d9d9d170137865231c2ff528dab14e6cb9b1` |
| Native console bytes | 2169896 |
| Native console SHA256 | `966e227c8e31878e30d7d24564057854eaad8592a07129c214e6831fb85303c6` |
| Scientific summary SHA256 | `90d891f174cff72703138f73e6d9e3bf2858b59378d65e25e3360bb9699f6b6f` |
| Science receipt SHA256 | `b09d418cb49ad532d1de668af1d7455e689d7b2d2fedd40407b35a82c1ecefac` |
| Execution summary SHA256 | `ca5ad06cf82924aa23cd4a8a86ea6e546c2d3acf51005e634755e452f755e642` |
| Registration SHA256 | `36b6a0b57f80379415b1ce599e3bfdf08e2db5e9b538274bd32d3e88d32ca469` |

The publication is the direct child of the execution commit and changes only
its authorized latest.log/latest.json pair. Root and independent review fetched
the publication, matched native CRLF length/hash, and checked its source bridge.
The independent audit reconstructs all 14 child raw console logs and closed
worker proofs. Their records reconstruct the qualification candidate
`903518c4031d358778296cb941db7b581c48fa921b933a3ca2dd90459407758d`,
readiness `1116cc8040797b7f984d81e59b0409362abd8b183ddba12031895effb4b079b7`,
and execution candidate
`9dec50afdeadc4c58e7d8898f04594717d3ee04a17644c27c12dd76dc0c58b61`.

All 147 exact registered test IDs in 10 fresh modules start and succeed, with
zero failures, errors, skips, expected failures or unexpected successes. Native
PowerShell 7.6.11 completes 10 interface/publication cases and 56 raw captures.
The producer and fresh saved verifier each observe one analysis, 8448 conditional
exact calls and 65280 final queries. Both observe zero model construction,
neural forward, backward, optimizer or checkpoint operations. Their summaries
match the canonical receipt and final execution summary exactly.

All eight parent inputs (22945606 bytes), all 278 consumer pins and all five
direct scientific modules are protected. Three native write/delete exclusion
probes succeed. Qualification/saved-verifier/parent final uncached closures
reread 21940/21950/21954 files before their respective closed proofs. Four
scientific output files total 29077158 bytes, within the registered bound.

**C365-DIAGNOSTIC-RUNTIME-1 is accepted for this C365 attempt only.** No reusable
runtime qualification is issued. Existing native PENDING_EXTERNAL_REVIEW fields
remain unchanged; this document records the subsequent external acceptance.
The raw scientific files and full runtime inventories remain on the native PC.
External review audits published native independent-verification proofs; it
does not claim to have obtained or re-executed all native raw payloads remotely.

## Deciding measurements

All 3840 saved FINAL trajectories and 8448 local calls are included: 60 strata,
960 task-metric rows (16 masks per stratum) and 132 energy rows. Each stratum has
64 cases. Review independently recomputed all threshold flags, successful-mask
sets and inclusion-minimal sets from the reported numerical metrics.

Mask bits select scalar/unary/pair/triple error correction, in that order.
Only the final output is repaired. Incoming errors and the original exterior
are retained. Original marginal and logZ thresholds are unchanged.

| Result | Dedicated | Tied |
| --- | ---: | ---: |
| No repair: joint query gates passed | 0/30 | 0/30 |
| Unary-only repair: all three marginal gates passed | 30/30 | 30/30 |
| Unary-only repair: joint query gates passed | 5/30 | 10/30 |
| Scalar + unary repair: joint query gates passed | 12/30 | 14/30 |
| Full final local repair: joint query gates passed | 12/30 | 14/30 |
| Best single mask: joint query gates passed | 12/30 | 14/30 |
| Any mask succeeds, allowing a different mask per stratum | 12/30 | 15/30 |
| Masks that pass every stratum | none | none |

At depth 1, scalar + unary correction passes all 12 strata per arm. Full final
local repair passes 12/12 at depth 1, but only 0/9 dedicated and 2/9 tied at depth
2, and 0/9 for either arm at depth 4. After full repair all three marginal gates
pass in every stratum. The remaining failures are in logZ: p95 fails 18 dedicated
and 16 tied strata; maximum logZ error additionally fails 7 and 4 respectively.

| Full final repair absolute logZ p95 | Dedicated range | Tied range | Limit |
| --- | --- | --- | ---: |
| Depth 2 | 0.3779665–0.5007857 | 0.3116426–0.4330823 | 0.35 |
| Depth 4 | 0.5603249–0.9836635 | 0.5206134–0.8120320 | 0.35 |

The scalar share of inherited error energy at terminal depth >1 ranges from
95.3311% to 99.4209% for dedicated, and 95.9275% to 99.5425% for tied. Weighted
by actual call counts over all steps, scalar + unary account for 97.1453% of
local error energy for dedicated and 96.1518% for tied. These are descriptive
squared-coordinate-energy proportions, not additive causal contributions.
Signed local/inherited cross terms are retained; the aggregate energy identity
was independently checked, with numerical residual at most 1.11e-16.

Nonmonotonic repair occurs in four strata. For example, tied seed364001,
TEST/concentrated/depth2 passes scalar-only mask1 and masks5/9/13 but fails full
mask15. Thus full repair is a conditional-exact endpoint, not a quality ceiling.
No mask succeeds globally, so indispensable_orders is undefined/empty, not a
vacuous claim that every interaction order is indispensable.

## Interpretation and next design constraints

The immediate design pressure is accurate unary response together with
accurate mass/logZ at each local step. The data do not identify missing pair or
triple interactions as the dominant cause of query failure, nor prove those
components can be discarded under the original complete-table criterion.
Terminal repair cannot remove errors already introduced upstream. Any proposed
operator must be evaluated in its own coherent self-fed rollout.

The parent already extracts and restores incoming logsumexp exactly. Adding
that normalization again is not a new remedy. The incoming factor is on three
INTERNAL variables, not the output boundary, so directly carrying its whole
8-entry table into the output is not an exact identity. Merely rotating an
unconstrained eight-output network into Walsh coordinates is also not, by
itself, a new computation principle or a capacity improvement.

A new structured operator must expose the map from incoming factor to outgoing
factor, preserve applicable algebraic invariants, and have a credible complete-
task cost against the optimized exact reference. A kernel conditioned on local
features is rebuilt when those features change; its construction cost cannot
be silently amortized over these unique calls. The existing C364 cost failure
remains unresolved regardless of oracle correction success.

C365 used exposed C364 TEST/RETENTION trajectories. It creates no new held-out
population, trained model, generalized capability, learned formation, production
adoption or Gate F result. It does not select an architecture for a12B-class
model. A subsequent implementation and registration belong to a separate commit
after this acceptance, with their own current runtime boundary.

## Resource accounting

Full invocation:2080.4484 seconds; science worker:137.0764 seconds; receipt's
scientific operation time:91.1051 seconds. These are diagnostic execution costs,
not new model inference-speed measurements. Peak RAM/VRAM were not measured by
this diagnostic. Keep verification overhead separate from algorithm timing.

## References

- [Exact publication](https://github.com/akakishi04/fold/commit/55c1d9d9d170137865231c2ff528dab14e6cb9b1)
- [Exact console evidence](https://github.com/akakishi04/fold/blob/55c1d9d9d170137865231c2ff528dab14e6cb9b1/docs/experiment-run-logs/c365/latest.log)
- [Frozen C365 registration](c365-error-diagnostic-preregistration.md)
- [C364 acceptance](experiment-ledger-addendum-c364-acceptance.md)
