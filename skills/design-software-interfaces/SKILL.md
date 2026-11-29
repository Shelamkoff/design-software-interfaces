---
name: design-software-interfaces
description: >-
  Design, review, and refactor software APIs and behavioral contracts. Use for public library, module and component API design (props, events, exposed methods); choosing abstractions (interface or abstract class) and extension points; auditing encapsulation, SOLID, state leaks, ownership and defensive copies; reviewing signatures and generic contracts; defining errors, async and resource lifecycles; or assessing compatibility, breaking changes and consistency across packages. Apply when implementation or optimization requires designing, changing, or verifying contract guarantees. Language-neutral; PHP, TypeScript/JavaScript and Kotlin examples. Not for visual-only styling, syntax tutorials, or routine edits without contract decisions or verification.
metadata:
  version: "1.1.1"
---

# Design Software Interfaces

Design a contract clients can understand and use correctly without knowing its
implementation. Reduce unnecessary dependencies and compatibility obligations
while supporting complete real use cases. Evaluate method and parameter counts
in terms of their meaning and client needs.

Treat an interface as the entire observable contract: operations, types, results,
errors, effects, lifecycle, ownership, and behavioral guarantees. Distinguish
this from a language-level `interface` declaration, which expresses only part
of that contract. Public component props, events, exposed methods and their
behavioral/lifecycle promises are software contracts too; visual styling alone
is outside this skill's scope. Scale the workflow to the task. Implementing an
already agreed contract does not automatically require redesign; check this
skill when a decision or review concerns its guarantees.

## Workflow

