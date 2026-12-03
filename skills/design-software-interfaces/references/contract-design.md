# Design an observable contract

Read this when a caller or provider needs a new promise, when the current
behavior is ambiguous, or when a proposed change needs precise acceptance
criteria. Use the smallest contract that completes the supported tasks.

## Identify the client task

Start with the problem the caller needs to solve. A requested class,
interface, or method name may be a proposed solution to explore. Sketch a call
that lets the client finish its task and a result that requires a different
next action. [S02](sources.md#s02)

A short purpose statement is enough for many contracts.

```text
A caller processing an upload needs to distinguish an accepted upload
from one that finished, so it knows when the new resource is usable.
```

Identify the boundary that delivers this capability. If an existing operation
already supports the same task and promises, use that evidence before adding
a member or role. Record deliberate exclusions when the client could otherwise
reasonably expect the missing capability.
[Map scenarios to calls](api-surface-design.md#map-scenarios-to-calls)

## Start with clients and evidence

Collect the facts that can change the promise or the design. Scale the intake
to the decision.

| When | What to collect | Where to look |
| --- | --- | --- |
| Any task | Caller, intended outcome, boundary, ordinary usage, and any material limit or alternate outcome | Request, usage examples, real call sites, or a proposed client call |
| Existing or published API | Current promises, constraints on changing them, and affected callers, implementations, or data | Versioned docs, types, consumers, tests, and observed behavior |
| Domain and validation matter | Admitted values, units, defaults, meaningful invalid inputs, and relevant invariants | Domain rules and the data the caller can actually supply |
| Effects or resources matter | Who may request and commit each effect, who owns state or handles, and what can remain changed after failure | Authorization rules, state transitions, and actual dependencies |
| Work can overlap, defer, or retry | Commit and observation points, allowed ordering, lifetime, deadlines, and the identity of repeated intent | Client flow, provider behavior, and runtime constraints |
| Platforms or limits affect the choice | Supported versions, required protocols, capacity or cost constraints, and available enforcement | Adopted specifications, runtime capabilities, and measured workloads when relevant |

For existing behavior, distinguish published or required guarantees from
observed behavior and assumptions. Find the authority for a disputed promise.
Keep an incompatible choice provisional until the binding requirements and
consumer impact are clear.
[Contract evidence](contracts-compatibility.md#resolve-conflicting-contract-evidence)

When a missing fact could change a guarantee, its owner, or compatibility,
check the available evidence. Proceed with a stated assumption for a
reversible choice. Give conditional alternatives when different guarantees
would lead to different designs. Ask a focused question only when the missing
fact blocks a material decision and the available evidence cannot resolve it.
For example, determine whether an upload receipt denotes acceptance or
completion before promising that the resource can be read.

## Specify obligations and guarantees

| Part | Questions |
| --- | --- |
| Admitted inputs and states | What types, units, bounds, equivalents, combinations, and starting states are supported? |
| Caller obligations | Which state, resource, permissions, or ordering must already hold? Can the caller know it without racing another actor? |
| Successful outcome | What must be true of the result, state, and externally visible effects? Which choices can vary without breaking callers? |
| Invariants | What remains true at published observation points, including callbacks and failures? Who preserves it across changes? |
| Expected failure | What can the caller distinguish, when and where does it observe the failure, and what can it safely do afterward? [Failure categories](contracts-compatibility.md#public-failure-categories) |
| Ownership and lifetime | Who may retain, mutate, close, cancel, or reuse inputs and results? When does the work begin and end? |
| Time and resources | What order, synchronization, deadline, memory, or work bounds do supported callers need? What assumptions make those guarantees feasible? |

Meyer's Design by Contract gives a useful division of client obligations,
supplier promises, and invariants. Choose how each obligation is enforced at
the actual boundary. For example, an internal call can rely on a validated value
type. A public entry point that promises `InvalidQuantity` must classify invalid
quantities as an outcome, even when an internal helper takes a positive number
as a precondition. A precondition that depends on shared state can race. Prefer
an operation with an atomic test and transition if callers need that guarantee.
[S54](sources.md#s54)

Use the client's abstract state. A mapping, reservation, or byte sequence may
have several concrete representations. Keep representation invariants and
algorithm choices with their implementation. Describe the relation between the
observable starting and ending state, including which effects remain absent
or partial after rejection. Specify intermediate ordering when a client
relies on it. [S01](sources.md#s01) [S55](sources.md#s55) If a search allows any match,
explain which values qualify and how absence is represented. If a caller needs
the first match, define the order and ties. This choice changes both consumer
behavior and the set of valid implementations. [S55](sources.md#s55)

For drop-in substitution, a replacement must accept previously admitted
inputs and preserve their guarantees, including the limits on effects and
histories. Tightening a published result guarantee can help callers while
making an existing external implementation nonconforming. Consider both
sides of the published boundary. [S03](sources.md#s03) [S55](sources.md#s55)

Define the set of permitted outcomes for every admitted call. Check that the
conditions and effects of each promised outcome can coexist with the
invariants. If conditions overlap, state the allowed set or which condition
takes precedence. A choice such as “any matching item” is a testable promise.
Treat an unresolved ordering requirement as an open decision.

### A small stateful example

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
intent identity, scope, validity period, and the response to conflicting
payloads. For resources, say who releases them on all significant paths.
[Async contracts](async-contracts.md) [S59](sources.md#s59)

## Review the draft against the client

Walk the client scenarios using only the draft's public promises. Check that
a plausible owner and implementation can deliver them, then derive an
observable case for each material decision. If the scenario needs different
semantics, revisit the promise or the boundary. [Contract architecture](contract-architecture.md)
[Contract verification](contract-verification.md)

See the [bounded parser](worked-example.md) and [component](component-contracts.md)
for worked contracts and acceptance cases.
