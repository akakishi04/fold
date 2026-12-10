# Explicit review before a bounded memory operation

This V5-F reference integrates the typed memory session with an application
decision. C355's [accepted comparison](experiment-ledger-addendum-c355-acceptance.md)
shows why fluent command text is insufficient authority to change memory.
The new entry point is [CommandReview](../fold_lm/v05/confirmed_memory_commands.py).
The application owns a single controller for the lifetime of one live session.
It keeps confirmation outside the selector and never passes a session or
approval function to the model.

## Calling contract

A trusted host creates `review = CommandReview(session)` for a C353 session.
Call `review.suggest(message, model)` for a compatible C355 selector or
`review.propose(message, prediction)` for an already available label.
The model receives only the command bytes. An open project yields either
None for NOOP or one pending ticket. An ended project rejects every offer
before model inference. Each new attempt discards any previous offer.

Display the operation, command, exact observation text, names, source, time and
generation to the trusted decision maker. The bounded interface addresses
alpha/global and beta/project for paired writes, and beta/project for retraction
or project scope end. The caller independently decides the allowed operation.
Keep the original ticket in memory between these callbacks.

```python
def present(review, message, selector):
    return review.suggest(message, selector)


def resolve(review, ticket, approved_operation):
    if ticket is None:
        return None
    if approved_operation is None:
        review.deny(ticket)
        return None
    return review.confirm(ticket, operation=approved_operation)
```

Automatically echoing a proposal into confirmation defeats this contract.
The controller checks ticket identity, the independently retained message bytes,
the exact operation, live session owner and generation. A commit or session
publication invalidates an earlier proposal. Confirmation and denial consume
the ticket before validation and dispatch. A mismatched operation, tampered
message, copied ticket, backend failure or stale generation cannot be retried
with that ticket. Drop the old controller on restore. Maintenance commits stay
outside the selector.

A confirmed operation goes through the same dispatcher as the typed reference.
The caller must inspect the actual outcome and recorded operations. Even a
correctly bound confirmation can authorize the wrong operation. Approval binds
the offered text and requested kind, and does not certify the values inferred
by the downstream extractor. An approved but semantically rejected write may
retain observations, index entries or generation changes under the reference
contract. The adapter provides no post-dispatch rollback.

This is a serial in-process API. It assumes trusted host code, a single live
controller, immutable session state outside the publication path and separate
decision authority. It provides no authentication, concurrency coordination,
persistent tickets, hostile-code isolation or production deployment. Legacy
scientific dispatchers remain available only as existing reference paths.

## Engineering verification

The real C353 state and C354 dispatcher were exercised with deterministic toy
predictors. The 30 session tests, 28 command tests and 19 new review tests all
passed. The new tests cover four authorized operations against the typed
reference, stale and foreign requests, replay, alteration, exceptions, reentry,
wrong approval, model input and rejection side effects.

A separate engineering check used only the immutable C355 publication at
`dba2917677e4cc25f1e560da3f7dda37cbe1dc9f`. For every seed and arm,
the public error list supplied wrong predictions. Other decisions equal their
registered label by the scorer's definition. The reconstructed decisions were
offered without approval to the adapter. No gold label entered the adapter.
The fixed toy observation and distinct synthetic sources were test inputs.

| Session cut | Offers | Denied operation | NOOP | Closed before proposal |
| --- | ---: | ---: | ---: | ---: |
| Empty | 1920 | 767 | 1153 | 0 |
| Hot after ASSERT | 1920 | 767 | 1153 | 0 |
| Committed | 1920 | 767 | 1153 | 0 |
| Replaced | 1920 | 767 | 1153 | 0 |
| Retracted | 1920 | 767 | 1153 | 0 |
| Ended scope | 1920 | 0 | 0 | 1920 |

Across 11520 calls, every step preserved generation, operation history, work,
observations and source index. Before and after each complete cut, checkpoint
bytes and full snapshots matched. Forward hooks observed zero downstream calls
in all five model families during the offers. All twelve pre-bound query leases
remained current when subsequently exercised. Each open cut included 472 false
operation proposals on NOOP across all three arms. Every proposal, including
a correct one, was denied for this check. Positive controls exercised the four
approved commands separately.

These are repeated software inputs using real session logic and toy weights.
They do not measure new language accuracy, native model behavior or a Gate F
promotion. The two independent evidence digests for this check are
`45fe0adf5949e0edfd65a17a0f982e74f6c22ebab842ded6f8b16d6e674be51c`
(offer checks) and
`f89dedc27d02c38d020fcbdbf5ec40060036ecf4e21b4ba71a9c8db6821548f5`
(combined test log).
