# Verify software contracts

## Review the specification before testing code

1. **Check coverage.** Walk an ordinary call and a boundary or alternate
   outcome that matters to the client. Include rejection, repeated calls, slow
   work, and resource release when the contract covers them.
2. **Check consistency.** Verify that all stated outcomes can occur only under
   their allowed conditions and that each admitted call has a defined set of
   possible outcomes. Resolve contradictions among units, limits, identities,
   ordering, and effects.
3. **Check feasibility.** Locate the owner and dependencies of each major
   guarantee. An atomic transition must reach the authority that owns the state.
   An upper bound needs a feasible allocation or scheduling policy. A timeout
   needs a specified clock, budget, and outcome scope.
4. **Check observability.** State what a supported client could observe when a
   promise is violated. For guarantees that observations alone cannot
   establish, identify the additional evidence needed, such as a resource
   bound or a consistency argument.

## Derive acceptance cases

[Review the promise](#review-the-specification-before-testing-code). For a
[change](#check-a-proposed-change), compare old and new behavior.
Write the starting state, request or sequence, allowed observations, and any
invariant or cleanup obligation. Include behavior after rejected operations.
Select cases by risk and the stated domain. Partition inputs and sample
meaningful boundaries, including empty input and values just inside or outside
a supported limit. For violations of a caller obligation, specify a test only
where the boundary promises validation or particular behavior. [S55](sources.md#s55)

| Guarantee | Example of a public witness |
| --- | --- |
| Valid transition | After a successful reservation, the published balance and returned reservation agree. |
| Rejection and recovery | An insufficient-stock result leaves that request without an effect. A subsequent valid call can proceed. |
| Ownership | Mutate a retained input or a returned value if the caller is allowed to. Observe whether a promised snapshot changes. Check a legitimate live view as a control. |
| Deferred timing | Before iteration, inspect a supplied source's observable read position. Consume one item, then confirm borrowed-source ownership after abandonment. |
| Concurrency | Hold a controlled effect at a barrier. Overlap two calls, then inspect the allowed outcomes and the final invariant. |
| Allowed alternatives | If any matching item is permitted, assert membership and the documented error on absence. Use exact order only for a promised order. |
| Extension | Exercise one supported client with each implementation. Verify outcomes, category mapping, and behavior after a retry or failed hook. |

Select a [verification method](#choose-a-verification-method) that can observe
the promised effect. Use the same conformance cases for implementations of a role. Keep adapter
tests for translation and provider-specific errors, and integration tests for
guarantees supplied by a real dependency. A fake source is useful for short
reads, injected failures, or reordered completions. A storage-backed test is
needed to support a claim about actual transactional behavior. Test application
effects at the supported boundary, including the public result or a later
observation, independently of private method names or incidental call order.
Use existing public capabilities as witnesses and controlled environments
for tests that produce external effects.

## Choose a verification method

- **Types and schemas.** Check admitted combinations, change to a type parameter,
  existing call-site and implementer compilation, and wire schemas where used.
  Runtime input validation and behavioral claims need their own evidence.
- **Examples and properties.** Use representative cases first. Where a claim
  spans many inputs, generate admitted inputs and assert the relevant relation
  or invariant. Include required edge cases explicitly. For a stateful API,
  generate traces against a small reference model when useful. Minimize a
  failing trace while preserving its preconditions, e.g. read one byte,
  reject an invalid seek, then read the next byte. Finite tests cover the
  sampled behavior. [S58](sources.md#s58)
- **State and concurrency.** Use controlled completions, fake clocks, barriers,
  or model checking with a stated model and bounds. Check both orders of a race
  when both are allowed. For linearizability, include histories with pending
  calls and reject observations that depend on a future invocation. Finite
  histories can reveal violations. A model-checking result covers its stated
  model and assumptions. Match those assumptions to runtime tests.
  [S56](sources.md#s56) [S57](sources.md#s57)
- **Consumer and provider interactions.** When independent deployments matter,
  verify concrete consumer-needed requests and responses with the provider.
  This complements the provider's domain, concurrency, and resource tests.
  [S60](sources.md#s60)
- **Compatibility.** Reuse old representative callers and external
  implementations. Verify source, previously compiled consumers where ABI
  matters, and observable behavior. Exercise old data or protocol messages in
  [supported version combinations](contracts-compatibility.md#data-across-versions).

## Platform evidence

Pin target, version and flags. Check the official rule. Compare a minimal
supported client with a contrasting case. Separate
static acceptance, runtime effects and project policy. When a check is
unavailable, label the claim unverified and give the resolving observation.

## Check a proposed change

For a repair, reproduce the observable defect on the old version when
possible, then check the same witness after the change. Keep a control for
intended identity, liveness, ordering, or mutability. Compare semantic results
for an optimization whose representation changes. Establish existing reliance
before replacing an observed behavior. For an intended API change, specify
the new expected observations and who needs to move to it.

For a new design, provide proposed acceptance cases and execution assumptions.
For implemented work, distinguish executed observations from conclusions based
on inspection. Record the checked versions, outcomes, and any remaining gaps
or open requirements. See the [bounded parser](worked-example.md#acceptance-cases) and
[component](component-contracts.md#verify-through-the-host-boundary) for worked acceptance scenarios.
