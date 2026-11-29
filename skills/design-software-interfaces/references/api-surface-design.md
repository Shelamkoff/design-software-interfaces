# Design a minimal sufficient API

## Contents

- [Establish the scope](#establish-the-scope)
- [Map scenarios to calls](#map-scenarios-to-calls)
- [Find missing and excessive operations](#find-missing-and-excessive-operations)
- [Choose construction and lifecycle](#choose-construction-and-lifecycle)
- [Review the cost of a contract](#review-the-cost-of-a-contract)
- [Worked design sketch](#worked-design-sketch)
- [Acceptance](#acceptance)

This is a design and review procedure, not a demand to expose every useful
helper or offer every conceivable feature. Start with real client calls
[S02](sources.md#s02), [S09](sources.md#s09), [S27](sources.md#s27).

## Establish the scope

Identify the client roles (ordinary caller, extension author, integrator,
administrator, framework), supported environments, intended abstraction level,
stability policy, and excluded use cases. Separate internal implementation,
public library API, extension API, and serialization/protocol contract. A method
being public in the language does not alone establish its support policy; a
published and documented promise cannot be removed merely by calling it internal.

Read existing documentation, interfaces, constructors, exports, tests, consumers,
and examples. When reviewing a library, inspect dependent packages, external
implementations, subclass hooks, DI registrations, dynamic calls, reflection,
configuration-driven entry points, and generated code when relevant. Search
results are not exhaustive evidence of absence. Explicitly state which consumers
or versions could not be inspected.

## Map scenarios to calls

For each real task, sketch the smallest ordinary call sequence and a boundary
or failure case. Include advanced scenarios only when supported or requested.

| Scenario evidence | Contract question |
| --- | --- |
| Client wants a complete operation | What inputs, output, errors, and effects are needed? |
| Multiple calls must occur in a precise order | Who owns that sequence and its atomicity? |
| Client wants to vary an implementation | Is variation a separate role, a configuration value, or internal policy? |
| Input is unavailable, unsupported, or changes | Can the client handle a meaningful failure without private knowledge? |
| Client needs partial or lazy output | What ordering, lifetime, termination, and resource guarantees are required? |

Classify each scenario as covered, awkward (possible but burdensome), missing,
or outside the supported scope. For each public member, record its supported
role, scenarios, semantic distinction, and compatibility obligation. Do not
invent hypothetical clients to justify speculative operations.

## Find missing and excessive operations

Consider adding a capability if a supported client must:

- reimplement the library's own validation, matching, conversion, or policy;
- access concrete types or private storage to accomplish a promised task;
- assemble a correctness-sensitive sequence with no way to preserve invariants;
- copy or consume unbounded input to perform an ordinary bounded operation;
- infer error categories from implementation messages or ambiguous sentinel values.

Choose the smallest cohesive addition that solves the witnessed scenario. A
convenience method can be justified for a common, error-prone sequence; it need
not duplicate all possible parameter combinations. A safe, already documented
composition of independent operations is not automatically a gap.

Consider removing, narrowing, or consolidating a member when it serves no
supported task, duplicates the same semantics without usability benefit, leaks
a representation unnecessarily, or gives more authority than a role requires.
Before removal, distinguish synonyms from genuinely different semantics
(e.g., throwing lookup versus nullable lookup; first match versus unique match;
partial read versus exact read). Preserve supported aliases or provide a migration.
Do not equate an unused local method with an unused published contract.

A capability inquiry can improve planning when a client must choose a provider
or format. Separate a stable structural capability (e.g., a seekable reader)
from a predicate about a particular input or current state. Define whether
the predicate is advisory, what work it performs, and how it relates to the
operation's own checks. A successful check does not reserve resources or prove
a later operation succeeds; the operation must still validate and handle
races, permissions, and failures. Do not require check-then-act for safety.
See [Extensibility](extensibility.md).

## Choose construction and lifecycle

Compare a constructor, named factory, configured instance, and operation
options by the actual work involved. Constructors and factories are part of
the contract: state when a usable instance exists, what is retained, who owns
resources, and whether creation performs I/O or can fail. A default factory
can assemble the standard implementation when consumers repeatedly need the
same configuration; make the policy visible and allow justified customization.
Do not add a static factory that only duplicates a clear constructor unless
it supplies a useful semantic distinction or integration boundary.

Prefer an operation that returns a valid object over mandatory setter sequences
whose failure leaves ambiguous state. If staged or session-oriented behavior
is the requirement, make allowed states, transitions, reuse, and cleanup
explicit. For resource ownership use [Contracts](contracts-compatibility.md)
and [State-leak audit](state-leak-audit.md).

## Review the cost of a contract

Distinguish a measured implementation bottleneck from a public contract that
prevents cheaper implementations. Inspect realistic sizes, call frequency,
lifetime, cold/warm paths, failure paths, and resource constraints.

| Contract shape | Possible cost / alternative |
| --- | --- |
| Eager list of every result | Materialization and memory; consider iterator, stream, or pagination if the client needs incremental consumption. |
| One remote operation per item | N+1 calls; consider a batch with explicit ordering, partial failure, and limits. |
| Repeated format conversion or copying | Hidden allocations; consider owned immutable values, bounded views, or a documented streaming interface. |
| Exposed vendor representation | Prevents provider substitution; expose semantic data or intentionally define a low-level API. |
| Repeated setup for each call | Consider a reusable configured service, with explicit scope and retained state. |
| Generic wrappers on a measured hot path | Measure indirection, allocations, and normalization; simplify only where the contract allows. |

Each alternative changes something. Lazy iteration can defer exceptions and
keep resources alive; batching may change failure semantics; views may expose
mutable storage. Avoid zero-copy, streaming, batching, or caching by default
when the simple contract is sufficient. Document any required complexity or
resource guarantees independently of current timings. Benchmark comparable
workloads with equivalent results, errors, and observable effects; record
versions, inputs, warmup, repetitions, memory, and uncertainty. Preserve
identity, lifetime, security scope, and other promised semantics.

## Worked design sketch

A parser library supports parsing one in-memory document and processing large
sequences of independently framed records. Current consumers use the
single-document API. Another supported consumer currently loads the entire
record sequence and manually splits it, although framing belongs to the
library. Parsing an arbitrary unframed stream incrementally is not promised.

Illustrative signatures (language-neutral pseudocode):

```text
parse(document: Bytes, options: ParseOptions): Document
parseRecords(source: ReadableSource, options: RecordOptions): Iterable<Document>
```

The second operation earns its place from the actual large-input scenario;
it is not a synonym for the first. Define record boundaries, error position,
whether failure stops iteration, borrowed source lifetime, and who closes it.
The caller retains the source in this example and closes it after iteration
or early termination. The iterator borrows it; it must not promise continued
use after closure. A low-level framing API is justified only for a separate
client role. If the library only supports small in-memory documents, do not
add streaming merely for symmetry. If both features use different options,
do not invent a shared options object just to unify signatures.

Acceptance scenarios: correct single document; invalid document with defined
error; empty record sequence; multiple records in order; malformed second
record after the first result; early termination; client cleanup on both
success and failure; a large input with measured bounded memory under the
specified framing assumptions. Compare old and new single-document behavior.
For a complete concrete design and two implementations of a shared source role,
see [Worked library example](worked-example.md).

## Acceptance

Record supported scenarios and public members, any deliberate exclusions,
chosen design and rejected alternatives, contract and compatibility impact,
and verification evidence. For substantial work, test ordinary, boundary,
failure, lifecycle, and representative external-consumer calls. If an API
cannot yet be evaluated because client requirements or versions are unknown,
state the exact uncertainty and avoid claiming exhaustive coverage.
