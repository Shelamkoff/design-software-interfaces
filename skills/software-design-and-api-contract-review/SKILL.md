---
name: software-design-and-api-contract-review
description: >-
  Design or review API contracts, from brief questions on functions and
  abstractions to REST endpoints, OpenAPI, SDKs and breaking changes.
  Covers ownership, failures, races, data semantics, CLI output and component
  events. Skip styling, internal UI state, copy edits, syntax lessons and
  implementing settled behavior.
license: MIT
metadata:
  version: "1.1.0"
---

# API contracts

Answer directly. Use pseudocode unless syntax matters. Separate
promises, observations and assumptions. Verify platform claims against
official rules and a client or flag uncertainty.

## Design

Show a call and an edge case. Define obligations, outcomes and effects
for admitted inputs. Resolve overlaps. Choose the simplest operation its
owner can guarantee. Bound retries. Give acceptance cases and any migration.

## Review

Rank findings by impact. Trace a supported call to the line or clause and
its consequence. Check counterexamples. Group by cause. Give a minimal fix
and regression test. With no findings, state coverage and limits.

- **Defect** breaks a promise. **Gap** leaves needed behavior unspecified.
  **Risk** depends on a named assumption. Exclude preferences and false positives.
- Use project severity or **High** for data loss, irreversible duplication
  or blocked core work, **Medium** for recoverable disruption, **Low**
  for minor friction. Qualify potential impact.

Implement when asked. Run and report relevant checks.

## References by decision

Read relevant sections once, including subheadings. Stop when clear.

- [Review example](references/review.md#review-a-change)
- [Inputs and outcomes](references/contract-design.md#specify-obligations-and-guarantees)
- [Disputed promises](references/contracts-compatibility.md#resolve-conflicting-contract-evidence)
- [Dependencies](references/contract-architecture.md#compose-compatible-promises)
- [Atomicity](references/contract-architecture.md#place-atomicity-at-the-authority)
- [API coverage](references/api-surface-design.md#find-missing-and-excessive-operations)
- [Commands vs queries](references/contracts-compatibility.md#reads-and-changes)
- [REST and OpenAPI](references/http-apis.md#review-an-endpoint)
- [ETag and concurrent writes](references/http-apis.md#conditional-writes)
- [Rate limits](references/http-apis.md#rate-limits)
- [Webhooks](references/http-apis.md#webhooks)
- [GraphQL](references/http-apis.md#graphql)
- [gRPC](references/http-apis.md#grpc)
- [Pagination](references/api-surface-design.md#pagination)
- [CLI output](references/api-surface-design.md#command-output-and-partial-failure)
- [Functions, interfaces, orchestration](references/abstraction-decisions.md#selection-procedure)
- [Generics and variance](references/generic-contracts.md#express-the-relationship)
- [Plugins and strategies](references/extensibility.md#choose-a-real-variation)
- [Encapsulation and SOLID](references/encapsulation-solid.md#what-to-hide)
- [Ownership and lifecycle](references/contracts-compatibility.md#ownership-and-lifecycle)
- [Aliases and state leaks](references/state-leak-audit.md#discover-and-trace-paths)
- [Failures and exceptions](references/failure-contracts.md#errors-and-effects)
- [Cancellation and deadlines](references/async-contracts.md#state-transitions-and-failure)
- [Retries and intent IDs](references/async-contracts.md#retrying-an-intent)
- [Streams and backpressure](references/async-contracts.md#concurrency-and-bounded-work)
- [Props and events](references/component-contracts.md#choose-observable-capabilities)
- [Signatures and defaults](references/signatures.md#decision-tree)
- [Equality, order, hashing](references/contracts-compatibility.md#equality-matching-ordering-and-hashing)
- [Substitution and caches](references/contracts-compatibility.md#substitutability-and-optimization)
- [Breaking changes](references/contracts-compatibility.md#api-evolution)
- [Mixed versions and rollback](references/contracts-compatibility.md#data-across-versions)
- [Related packages](references/api-family-review.md#compare-semantic-roles)
- [Acceptance tests](references/contract-verification.md#derive-acceptance-cases)
- [Platform evidence](references/contract-verification.md#platform-evidence)
- [Parser example](references/worked-example.md#specify-the-observable-contract)