1. **Identify the boundary.** Establish language and minimum version, clients,
   contract owner, application/library status, implementations, and compatibility
   constraints. Read local instructions, APIs, call sites, and tests. Distinguish
   normative requirements, published promises, observed behavior and approved
   changes. Resolve conflicts explicitly using [contract evidence](references/contracts-compatibility.md#resolve-conflicting-contract-evidence).
   Without code, state material assumptions and proceed where possible.
   Distinguish missing requirements from decisions supported by the evidence.
2. **Write client scenarios.** Show ordinary, boundary/failure, and advanced calls.
   One meaningful call can suffice for a small function. Identify what the client
   must know or coordinate.
3. **Name invariants and changeable decisions.** Identify valid states, related
   values, atomic transitions, state/resource owners, and implementation decisions
   clients should not depend on.
4. **Choose the form and sufficient surface.** Decide the implementation role and
   need for an independent contract separately. Name a client and use case for
   each exposed member. Replace fragile client-side sequences with a cohesive
   operation when correctness requires it. Check both missing and excessive
   capabilities; use [API surface design](references/api-surface-design.md).
   For extension points and multiple providers, use
   [Extensibility](references/extensibility.md).
5. **Trace ownership and authority.** For encapsulation/state audits, follow
   retained inputs, outputs, nested aliases, callbacks, resources, caches, and
   lifecycle boundaries using [the state-leak audit](references/state-leak-audit.md).
   Establish an observable contract violation before labeling exposure a bug.
6. **Review signatures and SOLID.** Assess call-site clarity, types, independent
   concepts, valid combinations, and dependency roles. Use the decision tree in
   [Signatures](references/signatures.md), including naming and units, not a
   mechanical refactoring threshold. For type parameters, constraints and
   variance, use [Generic contracts](references/generic-contracts.md).
7. **Specify behavior.** Record relevant preconditions, postconditions, errors,
   effects, ownership, lifecycle, and limits. Define public failure categories and
   their implementation mapping using [Contracts](references/contracts-compatibility.md).
   For promises, jobs, streams or callbacks with deferred work, use
   [Async contracts](references/async-contracts.md). Cover only guarantees
   relevant to the task.
8. **Check evolution.** Consider callers, external implementers, subclasses,
   serialization, and ABI where applicable; check behavior separately. A new
   default argument is not proof of compatibility. For related packages, use
   [API family review](references/api-family-review.md) to compare semantics
   before unifying. Check whether the public contract forces excess work.
9. **Verify the decision.** Inspect real calls and meaningful scenarios. For a
   behavior fix, reproduce the observable violation and verify the correction;
   for a design, provide testable acceptance criteria. Distinguish executed checks,
   source-based analysis, and assumptions. Compilation alone does not prove design
   quality. Label pseudocode/incomplete snippets and never claim execution without it.

## Choose a function, class, interface, or orchestrator

Choose responsibility first, then representation and substitution boundaries.
**An orchestrator is an implementation role** that a function or concrete class
can fulfill; a separate interface is optional. A concrete class already has an API.

| Form | Choose when |
|---|---|
| Function / callable | A cohesive operation needs only a call contract. A closure can capture configuration/state; state alone does not require a class. |
| Concrete class | Cohesive behavior, invariants, identity, lifecycle, or persistent dependencies justify an object; an independent substitution boundary is not needed. |
| Interface / protocol / port | A consumer benefits from substitution, independent evolution, integration isolation, plugins, or controlled I/O/time/randomness dependencies. |
| Abstract base class | An intentional inheritance contract and shared family implementation/state justify it. Similar code alone does not. In C++, a pure abstract class can itself represent an interface. |
| Orchestrator / application service | One use case coordinates participants, sequencing, results, and failures. This role combines with the forms above. |

For each new interface, name its existing or explicitly planned consumer,
semantic role, and the dependency it actually separates. One production implementation can justify an interface;
two matching signatures do not establish a common behavioral contract.
Choose a concrete class when a separate contract adds no meaningful boundary;
DI, SOLID or mock-tool convenience alone is insufficient justification.
Reuse appropriate existing ecosystem/project contracts.

**Example (pseudocode):** replace an unnecessary `MoneyInterface` plus
`Money` implementation with a concrete `Money` value type when callers
only need value semantics and no substitution boundary. Keep an independent
role when it isolates policy from a provider, even with one implementation.
Assess compatibility before removing a published interface.

For an orchestrator, inspect use-case cohesion, domain-rule ownership, explicit
dependencies, and failure state. Dependency count is a signal, not a limit.
Allow a simple transaction script; keep established domain invariants with their
owners. Judge a forwarding layer by its boundary's value, not its line count.

Read [Abstraction decisions](references/abstraction-decisions.md) when selecting
or reconsidering these forms.

## Encapsulation baseline

- Start with the narrowest **sufficient** visibility: private for class details,
  module/package/internal for collaborating implementation, public/export for
  supported contracts. This is design policy, not a claim about language defaults.
  Check compatibility and migration before narrowing an existing public API.
- Hide mutable representation, caches, algorithms, helper steps, and provider
  details when clients need not depend on them. Expose relevant guarantees and effects.
- Protect both incoming and outgoing ownership boundaries. A getter can return
  mutable internals, and a constructor can retain caller-controlled mutable input.
  Follow nested values and capabilities; read-only syntax is not a proof of isolation.
- Select values, snapshots, restricted views, ownership transfer, or documented
  sharing according to the intended contract. Prefer the smallest sufficient
  copy/freeze or ownership restriction; preserve promised identity, liveness,
  and resource semantics unless deliberately changing the contract.
- Distinguish domain objects from data carriers. Public typed DTO/record/value
  properties are valid when data is the contract and required invariants remain
  protected. Avoid meaningless getter/setter pairs.
- Treat `protected` as a subclass contract. Expose internals only for justified,
  supported extension roles. Prefer composition unless extension rules justify inheritance;
  account for frameworks/proxies before choosing `final`/`sealed`.
- Keep service dependencies explicit at construction or invocation, according to
  their role and lifetime. Hidden implementation does not justify retrieving
  hidden dependencies from a global container.
- Do not treat private, missing exports, or `@internal` as security isolation.
  Apply appropriate authorization and runtime/process boundaries where required.

**Example (pseudocode):** replace `order.setStatus(PAID)` with
`order.markPaid(payment)` if the order owns the payment transition and must
validate it. A public status query remains useful. This change protects the
local invariant; persistent/concurrent transitions may also need an atomic
storage operation. A data-transfer record need not have such domain methods.

## Find state leaks and encapsulation violations

Use [State-leak audit](references/state-leak-audit.md) for the complete tracing
and verification procedure. Establish the actual ownership/authority promise;
if unspecified, report a gap rather than inventing an invariant. Follow inbound
and outbound aliases through nested objects, underlying storage, callbacks,
resources, caches and lifecycle boundaries, including reentrancy and overlapping
calls. Identify the supported client action and observable consequence before
calling it a defect. Repair the responsible boundary and retain a legitimate-use
control: intentional sharing, live views, ownership transfer and compile-time-only
restrictions are not automatically violations. Private fields, readonly syntax
and shallow copies are not proof of isolation.

## SOLID as a dependency review

| Principle | Inspect | Avoid automatic rules |
|---|---|---|
| SRP | Independent reasons for change and owners of requirements. | One method per class. |
| OCP | A demonstrated extension axis and stable substitution point. | Plugins for imagined changes or a ban on modifying code. |
| LSP | Accepted inputs, promised results/effects, invariants, lifecycle, and semantics. | Treating signature compatibility as sufficient. |
| ISP | A cohesive client role without unrelated capabilities. | One interface per method regardless of benefit. |
| DIP | Policies depend on needed contracts; details implement them. | One copied interface per concrete class. |

## Signature review policy

Use [Signatures](references/signatures.md) to review meaning, names, units,
independent decisions, valid combinations and dependency roles. Argument
count is a signal, not a refactoring threshold. Group only cohesive values
or related options; keep required inputs explicit. Distinguish value objects,
operation requests/options, instance config and injected services. Use
enums, separate operations or strategies when a flag selects distinct behavior;
retain genuine binary values. Keep dependencies visible instead of hiding
coupling in bags or shared mutable fields; builders need a real
staged-construction benefit.
Check defaults, validation, ownership, compatibility and actual call sites.
For typed relationships and substitution see [Generic contracts](references/generic-contracts.md).

**Example (pseudocode):** replace `searcher.setUserId(id); searcher.execute()`
with `searcher.execute(id)` when the ID is per-call data and the service may be
reused or called concurrently. An intentionally scoped session with a defined
lifecycle can instead retain state.

## Design or audit a sufficient API

A minimal sufficient API exposes the capabilities needed by supported clients
without imposing needless decisions, internal coordination, or dependencies.
Map tasks to actual calls and mark each as complete, unnecessarily difficult,
unsupported, or outside scope. Map each member back to a supported client role
or an established compatibility obligation. Missing local calls are not proof
that published operations are unused.

For each extension point, name the demonstrated variation, selection policy,
failure semantics, and contract tests. Separate intrinsic capabilities from
advisory checks for a specific input or current state. Preserve required
atomicity rather than adding check-then-act sequences. For related APIs,
compare behavior, ownership, lifecycle, and error semantics before names.
Avoid forcing streaming work into eager results or speculative abstraction.
Use the corresponding references only when the task warrants them.

## Observable qualities of a good interface

- A real client solves its task without private knowledge or workarounds.
- Names, types, units, and calls express intent.
- Necessary states are representable; invalid states are prevented or rejected
  at defined boundaries. Early input validation does not guarantee workflow atomicity.
- Reads do not unexpectedly change domain state; command effects are explicit.
  A useful result from a mutating command can deliberately depart from strict CQS.
  Separating reads and writes does not require CQRS.
- Errors, absence, empty results, conflicts, and cancellation are distinguishable
  where the client must react differently.
- Aliases, lazy collections, callbacks, resources, and background work preserve
  promised ownership, isolation, and lifecycle.
- Implementations are interchangeable within the contract. Optimizations and
  caches preserve promised semantics; specify freshness, identity, and scope when relevant.
- Each abstraction pays for itself through clarity, a protected invariant, or
  reduced real coupling; state its costs and constraints.

## Deliverable

Lead with the decision, finding or implemented change. Match the depth to the
request: a focused design question usually needs a recommendation, its reason,
and only material trade-offs or an example when helpful. When implementing,
perform the requested work and report changed guarantees and verification;
a design report is not a substitute for an implementation. Include relevant
checks and limitations once, rather than repeating the workflow or every
possible concern. If a defect is not established, say so directly; report
conditional risks only when they could change the decision.

For substantial design work, provide the applicable parts of:

1. Context, clients, and assumptions.
2. Chosen form and justification, including whether a separate interface is needed
   and whether the implementation orchestrates a use case; public API and real calls.
3. Hidden/exposed elements and reasons; alternatives and costs for disputed choices.
4. Invariants, results, errors, ownership, and relevant effects.
5. Signature/parameter-object rationale and concrete SOLID conclusions.
6. Compatibility impact and migration for existing published APIs.
7. Checks performed, limitations, and testable acceptance criteria.

For an audit, tie each finding to code/call sites, the promised contract, an
ownership/authority path where relevant, and an observable consequence. Distinguish
confirmed defects, plausible risks, contract gaps, and optional improvements.
Report negative controls and discard false positives. A long argument list or
getter alone is not a defect.

For substantial audits, use this finding format (omit inapplicable fields):
**Location / affected clients → classification and impact → evidence and
contract → observable consequence → smallest sufficient repair and trade-off
→ compatibility and migration → verification and residual uncertainty.**
Severity reflects actual or conditional impact, not certainty. Explicitly
distinguish confirmed defects, design gaps, risks, and optional improvements;
merge duplicate root causes. Conclude with a scoped verdict and unresolved
release blockers when requested. Never infer release readiness for an entire
library from an API design review alone.

## References

- [Abstraction decisions](references/abstraction-decisions.md): functions, classes,
  interfaces, bases, orchestrators, and examples.
- [Encapsulation and SOLID](references/encapsulation-solid.md): visibility,
  representation, behavior, inheritance, and useful abstractions.
- [State-leak audit](references/state-leak-audit.md): ownership/authority tracing,
  mutation and lifecycle probes, evidence, repairs, and false-positive controls.
- [Signatures](references/signatures.md): names, arguments, flags, defaults,
  options/config/request/value objects, DI, and builders.
- [Generic contracts](references/generic-contracts.md): type relationships,
  variance, constraints, and typed extension boundaries.
- [Async contracts](references/async-contracts.md): lifecycle, cancellation,
  backpressure, concurrency, and deferred errors.
- [API surface design](references/api-surface-design.md): consumer scenarios,
  missing/excess operations, atomicity, construction, and cost of public contracts;
  [worked library design](references/worked-example.md) for a concrete example.
- [Extensibility](references/extensibility.md): capabilities, strategy selection,
  resolvers, registries, factories, plugins, decorators, and composition.
- [API family review](references/api-family-review.md): semantic comparison,
  common contracts, duplication, adapters, and coordinated evolution.
- [Contracts and compatibility](references/contracts-compatibility.md): errors,
  ownership, async, caches, equality/matching/ordering, acceptance scenarios,
  and evolution.
- Language examples: [PHP](references/php.md),
  [TypeScript/JavaScript](references/typescript-javascript.md), and
  [Kotlin](references/kotlin.md). Load only the relevant language; see
  [the index](references/language-examples.md) for cross-language controls.
- [Primary sources](references/sources.md): source status and applicability.
  Recheck official documentation when a decision depends on a version.

Distinguish adopted specification requirements, author/platform guidance, and
this skill's synthesis. Do not label SOLID, parameter thresholds, "everything
private," or mandatory config objects as ISO/PSR/RFC requirements. Analyze HTTP/RPC
protocol contracts separately rather than automatically transferring local API rules.
