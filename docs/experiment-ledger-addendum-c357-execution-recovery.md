# C357 execution recovery

2026-12-10 Japan time · V5-F-COMMAND-COVERAGE

## R0 — INVALID EXECUTION / RETRY SAME C357

| Evidence | Identity |
| --- | --- |
| Original reviewed source | `0d2cd2755eea7067a0fbda72e2fd0aea43c5442a` |
| [Execution](https://github.com/akakishi04/fold/commit/b6a7ff21b1857d6c857a7fe1e1607b68208411bf) | `b6a7ff21b1857d6c857a7fe1e1607b68208411bf` |
| [Publication](https://github.com/akakishi04/fold/commit/33211d3f6f9a56bdd8d0a79b174e06e121ee7bcb) | `33211d3f6f9a56bdd8d0a79b174e06e121ee7bcb` |
| [Invalid console log](https://github.com/akakishi04/fold/blob/33211d3f6f9a56bdd8d0a79b174e06e121ee7bcb/docs/experiment-run-logs/c357/latest.log) | `222fc732e2f5d44974c697f80b8531f6e9f1691a` |
| [Metadata](https://github.com/akakishi04/fold/blob/33211d3f6f9a56bdd8d0a79b174e06e121ee7bcb/docs/experiment-run-logs/c357/latest.json) | `5d628bd1415f2d54510eed26f905bd52feeb21d3` |
| Native SHA256, 46953 bytes | `1d08bcde9fd46462a1acb78203912e5e3f7a0a7b102e934b19da0f64ff9f2165` |

Only those two files changed in the publication. Restoring CRLF to the 46494
Git bytes matches the native metadata. All fourteen test processes exited
zero with 355 tests. The log shows fifteen 400-step completions and fifteen
320-row direct/reload comparisons with zero reported maximum absolute
difference. The science process exited 1 after 1440.305 seconds during
summary reconstruction. The parent reported `run_execution_valid = false`.
There is no completed summary, independent verification or scientific verdict.
These partial observations cannot support a coverage or readiness decision.

The direct pass failed `inconsistent repeated text evidence`. Strict
membership and order had passed for the row. A repeated TRAIN text in a
control must have the same ID, decoded label and canonical eleven logits.
Reload compares row i against row i in another pass. Duplicate validation
compares i with i+64 in one pass. Exact reload cannot establish that second
invariant. The public log does not identify the owner, magnitude, coordinates,
label impact or exact backend cause.

A controlled Linux reproduction used an untrained flat_aux model, synthetic
texts, three CPU threads and MKL AVX2. Recomputing the same 128-row call was
exact. The two copies differed in 64 of 704 logits, maximum absolute difference
3.33e-16, with no operation changes. The R0 validator raised the published
exception. The two-thread Linux check did not reproduce this difference.
This illustrates a possible position-dependent numerical effect. The native
Windows delta is unknown. The earlier toy and software checks missed this case.

## R1 — prospective repair

Evaluate the two ordered TRAIN halves in independent 64-row calls at matched
positions after fitting, on both direct and strict reload paths for every arm.
Keep REGRESSION at 64 and CONFIRMATION at 128. Record all four call sizes
per owner. Each pass now measures 60 calls across 15 owners, 4800 rows
and 243300 nonpadding tokens. Neither copy may be inferred from the other.
Validate duplicates immediately and again from saved evidence. Even one
representable step in an auxiliary output must fail. A failure reports
the paired indices, arm, ID and label agreement and maximum absolute difference.

All 6000 Adam updates still use 128 rows in a single full batch. The three
arms, ordered texts, five paired initializations, optimizer, model, precision,
replay tolerance, five decision rules and absolute readiness are unchanged.
See the [design](c357-command-coverage-preregistration.md) and
[execution registration](c357-execution-registration.md).

Retain the original claim and folder untouched. Check the pinned invalid
publication and native marker and log before claiming a distinct R1 attempt.
No R0 model state, predictions or partial scientific evidence enter R1.
No automatic retry is permitted. Publication may advance the two latest
files while the invalid evidence remains accessible at the commit above.
Only the [handoff](experiment-ledger-and-handoff.md) can authorize R1 after
independent review. Stop for any skip, failure or publication issue. Keep
Gate F open, C351 deferred and automatic writes disabled.
