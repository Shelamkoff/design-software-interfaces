# Place and compose software contracts

Architectural choices decide who owes each promise and which parties must
change together. Start with behavior and ownership before choosing interfaces,
packages, frameworks, or adapters. Keep decisions likely to vary behind a
boundary that clients can use independently of those decisions. [S01](sources.md#s01)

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
semantics, authorization, retries and operational guarantees. Check the
[versions that exchange or persist data](contracts-compatibility.md#data-across-versions).

## Choose a sufficient surface

1. **Put the complete operation where its invariant can hold.** If the caller
   needs to check stock and reserve it as one operation, let the inventory
   authority test and mutate together. Validate the guarantee at storage or
   synchronization boundaries that control the actual state. A preview or
   `canReserve` can be useful for planning if its result is advisory.
2. **Choose responsibility, form, and substitution separately.** An operation
   can coordinate several participants and still have a focused client task.
   Consider a function for one cohesive operation, a value for a domain
   invariant, or a class for behavior with a meaningful lifetime. Introduce a
   separate port when a client needs an independent role or provider boundary.
   One provider may justify a port. Two similar classes may serve different
   roles. [S27](sources.md#s27) [S32](sources.md#s32)
3. **Retain only necessary authority.** Grant the client the capabilities needed
   for its use. A read view and a mutable resource have different powers.
   Specify identity, liveness, retention, and release. A wrapper that passes
   through a mutable child, callback receiver, or raw handle may also pass on
   the owner's authority. [State-leak audit](state-leak-audit.md)
4. **Let policies and implementations vary separately.** Express the role
   using consumer-native concepts when shielding a provider. Place translation
   in an adapter that can satisfy the full promised behavior. Expose extension
   hooks and subtype relationships only when supported consumers need them.
   [Abstraction decisions](abstraction-decisions.md)
   [Extensibility](extensibility.md)

## Compose compatible promises

On each branch that proceeds, confirm that the previous step's guarantees
establish the next step's obligations for every result allowed on that branch.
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
[S59](sources.md#s59)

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
  composition and a plausible mismatch. [Contract verification](contract-verification.md)

For naming and construction details use [Signatures](signatures.md). For
existing packages use [API family review](api-family-review.md).
