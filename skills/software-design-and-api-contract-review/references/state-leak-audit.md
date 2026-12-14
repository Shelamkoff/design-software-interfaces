# Audit State Leaks and Encapsulation

## Contents

- [Define the promise](#define-the-promise)
- [Discover and trace paths](#discover-and-trace-paths)
- [Copies and views](#copies-and-views)
- [Inspect time and scope](#inspect-time-and-scope)
- [Produce a behavioral witness](#produce-a-behavioral-witness)
- [Choose a bounded repair](#choose-a-bounded-repair)
- [Reject false positives](#reject-false-positives)
- [Report findings](#report-findings)

## Define the promise

A state leak lets a participant observe, change, retain or control state
beyond the contract. Shared storage can expose one caller's state to another
without a public getter. Track coupling to provider representations
separately. Check language rules for copying, visibility and callbacks.

For example, the same object can be safe to share between two reads yet
outlive the request that owns it. Consider the dimensions that matter.

| Dimension | Questions |
|---|---|
| Owner | Who may change it: caller, component, borrowed owner, or explicit co-owners? Is ownership transferred? |
| Reachability | Which external aliases, nested values, closures, handles, or receivers reach it? |
| Mutability | Can container structure, elements, keys, object internals, or underlying resources change? |
| Observation | Is the result a value snapshot at a defined time, a live view, or deferred work? |
| Identity | Is the same instance promised, only an equivalent value, or neither? |
| Scope | Is state valid for a call, instance, request, user/tenant, or process? |
| Lifetime and authority | Who can close, detach, cancel, emit, revoke, subscribe, or retain it, and until when? |

Read documentation, callers, tests, invariants, and established project behavior.
When ownership is unspecified, identify a contract gap or conditional risk instead
of asserting that every constructor copies or every getter returns a snapshot.
Distinguish compile-time restrictions from runtime promises and actual trust boundaries.

## Discover and trace paths

Start with the [promised isolation](#define-the-promise). Follow a supported
caller action through actual storage and back to an observable result.

- **Into the owner.** Trace constructor inputs, options, builders and injected
  services into fields and closures. Can another alias change a validated
  value? Normalize or copy as needed, then validate the representation that
  will be published. Include getters and copy hooks that can run foreign code.
- **Out to the client.** Follow getters, yields, events, callback receivers,
  errors, serialized output and handles. Check implicit return values.
  A cancellation closure returning a chainable removal call can hand the
  subscriber the publisher itself.
- **Through shared storage.** Follow nested objects, keys, backing buffers
  and resources across wrappers. Two distinct objects may reach the same
  bytes. Stop where immutability or a valid sharing agreement resolves the
  question. [Copies and views](#copies-and-views)
- **Across time.** Check [scope and lifetime](#inspect-time-and-scope) at
  suspension, reentry, disposal and reuse, including callbacks from
  dependencies and framework hooks.

Show the [smallest witness](#produce-a-behavioral-witness). Check
[legitimate sharing](#reject-false-positives) before [choosing a repair](#choose-a-bounded-repair) or [reporting](#report-findings).

## Copies and views

```text
input = [{limit: 5}]
owner = create(input)
saved = owner.snapshot()
live = owner.view()
input[0].limit = 9
observe(live[0].limit) -> 5         // create took an independent copy
owner.setLimit(0, 7)
observe(saved[0].limit, live[0].limit) -> (5, 7)
```

These results require owned input, a value snapshot and a live view. A membership
snapshot may intentionally share elements. Try changing a returned child
through another writable alias, then query the owner. Freezing the outer
object or restricting a caller's type may leave this path open.

For a byte window, change the backing store and reuse its buffer. Check
whether the client can reach bytes outside the window. An independent
snapshot can copy just the visible range into isolated storage. For ownership
transfer, verify which previous handles still work and when reuse is legal.

## Inspect time and scope

Trace construction, publication, validation, callbacks, suspension/yield points,
completion, disposal, and reuse. Check whether foreign code can observe an
intermediate state, reenter an unfinished transition, or use retained authority
after the promised lifetime. Reentrancy can occur in a single thread.

Check whether initialization can be repeated through a supported public entry
point, factory, deserialization hook or direct constructor call (where the
language permits it). Validate before publishing or replacing stored state;
a failed reinitialization must not invalidate a live object contrary to its
contract. If reinitialization is unsupported, enforce or document that boundary
as appropriate; do not treat reflection or malicious in-process access as
ordinary supported use.

Check whether registration, overridable calls or a factory publish the
object before initialization, including initialization of derived types.

Inspect callback arguments, receiver, timing, exceptions, retention and
cleanup results. Forwarding a listener directly can expose a publisher
through its receiver. A chainable removal method can return the publisher
too. For independent registrations try the same function twice.

```text
a = subscribe(listener)
b = subscribe(listener)
cancel(a) -> Done
cancel(a) -> Done        // if idempotence is promised
publish(event) -> one delivery through b
```

Check delivery already in progress and [component disposal](component-contracts.md#define-the-lifecycle-and-race-outcomes).
Trace short-lived collaborators captured by singletons, caches, pools,
subscriptions and background work across requests and tenants.

For caches, inspect all inputs on which promised results depend: arguments,
tenant/user and authorization context when relevant, configuration, dependency
identity, freshness, and invalidation. Check cached mutable results as well as keys:
one client can contaminate another through the same returned object. Do not add
every context field to every key blindly; derive partitioning from the contract.

Check cleanup after success, failure, cancellation, and reuse. Inspect lazy results
that outlive closed resources and callbacks that run after disposal. For streams,
include cursor movement, close and detach authority. An immutable message
can still contain a live stream.

## Produce a behavioral witness

Prefer the smallest supported client interaction that demonstrates the broken
promise. Observe public results, subsequent operations, controlled collaborators,
or lifecycle signals. Do not assert private field names or incidental call order.
Static reasoning can prove a violation; label it separately from an executed test.

| Probe | Observe | Legitimate-use control |
|---|---|---|
| Change an input or nested child after construction | Does later behavior violate retained-value semantics? | A deliberately live configuration should respond according to its contract. |
| Mutate a returned value, nested element, or exposed handle | Does the owner change without a supported transition? | A detached result may change independently; intentional shared entities may accept valid mutations. |
| Obtain a claimed snapshot, then mutate the owner through its API | Does the old result change against its snapshot promise? | A documented live view is expected to reflect owner changes. |
| Change an event payload or use its callback receiver | Can a listener corrupt later behavior or gain forbidden authority? | Deliberately shared payload/control contracts remain valid. |
| Reenter through a synchronous callback mid-transition | Is an invalid intermediate state externally observable? | A guarded call or explicit intermediate-state protocol may be correct. |
| Run client A, client B, then A again in one process | Do request/tenant state or cached results cross the wrong scope? | Shared immutable configuration and correctly partitioned results are valid. |
| Control two overlapping operations with barriers/deferred collaborators | Can one operation overwrite context retained by the other? | Explicit synchronization, ownership transfer, or independent state may satisfy the contract. |
| Consume deferred output or invoke retained callbacks around disposal | Is promised resource/callback lifetime violated? | Respect documented borrowing scopes and permitted in-flight completion. |

Use deterministic interleavings, fake clocks, or explicit completion barriers when
needed; avoid timing sleeps and real external side effects. Test contract-relevant
error paths, not an exhaustive interleaving matrix without a concrete risk.

For a fix, retain a regression that fails under the original behavior and passes
afterward, plus a relevant control demonstrating that valid sharing, identity,
liveness, or lifecycle behavior remains intact. Run applicable existing tests;
do not claim full absence of state leaks from a few probes.

## Choose a bounded repair

Protect the actual invariant at the first boundary that controls it.

- Copy only the necessary depth. For a coherent snapshot use an immutable
  version, exclusive access or synchronization across the whole capture.
  A deep clone or JSON round trip can lose identity, types and handles
  or run custom hooks.
- Limit the action a client can perform. Wrap callback receivers and return
  values as well as named operations. Preserve promised live observation.
- Restore invariants before invoking foreign code, or expose an explicit
  reentrancy protocol. Keep request data local and partition caches by
  inputs that change the promised result.

Document ownership transfer only when clients can meet it. Changing an
existing guarantee requires [compatibility analysis](contracts-compatibility.md#api-evolution).

## Reject false positives

A DTO may deliberately expose its values. A read-only view may reflect
owner changes. A shared entity can preserve its own invariants but still
break an enclosing aggregate's rules. Check both levels.

A mutation after valid ownership transfer might violate a caller obligation.
A cast or reflection probe matters when runtime isolation is promised or
when it models supported untyped consumers. Distinguish retained authority,
unwanted memory retention and disclosure to an unintended observer. Each
needs its own evidence.

## Report findings

Use the [shared review scale](../SKILL.md#review). Show the alias or
capability path and its observable consequence. Group paths that break
the same boundary for the same reason. Explain how the fix affects
identity, liveness or cleanup. Include a control for intended sharing.
