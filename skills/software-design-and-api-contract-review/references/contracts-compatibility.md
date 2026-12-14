# Behavioral contracts, verification, and compatibility

## Contents

- [Describing a contract](#describing-a-contract)
- [Resolve conflicting contract evidence](#resolve-conflicting-contract-evidence)
- [Errors and effects](#errors-and-effects)
  - [Public failure categories](#public-failure-categories)
  - [Exception contracts](#exception-contracts)
- [Reads and changes](#reads-and-changes)
- [Ownership and lifecycle](#ownership-and-lifecycle)
- [Substitutability and optimization](#substitutability-and-optimization)
- [Equality, matching, ordering, and hashing](#equality-matching-ordering-and-hashing)
- [API evolution](#api-evolution)
  - [Data across versions](#data-across-versions)
- [Verification and acceptance](#verification-and-acceptance)

Use this guide for disputed promises, observable behavior, and changes to a
supported boundary.

## Describing a contract

Follow [contract design](contract-design.md#specify-obligations-and-guarantees)
for the specification. Document guarantees that the types leave implicit,
such as a `[from, to)` interval, permitted stale results, callback order, or
errors deferred until iteration. Distinguish required resource or complexity
bounds from measured performance under a particular workload.

## Resolve conflicting contract evidence

Do not treat tests, implementation, or comments as automatically authoritative.
Separate these evidence sources:

- Applicable mandatory protocol/language/framework requirements and expressly
  adopted standards. Verify scope and versions; recommendations are not mandates.
- Published API promises, stability policies, and approved product requirements.
- Observed implementation behavior, existing tests and real consumer reliance.
- A proposed future contract, including authorized incompatible changes.

Record each conflicting promise, its source and affected clients. Determine
whether the current behavior violates a binding requirement, reflects a deliberate
compatibility commitment, or exposes an unspecified contract. A test asserting
a legacy behavior is evidence of reliance, not proof that it is normative.
An implementation detail does not become a supported promise merely because it
is observable; persistent and widespread reliance can nevertheless make a fix
operationally breaking.

If an adopted standard conflicts with a published promise, do not silently
discard either: identify the incompatible obligations, impact, and options
such as a standards-compliant adapter, deprecation, versioned contract or
explicitly approved migration. Correctness/security requirements can justify an
urgent fix, but record its compatibility consequences separately. Do not weaken
a documented invariant or change a test merely to make existing code pass.

If the user has explicitly authorized a breaking change, state exactly which
promise changes, why, and what consumers must do; permission is not proof that
the change is architecturally justified. When a material ambiguity remains,
present a provisional decision and the evidence or approval needed before
irreversibly changing the published boundary. Preserve a witness of the old
behavior and test the intended new promise plus unaffected controls.

## Errors and effects

Use [Failure contracts](failure-contracts.md#errors-and-effects) for observable
effects, recovery, and retry decisions.

### Public failure categories

See [public failure categories](failure-contracts.md#public-failure-categories).

### Exception contracts

See [exception contracts](failure-contracts.md#exception-contracts).

## Reads and changes

Separate reads and changes by meaning. A lookup may use a cache or perform
I/O, but must not unexpectedly change domain state. Under strict CQS, queries
return a value without changing observable state, and commands change state
without returning a value [S30](sources.md#s30). A name such as `get` or `find`
does not establish either guarantee. An ID, receipt, removed element, or updated
state can be a useful result from a modifying operation, including an atomic
operation; describe this as a deliberate exception to strict CQS. Separating
reads and changes does not require CQRS, a message bus, or separate stores.
CQRS separates read and write models and does not require separate databases
in every case [S30](sources.md#s30).

## Ownership and lifecycle

Name the result model: an independent value, snapshot, read-only view, shared
mutable object, stream, or iterator. A read-only view may reflect owner changes
and is not necessarily a snapshot. An immutable wrapper may contain a mutable
stream. Specify which nested values a snapshot isolates and who can
advance, close or detach each resource.

Check both sides of the boundary: retained caller inputs can change after
validation, and returned values or callbacks can expose aliases to owned
state. Use the [state-leak audit](state-leak-audit.md) to trace ownership,
mutation paths, and lifetimes; visibility modifiers alone are not evidence
that state remains under the owner's control. Intentionally shared mutable
state requires an explicit contract, not an automatic defect finding.

For resources, specify who closes them, whether they remain usable after
transfer, and whether repeated `close()`/`dispose()` or iteration is supported.
For lazy results, state when acquisition, consumption, and failure occur.
An operation can acquire a resource before returning and defer reads and
their errors until iteration. Choose a surface that makes expensive loading
apparent to callers.

For async or callback APIs, define completion, whether cancellation stops the
work or only the wait, callback timing, reentrancy, and subscription cleanup.
`Promise`, `Future`, and `suspend` do not answer those questions by themselves.
Include work and retained references that outlive the call when checking
the [state-leak audit](state-leak-audit.md).

Do not expose a partially initialized working object. If `unstarted` is a
valid state, make it an intentional part of the lifecycle rather than a hidden
requirement to remember three setter calls first.

For cancellable, asynchronous or streaming boundaries, see
[Async contracts](async-contracts.md) for the detailed lifecycle and bounded-work
procedure.

## Substitutability and optimization

Apply LSP to the contract's promises [S03](sources.md#s03). A replacement must
not reject valid inputs, omit promised effects, weaken result guarantees, or
violate promised invariants and state transitions. It need not preserve
unspecified implementation details.

Compare declared input and output variance separately from semantics: a subtype
should not narrow the accepted input domain or widen the possible result domain
beyond the promise. In a read/write role, check both directions and the effects
of aliases; a mutable generic container is not automatically safe under
covariance. Test a real substitution even when the compiler accepts it.
Check [operation replacement](generic-contracts.md#check-variance-and-writable-capabilities).

For a cache, compare cached and uncached paths on relevant observable
properties: arguments, dependencies, errors, results, scope, mutation, user or
tenant, configuration, and invalidation. Establish whether callers need the
same object or an equivalent value. Do not substitute another caller's cached
dependency instance when that changes the contract. If stale responses are
allowed, define the policy; do not demand identical freshness contrary to the
cache's purpose. Use the [state-leak audit](state-leak-audit.md) to check key
scope, shared result aliases, and state retained between callers.

Try two identical lookups. A registry may supply equivalent values or new
instances. Derive identity and lifetime from the provider's promises.

## Equality, matching, ordering, and hashing

Choose semantics from the consumer's task rather than from method names.
Reference identity, domain identity, value equality, compatibility/matching,
and ordering are independent contracts. An identifier may represent the same
entity across distinct instances; a value may be equal to another independently
constructed value. Specify supported operand types, normalization, units,
null/absence, and behavior for incompatible values.

- If the contract requires equivalence, check reflexivity, symmetry and
  transitivity over its domain, with consistent results while the relevant state
  is unchanged. Check whether a weaker relation such as partial equivalence
  suffices for the actual client.
  Define how subclasses, different representations, and special
  values participate. Do not force floating-point NaN or approximate comparisons
  into an equivalence relation without an explicit policy.
- matches may be directional, contextual, wildcard-based, or approximate.
  Define which operand is the pattern and which is the candidate, what is
  considered compatible, and how partial input is handled. Matching need not
  be symmetric or transitive. Do not substitute it for equality or use it
  as a hash-key equivalence.
- compare defines an ordering or partial ordering over a stated domain.
  Document result signs or enum values and the meaning of zero/equivalent.
  Require antisymmetry of comparison signs, transitivity, and consistent
  equivalence classes for a total comparator. A total order compares every
  supported pair; a partial order can have incomparable values. Represent
  incomparability explicitly rather than silently treating it as equality.
  A comparator returning zero for distinct values can be intentional; for
  sorted sets/maps that may collapse keys, so document consistency with
  equals and test actual collection behavior.
- If hashing participates in lookup, equal keys must have equal hashes;
  equal hashes need not imply equality. A hash need not be stable across
  processes or versions unless promised. Keep equality/hash/order-relevant
  state stable while an object is a key; otherwise remove and reinsert it
  under the collection's rules or use an immutable key projection.

Example: a normalized media type can define equality of its canonical type,
subtype, and chosen parameter semantics. A media range with wildcards can
match a concrete media type without being equal to it. A numeric comparison
of quantities in incompatible units might be undefined until conversion.
Do not choose normalization, ignored parameters, wildcard semantics, or
cross-type equality without the actual specification or client requirements.

Use property-style contract tests with same-instance, independently equal,
unequal, incompatible, and normalization-edge values. Test reflexivity,
symmetry, transitivity and stable hash agreement when applicable; test ordered
triples, ties, and incomparability separately. Exercise actual maps/sets,
including collisions and key mutation. Apply the adopted language or collection
contract rather than inventing a universal equality method or requiring every
value to be comparable.

```text
x = NaN
equal(x, x) -> false   // when preserving unordered numeric equality
```

A map requiring reflexive key equality needs a different domain or an
explicit key policy with a consistent hash.

## API evolution

Check compatibility along distinct dimensions:

| Dimension | Who or what can break |
|---|---|
| Caller source code | Positional or named calls, types, imports, and overload resolution |
| Contract implementers | Adapters, third-party plugins, test doubles, and classes using `implements` |
| Inheritance | Visibility, overrides, `protected` members, `final`, and constructors |
| Behavior | Defaults, errors, ordering, units, validation, effects, and freshness |
| Data or protocol | Serialization, schemas, fields, enum values, cursors, and ID formats |
| ABI, where relevant | Already compiled consumers and generated methods |

Do not assume an additive change is compatible. A new required interface method
affects implementers; a new closed enum or union variant may break exhaustive
handling. An options field affects construction and serialization.

```text
old: fetch(key)
new: fetch(id, timeout = default)
probe: fetch(key = k)           // old named caller
probe: implement fetch(key)     // existing provider
probe: run old compiled client against new library
```

Check label changes, generated copies, destructuring, overloads and
accessors. Defaults may preserve a positional source call yet change an
exported binary signature. Verify supported targets with existing binaries
and compare behavior before and after recompilation.

For a published boundary:

1. Find the current contract, stability promises, callers, and implementations.
2. Distinguish compatible fixes, extensions, and breaking changes.
3. Consider retaining the old entry point with delegation, an adapter, a
   separate capability interface, or a separate version according to the change.
4. On a compatible path, preserve the existing promises. For an authorized
   incompatible change, describe the affected guarantees, release boundary,
   and what consumers must change. Document deprecation when applicable.
5. Choose checks for prior use and the new guarantees. Run them when
   validating the implementation.

If the project adopts SemVer 2.0.0, classify the aggregate change against the
declared public API [S25](sources.md#s25). For major versions above zero:

- PATCH: backward-compatible fixes of incorrect behavior.
- MINOR: backward-compatible public additions or marking public functionality
  deprecated; it may also include substantial internal improvements and fixes.
- MAJOR: backward-incompatible public changes. Deprecate and document a migration
  before removal where feasible. Do not evade the rule by relabeling a supported
  capability as internal.

Version 0.y.z denotes initial development; the API is not assumed stable by
SemVer, but explicit project promises and downstream constraints still matter.
The specification does not prescribe a universal minor/patch policy for 0.x.
Never alter an already released version's contents.

Distinguish a fix restoring documented behavior from changing a supported
behavior. Even a documented-contract fix can disrupt widespread reliance on the
old result; investigate affected clients, announce the impact, and consider a
more conservative release or migration. Do not infer compatibility merely from
the word "bugfix". For other versioning policies, follow the adopted policy.

### Data across versions

List the writer and reader versions that can meet during deployment, replay
and rollback. Include stored data and any intermediaries. For each supported
path, check both decoding and the consumer's next action.

| Path | Check |
|---|---|
| Old writer to new reader | Missing fields, defaults, old units and the meaning of existing IDs |
| New writer to old reader | New alternatives, unknown fields, exhaustive handlers and behavior after a read and rewrite |
| New data after rollback | Can the previous version still read and update it without loss or reinterpretation? |
| Format conversion or relay | Does a round trip preserve required values, presence and precision? |

For example, adding a Protocol Buffers enum value can preserve binary
decoding while breaking an exhaustive switch on regeneration. A ProtoJSON
relay can discard unknown fields. Exercise the actual generated clients and
relay with old and new messages. [S68](sources.md#s68)

If only upgraded readers can handle the change, deploy compatible readers
before enabling new writes. Keep writes readable by rollback targets until
the rollback window closes, or plan a reversible data migration. Test the
old reader against data already written by the new version.

## Verification and acceptance

Use [contract verification](contract-verification.md) for observable
acceptance cases and evidence. For authority and ownership, use the
applicable mutation, retention, and caller-isolation scenarios in the
[state-leak audit](state-leak-audit.md).
