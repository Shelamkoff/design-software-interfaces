---
name: design-software-interfaces
description: >-
  Design, review, and evolve software contracts for APIs, libraries, modules,
  components, commands, and services. Use to decide what callers can rely on
  or verify an implementation, refactor, or optimization against that promise.
  Covers signatures, abstractions, props, events, preconditions, invariants,
  exceptions, effects, ownership, state leaks, async lifecycles, atomicity,
  substitution, extension and compatibility. Excludes purely visual styling,
  syntax tutorials and routine implementation of fully specified behavior.
metadata:
  version: "1.2.2"
---

# Design software contracts

A contract states what callers must do, what they can observe and rely on, and
which choices implementations can vary.

Use the workflow for substantial designs and changes. Start reviews by reconstructing the
promise. For narrow decisions, answer directly with a focused example or check
when useful.

## Workflow

1. **Define the task.** Identify the caller, boundary, goal and observation
   needed next. Sketch a normal call and a material edge case.
2. **Collect the decision facts.** Inspect relevant call sites, versions,
   constraints, and evidence. Distinguish requirements, published promises,
   observed behavior, and assumptions. Keep unresolved commitments conditional.
3. **Specify observable promises.** Define admitted calls, caller obligations,
   permitted outcomes, and effects after success or failure. Include relevant
   invariants, ownership, ordering, and lifecycle. For retries, bound the
   retry window by the provider's guarantees and define when to stop.
4. **Choose owners and operations.** Assign promises to parties that can
   deliver them. Choose the simplest sufficient operation. Assess coordination
   and the need for a substitution role separately.
5. **Challenge the draft.** Trace outcomes through dependencies. At each
   boundary, cover admitted calls and show when each outcome can occur.
   Separate raw input errors from validated inputs. Resolve overlaps and
   check that clients have what they need for the next action.
   For existing APIs, check affected callers, implementers, and migration.
6. **Derive acceptance cases.** Tie each material promise to an observation
   that exposes a plausible violation. For runnable code, execute applicable
   regression and conformance checks.

## References by decision

For each unresolved question, read the smallest relevant section. Reuse prior
reads and stop when the decision is clear.

| Open question | First read |
| --- | --- |
| Caller task, facts or admitted outcomes | [Contract design](references/contract-design.md) |
| Conflicting evidence about a promise | [Contract evidence](references/contracts-compatibility.md#resolve-conflicting-contract-evidence) |
| Compose guarantees across dependencies | [Contract architecture](references/contract-architecture.md#compose-compatible-promises) |
| Atomicity across concurrent calls | [State owner and transition](references/contract-architecture.md#place-atomicity-at-the-authority) |
| Missing or excess API operations | [API surface design](references/api-surface-design.md) |
| CLI output and exit status | [Command example](references/api-surface-design.md#command-output-and-partial-failure) |
| Functions, classes, type protocols or orchestrators | [Abstraction decisions](references/abstraction-decisions.md) |
| Generic relationships or variance | [Generic contracts](references/generic-contracts.md) |
| Provider selection or extension points | [Extensibility](references/extensibility.md) |
| Visibility, invariants or dependency roles | [Encapsulation and SOLID](references/encapsulation-solid.md) |
| Aliases, retained authority or cleanup ownership | [State-leak audit](references/state-leak-audit.md) |
| Public failures, exceptions or their effects | [Failure contracts](references/failure-contracts.md) |
| Deferred work, cancellation, retries or backpressure | [Async contracts](references/async-contracts.md) |
| Props, events or component lifecycle | [Component contracts](references/component-contracts.md) |
| Signatures, defaults or names | [Signatures](references/signatures.md) |
| Equality, matching, ordering or hashing | [Equality and ordering](references/contracts-compatibility.md#equality-matching-ordering-and-hashing) |
| Substitution, caches or optimization | [Behavioral comparison](references/contracts-compatibility.md#substitutability-and-optimization) |
| Compatibility with existing consumers or providers | [API evolution](references/contracts-compatibility.md#api-evolution) |
| Data formats, mixed versions or rollback | [Data evolution](references/contracts-compatibility.md#data-across-versions) |
| Semantics across related packages | [API family review](references/api-family-review.md) |
| Acceptance cases or verification method | [Contract verification](references/contract-verification.md) |
| A guarantee depends on a compiler or runtime | [Language probes](references/language-examples.md) |

Default to pseudocode unless the request or decision calls for concrete syntax.
For compiler or runtime claims, check the target version, flags, primary source
and a minimal client. Adapt a bundled example only if its assumptions match.
State what remains unverified. See the [bounded parser](references/worked-example.md)
for a full walkthrough.

## Deliverable

Lead with the decision and its consequence for callers. For substantial
designs include calls, guarantees, assumptions, boundary rationale,
applicable migration and acceptance cases.

For a finding, name the affected client, promise, path, consequence, and
smallest sufficient repair with a regression or control. Distinguish defects,
gaps, and conditional risks by their evidence. When asked to implement, make
the requested change, state the guarantees it delivers, and report checks
actually run.
