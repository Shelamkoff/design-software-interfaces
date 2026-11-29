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

## State transitions and failure

Define observable states and transitions, including concurrent requests:
not started, running, successful, failed, cancelled, or another domain-specific
state such as accepted/unknown. Do not force a state enum into APIs where the
runtime already expresses the contract. Distinguish these outcomes:

- Rejection before acceptance; accepted but still pending; completed result.
- Error before any external effect; partial effects; uncertain completion.
- Cancellation request versus acknowledgement that work has stopped.
- Deadline exceeded or observer stopped waiting versus remote operation stopped.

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

This JavaScript example isolates a cancelled wait from the underlying
operation. Deferred promises make the interleaving deterministic; the
simulated effect is local, not external I/O.

<!-- example: js-cancel-wait -->
```javascript
import assert from "node:assert/strict";

let complete;
let applied = false;
const operation = new Promise(resolve => {
  complete = () => { applied = true; resolve("committed"); };
});
let stopWaiting;
const cancelledWait = new Promise((_, reject) => {
  stopWaiting = () => reject(new Error("wait cancelled"));
});
const observation = Promise.race([operation, cancelledWait]);
stopWaiting();
const otherObserver = operation.then(value => value);
await assert.rejects(observation, /wait cancelled/);
assert.equal(applied, false);
complete();
assert.equal(await otherObserver, "committed");
assert.equal(await operation, "committed");
assert.equal(applied, true);
```

This is cancellation of one observation, not an implementation of cooperative
operation cancellation. Other observers retain their promised result. For an
API that starts background work, define who observes a late rejection even
when the original caller no longer awaits it; do not leave errors silently
unhandled or retain abandoned subscriptions indefinitely.

For a significant effect, specify whether repeating a request is safe and
which identity, scope, retention and conflict rules make it so. A timeout
can leave an unknown outcome. See [Errors and effects](contracts-compatibility.md#errors-and-effects)
for idempotency and failure contracts.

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

If adopting Reactive Streams, follow its actual subscription, demand and
cancellation rules [S53](sources.md#s53); do not impose them on every iterator,
Kotlin Flow or promise. For other ecosystems verify the cancellation and
streaming primitives actually in use.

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
