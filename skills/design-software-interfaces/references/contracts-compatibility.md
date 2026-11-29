# Behavioral contracts, verification, and compatibility

## Contents

- [Describing a contract](#describing-a-contract)
- [Resolve conflicting contract evidence](#resolve-conflicting-contract-evidence)
- [Errors and effects](#errors-and-effects)
  - [Public failure categories](#public-failure-categories)
- [Ownership and lifecycle](#ownership-and-lifecycle)
- [Substitutability and optimization](#substitutability-and-optimization)
- [Equality, matching, ordering, and hashing](#equality-matching-ordering-and-hashing)
- [API evolution](#api-evolution)
- [Verification and acceptance](#verification-and-acceptance)

Use this as an engineering template. It combines practical consequences of
contract design; the checklist is not a single standard. For a small pure
transformation, do not produce a report on async work, transactions, or
distributed idempotency. Cover only what matters to its clients.

## Describing a contract

| Aspect | Question the contract should answer |
|---|---|
| Purpose | What one understandable capability does the client receive? |
| Input | Which values are valid, in which units, and within which bounds? |
| Preconditions | In what state or context is the call allowed? |
| Result | What counts as success; what are the result's shape, order, completeness, and repeatability? |
| Postconditions | Which properties are guaranteed after success? |
| Failure | Which failure categories can clients distinguish, and what remains changed? |
| Effects | What changes beyond the returned value; is there I/O, event emission, or background work? |
| Ownership | Who owns supplied or returned data and resources, and who may mutate them? |
| Timing | When does work happen; are cancellation, deadlines, or retries needed? |
| Concurrency | Are concurrent or repeated calls and callbacks supported? |
| Extension | Which variants and extension points are supported? |
| Limits | Which resource or timing properties matter, and what evidence supports them? |

Do not write comments that merely repeat types. Document what the signature
cannot show: a `[from, to)` interval, object identity, allowed stale results,
atomicity, callback order, or errors deferred until iteration. Do not promise
precise performance without measurements; state any required complexity
guarantee separately.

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

Choose an error mechanism consistent with the project: typed exceptions,
a result with success/failure variants, or another established convention.
Do not impose `Result` on every language or use a boolean when callers must
distinguish several outcomes.

Distinguish these where clients need different responses:

- A missing record and unavailable storage.
- An empty list and an inability to execute the query.
- Invalid input and a conflict with current state.
- Cancellation or timeout and confirmed failure before a side effect.
- Full completion, partial results, and an unknown outcome.

For a modifying operation, describe the state after failure: unchanged,
partially completed, rolled back, or requiring later reconciliation. Do not
hide an infrastructure failure behind an empty successful value. Do not create
a public exception type for every internal step when clients respond to them
identically; preserve the technical cause for diagnosis.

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

For retries of a significant command, establish the identity of the intent,
the key's scope and lifetime, behavior for the same key with a different
payload, which effects are protected, and the result returned on repetition.
An `idempotencyKey` field alone does not establish exactly-once processing or
retry safety.

### Public failure categories

Define failures from the consumer's required response: correct invalid input,
retry unavailable infrastructure, resolve a domain conflict, cancel, or stop
on a violated invariant. Map each public operation to these categories, their
stable data and post-failure state. Error messages and provider codes are
diagnostic details unless explicitly part of the contract.

Keep expected input/domain/availability errors distinct from programming
errors and broken invariants. A standard exception or result is sufficient
when it expresses the required stable meaning. A custom concrete exception
is reasonable for a stable category controlled by one library. Introduce an
exception interface or shared failure type when independent implementations
need to expose the same recoverable category without consumers depending on
each implementation. Do not create a separate marker for every internal error
or invent a universal exception hierarchy for unrelated roles.

At adapter boundaries, translate documented provider failures into the public
categories when consumers need provider independence. Preserve the cause and
relevant safe diagnostic context; avoid exposing credentials or private
provider state in public errors. Catch only failures the boundary can
meaningfully translate. Do not turn arbitrary programming errors, cancellation,
or fatal failures into an ordinary retryable error. In languages without
checked exception declarations, document relevant errors and enforce them
with shared contract scenarios; do not promise that no unexpected runtime
error can ever occur. For result-based APIs, use the corresponding typed
variants and preserve the same distinctions.

See the [PHP exception example](php.md#php-contract-exceptions) for marker
interfaces and the [worked library example](worked-example.md) for shared source
failures. Test the consumer's error handling, including preservation of
the cause and separation of invalid input from I/O.

## Ownership and lifecycle

Name the result model: an independent value, snapshot, read-only view, shared
mutable object, stream, or iterator. A read-only view may reflect owner changes
and is not necessarily a snapshot. An immutable wrapper may contain a mutable
resource: PSR-7 explicitly distinguishes message and stream behavior
[S15](sources.md#s15). Specify which nested values a snapshot isolates;
copying only the outer collection does not establish that guarantee.

Check both sides of the boundary: retained caller inputs can change after
validation, and returned values or callbacks can expose aliases to owned
state. Use the [state-leak audit](state-leak-audit.md) to trace ownership,
mutation paths, and lifetimes; visibility modifiers alone are not evidence
that state remains under the owner's control. Intentionally shared mutable
state requires an explicit contract, not an automatic defect finding.

For resources, specify who closes them, whether they remain usable after
transfer, and whether repeated `close()`/`dispose()` or iteration is supported.
For lazy results, state when I/O and failures occur. Do not make expensive
loading an unexpected side effect of an ordinary getter without an established,
documented convention.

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
covariance. Language rules can permit unsound assignments (including
TypeScript method bivariance), so run representative cross-implementation
scenarios, not only compiler checks. See the language examples.

For a cache, compare cached and uncached paths on relevant observable
properties: arguments, dependencies, errors, results, scope, mutation, user or
tenant, configuration, and invalidation. Establish whether callers need the
same object or an equivalent value. Do not substitute another caller's cached
dependency instance when that changes the contract. If stale responses are
allowed, define the policy; do not demand identical freshness contrary to the
cache's purpose. Use the [state-leak audit](state-leak-audit.md) to check key
scope, shared result aliases, and state retained between callers.

Do not infer singleton semantics from the name `ContainerInterface`: PSR-11
allows successive `get()` results to differ depending on implementation or
configuration [S14](sources.md#s14).

## Equality, matching, ordering, and hashing

Choose semantics from the consumer's task rather than from method names.
Reference identity, domain identity, value equality, compatibility/matching,
and ordering are independent contracts. An identifier may represent the same
entity across distinct instances; a value may be equal to another independently
constructed value. Specify supported operand types, normalization, units,
null/absence, and behavior for incompatible values.

- equals denotes an equivalence relation over its declared domain: reflexive,
  symmetric, and transitive, with consistent results while the relevant state
  is unchanged. Define how subclasses, different representations, and special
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
value to be comparable. See [S49](sources.md#s49) and [S50](sources.md#s50)
for concrete equality/hash and comparator contracts; their language-specific
requirements do not automatically transfer to every API.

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
handling; an options field affects construction and serialization. In PHP,
check parameter names and existing implementer signatures even when a new
interface parameter has a default [S16](sources.md#s16). In Kotlin/JVM, even
a defaulted parameter can change the binary signature [S22](sources.md#s22).

For a published boundary:

1. Find the current contract, stability promises, callers, and implementations.
2. Distinguish compatible fixes, extensions, and breaking changes.
3. Consider retaining the old entry point with delegation, an adapter, a
   separate capability interface, or a separate version according to the change.
4. Preserve existing call semantics; document deprecation and migration when needed.
5. Run meaningful existing scenarios and checks of the new guarantees.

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

## Verification and acceptance

Choose checks by risk rather than by a target test count:

- For a new design, write realistic calls and negative examples with explicit
  errors or invalid types.
- For a fix, reproduce the observable contract violation and verify that the
  change removes it without altering adjacent promises.
- For multiple implementations, apply a shared set of contract scenarios.
- For a data boundary, check significant invalid values and combinations.
- For resources and side effects, check relevant failure and completion paths.
- For ownership and lifecycle, exercise the applicable mutation, retention,
  and caller-isolation scenarios in the [state-leak audit](state-leak-audit.md).
- For compatibility, check callers and implementers separately; check ABI only
  where it matters.

Do not replace outcome checks with tests of parameter counts, private names,
or exact internal call sequences. Do not expand the public API solely for
testing. Do not perform external modifying operations merely to verify an
example. Report tool-verified results, conclusions from analysis, and unknowns
separately.
