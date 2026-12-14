---
name: software-design-and-api-contract-review
description: >-
  Choose or review API contracts and observable software behavior, including
  short design questions without code. Use when deciding what a caller can
  expect, which abstraction or operation to expose, who owns state, how to
  report failure or race outcomes, or whether a change is compatible.
  Includes component events, CLI results and data semantics. Skip visual
  styling, copy edits, syntax lessons and implementation of settled behavior.
metadata:
  version: "1.0.0"
---

# Design software contracts

Reuse this guide if already loaded. A contract states obligations, observable guarantees
and permitted variation. Reconstruct it first for reviews. Answer narrow
questions directly. Use pseudocode unless the user or decision needs
concrete syntax.

## Workflow

1. **Start with the caller.** Identify the task, boundary and next decision.
   Sketch a normal call and a relevant edge case.
2. **Gather evidence.** Inspect relevant clients, constraints and versions.
   Separate requirements, published guarantees, observations and assumptions.
   Keep unresolved commitments conditional.
3. **Specify the contract.** Define admitted calls, caller obligations, allowed
   outcomes and effects, including failures. Cover relevant invariants,
   ownership, ordering and lifecycle. Bound retries by provider guarantees
   and say when to stop.
4. **Choose owners.** Assign each promise to a capable owner. Prefer the
   simplest sufficient operation. Assess coordination and substitution separately.
5. **Challenge the design.** Trace outcomes through dependencies. Match
   admitted calls to results and their conditions. Separate raw input errors
   from validated inputs. Resolve overlaps. Check the client's next step,
   existing implementations and migration.
6. **Verify.** Show how to detect a plausible violation of each key promise.
   Run relevant regression and conformance checks on runnable code.

## References by decision

Stop when the decision is clear. Otherwise choose one open question.
Find its heading and read just that section. Reuse prior reads.

- [Caller task, facts or admitted outcomes](references/contract-design.md)
- [Conflicting evidence about a promise](references/contracts-compatibility.md#resolve-conflicting-contract-evidence)
- [Compose guarantees across dependencies](references/contract-architecture.md#compose-compatible-promises)
- [Atomicity across concurrent calls](references/contract-architecture.md#place-atomicity-at-the-authority)
- [Missing or excess API operations](references/api-surface-design.md)
- [Pagination, cursors or snapshots across pages](references/api-surface-design.md#pagination)
- [CLI output and exit status](references/api-surface-design.md#command-output-and-partial-failure)
- [Functions, classes, type protocols or orchestrators](references/abstraction-decisions.md)
- [Generic relationships or variance](references/generic-contracts.md)
- [Provider selection or extension points](references/extensibility.md)
- [Visibility, invariants or dependency roles](references/encapsulation-solid.md)
- [Aliases, retained authority or cleanup ownership](references/state-leak-audit.md)
- [Public failures, exceptions or their effects](references/failure-contracts.md)
- [Deferred work, cancellation, retries or backpressure](references/async-contracts.md)
- [Props, events or component lifecycle](references/component-contracts.md)
- [Signatures, defaults or names](references/signatures.md)
- [Equality, matching, ordering or hashing](references/contracts-compatibility.md#equality-matching-ordering-and-hashing)
- [Substitution, caches or optimization](references/contracts-compatibility.md#substitutability-and-optimization)
- [Compatibility with existing consumers or providers](references/contracts-compatibility.md#api-evolution)
- [Data formats, mixed versions or rollback](references/contracts-compatibility.md#data-across-versions)
- [Semantics across related packages](references/api-family-review.md)
- [Acceptance cases or verification method](references/contract-verification.md)
- [Compiler or runtime guarantees](references/contract-verification.md#platform-evidence)

[Worked design](references/worked-example.md) covers a bounded parser.
For platform claims check versions, flags, official rules and a minimal
client. Label unverified behavior.

## Deliverable

Lead with the decision and its consequence. For substantial designs give
representative calls, guarantees, assumptions, boundary rationale, migration
if needed and acceptance cases.

For findings, name the affected client, promise, path, impact and smallest
sufficient repair with a regression or control. Distinguish defects, gaps
and conditional risks by evidence. When asked to implement, make the change,
state the resulting guarantees and report checks actually run.
