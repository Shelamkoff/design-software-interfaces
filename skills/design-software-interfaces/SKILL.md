---
name: design-software-interfaces
description: >-
  Design, review, and evolve software contracts for libraries, modules, and
  components. Use when deciding what callers may rely on, what implementations
  must guarantee, or whether a change preserves a promise. Covers client
  scenarios, public APIs and extension roles, preconditions, invariants, results,
  failures, exceptions, effects, ownership, async and resource lifecycles, concurrency,
  substitution, compatibility, and contract verification. Use for abstraction
  choices, defensive copying, state leaks, breaking changes, and component
  props, events, or exposed methods when their guarantees need design or review.
  Visual styling, syntax tutorials, and routine implementation of fully specified
  behavior fall outside this scope.
metadata:
  version: "1.2.0"
---

# Design software contracts

A contract lets a client complete a task by relying on stated behavior across
a boundary. It identifies the client's obligations, the provider's guarantees,
and the choices left to implementations.

Use the whole workflow for a substantial design or change. For a review of
existing behavior, reconstruct the promise and follow the steps relevant to
the finding. For a narrow question, answer the decision and give a focused
example or acceptance case when useful.

## Workflow

1. **Define the caller's task.** Identify who crosses the boundary, what they
   are trying to accomplish, and what they need to observe to act on the
   result. Sketch the ordinary call and a material boundary or failure.
   [Purpose and client scenarios](references/contract-design.md#identify-the-client-task)
2. **Collect the decision facts.** Establish the known inputs, constraints, and
   evidence for existing guarantees. Inspect actual callers and versions where
   they affect the decision. State consequential assumptions and advance a
   provisional choice when possible. Keep a material unresolved commitment
   conditional.
   [Information to collect](references/contract-design.md#start-with-clients-and-evidence)
3. **Draft the observable promises.** Define the admitted inputs and caller
   obligations, permissible outcomes, and effects after success or failure.
   Include ownership, invariants, ordering, and lifecycle when they change
   what a caller can rely on.
   [Obligations and guarantees](references/contract-design.md#specify-obligations-and-guarantees)
4. **Choose the boundary and surface.** Assign each material promise to an
   owner that can deliver it. Choose the simplest operation and form that
   support the scenario. Evaluate coordination responsibility and the need for
   a separate substitution role as independent decisions.
   [Contract architecture](references/contract-architecture.md)
5. **Challenge the draft and check compatibility.** Check that admitted calls
   have consistent outcomes. Walk ordinary and alternate outcomes through
   dependencies. Refine promises their owners cannot deliver. For existing
   APIs, check affected callers and implementers and state what a compatible
   path or migration requires.
   [Composition](references/contract-architecture.md#compose-compatible-promises)
   [Compatibility](references/contracts-compatibility.md#api-evolution)
6. **Derive observable acceptance cases.** Tie each material guarantee to a
   scenario that would expose a plausible violation. Provide these cases for
   a design. When verifying runnable code, execute applicable regression and
   conformance checks and report what ran.
   [Contract verification](references/contract-verification.md)

A draft is useful when callers can complete their tasks, each promise has a
plausible owner and a way to check it, and unresolved decisions are visible.
Iterate between the scenarios, promises, and surface as evidence changes.

## References by decision

Follow the link for the unresolved decision. Start with one relevant guide and
load additional references when needed.

| Task | Read |
| --- | --- |
| Find missing or excessive API operations | [API surface design](references/api-surface-design.md) |
| Choose a form, role, or extension point | [Abstraction decisions](references/abstraction-decisions.md), [Generic contracts](references/generic-contracts.md), or [Extensibility](references/extensibility.md) |
| Review lifetime, retained authority, or encapsulation | [State-leak audit](references/state-leak-audit.md) or [Encapsulation](references/encapsulation-solid.md) |
| Define public failures and exceptions | [Failure categories](references/contracts-compatibility.md#public-failure-categories) and [Exception contracts](references/contracts-compatibility.md#exception-contracts) |
| Define cancellation, retries, or deferred work | [Async contracts](references/async-contracts.md) |
| Design props, events, and component lifecycle | [Component contracts](references/component-contracts.md) |
| Review signatures or compare overlapping APIs | [Signatures](references/signatures.md) or [API family review](references/api-family-review.md) |

Use the [bounded parser](references/worked-example.md) for a complete example
from client scenario to acceptance cases. Use pseudocode for design. When a
decision depends on a compiler or runtime, check the project version against
the [language probes](references/language-examples.md) and
[primary sources](references/sources.md#designing-and-verifying-contracts).

## Deliverable

Lead with the proposed contract or finding and its consequence for callers.
For a substantial design, include representative calls, material guarantees
and assumptions, a reason for the boundary, any migration, and acceptance
cases. State unresolved facts alongside the decisions they affect.

For a finding, identify the affected client, the promise, the supported path
that breaks it, and the observable consequence. Report the smallest sufficient
repair and a regression or control. Label confirmed defects, contract gaps,
and conditional risks by their evidence. Record which checks actually ran.
