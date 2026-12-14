# Asynchronous, streaming and resource contracts

Load for deferred work, tasks, promises, subscriptions, queues and streaming
APIs. Keep this separate from a synchronous operation that does not need it.

## Choose execution and ownership

Decide whether a call performs work now, submits a job, starts independently,
or returns a cold/lazy operation. A receipt for acceptance is not proof of
completion. Define what starts work, whether repeat observation starts new work,
who owns the operation, and which caller or scope can stop it. Prefer an
existing runtime abstraction when it supplies the needed semantics. Introduce
a handle only when consumers actually need identity, progress, cancellation,
status or a later result.

Identify who owns borrowed resources, buffers, subscriptions and callbacks.
Specify which resources survive the call, early termination or failure;
whether cleanup is awaited; and whether close/dispose is idempotent,
rejects repeat use, drains in-flight work or aborts it. Reuse requires an
explicit state/lifetime policy, not merely a reusable object.

Trace cleanup triggered by the consumption mechanism. Ending iteration
early, exiting a resource scope, or cancelling a wait may invoke cleanup.
Check whether it releases a wrapper, an underlying resource, or both.

## State transitions and failure

Define observable states and transitions, including concurrent requests:
not started, running, successful, failed, cancelled, or another domain-specific
state such as accepted/unknown. Do not force a state enum into APIs where the
runtime already expresses the contract. Distinguish these outcomes:

- Rejection before acceptance; accepted but still pending; completed result.
- Error before any external effect; partial effects; uncertain completion.
- Cancellation request versus acknowledgement that work has stopped.
- Deadline exceeded or observer stopped waiting versus remote operation stopped.

For a join or drain operation, specify what lets the wait finish. Work can
be completed, acknowledged, or discarded under the shutdown policy. State
which of those outcomes callers can distinguish.

Describe the race between success and cancellation. A cancellation request is
not generally rollback. Define the outcome seen by each party and how late
results, errors and cleanup are handled. Specify timeout units and whether the
limit is relative, a deadline, or an inactivity limit; distinguish an elapsed-time
budget (use an appropriate monotonic clock) from a wall-clock timestamp.
For composed calls, state whether they share one remaining budget or each has
its own limit. Avoid multiplying a caller's deadline through retries. If cancellation is cooperative, do not
promise immediate stop. Do not assume a cancellation signal propagates through
every dependency. Preserve cancellation semantics in decorators and avoid
translating cancellation into retryable provider failure.

Suppose a caller observes shared work with a cancellable wait. In this example
cancelling one wait leaves the operation available to other observers.

```text
begin export -> operation
observe operation -> observer A
observe operation -> observer B
cancel wait A -> A observes WaitCancelled
observe active subscriptions -> only B          // A's resources released
operation commits -> B observes Completed(receipt)
```

Let completion win the race next. If both observations have already settled as
`Completed(receipt)`, cancelling A's wait leaves both results intact.
Define how late rejection is observed, which resources each observer releases,
and whether cancelling the last observer changes the operation's lifetime.
Test delivery and cleanup separately. A silent listener can still be retained.
Check the release count for each subscription and rule out duplicate delivery.
Verify provider termination separately if the contract promises it.

A timeout can leave the outcome of an effect unknown. For a retried intent,
specify the key scope, validity period, and result for a matching request or a
different payload. State what a concurrent duplicate sees while the first
attempt is pending and what it receives once the outcome is known. A response
may preserve the same meaning without replaying identical bytes. HTTP
idempotency concerns the intended effect. Replaying a receipt requires a
separate promise. [S69](sources.md#s69)

Tie duplicate detection and the protected effect to the same authority.
Account for late arrivals. Bound retry attempts and the retry horizon by
the caller's budget and the provider's retention guarantee. If either is
unknown, keep the policy conditional. Indefinite retention needs explicit
support. When replay is no longer safe, specify how the caller reconciles
the outcome. [S59](sources.md#s59) [Errors and effects](failure-contracts.md#errors-and-effects)

## Concurrency and bounded work

State whether operations may overlap, whether results preserve submission or
completion order, and whether callbacks are serialized, concurrent or reentrant.
Protect cross-request state and credentials; do not hold locks across arbitrary
foreign code unless the design deliberately supports that behavior.

For streams, queues and batches define the unit of demand/capacity, maximum
outstanding work and the policy when capacity is exhausted: suspend, reject,
buffer within a bound, coalesce, or deliberately drop with documented loss.
Do not conflate bounded delivery with bounded upstream memory. A push API may
need flow control, whereas a pull API can naturally limit requests; buffering,
prefetch and concurrent processing can still defeat that bound. Define
completion/error ordering, partial results and cleanup on early stop.

Check the adopted protocol's demand, cancellation and terminal signal rules.
Measure both queued and active work with a slow consumer.

## Acceptance scenarios

Choose only scenarios supported by the stated contract:

| Scenario | Observable witness |
| --- | --- |
| Cancel before start, during work, or after completion | Correct terminal outcome and allowed effects; no false rollback promise. |
| Concurrent calls or cancellation of one subscriber | Only the intended operation is affected; isolation is preserved. |
| Slow consumer, full queue or stalled downstream | Outstanding work and buffering obey limits; no silent loss outside policy. |
| Partial result then failure or timeout | Prior results, error category, cursor/acknowledgement and retry policy agree. |
| Early stop, repeated close and late callbacks | Correct release of owned resources; borrowed resources remain owned by their caller. |
| Wrapper, retry or cached path | Cancellation, errors, ordering and identity remain within the original promise. |

Use controlled executors, barriers, deferred completions or fake clocks
rather than sleep-based races. Test the specific invariant, not just the
presence of an async type, signal parameter or queue. Distinguish an API design
from unexecuted assumptions about a scheduler, provider or network.
