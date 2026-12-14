# Design an observable contract

## Identify the client task

Sketch a call that completes the client's task and a result that changes
what the client does next. For instance, an upload receipt might mean
accepted or ready to read. A client that immediately downloads the file
needs to tell the difference. Check whether an existing operation already
delivers the needed promise. [S02](sources.md#s02)
[Map scenarios to calls](api-surface-design.md#map-scenarios-to-calls)

## Start with clients and evidence

Use published promises and real caller behavior to resolve questions that
change the design. A raw input sample can settle units and validation.
A provider's decision record can settle what survives a timeout. Check
[conflicting evidence](contracts-compatibility.md#resolve-conflicting-contract-evidence)
before treating observed behavior as binding.

For a reversible choice, proceed under a stated assumption. When alternatives
give different guarantees, identify the deciding fact. Ask a focused question
only if available evidence cannot settle a material blocker.

## Specify obligations and guarantees

Establish the [caller task](#identify-the-client-task) and
[available evidence](#start-with-clients-and-evidence) before committing to a guarantee.

| Part | Questions |
| --- | --- |
| Admitted inputs and states | What types, units, bounds, equivalents, combinations, and starting states are supported? |
| Caller obligations | Which state, resource, permissions, or ordering must already hold? Can the caller know it without racing another actor? |
| Successful outcome | What must be true of the result, state, and externally visible effects? Which choices can vary without breaking callers? |
| Invariants | What remains true at published observation points, including callbacks and failures? Who preserves it across changes? |
| Expected failure | What can the caller distinguish, when and where does it observe the failure, and what can it safely do afterward? [Failure categories](failure-contracts.md#public-failure-categories) |
| Ownership and lifetime | Who may retain, mutate, close, cancel, or reuse inputs and results? When does the work begin and end? |
| Time and resources | What order, synchronization, deadline, memory, or work bounds do supported callers need? What assumptions make those guarantees feasible? |

Choose where the boundary enforces each obligation. An internal helper
can require a positive count. A public entry point accepting raw numbers
must handle zero if it promises `InvalidQuantity`. If a check depends on
shared state, the caller may need an [atomic operation](contract-architecture.md#place-atomicity-at-the-authority).
[S54](sources.md#s54)

Describe the caller's abstract state and keep representation choices private.
For each admitted call, ensure the allowed outcomes cover all cases and
can coexist with the invariants. Resolve overlaps by precedence or an
explicit set. “Any matching item” is testable once matching and absence
are defined. Promising the first match also requires an order and tie rule.
That stronger promise can rule out existing providers.
[S01](sources.md#s01) [S55](sources.md#s55) [S03](sources.md#s03)

[Check the draft](#review-the-draft-against-the-client) on a concrete call.
See [removal](#a-small-stateful-example) for serialized work and
[histories](#model-histories-when-time-matters) for overlapping calls.

## A small stateful example

A single-owner key store supports serialized calls and stores immutable values.
Clients need to remove a mapping and may use the removed value afterward. The
contract uses key equivalence and stored values as its abstract state.

```text
remove(key: Key) -> Removed(value) | Missing

Caller obligation
  The store is open and key belongs to its documented key domain.

Removed(value)
  A mapping for the equivalent key existed at entry.
  value is its previously stored value.
  That mapping is absent on return. Other mappings are unchanged.

Missing
  No equivalent key existed at entry.
  The store is unchanged.

Invariant
  At publicly observable boundaries each equivalence class has at most one mapping.
```

An independent result requires an explicit ownership rule if mutable values are
introduced. Test existing and missing keys, including two equivalent keys. A
separate `contains` call may serve a read-only client. Callers can remove an
entry directly. If the store later admits overlapping calls, specify their
relation to overlapping writes and where each transition becomes observable.

## Model histories when time matters

Write a short state table for an operation with retained state or callbacks.
Include the starting state, allowed events, guards, next state, result, and
effect as applicable. Define when new calls are accepted and what happens to
outstanding work after disposal, failure, or replacement. Pair an absence of
invalid effects with a positive progress guarantee under explicit conditions.
For example, “cancelled listeners receive no further deliveries” is a safety
property. “A healthy subscriber with demand eventually receives an available
item” needs scheduler, resource, and progress assumptions. A state model can
identify these obligations before coding. [S56](sources.md#s56)

A timeout establishes what the caller observed at a deadline. An underlying
effect may already have occurred. When retries are part of the task, define
intent identity, scope, validity period, conflicting payloads and what
ends retries. For resources, name the owner on every exit path.
[Async contracts](async-contracts.md#retrying-an-intent) [S59](sources.md#s59)

## Review the draft against the client

Walk the client scenarios using only public promises. Check that the
[dependencies compose](contract-architecture.md#compose-compatible-promises).
Derive an [observable case](contract-verification.md#derive-acceptance-cases)
for each material decision. If the scenario fails, revisit the promise or
the boundary.
