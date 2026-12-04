---
name: design-software-interfaces
description: >-
  Design, review, and evolve observable contracts for libraries, modules, and
  components. Use when deciding what callers may rely on or verifying that an
  implementation, refactor, or optimization preserves those guarantees. Covers
  public APIs, props and events, preconditions, invariants, exceptions, effects,
  ownership, state leaks, async lifecycles, atomicity, substitution, extension
  roles, and compatibility. Use for signature and abstraction decisions that
  affect those guarantees.
  Visual styling, syntax tutorials, and routine implementation of fully specified
  behavior fall outside this scope.
metadata:
  version: "1.2.1"
---

# Design software contracts

A contract states what callers must do, what they can observe and rely on, and
which choices implementations can vary.

Run the workflow for substantial designs and changes. For a review, first
reconstruct the promise in question. For a narrow decision, give the answer and
a focused example or check when useful.

## Workflow

1. **Define the caller's task.** Name the caller, boundary, goal, and observation
   needed for the next action. Sketch a normal call and a material edge case.
2. **Collect the decision facts.** Inspect relevant call sites, versions,
   constraints, and evidence. Distinguish requirements, published promises,
   observed behavior, and assumptions. Keep unresolved commitments conditional.
3. **Specify observable promises.** Define admitted calls, caller obligations,
   permitted outcomes, and effects after success or failure. Include relevant
   invariants, ownership, ordering, and lifecycle.
4. **Assign owners and choose the surface.** Place each promise with a party
   that can deliver it. Choose the simplest sufficient operation. Evaluate use
   case coordination and an independent substitution role separately.
5. **Challenge the draft.** Walk normal and alternate outcomes through
   dependencies. Check consistency and feasibility. For existing APIs, check
   affected callers and implementers and specify any migration.
6. **Derive acceptance cases.** Tie each material promise to an observation
   that exposes a plausible violation. For runnable code, execute applicable
   regression and conformance checks.

Revisit earlier decisions as evidence changes.

## References by decision

When the workflow settles the decision, proceed. For each open question, read
the smallest relevant section of its guide. Reuse earlier reads of the same
file. Follow a further link only for a question that remains open.

| Open question | First read |
| --- | --- |
| Caller task, facts or admitted outcomes | [Contract design](references/contract-design.md) |
| Conflicting evidence about a promise | [Contract evidence](references/contracts-compatibility.md#resolve-conflicting-contract-evidence) |
| Compose guarantees across dependencies | [Contract architecture](references/contract-architecture.md#compose-compatible-promises) |
| Atomicity across concurrent calls | [State owner and transition](references/contract-architecture.md#place-atomicity-at-the-authority) |
| Missing or excess API operations | [API surface design](references/api-surface-design.md) |
| Functions, classes, protocols or orchestrators | [Abstraction decisions](references/abstraction-decisions.md) |
| Generic relationships or variance | [Generic contracts](references/generic-contracts.md) |
| Provider selection or extension points | [Extensibility](references/extensibility.md) |
| Visibility, invariants or dependency roles | [Encapsulation and SOLID](references/encapsulation-solid.md) |
| Aliases, retained authority or cleanup ownership | [State-leak audit](references/state-leak-audit.md) |
| Public failures, exceptions or their effects | [Failure contracts](references/failure-contracts.md) |
| Deferred work, cancellation, retries or backpressure | [Async contracts](references/async-contracts.md) |
| Props, events or component lifecycle | [Component contracts](references/component-contracts.md) |
| Signatures, defaults or names | [Signatures](references/signatures.md) |
| Equality, matching, ordering or hashing | [Equality and ordering](references/contracts-compatibility.md#equality-matching-ordering-and-hashing) |
| Compatibility with existing consumers or providers | [API evolution](references/contracts-compatibility.md#api-evolution) |
| Semantics across related packages | [API family review](references/api-family-review.md) |
| Acceptance cases or verification method | [Contract verification](references/contract-verification.md) |
| A guarantee depends on a compiler or runtime | [Language probes](references/language-examples.md) |

Use pseudocode for designs. For a runtime-dependent promise, check the project
version and use the relevant probe and its cited primary source. The
[bounded parser](references/worked-example.md) shows a full design walkthrough.

## Deliverable

Lead with the decision or finding and its consequence for callers. For a
substantial design, include representative calls, guarantees, assumptions,
boundary rationale, migration when applicable, and acceptance cases.

For a finding, name the affected client, promise, path, consequence, and
smallest sufficient repair with a regression or control. Distinguish defects,
gaps, and conditional risks by their evidence. When asked to implement, make
the requested change, state the guarantees it delivers, and report checks
actually run.
