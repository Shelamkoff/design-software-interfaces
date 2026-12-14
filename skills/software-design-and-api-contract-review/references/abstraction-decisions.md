# Choosing abstractions and orchestration

## Two independent decisions

**Responsibility** identifies the component's work: holding a value, protecting
invariants, calculating a policy, adapting a provider, or coordinating an
application use case.

**Contract and implementation form** determines how clients use the component
and what can vary independently: a function/callable, concrete class, role
expressed as an interface/protocol, abstract family, or module API.

Thus, "interface or orchestrator" combines two different decisions.
`PlaceOrderHandler` can be a concrete orchestrator that depends on
`PaymentGateway` without having its own `PlaceOrderHandlerInterface`. If its
consumers need a separate entry-point contract, the same orchestrator can
implement one. Names such as `Handler`, `Service`, and `Manager` do not establish
design quality.

## Selection procedure

Separate [role from form](#two-independent-decisions). Compare
[common cases](#common-cases) when [explaining a choice](#explaining-the-decision).

1. **Describe the capability from the client's perspective.** Name its inputs,
   results, effects, and invariants. If consumers need unrelated capabilities,
   consider separate roles tailored to them
   [S27](sources.md#s27).
2. **Choose the simplest sufficient implementation.** A standalone transformation
   often needs only a function. A class can suit values with invariants, cohesive
   behavior, identity, a lifecycle, or persistent dependencies. Closures can also
   retain configuration or state.
3. **Check the need for a [separate interface](#when-a-separate-interface-is-useful).**
   Name the consumer, replaceable detail and present benefit. If
   there is no demonstrable benefit, keep a concrete dependency or module API.
   Otherwise, choose an interface, protocol, callable type, or another idiomatic
   mechanism. First check for a suitable standard-library or ecosystem contract.
4. **Check behavioral substitutability.** Compare accepted inputs, effects,
   results, errors, and lifecycle, not just method names. Two classes with
   `send()` do not necessarily implement the same role [S03](sources.md#s03).
5. **Identify who coordinates the use case.** If participants, step order,
   results, and failures must be coordinated, name the owner of that work.
   An [orchestrator](#when-an-orchestrator-is-appropriate) can be a function or
   class. Decide separately whether its callers need an interface.
6. **Evaluate inheritance separately.** Shared code alone does not justify an
   abstract base class. Require a meaningful family, LSP, and agreed shared
   invariants, hooks, and `protected` members. Consider composition first for
   behavior reuse. Distinguish shared implementation from a type that
   specifies a role, even when both use the same declaration mechanism.

When either a class or a closure retains state, also check its ownership and
lifetime. A private field or captured variable can still hold data from another
request or expose a mutable alias. Use the
[state-leak audit](state-leak-audit.md#discover-and-trace-paths) for the detailed tracing procedure.

## When a separate interface is useful

One payment provider can justify a port today if the application needs
SDK independence. Keep vendor types in the adapter and describe the role
in the consumer's terms. A published protocol, existing decorators or a
framework extension can also justify a separate contract.
[S07](sources.md#s07) [S32](sources.md#s32)

Compare the cost of evolving the role with the benefit of substituting it.
For deterministic tests, a supplied instant may suffice. A long-running
operation that observes several time changes may need a clock or callable.
Difficulty mocking a private member alone says little about that choice.

Several similar providers can still have incompatible obligations.
Conversely a concrete service may be enough until a consumer needs
independent evolution. Check the [behavioral contract](contracts-compatibility.md#substitutability-and-optimization).

## When an orchestrator is appropriate

A single entry point can coordinate loading, domain operations, a transaction
and recovery for one client goal. Sharing this sequence across HTTP, CLI
and jobs can justify a service layer. A forwarding method can also protect
a stable public boundary. Identify the responsibility before adding a layer.
[S28](sources.md#s28)

For example, an order handler can legitimately need six collaborators.
Keep them explicit. A dependency bag hides coupling. Extract an independent
use case or a reusable policy when you can name one. Keep invariants with
their domain owners. In a simple transaction script the procedure itself
may own the rules. [S13](sources.md#s13) [S29](sources.md#s29)

A shared handler should keep per-call data local. A session instead needs a
[defined lifetime](state-leak-audit.md#inspect-time-and-scope). Trace the
[effects that can survive failure](contract-architecture.md#compose-compatible-promises).
A local rollback cannot unsend a remote request. An outbox can couple
local commit and publication intent, but relay delivery can repeat.
[S33](sources.md#s33)

## Common cases

| Situation | Starting choice and checks |
|---|---|
| Local string normalization without identity | A function; add an interface only for a separate substitution role. |
| `Money` or a range with a shared invariant | A concrete value object; the type expresses the data and rule contract. |
| Simple deterministic calculation with persistent configuration | A concrete class or closure; introduce a strategy only for justified variation. |
| One external payment provider; application code needs SDK isolation | A consumer-defined `PaymentGateway` and adapter may already be justified with one production implementation. |
| A use case depends on the current time | Supply invocation time, a callable, or a clock contract according to meaning and lifecycle; do not mock an entire object chain. |
| Placing an order coordinates six participants | A concrete orchestrator with explicit dependencies; assess cohesion and failures, and add its own interface only when consumers need one. |
| Two classes have identical methods but incompatible guarantees | A common interface is premature; clarify the role and semantics or keep separate contracts. |
| A forwarding wrapper preserves a stable boundary between modules | It can be useful; identify the independent change or responsibility it separates. |
| A base class exists only to reuse five lines | Consider a shared helper or component first; inheritance needs its own contract. |

For concrete guidance on selecting strategies, composing capabilities, resolving
implementations, and designing plugin contracts, see
[Extensibility](extensibility.md#strategies-and-resolvers). For common contracts across packages, compare
semantics first using [API family review](api-family-review.md#compare-semantic-roles).

## Explaining the decision

Connect the consumer's choice to the protected invariant or replaceable
dependency. State the cost and what would justify a different choice.
