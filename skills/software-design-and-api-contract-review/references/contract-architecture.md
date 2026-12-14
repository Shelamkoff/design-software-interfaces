# Place and compose software contracts

## Map the boundaries

For each real client task, name the request, result, observable effects, and
authority that can guarantee them. Follow a successful operation and a failure
through each dependency. A short table of consumer, provider, promise, and
ownership is often enough.

| Boundary | Purpose and evidence |
| --- | --- |
| Caller-facing API | Client scenarios and useful outcomes. Include public data and effect semantics as needed. |
| Extension API | Capabilities, lifecycle, and obligations promised to external implementers. Keep the extension surface as small as their supported tasks allow. |
| Collaborator or port | A role defined by the consumer's needs. Check substitutability and isolate external change where it matters. |
| Resource or protocol | Explicit ownership, wire encoding, concurrency, error mapping, and recovery where the boundary crosses runtime or process scope. |
| Implementation representation | Invariants and algorithms controlled by the owner. Expose facts about representation only when clients need that capability. |

Consider which type or package owns the public contract and how it will evolve.
The transport's schema describes part of a remote contract. Review protocol
semantics, authorization, retries and operational guarantees for the
[endpoint](http-apis.md#review-an-endpoint). Check the
[versions that exchange or persist data](contracts-compatibility.md#data-across-versions).

## Choose a sufficient surface

A preview such as `canReserve` can help planning. When inventory may
change, put the [conditional transition](#place-atomicity-at-the-authority)
in `reserve` at the participant that controls stock.

Choose [coordination and substitution](abstraction-decisions.md#selection-procedure)
separately. A consumer-defined role can shield a provider even with one
implementation. An adapter must still satisfy that role. [S27](sources.md#s27)
[S32](sources.md#s32)

Expose only the [capabilities](extensibility.md#capabilities-and-composition)
the client needs. A read wrapper can still hand out a writable child.
[Trace retained authority](state-leak-audit.md#discover-and-trace-paths)

## Compose compatible promises

After [mapping boundaries](#map-the-boundaries) and [choosing operations](#choose-a-sufficient-surface),
check each branch. Every result that proceeds must satisfy the next
step's obligations.
Handle the other expected outcomes. Check types, units, meaning of absence,
ownership, valid time window, and failure behavior. An adapter may
narrow or translate an outcome only when its new promise remains attainable.
[S03](sources.md#s03) [S55](sources.md#s55)

Record the scope in which an observation supports the next operation, such
as a read snapshot, lease, or active subscription. A dependency can reject
an insert on a uniqueness conflict while its current read view cannot see
the winning row. A contract that returns the winner needs a read or operation
whose visibility guarantee covers that row.

A caller wants to queue a document read from a provider. The provider lends a
reusable buffer until the next read. The queue retains its input after the
call completes.

```text
reader.readChunk() -> BorrowedBytes(validUntilNextRead) | End | ReadFailure
queue.push(chunk: OwnedBytes) -> Accepted | QueueFull
```

Passing the view directly violates the queue's ownership assumption even when
both declarations use `Bytes`. Copy the needed bytes before retaining them if
a deferred handoff is required, with an explicit size and queue capacity. A
synchronous consumer that finishes before the next read can borrow the view
under a different contract. If the bytes can change during copying, establish
a coherent snapshot or exclusive access. For example, on `QueueFull` the
producer can retain the owned chunk and pause reads until retry or cancellation.
Count that pending chunk in the memory bound.

Walk the failure branches as carefully as success. Ask whether a participant can
fail after a visible effect, whether a previous step remains committed, and
which participant can retry or reconcile. Choose cancellation, compensation,
or a timed unknown result when appropriate. For a distributed flow, a local
transaction can protect local state. Link external publication to it with a
documented delivery agreement if that guarantee matters. [S33](sources.md#s33)
[S59](sources.md#s59) [Architecture checks](#check-the-architecture)

## Place atomicity at the authority

A stock reservation is a single caller task. Suppose quantity must remain
nonnegative, one unit is left, either caller may win, and the accepted
reservation must accurately reflect the inventory update.

```text
reserve(item, quantity: PositiveCount)
  -> Reserved(reservationId) | InsufficientStock | Unavailable
```

Define the semantics of each result. `Reserved` denotes one committed change
and a durable reservation identity if durability is promised. `InsufficientStock`
denotes a decision against the available quantity at the operation's decision
point and leaves that caller's request without an effect. Use `Unavailable`
for confirmed inability to commit. If a commit can lose its acknowledgement,
distinguish that uncertainty in the outcome and specify any recovery.
Hold the test and state transition under the same authoritative consistency
mechanism.

When clients require linearizability, define a legal sequential behavior
for the role. A concurrent history must fit that behavior while respecting
real-time order for nonoverlapping operations. A proof or checker may append
responses to some pending invocations and omit the others. Apply the
real-time order of the extended history to every operation included in the
sequential interpretation. [S57](sources.md#s57)

For a register initially holding zero, a pending write of one can explain an
overlapping read returning one. The same write cannot explain a read that
already returned one before the write was invoked. A missing response also
leaves the caller's retry decision subject to the operation's recovery
contract. Use controlled histories to look for violations, and review the
consistency mechanism that supports the guarantee.
[Contract verification](contract-verification.md#choose-a-verification-method)

## Check the architecture

- Map each public operation to an actual consumer and needed guarantee.
- Trace each invariant or effect to the participant with authority over it.
- Try an implementation switch and a failure at each material boundary.
- Check external implementers, consumption patterns, and justified
  performance constraints before tightening or removing promises.
- Turn the scenario into public conformance checks, including successful
  composition and a plausible mismatch. [Contract verification](contract-verification.md#derive-acceptance-cases)

For naming and construction details use [Signatures](signatures.md#decision-tree). For
existing packages use [API family review](api-family-review.md#compare-semantic-roles).
