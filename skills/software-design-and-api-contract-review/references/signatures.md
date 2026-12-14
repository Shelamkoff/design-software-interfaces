# Signatures and parameter objects

## Contents

- [Assessing argument count](#assessing-argument-count)
- [Decision tree](#decision-tree)
- [Distinguishing object roles](#distinguishing-object-roles)
- [Parameter object requirements](#parameter-object-requirements)
- [Types, names, and flags](#types-names-and-flags)
- [Semantic naming review](#semantic-naming-review)
- [Constructors and dependencies](#constructors-and-dependencies)
- [Builders and design cost](#builders-and-design-cost)

## Assessing argument count

Which inputs can a caller swap without a type error? Swapping two plain
values might preserve a symmetric calculation. Swapping `from` and `to`
in a copy operation usually changes the effect. Compare actual calls.

Count independent decisions, valid combinations and hidden dependencies.
Five named arguments can make one task clearer than a single opaque context.
Use local thresholds as prompts to inspect cohesion and existing callers.

## Decision tree

Choose by the problem at the call site. Check [defaults and absence](#parameter-object-requirements)
or [names and units](#semantic-naming-review) when they affect caller behavior.
Use the [index](#contents) for argument count, flags, constructors and builders.

| Observation | Candidate decision | Check for unnecessary complexity |
|---|---|---|
| One parameter is fully derivable from another | Remove duplication or compute it internally | Would this add I/O, coupling, or variability in results? |
| Values form one concept or invariant | A domain value object | Does it have a meaningful name and rules of its own? |
| Data describes one application action | A command, request, or parameter object | Are services mixed with data; are all required inputs visible? |
| One operation has many optional settings | A focused options object | Are defaults and valid combinations defined? |
| Settings remain stable for an instance | Config supplied at creation | Are these actually inputs for a single request? |
| Arguments describe different tasks | Separate operations or responsibilities | Would this destroy required atomicity? |
| A mode selects among finite alternatives | An enum, union, or separate methods | Would an enum add an unnecessary concept for a simple boolean? |
| An alternative has its own algorithm | A strategy or function | Is this variability actually needed now? |
| There are many service dependencies | Review responsibility and composition | Would a wrapper merely conceal the same coupling? |
| Construction is complex and staged | A builder or factory | Would named arguments be equally clear? |

When grouping a repeated `from`/`to` pair into `DateRange`, look for a shared
invariant and domain vocabulary. That is more useful than moving arbitrary
fields into `Params`; Introduce Parameter Object illustrates a related group
[S10](sources.md#s10). Do not pass an entire large `User` instead of `UserId`
when an operation only needs the identifier and should not know other properties.

## Distinguishing object roles

Use these as working definitions; there is no universal naming standard.

| Form | What it expresses | Example |
|---|---|---|
| Value object | A domain value and its validity | `Money`, `DateRange`, `Coordinates` |
| Parameter object | Inputs to one operation or a stable group of inputs | `ExportParameters` |
| Command/request | An intent or request data at an application boundary | `PlaceOrder`, `FindProducts` |
| Options | Execution choices for one operation, usually optional | `SearchOptions` |
| Config | Component settings for a defined lifetime | `HttpClientConfig` |
| Builder | The process of constructing a result | `QueryBuilder` |

DTO describes data transfer and may overlap these roles. The name `Config`
does not make a type well designed. Establish its purpose and lifecycle;
do not force renaming when existing terminology is consistent.

Keep required domain inputs visible. For example, `search(query, options)` is
more useful than `search(options)` with an optional `query` when searching
without a query makes no sense. Conversely, a complete `ProductQuery` can
correctly hold every required input if its type actually requires and validates
them. Not every method needs a separate config type.

## Parameter object requirements

Before accepting a design, establish:

1. Which fields are required, have defaults, or may be absent.
2. How absence, `null`, `false`, `0`, an empty string, and an empty collection differ.
3. Which combinations are valid and whether types or variants can exclude others.
4. Where formats, local invariants, and external business conditions are validated.
5. Whether settings are a snapshot or a live reference, and whether nested values
   are mutable. If inputs are retained, who may change them after validation?
6. How unknown fields are handled at a dynamic boundary.
7. The consequences of adding a required field, renaming one, or changing a default.

Keep known fields explicit. For an open dictionary define keys, values and
extension policy. Validate incoming data before constructing a typed value.

For a closed configuration schema, rejecting unknown fields often catches
typos. Extensible wire formats may have different requirements; do not impose
a universal reject/ignore rule without checking compatibility and the protocol.

Do not make every field nullable merely to simplify construction. If the valid
alternatives are "existing object ID" or "new object data," express them with
separate types, a discriminator, or factories; reject conflicting combinations.

```text
days(start, until) -> Range | InvalidRange
days("2026-03-01", "2026-03-02") -> range
export(range)  // one calendar day
```

For this nonempty interval, capture independent calendar values and require
`start < until`. Exclude the upper endpoint. Define the time zone if converting
instants to dates. Reject equal or reversed endpoints. Mutate the supplied
dates and any returned endpoints, then repeat the export. An owned range
must still select the same days.

## Types, names, and flags

Name roles and units: `timeoutMs`, `from`, `to`, `pageSize`, `currency`.
Use stronger types when they protect a meaningful invariant or prevent actual
confusion. Do not wrap every primitive automatically.

Check whether aliases and identically shaped types are interchangeable.
If swapping two IDs must fail, test the swapped call. Use a distinguishing
tag or nominal type where supported and validate values at creation.

Distinguish a boolean value from a flag that selects a different task:

- `setEnabled(enabled)` can directly represent a binary state.
- `export(data, true, false, true)` requires checking what its combinations mean.
- `preview(command)` and `execute(command)` are often clearer than a switch
  controlling side effects; do not add separate methods if they merely force
  more client branching without improving the contract.

Fowler discusses useful boolean exceptions [S11](sources.md#s11). Named arguments
can help distinguish repeated primitive types where supported.
A default should match ordinary safe behavior and form a stable promise.
Do not disguise undocumented business policy as a convenient default.

Usually return a result instead of using output reference parameters. For
several related results, consider a named result type. Preserve platform idioms,
FFI or streaming APIs, and low-level exceptions justified by measurements.

## Semantic naming review

Start from the consumer's operation and the project's established vocabulary.
A name suggests a promise but cannot define it by itself. Compare sibling APIs
and ordinary call sites; avoid renaming solely to conform to a foreign convention.

| Related names | Distinction to establish |
| --- | --- |
| get / find / require | What absence means, expected exceptions, and lookup scope. |
| has / exists / contains | Scope, freshness, equality/matching policy, cost, and advisory versus atomic guarantees. |
| create / resolve / open | New versus shared identity, acquisition, ownership, initialization and I/O. |
| read / readExact / readAll | Units, partial reads, limits, EOF versus temporary absence, and deferred failures. |
| set / update / with | Mutation versus a new value, identity, valid transitions and resulting state. |
| close / dispose / release | What is relinquished, who may call, repeatability and in-flight work. |
| supports / canExecute | Intrinsic capability, input validity, current state and actual operation failure. |
| equals / matches / compare | Equivalence, directionality, ordering and incomparable operands. |

Prefer the clearest term in the target language/ecosystem. For example, a
documented nullable get is not inherently defective, and a wither need not
allocate a new object when unchanged identity is permitted. Check the actual
contract rather than enforcing the table as a naming standard.

Use the same words for the same semantics within a family of APIs; intentionally
different semantics may warrant different names. Preserve published names or
provide a migration. Check named arguments, labels, exported names, overloads,
serialization and generated accessors. Avoid abbreviations
unless domain conventions establish them. If names imply units, verify the
actual units and conversions instead of merely renaming.

For generic signatures, see [Generic contracts](generic-contracts.md#express-the-relationship).

## Constructors and dependencies

Inject stable services explicitly. A service catalog hides the same coupling.
Check for independent responsibilities, shared policies or a cohesive
[orchestrator](abstraction-decisions.md#when-an-orchestrator-is-appropriate)
before splitting a long constructor. [S13](sources.md#s13)

Keep assembly at the composition root or in a factory. For dynamic selection
define the key, result, failure and scope in a
[registry contract](extensibility.md#registries-and-plugins).

Moving invocation arguments into fields of a shared service can mix two
callers' data. A session may intentionally retain it. Trace [scope and reuse](state-leak-audit.md#inspect-time-and-scope)
through callbacks and caches.

## Builders and design cost

A builder can suit staged construction, independent optional parts, or a need
to guide valid ordering. Define reuse, value copying, and when invariants are
checked. Do not expose a partially valid working object before construction
succeeds. If a builder is reusable, establish whether later builder changes
can affect earlier results; follow the [state-leak audit](state-leak-audit.md#discover-and-trace-paths)
for ownership checks.

Do not promise speed gains from fewer parameters: a wrapper can add allocation,
copying, and indirection. Measure only a consequential hot path. For a public
library, also check compatibility of the parameter object's constructor or
factory; the object itself becomes part of the API.
